"""Ingest official Chilean statutes and editorial notes from BCN / LeyChile."""

from __future__ import annotations

import gzip
import hashlib
import json
import re
import time
import unicodedata
from collections import Counter
from collections.abc import Iterator
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Any

import httpx
from bs4 import BeautifulSoup, Tag

from legal_eval.catalog import STATUTES

BCN_CODES: dict[str, dict[str, Any]] = {
    "CC": {
        "id_norma": 172986,
        "name": "Código Civil (DFL 1, 2000)",
        "permanent_container_id": 8717776,
        "root_match": "texto refundido, coordinado y sistematizado del código civil",
    },
    "CPC": {
        "id_norma": 22740,
        "name": "Código de Procedimiento Civil (Ley 1552)",
        "excluded_structure_ids": {8767314},  # Ley aprobatoria, fuera del Código.
        "root_prefixes": ("libro ",),
    },
    "COT": {
        "id_norma": 25563,
        "name": "Código Orgánico de Tribunales (Ley 7421)",
        "root_prefixes": ("titulo ",),
    },
    "LEY_20886": {
        "id_norma": 1085545,
        "name": "Ley 20.886 sobre Tramitación Electrónica",
        "root_heading": "titulo i",
        "excluded_structure_ids": {9657743},  # Título II, modificatorio.
    },
    "LEY_18092": {
        "id_norma": 29517,
        "name": "Ley 18.092 sobre Letra de Cambio y Pagaré",
        "root_prefixes": ("titulo ",),
    },
    "LEY_18101": {
        "id_norma": 29526,
        "name": "Ley 18.101 sobre Arrendamiento de Predios Urbanos",
        "root_prefixes": ("titulo ",),
    },
    "C_AGUAS": {
        "id_norma": 5605,
        "name": "Código de Aguas",
        "root_prefixes": ("libro ",),
    },
    "C_COM": {
        "id_norma": 1974,
        "name": "Código de Comercio",
        "root_prefixes": ("titulo preliminar", "libro "),
        # Libro IV preserves its own article sequence starting again at 1.
        "uid_scopes": {"libro iv": "libro-iv/"},
    },
    "C_TRAB": {
        "id_norma": 207436,
        "name": "Código del Trabajo",
        "root_prefixes": ("titulo preliminar", "libro "),
    },
    "LEY_19968": {
        "id_norma": 229557,
        "name": "Ley 19.968 sobre Tribunales de Familia",
        "root_prefixes": ("titulo ",),
    },
    # --- v3 expansion: constitutional, criminal and high-volume special statutes ---
    "CPR": {
        "id_norma": 242302,
        "name": "Constitución Política de la República (DTO 100, 2005)",
        "root_prefixes": ("capitulo ",),
    },
    "CP": {
        "id_norma": 1984,
        "name": "Código Penal",
        "root_prefixes": ("libro ",),
        # Headings such as "ART. 32. BIS" or "ART. 161 - A." are irregular: number from estructura.
        "numbers_from_estructura": True,
    },
    "CPP": {
        "id_norma": 176595,
        "name": "Código Procesal Penal (Ley 19.696)",
        "root_prefixes": ("libro ",),
    },
    "LEY_19496": {
        "id_norma": 61438,
        "name": "Ley 19.496 sobre Protección de los Derechos de los Consumidores",
        "root_prefixes": ("t i t u l o ", "titulo "),
    },
    "LEY_18287": {
        "id_norma": 29705,
        "name": "Ley 18.287 sobre Procedimiento ante los Juzgados de Policía Local",
        "root_prefixes": ("titulo ",),
    },
    "LEY_20720": {
        "id_norma": 1058072,
        "name": "Ley 20.720 de Reorganización y Liquidación de Empresas y Personas",
        "root_prefixes": ("capitulo ",),
        "excluded_structure_ids": {9399082},  # Capítulo X, modificaciones a otras leyes.
    },
    "LEY_19880": {
        "id_norma": 210676,
        "name": "Ley 19.880 de Bases de los Procedimientos Administrativos",
        "root_prefixes": ("capitulo ",),
    },
    "DL_830": {
        "id_norma": 6374,
        "name": "Código Tributario (DL 830, 1974)",
        "permanent_container_id": 8573315,
        "root_match": "apruebase el siguiente texto del codigo tributario",
    },
    "LEY_14908": {
        # Texto refundido fijado por el artículo 7° del DFL 1 de 2000, el mismo decreto del CC.
        "id_norma": 172986,
        "name": "Ley 14.908 sobre Abandono de Familia y Pago de Pensiones Alimenticias (DFL 1, 2000)",
        "permanent_container_id": 8720734,
        "root_match": "sobre abandono de familia y pago de pensiones alimenticias",
    },
    "LEY_19947": {
        "id_norma": 225128,
        "name": "Ley 19.947 de Matrimonio Civil",
        "permanent_container_id": 8650887,
        "root_match": "sustituyese la ley de matrimonio civil",
    },
    "LEY_17322": {
        "id_norma": 28919,
        "name": "Ley 17.322 sobre Cobranza Judicial de Cotizaciones de Seguridad Social",
        "root_prefixes": (),
        "numbers_from_estructura": True,  # "Artículo 22° a)." headings.
    },
}
V3_CODES = ("CPR", "CP", "CPP", "LEY_19496", "LEY_18287", "LEY_20720", "LEY_19880", "DL_830", "LEY_14908", "LEY_19947", "LEY_17322")

BCN_PROFILES = {
    "civil-core": ("CC", "CPC", "COT"),
    "sprint2": tuple(code for code in BCN_CODES if code not in V3_CODES),
    "full": tuple(BCN_CODES),
}
CORPUS_FILENAME = "corpus_articles.jsonl"

ARTICLE_DIGITS = r"\d+(?:\.\d{3})*"
ARTICLE_LETTERS = r"[a-zñ]{1,2}"
ARTICLE_DASH = r"[-‐‑‒–—−]"
LATIN_SUFFIX = r"(?:bis|ter|qu[aá]ter|quinquies|sexies|septies|octies|nonies|decies)"
ARTICLE_SUFFIX_SEPARATOR = rf"(?:[^\S\n]*{ARTICLE_DASH}[^\S\n]*|[^\S\n]+)"
ARTICLE_HEADER_RE = re.compile(
    r"^\s*[\x22“]?(?:Art\.[ \t]*|Art(?:[íi]culo)?[ \t]+)"
    rf"(?P<num>{ARTICLE_DIGITS}(?:{ARTICLE_DASH}(?:\d+|"
    rf"{ARTICLE_LETTERS}(?=[ \t]*[.°º:\-–)]|[ \t]+(?:{LATIN_SUFFIX})\b)))?|final|[uú]nico)"
    r"(?:\.?[°º]|\.o(?=[\s.\-–:]|$))?"
    r"(?:[ \t]*(?P<suffix>"
    rf"{LATIN_SUFFIX}"
    r"(?:[ \t]+\d+(?:[ \t]+[a-zñ](?=[ \t]*[.°º:\-–)]))?"
    rf"|[ \t]+{ARTICLE_LETTERS}(?:[ \t]+{LATIN_SUFFIX})?(?=[ \t]*[.°º:\-–)]))?"
    rf"|{ARTICLE_LETTERS}(?=[ \t]*[.\-–:)])))?"
    r"(?:[ \t]*[.\-–°º:]+\s*|\s+|$)",
    re.IGNORECASE,
)
HIST_NUM_RE = re.compile(r"^\s*\(\d+(?:\s+bis)?\)\s*\.?\s*", re.IGNORECASE)
TRANSITORY_HEADING_RE = re.compile(r"^(?:(?:articulos?|disposiciones|titulo)\s+)?transitori[oa]s?\b")
NOTE_LABEL_RE = re.compile(r"^nota\b", re.IGNORECASE)
# These are BCN placeholders, including when a numbered item shares a line.
_REVOCATION_WORD = r"(?:derogad[oa]s?|suprimid[oa]s?|eliminad[oa]s?)"
_REVOCATION_RE = re.compile(
    r"(?:^|(?<=[.;]))[ \t]*[\[({]?[ \t]*"
    r"(?:(?:\(?(?:\d+(?:\.?[°ºªo])?|[a-zñ])[.)°ºª]+|"
    r"(?:inciso|numeral|letra)(?:[ \t]+(?:\d+[°º]?|[a-z]+))?[.:]?)\s+)?"
    rf"{_REVOCATION_WORD}(?=[ \t]*(?:[.,;\])}}]|$))[ \t]*[.,;\])}}]*",
    re.IGNORECASE | re.MULTILINE,
)
_INCISO_NUMBER = {
    "primero": 1, "segundo": 2, "tercero": 3, "cuarto": 4, "quinto": 5,
    "sexto": 6, "septimo": 7, "octavo": 8, "noveno": 9, "decimo": 10,
}
_NOTE_REPEALED_INCISO_RE = re.compile(
    r"\b(?:deroga|suprime|elimina) el inciso (?P<number>\d+[°º]?|[a-z]+) "
    r"(?:de (?:la presente|esta) norma|de (?:este|el presente) articulo)\b"
)


@dataclass(slots=True)
class LegalArticle:
    uid: str
    code: str
    article_num: str
    order_idx: int
    id_parte: int | None
    hierarchy: list[str]
    text: str
    url_bcn: str
    fuero: str
    status: str
    editorial_notes: list[str]
    repealed_inciso_notes: dict[str, str] = field(default_factory=dict)


def _fold(text: str) -> str:
    decomposed = unicodedata.normalize("NFKD", text.lower()).replace("n\u0303", "ñ")
    return "".join(char for char in decomposed if not unicodedata.combining(char))


def normalize_article_num(raw_num: str, suffix: str | None = None) -> str:
    """Normalize numbers like '1.683', '18-A', '129 bis 1 A', or 'Final'."""
    num = _fold(re.sub(ARTICLE_DASH, "-", raw_num.strip().replace(".", "")))
    suffix = _fold(" ".join(suffix.split())) if suffix else ""
    return f"{num} {suffix}" if suffix else num


def article_number_key(number: str) -> str:
    """Compare numbers across separator variants while retaining official UIDs."""
    return " ".join(re.sub(ARTICLE_DASH, " ", normalize_article_num(number)).split())


def subpart_repealed(text: str) -> bool:
    return bool(_REVOCATION_RE.match(text))


def _repealed_inciso_notes(notes: list[str], body: str) -> dict[str, str]:
    """Recognize explicit self-references to incisos removed from the consolidated text."""
    # A note alone cannot identify which surviving paragraph occupied a historical
    # position. Only record numbers beyond the divisions visible in the current text.
    visible_count = len(body.strip().splitlines())
    result = {}
    for note in notes:
        if not NOTE_LABEL_RE.match(note):
            continue
        for match in _NOTE_REPEALED_INCISO_RE.finditer(_fold(note)):
            raw = match["number"].rstrip("º°")
            number = int(raw) if raw.isdecimal() else _INCISO_NUMBER.get(raw, 0)
            if number > visible_count:
                result[str(number)] = note
    return result


def _note_text(tag: Tag) -> str:
    return " ".join(tag.get_text(" ", strip=True).split())


def _parse_bcn_html(raw_html: str, linked_notes: dict[str, str]) -> tuple[str, list[str]]:
    if not raw_html:
        return "", []

    soup = BeautifulSoup(raw_html, "lxml")
    notes: list[str] = []
    for tag in soup.select("span.n, .np, .rnp, a"):
        if tag.parent is None:
            continue
        classes = tag.get("class", [])
        value = _note_text(tag)
        if "rnp" in classes:
            anchor = tag.find("a", href=True)
            href = anchor["href"] if anchor else ""
            value = linked_notes.get(href, value)
        elif tag.name == "a":
            href = tag.get("href", "")
            if href not in linked_notes and not NOTE_LABEL_RE.match(value):
                continue
            value = linked_notes.get(href, value)
        if value:
            notes.append(value)
        # BCN inserts these elements even between two letters of the same word.
        tag.decompose()

    for br in soup.find_all("br"):
        br.replace_with("\n")
    paragraphs = soup.select("div.p") or [soup]
    lines = [
        " ".join(line.split())
        for paragraph in paragraphs
        for line in paragraph.get_text().splitlines()
    ]
    return "\n".join(line for line in lines if line), list(dict.fromkeys(notes))


def clean_bcn_html(raw_html: str) -> str:
    """Extract text without the inline markers and editorial note blocks."""
    return _parse_bcn_html(raw_html, {})[0]


def _iter_nodes(nodes: list[dict[str, Any]]) -> Iterator[dict[str, Any]]:
    for node in nodes:
        yield node
        yield from _iter_nodes(node.get("h") or [])


def _index_note_targets(nodes: list[dict[str, Any]]) -> dict[str, str]:
    notes: dict[str, str] = {}
    for node in _iter_nodes(nodes):
        raw_html = node.get("t") or ""
        if "np" in raw_html:
            for note in BeautifulSoup(raw_html, "lxml").select(".np[id]"):
                notes[f"#{note['id']}"] = _note_text(note)
    return notes


def _heading_key(text: str) -> str:
    return _fold(text.lstrip('"“').lstrip())


def select_root_nodes(code: str, html_nodes: list[dict[str, Any]]) -> list[dict[str, Any]]:
    spec = BCN_CODES[code]
    root_match = spec.get("root_match")
    if root_match:
        needle = _fold(root_match)
        for node in html_nodes:
            if node.get("h") and needle in _heading_key(clean_bcn_html(node.get("t") or "")):
                return node["h"]
        raise ValueError(f"Could not find root container section '{needle}' for {code}")

    heading = spec.get("root_heading")
    prefixes = spec.get("root_prefixes", ())
    selected: list[dict[str, Any]] = []
    for node in html_nodes:
        text = _heading_key(clean_bcn_html(node.get("t") or ""))
        if node.get("i") in spec.get("excluded_structure_ids", ()):
            continue
        if heading:
            if text.partition("\n")[0].rstrip(".: ") == heading:
                selected.append(node)
        elif text.startswith(prefixes) or ARTICLE_HEADER_RE.match(text):
            selected.append(node)
    if not selected:
        raise ValueError(f"No root sections matched {heading or prefixes} for {code}")
    return selected


def article_status(body: str) -> str:
    remainder, removed = _REVOCATION_RE.subn("", body)
    if not remainder.strip(" \n\t."):
        return "derogado"
    return "parcialmente_derogado" if removed else "vigente"


def permanent_structure_ids(code: str, structure: list[dict[str, Any]]) -> set[int]:
    """Read the permanent article identities independently of BCN's HTML headings."""
    spec = BCN_CODES[code]
    if container_id := spec.get("permanent_container_id"):
        container = next((node for node in structure if node["i"] == container_id), {})
        structure = container.get("h") or []
    excluded = spec.get("excluded_structure_ids", ())

    def collect(nodes: list[dict[str, Any]]) -> Iterator[int]:
        for node in nodes:
            label = _heading_key(node.get("n", "").strip())
            if (
                node["i"] in excluded
                or TRANSITORY_HEADING_RE.match(label)
                or (node.get("t") == 6 and re.search(r"\btransitori[oa]s?$", label))
            ):
                continue
            if node.get("t") == 6:  # BCN structure node type for articles.
                yield node["i"]
            yield from collect(node.get("h") or [])

    return set(collect(structure))


_ESTRUCTURA_ARTICLE_RE = re.compile(r"^\s*art[íi]culo\s+(?P<num>.+?)\s*$", re.IGNORECASE)


def estructura_article_numbers(structure: list[dict[str, Any]]) -> dict[int, str]:
    """Official article labels from BCN's structure tree ("Artículo 32 BIS" -> "32 bis")."""
    numbers: dict[int, str] = {}

    def walk(nodes: list[dict[str, Any]]) -> None:
        for node in nodes:
            if node.get("t") == 6 and (match := _ESTRUCTURA_ARTICLE_RE.match(node.get("n") or "")):
                # BCN labels carry stray spaces, closing parentheses ("483 a)") and the
                # misspelling "quárter" for "quater".
                number = normalize_article_num(" ".join(match["num"].replace(")", " ").split()))
                numbers[node["i"]] = re.sub(r"\bquarter\b", "quater", number)
            walk(node.get("h") or [])

    walk(structure)
    return numbers


def _extract_articles_from_nodes(
    code: str,
    nodes: list[dict[str, Any]],
    hierarchy: list[str],
    out: list[LegalArticle],
    linked_notes: dict[str, str],
    uid_scope: str,
    official_numbers: dict[int, str] | None = None,
) -> None:
    spec = BCN_CODES[code]
    for node in nodes:
        text, notes = _parse_bcn_html(node.get("t") or "", linked_notes)
        heading = _heading_key(text)
        if TRANSITORY_HEADING_RE.match(heading):
            continue

        match = ARTICLE_HEADER_RE.match(text)
        children = node.get("h") or []
        next_hierarchy = hierarchy
        if match:
            body = HIST_NUM_RE.sub("", text[match.end():], count=1)
            if TRANSITORY_HEADING_RE.match(_fold(body)):
                continue
            num = normalize_article_num(match["num"], match["suffix"])
            if official_numbers and node.get("i") in official_numbers:
                num = official_numbers[node["i"]]
            repealed_inciso_notes = _repealed_inciso_notes(notes, body)
            status = article_status(body)
            if status == "vigente" and repealed_inciso_notes:
                status = "parcialmente_derogado"
            id_parte = node.get("i")
            url = f"https://www.bcn.cl/leychile/navegar?idNorma={spec['id_norma']}"
            if id_parte is not None:
                url += f"&idParte={id_parte}"
            out.append(
                LegalArticle(
                    uid=f"{code}:{uid_scope}{num}",
                    code=code,
                    article_num=num,
                    order_idx=len(out),
                    id_parte=id_parte,
                    hierarchy=list(hierarchy),
                    text=text,
                    url_bcn=url,
                    fuero=STATUTES[code]["fuero"],
                    status=status,
                    editorial_notes=notes,
                    repealed_inciso_notes=repealed_inciso_notes,
                )
            )
        elif children and 0 < len(text) <= 260:
            label = text.replace("\n", " — ")
            next_hierarchy = [*hierarchy, label if len(label) <= 160 else label[:157] + "..."]
        if children:
            _extract_articles_from_nodes(
                code, children, next_hierarchy, out, linked_notes, uid_scope, official_numbers,
            )


def parse_norma_json(code: str, payload: dict[str, Any]) -> list[LegalArticle]:
    html_nodes = payload.get("html") or []
    roots = select_root_nodes(code, html_nodes)
    linked_notes = _index_note_targets(html_nodes)
    scopes = BCN_CODES[code].get("uid_scopes", {})
    official_numbers = (
        estructura_article_numbers(payload.get("estructura") or [])
        if BCN_CODES[code].get("numbers_from_estructura") else None
    )
    raw_articles: list[LegalArticle] = []
    for root in roots:
        uid_scope = ""
        if scopes:
            heading = _heading_key(clean_bcn_html(root.get("t") or "")).partition("\n")[0]
            uid_scope = scopes.get(heading, "")
        _extract_articles_from_nodes(code, [root], [], raw_articles, linked_notes, uid_scope, official_numbers)

    dedup: dict[str, LegalArticle] = {}
    collisions: list[tuple[str, int | None, int | None]] = []
    for art in raw_articles:
        prev = dedup.get(art.uid)
        if prev is None:
            dedup[art.uid] = art
        elif prev.id_parte != art.id_parte:
            collisions.append((art.uid, prev.id_parte, art.id_parte))
        else:
            selected = art if len(art.text) > len(prev.text) else prev
            selected.order_idx = prev.order_idx
            selected.editorial_notes = list(dict.fromkeys(prev.editorial_notes + art.editorial_notes))
            dedup[art.uid] = selected

    if collisions:
        sample = ", ".join(f"{u} ({p1} vs {p2})" for u, p1, p2 in collisions[:8])
        raise ValueError(
            f"Article UID collision across distinct BCN id_parte nodes in {code} "
            f"({len(collisions)} total): {sample}"
        )

    expected_ids = permanent_structure_ids(code, payload.get("estructura") or [])
    actual_ids = {article.id_parte for article in dedup.values()}
    if not expected_ids or actual_ids != expected_ids or len(actual_ids) != len(dedup):
        raise ValueError(
            f"BCN estructura mismatch for {code}: "
            f"missing idParte={sorted(expected_ids - actual_ids)}, "
            f"unexpected idParte={sorted(actual_ids - expected_ids, key=str)}"
        )

    ordered = sorted(dedup.values(), key=lambda article: article.order_idx)
    for idx, art in enumerate(ordered):
        art.order_idx = idx
    return ordered


def verify_sentinels(articles: list[LegalArticle], profile: str) -> None:
    """Fail before publishing a corpus with missing or misparsed sentinel articles."""
    codes = BCN_PROFILES[profile]
    by_uid = {article.uid: article for article in articles}
    if len(by_uid) != len(articles):
        raise ValueError("Duplicate article UIDs in corpus")
    if {article.code for article in articles} != set(codes):
        raise ValueError(f"Unexpected corpus codes for profile {profile}")

    expected = {
        "CC:945": "derogado",
        "CC:1792": "vigente",
        "CC:1792-8": "vigente",
        "CPC:680": "parcialmente_derogado",
        "COT:323 bis a": "derogado",
        "C_AGUAS:56": "vigente",
        "LEY_18092:98": "vigente",
        "LEY_18092:107": "vigente",
        "LEY_20886:2": "vigente",
        "LEY_18101:18-a": "vigente",
        "C_COM:1": "vigente",
        "C_COM:final": "vigente",
        "C_COM:libro-iv/1": "derogado",
        "C_TRAB:159": "vigente",
        "C_TRAB:446": "vigente",
        "LEY_19968:8": "vigente",
        "CPR:20": "vigente",
        "CPR:112": "derogado",
        "CP:391": "vigente",
        "CP:32 bis": "vigente",  # irregular heading "ART. 32. BIS", numbered from estructura
        "CP:161 a": "vigente",
        "CPP:372": "vigente",
        "LEY_19496:3": "vigente",
        "LEY_18287:32": "vigente",
        "LEY_20720:117": "vigente",
        "LEY_19880:59": "vigente",
        "DL_830:124": "vigente",
        "LEY_14908:3": "vigente",
        "LEY_19947:55": "vigente",
        "LEY_17322:22 a": "vigente",
    }
    for uid, status in expected.items():
        if uid.partition(":")[0] in codes and (uid not in by_uid or by_uid[uid].status != status):
            raise ValueError(f"BCN sentinel {uid} is missing or does not have status {status}")

    cc = by_uid["CC:1792"]
    hyphen = by_uid["CC:1792-8"]
    if cc.id_parte == hyphen.id_parte or cc.text == hyphen.text:
        raise ValueError("BCN sentinels CC:1792 and CC:1792-8 must be distinct articles")

    cpc = by_uid["CPC:680"]
    if (
        "que concede" not in cpc.text
        or "hacer cegar" not in cpc.text
        or "queNOTA" in cpc.text
        or not any("56 del Código de Aguas" in note for note in cpc.editorial_notes)
    ):
        raise ValueError("BCN sentinel CPC:680 has misparsed editorial notes")

    if "LEY_14908" in codes and "CC" in codes:
        # Both come from DFL 1 of 2000: they must be disjoint containers of the same decree.
        cc_ids = {a.id_parte for a in articles if a.code == "CC"}
        if cc_ids & {a.id_parte for a in articles if a.code == "LEY_14908"}:
            raise ValueError("LEY_14908 and CC share BCN idParte nodes")

    if profile == "full":
        trial_articles = {a.article_num for a in articles if a.code == "LEY_20886"}
        if trial_articles != {str(num) for num in range(1, 12)}:
            raise ValueError("LEY_20886 must contain exactly the eleven articles of Título I")


def read_corpus(codes_dir: Path) -> tuple[Path, dict[str, Any], list[dict[str, Any]]]:
    """Read and validate the exact corpus published by the manifest."""
    manifest = json.loads((codes_dir / "manifest.json").read_text(encoding="utf-8"))
    filename = manifest.get("corpus_file")
    if (
        not isinstance(filename, str)
        or Path(filename).name != filename
        or not filename.endswith((".jsonl", ".jsonl.gz"))
    ):
        raise ValueError("Invalid BCN corpus filename in manifest")
    path = codes_dir / filename
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != manifest.get("corpus_sha256"):
        raise ValueError(f"BCN corpus does not match its manifest: {path.name}")
    content = gzip.decompress(data) if path.suffix == ".gz" else data
    articles = [json.loads(line) for line in content.decode("utf-8").split("\n") if line.strip()]
    if len(articles) != manifest.get("total_articles"):
        raise ValueError(f"BCN corpus article count does not match its manifest: {path.name}")
    return path, manifest, articles


def load_corpus_articles(codes_dir: Path) -> list[dict[str, Any]]:
    return read_corpus(codes_dir)[2]


def _write_bytes(path: Path, data: bytes) -> None:
    """Replace each generated file only after its contents have been written."""
    with NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        temporary = Path(stream.name)
        try:
            stream.write(data)
            stream.close()
            temporary.replace(path)
        finally:
            temporary.unlink(missing_ok=True)


def _status_counts(articles: list[LegalArticle]) -> dict[str, int]:
    counts = Counter(art.status for art in articles)
    return {
        "vigente_count": counts["vigente"],
        "derogado_count": counts["derogado"],
        "parcialmente_derogado_count": counts["parcialmente_derogado"],
    }


def _polite_get(client: httpx.Client, url: str, nid: int, *, attempts: int = 4, pause: float = 1.5) -> bytes:
    """GET one BCN norm with a pause between requests and bounded retries on throttling."""
    for attempt in range(attempts):
        time.sleep(pause * (2 ** attempt if attempt else 1))
        try:
            resp = client.get(url, headers={"Referer": f"https://www.bcn.cl/leychile/navegar?idNorma={nid}"})
        except httpx.TransportError:
            continue
        if resp.status_code in (429, 502, 503, 504) or not resp.content.lstrip().startswith(b"{"):
            continue
        resp.raise_for_status()
        return resp.content
    raise RuntimeError(f"BCN did not return a JSON norm for idNorma={nid} after {attempts} attempts")


def fetch_and_ingest_codes(
    output_dir: Path,
    force: bool = False,
    *,
    profile: str = "full",
    use_gzip: bool = True,
) -> dict[str, Any]:
    if profile not in BCN_PROFILES:
        raise ValueError(f"Unknown BCN corpus profile: {profile}")
    raw_dir = output_dir / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)
    all_articles: list[LegalArticle] = []
    manifest_codes: dict[str, Any] = {}
    headers = {"User-Agent": "chilean-legal-eval/0.1 (academic/oss legal benchmark)"}

    with httpx.Client(timeout=45.0, follow_redirects=True, headers=headers) as client:
        for code in BCN_PROFILES[profile]:
            spec = BCN_CODES[code]
            nid = spec["id_norma"]
            raw_path = raw_dir / f"{code.lower()}_{nid}.json"
            url = f"https://nuevo.leychile.cl/servicios/Navegar/get_norma_json?i={nid}"

            cached = raw_path.exists() and not force
            if cached:
                raw_bytes = raw_path.read_bytes()
            else:
                raw_bytes = _polite_get(client, url, nid)

            payload = json.loads(raw_bytes)
            articles = parse_norma_json(code, payload)
            all_articles.extend(articles)
            if not cached:
                _write_bytes(raw_path, raw_bytes)

            meta = payload.get("metadatos") or {}
            vigencia = meta.get("vigencia") or {}
            if not (effective_date := vigencia.get("inicio_vigencia")):
                raise ValueError(f"BCN did not return an effective version date for {code}")
            manifest_codes[code] = {
                "id_norma": nid,
                "name": spec["name"],
                "fuero": STATUTES[code]["fuero"],
                "scope": STATUTES[code]["scope"],
                "source_url": url,
                "bcn_title": meta.get("titulo_norma") or meta.get("titulo"),
                "bcn_fecha_version": effective_date,
                "bcn_fin_vigencia": vigencia.get("fin_vigencia") or None,
                "raw_sha256": hashlib.sha256(raw_bytes).hexdigest(),
                "raw_bytes": len(raw_bytes),
                "article_count": len(articles),
                **_status_counts(articles),
            }

    verify_sentinels(all_articles, profile)
    raw_corpus = "".join(json.dumps(asdict(a), ensure_ascii=False) + "\n" for a in all_articles).encode("utf-8")
    gzip_path = output_dir / f"{CORPUS_FILENAME}.gz"
    corpus_path = gzip_path if use_gzip else output_dir / CORPUS_FILENAME
    corpus_bytes = gzip.compress(raw_corpus, mtime=0) if use_gzip else raw_corpus
    _write_bytes(corpus_path, corpus_bytes)
    if not use_gzip:
        gzip_path.unlink(missing_ok=True)

    manifest = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "profile": profile,
        "corpus_file": corpus_path.name,
        "total_articles": len(all_articles),
        **_status_counts(all_articles),
        "corpus_sha256": hashlib.sha256(corpus_bytes).hexdigest(),
        "codes": manifest_codes,
    }
    _write_bytes(output_dir / "manifest.json", json.dumps(manifest, indent=2, ensure_ascii=False).encode("utf-8"))
    return manifest


if __name__ == "__main__":
    manifest = fetch_and_ingest_codes(Path("data/codes"))
    print(json.dumps(manifest, indent=2, ensure_ascii=False))
