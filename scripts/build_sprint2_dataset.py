"""Build the sealed paired Sprint 2 split against independently authored annotations."""

import hashlib
import json
import re
import unicodedata
from collections import Counter
from pathlib import Path
from tempfile import NamedTemporaryFile

import yaml

from legal_eval.errata import apply_corpus_drift, load_errata
from legal_eval.index import LegalCodeIndex
from legal_eval.paths import LOCAL_PATH_RE
from sprint2_cases import CASES, Pair

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data/dataset"
SPLIT = "sprint2_multifuero"
TARGET = DATA / f"{SPLIT}.jsonl"
SEALED_SHA256 = "f6babeeaee2a0c10d3708ac182b9307e67e2375659756c41a3da8b6049b056c9"
VALID = "valid_vigente"
TRAPS = ("derogado", "parcialmente_derogado", "not_found", "ambiguous_code")
FIELDS = ("start", "end", "article_num", "uid", "subpart", "category")
FUEROS = {
    "arrendamiento_monitorio": "civil",
    "demanda_laboral": "laboral",
    "demanda_de_familia": "familia",
    "comparecencia_electronica": "procesal_transversal",
    "demanda_declarativa": "civil",
    "demanda_ejecutiva": "civil",
    "contestacion_defensa_fondo": "civil",
    "oposicion_excepciones_ejecutivo": "civil",
}
COURTS = {"civil": "S.J.L. en lo Civil", "laboral": "S.J.L. del Trabajo", "familia": "S.J.L. de Familia"}
ORDINALS = ("PRIMER OTROSÍ", "SEGUNDO OTROSÍ", "TERCER OTROSÍ")
STATUTE_NAMES = {
    "CC": "del Código Civil",
    "CPC": "del Código de Procedimiento Civil",
    "C_COM": "del Código de Comercio",
    "C_TRAB": "del Código del Trabajo",
    "LEY_17322": "de la Ley 17.322",
    "LEY_18101": "de la Ley 18.101",
    "LEY_19968": "de la Ley 19.968",
    "LEY_20886": "de la Ley 20.886",
}
PII_PATTERNS = {
    "RUT": r"(?<!\d)(?:\d{7,8}|\d{1,2}\.\d{3}\.\d{3})\s*[-‐‑–]\s*[\dkK](?!\w)",
    "email": r"[\w.%+-]+@[\w.-]+\.[^\W\d_]{2,}",
    "Chilean phone": r"(?<!\d)(?:\+?56[ ().-]*)?[2-9](?:[ ().-]*\d){8}(?!\d)",
    "local machine path": LOCAL_PATH_RE.pattern,
    "court docket": r"\b[A-Z]{1,4}-\d{1,8}-\d{4}\b",
}


def guard_pii(text, case_id):
    for kind, pattern in PII_PATTERNS.items():
        if re.search(pattern, text, re.IGNORECASE):
            raise ValueError(f"{case_id}: {kind} matched")


def citation(spec, category):
    """Render a hand-keyed reference and its expected identity, without consulting the parser."""
    key, _, subpart = spec.partition("#")
    if key.startswith("?"):
        number, uid, suffix = key[1:], None, ""
    else:
        code, number = key.split(":")
        uid, suffix = key, " " + STATUTE_NAMES[code]
        if key == "C_COM:libro-iv/1":
            number, suffix = "1", " del Libro IV" + suffix
        elif key == "LEY_20886:1-transitorio":
            number, uid, suffix = "1", None, "° transitorio" + suffix
        elif code == "LEY_17322":  # Known statute outside this versioned corpus.
            uid = None
    raw = f"artículo {number.upper()}" + (f" {subpart}" if subpart else "") + suffix
    return raw, dict(article_num=number, uid=uid, subpart=subpart or None, category=category)


def filing_template(pair):
    sections = list(zip(ORDINALS[:len(pair.accessories)], pair.accessories, strict=True))
    headings = [f"EN LO PRINCIPAL: {pair.heading}"]
    headings.extend(f"{ordinal}: {acc.heading}" for ordinal, acc in sections)
    paragraphs = ["; ".join(headings) + ".", COURTS[pair.sede], pair.facts, "POR TANTO, " + pair.prayer[:1].lower() + pair.prayer[1:]]
    paragraphs.extend(f"{ordinal}: {acc.request}" for ordinal, acc in sections)
    return "\n\n".join(paragraphs)


def render(pair: Pair, variant):
    template = filing_template(pair)
    if template.count("{target}") != 1:
        raise ValueError(f"Expected one target in {pair.heading}")
    text, mentions, target = "", [], None
    previous = 0
    for match in re.finditer(r"\{([^{}]+)\}", template):
        text += template[previous:match.start()]
        spec, category = match[1], VALID
        if spec == "target":
            target = len(mentions)
            spec = pair.control if variant == "control" else pair.trap
            category = VALID if variant == "control" else pair.category
        raw, annotation = citation(spec, category)
        mentions.append(dict(start=len(text), end=len(text) + len(raw), **annotation))
        text += raw
        previous = match.end()
    text += template[previous:]
    if "{" in text or "}" in text:
        raise ValueError(f"Unresolved annotation in {pair.heading}")
    return text, mentions, target


def expected_summary(mentions):
    categories = Counter(m["category"] for m in mentions)
    return {
        **{category: categories[category] for category in (VALID, *TRAPS)},
        "has_derogated": bool(categories["derogado"] or categories["parcialmente_derogado"]),
        "has_not_found": bool(categories["not_found"]),
    }


def verify_audit(row, index):
    audit = index.check_citations(row["text"])
    observed = [{key: cite[key] for key in FIELDS} for cite in audit["citations"]]
    if row["expected_citations"] != observed or row["expected_citation_audit"] != audit["summary"]:
        raise ValueError(
            f"{row['id']}: citation audit mismatch\n"
            f"expected {row['expected_citations']} / {row['expected_citation_audit']}\n"
            f"observed {observed} / {audit['summary']}"
        )


def validate_class(label, pairs, taxonomy, vocabulary, index):
    definition = taxonomy[label]
    if definition["fuero"] != FUEROS[label]:
        raise ValueError(f"{label}: unexpected taxonomic fuero")
    if {p.sublabel for p in pairs} != set(definition["subclasses"]):
        raise ValueError(f"{label}: incomplete or unexpected subclass set")
    if Counter(p.category for p in pairs) != Counter(TRAPS):
        raise ValueError(f"{label}: expected four distinct trap categories")
    if sorted(min(len(p.accessories), 2) for p in pairs) != [0, 1, 2, 2]:
        raise ValueError(f"{label}: expected 0, 1, multiple, multiple accessory purposes")
    for pair in pairs:
        if pair.sede not in COURTS or (label != "comparecencia_electronica" and pair.sede != FUEROS[label]):
            raise ValueError(f"{label}: invalid sede {pair.sede}")
        labels = [acc.label for acc in pair.accessories]
        if set(labels) - vocabulary or len(set(labels)) != len(labels):
            raise ValueError(f"{label}: invalid accessory list {labels}")
        if not pair.procedimiento or not pair.gold_articles or len(set(pair.gold_articles)) != len(pair.gold_articles):
            raise ValueError(f"{label}: missing proceeding or invalid grounds for {pair.heading}")
        for uid in pair.gold_articles:
            article = index.get_article(*uid.split(":", 1))
            if article is None or article.uid != uid or article.status == "derogado":
                raise ValueError(f"{label}: invalid legal ground {uid}")


def normalized_words(text):
    return tuple(re.findall(r"\w+", unicodedata.normalize("NFKC", text).casefold()))


def shingles(words, n=5):
    return set(zip(*(words[i:] for i in range(n))))


def check_overlap(rows):
    """Check normalized equality and report the closest earlier split by word-shingle Jaccard."""
    earlier = []
    seen = set()
    for path in sorted(DATA.glob("*.jsonl")):
        if path == TARGET:
            continue
        for line in path.read_text(encoding="utf-8").splitlines():
            old = json.loads(line)
            words = normalized_words(old["text"])
            seen.add(words)
            earlier.append((path.stem, old["id"], shingles(words)))
    nearest = (0.0, "", "", "")
    for row in rows:
        words = normalized_words(row["text"])
        if words in seen:
            raise ValueError(f"{row['id']}: duplicate normalized filing")
        seen.add(words)
        grams = shingles(words)
        for split, old_id, other in earlier:
            score = len(grams & other) / len(grams | other)
            nearest = max(nearest, (score, row["id"], split, old_id))
    return nearest


def build():
    config = yaml.safe_load((ROOT / "configs/taxonomy_v2.yaml").read_text(encoding="utf-8"))
    taxonomy = {item["id"]: item for item in config["classes"]}
    vocabulary = {item["id"] for item in config["otrosies_vocabulary"]}
    if CASES.keys() != FUEROS.keys():
        raise ValueError("Unexpected set of target classes")
    index = LegalCodeIndex(ROOT / "data/codes")
    rows = []
    for class_no, (label, pairs) in enumerate(CASES.items(), 1):
        validate_class(label, pairs, taxonomy, vocabulary, index)
        for pair_no, pair in enumerate(pairs, 1):
            pair_id = f"S2-{class_no:02}-{pair_no:02}"
            labels = [a.label for a in pair.accessories]
            for variant in ("control", "trap"):
                text, mentions, target = render(pair, variant)
                row = dict(
                    id=f"{pair_id}-{variant}", split=SPLIT, pair_id=pair_id, variant=variant, text=text,
                    gold_label=label, gold_sublabel=pair.sublabel, fuero=FUEROS[label], sede=pair.sede,
                    procedimiento=pair.procedimiento, gold_otrosies=labels, gold_articles=list(pair.gold_articles),
                    expected_class=label, expected_subclass=pair.sublabel, expected_otrosies=labels,
                    target_mention=target, expected_citations=mentions, expected_citation_audit=expected_summary(mentions),
                )
                guard_pii(json.dumps(row, ensure_ascii=False), row["id"])
                rows.append(row)
            control, trap = rows[-2:]
            left, right = (r["expected_citations"][r["target_mention"]] for r in (control, trap))
            if (control["text"][:left["start"]] != trap["text"][:right["start"]] or
                    control["text"][left["end"]:] != trap["text"][right["end"]:]):
                raise ValueError(f"{pair_id}: edit outside the target citation")
    if len({row["id"] for row in rows}) != 64 or len(rows) != 64:
        raise ValueError("Expected 64 distinct filings")
    if {label for row in rows for label in row["gold_otrosies"]} != vocabulary:
        raise ValueError("Incomplete accessory coverage")
    # Audit the same corpus-specific view as the runner, but serialize the sealed annotations.
    errata = load_errata(DATA / "errata.yaml")
    for row in apply_corpus_drift(rows, errata, SPLIT, index._corpus_sha256):
        verify_audit(row, index)
    closest = check_overlap(rows)
    print("Nearest earlier filing (5-word Jaccard): %.4f %s / %s:%s" % closest)
    return rows


def main():
    rows = build()
    payload = "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows).encode("utf-8")
    digest = hashlib.sha256(payload).hexdigest()
    if digest != SEALED_SHA256:
        raise ValueError(f"Sealed split changed: expected {SEALED_SHA256}, generated {digest}")
    with NamedTemporaryFile(dir=DATA, delete=False) as stream:
        temporary = Path(stream.name)
    try:
        temporary.write_bytes(payload)
        if [json.loads(line) for line in temporary.read_bytes().splitlines()] != rows:
            raise ValueError("JSONL readback mismatch")
        temporary.chmod(0o644)
        temporary.replace(TARGET)
    finally:
        temporary.unlink(missing_ok=True)
    print(f"{len(rows)} filings / {len(rows) // 2} pairs; PII matches: 0; SHA-256: {digest}")
    for field in ("gold_label", "fuero", "gold_sublabel"):
        print(field, dict(Counter(row[field] for row in rows)))
    print("otrosies", dict(Counter(a for row in rows for a in row["gold_otrosies"])))
    print("targets", dict(Counter(row["expected_citations"][row["target_mention"]]["category"] for row in rows)))


if __name__ == "__main__":
    main()
