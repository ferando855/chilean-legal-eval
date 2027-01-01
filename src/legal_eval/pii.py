"""Deterministic detection and redaction of personal data in Chilean legal text.

The scanner favours recall: over-redacting a public official's name is acceptable,
leaking a natural person's RUT, address or contact data is not. It is a gate, not a
guarantee. DT source text stays private even after redaction (docs/v3-benchmark-spec.md).
"""

from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass

RUT_RE = re.compile(r"(?<!\d)(\d{1,2}(?:\.\d{3}){2}|\d{7,8})\s*[-‐‑‒–—−]\s*([\dkK])(?!\d)")
EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
PHONE_RE = re.compile(
    r"(?<![\w.])(?:\+?56[\s.-]?)?(?:\(?(?:9|2|[3-7]\d)\)?[\s.-]?)\d{4}[\s.-]?\d{4}(?![\w.])"
)
# "domiciliado en calle Los Aromos N° 1234", "con domicilio en Avenida Matta 550, depto. 12"
ADDRESS_RE = re.compile(
    r"\b(?:calle|avenida|av(?:da)?\.|pasaje|psje\.|camino|villa|población|poblacion|block|"
    r"domicili(?:o|ad[ao]s?)\s+(?:en|especial en)|direcci[oó]n\s*:)"
    r"\s+[A-ZÁÉÍÓÚÑ0-9][\wÁÉÍÓÚÑáéíóúñ.]+(?:\s+(?!n[°º.]?\s*\d)[A-ZÁÉÍÓÚÑ0-9][\wÁÉÍÓÚÑáéíóúñ.]+){0,6}"
    r"(?:\s*(?:,\s*)?(?:n[°º.]?|número|#)\s*\d+[\w-]*)?"
    # "depto. 12" is an address; "Departamento de Inspección" is an office.
    r"|\b(?:depto\.?|departamento|oficina|of\.)\s*(?:n[°º.]?\s*)?\d+[\w-]*",
    re.IGNORECASE,
)
ACCOUNT_RE = re.compile(r"\b(?:cuenta\s+(?:corriente|vista|de\s+ahorro|rut)|cta\.?\s*cte\.?)\s*(?:n[°º.]?\s*)?[\d-]{6,}", re.IGNORECASE)
PLATE_RE = re.compile(r"\b[A-Z]{2}[\s.-]?[A-Z]{2}[\s.-]?\d{2}\b|\b[A-Z]{2}[\s.-]?\d{4}\b")
_NAME_TOKEN = r"[A-ZÁÉÍÓÚÑ][a-záéíóúñü]+(?:-[A-ZÁÉÍÓÚÑ][a-záéíóúñü]+)?"
_UPPER_TOKEN = r"[A-ZÁÉÍÓÚÑ]{2,}"
_CONNECTOR = r"(?:\s+(?:de\s+la|de\s+los|del|de|y)\s+|\s+)"
# Honorific (any case: "Sr.", "Doña", "DON") or lower-case role followed by capitalised name tokens.
# Capitalised roles stay out: "Sindicato de Trabajadores Xyz" names an organisation, not a person.
HONORIFIC_NAME_RE = re.compile(
    rf"\b(?:(?i:don|doña|sr\.|sra\.|srta\.|señor|señora|señorita)|recurrente|recurrido|requirente|"
    rf"demandante|demandado|demandada|imputado|imputada|querellante|víctima|victima|trabajador(?:a|es|as)?|"
    rf"denunciante|denunciado|denunciada|reclamante|solicitante|abogado|abogada|testigo|perito|"
    rf"docentes?|funcionari[oa]s?|profesor(?:a|es|as)?)\s+"
    # Up to eight tokens so that "Ana Soto Díaz y María Rojas Pino" is covered as one span.
    rf"(?P<name>{_NAME_TOKEN}(?:{_CONNECTOR}{_NAME_TOKEN}){{1,7}}|{_UPPER_TOKEN}(?:{_CONNECTOR}{_UPPER_TOKEN}){{1,7}})",
)
# A sole trader named as an employer: "la empresa Juan Andrés Pérez Soto (Agro Pérez)". Exactly four
# capitalised tokens without connectors (two given names, two surnames); company names rarely fit that shape
# and are filtered through _INSTITUTION_WORDS anyway.
SOLE_TRADER_RE = re.compile(
    rf"\b(?i:empresa|empleador|empleadora)\s+(?P<name>{_NAME_TOKEN}(?:\s+{_NAME_TOKEN}){{3}})(?![\w ]*[A-ZÁÉÍÓÚÑ])"
)
# Caratulas: "PÉREZ GONZÁLEZ CON BANCO DE CHILE", "Pérez con Fisco".
CARATULA_RE = re.compile(
    rf"(?P<name>(?:{_UPPER_TOKEN}|{_NAME_TOKEN})(?:\s+(?:{_UPPER_TOKEN}|{_NAME_TOKEN})){{0,3}})\s+(?:con|CON)\s+"
    rf"(?P<other>(?:{_UPPER_TOKEN}|{_NAME_TOKEN})(?:\s+(?:{_UPPER_TOKEN}|{_NAME_TOKEN})){{0,3}})"
)
# Institutional words that make a capitalised run an organisation, not a person.
_INSTITUTION_WORDS = {
    "viña", "fisco", "banco", "servicio", "ministerio", "municipalidad", "ilustre", "corte", "tribunal", "juzgado",
    "superintendencia", "dirección", "direccion", "instituto", "universidad", "sociedad", "compañía",
    "compania", "empresa", "corporación", "corporacion", "fundación", "fundacion", "consejo", "contraloría",
    "contraloria", "tesorería", "tesoreria", "isapre", "afp", "s.a.", "spa", "ltda", "limitada", "estado",
    "chile", "república", "republica", "gobierno", "hospital", "clínica", "clinica", "subsecretaría",
    "subsecretaria", "gendarmería", "gendarmeria", "carabineros", "policía", "policia", "ejército", "ejercito",
    "armada", "fuerza", "aérea", "aerea", "codelco", "enap", "sernac", "sii", "inspección", "inspeccion",
    "comisión", "comision", "agencia", "administradora", "inmobiliaria", "constructora", "comercial",
    "transportes", "inversiones", "servicios", "asociación", "asociacion", "sindicato", "cooperativa",
    "colegio", "liceo", "escuela", "junta", "gobernación", "gobernacion", "intendencia", "región", "region",
    "seremi", "defensoría", "defensoria", "fiscalía", "fiscalia", "registro", "conservador",
    "notaría", "notaria", "constitucional", "suprema", "apelaciones", "ambiental", "libre",
    "competencia", "trabajo", "familia", "garantía", "garantia", "oral", "penal", "civil", "letras",
    "metro", "entel", "movistar", "claro", "falabella", "ripley", "paris", "cencosud", "walmart", "lider",
    "aguas", "enel", "chilectra", "esval", "essbio", "cge", "latam", "sky", "bci", "santander", "itaú", "itau",
    "scotiabank", "bancoestado", "coopeuch", "provida", "habitat", "cuprum", "capital", "modelo", "planvital",
    # Legal instruments and common capitalised words that precede "con" in ordinary prose.
    "decreto", "ley", "resolución", "resolucion", "oficio", "circular", "dictamen", "ordinario", "código",
    "codigo", "reglamento", "convenio", "contrato", "acuerdo", "sistema", "artículo", "articulo", "norma",
    "conforme", "relación", "relacion", "cumplimiento", "presentación", "presentacion", "departamento",
    "unidad", "división", "division", "jefe", "jefa", "director", "directora", "subdirección", "subdireccion",
    "uno", "fonasa", "banmédica", "banmedica", "colmena", "consalud", "cruz", "blanca", "vida", "tres", "nueva",
    "masvida", "minvu", "serviu", "conaf", "sag", "sernapesca", "directemar", "dga", "sma", "sea", "tdlc", "fne",
    "cmf", "svs", "sbif", "suseso", "inp", "ips", "ine", "junaeb", "junji", "senda", "sename", "mejor", "niñez",
    # Public offices addressed with an honorific ("Sr. Subsecretario de Previsión Social").
    "subsecretario", "secretario", "secretaria", "prosecretario", "asesor", "asesora",
    "inspector", "inspectora", "ministro", "ministra", "fiscal", "coordinador", "coordinadora", "encargado",
    "encargada", "previsión", "prevision", "social", "scuola",
}

# Compound names, including mixed-case signatures and line breaks in PDF text.
_CAP = rf"(?:{_NAME_TOKEN}|{_UPPER_TOKEN})\b"
BARE_NAME_RE = re.compile(
    rf"\b(?P<name>{_CAP}(?:(?:\s+(?:de la|de los|del|de))?\s+{_CAP}){{1,6}})"
)
# Positions and institutions can be adjacent to a name. Do not veto the name
# because a word elsewhere in the same run is institutional.
_POSITION = (
    r"(?:abogad[oa]|director(?:a)?|subdirector(?:a)?|jef[ea]|inspector(?:a)?|"
    r"encargad[oa]|coordinador(?:a)?|representante|president[ea]|secretari[oa])"
)
SIGNATURE_RE = re.compile(
    r"(?m)(?:^|(?<=[.!?]))[ \t]*(?:(?i:saluda(?:n)?\b|(?:le|les|lo|la) saluda\b|atentamente\b|"
    r"sin otro particular\b|firmad[oa] (?:electr[oó]nica|digital)mente\b|"
    r"por orden (?:de la |del )?director(?:a)?\b|distribuci[oó]n\s*:)"
    # Some articles end with the signatory and role, without a farewell.
    rf"|{_CAP}(?:{_CONNECTOR}{_CAP}){{1,5}}[, .–-]*\s*\n\s*(?i:{_POSITION})\b(?=[\s\S]{{0,700}}\Z))"
    r"[\s\S]*"
)
SIGNED_NAME_RE = re.compile(
    rf"\b(?P<name>{_CAP}(?:{_CONNECTOR}{_CAP}){{1,5}}?)"
    rf"(?=[, .\s–-]+(?i:{_POSITION})\b)"
)
_NUMBER = r"(?:n(?:[.°ºo]|[uú]m(?:ero)?\.?)*[. :°º]*)?"
_DASH = r"[-/‐‑‒–—−]"
CASE_RE = re.compile(
    rf"\b(?:r\s*\.?\s*i\s*\.?\s*t|r\s*\.?\s*u\s*\.?\s*c|rol(?:\s+(?:de\s+)?ingreso)?|"
    rf"causa|expediente)(?=[.\s:#0-9-]|n[°º.])[.\s:#-]*{_NUMBER}(?:[a-z]{{1,4}}\s*{_DASH}?\s*)?"
    rf"\d[\d.]*(?:\s*{_DASH}\s*[\dk]+)*"
    rf"|\b[a-z]{{1,3}}\s*{_DASH}\s*\d{{1,8}}\s*{_DASH}\s*\d{{4}}\b"
    r"|\b(?:[A-Z]\d{4,8}\s*/\s*\d{4}|E\.?\s*\d{4,8}\s*\(\d+\)\s*\d{4})(?!\d)",
    re.IGNORECASE,
)
SOURCE_RE = re.compile(r"(?:https?://|www\.|w3-article-|articles-\d+_recurso_)\S+", re.I)
RESIDENCE_RE = re.compile(
    r"\b(?:(?!(?i:rut|run|ley|decreto|resolución|dictamen|ordinario|artículo|oficio|ord)\b)"
    r"[A-ZÁÉÍÓÚÑ][\w.-]+[ \t]+){1,5}(?i:n[º°.]|número|#)\s*\d+[\w-]*"
)
PLACEHOLDERS = {
    "rut": "[RUT]", "email": "[CORREO]", "phone": "[TELÉFONO]", "address": "[DOMICILIO]",
    "account": "[CUENTA]", "plate": "[PATENTE]", "person": "[PERSONA]",
    "case": "[EXPEDIENTE]", "signature": "[FIRMA]", "source": "[ENLACE]",
}


@dataclass(frozen=True, slots=True)
class PIIMatch:
    kind: str
    start: int
    end: int
    value: str


def rut_check_digit(body: str) -> str:
    total, factor = 0, 2
    for digit in reversed(body):
        total += int(digit) * factor
        factor = 2 if factor == 7 else factor + 1
    remainder = 11 - total % 11
    return {11: "0", 10: "K"}.get(remainder, str(remainder))


def is_valid_rut(raw: str) -> bool:
    match = RUT_RE.fullmatch(raw.strip())
    if not match:
        return False
    body = match[1].replace(".", "")
    return rut_check_digit(body) == match[2].upper()


def _is_institution(name: str) -> bool:
    words = {word.lower().strip(".,") for word in name.split()}
    return bool(words & _INSTITUTION_WORDS)


def find_pii(text: str, *, include_names: bool = True) -> list[PIIMatch]:
    """Return non-overlapping matches, longest first at equal start offsets."""
    found: list[PIIMatch] = []
    for kind, pattern in (
        ("rut", RUT_RE), ("email", EMAIL_RE), ("account", ACCOUNT_RE), ("phone", PHONE_RE),
        ("address", ADDRESS_RE), ("plate", PLATE_RE), ("address", RESIDENCE_RE),
        ("case", CASE_RE), ("signature", SIGNATURE_RE), ("source", SOURCE_RE),
    ):
        for match in pattern.finditer(text):
            if kind == "phone" and RUT_RE.match(text, match.start()):
                continue
            if kind == "plate" and not re.search(r"\d", match[0]):
                continue
            found.append(PIIMatch(kind, match.start(), match.end(), match[0]))
    if include_names:
        for match in SIGNED_NAME_RE.finditer(text):
            found.append(PIIMatch("person", match.start("name"), match.end("name"), match["name"]))
        for pattern in (HONORIFIC_NAME_RE, SOLE_TRADER_RE, CARATULA_RE, BARE_NAME_RE):
            for match in pattern.finditer(text):
                for group in ("name", "other"):
                    if group in pattern.groupindex and match[group] and not _is_institution(match[group]):
                        found.append(PIIMatch("person", match.start(group), match.end(group), match[group]))
    found.sort(key=lambda m: (m.start, -(m.end - m.start)))
    kept: list[PIIMatch] = []
    for match in found:
        if kept and match.start < kept[-1].end:
            # Redact the union. Dropping a partial overlap can leave a surname or RUT suffix.
            previous = kept[-1]
            if match.end > previous.end:
                kept[-1] = PIIMatch(previous.kind, previous.start, match.end, text[previous.start:match.end])
            continue
        kept.append(match)
    return kept


def redact(text: str, *, include_names: bool = True, known_names: tuple[str, ...] = ()) -> tuple[str, Counter[str]]:
    """Replace personal data with typed placeholders; also every occurrence of known names."""
    counts: Counter[str] = Counter()
    for name in sorted({n for n in known_names if len(n) > 3}, key=len, reverse=True):
        text, hits = re.subn(rf"(?<!\w){re.escape(name)}(?!\w)", PLACEHOLDERS["person"], text, flags=re.IGNORECASE)
        counts["person"] += hits
    pieces = []
    cursor = 0
    for match in find_pii(text, include_names=include_names):
        pieces.append(text[cursor:match.start])
        pieces.append(PLACEHOLDERS[match.kind])
        counts[match.kind] += 1
        cursor = match.end
    pieces.append(text[cursor:])
    return "".join(pieces), counts


def residual_pii(text: str) -> list[PIIMatch]:
    """Fail closed on all supported categories, including names and indirect identifiers."""
    return find_pii(text)
