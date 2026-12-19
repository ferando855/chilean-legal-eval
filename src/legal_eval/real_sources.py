"""Parse and anonymize public Chilean administrative case law (Dirección del Trabajo).

Every document keeps its provenance (source URL, retrieval time, SHA-256 of the raw page) and is
redacted deterministically with ``legal_eval.pii`` before it leaves ``data/real/raw/``.
"""

from __future__ import annotations

import hashlib
import html as html_lib
import re
from dataclasses import asdict, dataclass, field
from typing import Any

from legal_eval.pii import redact, residual_pii

DT_SOURCE_ORG = "Dirección del Trabajo (dt.gob.cl)"
# DT publishes its rulings as public acts (Ley 20.285, art. 5); it grants no explicit open license.
DT_LICENSE_NOTE = (
    "Acto administrativo público (Ley 20.285, arts. 5 y 7). Sin licencia abierta explícita: "
    "se redistribuye sólo texto anonimizado con atribución y enlace a la fuente."
)
# Current pages use full labels ("MATERIA:"); 2023-2024 pages use abbreviations ("MAT.:", "RORD.:").
_FIELD_ALIASES = {  # keys: label upper-cased, without accents, dots or spaces
    "ACTUACION": "ACTUACION",
    "MATERIA": "MATERIA", "MATERIAS": "MATERIA", "MAT": "MATERIA", "MATS": "MATERIA",
    "RESUMEN": "RESUMEN", "RORD": "RESUMEN", "RDIC": "RESUMEN", "RDICT": "RESUMEN",
    "ANTECEDENTE": "ANTECEDENTE", "ANTECEDENTES": "ANTECEDENTE", "ANTS": "ANTECEDENTE", "ANT": "ANTECEDENTE",
    "FUENTE": "FUENTE", "FUENTES": "FUENTE", "FTES": "FUENTE",
    "CONCORDANCIA": "CONCORDANCIA", "CONCORDANCIAS": "CONCORDANCIA", "CONC": "CONCORDANCIA",
}
_FIELD_RE = re.compile(
    r"^(ACTUACI[ÓO]N|MATERIAS?|MATS?\.|RESUMEN|RORD\.|RDICT?\.?|ANTECEDENTES?|ANTS?\s?\.|ANTS|"
    r"FUENTES?|FTES\.|CONCORDANCIAS?|CONC\.)\s*:\s*",
    re.MULTILINE,
)
# "SANTIAGO, 30 NOV 2026" on its own line (current), "SANTIAGO, 03.10.2023" inline (2023-2024), or a
# bare "SANTIAGO," line in PDF text layers, where the date stamp lands on the following lines.
_PLACE_DATE_RE = re.compile(
    r"(?:^|(?<=[\s.]))[A-ZÁÉÍÓÚÑ]{4,}(?: [A-ZÁÉÍÓÚÑ]+)*,\s*"
    r"(?:\d{1,2}\s+[A-Z]{3}\.?\s+\d{4}|\d{1,2}\.\d{1,2}\.\d{4})?[ \t]*$",
    re.MULTILINE,
)
_HEADER_LINE_RE = re.compile(r"^(?:DE|A)\s*:.*$", re.MULTILINE)
_SIGNOFF_RE = re.compile(r"^\s*Saluda\s+(?:atentamente|a\s+Ud)", re.MULTILINE | re.IGNORECASE)
_FILE_NUMBER_RE = re.compile(r"\b(?:[A-Z]\d{4,8}\s*/\s*\d{4}|E\.?\s*\d{4,8}\s*\(\d+\)\s*\d{4})(?!\d)")
_MASKED_NAME_RE = re.compile(r"\b[Xx]{3,}(?:\s+[Xx]{3,})*\b")
_ISO_DATE_RE = re.compile(r"iso8601-(\d{4})(\d{2})(\d{2})T")
_NUMBER_RE = re.compile(r"\b(?:ORDINARIO|DICTAMEN|ORD\.?)\s*:?\s*N?[°º]?\s*:?\s*(\d[\d/\-]*)", re.IGNORECASE)

ACTUACION_LABELS = (
    ("reconsidera", r"reconsidera"),
    ("deja_sin_efecto", r"deja\s+sin\s+efecto"),
    ("complementa", r"complementa"),
    ("rectifica", r"rectifica"),
    ("aclara_precisa", r"aclara|precisa"),
    ("fija_criterio", r"fija\s+(?:criterio|doctrina|sentido)"),
    ("aplica_doctrina", r"aplica\s+(?:doctrina|criterio|jurisprudencia|dictamen)"),
    ("atiende_presentacion", r"atiende|responde|informa|se\s+abstiene|no\s+se\s+pronuncia"),
)


@dataclass
class DTDocument:
    doc_id: str
    doc_type: str
    number: str | None
    title: str
    doc_date: str | None
    actuacion: str | None
    actuacion_label: str
    materias: str | None
    resumen: str | None
    antecedentes: str | None
    fuentes: str | None
    concordancia: str | None
    body: str
    source_org: str = DT_SOURCE_ORG
    source_url: str = ""
    sha256_raw: str = ""
    license_note: str = DT_LICENSE_NOTE
    redactions: dict[str, int] = field(default_factory=dict)
    text_source: str = "html"
    sha256_pdf: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _html_text(fragment: str) -> str:
    fragment = re.sub(r"<(script|style)\b.*?</\1>", "", fragment, flags=re.DOTALL | re.IGNORECASE)
    fragment = re.sub(r"<br\s*/?>|</(?:p|div|li|h\d|tr)>", "\n", fragment, flags=re.IGNORECASE)
    text = html_lib.unescape(re.sub(r"<[^>]+>", "", fragment)).replace("\xa0", " ")
    lines = [" ".join(line.split()) for line in text.splitlines()]
    return "\n".join(line for line in lines if line)


def _article_fragment(page: str) -> str:
    start = page.find('id="article_i__w3_ar_ArticuloCompleto_cuerpo')
    if start < 0:
        raise ValueError("La página no contiene el cuerpo del documento (div.articulo).")
    start = page.find(">", start) + 1  # skip the rest of the opening <div ...> tag
    end = page.find("<!--end-box-->", start)
    return page[start:end if end > 0 else None]


def _is_recipient_line(line: str) -> bool:
    """Short address-block lines: upper-case names, offices, e-mails, masked names."""
    if not line.strip() or ("@" in line and len(line.split()) <= 4) or _MASKED_NAME_RE.fullmatch(line.strip(" .")):
        return True
    letters = [c for c in line if c.isalpha()]
    if not letters:  # stray stamp digits from PDF text layers
        return len(line) < 40
    return len(line) < 140 and sum(c.islower() for c in letters) <= 0.2 * len(letters)


def _strip_recipient_block(body: str) -> str:
    # Recipient lines (names, offices, e-mails) follow "A :" before the first paragraph.
    lines = body.splitlines()
    while lines and _is_recipient_line(lines[0]):
        lines.pop(0)
    return "\n".join(lines).strip()


def classify_actuacion(actuacion: str | None) -> str:
    text = (actuacion or "").casefold()
    for label, pattern in ACTUACION_LABELS:
        if re.search(pattern, text):
            return label
    return "otra"


def _split_fields(head: str) -> dict[str, str]:
    marks = list(_FIELD_RE.finditer(head))
    out: dict[str, str] = {}
    for mark, nxt in zip(marks, [*marks[1:], None]):
        key = _FIELD_ALIASES[re.sub(r"[.\s]", "", mark.group(1).upper().replace("Ó", "O"))]
        value = head[mark.end(): nxt.start() if nxt else len(head)]
        out.setdefault(key, " ".join(value.split()))
    return out


def anonymize(text: str) -> tuple[str, dict[str, int]]:
    text = _FILE_NUMBER_RE.sub("[EXPEDIENTE]", text)
    text, masked = _MASKED_NAME_RE.subn("[PERSONA]", text)
    text, counts = redact(text, include_names=True)
    counts["masked_by_source"] += masked
    return text, {key: value for key, value in counts.items() if value}


def _pdf_lines(pdf_text: str) -> str:
    """Normalize a pdftotext layer: one stripped line per text line, page breaks removed."""
    lines = [" ".join(line.split()) for line in pdf_text.replace("\f", "\n").splitlines()]
    return "\n".join(lines)


_PDF_OPENING_RE = re.compile(
    r"^(?:Mediante|Por (?:necesidades|razones)|A través|En cumplimiento|Se ha|Esta Dirección|Atendid[ao]s?|"
    r"De acuerdo|En relación|Con fecha|Ud\.|Usted)\b",
    re.MULTILINE,
)


def _join_wrapped(body: str) -> str:
    """PDF text wraps paragraphs at the column edge; blank lines separate real paragraphs.

    Bare page numbers are dropped, and stamp residue before the first paragraph is cut.
    """
    body = re.sub(r"^\d{1,3}$", "", body, flags=re.MULTILINE)
    opening = _PDF_OPENING_RE.search(body)
    if opening and opening.start() < 600:
        body = body[opening.start():]
    paragraphs = re.split(r"\n\s*\n", body)
    return "\n".join(" ".join(p.split()) for p in paragraphs if p.strip())


def parse_dt_page(
    page: str, *, doc_id: str, source_url: str, pdf_text: str | None = None, pdf_bytes: bytes | None = None,
) -> DTDocument:
    """Parse a dt.gob.cl article page into anonymized, provenance-tagged fields.

    Pages that publish the ruling only as a PDF attachment pass that PDF's text layer as ``pdf_text``.
    """
    title_match = re.search(r'<h3 class="titulo[^"]*">(.*?)</h3>', page, re.DOTALL)
    title = _html_text(title_match.group(1)) if title_match else ""
    date_match = _ISO_DATE_RE.search(page)
    doc_date = "-".join(date_match.groups()) if date_match else None
    text = _pdf_lines(pdf_text) if pdf_text is not None else _html_text(_article_fragment(page))

    place = _PLACE_DATE_RE.search(text)
    head, rest = (text[:place.start()], text[place.end():]) if place else (text, "")
    fields = _split_fields(head)
    signoff = _SIGNOFF_RE.search(rest)
    body = rest[:signoff.start()] if signoff else rest
    body = _HEADER_LINE_RE.sub("", body).strip()
    body = _strip_recipient_block(body)
    if pdf_text is not None:
        body = _join_wrapped(body)

    is_dictamen = re.search(r"\bDICTAMEN\b|^RDICT?\.?\s*:", head, re.MULTILINE) or "/" in title
    doc_type = "dictamen" if is_dictamen else "ordinario"
    number = _NUMBER_RE.search(head)
    redactions: dict[str, int] = {}

    def clean(value: str | None) -> str | None:
        if not value:
            return value
        cleaned, counts = anonymize(value)
        for key, count in counts.items():
            redactions[key] = redactions.get(key, 0) + count
        return cleaned

    actuacion = fields.get("ACTUACION")
    return DTDocument(
        doc_id=doc_id,
        doc_type=doc_type,
        number=number.group(1) if number else None,
        title=title,
        doc_date=doc_date,
        actuacion=clean(actuacion),
        actuacion_label=classify_actuacion(actuacion),
        materias=clean(fields.get("MATERIA")),
        resumen=clean(fields.get("RESUMEN")),
        antecedentes=clean(fields.get("ANTECEDENTE")),
        fuentes=clean(fields.get("FUENTE")),
        concordancia=clean(fields.get("CONCORDANCIA")),
        body=clean(body) or "",
        source_url=source_url,
        sha256_raw=hashlib.sha256(page.encode("utf-8")).hexdigest(),
        redactions=redactions,
        text_source="html" if pdf_text is None else "pdf_text_layer",
        sha256_pdf=hashlib.sha256(pdf_bytes).hexdigest() if pdf_bytes else None,
    )


def residual_pii_fields(doc: DTDocument) -> list[tuple[str, str]]:
    """Return (field, match) pairs of RUT/email/phone/account that survived anonymization."""
    hits = []
    for name in ("actuacion", "materias", "resumen", "antecedentes", "fuentes", "concordancia", "body"):
        for match in residual_pii(getattr(doc, name) or ""):
            hits.append((name, match.value))
    return hits


def listing_article_ids(page: str) -> list[str]:
    """Article ids listed in the results block of a dt.gob.cl listing page, in page order."""
    start = page.find("menu-lateral recuadros")
    # Relative or /legislacion/1624/ links only: /portal/ links are site navigation.
    ids = re.findall(
        r'href="(?:https://www\.dt\.gob\.cl/legislacion/1624/)?w3-article-(\d+)\.html"',
        page[max(start, 0):],
    )
    return list(dict.fromkeys(ids))


# --------------------------------------------------------------------------- Track B gold labels
# Gold labels come from the ruling's own metadata (MATERIA, RESUMEN, FUENTES), never from the text the
# model reads (the consultation), so they are deterministic and independent of the model's input.
_ANSWER_MARKER_RE = re.compile(
    r"(?:^|(?<=[.:] ))(?:Al respecto|Sobre el particular|En respuesta|Sobre la materia|Atendido lo anterior|"
    r"En relación (?:con|a) (?:lo|su) (?:consultado|solicitado))\b|cumplo con informar",
    re.MULTILINE | re.IGNORECASE,
)
SENTIDO_LABELS = ("favorable", "desfavorable", "mixto", "abstencion", "informativo")
_ABSTENTION_RE = re.compile(
    r"se abstiene|abstenerse|no (?:le )?corresponde a (?:esta direcci[oó]n|este servicio)|"
    r"no (?:resulta|es) (?:jur[ií]dicamente )?procedente (?:emitir|pronunciarse)|"
    r"carece de competencia|no es competente|no (?:resulta|es) (?:jur[ií]dicamente )?procedente "
    r"(?:que )?(?:esta direcci[oó]n|este servicio)|no (?:procede|corresponde) (?:emitir|pronunciarse)|"
    r"tribunales de justicia",
)
_NEGATIVE_RE = re.compile(
    r"\bno (?:resultan?|es|son|se encuentran?|corresponde|procede|les? asiste|se ajustan?|"
    r"se autoriza|existe|pueden?|est[aá]n? obligad|tienen? derecho|cumple|ha lugar|se advierte)|"
    r"\bimprocedente|\bse rechaza|\bno\b[^.;]{0,40}\b(?:procedente|ajustad|conforme a derecho)",
)
_POSITIVE_RE = re.compile(
    r"\bresultan? (?:jur[ií]dicamente )?procedente|\bcorresponde\b|\bprocede\b|\bles? asiste|"
    r"\bse ajustan?\b|\bse autoriza|\bes posible|\bse encuentran? obligad|\bdeber[aá]n?\b|"
    r"\btienen? derecho|\bes (?:jur[ií]dicamente )?(?:procedente|v[aá]lid|legal|factible)|"
    r"\bse encuentran? facultad|\bpuede(?:n)?\b|\bestá(?:n)? obligad|\bha lugar",
)
_POINT_SPLIT_RE = re.compile(r"(?:(?<=[.;])\s+|\s+(?=\d\)\s)|\s+(?=\d\.\s+[A-ZÁÉÍÓÚ]))")

MATERIA_CATEGORIES = (
    ("acoso_violencia", r"acoso|violencia|ley karin|21\.643|hostigamiento"),
    ("registro_asistencia", (r"control de asistencia|registro de asistencia|sistema de registro|"
                            r"registro y control")),
    ("proteccion_maternidad", (r"maternidad|sala cuna|postnatal|prenatal|lactancia|paternidad|"
                              r"corresponsabilidad|fuero maternal|amamantar")),
    ("negociacion_colectiva", (r"negociaci[oó]n colectiva|contrato colectivo|instrumento colectivo|huelga|"
                              r"servicios m[ií]nimos|convenio colectivo|grupo negociador|pacto")),
    ("libertad_sindical", r"sindica|fuero|dirigente|antisindical|delegad|federaci[oó]n|confederaci[oó]n"),
    ("procedimiento_administrativo", (r"reposici[oó]n|jer[aá]rquico|reconsideraci[oó]n|19\.880|invalidaci[oó]n|"
                                     r"multa|fiscalizaci[oó]n|competencia")),
    ("terminacion_contrato", (r"despido|t[eé]rmino|terminaci[oó]n|desahucio|finiquito|indemnizaci[oó]n|"
                             r"necesidades de la empresa|causal")),
    ("estatutos_especiales", (r"docente|asistentes? de la educaci[oó]n|establecimiento educacional|"
                             r"estatuto de (?:atenci[oó]n primaria|salud)|19\.378|21\.109|19\.070|"
                             r"atenci[oó]n primaria|educaci[oó]n")),
    ("seguridad_salud", (r"seguridad|salud|higiene|accidente|enfermedad profesional|comit[eé] paritario|"
                        r"16\.744|riesgo|covid")),
    ("feriado_permisos", r"feriado|vacaciones|permiso"),
    ("jornada_descanso", (r"jornada|descanso|horas extraordinarias|sobretiempo|turno|domingo|festivo|"
                         r"21\.561|horario")),
    ("remuneraciones", (r"remuneraci|bono|bonificaci|gratificaci|asignaci|sueldo|semana corrida|aguinaldo|"
                       r"descuento|cotizaci|beneficio|pago|imponib")),
    ("contrato_individual", (r"contrato de trabajo|subcontrataci|servicios transitorios|teletrabajo|"
                            r"trabajo a distancia|cl[aá]usula|subordinaci|empleador|contrato individual|"
                            r"reglamento interno|trabajador")),
)
MATERIA_LABELS = (*(label for label, _ in MATERIA_CATEGORIES), "otra")
_CODE_NAMES = (
    (r"c[oó]digo del trabajo", "C_TRAB"),
    (r"c[oó]digo civil", "CC"),
    (r"c[oó]digo tributario", "DL_830"),
    (r"c[oó]digo de procedimiento civil", "CPC"),
    (r"c[oó]digo penal", "CP"),
    (r"constituci[oó]n pol[ií]tica", "CPR"),
    (r"c[oó]digo sanitario", "C_SANITARIO"),
)
_LAW_RE = re.compile(r"\bley(?:es)?\s*(?:org[aá]nica constitucional\s*)?n?[°º.]*\s*(\d{1,2})\.?(\d{3})\b", re.IGNORECASE)


def consultation_text(body: str, max_chars: int = 1800) -> str:
    """The petitioner's question: the body up to the first answer marker ("Al respecto, …")."""
    marker = _ANSWER_MARKER_RE.search(body)
    if marker and marker.start() >= 120:
        text = body[:marker.start()]
    else:
        text = "\n".join(body.split("\n")[:2])
    text = text.strip()
    if len(text) > max_chars:
        cut = text.rfind(".", 0, max_chars)
        text = text[:cut + 1 if cut > max_chars // 2 else max_chars]
    return text


def _fold(text: str) -> str:
    return " ".join(text.casefold().split())


def classify_sentido(resumen: str | None) -> str | None:
    """Polarity of the ruling from the source's own summary; ``None`` when there is no summary."""
    if not resumen:
        return None
    polarities = set()
    abstains = False
    for point in _POINT_SPLIT_RE.split(_fold(resumen)):
        if _ABSTENTION_RE.search(point):
            abstains = True
        elif _NEGATIVE_RE.search(point):
            polarities.add("desfavorable")
        elif _POSITIVE_RE.search(point):
            polarities.add("favorable")
    if len(polarities) == 2:
        return "mixto"
    if polarities:
        return polarities.pop()
    return "abstencion" if abstains else "informativo"


def classify_materia(materias: str | None, resumen: str | None = None) -> str:
    for text in (materias, resumen):
        folded = _fold(text or "")
        if not folded:
            continue
        for label, pattern in MATERIA_CATEGORIES:
            if re.search(pattern, folded):
                return label
    return "otra"


def cited_laws(text: str | None) -> list[str]:
    """Statute ids named in a text: ``LEY_21530`` for numbered laws, corpus code ids for codes."""
    folded = _fold(text or "")
    found = [f"LEY_{a}{b}" for a, b in _LAW_RE.findall(folded)]
    found += [code for pattern, code in _CODE_NAMES if re.search(pattern, folded)]
    return list(dict.fromkeys(found))
