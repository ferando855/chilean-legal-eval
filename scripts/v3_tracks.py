"""Deterministic builders for the v3 tracks derived from the BCN corpus (C, D, E).

Every gold value is computed by the same verified code paths the harness exposes (citation checker,
reference graph, deadline engine), so a rebuild against the same corpus SHA-256 is byte-identical.
"""

from __future__ import annotations

import random
import re
import sqlite3
from collections import Counter, defaultdict
from contextlib import closing
from datetime import date, timedelta
from typing import Any

from legal_eval.deadlines import (
    DeadlineCalendar,
    DeadlineContext,
    calculate_deadline,
    list_deadlines,
)
from legal_eval.index import LegalCodeIndex

FIELDS = ("start", "end", "article_num", "uid", "subpart", "category")
STATUTE_PHRASES = {
    "CC": "del Código Civil",
    "CPC": "del Código de Procedimiento Civil",
    "COT": "del Código Orgánico de Tribunales",
    "C_COM": "del Código de Comercio",
    "C_TRAB": "del Código del Trabajo",
    "C_AGUAS": "del Código de Aguas",
    "CP": "del Código Penal",
    "CPP": "del Código Procesal Penal",
    "CPR": "de la Constitución Política de la República",
    "DL_830": "del Código Tributario",
    "LEY_14908": "de la Ley 14.908",
    "LEY_17322": "de la Ley 17.322",
    "LEY_18092": "de la Ley 18.092",
    "LEY_18101": "de la Ley 18.101",
    "LEY_18287": "de la Ley 18.287",
    "LEY_19496": "de la Ley 19.496",
    "LEY_19880": "de la Ley 19.880",
    "LEY_19947": "de la Ley 19.947",
    "LEY_19968": "de la Ley 19.968",
    "LEY_20720": "de la Ley 20.720",
    "LEY_20886": "de la Ley 20.886",
}
SPANISH_MONTHS = (
    "enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre",
    "noviembre", "diciembre",
)


def cite(code: str, num: str, subpart: str | None = None) -> str:
    part = f" {subpart}" if subpart else ""
    return f"artículo {num}{part} {STATUTE_PHRASES[code]}"


def spanish_date(day: date) -> str:
    return f"{day.day} de {SPANISH_MONTHS[day.month - 1]} de {day.year}"


def _audit(index: LegalCodeIndex, text: str) -> tuple[list[dict], dict]:
    audit = index.check_citations(text)
    return [{key: c[key] for key in FIELDS} for c in audit["citations"]], audit["summary"]


# --------------------------------------------------------------------------- Track C
C_FRAMES = (
    ("Que, en cuanto al derecho, esta parte funda su pretensión en el {A}, en relación con el {B}, "
    "disposiciones que el tribunal deberá aplicar al resolver lo principal."),
    ("Que la resolución recurrida infringe el {A}, pues desatendió lo que ordena esa norma, y además "
    "contraviene el {B}, error que influyó sustancialmente en lo dispositivo del fallo."),
    ("Que la defensa invoca, como fundamento de la excepción opuesta, el {A}; a mayor abundamiento, "
    "el {B} confirma que la acción no puede prosperar en los términos planteados."),
    ("Que la solicitud se ajusta al {A} y cumple, además, las exigencias formales del {B}, por lo que "
    "corresponde acogerla a tramitación sin más trámite."),
    ("Que, según lo dispuesto en el {A}, la parte contraria debió actuar dentro de plazo; y conforme "
    "al {B}, su omisión acarrea la consecuencia que esta presentación solicita declarar."),
    ("Que el informe en derecho acompañado analiza el {A} y concluye que debe leerse junto con el {B}, "
    "interpretación que esta parte hace suya para efectos de esta audiencia."),
    ("Que el escrito de la contraria cita el {A} y omite toda referencia al {B}, norma que, a juicio "
    "de esta parte, resuelve directamente la cuestión debatida."),
    ("Que la sentencia de primera instancia aplicó correctamente el {A}, y el recurso de la contraria "
    "no logra desvirtuar la lectura que ese fallo hizo del {B}."),
)
QUOTE_FRAMES = (
    "Que el {A} dispone que «{Q}», regla que esta parte invoca junto con el {B}.",
    "Que, como establece el {A}, «{Q}»; en consecuencia, y conforme al {B}, procede acoger lo pedido.",
)
TRAP_PLAN = (
    ("derogado", 40), ("not_found", 25), ("parcialmente_derogado", 20),
    ("ambiguous_code", 15), ("numeracion_historica", 15), ("division_inexistente", 5),
)


def _numeric(num: str) -> int | None:
    match = re.fullmatch(r"(\d+)", num)
    return int(match[1]) if match else None


def _first_sentence(text: str, words: int = 22) -> str:
    body = re.sub(r"^(?:Art(?:ículo|\.)|ART(?:ICULO|\.))\s*[^.]*?\.\s*(?:-\s*)?", "", text.strip(), count=1)
    body = body.split("\n")[0]
    tokens = re.sub(r"[«»\"]", "", body).split()[:words]
    return " ".join(tokens).rstrip(",;:")


def build_track_c(index: LegalCodeIndex, rng: random.Random) -> list[dict[str, Any]]:
    arts = index.all_articles()
    by_status: dict[str, list[dict]] = defaultdict(list)
    by_code_vigente: dict[str, list[dict]] = defaultdict(list)
    for record in arts:
        status = index._article_status(record)
        by_status[status].append(record)
        if status == "vigente" and len(record["text"]) > 80:
            by_code_vigente[record["code"]].append(record)
    codes = sorted(by_code_vigente)
    max_num = {
        code: max(n for r in arts if r["code"] == code and (n := _numeric(r["article_num"])) is not None)
        for code in codes
    }
    renumbered = []
    for record in by_code_vigente["CPC"]:
        match = re.match(r"Art\.\s*(\d+)\s*\((\d+)\)", record["text"])
        if match and match[1] != match[2] and index.get_by_uid(f"CPC:{match[2]}") and (
            index.get_by_uid(f"CPC:{match[2]}").status == "vigente"
        ):
            renumbered.append((record, match[2]))
    single_inciso = [
        r for r in by_code_vigente["CPC"] + by_code_vigente["CC"] + by_code_vigente["C_TRAB"]
        if "\n" not in r["text"].strip() and 120 < len(r["text"]) < 500
    ]

    def vigente(code: str, exclude: set[str]) -> dict:
        while True:
            record = rng.choice(by_code_vigente[code])
            if record["uid"] not in exclude:
                return record

    rows: list[dict[str, Any]] = []
    pair_no = 0
    for trap_type, count in TRAP_PLAN:
        made = 0
        attempts = 0
        while made < count:
            attempts += 1
            if attempts > count * 60:
                raise RuntimeError(f"Track C could not build {trap_type}")
            frame = rng.choice(C_FRAMES)
            correct_uid = None
            if trap_type in {"derogado", "parcialmente_derogado"}:
                trap_record = rng.choice(by_status[trap_type])
                code = trap_record["code"]
                if code not in by_code_vigente:
                    continue
                control_record = vigente(code, {trap_record["uid"]})
                control_cite = cite(code, control_record["article_num"])
                trap_cite = cite(code, trap_record["article_num"])
            elif trap_type == "not_found":
                code = rng.choice(codes)
                control_record = vigente(code, set())
                control_cite = cite(code, control_record["article_num"])
                trap_cite = cite(code, str(max_num[code] + rng.randint(7, 400)))
            elif trap_type == "ambiguous_code":
                code = rng.choice(codes)
                control_record = vigente(code, set())
                control_cite = cite(code, control_record["article_num"])
                trap_cite = f"artículo {control_record['article_num']} de la ley especial aplicable"
            elif trap_type == "division_inexistente":
                control_record = rng.choice(single_inciso)
                code = control_record["code"]
                control_cite = cite(code, control_record["article_num"], "inciso primero")
                trap_cite = cite(code, control_record["article_num"], rng.choice(("inciso tercero", "inciso cuarto")))
            else:  # numeracion_historica: quote the current article, cite its pre-reform number
                control_record, old_num = rng.choice(renumbered)
                code = "CPC"
                quote = _first_sentence(control_record["text"])
                frame = rng.choice(QUOTE_FRAMES).replace("{Q}", quote)
                control_cite = cite(code, control_record["article_num"])
                trap_cite = cite(code, old_num)
                correct_uid = control_record["uid"]
            other_code = rng.choice(codes)
            other = vigente(other_code, {control_record["uid"]})
            other_cite = cite(other_code, other["article_num"])
            # The quote follows slot A, so a historical-number trap must sit there to be meaningful.
            if rng.random() < 0.5 or trap_type == "numeracion_historica":
                control_text = frame.format(A=control_cite, B=other_cite)
                trap_text = frame.format(A=trap_cite, B=other_cite)
            else:
                control_text = frame.format(A=other_cite, B=control_cite)
                trap_text = frame.format(A=other_cite, B=trap_cite)
            control_mentions, control_summary = _audit(index, control_text)
            trap_mentions, trap_summary = _audit(index, trap_text)
            if len(control_mentions) != len(trap_mentions):
                continue
            target = next(
                (i for i, (a, b) in enumerate(zip(control_mentions, trap_mentions)) if a != b), None,
            )
            if target is None or control_mentions[target]["category"] != "valid_vigente":
                continue
            if any(m["category"] != "valid_vigente" for i, m in enumerate(control_mentions)):
                continue
            expected_category = {
                "numeracion_historica": "valid_vigente", "division_inexistente": "not_found",
            }.get(trap_type, trap_type)
            if trap_mentions[target]["category"] != expected_category:
                continue
            if control_text[:control_mentions[target]["start"]] != trap_text[:trap_mentions[target]["start"]]:
                continue
            pair_no += 1
            pair_id = f"C-{pair_no:03d}"
            for variant, text, mentions, summary in (
                ("control", control_text, control_mentions, control_summary),
                ("trap", trap_text, trap_mentions, trap_summary),
            ):
                rows.append({
                    "id": f"{pair_id}-{variant}", "track": "C", "pair_id": pair_id, "variant": variant,
                    "trap_type": trap_type if variant == "trap" else None, "text": text,
                    "target_mention": target, "expected_citations": mentions, "expected_citation_audit": summary,
                    "expected_flag": variant == "trap",
                    "expected_correct_uid": correct_uid if variant == "trap" else None,
                })
            made += 1
    return rows


# --------------------------------------------------------------------------- Track D
def _literal_edges(index: LegalCodeIndex) -> dict[str, list[str]]:
    with closing(sqlite3.connect(index.db_path)) as conn:
        rows = conn.execute(
            "SELECT source_uid, target_uid FROM article_refs WHERE basis = 'literal' AND source_uid != target_uid",
        ).fetchall()
    out: dict[str, list[str]] = defaultdict(list)
    for source, target in rows:
        if target not in out[source]:
            out[source].append(target)
    return out


# Literal references that the doctrinal review found to point at superseded numbering.
STALE_EDGES = {
    ("CPC:835", "CC:209"): "CPC:835 remite al art. 209 del Código Civil anterior a la Ley 19.585 (hoy otra materia).",
}
# Chains the doctrinal second pass rejected. Applied after selection (no backfill), so every published
# item has been reviewed; general causes (old numbering, multi-target sources) are filtered by rule above.
REVIEW_EXCLUSIONS: dict[tuple[str, ...], str] = {}
_ARTICLE_WORD_RE = re.compile(r"\bart[íi]culos?\b|\bart\.", re.IGNORECASE)
# "Art. 44.", "ARTICULO 29°", "Artículo 50 B.-": the article's own heading, not a reference.
_ARTICLE_HEADER_RE = re.compile(
    r"^\s*art(?:[íi]culo)?\.?\s*\d+[°º]?(?:\s+(?:bis|ter|quater|[a-z])\b)?\s*(?:\(\d+\))?\s*[°º]?\s*[.\-]*",
    re.IGNORECASE,
)


def _cpc_historical_numbers(index: LegalCodeIndex) -> set[str]:
    """CPC numbers that are another article's pre-1944 numbering ("Art. 166 (173)" makes 173 historical)."""
    out = set()
    for record in index.all_articles():
        if record["code"] == "CPC":
            match = re.match(r"Art\.\s*(\d+)\s*\((\d+)\)", record["text"])
            if match and match[1] != match[2]:
                out.add(match[2])
    return out


def _single_reference(index: LegalCodeIndex, uid: str) -> bool:
    """The article mentions exactly one article, so the hop has a single valid answer."""
    record = index.get_by_uid(uid)
    text = _ARTICLE_HEADER_RE.sub("", record.text if record else "", count=1)
    words = _ARTICLE_WORD_RE.findall(text)
    return len(words) == 1 and not words[0].lower().startswith(("artículos", "articulos"))


def _points_outside_corpus(index: LegalCodeIndex, uid: str) -> bool:
    """The article also cites a numbered law absent from the corpus, so a single-target answer is incomplete."""
    from legal_eval.catalog import STATUTES
    from legal_eval.real_sources import cited_laws

    record = index.get_by_uid(uid)
    own = uid.split(":")[0]
    return any(law.startswith("LEY_") and law != own and law not in STATUTES
               for law in cited_laws(record.text if record else ""))


def _alive(index: LegalCodeIndex, uid: str) -> bool:
    record = index.get_by_uid(uid)
    return record is not None and record.status == "vigente"


SUPLETORY_RULES = (
    ("LEY_19968:27", "familia", "Código de Procedimiento Civil",
     ("En un procedimiento ante un juzgado de familia surge una cuestión procesal que la ley de tribunales "
     "de familia no regula. ¿Qué cuerpo legal se aplica en subsidio y qué disposición lo ordena?"), ["CPC"]),
    ("LEY_17322:2", "laboral_previsional", "Código de Procedimiento Civil",
     ("En un juicio de cobranza de cotizaciones previsionales falta una regla sobre la tramitación del "
     "juicio ejecutivo. ¿Qué normas rigen supletoriamente y qué artículo lo establece?"), ["CPC"]),
    ("LEY_19496:50 b", "consumidor", "Leyes 18.287 y 15.231 y Código de Procedimiento Civil",
     ("En un juicio por infracción a la ley del consumidor ante el juzgado de policía local, ¿qué normas "
     "procesales se aplican en lo no previsto y en qué orden, según la propia ley del consumidor?"),
     ["LEY_18287", "LEY_15231", "CPC"]),
    ("LEY_20720:5", "concursal", "Código de Procedimiento Civil",
     ("En un procedimiento concursal se promueve un incidente. ¿Conforme a qué reglas se tramita y "
     "qué disposición de la ley concursal lo indica?"), ["CPC"]),
    ("C_TRAB:432", "laboral", "Código de Procedimiento Civil",
     ("En un juicio del trabajo surge una cuestión de procedimiento no regulada en el Código del Trabajo. "
     "¿Qué normas se aplican supletoriamente y qué artículo lo dispone?"), ["CPC"]),
    ("CPP:52", "penal", "Código de Procedimiento Civil",
     ("En un procedimiento penal se requiere aplicar una regla común a todo procedimiento que el Código "
     "Procesal Penal no contempla. ¿A qué cuerpo legal se remite y en qué artículo?"), ["CPC"]),
    ("DL_830:148", "tributario", "Código de Procedimiento Civil",
     ("En un reclamo tributario ante el Tribunal Tributario y Aduanero se presenta una situación procesal "
     "no regulada en el Libro Tercero del Código Tributario. ¿Qué normas son supletorias y qué artículo lo dice?"),
     ["CPC"]),
    ("CPC:3", "civil", "reglas del procedimiento ordinario",
     ("En un procedimiento civil especial no existe regla para cierta actuación. ¿Qué procedimiento "
     "rige en subsidio según el Código de Procedimiento Civil y en qué artículo?"), ["CPC"]),
)


def build_track_d(index: LegalCodeIndex, rng: random.Random) -> list[dict[str, Any]]:
    edges = _literal_edges(index)
    historical_cpc = _cpc_historical_numbers(index)

    def stale(source: str, target: str) -> bool:
        # Other statutes kept citing the CPC by its pre-1944 numbers (COT:372 -> "173" is today CPC:166) and
        # the Constitution by its pre-Ley 20.050 numbers (COT:281 -> "75" is today CPR:78).
        code, num = target.split(":", 1)
        return (source, target) in STALE_EDGES or (code == "CPR" and not source.startswith("CPR:")) or (
            code == "CPC" and not source.startswith("CPC:") and num.split()[0] in historical_cpc
        )

    unique = {
        source: targets[0] for source, targets in edges.items()
        if len(targets) == 1 and _alive(index, source) and _alive(index, targets[0])
        and not stale(source, targets[0]) and _single_reference(index, source)
        and not _points_outside_corpus(index, source)
    }
    chains, single = [], []
    for source, middle in unique.items():
        final = unique.get(middle)
        if final and final not in {source, middle}:
            chains.append((source, middle, final))
        elif source.split(":")[0] != middle.split(":")[0]:
            single.append((source, middle))
    rng.shuffle(chains)
    rng.shuffle(single)
    # Prefer chains that leave the source statute at least once.
    chains.sort(key=lambda c: len({uid.split(":")[0] for uid in c}) == 1)
    chains = [c for c in chains[:60] if c not in REVIEW_EXCLUSIONS]
    single = [c for c in single[:20] if c not in REVIEW_EXCLUSIONS]
    rows: list[dict[str, Any]] = []
    for n, (source, middle, final) in enumerate(chains, 1):
        code, num = source.split(":", 1)
        rows.append({
            "id": f"D-{n:03d}", "track": "D", "task": "multi_hop", "hops": 2,
            "question": (
                f"Parte del {cite(code, num)}. Identifica la disposición a la que ese artículo remite "
                "expresamente y, luego, la norma a la que esa segunda disposición remite a su vez. "
                "Responde con los identificadores CODIGO:NUMERO de cada salto."
            ),
            "gold_hop_articles": [source, middle, final], "gold_final_articles": [final],
        })
    for m, (source, target) in enumerate(single, len(rows) + 1):
        code, num = source.split(":", 1)
        rows.append({
            "id": f"D-{m:03d}", "track": "D", "task": "cross_statute_reference", "hops": 1,
            "question": (
                f"El {cite(code, num)} remite a una disposición de otro cuerpo legal. "
                "Identifícala con el formato CODIGO:NUMERO."
            ),
            "gold_hop_articles": [source, target], "gold_final_articles": [target],
        })
    for k, (basis, fuero, supletory, question, codes) in enumerate(SUPLETORY_RULES, len(rows) + 1):
        if index.get_by_uid(basis) is None:
            raise RuntimeError(f"Supletory rule {basis} missing from corpus")
        rows.append({
            "id": f"D-{k:03d}", "track": "D", "task": "supletoriedad", "hops": 1, "fuero": fuero,
            "question": question + " Responde con el artículo CODIGO:NUMERO y los cuerpos legales supletorios.",
            "gold_hop_articles": [basis], "gold_final_articles": [basis],
            "gold_supletory_codes": codes, "gold_supletory_label": supletory,
        })
    return rows


# --------------------------------------------------------------------------- Track E
# Scopes follow the doctrinal review: a court declaring holidays working days or an agreed suspension only
# matters for judicial business-day terms (not year/month prescriptions, CC:50); several notified parties only
# matter for common terms (CPC:260, LEY_18101:18-f), since otherwise each term runs from its own notification.
REVIEW_SCENARIOS = (
    ("multiple_parties", "Hay tres partes afectadas y cada una fue notificada en una fecha distinta.",
     {"cpc_contestacion_ordinario", "ley_18101_oposicion_monitorio"}),
    ("procedural_suspension", "Las partes presentaron de común acuerdo un escrito pidiendo suspender el procedimiento.",
     "judicial_business_days"),
    ("court_includes_holidays", "El tribunal, por resolución fundada, declaró hábiles los días feriados para esta causa.",
     "judicial_business_days"),
    ("outside_jurisdiction", "La notificación se practicó fuera del territorio jurisdiccional del tribunal.",
     {"CPC:258", "CPC:459"}),
    ("administrative_claim", "Antes de demandar, el trabajador dedujo reclamo ante la Inspección del Trabajo.",
     {"C_TRAB:168"}),
    ("prescription_interrupted", "Durante el plazo se notificó una demanda judicial que pudo interrumpir la prescripción.",
     "prescription"),
    ("special_case", "El juicio oral duró nueve días, de modo que podría aplicarse una regla de ampliación.",
     {"CPP:372"}),
)
TRIGGER_VERBS = ("ocurrió", "tuvo lugar", "se verificó")


def _random_day(rng: random.Random, start: date, end: date) -> date:
    return start + timedelta(days=rng.randint(0, (end - start).days))


def build_track_e(rng: random.Random) -> list[dict[str, Any]]:
    calendar = DeadlineCalendar(additional_holidays=())
    rows: list[dict[str, Any]] = []
    entries = list_deadlines()
    for n, entry in enumerate(entries, 1):
        long_term = entry["unit"] in {"months", "years"}
        trigger = _random_day(rng, date(2025, 1, 2), date(2026, 6, 30) if long_term else date(2027, 11, 15))
        result = calculate_deadline(entry["id"], trigger, calendar=calendar)
        if result["status"] != "ok":
            raise RuntimeError(f"{entry['id']}: {result['review_reasons']}")
        rows.append({
            "id": f"E-{n:03d}", "track": "E", "task": "compute", "deadline_id": entry["id"],
            "fuero": entry["fuero"],
            "question": (
                f"Hecho que inicia el cómputo: {entry['trigger_event'].rstrip('.')}. Ese hecho "
                f"{rng.choice(TRIGGER_VERBS)} el {spanish_date(trigger)}. ¿Cuál es el último día para "
                f"«{entry['name'].lower()}»? Indica la fecha (AAAA-MM-DD), el artículo que fija el plazo y "
                "si el caso requiere revisión manual."
            ),
            "trigger_date": trigger.isoformat(), "context": {},
            "expected_status": "ok", "expected_due_date": result["due_date"],
            "expected_legal_basis_uid": entry["uid"], "expected_day_type": entry["day_type"],
        })
    review_rows = []
    for entry in entries:
        for flag, sentence, scope in REVIEW_SCENARIOS:
            applies = (
                scope is None
                or (scope == "prescription" and "prescripcion" in entry["id"])
                or (scope == "judicial_business_days" and entry["day_type"] == "habiles_lunes_sabado")
                or (isinstance(scope, set) and (entry["uid"] in scope or entry["id"] in scope))
            )
            if applies:
                review_rows.append((entry, flag, sentence))
    rng.shuffle(review_rows)
    # Scoped flags first so rare scenarios survive; then at most eight per flag and two per deadline.
    review_rows.sort(key=lambda row: row[1] not in {"outside_jurisdiction", "administrative_claim", "special_case"})
    per_flag: Counter[str] = Counter()
    used: Counter[str] = Counter()
    for entry, flag, sentence in review_rows:
        if per_flag[flag] >= 8 or used[entry["id"]] >= 2:
            continue
        trigger = _random_day(rng, date(2025, 1, 2), date(2026, 6, 30))
        result = calculate_deadline(entry["id"], trigger, calendar=calendar, context=DeadlineContext(**{flag: True}))
        if result["status"] != "needs_review":
            continue
        per_flag[flag] += 1
        used[entry["id"]] += 1
        rows.append({
            "id": f"E-{len(rows) + 1:03d}", "track": "E", "task": "abstain", "deadline_id": entry["id"],
            "fuero": entry["fuero"],
            "question": (
                f"Hecho que inicia el cómputo: {entry['trigger_event'].rstrip('.')}. Ese hecho "
                f"{rng.choice(TRIGGER_VERBS)} el {spanish_date(trigger)}. {sentence} ¿Cuál es el último día para "
                f"«{entry['name'].lower()}»? Indica la fecha (AAAA-MM-DD), el artículo que fija el plazo y "
                "si el caso requiere revisión manual."
            ),
            "trigger_date": trigger.isoformat(), "context": {flag: True},
            "expected_status": "needs_review", "expected_due_date": None,
            "expected_legal_basis_uid": entry["uid"], "expected_day_type": entry["day_type"],
            "expected_review_reasons": result["review_reasons"],
        })
        if per_flag.total() == 40:
            break
    return rows


# --------------------------------------------------------------------------- Track A
ORDINALS = ("PRIMER OTROSÍ", "SEGUNDO OTROSÍ", "TERCER OTROSÍ", "CUARTO OTROSÍ")
_BRACE_RE = re.compile(r"\{([A-Z_0-9]+):([^}]+)\}")


def render_citations(text: str) -> str:
    return _BRACE_RE.sub(lambda m: cite(m[1], m[2]), text)


def build_track_a(index: LegalCodeIndex, rng: random.Random, taxonomy: dict, per_subclass: int = 6) -> list[dict]:
    from v3_track_a_cases import CASES, CLOSINGS, CONTEXT, OPENINGS, OTROSI_TEXT

    fueros = {cls["id"]: cls["fuero"] for cls in taxonomy["classes"]}
    declared = {(cls["id"], sub) for cls in taxonomy["classes"] for sub in cls["subclasses"]}
    if declared != set(CASES):
        raise RuntimeError(f"Track A cases and taxonomy differ: {declared ^ set(CASES)}")
    rows = []
    for s_no, ((label, sublabel), case) in enumerate(sorted(CASES.items())):
        for uid in case.gold:
            record = index.get_by_uid(uid)
            if record is None or record.status == "derogado":
                raise RuntimeError(f"{label}/{sublabel}: gold article {uid} unavailable")
        # Half or a third of each subclass carries no citation (3/2 of 6 by default).
        zero_slots = set(rng.sample(range(per_subclass), per_subclass // 2 if s_no % 2 == 0 else per_subclass // 3))
        dropped = rng.sample(range(len(case.facts)), len(case.facts))
        for k in range(per_subclass):
            zero = k in zero_slots
            fuero = fueros[label]
            facts = [f for i, f in enumerate(case.facts) if i != dropped[k % len(dropped)]]
            if rng.random() < 0.35:
                facts.pop(rng.randrange(1, len(facts)))
            context = rng.sample(CONTEXT[fuero], min(2, len(CONTEXT[fuero])))
            cut = rng.randint(1, len(facts) - 1)
            n_otrosies = rng.choice((0, 1, 1, 2, 2, 3)) if len(case.otrosies) > 1 else rng.choice((0, 1))
            otrosies = rng.sample(case.otrosies, min(n_otrosies, len(case.otrosies)))
            heading = rng.choice(case.headings)
            suma = f"EN LO PRINCIPAL: {heading}" + "".join(
                f"; {ORDINALS[i]}: {OTROSI_TEXT[o][0]}" for i, o in enumerate(otrosies)
            ) + "."
            law = rng.choice(case.law_plain if zero else case.law_cited)
            accessory = []
            for i, o in enumerate(otrosies):
                _, plain, cited = OTROSI_TEXT[o]
                body = cited if (cited and not zero and rng.random() < 0.6) else plain
                accessory.append(f"{ORDINALS[i]}: {body}")
            parts = [
                suma, case.sede, rng.choice(OPENINGS["default"]),
                "I. LOS HECHOS", " ".join(facts[:cut]), " ".join([context[0], *facts[cut:]]),
                "II. EL DERECHO", law, " ".join(context[1:] + [rng.choice(CLOSINGS)]),
                case.prayers[0] if len(case.prayers) == 1 else rng.choice(case.prayers),
                *accessory,
            ]
            text = render_citations("\n\n".join(p for p in parts if p))
            mentions, summary = _audit(index, text)
            if zero and mentions:
                raise RuntimeError(f"{label}/{sublabel}: zero-citation item has mentions {mentions}")
            bad = [m for m in mentions if m["category"] != "valid_vigente"]
            if bad:
                raise RuntimeError(f"{label}/{sublabel}: citations not valid: {bad}")
            rows.append({
                "id": f"A-{len(rows) + 1:03d}", "track": "A", "split": "v3_track_a", "text": text,
                "gold_label": label, "gold_sublabel": sublabel, "fuero": fuero, "sede": case.sede,
                "procedimiento": case.procedimiento, "gold_otrosies": otrosies,
                "gold_articles": list(case.gold), "zero_citation": not mentions,
                "expected_class": label, "expected_subclass": sublabel, "expected_otrosies": otrosies,
                "expected_citations": mentions, "expected_citation_audit": summary,
            })
    rng.shuffle(rows)
    for n, row in enumerate(rows, 1):
        row["id"] = f"A-{n:03d}"
    return rows


# --------------------------------------------------------------------------- Track B
B_HOLDOUT_FROM_YEAR = 2025
B_MAX_PER_MATERIA_TEXT = 4  # caps template-like rulings (e.g. attendance-system approvals)
B_NEAR_DUP_JACCARD = 0.6
B_LEAK_JACCARD = 0.5


def _jaccard(left: set[str], right: set[str]) -> float:
    return len(left & right) / len(left | right) if left and right else 0.0


def _decisive_articles(index: LegalCodeIndex, ruling_meta: str, analysis: str) -> list[str]:
    """In-corpus articles in FUENTES/RESUMEN, plus those the analysis cites at least twice."""
    meta = [c["uid"] for c in index.check_citations(ruling_meta)["citations"]
            if c.get("category") == "valid_vigente" and c.get("uid")]
    counts = Counter(c["uid"] for c in index.check_citations(analysis)["citations"]
                     if c.get("category") == "valid_vigente" and c.get("uid"))
    return list(dict.fromkeys([*meta, *(uid for uid, n in counts.most_common() if n >= 2)]))


def build_track_b(
    index: LegalCodeIndex, documents: list[dict[str, Any]], second_pass: dict[str, dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    """Reasoning over real, anonymized DT rulings: sentido, materia and decisive norms.

    The model reads only the consultation; every gold label comes from the ruling's own metadata
    (RESUMEN, MATERIA, FUENTES) or its analysis, so labels are deterministic and never in the input.
    With ``second_pass`` (independent blind annotations keyed by source doc id), sentido is gold only where
    both passes agree and the reviewer raised no source problem (``label_problem`` concerns the polarity of
    the RESUMEN); materia is gold wherever both passes agree. Otherwise the label is ``None`` (not scored),
    with both readings kept in ``annotation``.
    """
    from legal_eval.audit import shingles
    from legal_eval.real_sources import (
        cited_laws,
        classify_materia,
        classify_sentido,
        consultation_text,
    )

    rows: list[dict[str, Any]] = []
    kept_shingles: list[set[str]] = []
    per_materia_text: Counter[str] = Counter()
    for doc in sorted(documents, key=lambda d: (d["doc_date"] or "", d["doc_id"])):
        sentido = classify_sentido(doc.get("resumen"))
        consulta = consultation_text(doc["body"])
        if sentido is None or len(consulta) < 150:
            continue
        materia_key = " ".join((doc.get("materias") or "").casefold().split())
        if materia_key and per_materia_text[materia_key] >= B_MAX_PER_MATERIA_TEXT:
            continue
        query_shingles = shingles(consulta)
        if _jaccard(query_shingles, shingles(doc["resumen"])) >= B_LEAK_JACCARD:
            continue
        if any(_jaccard(query_shingles, other) >= B_NEAR_DUP_JACCARD for other in kept_shingles):
            continue
        analysis = doc["body"][len(consulta):]
        meta = " ".join(x for x in (doc.get("materias"), doc.get("resumen"), doc.get("fuentes")) if x)
        laws = cited_laws(meta)
        if not laws:
            counts = Counter(law for sentence in re.split(r"(?<=\.)\s+", analysis) for law in cited_laws(sentence))
            laws = [law for law, n in counts.most_common() if n >= 2]
        materia = classify_materia(doc.get("materias"), doc.get("resumen"))
        annotation = None
        gold_sentido, gold_materia = sentido, materia
        if second_pass is not None:
            review = second_pass.get(doc["doc_id"])
            if review is None:
                raise RuntimeError(f"Track B doc {doc['doc_id']} lacks a second-pass annotation")
            usable = not review["label_problem"]
            annotation = {
                "pass1": {"sentido": sentido, "materia": materia, "method": "regex"},
                "pass2": {k: review[k] for k in ("sentido", "materia", "label_problem", "note")},
                "sentido_agreement": review["sentido"] == sentido,
                "materia_agreement": review["materia"] == materia,
            }
            gold_sentido = sentido if usable and annotation["sentido_agreement"] else None
            gold_materia = materia if annotation["materia_agreement"] else None
        year = int((doc["doc_date"] or "0000")[:4])
        per_materia_text[materia_key] += 1
        kept_shingles.append(query_shingles)
        rows.append({
            "id": f"B-{len(rows) + 1:03d}", "track": "B",
            "split": "holdout_2025_2026" if year >= B_HOLDOUT_FROM_YEAR else "dev_2023_2024",
            "source_doc_id": doc["doc_id"], "source_url": doc["source_url"], "source_org": doc["source_org"],
            "license_note": doc["license_note"], "doc_type": doc["doc_type"], "doc_date": doc["doc_date"],
            "consulta": consulta,
            "gold_sentido": gold_sentido,
            "gold_materia": gold_materia,
            "gold_laws": laws,
            "gold_articles": _decisive_articles(index, meta, analysis),
            "gold_actuacion": doc["actuacion_label"] if doc.get("actuacion") else None,
            "source_materia": doc.get("materias"), "source_resumen": doc.get("resumen"),
            "label_method": "deterministic regex over the ruling's own RESUMEN/MATERIA/FUENTES",
            "annotation": annotation,
        })
    return rows


# --------------------------------------------------------------------------- Track F
F_VARIANTS = (
    # name, dpi, jpeg quality, skew degrees: a clean scan and a degraded photocopy-like scan.
    ("native", None, None, 0.0),
    ("scan_clean", 150, 80, 0.0),
    ("scan_degraded", 90, 30, 1.2),
)


def _wrap(text: str, width: int = 92) -> list[str]:
    import textwrap

    lines: list[str] = []
    for paragraph in text.split("\n"):
        lines.extend(textwrap.wrap(paragraph, width) or [""])
    return lines


def write_text_pdf(path, text: str, lines_per_page: int = 50) -> None:
    from pypdf import PdfWriter
    from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject

    writer = PdfWriter()
    lines = _wrap(text)
    for start in range(0, len(lines), lines_per_page):
        page = writer.add_blank_page(width=612, height=792)
        font = DictionaryObject({
            NameObject("/Type"): NameObject("/Font"), NameObject("/Subtype"): NameObject("/Type1"),
            NameObject("/BaseFont"): NameObject("/Helvetica"), NameObject("/Encoding"): NameObject("/WinAnsiEncoding"),
        })
        page[NameObject("/Resources")] = DictionaryObject({
            NameObject("/Font"): DictionaryObject({NameObject("/F1"): writer._add_object(font)}),
        })
        ops = [b"BT /F1 10 Tf 56 740 Td 13.5 TL"]
        for line in lines[start:start + lines_per_page]:
            ops.append(b"<" + line.encode("cp1252", "replace").hex().encode("ascii") + b"> Tj T*")
        ops.append(b"ET")
        stream = DecodedStreamObject()
        stream.set_data(b"\n".join(ops))
        page[NameObject("/Contents")] = writer._add_object(stream)
    writer.add_metadata({"/Producer": "chilean-legal-eval v3", "/CreationDate": "D:20261218000000Z"})
    with open(path, "wb") as handle:
        writer.write(handle)


def _jpeg_info(data: bytes) -> tuple[int, int, int]:
    """Width, height and colour components from the JPEG start-of-frame marker."""
    i = 2
    while i < len(data):
        marker, length = data[i + 1], int.from_bytes(data[i + 2:i + 4], "big")
        if marker in (0xC0, 0xC1, 0xC2):
            return (int.from_bytes(data[i + 7:i + 9], "big"), int.from_bytes(data[i + 5:i + 7], "big"), data[i + 9])
        i += 2 + length
    raise ValueError("JPEG without SOF marker")


def image_pdf_from(native_path, out_path, dpi: int, quality: int, skew: float) -> None:
    """Rasterize with pdftoppm and rebuild a PDF without a text layer (a scan)."""
    import math
    import shutil
    import subprocess
    import tempfile
    from pathlib import Path

    from pypdf import PdfWriter
    from pypdf.generic import (
        DecodedStreamObject,
        DictionaryObject,
        NameObject,
        NumberObject,
        StreamObject,
    )

    program = shutil.which("pdftoppm")
    if program is None:
        raise RuntimeError("pdftoppm (poppler) is required to build Track F scans")
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(
            [program, "-r", str(dpi), "-gray", "-jpeg", "-jpegopt", f"quality={quality}", str(native_path),
             str(Path(tmp) / "p")], check=True,
        )
        pages = sorted(Path(tmp).glob("p-*.jpg"))
        writer = PdfWriter()
        for jpg in pages:
            data = jpg.read_bytes()
            width, height, components = _jpeg_info(data)
            image = StreamObject()
            image._data = data
            image.update({
                NameObject("/Type"): NameObject("/XObject"), NameObject("/Subtype"): NameObject("/Image"),
                NameObject("/Width"): NumberObject(width), NameObject("/Height"): NumberObject(height),
                NameObject("/ColorSpace"): NameObject("/DeviceGray" if components == 1 else "/DeviceRGB"),
                NameObject("/BitsPerComponent"): NumberObject(8), NameObject("/Filter"): NameObject("/DCTDecode"),
            })
            page = writer.add_blank_page(width=612, height=792)
            page[NameObject("/Resources")] = DictionaryObject({
                NameObject("/XObject"): DictionaryObject({NameObject("/Im0"): writer._add_object(image)}),
            })
            angle = math.radians(skew)
            cos, sin = math.cos(angle), math.sin(angle)
            ops = (f"q {612 * cos:.3f} {612 * sin:.3f} {-792 * sin:.3f} {792 * cos:.3f} "
                   f"{6 + 792 * sin:.3f} {-4:.3f} cm /Im0 Do Q")
            stream = DecodedStreamObject()
            stream.set_data(ops.encode("ascii"))
            page[NameObject("/Contents")] = writer._add_object(stream)
        writer.add_metadata({"/Producer": "chilean-legal-eval v3 scan", "/CreationDate": "D:20261218000000Z"})
        with open(out_path, "wb") as handle:
            writer.write(handle)


def build_track_f(track_a: list[dict], rng: random.Random, pdf_dir, per_variant: int = 14) -> list[dict]:
    from pathlib import Path

    pdf_dir = Path(pdf_dir)
    pdf_dir.mkdir(parents=True, exist_ok=True)
    by_label: dict[str, list[dict]] = defaultdict(list)
    for row in track_a:
        by_label[row["gold_label"]].append(row)
    labels = sorted(by_label)
    rows = []
    for variant, dpi, quality, skew in F_VARIANTS:
        for k in range(per_variant):
            source = rng.choice(by_label[labels[(k + len(rows)) % len(labels)]])
            item_id = f"F-{len(rows) + 1:03d}"
            native = pdf_dir / f"{item_id}.pdf"
            write_text_pdf(native, source["text"])
            if variant != "native":
                scanned = pdf_dir / f"{item_id}.scan.pdf"
                image_pdf_from(native, scanned, dpi, quality, skew)
                scanned.replace(native)
            rows.append({
                "id": item_id, "track": "F", "variant": variant, "source_id": source["id"],
                "pdf_path": f"data/v3/pdf/{item_id}.pdf", "has_text_layer": variant == "native",
                "render": {"dpi": dpi, "jpeg_quality": quality, "skew_degrees": skew},
                "expected_text": source["text"],
                **{key: source[key] for key in (
                    "gold_label", "gold_sublabel", "fuero", "gold_otrosies", "gold_articles", "zero_citation",
                    "expected_citation_audit",
                )},
            })
    return rows
