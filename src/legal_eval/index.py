"""Local hybrid index (exact lookup + citation regex + SQLite FTS5 BM25 + dense embeddings)
over the ingested Chilean legal codes (CC, CPC, COT).
"""

from __future__ import annotations

import json
import re
import sqlite3
import unicodedata
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np

from legal_eval.bcn_ingest import normalize_article_num

CODE_ALIASES: dict[str, str] = {
    "cc": "CC",
    "c.c": "CC",
    "c.c.": "CC",
    "codigo civil": "CC",
    "código civil": "CC",
    "cpc": "CPC",
    "c.p.c": "CPC",
    "c.p.c.": "CPC",
    "codigo de procedimiento civil": "CPC",
    "código de procedimiento civil": "CPC",
    "cot": "COT",
    "c.o.t": "COT",
    "c.o.t.": "COT",
    "codigo organico de tribunales": "COT",
    "código orgánico de tribunales": "COT",
}

_CODE_PAT = (
    r"(?:"
    r"C[óo]digo\s+de\s+Procedimiento\s+Civil|"
    r"C[óo]digo\s+Org[áa]nico\s+de\s+Tribunales|"
    r"C[óo]digo\s+Civil|"
    r"C\.?P\.?C\.?|"
    r"C\.?O\.?T\.?|"
    r"C\.?C\.?|"
    r"mismo\s+(?:C[óo]digo|cuerpo\s+legal)|"
    r"referido\s+C[óo]digo|"
    r"citado\s+C[óo]digo"
    r")"
)

_SUBPART_PAT = (
    r"(?:"
    r"(?:N[°º]?|n[úu]meros?|numeral(?:es)?)\s*\d+[°ºa-z]?(?:\s*(?:,|y|e)\s*(?:N[°º]|n[úu]meros?|numeral(?:es)?)\s*\d+[°ºa-z]?)*|"
    r"inc(?:iso)?\.?\s*(?:\d+[°º]?|primero|segundo|tercero|cuarto|quinto|final|pen[úu]ltimo)"
    r"(?:\s*(?:,|y|e)\s*(?:\d+[°º]?|primero|segundo|tercero|cuarto|quinto|final))*"
    r")"
)

# Captures expressions like:
# - "art. 464 N° 7 del CPC"
# - "artículo 254 N° 4 y N° 5 del CPC"
# - "artículos 303 N° 4 y 305 del CPC" -> captures BOTH CPC:303 and CPC:305
# - "artículos 1458, 1682 inciso final y 1684 del Código Civil"
# - "artículo 437 del mismo cuerpo legal" (resolved via last seen code)
CITATION_SPAN_RE = re.compile(
    r"(?:\bart(?:[íi]culos?|\.?s?\.?)\s+|(?:\by\s+))"
    r"(?P<nums>\d+(?:\.\d{3})*(?:-\d+)?(?:\s*[°º])?(?:\s*(?:bis|ter|qu[aá]ter)(?:\s+[a-z])?)?"
    r"(?:\s*" + _SUBPART_PAT + r")*"
    r"(?:\s*(?:,|y|e|a|al|-|–)\s*\d+(?:\.\d{3})*(?:-\d+)?(?:\s*[°º])?(?:\s*(?:bis|ter|qu[aá]ter)(?:\s+[a-z])?)?"
    r"(?:\s*" + _SUBPART_PAT + r")*)*)"
    r"(?:\s*(?:y\s+siguientes|y\s+ss\.?))?"
    r"(?:\s*(?:del|de\s+la|de|en\s+el)?\s*(?P<code>" + _CODE_PAT + r"))",
    re.IGNORECASE,
)

# Extracts individual article numbers inside a matched `nums` clause while ignoring "N° 7" / "inc. 2" / "inciso final"
_SUBPART_STRIP_RE = re.compile(_SUBPART_PAT, re.IGNORECASE)
_SINGLE_ART_RE = re.compile(
    r"(?P<num>\d+(?:\.\d{3})*(?:-\d+)?|final|[uú]nico)(?:\s*[°º])?"
    r"(?:\s+(?P<suf>(?:bis|ter|qu[aá]ter)(?:\s+[a-z]\b)?|(?!(?:y|e|a|o)\b)[a-z]\b))?",
    re.IGNORECASE,
)

STOPWORDS_ES = {
    "el", "la", "los", "las", "un", "una", "unos", "unas", "de", "del", "al", "a",
    "en", "por", "para", "con", "sin", "sobre", "entre", "ante", "bajo", "contra",
    "que", "cual", "cuales", "quien", "quienes", "cuyo", "cuya", "como", "cuando",
    "donde", "se", "su", "sus", "mi", "mis", "este", "esta", "estos", "estas",
    "ese", "esa", "esos", "esas", "aquel", "aquella", "lo", "le", "les", "me",
    "nos", "y", "e", "o", "u", "ni", "pero", "sino", "mas", "ya", "no", "si",
    "ser", "es", "son", "fue", "sea", "ha", "han", "haber", "tener", "tiene",
    "puede", "pueden", "debe", "deben", "sido", "esta", "estar", "todo", "toda",
    "todos", "todas", "otro", "otra", "otros", "otras", "mismo", "misma", "dicho",
    "dicha", "dichos", "presente", "autos", "causa", "tribunal", "juzgado", "us",
    "sjl", "en", "principal", "otrosi", "ruego", "sirva", "tener", "vengo",
}


def _fold(s: str) -> str:
    return unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode("ascii").lower()


def normalize_code_name(raw: str) -> str | None:
    cleaned = re.sub(r"\s+", " ", raw.strip().lower()).rstrip(".")
    # Check folded key
    for k, v in CODE_ALIASES.items():
        if _fold(k).rstrip(".") == _fold(cleaned):
            return v
    return None


def extract_citations(text: str) -> list[tuple[str, str]]:
    """Return deduplicated list of (code, normalized_article_num) cited in text."""
    found: list[tuple[str, str]] = []
    seen: set[tuple[str, str]] = set()
    last_code: str | None = None
    for m in CITATION_SPAN_RE.finditer(text):
        raw_code = m.group("code")
        code = normalize_code_name(raw_code)
        if code is None:
            folded = _fold(raw_code)
            if any(w in folded for w in ("mismo", "referido", "citado")) and last_code:
                code = last_code
            else:
                continue
        else:
            last_code = code
        nums_clause = _SUBPART_STRIP_RE.sub(" ", m.group("nums"))
        # Expand small ranges like "152 a 157" or "1681-1684" (cap expansion at 8)
        range_match = re.match(
            r"^\s*(\d+)\s*(?:a|al|-|–)\s*(\d+)\s*$", nums_clause.strip(), re.IGNORECASE
        )
        if range_match:
            start, end = int(range_match.group(1)), int(range_match.group(2))
            if 0 < end - start <= 8:
                for n in range(start, end + 1):
                    pair = (code, str(n))
                    if pair not in seen:
                        seen.add(pair)
                        found.append(pair)
                continue
        for am in _SINGLE_ART_RE.finditer(nums_clause):
            art_num = normalize_article_num(am.group("num"), am.group("suf"))
            pair = (code, art_num)
            if pair not in seen:
                seen.add(pair)
                found.append(pair)
    return found


@dataclass(slots=True)
class RetrievedArticle:
    uid: str
    code: str
    article_num: str
    hierarchy: list[str]
    text: str
    score: float
    source: str  # "citation" | "hybrid" | "bm25" | "dense" | "oracle" | "lookup"


class LegalCodeIndex:
    """Hybrid index over CC, CPC, COT stored in SQLite FTS5 + optional dense numpy embeddings."""

    def __init__(self, codes_dir: Path) -> None:
        self.codes_dir = codes_dir
        self.corpus_path = codes_dir / "corpus_articles.jsonl"
        self.db_path = codes_dir / "codes.sqlite"
        self.emb_path = codes_dir / "embeddings.npz"

        self._articles_by_uid: dict[str, dict[str, Any]] = {}
        self._order_by_code: dict[str, list[str]] = {"CC": [], "CPC": [], "COT": []}
        self._emb_uids: list[str] = []
        self._emb_matrix: np.ndarray | None = None
        self._emb_model_name: str | None = None

        self._load_corpus()
        if not self.db_path.exists():
            self.build_fts()
        self._load_embeddings_if_present()

    def _load_corpus(self) -> None:
        if not self.corpus_path.exists():
            raise FileNotFoundError(f"Corpus not found at {self.corpus_path}. Run bcn_ingest first.")
        with self.corpus_path.open("r", encoding="utf-8") as f:
            for line in f:
                if not line.strip():
                    continue
                rec = json.loads(line)
                self._articles_by_uid[rec["uid"]] = rec
                self._order_by_code.setdefault(rec["code"], []).append(rec["uid"])

    def build_fts(self) -> None:
        if self.db_path.exists():
            self.db_path.unlink()
        conn = sqlite3.connect(self.db_path)
        try:
            conn.execute(
                """
                CREATE TABLE articles (
                    uid TEXT PRIMARY KEY,
                    code TEXT NOT NULL,
                    article_num TEXT NOT NULL,
                    order_idx INTEGER NOT NULL,
                    hierarchy TEXT NOT NULL,
                    text TEXT NOT NULL,
                    url_bcn TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE VIRTUAL TABLE articles_fts USING fts5(
                    uid UNINDEXED,
                    code UNINDEXED,
                    hierarchy,
                    text,
                    tokenize='unicode61 remove_diacritics 2'
                )
                """
            )
            rows = []
            fts_rows = []
            for rec in self._articles_by_uid.values():
                hier_str = " > ".join(rec.get("hierarchy") or [])
                rows.append(
                    (
                        rec["uid"],
                        rec["code"],
                        rec["article_num"],
                        rec["order_idx"],
                        json.dumps(rec.get("hierarchy") or [], ensure_ascii=False),
                        rec["text"],
                        rec["url_bcn"],
                    )
                )
                fts_rows.append((rec["uid"], rec["code"], hier_str, rec["text"]))
            conn.executemany("INSERT INTO articles VALUES (?, ?, ?, ?, ?, ?, ?)", rows)
            conn.executemany("INSERT INTO articles_fts VALUES (?, ?, ?, ?)", fts_rows)
            conn.commit()
        finally:
            conn.close()

    def _load_embeddings_if_present(self) -> None:
        if not self.emb_path.exists():
            return
        data = np.load(self.emb_path, allow_pickle=False)
        self._emb_uids = [str(u) for u in data["uids"].tolist()]
        mat = data["embeddings"].astype(np.float32)
        norms = np.linalg.norm(mat, axis=1, keepdims=True)
        norms[norms == 0] = 1.0
        self._emb_matrix = mat / norms
        self._emb_model_name = str(data["model_name"].item()) if "model_name" in data else None

    @property
    def has_dense_index(self) -> bool:
        return self._emb_matrix is not None and len(self._emb_uids) > 0

    @property
    def embedding_model_name(self) -> str | None:
        return self._emb_model_name

    def save_embeddings(self, uids: list[str], embeddings: np.ndarray, model_name: str) -> None:
        mat = np.asarray(embeddings, dtype=np.float32)
        norms = np.linalg.norm(mat, axis=1, keepdims=True)
        norms[norms == 0] = 1.0
        mat = mat / norms
        np.savez_compressed(
            self.emb_path,
            uids=np.array(uids),
            embeddings=mat,
            model_name=np.array(model_name),
        )
        self._emb_uids = list(uids)
        self._emb_matrix = mat
        self._emb_model_name = model_name

    def all_articles(self) -> list[dict[str, Any]]:
        return list(self._articles_by_uid.values())

    def get_article(self, code: str, article_num: str) -> RetrievedArticle | None:
        norm_code = normalize_code_name(code) or code.strip().upper()
        cleaned = re.sub(r"^(?:art(?:[íi]culo|\.)?)\s+", "", article_num.strip(), flags=re.IGNORECASE).strip()
        m = _SINGLE_ART_RE.fullmatch(cleaned)
        if not m:
            return None
        norm_num = normalize_article_num(m.group("num"), m.group("suf"))
        uid = f"{norm_code}:{norm_num}"
        rec = self._articles_by_uid.get(uid)
        if rec is None:
            return None
        return RetrievedArticle(
            uid=rec["uid"],
            code=rec["code"],
            article_num=rec["article_num"],
            hierarchy=rec.get("hierarchy") or [],
            text=rec["text"],
            score=1.0,
            source="lookup",
        )

    def get_by_uid(self, uid: str, source: str = "lookup") -> RetrievedArticle | None:
        rec = self._articles_by_uid.get(uid)
        if not rec:
            return None
        return RetrievedArticle(
            uid=rec["uid"],
            code=rec["code"],
            article_num=rec["article_num"],
            hierarchy=rec.get("hierarchy") or [],
            text=rec["text"],
            score=1.0,
            source=source,
        )

    def get_neighbors(self, code: str, article_num: str, window: int = 2) -> list[RetrievedArticle]:
        center = self.get_article(code, article_num)
        if center is None:
            return []
        order = self._order_by_code.get(center.code, [])
        try:
            idx = order.index(center.uid)
        except ValueError:
            return [center]
        lo = max(0, idx - window)
        hi = min(len(order), idx + window + 1)
        out: list[RetrievedArticle] = []
        for uid in order[lo:hi]:
            art = self.get_by_uid(uid, source="lookup")
            if art:
                out.append(art)
        return out

    def _build_fts_query(self, query: str, max_terms: int = 18) -> str:
        tokens = re.findall(r"[a-zA-Z0-9áéíóúüñÁÉÍÓÚÜÑ]+", query)
        kept: list[str] = []
        seen: set[str] = set()
        for tok in tokens:
            f = _fold(tok)
            if len(f) < 3 and not f.isdigit():
                continue
            if f in STOPWORDS_ES:
                continue
            if f not in seen:
                seen.add(f)
                kept.append(f)
            if len(kept) >= max_terms:
                break
        if not kept:
            return ""
        return " OR ".join(f'"{t}"' for t in kept)

    def search_bm25(
        self, query: str, code: str | None = None, top_k: int = 15
    ) -> list[tuple[str, float]]:
        fts_q = self._build_fts_query(query)
        if not fts_q:
            return []
        conn = sqlite3.connect(self.db_path)
        try:
            if code:
                norm_code = normalize_code_name(code) or code.strip().upper()
                rows = conn.execute(
                    """
                    SELECT uid, bm25(articles_fts, 0.0, 0.0, 2.0, 1.0) AS rank
                    FROM articles_fts
                    WHERE articles_fts MATCH ? AND code = ?
                    ORDER BY rank
                    LIMIT ?
                    """,
                    (fts_q, norm_code, top_k),
                ).fetchall()
            else:
                rows = conn.execute(
                    """
                    SELECT uid, bm25(articles_fts, 0.0, 0.0, 2.0, 1.0) AS rank
                    FROM articles_fts
                    WHERE articles_fts MATCH ?
                    ORDER BY rank
                    LIMIT ?
                    """,
                    (fts_q, top_k),
                ).fetchall()
            # SQLite bm25 returns negative values (more negative = better)
            return [(uid, float(-score)) for uid, score in rows]
        finally:
            conn.close()

    def search_dense(
        self,
        query_embedding: np.ndarray,
        code: str | None = None,
        top_k: int = 15,
    ) -> list[tuple[str, float]]:
        if self._emb_matrix is None:
            return []
        q = np.asarray(query_embedding, dtype=np.float32)
        n = float(np.linalg.norm(q))
        if n == 0:
            return []
        q = q / n
        sims = self._emb_matrix @ q
        if code:
            norm_code = normalize_code_name(code) or code.strip().upper()
            prefix = f"{norm_code}:"
            mask = np.array([u.startswith(prefix) for u in self._emb_uids], dtype=bool)
            sims = np.where(mask, sims, -1e9)
        k = min(top_k, len(self._emb_uids))
        idx = np.argpartition(-sims, k - 1)[:k]
        idx = idx[np.argsort(-sims[idx])]
        return [(self._emb_uids[i], float(sims[i])) for i in idx if sims[i] > -1e8]

    def retrieve_hybrid(
        self,
        query: str,
        *,
        query_embedding: np.ndarray | None = None,
        code: str | None = None,
        top_k: int = 5,
        include_explicit_citations: bool = True,
        rrf_k: int = 60,
    ) -> list[RetrievedArticle]:
        """Hybrid retrieval combining explicit citation extraction + BM25 + dense RRF."""
        scores: dict[str, float] = {}
        sources: dict[str, str] = {}

        if include_explicit_citations:
            for cit_code, cit_num in extract_citations(query):
                if code and (normalize_code_name(code) or code.upper()) != cit_code:
                    continue
                uid = f"{cit_code}:{cit_num}"
                if uid in self._articles_by_uid:
                    # High priority boost so explicitly cited articles are always surfaced first
                    scores[uid] = scores.get(uid, 0.0) + 1.0
                    sources[uid] = "citation"

        bm25_hits = self.search_bm25(query, code=code, top_k=max(20, top_k * 4))
        for rank, (uid, _) in enumerate(bm25_hits, start=1):
            scores[uid] = scores.get(uid, 0.0) + 1.0 / (rrf_k + rank)
            sources.setdefault(uid, "bm25")

        if query_embedding is not None and self.has_dense_index:
            dense_hits = self.search_dense(query_embedding, code=code, top_k=max(20, top_k * 4))
            for rank, (uid, _) in enumerate(dense_hits, start=1):
                scores[uid] = scores.get(uid, 0.0) + 1.2 / (rrf_k + rank)
                if sources.get(uid) == "bm25":
                    sources[uid] = "hybrid"
                else:
                    sources.setdefault(uid, "dense")

        ranked = sorted(scores.items(), key=lambda kv: -kv[1])[:top_k]
        out: list[RetrievedArticle] = []
        for uid, sc in ranked:
            rec = self._articles_by_uid[uid]
            out.append(
                RetrievedArticle(
                    uid=uid,
                    code=rec["code"],
                    article_num=rec["article_num"],
                    hierarchy=rec.get("hierarchy") or [],
                    text=rec["text"],
                    score=round(sc, 5),
                    source=sources.get(uid, "hybrid"),
                )
            )
        return out


def format_articles_block(articles: list[RetrievedArticle], max_chars: int = 7000) -> str:
    """Format retrieved articles cleanly for prompt injection under a fixed char budget."""
    if not articles:
        return "(No se recuperaron artículos relevantes.)"
    chunks: list[str] = []
    used = 0
    for art in articles:
        hier = " > ".join(art.hierarchy[-2:]) if art.hierarchy else art.code
        header = f"[{art.uid}] ({hier})"
        body = art.text.strip()
        entry = f"{header}\n{body}"
        if used + len(entry) + 2 > max_chars:
            remaining = max_chars - used - len(header) - 24
            if remaining > 140:
                entry = f"{header}\n{body[:remaining].rstrip()}..."
                chunks.append(entry)
            break
        chunks.append(entry)
        used += len(entry) + 2
    return "\n\n".join(chunks)
