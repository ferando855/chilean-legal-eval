"""Offline checks of v3 scoring, reporting and interrupted runs."""

from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from legal_eval.v3_eval import (
    TRAP_STATE,
    _read_predictions,
    load_suite,
    run_v3,
    score_c,
    score_d,
    score_e,
    summarize_v3,
)

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "data/v3/manifest.json"


def test_empty_answers_never_pass_negative_cases():
    _, suite = load_suite(MANIFEST)
    for row in suite["C"]:
        assert not score_c(None, row)["flag_correct"]
    for row in suite["E"]:
        assert not score_e(None, row)["status_correct"]
        if row["expected_status"] == "needs_review":
            contradictory = {"requiere_revision": True, "fecha_vencimiento": "2026-01-02"}
            assert not score_e(contradictory, row)["status_correct"]


def test_citation_target_requires_full_identity_and_consistent_state():
    _, suite = load_suite(MANIFEST)
    for row in suite["C"]:
        if row["variant"] != "trap":
            continue
        target = row["expected_citations"][row["target_mention"]]
        cite = {"articulo": target["uid"] or target["article_num"], "estado": TRAP_STATE[row["trap_type"]]}
        assert score_c({"citas": [cite]}, row)["target_state_correct"], row["id"]
        for wrong in ("XYZ:" + target["article_num"], cite["articulo"] + " bis"):
            assert not score_c({"citas": [cite | {"articulo": wrong}]}, row)["target_state_correct"]
        assert not score_c({"citas": [cite, cite | {"estado": "vigente"}]}, row)["target_state_correct"]


def test_extra_final_articles_do_not_earn_exact_credit():
    _, suite = load_suite(MANIFEST)
    row = suite["D"][0]
    assert score_d({"articulos_finales": row["gold_final_articles"]}, row)["final_correct"]
    assert not score_d({"articulos_finales": [*row["gold_final_articles"], "CC:99999"]}, row)["final_correct"]


def test_slices_report_scored_denominators_and_ocr_variants(tmp_path):
    _, suite = load_suite(MANIFEST)
    path = tmp_path / "predictions.jsonl"
    with path.open("w") as f:
        for row in suite["B"] + suite["F"]:
            if row["track"] == "B":
                score = {k: 1 for k, field in [
                    ("sentido_correct", "gold_sentido"), ("materia_correct", "gold_materia"),
                    ("laws_f1", "gold_laws"), ("articles_f1", "gold_articles"),
                ] if row[field]}
            else:
                score = {"variant": row["variant"], "label_correct": True, "extraction_wer": 0.125}
            f.write(json.dumps({"model": "stub", "condition": "A_closed", "track": row["track"],
                                "id": row["id"], "split": row["split"], "score": score, "parse_ok": True}) + "\n")
    report = summarize_v3(path)["stub"]["A_closed"]
    assert report["B"]["n@holdout_2025_2026"] == 95
    assert report["B"]["sentido_correct_n@holdout_2025_2026"] == 46
    assert report["B"]["materia_correct_n@holdout_2025_2026"] == 82
    assert report["B"]["laws_f1_n@holdout_2025_2026"] == 78
    assert report["B"]["articles_f1_n@holdout_2025_2026"] == 52
    assert report["F"]["extraction_wer@scan_degraded"] == 0.125
    assert report["F"]["label_correct_n@scan_degraded"] == 14


@pytest.fixture
def offline_run(tmp_path, monkeypatch):
    client = MagicMock()
    chat = client.return_value.__enter__.return_value.chat_completion
    chat.return_value = SimpleNamespace(content='{"hay_problema":false}', error=None, latency_ms=1,
                                        prompt_tokens=1, completion_tokens=1)
    monkeypatch.setattr("legal_eval.omlx_client.OMLXClient", client)
    cfg = tmp_path / "models.yaml"
    cfg.write_text(json.dumps({
        "server": {"base_url": "http://localhost"},
        "defaults": {"temperature": 0, "max_tokens": 32, "seed": 42},
        "models": [{"short_name": "stub", "id": "stub-model", "tier": "core"}],
    }))
    return chat, {"manifest_path": MANIFEST, "run_dir": tmp_path / "run", "models_cfg_path": cfg,
                  "codes_dir": ROOT / "data/codes", "tracks": ["C"], "conditions": ["A_closed"]}


@pytest.mark.parametrize("tail", [b"", b'\n{"cut":"\xc3'])
def test_interrupted_run_recovers_without_losing_next_answer(offline_run, tail):
    chat, kwargs = offline_run
    path = run_v3(**kwargs, limit=1)
    first = path.read_bytes().rstrip(b"\n")
    path.write_bytes(first + tail)
    assert len(_read_predictions(path)) == 1
    assert path.read_bytes() == first + tail
    run_v3(**kwargs, limit=2)
    run_v3(**kwargs, limit=2)
    assert chat.call_count == 2
    assert path.read_bytes().splitlines()[0] == first
    assert len(path.read_bytes().splitlines()) == 2
    summary = summarize_v3(path)["stub"]["A_closed"]["C"]
    assert summary["n"] == 2 and summary["parse_rate"] == 0
    assert summary["flag_correct"] == summary["trap_recall"] == 0


def test_incompatible_metadata_and_interior_damage_block_resume(offline_run):
    chat, kwargs = offline_run
    path = run_v3(**kwargs, limit=1)
    before = path.read_bytes()
    meta = path.with_name("run_meta.json")
    original = meta.read_bytes()
    meta.write_text("{}")
    with pytest.raises(ValueError, match="metadata"):
        run_v3(**kwargs, limit=2)
    assert meta.read_text() == "{}" and path.read_bytes() == before
    meta.write_bytes(original)
    for damage, error in [(b"bad\n", "Corrupt"), (before, "Duplicate")]:
        path.write_bytes(damage + before)
        with pytest.raises(ValueError, match=error):
            run_v3(**kwargs, limit=2)
        assert path.read_bytes() == damage + before
    assert chat.call_count == 1


def test_valid_control_scores_and_changed_settings_block_resume(offline_run):
    chat, kwargs = offline_run
    chat.return_value.content = '{"hay_problema":false,"citas":[],"articulo_correcto":null}'
    path = run_v3(**kwargs, limit=1)
    record, = _read_predictions(path)
    assert record["parse_ok"] and record["score"]["flag_correct"]
    cfg = kwargs["models_cfg_path"]
    settings = json.loads(cfg.read_text())
    settings["defaults"]["temperature"] = 1
    cfg.write_text(json.dumps(settings))
    with pytest.raises(ValueError, match="settings"):
        run_v3(**kwargs, limit=2)
    assert chat.call_count == 1


def test_legacy_b_run_can_resume_without_repeating_compatible_answers(offline_run):
    chat, kwargs = offline_run
    kwargs["tracks"] = ["B"]
    chat.return_value.content = '{"sentido":"mixto","materia":"otra","normas":[],"articulos":[]}'
    path = run_v3(**kwargs, limit=1)
    before = path.read_bytes()
    meta = path.with_name("run_meta.json")
    current = json.loads(meta.read_text())
    meta.write_text(json.dumps({k: current[k] for k in ("suite_version", "corpus_sha256", "tracks")}))
    run_v3(**kwargs, limit=1)
    assert chat.call_count == 1 and path.read_bytes() == before
    assert json.loads(meta.read_text()) == current
