"""Official BCN / LeyChile ingestion for Código Civil (CC), CPC, and COT.

Uses BCN's official public JSON endpoint (`nuevo.leychile.cl/servicios/Navegar/get_norma_json`)
and strips inline `<span class="n">` legislative-note tags before text extraction so words
split by inline modification links (e.g., `Deroga<span>...</span>do`) remain intact.
"""

from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import httpx
from bs4 import BeautifulSoup

BCN_CODES: dict[str, dict[str, Any]] = {
    "CC": {
        "id_norma": 172986,
        "name": "Código Civil (DFL 1, 2000)",
        "root_match": "texto refundido, coordinado y sistematizado del código civil",
    },
    "CPC": {
        "id_norma": 22740,
        "name": "Código de Procedimiento Civil (Ley 1552)",
        "root_prefixes": ("libro ",),
    },
    "COT": {
        "id_norma": 25563,
        "name": "Código Orgánico de Tribunales (Ley 7421)",
        "root_prefixes": ("titulo ", "título "),
    },
}

ARTICLE_HEADER_RE = re.compile(
    r"^\s*(?:Art(?:[íi]culo|\.)?)\s+"
    r"(?P<num>\d+(?:\.\d{3})*(?:-\d+)?|final|[uú]nico)"
    r"(?:\s*[°ºo\.]\s*|\s*)"
    r"(?P<suffix>"
    r"(?:bis|ter|qu[aá]ter|quinquies|sexies|septies|octies|nonies|decies)"
    r"(?:\s+[a-z](?=\s*[\.\-:\)\s]|$))?|"
    r"[a-z](?=\s*[\.\-:\)])"
    r")?"
    r"(?:\s*[\.\-–°º:]+\s*|\s+|$)",
    re.IGNORECASE,
)

# Some older CPC/COT articles appear as "Art. 152 (159)." where parenthetical number is historical
HIST_NUM_RE = re.compile(r"^\s*\(\d+(?:\s*bis)?\)\s*\.?\s*", re.IGNORECASE)


@dataclass(slots=True)
class LegalArticle:
    uid: str  # e.g. "CPC:464", "CC:1792-8", "COT:323 bis a"
    code: str  # "CC" | "CPC" | "COT"
    article_num: str  # normalized, e.g. "464", "79 bis", "1792-8", "323 bis a", "final"
    order_idx: int
    id_parte: int | None
    hierarchy: list[str]
    text: str
    url_bcn: str


def normalize_article_num(raw_num: str, suffix: str | None = None) -> str:
    """Normalize article numbers like '1.683', '1792-8', '464°', '79 bis', '323 bis A', 'Final'."""
    n = raw_num.strip().lower().replace(".", "")
    n = unicodedata.normalize("NFKD", n).encode("ascii", "ignore").decode("ascii")
    if suffix:
        suf = re.sub(r"\s+", " ", suffix.strip().lower())
        suf = unicodedata.normalize("NFKD", suf).encode("ascii", "ignore").decode("ascii")
        if suf:
            return f"{n} {suf}"
    return n


def clean_bcn_html(raw_html: str) -> str:
    """Strip BCN inline modification-note spans cleanly without breaking words."""
    if not raw_html:
        return ""
    soup = BeautifulSoup(raw_html, "lxml")
    # Remove inline modification notes (<span class="n">...</span>) that BCN injects mid-word
    for note in soup.select("span.n"):
        note.decompose()

    # Replace <br> with newlines and keep <div class="p"> paragraph separation
    paragraphs: list[str] = []
    p_divs = soup.select("div.p")
    if p_divs:
        for div in p_divs:
            for br in div.find_all("br"):
                br.replace_with("\n")
            txt = div.get_text("", strip=False)
            txt = txt.replace("\xa0", " ")
            txt = re.sub(r"[ \t]+", " ", txt).strip()
            if txt:
                paragraphs.append(txt)
        text = "\n".join(paragraphs)
    else:
        for br in soup.find_all("br"):
            br.replace_with("\n")
        text = soup.get_text("", strip=False).replace("\xa0", " ")
        text = re.sub(r"[ \t]+", " ", text)
        text = re.sub(r"\n{2,}", "\n", text).strip()

    # Fix spacing artifacts around punctuation while preserving newlines
    lines = [re.sub(r"\s+", " ", line).strip() for line in text.splitlines()]
    return "\n".join(line for line in lines if line)


def _is_heading_text(text: str) -> bool:
    """Detect structural headings (Libro, Título, Párrafo, §) vs articles."""
    first = text.splitlines()[0].strip() if text else ""
    if not first:
        return False
    if ARTICLE_HEADER_RE.match(first):
        return False
    low = first.lower()
    return (
        low.startswith(("libro ", "título ", "titulo ", "párrafo ", "parrafo ", "§", "disposiciones "))
        or (len(first) < 120 and first.isupper())
    )


def _extract_articles_from_nodes(
    code: str,
    id_norma: int,
    nodes: list[dict[str, Any]],
    hierarchy: list[str],
    out: list[LegalArticle],
) -> None:
    for node in nodes:
        raw_t = node.get("t") or ""
        cleaned = clean_bcn_html(raw_t)
        children = node.get("h") or []

        if children:
            next_hier = list(hierarchy)
            if cleaned and len(cleaned) <= 260 and not ARTICLE_HEADER_RE.match(cleaned):
                # Keep concise heading label
                heading = cleaned.replace("\n", " — ")
                if len(heading) > 160:
                    heading = heading[:157] + "..."
                next_hier.append(heading)
            elif cleaned and ARTICLE_HEADER_RE.match(cleaned):
                # Rare case: an article node also wraps sub-nodes
                _maybe_append_article(code, id_norma, node, cleaned, hierarchy, out)
            _extract_articles_from_nodes(code, id_norma, children, next_hier, out)
        else:
            if cleaned:
                _maybe_append_article(code, id_norma, node, cleaned, hierarchy, out)


def _maybe_append_article(
    code: str,
    id_norma: int,
    node: dict[str, Any],
    cleaned: str,
    hierarchy: list[str],
    out: list[LegalArticle],
) -> None:
    m = ARTICLE_HEADER_RE.match(cleaned)
    if not m:
        return
    # Skip historical "Artículo transitorio" entries so numbered main articles don't collide
    first_line = cleaned.splitlines()[0].lower()
    if "transitori" in first_line[:45]:
        return
    if any("transitori" in h.lower() for h in hierarchy):
        return

    art_num = normalize_article_num(m.group("num"), m.group("suffix"))
    # Avoid accidental match of DFL 1 wrapper articles (e.g. "Artículo 2º.- Fíjase...")
    if code == "CC" and "fíjase el siguiente texto refundido" in first_line:
        return

    uid = f"{code}:{art_num}"
    id_parte = node.get("i")
    url = f"https://www.bcn.cl/leychile/navegar?idNorma={id_norma}"
    if id_parte:
        url += f"&idParte={id_parte}"

    out.append(
        LegalArticle(
            uid=uid,
            code=code,
            article_num=art_num,
            order_idx=len(out),
            id_parte=id_parte,
            hierarchy=list(hierarchy),
            text=cleaned,
            url_bcn=url,
        )
    )


def _fold(text: str) -> str:
    return unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii").lower()


def select_root_nodes(code: str, html_nodes: list[dict[str, Any]]) -> list[dict[str, Any]]:
    spec = BCN_CODES[code]
    if "root_match" in spec:
        needle = _fold(spec["root_match"])
        for node in html_nodes:
            if not node.get("h"):
                continue
            txt = _fold(clean_bcn_html(node.get("t") or ""))
            if needle in txt:
                return node.get("h") or []
        raise ValueError(f"Could not find root container section '{needle}' for {code}")

    prefixes: tuple[str, ...] = tuple(_fold(p) for p in spec["root_prefixes"])
    selected: list[dict[str, Any]] = []
    for node in html_nodes:
        if not node.get("h"):
            continue
        txt = _fold(clean_bcn_html(node.get("t") or ""))
        if any(txt.startswith(p) for p in prefixes):
            selected.append(node)
    if not selected:
        raise ValueError(f"No root sections matched {prefixes} for {code}")
    return selected


def parse_norma_json(code: str, payload: dict[str, Any]) -> list[LegalArticle]:
    id_norma = BCN_CODES[code]["id_norma"]
    roots = select_root_nodes(code, payload.get("html") or [])
    raw_articles: list[LegalArticle] = []
    _extract_articles_from_nodes(code, id_norma, roots, [], raw_articles)

    # Verify no silent collisions across distinct BCN id_parte nodes
    dedup: dict[str, LegalArticle] = {}
    collisions: list[tuple[str, int | None, int | None]] = []
    for art in raw_articles:
        prev = dedup.get(art.uid)
        if prev is None:
            dedup[art.uid] = art
        elif prev.id_parte == art.id_parte:
            if len(art.text) > len(prev.text):
                dedup[art.uid] = art
        else:
            collisions.append((art.uid, prev.id_parte, art.id_parte))

    if collisions:
        sample = ", ".join(f"{u} ({p1} vs {p2})" for u, p1, p2 in collisions[:8])
        raise ValueError(
            f"Article UID collision across distinct BCN id_parte nodes in {code} "
            f"({len(collisions)} total): {sample}"
        )

    # Preserve original order
    ordered = sorted(dedup.values(), key=lambda a: a.order_idx)
    for idx, art in enumerate(ordered):
        art.order_idx = idx
    return ordered


def fetch_and_ingest_codes(output_dir: Path, force: bool = False) -> dict[str, Any]:
    output_dir.mkdir(parents=True, exist_ok=True)
    raw_dir = output_dir / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)

    all_articles: list[LegalArticle] = []
    manifest_codes: dict[str, Any] = {}

    headers = {
        "User-Agent": "chilean-legal-eval/0.1 (academic/oss legal benchmark)",
    }

    with httpx.Client(timeout=45.0, follow_redirects=True, headers=headers) as client:
        for code, spec in BCN_CODES.items():
            nid = spec["id_norma"]
            raw_path = raw_dir / f"{code.lower()}_{nid}.json"
            url = f"https://nuevo.leychile.cl/servicios/Navegar/get_norma_json?i={nid}"

            if raw_path.exists() and not force:
                raw_bytes = raw_path.read_bytes()
            else:
                resp = client.get(
                    url,
                    headers={"Referer": f"https://www.bcn.cl/leychile/navegar?idNorma={nid}"},
                )
                resp.raise_for_status()
                raw_bytes = resp.content
                raw_path.write_bytes(raw_bytes)

            payload = json.loads(raw_bytes.decode("utf-8"))
            articles = parse_norma_json(code, payload)
            all_articles.extend(articles)

            meta = payload.get("metadatos") or {}
            manifest_codes[code] = {
                "id_norma": nid,
                "name": spec["name"],
                "source_url": url,
                "bcn_title": meta.get("titulo_norma") or meta.get("titulo"),
                "raw_sha256": hashlib.sha256(raw_bytes).hexdigest(),
                "raw_bytes": len(raw_bytes),
                "article_count": len(articles),
            }

    corpus_path = output_dir / "corpus_articles.jsonl"
    with corpus_path.open("w", encoding="utf-8") as f:
        for art in all_articles:
            f.write(json.dumps(asdict(art), ensure_ascii=False) + "\n")

    corpus_sha = hashlib.sha256(corpus_path.read_bytes()).hexdigest()
    manifest = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "total_articles": len(all_articles),
        "corpus_sha256": corpus_sha,
        "codes": manifest_codes,
    }
    (output_dir / "manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    return manifest


if __name__ == "__main__":
    manifest = fetch_and_ingest_codes(Path("data/codes"))
    print(json.dumps(manifest, indent=2, ensure_ascii=False))
