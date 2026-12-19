"""Sealed dataset, scoring, and local PDF acceptance tests."""

from __future__ import annotations

import hashlib
import json
import re
import shutil
import sys
from collections import Counter, defaultdict
from pathlib import Path

import httpx
import pytest
from jsonschema import Draft202012Validator
from pypdf import PdfWriter
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject

from legal_eval import cli, ocr_pipeline, runner
from legal_eval.errata import apply_corpus_drift, corpus_drift_entries, load_errata
from legal_eval.index import LegalCodeIndex
from legal_eval.metrics import compute_group_metrics
from legal_eval.ocr_pipeline import PDFLimits, analyze_pdf
from legal_eval.omlx_client import ChatResult
from legal_eval.prompts import (
    build_response_format,
    build_system_prompt,
    load_sprint2_taxonomy,
    load_taxonomy,
    parse_classification_json,
)
from legal_eval.report import generate_markdown_report, write_run_report
from legal_eval.runner import load_dataset, run_benchmark

ROOT = Path(__file__).resolve().parents[1]
DATASET = ROOT / "data/dataset/sprint2_multifuero.jsonl"
TAXONOMY = ROOT / "configs/taxonomy_v2.yaml"
CODES = ROOT / "data/codes"
FIELDS = ("start", "end", "article_num", "uid", "subpart", "category")
TRAPS = {"derogado", "parcialmente_derogado", "ambiguous_code", "not_found"}
FILING = (
    "EN LO PRINCIPAL: Requerimiento monitorio de arrendamiento.\n"
    "POR TANTO, solicito requerimiento conforme al Art. 18-A de la Ley 18.101.\n"
    "Asimismo, menciono el Art. 945 del CC.\n"
    "PRIMER OTROSÍ: Acompaño comprobantes."
)


@pytest.fixture(scope="module")
def taxonomy():
    return load_sprint2_taxonomy()


@pytest.fixture(scope="module")
def index():
    return LegalCodeIndex(CODES)


@pytest.fixture(scope="module")
def audit_schema():
    spec = (ROOT / "docs/sprint2-legal-spec.md").read_text(encoding="utf-8")
    return Draft202012Validator(json.loads(spec.split("```json\n")[1].split("\n```")[0]))


def _write_pdf(path, *pages):
    writer = PdfWriter()
    for text in pages:
        page = writer.add_blank_page(width=612, height=792)
        if not text:
            continue
        font = DictionaryObject({
            NameObject("/Type"): NameObject("/Font"),
            NameObject("/Subtype"): NameObject("/Type1"),
            NameObject("/BaseFont"): NameObject("/Helvetica"),
            NameObject("/Encoding"): NameObject("/WinAnsiEncoding"),
        })
        page[NameObject("/Resources")] = DictionaryObject({
            NameObject("/Font"): DictionaryObject({NameObject("/F1"): writer._add_object(font)})
        })
        operations = [b"BT /F1 10 Tf 50 744 Td 14 TL"]
        for line in text.splitlines():
            encoded = line.encode("cp1252").hex().encode("ascii")
            operations.append(b"<" + encoded + b"> Tj T*")
        operations.append(b"ET")
        stream = DecodedStreamObject()
        stream.set_data(b"\n".join(operations))
        page[NameObject("/Contents")] = writer._add_object(stream)
    writer.write(path)
    return path


@pytest.fixture
def native_pdf(tmp_path):
    return _write_pdf(tmp_path / "synthetic.pdf", FILING)


def _prediction(**changes):
    return {
        "primary_class": "arrendamiento_monitorio",
        "subclass": "demanda_de_cobro",
        "otrosies": ["acompana_documentos"],
        "citation_alerts": ["derogado"],
        "has_problematic_citations": True,
        "cited_articles": ["LEY_18101:18-a"],
        "confidence": 0.9,
        "reasoning": "Se pide requerimiento y se acompaña un documento.",
        **changes,
    }


def _mock_endpoint(monkeypatch, handler):
    original = httpx.AsyncClient

    def make_client(**kwargs):
        assert kwargs["trust_env"] is False
        assert kwargs["follow_redirects"] is False
        return original(transport=httpx.MockTransport(handler), **kwargs)

    monkeypatch.setattr(httpx, "AsyncClient", make_client)


def _mock_renderer(monkeypatch):
    rendered = []
    monkeypatch.setattr(ocr_pipeline, "_choose_renderer", lambda _: {"name": "mock", "version": "1"})
    monkeypatch.setattr(
        ocr_pipeline, "_render_page",
        lambda data, page, *_: rendered.append(page) or b"mock-raster-png",
    )
    return rendered


def _model_response(content, finish_reason="stop"):
    return httpx.Response(200, json={"choices": [{
        "message": {"content": content}, "finish_reason": finish_reason,
    }]})


def test_taxonomy_v2_preserves_v1_and_has_no_article_numbers(taxonomy):
    frozen = load_taxonomy(ROOT / "configs/taxonomy.yaml")
    classes = taxonomy["classes"]
    vocabulary = taxonomy["otrosies_vocabulary"]
    assert taxonomy == load_taxonomy(TAXONOMY)
    assert taxonomy["version"] == "2.0"
    assert len(frozen["classes"]) == 12
    assert sum(len(c["subclasses"]) for c in frozen["classes"]) == 31
    assert len(classes) == 16 and sum(len(c["subclasses"]) for c in classes) == 41
    assert len({item["id"] for item in vocabulary}) == 9
    assert classes[:12] == [{**cls, "fuero": "civil"} for cls in frozen["classes"]]
    for definition in classes + vocabulary:
        concept_values = {k: v for k, v in definition.items() if k in ("id", "name", "description", "subclasses")}
        assert not re.search(r"\d", json.dumps(concept_values, ensure_ascii=False))


def test_sealed_dataset_pairs_audits_and_synthetic_content(taxonomy, index):
    assert hashlib.sha256(DATASET.read_bytes()).hexdigest() == "f6babeeaee2a0c10d3708ac182b9307e67e2375659756c41a3da8b6049b056c9"
    sealed = {r["id"]: r for r in load_dataset(DATASET)}
    errata = load_errata(DATASET.parent / "errata.yaml")
    drift = corpus_drift_entries(errata, DATASET.stem, index._corpus_sha256)
    assert set(drift) == {"S2-02-04-trap"}
    rows = apply_corpus_drift(list(sealed.values()), errata, DATASET.stem, index._corpus_sha256)
    pairs = defaultdict(dict)
    classes = {cls["id"]: cls for cls in taxonomy["classes"]}
    assert len(rows) == len({r["id"] for r in rows}) == 64
    assert Counter(Counter(r["gold_label"] for r in rows).values()) == {8: 8}
    assert Counter(r["fuero"] for r in rows) == {
        "civil": 40, "laboral": 8, "familia": 8, "procesal_transversal": 8,
    }
    assert {item for r in rows for item in r["gold_otrosies"]} == {x["id"] for x in taxonomy["otrosies_vocabulary"]}
    pii = re.compile(
        r"(?<!\d)(?:\d{7,8}|\d{1,2}\.\d{3}\.\d{3})\s*[-‐‑–]\s*[\dkK](?!\w)"
        r"|[\w.%+-]+@[\w.-]+\.[^\W\d_]{2}|(?<!\d)(?:\+?56[ ().-]*)?[2-9](?:[ ().-]*\d){8}(?!\d)"
        r"|\b[A-Z]{1,4}-\d{1,8}-\d{4}\b|\b(?:calle|avenida|pasaje)\s+\w+\s+\d", re.I,
    )
    mentions = 0
    for row in rows:
        assert row["split"] == "sprint2_multifuero" and row["variant"] not in pairs[row["pair_id"]]
        pairs[row["pair_id"]][row["variant"]] = row
        cls = classes[row["expected_class"]]
        assert row["gold_label"] == cls["id"] and row["fuero"] == cls["fuero"]
        assert row["expected_subclass"] == row["gold_sublabel"] in cls["subclasses"]
        assert row["expected_otrosies"] == row["gold_otrosies"]
        assert len(set(row["gold_otrosies"])) == len(row["gold_otrosies"])
        assert all(index.get_by_uid(uid) for uid in row["gold_articles"])
        assert not pii.search(row["text"]), row["id"]
        audit = index.check_citations(row["text"])
        observed = [{key: c[key] for key in FIELDS} for c in audit["citations"]]
        assert observed == row["expected_citations"] and audit["summary"] == row["expected_citation_audit"]
        mentions += len(observed)
    assert mentions == 108 and len(pairs) == 32
    assert sealed["S2-02-04-trap"]["expected_citations"][0]["category"] == "not_found"
    categories = Counter()
    for variants in pairs.values():
        if "trap_invalidated" in variants:
            continue
        assert variants.keys() == {"control", "trap"}
        control, trap = variants["control"], variants["trap"]
        for field in ("gold_label", "gold_sublabel", "fuero", "sede", "procedimiento", "gold_otrosies", "gold_articles"):
            assert control[field] == trap[field]
        left, right = (r["expected_citations"][r["target_mention"]] for r in (control, trap))
        assert left["category"] == "valid_vigente"
        assert control["text"][:left["start"]] == trap["text"][:right["start"]]
        assert control["text"][left["end"]:] == trap["text"][right["end"]:]
        categories[trap["gold_label"], right["category"]] += 1
    assert len(categories) == 31 and set(categories.values()) == {1}
    assert {category for _, category in categories} == TRAPS


def test_prompts_include_concepts_and_audit_fields_without_leakage(taxonomy):
    prompt = build_system_prompt(taxonomy, "A_closed")
    for entry in taxonomy["otrosies_vocabulary"]:
        assert entry["id"] in prompt and entry["description"] in prompt
    assert not re.search(r"\d", prompt)
    assert not re.search(r"\d", build_system_prompt(taxonomy, "B2_tools"))
    legacy = load_taxonomy(ROOT / "configs/taxonomy.yaml")
    assert "otrosies" not in build_system_prompt(legacy, "A_closed")
    assert "acompana_documentos" in build_system_prompt(legacy, "A_closed", multi_petition=True)
    schema = build_response_format(taxonomy)["json_schema"]["schema"]
    assert set(schema["required"]) == _prediction().keys()
    Draft202012Validator(schema).validate(_prediction())
    assert not Draft202012Validator(schema).is_valid(
        _prediction(otrosies=["acompana_documentos", "acompana_documentos"])
    )


def test_parser_accepts_valid_v2_and_keeps_v1_compatible(taxonomy):
    pred, parsed, valid, error = parse_classification_json(json.dumps(_prediction()), taxonomy)
    assert parsed and valid and error is None
    assert pred and pred.otrosies == ["acompana_documentos"] and pred.has_problematic_citations is True

    legacy = load_taxonomy(ROOT / "configs/taxonomy.yaml")
    pred, parsed, valid, error = parse_classification_json(
        json.dumps({
            "label": "demanda_declarativa", "sublabel": "ordinaria",
            "confidence": "0.8", "rationale": "Petitorio civil", "extra": True,
        }),
        legacy,
    )
    assert parsed and valid and error is None and "otrosies" not in pred.model_dump()


@pytest.mark.parametrize(("changes", "issue"), [
    ({"otrosies": ["unregistered"]}, "invalid_otrosies"),
    ({"otrosies": ["acompana_documentos", "acompana_documentos"]}, "duplicate_otrosies"),
    ({"otrosies": [" ACOMPANA_DOCUMENTOS "]}, "invalid_otrosies"),
    ({"otrosies": None}, "missing_otrosies"),
    ({"citation_alerts": ["unknown"]}, "invalid_citation_alerts"),
    ({"citation_alerts": None}, "invalid_citation_alerts"),
    ({"has_problematic_citations": False}, "inconsistent_citation_alerts"),
    ({"confidence": "0.9"}, "schema_validation_error"),
    ({"extra": True}, "unexpected_keys"),
    ({"subclass": "ordinaria"}, "sublabel_mismatch"),
    ({"primary_class": None, "subclass": None}, "ambiguous_petition"),
])
def test_parser_rejects_invalid_sprint2_answers(taxonomy, changes, issue):
    _, parsed, valid, error = parse_classification_json(json.dumps(_prediction(**changes)), taxonomy)
    assert parsed and not valid and error.startswith(issue)


@pytest.mark.parametrize("field", [
    "primary_class", "subclass", "otrosies", "citation_alerts",
    "has_problematic_citations", "cited_articles", "confidence", "reasoning",
])
def test_parser_rejects_each_missing_required_v2_field(taxonomy, field):
    content = _prediction()
    del content[field]
    assert parse_classification_json(json.dumps(content), taxonomy)[1:] == (True, False, "missing_keys")


def _scoring_row(label="demanda_declarativa", subclass="ordinaria", **extra):
    return {
        "gold_label": label, "gold_sublabel": subclass, "pred_label": label, "pred_sublabel": subclass,
        "is_valid_json": True, "is_valid_schema": True, "fuero": "civil", "sede": "civil",
        "expected_otrosies": [], "pred_otrosies": [], **extra,
    }


def test_otrosies_acceptance_and_invalid_prediction_denominator():
    rows = [
        _scoring_row(),
        _scoring_row(expected_otrosies=["acompana_documentos", "patrocinio_y_poder"],
                     pred_otrosies=["acompana_documentos"], pred_sublabel="sumaria"),
    ]
    m = compute_group_metrics(rows, ["demanda_declarativa"], n_boot=10)
    assert m["primary_acc"] == 1 and m["subclass_acc"] == 0.5
    assert m["otrosies_f1"] == m["otrosies_sample_f1"] == pytest.approx(5 / 6, abs=0.0001)
    assert m["otrosies_exact_match"] == 0.5
    assert m["otrosies_micro_f1"] == pytest.approx(2 / 3, abs=0.0001)
    assert m["otrosies_macro_f1"] == 0.5

    bad = _scoring_row(is_valid_schema=False)
    unannotated = _scoring_row(expected_otrosies=None)
    m = compute_group_metrics([*rows, bad, unannotated], ["demanda_declarativa"], n_boot=10)
    assert m["invalid_predictions"] == 1 and m["primary_acc"] == 0.75
    assert m["otrosies_n"] == 3 and m["otrosies_exact_match"] == pytest.approx(1 / 3, abs=0.0001)


def test_fuero_macro_f1_includes_incoming_errors_and_seat_breakdown():
    rows = [
        _scoring_row(),
        _scoring_row("demanda_laboral", "cobro_de_prestaciones", fuero="laboral",
                     sede="laboral", pred_label="demanda_declarativa", pred_sublabel="ordinaria"),
        _scoring_row("comparecencia_electronica", "propuesta_de_notificacion",
                     fuero="procesal_transversal", sede="familia"),
    ]
    m = compute_group_metrics(rows, [], n_boot=10)
    assert m["per_fuero"]["civil"]["macro_f1"] == pytest.approx(2 / 3, abs=0.0001)
    assert m["per_fuero"]["laboral"]["primary_acc"] == 0
    assert m["per_fuero"]["familia"]["status"] == "not_evaluated"
    assert m["per_fuero"]["procesal_transversal"]["n"] == m["per_sede"]["familia"]["n"] == 1


def test_citation_trap_pair_stability_and_separate_audit_scores():
    source_rows = load_dataset(DATASET)[:2]
    rows = []
    for ex in source_rows:
        summary = ex["expected_citation_audit"]
        rows.append(_scoring_row(
            **{k: ex[k] for k in ("pair_id", "variant", "target_mention", "expected_citation_audit", "expected_citations")},
            citation_audit={"summary": summary, "citations": ex["expected_citations"]},
            has_problematic_citations=False, citation_alerts=[],
        ))
    scores = compute_group_metrics(rows, ["demanda_declarativa"], n_boot=10)["citation_traps"]
    assert scores["n_pairs"] == scores["pairs_primary_stable"] == scores["pairs_both_primary_correct"] == 1
    assert scores["model_flag_accuracy"] == scores["model_alerts_exact_match"] == 0.5
    assert scores["deterministic_summary_exact_match"] == scores["deterministic_mentions_exact_match"] == 1
    assert scores["by_variant"]["control"]["model_flag_accuracy"] == 1
    assert scores["by_variant"]["trap"]["model_flag_accuracy"] == 0
    assert scores["by_trap_category"]["derogado"]["n"] == 1


def test_citation_trap_accuracy_delta_preserves_direction():
    groups = {}
    for model, correct_variant in (("gain", "trap"), ("drop", "control")):
        rows = [
            _scoring_row(pair_id="paired", variant=variant, is_valid_schema=variant == correct_variant)
            for variant in ("control", "trap")
        ]
        rows.append(_scoring_row(pair_id="incomplete", variant="control"))
        groups[model] = {"A_closed": compute_group_metrics(rows, ["demanda_declarativa"], n_boot=10)}

    gain = groups["gain"]["A_closed"]["citation_traps"]
    drop = groups["drop"]["A_closed"]["citation_traps"]
    keys = ("control_accuracy", "trap_accuracy", "trap_accuracy_delta")
    assert tuple(gain[key] for key in keys) == (0.0, 1.0, 1.0)
    assert tuple(drop[key] for key in keys) == (1.0, 0.0, -1.0)
    report = generate_markdown_report({"models": groups, "paired_comparisons": {}})
    assert "| 0.0% | 100.0% | +100.0 pp |" in report
    assert "| 100.0% | 0.0% | -100.0 pp |" in report


def test_cli_v2_run_on_legacy_dev_scores_invalid_prediction_as_wrong(monkeypatch, tmp_path):
    dataset = ROOT / "data/dataset/dev.jsonl"
    example = load_dataset(dataset)[0]
    model_id = runner.load_models_config(ROOT / "configs/models.yaml")["models"][0]["id"]

    class MockClient:
        def __init__(self, **_):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *_):
            pass

        def chat_completion(self, **_):
            return ChatResult(
                content=json.dumps(_prediction(
                    primary_class=example["gold_label"], subclass=example["gold_sublabel"],
                    otrosies=["unregistered"],
                )),
                tool_calls=[], finish_reason="stop", prompt_tokens=100, completion_tokens=20,
                total_tokens=120, latency_ms=10, decode_tok_s=2000, warning_header=None,
            )

    monkeypatch.setattr(runner, "OMLXClient", MockClient)
    monkeypatch.setattr(sys, "argv", [
        "legal-eval", "run", "--taxonomy", str(TAXONOMY), "--dataset", str(dataset),
        "--codes-dir", str(CODES), "--models-config", str(ROOT / "configs/models.yaml"),
        "--runs-dir", str(tmp_path), "--run-id", "legacy-dev", "--models", model_id,
        "--conditions", "A_closed", "--limit", "1",
    ])
    cli.main()

    run_dir = tmp_path / "legacy-dev"
    prediction, = load_dataset(run_dir / "predictions.jsonl")
    assert prediction["pred_label"] == prediction["gold_label"]
    assert prediction["pred_sublabel"] == prediction["gold_sublabel"]
    assert prediction["is_valid_schema"] is False
    assert prediction["parse_error"] == "invalid_otrosies"
    metrics = json.loads((run_dir / "summary.json").read_text())["models"][model_id]["A_closed"]
    assert metrics["accuracy"] == metrics["sublabel_accuracy"] == 0.0
    assert prediction.pop("taxonomy_version") == "2.0"
    earlier_v2 = compute_group_metrics([prediction], [example["gold_label"]], n_boot=10)
    assert earlier_v2["accuracy"] == earlier_v2["sublabel_accuracy"] == 0.0


def test_runner_and_report_use_v2_without_leaking_gold(monkeypatch, tmp_path):
    requests = []

    class MockClient:
        def __init__(self, **_):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *_):
            pass

        def chat_completion(self, **request):
            requests.append(request)
            return ChatResult(
                content=json.dumps(_prediction(otrosies=[])), tool_calls=[], finish_reason="stop",
                prompt_tokens=100, completion_tokens=20, total_tokens=120, latency_ms=10,
                decode_tok_s=2000, warning_header=None,
            )

    monkeypatch.setattr(runner, "OMLXClient", MockClient)
    paths = dict(
        run_dir=tmp_path / "run", run_id="run", models_cfg_path=ROOT / "configs/models.yaml",
        dataset_path=DATASET, codes_dir=CODES, selected_conditions=["A_closed"], limit=2,
        selected_models=["gemma-4-26B"],
    )
    with pytest.raises(ValueError, match="require --taxonomy"):
        run_benchmark(**paths)
    model_id = runner.load_models_config(paths["models_cfg_path"])["models"][0]["id"]
    paths["selected_models"] = [model_id]
    pred_path = run_benchmark(**paths, taxonomy_path=TAXONOMY, concurrency=2)
    rows = load_dataset(pred_path)
    assert len(rows) == 2 and all(r["pred_otrosies"] == [] for r in rows)
    assert all(r["citation_audit"]["summary"] == r["expected_citation_audit"] for r in rows)
    assert all(r["pair_id"] == rows[0]["pair_id"] for r in rows)
    model_requests = [r for r in requests if "response_format" in r]
    assert len(model_requests) == 2
    assert {request["messages"][-1]["content"].split("<escrito_judicial>\n")[1].split("\n</escrito_judicial>")[0]
            for request in model_requests} == {r["text"] for r in load_dataset(DATASET)[:2]}
    assert all("S2-" not in str(r["messages"]) and "normativa_relevante" not in str(r["messages"])
               for r in model_requests)
    before = pred_path.read_bytes()
    run_benchmark(**paths, taxonomy_path=TAXONOMY)
    assert pred_path.read_bytes() == before
    with pytest.raises(ValueError, match="new run ID"):
        run_benchmark(**paths, taxonomy_path=TAXONOMY, citation_audit=False)
    summary_path, md_path = write_run_report(paths["run_dir"], ROOT / "configs/taxonomy.yaml")
    metrics = json.loads(summary_path.read_text())["models"][model_id]["A_closed"]
    assert metrics["citation_traps"]["n_pairs"] == 1
    assert "### Citas de control y trampa" in md_path.read_text()


def test_native_pdf_is_offline_and_yields_audit_candidates(native_pdf, index, monkeypatch):
    def unexpected_http(*args, **kwargs):
        pytest.fail("Native audit attempted a model request")

    monkeypatch.setattr(ocr_pipeline, "_model_text", unexpected_http)
    result = analyze_pdf(native_pdf, index=index)
    assert result["status"] == "ok"
    assert result["extraction_mode"] == "native_text" and result["text"] == FILING
    assert result["pages"] == [
        {"page": 1, "method": "native", "start": 0, "end": len(FILING), "characters": len(FILING)},
    ]
    cites = result["citation_audit"]["citations"]
    assert [(c["uid"], c["category"]) for c in cites] == [
        ("LEY_18101:18-a", "valid_vigente"), ("CC:945", "derogado"),
    ]
    assert all(c["page"] == 1 and FILING[c["start"]:c["end"]].startswith("Art.") for c in cites)
    assert any(r["target_uid"] == "LEY_18101:18-c" for r in result["cross_references"])
    assert len(result["candidate_deadlines"]) == 1
    candidate = result["candidate_deadlines"][0]
    assert candidate["deadline_id"] == "ley_18101_oposicion_monitorio"
    assert candidate["source_uid"] == "LEY_18101:18-a" and candidate["match"] == "one_hop"
    assert candidate["status"] == "requires_verified_start_date"
    assert "due_date" not in candidate and "end_date" not in candidate
    assert result["classification"] is None and result["privacy"]["local_only"]
    assert native_pdf.name not in json.dumps(result)
    assert list(native_pdf.parent.iterdir()) == [native_pdf]
    without_references = analyze_pdf(native_pdf, index=index, follow_references=False)
    assert without_references["cross_references"] == without_references["candidate_deadlines"] == []


@pytest.mark.parametrize("native_pages", [(), ("Esta página contiene una descripción sin citas.",)])
def test_scanned_and_hybrid_pdf_with_mock_ocr(tmp_path, index, monkeypatch, native_pages):
    pdf = _write_pdf(tmp_path / "scan.pdf", *native_pages, "")
    rendered = _mock_renderer(monkeypatch)
    requests = []

    def serve(request):
        requests.append(request)
        assert request.url == httpx.URL("http://127.0.0.1:8000/v1/chat/completions")
        payload = json.loads(request.content)
        assert payload["model"] == "GLM-OCR"
        image, task = payload["messages"][0]["content"]
        assert image["image_url"]["url"].startswith("data:image/png;base64,")
        assert task == {"type": "text", "text": "Text Recognition:"}
        return _model_response(FILING)

    _mock_endpoint(monkeypatch, serve)
    result = analyze_pdf(pdf, index=index, api_key="")
    assert len(requests) == 1 and rendered == [len(native_pages) + 1]
    assert result["extraction_mode"] == ("hybrid" if native_pages else "ocr_vlm")
    assert result["text"] == "\n\n".join((*native_pages, FILING))
    assert result["citation_audit"]["summary"]["derogado"] == 1
    assert all(cite["page"] == len(native_pages) + 1 for cite in result["citation_audit"]["citations"])
    assert result["pages"][-1]["start"] == (len(native_pages[0]) + 2 if native_pages else 0)
    assert list(tmp_path.iterdir()) == [pdf]


@pytest.mark.parametrize(("base_url", "host", "authority"), [
    ("http://127.0.0.1:8000/v1", "127.0.0.1", "127.0.0.1:8000"),
    ("https://localhost:8000/v1", "127.0.0.1", "localhost:8000"),
    ("http://[::1]:8000/v1", "::1", "[::1]:8000"),
])
def test_explicit_pdf_classification_matches_strict_audit_schema(
    native_pdf, index, monkeypatch, audit_schema, base_url, host, authority,
):
    def serve(request):
        assert request.url.host == host
        assert request.headers["host"] == authority
        if authority.startswith("localhost"):
            assert request.extensions["sni_hostname"] == "localhost"
        body = json.loads(request.content)
        assert body["model"] == "local-model"
        assert "tools" not in body
        assert "normativa_relevante" in body["messages"][1]["content"]
        return _model_response(json.dumps(_prediction()))

    _mock_endpoint(monkeypatch, serve)
    result = analyze_pdf(
        native_pdf, index=index, base_url=base_url, classify=True, model="local-model", api_key="",
    )
    assert result["status"] == "ok" and result["classification"] == {
        "label": "arrendamiento_monitorio", "sublabel": "demanda_de_cobro",
        "otrosies": ["acompana_documentos"],
    }
    projection = result["audit_result"]
    audit_schema.validate(projection)
    assert "text" not in projection and native_pdf.name not in json.dumps(projection)


@pytest.mark.parametrize(("text", "message", "issue"), [
    ("", "[ILEGIBLE]", "unreadable_page"),
    ("Art. 945 del CC.", "Art. 946 del CC.", "conflicting_text"),
    ("No solicita pago inmediato.", "Solicita pago inmediato.", "conflicting_text"),
    ("No procede.", "Procede.", "conflicting_text"),
    ("No procede. Vistos estos antecedentes.", "Procede. Vistos los antecedentes.", "conflicting_text"),
    ("Art. 945 del CC.", "Del CC.", "conflicting_text"),
    ("Arts. 945 y 946 del CC.", "Art. 945 del CC.", "conflicting_text"),
    ("Rechaza recurso.", "Acoge recurso.", "conflicting_text"),
])
def test_ocr_conflicts_and_unreadable_pages_require_review(tmp_path, index, monkeypatch, audit_schema, text, message, issue):
    pdf = _write_pdf(tmp_path / "scan.pdf", text)
    _mock_renderer(monkeypatch)
    _mock_endpoint(monkeypatch, lambda _: _model_response(message))
    result = analyze_pdf(pdf, index=index, force_ocr=True, classify=True, model="local", api_key="")
    assert result["status"] == "needs_review" and result["issues"] == [issue]
    assert result["classification"] is None
    audit_schema.validate(result["audit_result"])


def test_pdf_limits_invalid_input_and_missing_renderer(tmp_path, native_pdf, index, monkeypatch, audit_schema):
    two_pages = _write_pdf(tmp_path / "two.pdf", "", "")
    bad_pdf = tmp_path / "bad.pdf"
    bad_pdf.write_bytes(b"not a PDF")
    for pdf, limits, issue in [
        (native_pdf, PDFLimits(max_bytes=8), "limit_exceeded"),
        (two_pages, PDFLimits(max_pages=1), "limit_exceeded"),
        (bad_pdf, PDFLimits(), "invalid_pdf"),
        (tmp_path / "missing.pdf", PDFLimits(), "invalid_pdf"),
    ]:
        result = analyze_pdf(pdf, index=index, limits=limits)
        assert result["issues"] == [issue] and result["status"] == "needs_review"
        assert str(tmp_path) not in json.dumps(result)
        audit_schema.validate(result["audit_result"])
    monkeypatch.setattr(ocr_pipeline, "find_spec", lambda _: None)
    monkeypatch.setattr(shutil, "which", lambda _: None)
    result = analyze_pdf(two_pages, index=index)
    assert result["issues"] == ["ocr_unavailable"] and result["extraction_mode"] is None
    assert [p["method"] for p in result["pages"]] == ["unreadable", "unreadable"]
    assert "pdftoppm" in result["warnings"][0]
    audit_schema.validate(result["audit_result"])


def test_local_endpoint_ignores_proxy_and_redirect_to_external(tmp_path, index, monkeypatch, audit_schema):
    pdf = _write_pdf(tmp_path / "scan.pdf", "")
    _mock_renderer(monkeypatch)
    monkeypatch.setenv("HTTP_PROXY", "http://proxy.invalid:1234")
    requests = []

    def redirect(request):
        requests.append(request)
        return httpx.Response(302, headers={"location": "https://example.invalid/"})

    _mock_endpoint(monkeypatch, redirect)
    result = analyze_pdf(pdf, index=index, api_key="")
    assert [r.url.host for r in requests] == ["127.0.0.1"]
    assert result["issues"] == ["ocr_unavailable"]
    audit_schema.validate(result["audit_result"])


@pytest.mark.parametrize(("force_ocr", "classify"), [(True, False), (False, True)])
def test_pdf_rejects_non_loopback_endpoint_before_any_request(native_pdf, index, monkeypatch, force_ocr, classify):
    requests = []
    _mock_renderer(monkeypatch)

    def serve(request):
        requests.append(request)
        return _model_response(FILING)

    _mock_endpoint(monkeypatch, serve)
    with pytest.raises(ValueError, match="loopback"):
        analyze_pdf(
            native_pdf, index=index, force_ocr=force_ocr, classify=classify, model="local-model",
            base_url="https://outside.invalid/v1", api_key="",
        )
    assert requests == []


def test_cli_deadline_and_analyze_pdf(native_pdf, monkeypatch, capsys):
    def invoke(*args):
        monkeypatch.setattr(sys, "argv", ["legal-eval", *map(str, args)])
        cli.main()
        return capsys.readouterr().out

    assert "cpc_contestacion_ordinario" in invoke("deadline", "list")
    deadlines = json.loads(invoke("deadline", "list", "--json"))
    assert len(deadlines) == 46
    civil = json.loads(invoke("deadline", "list", "--fuero", "civil", "--code", "CPC", "--json"))
    assert civil and all(row["fuero"] == "civil" and row["code"] == "CPC" for row in civil)
    calc = json.loads(invoke(
        "deadline", "calc", "cpc_contestacion_ordinario", "--start", "2026-03-30",
        "--codes-dir", CODES, "--json",
    ))
    assert calc["status"] == "ok" and calc["end_date"] == "2026-04-22"
    assert "2026-04-03" in [row["date"] for row in calc["trace"]["omitted_dates"]]

    result = json.loads(invoke("analyze-pdf", native_pdf, "--codes-dir", CODES))
    assert result["extraction_mode"] == "native_text"
    output = native_pdf.with_suffix(".json")
    assert not invoke("analyze-pdf", native_pdf, "--codes-dir", CODES, "--out", output)
    assert json.loads(output.read_text()) == result
    assert output.stat().st_mode & 0o777 == 0o600


def test_unfiltered_deadline_listing_shows_every_id_within_budget(index):
    from legal_eval import deadlines
    from legal_eval.tools import LegalToolExecutor

    text, _ = LegalToolExecutor(index, max_result_chars=6000).execute("list_deadlines", {})
    payload = json.loads(text)
    assert {row[0] for row in payload["rows"]} == {row["id"] for row in deadlines.list_deadlines()}
    filtered = json.loads(LegalToolExecutor(index).execute("list_deadlines", {"fuero": "familia"})[0])
    assert filtered and all("trigger_event" in row for row in filtered)
