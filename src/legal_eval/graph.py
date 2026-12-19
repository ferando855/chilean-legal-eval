"""Parse article citations and resolve directed references within the indexed corpus."""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Iterator, Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from legal_eval.bcn_ingest import (
    ARTICLE_DASH,
    ARTICLE_DIGITS,
    ARTICLE_LETTERS,
    ARTICLE_SUFFIX_SEPARATOR,
    LATIN_SUFFIX,
    article_number_key,
    normalize_article_num,
    subpart_repealed as subpart_repealed,
)
from legal_eval.catalog import CANONICAL_REFS as CANONICAL_REFS, STATUTES as STATUTES

# Bump when citation parsing changes, so cached reference graphs are rebuilt.
CITATION_PARSER_VERSION = "5"


CODE_ALIASES = {
    alias.lower(): code
    for code, statute in STATUTES.items()
    for alias in (*statute["aliases"], code)
}

_ACCENTS = dict(zip("aeiou", ("aá", "eé", "ií", "oó", "uúü")))
_LAW_NUMBER = r"(?:n\s*\.?\s*[°ºo]|n[úu]m(?:ero)?\.?\b\.?|n\.)"
_LAW_RE = re.compile(rf"ley\s+(?:{_LAW_NUMBER}\s*)?(?P<number>\d+(?:\.\d{{3}})*)", re.I)
# Statutes outside the corpus. Decrees ("decreto con fuerza de ley N° 251", "D.F.L. N° 1", "decreto supremo
# N° 48") must be listed before plain "ley": otherwise "artículo 3° del decreto con fuerza de ley N° 251"
# stays unattached and resolves to the citing statute's own article 3.
_FOREIGN = (
    rf"(?:(?:decreto\s+con\s+fuerza\s+de\s+ley|d\.\s?f\.\s?l\.?|dfl|decreto\s+supremo|d\.\s?s\.|decreto"
    rf"|decreto\s+ley|ley)\s+(?:{_LAW_NUMBER}\s*)?\d+(?:\.\d{{3}})*"
    r"|c[óo]digo\s+(?:tributario|(?:procesal\s+)?penal|sanitario|de\s+miner[íi]a"
    r"|de\s+justicia\s+militar|aeron[áa]utico))"
)
_RELATIVE_CODE = (
    r"(?:(?:mism[oa]|referid[oa]|citad[oa]|dich[oa]|present[ea]|est[ea])\s+"
    r"(?:c[óo]digo|cuerpo\s+legal|ley)|ley\s+(?:referida|citada))"
)
_STATUTE_WORD = r"(?:c[óo]digo|cuerpo\s+legal|ley)"
_DEMONSTRATIVE_RE = re.compile(r"^(?:est[ea]|presente)\b", re.I)


def _alias_key(value: str) -> str:
    folded = unicodedata.normalize("NFKD", value.lower())
    folded = "".join(char for char in folded if not unicodedata.combining(char))
    return re.sub(r"[.\s]+", "", folded)


_ALIAS_BY_KEY = {_alias_key(alias): code for alias, code in CODE_ALIASES.items()}
_CODE_BY_LAW_NUMBER = {
    _LAW_RE.fullmatch(alias)["number"].replace(".", ""): code
    for alias, code in CODE_ALIASES.items()
    if _LAW_RE.fullmatch(alias)
}
# Also accept unpunctuated references to the two underlying code statutes.
_CODE_BY_LAW_NUMBER.update({"1552": "CPC", "7421": "COT"})


def normalize_code_name(raw: str) -> str | None:
    law = _LAW_RE.fullmatch(raw.strip())
    if law:
        return _CODE_BY_LAW_NUMBER.get(law["number"].replace(".", ""))
    return _ALIAS_BY_KEY.get(_alias_key(raw))


def _alias_pattern(alias: str) -> str:
    folded = unicodedata.normalize("NFKD", alias)
    return "".join(
        r"\s*" if char == " " and offset > 0 and folded[offset - 1] == "." else
        r"\s+" if char == " " else
        r"\.?" if char == "." else
        f"[{_ACCENTS[char]}]" if char in _ACCENTS else re.escape(char)
        for offset, char in enumerate(folded)
        if not unicodedata.combining(char)
    )


_ALIASES = "|".join(_alias_pattern(alias) for alias in sorted(CODE_ALIASES, key=len, reverse=True))
_KNOWN_LAWS = "|".join(
    re.escape(number[:-3]) + r"\.?" + number[-3:]
    for number in _CODE_BY_LAW_NUMBER
)
_NORM = (
    rf"(?<!\w)(?:{_ALIASES}|ley\s+(?:{_LAW_NUMBER}\s*)?(?:{_KNOWN_LAWS})"
    rf"|{_FOREIGN}|{_RELATIVE_CODE})(?!\w)"
)
_SUFFIX_NORM_RE = re.compile(
    rf"(?:\s*,\s*(?:del|de\s+(?:la|el)|de|en\s+el)\s+|\s+(?:(?:del|de\s+(?:la|el)|de|en\s+el)\s+)?)(?P<norm>{_NORM})",
    re.I,
)
_BOOK_VALUE = r"(?:[ivxlcdm]+|[1-9]\d*|cuarto)"
_BOOK_QUALIFIER = rf"libro\s+(?P<book>{_BOOK_VALUE})\b"
_TRANSITORY_BLOCK = (
    r"(?:(?:disposici(?:[óo]n|ones)|normas?|art[íi]culos?|t[íi]tulo|p[áa]rrafo)\s+transitori[oa]s?)"
)
_PREFIX_NORM_RE = re.compile(
    rf"(?:libro\s+(?P<pre_book>{_BOOK_VALUE})\b\s+(?:del|de\s+(?:la|el)|de)\s+"
    rf"|(?P<pre_transitory>{_TRANSITORY_BLOCK})\s+(?:del|de\s+(?:la|el)|de)\s+)?"
    rf"(?P<norm>{_NORM})"
    rf"(?:\s*,?\s+(?:del\s+)?libro\s+(?P<post_book>{_BOOK_VALUE})\b"
    rf"|\s*,?\s+(?:de\s+(?:las?\s+|los\s+)|del\s+)?(?P<post_transitory>{_TRANSITORY_BLOCK}))?"
    r"(?:\s*[:,]\s*|\s+(?:(?:en\s+(?:su|el)|el|cuyo)\s+)?)\Z",
    re.I,
)
_HEADING_RE = re.compile(rf"\s*(?P<norm>{_NORM})\s*:\s*", re.I)
_UNSPECIFIED_NORM_RE = re.compile(rf"\s+(?:del|de\s+la|de)\s+{_STATUTE_WORD}\b", re.I)
_COVERAGE_RE = re.compile(_FOREIGN, re.I)
_RELATIVE_CODE_RE = re.compile(_RELATIVE_CODE, re.I)
_CT_NAMES = r"c[óo]digo\s+(?:tributario|del?\s+trabajo)"
_CT_NAME_RE = re.compile(rf"\b{_CT_NAMES}\b", re.I)
_CT_AFTER_RE = re.compile(rf"\s*\(\s*(?P<name>{_CT_NAMES})\s*\)", re.I)

_MARKER = r"\b(?:art[íi]culos?\.?\s+|arts?(?:\.\s*|\s+))"
_MARKER_RE = re.compile(_MARKER, re.I)
_LATIN_LETTER = r"[a-zñ]"
_ORDINAL_MARK = r"(?:\.?[°º]|\.o(?!\w))?"
_TRANSITORY = r"transitori[oa]s?"
_COMPOUND_SUFFIX = (
    rf"{LATIN_SUFFIX}(?:{ARTICLE_SUFFIX_SEPARATOR}\d+)?"
    rf"(?:{ARTICLE_SUFFIX_SEPARATOR}(?![aeyo]\s+\d){_LATIN_LETTER}\b(?:{ARTICLE_SUFFIX_SEPARATOR}{LATIN_SUFFIX}\b)?)?"
)
# Short code abbreviations ("art. 2446 CC") must not be read as a lettered article suffix.
_SHORT_CODE_ALIASES = "|".join(sorted(
    (key for key in _ALIAS_BY_KEY if key.isalpha() and len(key) <= 2), key=len, reverse=True,
))
_NOT_CODE_ALIAS = rf"(?!(?:{_SHORT_CODE_ALIASES})(?!\w))" if _SHORT_CODE_ALIASES else ""
_SPACED_LETTER = (
    rf"\s+(?![aeyo]\s+\d){_NOT_CODE_ALIAS}{ARTICLE_LETTERS}"
    rf"(?=\s*(?:[.,;:)\n]|$)|\s+(?:del?\b|n[.°º]|inciso\b|letra\b|y\b|e\b|al\b|{_TRANSITORY}\b))"
)
_HYPHENATED_LETTER = rf"[^\S\n]*{ARTICLE_DASH}[^\S\n]*{ARTICLE_LETTERS}\b"
_ARTICLE_RE = re.compile(
    rf"(?P<num>{ARTICLE_DIGITS}(?:{ARTICLE_DASH}\d+)?|final|[úu]nico)"
    rf"{_ORDINAL_MARK}"
    rf"(?:{ARTICLE_SUFFIX_SEPARATOR}(?P<suffix>{_COMPOUND_SUFFIX})|(?P<letter>{_HYPHENATED_LETTER}|{_SPACED_LETTER})"
    rf"(?P<letter_latin>{ARTICLE_SUFFIX_SEPARATOR}{LATIN_SUFFIX})?)?(?!\w)",
    re.I,
)
_LOOKUP_RE = re.compile(
    rf"(?:{ARTICLE_DIGITS}(?:{ARTICLE_SUFFIX_SEPARATOR}(?:\d+|{ARTICLE_LETTERS}|{LATIN_SUFFIX}))*"
    rf"|final|[úu]nico){_ORDINAL_MARK}", re.I,
)
_BOOK_RE = re.compile(
    rf"(?:\s*[, (]\s*)(?:(?:del|en\s+el)\s+)?{_BOOK_QUALIFIER}\)?", re.I,
)
_TRANSITORY_PHRASE = (
    r"(?:(?:de\s+(?:las?\s+|los\s+)|del\s+)?"
    r"(?:disposici(?:[óo]n|ones)|normas?|art[íi]culos?|t[íi]tulo|p[áa]rrafo)\s+)?"
    rf"{_TRANSITORY}"
)
_TRANSITORY_RE = re.compile(
    rf"(?:\s*\(\s*{_TRANSITORY_PHRASE}\b\s*\)|(?:\s*,\s*|\s+){_TRANSITORY_PHRASE}\b)",
    re.I,
)
_LEADING_TRANSITORY_RE = re.compile(rf"{_TRANSITORY}\s+", re.I)
_TRANSITORY_ORDINAL_RE = re.compile(
    rf"primer[oa]?|segund[oa]|tercer[oa]?|cuart[oa]|quint[oa]|sext[oa]|s[ée]ptim[oa]|octav[oa]|noven[oa]|d[ée]cim[oa]",
    re.I,
)
_TRANSITORY_WARNING = "Disposición transitoria fuera de cobertura. El corpus excluye los artículos transitorios."
_RELATIVE_ARTICLE_RE = re.compile(r"(?P<relative>anterior|precedente|siguiente)\b", re.I)
_WORD_ORDINALS = (
    r"primer[oa]?|segund[oa]|tercer[oa]?|cuart[oa]|quint[oa]|sext[oa]|s[ée]ptim[oa]|"
    r"octav[oa]|noven[oa]|d[ée]cim[oa]|final|[úu]ltim[oa]|pen[úu]ltim[oa]"
)
_WORD_ORDINAL = rf"(?:{_WORD_ORDINALS})"
_ORDINAL = rf"(?:{_WORD_ORDINALS}|\d+[°º]?)"
_SUBPART = (
    r"(?:n\.?\s*[°º]s|n[úu]meros|numerales)\s*\d+[°º]?(?:\s*(?:,|y|e)\s*\d+[°º]?)*"
    r"|(?:n\.?\s*[°º]|n[úu]mero|numeral)\s*\d+[°º]?"
    # Plural "incisos" announces a list. After a singular "inciso" a bare number is the next
    # article ("inciso final y 1684"), so only marked numerals ("2° y 3°") keep chaining.
    rf"|incisos\.?\s*{_ORDINAL}(?:\s*(?:,|y|e)\s*{_ORDINAL})*"
    rf"|inc(?:iso)?\.?\s*{_WORD_ORDINAL}(?:\s*(?:,|y|e)\s*{_WORD_ORDINAL})*"
    r"|inc(?:iso)?\.?\s*\d+[°º](?:\s*(?:,|y|e)\s*\d+[°º])*"
    r"|inc(?:iso)?\.?\s*\d+"
    rf"|letra\s+{_LATIN_LETTER}\s*\)?"
)
_SUBPARTS_RE = re.compile(rf"\s*(?P<subpart>{_SUBPART})(?!\w)", re.I)
_LEADING_COMMA_SUBPARTS_RE = re.compile(rf"(?:\s*,\s*|\s*)(?P<subpart>{_SUBPART})(?!\w)", re.I)
_TRAILING_SUBPARTS_RE = re.compile(rf"(?:\s*,\s*|\s+)(?P<subpart>{_SUBPART})(?!\w)", re.I)
_NEXT_ARTICLE_GENITIVE_RE = re.compile(rf"\s+(?:del?|de\s+los)\s+{_MARKER}", re.I)
_SUBPART_CONNECTOR_RE = re.compile(r"\s*(?:,|y\b|e\b)\s*", re.I)
_PREFIX_SUBPART_RE = re.compile(rf"(?P<subpart>{_SUBPART})\s+(?:del?|de\s+los)\s*\Z", re.I)
_ARTICLE_CONNECTOR_RE = re.compile(rf"\s*(?P<connector>,|y\b|e\b|al?\b|{ARTICLE_DASH})\s*", re.I)
_COORDINATED_ARTICLE_RE = re.compile(
    rf"\s*(?P<connector>,|y\b|e\b)\s*(?:(?:en\s+)?(?:el|los|la)\s+)?"
    rf"(?:(?P<subpart>{_SUBPART})\s+del?\s+)?{_MARKER}",
    re.I,
)
_AMENDMENT_INTRO_RE = re.compile(r"\s*(?:modificaci[óo]n|modificaciones|introd[úu]cen(?:se)?\b)", re.I)
_AMENDMENT_TARGET_RE = re.compile(
    rf"\bmodificaci(?:[óo]n|ones)\s+(?:al|del|a\s+la|de\s+la|en\s+(?:el|la))\s+"
    rf"(?P<norm>{_NORM})(?=\s*[:.])",
    re.I,
)
_EDITORIAL_RE = re.compile(r"^\s*(?:nota\b|v[ée]ase\b|concordancia\b)", re.I)
_OPEN_END_RE = re.compile(r"\s+y\s+(?:siguientes\b|ss\b\.?)", re.I)
_CONTEXT_BREAK_RE = re.compile(r"\n[^\S\n]*\n|(?=\botros[íi]\b[.:])", re.I)
_SECTION_RE = re.compile(
    r"(?m)^\s*(?:(?P<number>\d+)(?:[°ºªa][.)]?|[.)]-?)|(?P<letter>[a-zñ])[.)])\s+"
)
_ORDINALS = ("primer", "segund", "tercer", "cuart", "quint", "sext", "septim", "octav", "noven", "decim")
_RANGE_WARNING = "Rango sin expansión verificable de hasta ocho pasos. Se verificaron sus extremos."
_OPEN_END_WARNING = "Se verificó el artículo expreso de la referencia abierta."


@dataclass(frozen=True, slots=True)
class Citation:
    start: int
    end: int
    code: str | None
    article_num: str
    subpart: str | None = None
    coverage_unknown: bool = False
    warning: str | None = None
    uid: str | None = None
    transitory: bool = False


def _article_number(match: re.Match[str]) -> str:
    number = match["num"]
    if not match["letter"]:
        return normalize_article_num(number, match["suffix"])
    sep = "-" if re.search(ARTICLE_DASH, match["letter"]) else " "
    letter = article_number_key(match["letter"])
    suffix = article_number_key(match["letter_latin"] or "")
    return normalize_article_num(f"{number}{sep}{letter}", suffix)


def normalize_lookup_number(raw: str) -> str | None:
    """Read an identifier independent of the corpus' chosen separators."""
    cleaned = raw.strip()
    if marker := _MARKER_RE.match(cleaned):
        cleaned = cleaned[marker.end():]
    if not _LOOKUP_RE.fullmatch(cleaned):
        return None
    return article_number_key(re.sub(r"(?:\.?[°º]|\.o)$", "", cleaned, flags=re.I))


def uid_lookup_key(uid: str) -> str:
    prefix, _, number = uid.rpartition(":")
    scope, separator, value = number.rpartition("/")
    return f"{prefix}:{scope}{separator}{article_number_key(value)}"


def build_uid_lookup(articles: Mapping[str, Any]) -> dict[str, str]:
    lookup = {}
    for uid in articles:
        key = uid_lookup_key(uid)
        if key in lookup:
            raise ValueError(f"Ambiguous article number variants: {lookup[key]} and {uid}")
        lookup[key] = uid
    return lookup


def _read_subparts(
    text: str, pos: int, *, first_re: re.Pattern[str] = _SUBPARTS_RE,
) -> tuple[list[str], int]:
    parts = []
    while match := (first_re if not parts else _SUBPARTS_RE).match(text, pos):
        if _NEXT_ARTICLE_GENITIVE_RE.match(text, match.end()):
            break
        parts.append(match["subpart"].strip())
        pos = match.end()
        connector = _SUBPART_CONNECTOR_RE.match(text, pos)
        if not connector or not _SUBPARTS_RE.match(text, connector.end()):
            break
        pos = connector.end()
    return parts, pos


def subpart_keys(raw: str, *, last_inciso: int | None = None) -> tuple[tuple[str, str], ...]:
    """Normalize subsidiary divisions for lookup and graph filtering."""
    folded = _alias_key(raw)
    if folded.startswith("inc"):
        ordinal = re.findall(_ORDINAL, raw, re.I)
        keys = []
        for value in ordinal:
            normalized = _alias_key(value)
            if normalized[0].isdecimal():
                normalized = normalized.rstrip("°o")
            index = next((i for i, prefix in enumerate(_ORDINALS, 1) if normalized.startswith(prefix)), None)
            if last_inciso and normalized in {"final", "ultimo", "penultimo"}:
                index = last_inciso - (normalized == "penultimo")
            keys.append(("inciso", str(index) if index else normalized))
        return tuple(keys)
    if folded.startswith("letra"):
        return (("letra", folded.removeprefix("letra").rstrip(")")),)
    return tuple(("numeral", number) for number in re.findall(r"\d+", folded))


def split_subparts(raw: str) -> tuple[str, ...]:
    """Read each requested division separately in citation validation."""
    keys = subpart_keys(raw)
    if len(keys) <= 1:
        return (raw,)
    if keys[0][0] == "inciso":
        return tuple(f"inciso {value}" for value in re.findall(_ORDINAL, raw, re.I))
    return tuple(f"N° {number}" for _, number in keys)


def article_subparts(body: str) -> dict[tuple[str, str], str]:
    """Identify enumerated units and paragraphs in BCN's normalized article text."""
    divisions = {}
    paragraphs = []
    for line in body.splitlines():
        if not line.strip():
            continue
        marker = _SECTION_RE.match(line)
        if marker:
            kind, key = ("numeral", marker["number"]) if marker["number"] else ("letra", marker["letter"])
            divisions.setdefault((kind, key), line[marker.end():].strip())
            if not paragraphs:
                paragraphs.append("")
        else:
            paragraphs.append(line)
    for number, paragraph in enumerate(paragraphs, 1):
        divisions["inciso", str(number)] = paragraph
    if paragraphs:
        divisions["inciso", "final"] = divisions["inciso", "ultimo"] = paragraphs[-1]
    if len(paragraphs) > 1:
        divisions["inciso", "penultimo"] = paragraphs[-2]
    return divisions


def _target_uid(
    code: str | None, number: str, uid_lookup: Mapping[str, str] | None,
    source_uid: str | None, book: str | None,
) -> str | None:
    if code is None:
        return None
    scope = source_uid.rpartition("/")[0] if source_uid else ""
    if book:
        scope = f"{code}:libro-iv" if code == "C_COM" and book in {"iv", "4", "cuarto"} else ""
    uid = f"{scope}/{number}" if scope.startswith(f"{code}:") else f"{code}:{number}"
    return uid_lookup.get(uid_lookup_key(uid), uid) if uid_lookup is not None else uid


def _expand_range(
    first: str, last: str, code: str | None, articles: Mapping[str, Any] | None,
    order: Mapping[str, Sequence[str]] | None, uid_lookup: Mapping[str, str] | None,
    source_uid: str | None, book: str | None,
) -> tuple[list[str], str | None]:
    numeric = first.isdecimal() and last.isdecimal()
    if numeric and max(len(first), len(last)) <= 10:
        lo, hi = int(first), int(last)
        if 0 < hi - lo <= 8:
            return [str(n) for n in range(lo, hi + 1)], None
    if code and order and articles and not numeric:
        uids = order.get(code, ())
        endpoints = [_target_uid(code, number, uid_lookup, source_uid, book) for number in (first, last)]
        if all(uid in uids for uid in endpoints):
            lo, hi = (uids.index(uid) for uid in endpoints)
            if 0 < hi - lo <= 8:
                return [articles[uid]["article_num"] for uid in uids[lo:hi + 1]], None
    return [first, last], _RANGE_WARNING


def _resolve_norm(
    raw: str, text: str, end: int, antecedents: set[str], default_code: str | None,
) -> tuple[str | None, bool, int]:
    code = normalize_code_name(raw)
    if code == "C_TRAB" and _alias_key(raw) == "ct":
        # A local expansion wins. Otherwise use only preceding context in this passage,
        # including names outside citations. Keep the catalog default for a bare CT.
        if expansion := _CT_AFTER_RE.match(text, end):
            code = normalize_code_name(expansion["name"])
            end = expansion.end()
        else:
            candidates = antecedents & {"C_TRAB", "DL_830"}
            candidates.update(normalize_code_name(m[0]) for m in _CT_NAME_RE.finditer(text, 0, end))
            if len(candidates) > 1:
                return None, False, end
            if candidates:
                code = next(iter(candidates))
    if code:
        antecedents.add(code)
        return code, False, end
    if _RELATIVE_CODE_RE.fullmatch(raw):
        if default_code and _DEMONSTRATIVE_RE.match(raw):
            return default_code, False, end
        is_law = "ley" in raw.lower()
        if "cuerpo" in raw.lower():
            candidates = antecedents
            compatible_default = default_code
        else:
            candidates = {code for code in antecedents if code.startswith("LEY_") == is_law}
            compatible_default = default_code if default_code and default_code.startswith("LEY_") == is_law else None
        if not candidates and compatible_default:
            return compatible_default, False, end
        return (next(iter(candidates)) if len(candidates) == 1 else None), False, end
    return None, bool(_COVERAGE_RE.fullmatch(raw)), end


def parse_citations(
    text: str,
    *,
    articles: Mapping[str, Any] | None = None,
    order: Mapping[str, Sequence[str]] | None = None,
    uid_lookup: Mapping[str, str] | None = None,
    source_uid: str | None = None,
    previous_uid: str | None = None,
    next_uid: str | None = None,
    skip_heading: bool = False,
) -> Iterator[Citation]:
    """Yield individual citation mentions, retaining unresolved ones and original offsets."""
    default_code = source_uid.split(":", 1)[0] if source_uid else None
    if uid_lookup is None and articles is not None:
        uid_lookup = build_uid_lookup(articles)
    boundaries = [(m.start(), m.end(), None) for m in _CONTEXT_BREAK_RE.finditer(text)]
    if skip_heading:
        # Amendment headings carry their target through the subsequent numerals.
        # A later block can explicitly switch targets, even to an unindexed law.
        offset = 0
        for line in text.splitlines(keepends=True):
            if offset == 0 or _SECTION_RE.match(line) or _AMENDMENT_INTRO_RE.match(line):
                for amendment in _AMENDMENT_TARGET_RE.finditer(line):
                    end = offset + amendment.end()
                    boundaries.append((end, end, amendment["norm"]))
            offset += len(line)

    start = 0
    for stop, resume, amendment_norm in sorted([*boundaries, (len(text), len(text), "")], key=lambda boundary: boundary[0]):
        if stop < start:
            continue
        yield from _parse_passage(
            text[start:stop], start, default_code, articles, order, uid_lookup, source_uid,
            previous_uid, next_uid, skip_heading,
        )
        if amendment_norm:
            default_code = normalize_code_name(amendment_norm)
            previous_uid = next_uid = None
        start = resume


def _parse_passage(
    text: str, offset: int, default_code: str | None, articles: Mapping[str, Any] | None,
    order: Mapping[str, Sequence[str]] | None, uid_lookup: Mapping[str, str] | None,
    source_uid: str | None, previous_uid: str | None, next_uid: str | None, skip_heading: bool,
) -> Iterator[Citation]:
    antecedents: set[str] = set()
    heading = _HEADING_RE.match(text)
    end = 0
    for marker in _MARKER_RE.finditer(text):
        if marker.start() < end or (skip_heading and offset == 0 and not text[:marker.start()].strip()):
            continue
        pos = marker.end()
        prefix_part = _PREFIX_SUBPART_RE.search(text, max(0, marker.start() - 100), marker.start())
        start = prefix_part.start() if prefix_part else marker.start()
        prefix_norm = _PREFIX_NORM_RE.search(text, max(0, start - 220), start)
        if prefix_norm:
            start = prefix_norm.start()
        relative = _RELATIVE_ARTICLE_RE.match(text, pos)
        if default_code and relative:
            target = next_uid if relative["relative"].lower() == "siguiente" else previous_uid
            end = relative.end()
            if suffix := _SUFFIX_NORM_RE.match(text, end):
                code, _, end = _resolve_norm(suffix["norm"], text, suffix.end(), antecedents, default_code)
                if code != default_code:
                    continue
            if target and articles:
                yield Citation(
                    offset + start, offset + end, default_code, articles[target]["article_num"],
                    prefix_part["subpart"] if prefix_part else None, uid=target,
                )
            continue

        parts = []
        connector = None
        leading_subpart = prefix_part["subpart"] if prefix_part else None
        leading_transitory = _LEADING_TRANSITORY_RE.match(text, pos)
        if leading_transitory:
            pos = leading_transitory.end()
        transitory_series = bool(
            leading_transitory
            or (prefix_norm and (prefix_norm["pre_transitory"] or prefix_norm["post_transitory"]))
        )
        while True:
            article = _ARTICLE_RE.match(text, pos)
            ordinal = _TRANSITORY_ORDINAL_RE.match(text, pos) if article is None else None
            number_end = article.end() if article else ordinal.end() if ordinal else pos
            transitory = _TRANSITORY_RE.match(text, number_end)
            if article is None and not (ordinal and (transitory or leading_transitory)):
                break
            number = _article_number(article) if article else normalize_article_num(ordinal[0])
            subdivisions, end = _read_subparts(
                text, transitory.end() if transitory else number_end, first_re=_LEADING_COMMA_SUBPARTS_RE,
            )
            if not transitory and (post_transitory := _TRANSITORY_RE.match(text, end)):
                transitory = post_transitory
                end = post_transitory.end()
            if leading_subpart:
                subdivisions.insert(0, leading_subpart)
            if transitory and re.search(r"transitori[oa]s\b", transitory[0], re.I):
                transitory_series = True
            parts.append((number, subdivisions, connector, bool(transitory)))
            coordinated = _COORDINATED_ARTICLE_RE.match(text, end)
            join = coordinated or _ARTICLE_CONNECTOR_RE.match(text, end)
            if not join:
                break
            leading_subpart = coordinated["subpart"] if coordinated else None
            connector, pos = join["connector"].lower(), join.end()
        if not parts:
            continue
        warning = None
        if open_end := _OPEN_END_RE.match(text, end):
            end = open_end.end()
            warning = _OPEN_END_WARNING
        book_match = _BOOK_RE.match(text, end)
        if book_match:
            end = book_match.end()
        norm = _SUFFIX_NORM_RE.match(text, end)
        code, unknown = default_code, False
        if norm:
            code, unknown, end = _resolve_norm(norm["norm"], text, norm.end(), antecedents, default_code)
        elif prefix_norm or heading:
            raw = (prefix_norm or heading)["norm"]
            code, unknown, end = _resolve_norm(raw, text, end, antecedents, default_code)
        elif unspecified := _UNSPECIFIED_NORM_RE.match(text, end):
            code, end = None, unspecified.end()
        if not book_match and (book_match := _BOOK_RE.match(text, end)):
            end = book_match.end()
        prefix_book = (prefix_norm["pre_book"] or prefix_norm["post_book"]) if prefix_norm else None
        book = book_match["book"] if book_match else prefix_book
        if len(parts) == 1 and not parts[0][1]:
            trailing_subparts, trailing_end = _read_subparts(text, end, first_re=_TRAILING_SUBPARTS_RE)
            if trailing_subparts:
                parts[0][1].extend(trailing_subparts)
                end = trailing_end
        if suffix_transitory := _TRANSITORY_RE.match(text, end):
            end = suffix_transitory.end()
            transitory_series = True
        if transitory_series:
            parts = [(number, divisions, join, True) for number, divisions, join, _ in parts]
        yield from _emit_mentions(
            parts, offset + start, offset + end, code, unknown, warning, articles, order,
            uid_lookup, source_uid, book.lower() if book else None,
        )


def _emit_mentions(
    parts: list[tuple[str, list[str], str | None, bool]], start: int, end: int,
    code: str | None, unknown: bool, warning: str | None,
    articles: Mapping[str, Any] | None, order: Mapping[str, Sequence[str]] | None,
    uid_lookup: Mapping[str, str] | None, source_uid: str | None, book: str | None,
) -> Iterator[Citation]:
    mentions = []
    for number, subdivisions, connector, transitory in parts:
        if transitory:
            mentions.append((number, subdivisions, _TRANSITORY_WARNING, True))
            continue
        if connector and connector not in (",", "y", "e") and mentions and not mentions[-1][3]:
            previous, previous_parts, _, _ = mentions.pop()
            numbers, reason = _expand_range(previous, number, code, articles, order, uid_lookup, source_uid, book)
            for value in numbers:
                divisions = previous_parts if value == previous else subdivisions if value == number else []
                mentions.append((value, divisions, reason, False))
        elif re.fullmatch(r"\d+-\d+", number) and _target_uid(code, number, uid_lookup, source_uid, book) not in (articles or {}):
            left, right = number.split("-")
            if max(len(left), len(right)) <= 10 and int(left) < int(right):
                numbers, reason = _expand_range(left, right, code, articles, order, uid_lookup, source_uid, book)
                mentions.extend((value, subdivisions, reason, False) for value in numbers)
                continue
            mentions.append((number, subdivisions, None, False))
        else:
            mentions.append((number, subdivisions, None, False))
    for number, subdivisions, reason, transitory in mentions:
        uid = None if transitory else _target_uid(code, number, uid_lookup, source_uid, book)
        if uid in (articles or {}):
            number = articles[uid]["article_num"]
        for subpart in subdivisions or [None]:
            yield Citation(start, end, code, number, subpart, unknown, reason or warning, uid, transitory)


def extract_citations(text: str) -> list[tuple[str, str]]:
    """Return unique, resolved (code, article_num) pairs in order of first appearance."""
    return list(dict.fromkeys(
        (cite.code, cite.uid.partition(":")[2]) for cite in parse_citations(text) if cite.uid
    ))


@dataclass(frozen=True, slots=True)
class ArticleReference:
    source_uid: str
    target_uid: str
    ref_type: str
    raw_span: str
    basis: str
    from_subpart: str | None
    to_subpart: str | None
    derived_from_catalog: bool = False


def _origin_subpart(text: str, start: int) -> str | None:
    lines = text[:start].split("\n")
    marker = _SECTION_RE.match(lines[-1])
    if marker:
        return f"N° {marker['number']}" if marker["number"] else f"letra {marker['letter']})"
    if len(lines) == 1:
        return "inciso primero"
    if not _SECTION_RE.search(text):
        paragraphs = [line for line in lines[:-1] if line.strip()]
        return f"inciso {len(paragraphs) + 1}"
    return None


def _same_subpart(first: str, second: str, body: str) -> bool:
    left, right = subpart_keys(first), subpart_keys(second)
    if left == right:
        return True
    if not left or not right or left[0][0] != "inciso" or right[0][0] != "inciso":
        return False
    paragraphs = sum(
        key.isdecimal() for kind, key in article_subparts(body) if kind == "inciso"
    )
    return subpart_keys(first, last_inciso=paragraphs) == subpart_keys(second, last_inciso=paragraphs)


def iter_article_references(
    articles: Mapping[str, dict[str, Any]], order: Mapping[str, Sequence[str]],
) -> Iterator[ArticleReference]:
    """Extract literal/editorial edges and include separately attributed catalog edges."""
    uid_lookup = build_uid_lookup(articles)
    catalog = {(row["from"], row["to"]): row for row in CANONICAL_REFS}
    found_canonical = set()
    for article_order in order.values():
        for position, source_uid in enumerate(article_order):
            source = articles[source_uid]
            body = source["text"]
            seen = set()
            for text, editorial in [(body, False), *((note, True) for note in source.get("editorial_notes", []))]:
                context = {"source_uid": source_uid} if not editorial or _EDITORIAL_RE.match(text) else {}
                if not editorial:
                    context.update(
                        previous_uid=article_order[position - 1] if position else None,
                        next_uid=article_order[position + 1] if position + 1 < len(article_order) else None,
                        skip_heading=True,
                    )
                for cite in parse_citations(text, articles=articles, order=order, uid_lookup=uid_lookup, **context):
                    if cite.uid not in articles or cite.uid == source_uid:
                        continue
                    ref_type = "editorial_note" if editorial else "internal" if cite.code == source["code"] else "cross_code"
                    basis = "nota_bcn" if editorial else "literal"
                    origin = None if editorial else _origin_subpart(text, cite.start)
                    target = cite.subpart
                    canonical = catalog.get((source_uid, cite.uid))
                    if canonical and canonical["basis"] in (basis, "concordancia"):
                        canonical_origin = canonical.get("from_subpart")
                        if not origin or not canonical_origin or _same_subpart(origin, canonical_origin, text):
                            origin = canonical_origin or origin
                            target = canonical.get("to_subpart") or target
                            found_canonical.add((source_uid, cite.uid))
                    edge = ArticleReference(source_uid, cite.uid, ref_type, text[cite.start:cite.end], basis, origin, target)
                    key = (edge.target_uid, edge.ref_type, edge.from_subpart, edge.to_subpart)
                    if key not in seen:
                        seen.add(key)
                        yield edge

    for (source_uid, target_uid), row in catalog.items():
        if (source_uid, target_uid) in found_canonical or source_uid == target_uid:
            continue
        if source_uid not in articles or target_uid not in articles:
            continue
        basis = row["basis"]
        ref_type = "editorial_note" if basis == "nota_bcn" else (
            "internal" if articles[source_uid]["code"] == articles[target_uid]["code"] else "cross_code"
        )
        yield ArticleReference(
            source_uid, target_uid, ref_type, "", basis,
            row.get("from_subpart"), row.get("to_subpart"), derived_from_catalog=True,
        )
