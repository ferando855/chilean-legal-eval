"""Local hybrid index (exact lookup + citation regex + SQLite FTS5 BM25 + dense embeddings)
over the ingested Chilean legal codes (CC, CPC, COT).
"""

from __future__ import annotations

import hashlib
import json
import re
import sqlite3
import unicodedata
from collections import Counter
from contextlib import closing
from dataclasses import asdict, astuple, dataclass, field, replace
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Any
from zipfile import BadZipFile

import numpy as np

from legal_eval.bcn_ingest import ARTICLE_HEADER_RE, HIST_NUM_RE, article_status, read_corpus
from legal_eval.graph import (
    CANONICAL_REFS,
    CITATION_PARSER_VERSION,
    STATUTES,
    CODE_ALIASES as CODE_ALIASES,
    Citation,
    article_subparts,
    build_uid_lookup,
    extract_citations as extract_citations,
    iter_article_references,
    normalize_code_name as normalize_code_name,
    normalize_lookup_number,
    parse_citations,
    split_subparts,
    subpart_keys,
    subpart_repealed,
)

_SCHEMA_VERSION = 5
_TEMPORAL_NOTE_RE = re.compile(
    r"\b(?:gradual(?:mente)?|vigencia diferida|"
    r"(?:entrar[aá]n?|regir[aá]n?)\s+(?:en vigencia|a contar|a partir)|"
    r"(?:comenzar[aá]n?|empezar[aá]n?)\s+a regir)\b",
    re.I,
)
_DENSE_WARNING = "Índice de embeddings no compatible con el corpus activo. La búsqueda usa BM25."
_CITATION_CATEGORIES = (
    "valid_vigente", "derogado", "parcialmente_derogado", "not_found", "ambiguous_code",
)
_WARNINGS = {
    "derogado": "La unidad citada está derogada.",
    "parcialmente_derogado": "El artículo citado contiene disposiciones derogadas.",
    "not_found": "La cita no se encontró en el corpus indexado.",
    "ambiguous_code": "El cuerpo legal de la cita quedó indeterminado.",
}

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


@dataclass(slots=True)
class RetrievedArticle:
    uid: str
    code: str
    article_num: str
    hierarchy: list[str]
    text: str
    score: float
    source: str  # "citation" | "graph" | "hybrid" | "bm25" | "dense" | "oracle" | "lookup"
    status: str = "vigente"
    editorial_notes: list[str] = field(default_factory=list)
    fuero: str = ""
    url_bcn: str = ""
    warning: str | None = None


class LegalCodeIndex:
    """Local statute lookup, FTS5 and directed references with optional dense retrieval."""

    def __init__(self, codes_dir: Path) -> None:
        self.codes_dir = codes_dir
        self.db_path = codes_dir / "codes.sqlite"
        self.emb_path = codes_dir / "embeddings.npz"

        self._articles_by_uid: dict[str, dict[str, Any]] = {}
        self._order_by_code: dict[str, list[str]] = {}
        self._emb_uids: list[str] = []
        self._emb_matrix: np.ndarray | None = None
        self._emb_model_name: str | None = None
        self.dense_index_warning: str | None = None

        self._load_corpus()
        self._uid_lookup = build_uid_lookup(self._articles_by_uid)
        if not self._database_is_current():
            self.build_fts()
        self._load_embeddings_if_present()

    def _load_corpus(self) -> None:
        self.corpus_path, self._manifest, articles = read_corpus(self.codes_dir)
        for record in articles:
            uid = record["uid"]
            if uid in self._articles_by_uid:
                raise ValueError(f"Duplicate article UID in the BCN corpus: {uid}")
            self._articles_by_uid[uid] = record
            self._order_by_code.setdefault(record["code"], []).append(uid)
        if not articles:
            raise ValueError(f"Empty BCN corpus at {self.corpus_path}")
        for order in self._order_by_code.values():
            order.sort(key=lambda uid: self._articles_by_uid[uid]["order_idx"])

        self._corpus_sha256 = self._manifest["corpus_sha256"]
        catalog_bytes = json.dumps([STATUTES, CANONICAL_REFS, CITATION_PARSER_VERSION], sort_keys=True).encode()
        self._fingerprint = self._corpus_sha256 + ":" + hashlib.sha256(catalog_bytes).hexdigest()

    def _database_is_current(self) -> bool:
        if not self.db_path.is_file():
            return False
        try:
            with closing(sqlite3.connect(self.db_path)) as conn:
                version = conn.execute("PRAGMA user_version").fetchone()[0]
                if version != _SCHEMA_VERSION:
                    return False
                metadata = conn.execute("SELECT fingerprint, corpus_sha256, article_count FROM index_metadata").fetchone()
                return metadata == (self._fingerprint, self._corpus_sha256, len(self._articles_by_uid))
        except sqlite3.DatabaseError:
            return False

    def build_fts(self) -> None:
        """Build the article and reference tables, then atomically replace the cache."""
        with NamedTemporaryFile(dir=self.codes_dir, prefix=".codes-", suffix=".sqlite", delete=False) as stream:
            temporary = Path(stream.name)
        try:
            with closing(sqlite3.connect(temporary)) as conn:
                with conn:
                    self._populate_database(conn)
            temporary.replace(self.db_path)
        finally:
            temporary.unlink(missing_ok=True)

    def _populate_database(self, conn: sqlite3.Connection) -> None:
        conn.executescript(
            """
            PRAGMA foreign_keys = ON;
            CREATE TABLE articles (
                uid TEXT PRIMARY KEY,
                code TEXT NOT NULL,
                article_num TEXT NOT NULL,
                order_idx INTEGER NOT NULL,
                hierarchy TEXT NOT NULL,
                text TEXT NOT NULL,
                url_bcn TEXT NOT NULL,
                fuero TEXT NOT NULL,
                status TEXT NOT NULL,
                editorial_notes TEXT NOT NULL,
                repealed_inciso_notes TEXT NOT NULL
            );
            CREATE VIRTUAL TABLE articles_fts USING fts5(
                uid UNINDEXED,
                code UNINDEXED,
                hierarchy,
                text,
                tokenize='unicode61 remove_diacritics 2'
            );
            CREATE TABLE article_refs (
                source_uid TEXT NOT NULL REFERENCES articles(uid),
                target_uid TEXT NOT NULL REFERENCES articles(uid),
                ref_type TEXT NOT NULL CHECK (ref_type IN ('internal', 'cross_code', 'editorial_note')),
                raw_span TEXT NOT NULL,
                basis TEXT NOT NULL,
                from_subpart TEXT,
                to_subpart TEXT,
                derived_from_catalog INTEGER NOT NULL,
                CHECK (source_uid <> target_uid)
            );
            CREATE INDEX article_refs_source ON article_refs(source_uid);
            CREATE INDEX article_refs_target ON article_refs(target_uid);
            CREATE TABLE index_metadata (
                fingerprint TEXT NOT NULL,
                corpus_sha256 TEXT NOT NULL,
                article_count INTEGER NOT NULL
            );
            """
        )
        rows = []
        fts_rows = []
        for rec in self._articles_by_uid.values():
            hierarchy = rec.get("hierarchy") or []
            rows.append(
                (
                    rec["uid"], rec["code"], rec["article_num"], rec["order_idx"],
                    json.dumps(hierarchy, ensure_ascii=False), rec["text"], rec.get("url_bcn", ""),
                    self._fuero(rec), self._article_status(rec),
                    json.dumps(rec.get("editorial_notes") or [], ensure_ascii=False),
                    json.dumps(rec.get("repealed_inciso_notes") or {}, ensure_ascii=False),
                )
            )
            fts_rows.append((rec["uid"], rec["code"], " > ".join(hierarchy), rec["text"]))
        conn.executemany("INSERT INTO articles VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", rows)
        conn.executemany("INSERT INTO articles_fts VALUES (?, ?, ?, ?)", fts_rows)
        conn.executemany(
            "INSERT INTO article_refs VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (astuple(edge) for edge in iter_article_references(self._articles_by_uid, self._order_by_code)),
        )
        conn.execute(
            "INSERT INTO index_metadata VALUES (?, ?, ?)",
            (self._fingerprint, self._corpus_sha256, len(self._articles_by_uid)),
        )
        conn.execute(f"PRAGMA user_version = {_SCHEMA_VERSION}")

    def _load_embeddings_if_present(self) -> None:
        if not self.emb_path.exists():
            return
        try:
            with np.load(self.emb_path, allow_pickle=False) as data:
                if (
                    data["corpus_sha256"].item() != self._corpus_sha256
                    or data["article_count"].item() != len(self._articles_by_uid)
                ):
                    raise ValueError("Embedding corpus fingerprint mismatch")
                uids = data["uids"].tolist()
                matrix = data["embeddings"].astype(np.float32)
                model = data["model_name"].item()
                if matrix.ndim != 2 or data["dim"].item() != matrix.shape[1]:
                    raise ValueError("Embedding dimension mismatch")
                self._validate_embeddings(uids, matrix, model)
        except (BadZipFile, EOFError, KeyError, OSError, TypeError, ValueError):
            self.dense_index_warning = _DENSE_WARNING
            return
        self._set_embeddings(uids, matrix, model)

    @property
    def has_dense_index(self) -> bool:
        return self._emb_matrix is not None

    @property
    def embedding_model_name(self) -> str | None:
        return self._emb_model_name

    def _validate_embeddings(self, uids: list[str], matrix: np.ndarray, model: str) -> None:
        if (
            not isinstance(uids, list)
            or len(uids) != len(self._articles_by_uid)
            or set(uids) != self._articles_by_uid.keys()
            or matrix.ndim != 2
            or matrix.shape[0] != len(uids)
            or matrix.shape[1] == 0
            or not np.isfinite(matrix).all()
            or not isinstance(model, str)
            or not model.strip()
        ):
            raise ValueError("Embeddings must cover every active corpus UID and declare their model and dimension")

    def _set_embeddings(self, uids: list[str], matrix: np.ndarray, model: str) -> None:
        norms = np.linalg.norm(matrix, axis=1, keepdims=True)
        norms[norms == 0] = 1.0
        self._emb_uids = uids
        self._emb_matrix = matrix / norms
        self._emb_model_name = model
        self.dense_index_warning = None

    def save_embeddings(self, uids: list[str], embeddings: np.ndarray, model_name: str) -> None:
        matrix = np.asarray(embeddings, dtype=np.float32)
        self._validate_embeddings(uids, matrix, model_name)
        with NamedTemporaryFile(dir=self.codes_dir, prefix=".embeddings-", suffix=".npz", delete=False) as stream:
            temporary = Path(stream.name)
            try:
                np.savez_compressed(
                    stream,
                    uids=np.array(uids),
                    embeddings=matrix,
                    model_name=model_name,
                    dim=matrix.shape[1],
                    corpus_sha256=self._corpus_sha256,
                    article_count=len(self._articles_by_uid),
                )
                stream.close()
                temporary.replace(self.emb_path)
            finally:
                temporary.unlink(missing_ok=True)
        self._set_embeddings(list(uids), matrix, model_name)

    def all_articles(self) -> list[dict[str, Any]]:
        return list(self._articles_by_uid.values())

    @staticmethod
    def _article_status(record: dict[str, Any]) -> str:
        if "status" in record:
            return record["status"]
        body = record["text"]
        if heading := ARTICLE_HEADER_RE.match(body):
            body = HIST_NUM_RE.sub("", body[heading.end():], count=1)
        return article_status(body)

    @staticmethod
    def _fuero(record: dict[str, Any]) -> str:
        return STATUTES.get(record["code"], {}).get("fuero", record.get("fuero", ""))

    def _version(self, code: str) -> str | None:
        return self._manifest.get("codes", {}).get(code, {}).get("bcn_fecha_version")

    def list_statutes(self) -> list[dict[str, Any]]:
        """Summarize the corpus actually loaded, including the legacy profile."""
        statutes = []
        for code, metadata in STATUTES.items():
            if code not in self._order_by_code:
                continue
            order = self._order_by_code[code]
            counts = Counter(self._article_status(self._articles_by_uid[uid]) for uid in order)
            statutes.append({
                "code": code,
                "official_name": metadata["official_name"],
                "fuero": metadata["fuero"],
                "id_norma": metadata["id_norma"],
                "scope": metadata["scope"],
                "fecha_version": self._version(code),
                "fin_vigencia": self._manifest.get("codes", {}).get(code, {}).get("bcn_fin_vigencia"),
                "total": len(order),
                "vigente": counts["vigente"],
                "derogado": counts["derogado"],
                "parcialmente_derogado": counts["parcialmente_derogado"],
            })
        return statutes

    def get_article(self, code: str, article_num: str) -> RetrievedArticle | None:
        norm_code = normalize_code_name(code) or code.strip().upper()
        scope, separator, value = article_num.strip().lower().rpartition("/")
        norm_num = normalize_lookup_number(value)
        if not norm_num:
            return None
        uid = self._uid_lookup.get(f"{norm_code}:{scope}{separator}{norm_num}")
        return self.get_by_uid(uid) if uid else None

    def get_by_uid(self, uid: str, source: str = "lookup") -> RetrievedArticle | None:
        rec = self._articles_by_uid.get(uid)
        if rec is None:
            return None
        notes = rec.get("editorial_notes") or []
        status = self._article_status(rec)
        warnings = []
        if warning := _WARNINGS.get(status):
            warnings.append(warning)
        if temporal_note := next((note for note in notes if _TEMPORAL_NOTE_RE.search(note)), None):
            warnings.append(f"Nota de vigencia. {temporal_note}")
        return RetrievedArticle(
            uid=uid,
            code=rec["code"],
            article_num=rec["article_num"],
            hierarchy=rec.get("hierarchy") or [],
            text=rec["text"],
            score=1.0,
            source=source,
            status=status,
            editorial_notes=notes,
            fuero=self._fuero(rec),
            url_bcn=self._versioned_url(rec),
            warning=" ".join(warnings) or None,
        )

    def _versioned_url(self, record: dict[str, Any]) -> str:
        url = record.get("url_bcn", "")
        version = self._version(record["code"])
        if url and version and "idVersion=" not in url:
            separator = "&" if "?" in url else "?"
            url += f"{separator}idVersion={version}"
        return url

    def _citation_mentions(self, text: str) -> list[Citation]:
        return list(parse_citations(
            text, articles=self._articles_by_uid, order=self._order_by_code, uid_lookup=self._uid_lookup,
        ))

    def check_citations(self, text: str) -> dict[str, Any]:
        """Check the existence and status of every article mention and its divisions."""
        citations = []
        summary: dict[str, int | bool] = dict.fromkeys(_CITATION_CATEGORIES, 0)
        mentions = (
            replace(cite, subpart=part)
            for cite in self._citation_mentions(text)
            for part in (split_subparts(cite.subpart) if cite.subpart else (None,))
        )
        for cite in mentions:
            record = self._articles_by_uid.get(cite.uid)
            category, status, reason = self._check_mention(cite, record)
            summary[category] += 1
            statute = STATUTES.get(cite.code, {})
            source_url = (
                self._versioned_url(record) if record and category != "not_found" else statute.get("url_bcn")
            )
            raw = text[cite.start:cite.end]
            warnings = [warning for warning in (cite.warning, _WARNINGS.get(category)) if warning]
            citations.append({
                "raw_span": raw, "raw": raw, "start": cite.start, "end": cite.end,
                "code": cite.code, "article_num": cite.article_num, "uid": cite.uid,
                "category": category, "status": status, "subpart": cite.subpart, "reason": reason,
                "hierarchy": record.get("hierarchy") or [] if record else [],
                "editorial_notes": record.get("editorial_notes") or [] if record else [],
                "url_bcn": source_url, "source_url": source_url,
                "warning": " ".join(warnings) or None,
            })
        summary["has_derogated"] = bool(summary["derogado"] or summary["parcialmente_derogado"])
        summary["has_not_found"] = bool(summary["not_found"])
        return {"summary": summary, "citations": citations}

    def _check_mention(
        self, cite: Citation, record: dict[str, Any] | None,
    ) -> tuple[str, str | None, str]:
        if cite.transitory:
            return "not_found", None, cite.warning
        if cite.coverage_unknown:
            return "not_found", None, "Cuerpo legal fuera de cobertura del corpus."
        if cite.code is None:
            return "ambiguous_code", None, "La mención carece de un cuerpo legal inequívoco."
        if record is None:
            return "not_found", None, "Artículo ausente del corpus indexado."
        status = self._article_status(record)
        if status == "derogado":
            if cite.subpart:
                divisions = article_subparts(record["text"])
                keys = subpart_keys(cite.subpart)
                repealed_inciso_notes = record.get("repealed_inciso_notes") or {}
                stripped_body = ARTICLE_HEADER_RE.sub("", record["text"].strip(), count=1).strip()
                is_stub = not stripped_body or subpart_repealed(stripped_body)
                if is_stub:
                    if keys and all(kind == "inciso" and number in repealed_inciso_notes for kind, number in keys):
                        return "derogado", "derogado", repealed_inciso_notes[keys[0][1]]
                    return (
                        "not_found",
                        None,
                        "El artículo figura íntegramente derogado sin texto de subdivisiones en el corpus; no consta la división citada.",
                    )
                for kind, number in keys:
                    if (kind, number) not in divisions and kind == "inciso" and number in repealed_inciso_notes:
                        return "derogado", "derogado", repealed_inciso_notes[number]
                if not keys or any(key not in divisions for key in keys):
                    return (
                        "not_found",
                        None,
                        "El artículo figura íntegramente derogado; la división citada no consta en el texto indexado.",
                    )
                return "derogado", "derogado", "Derogación íntegra del artículo y de la división citada."
            return "derogado", status, "Derogación íntegra del artículo."
        if cite.subpart:
            divisions = article_subparts(record["text"])
            keys = subpart_keys(cite.subpart)
            repealed_inciso_notes = record.get("repealed_inciso_notes") or {}
            for kind, number in keys:
                if (kind, number) not in divisions and kind == "inciso" and number in repealed_inciso_notes:
                    return "derogado", "derogado", repealed_inciso_notes[number]
            if not keys or any(key not in divisions for key in keys):
                return "not_found", None, "División ausente del artículo indexado."
            if any(subpart_repealed(divisions[key]) for key in keys):
                return "derogado", "derogado", "Derogación expresa de la división citada."
            return "valid_vigente", "vigente", "División vigente en el artículo indexado."
        if status == "parcialmente_derogado":
            return status, status, "El artículo conserva texto vigente y contiene una división derogada."
        return "valid_vigente", status, "Artículo vigente en el corpus indexado."

    def _reference_rows(
        self, conn: sqlite3.Connection, uid: str, direction: str, limit: int = -1,
    ) -> list[dict[str, Any]]:
        column = "source_uid" if direction == "outgoing" else "target_uid"
        peer_column = "target_uid" if direction == "outgoing" else "source_uid"
        rows = conn.execute(
            f"""
            SELECT refs.*, a.article_num, a.code, a.status, a.url_bcn
            FROM article_refs AS refs JOIN articles AS a ON a.uid = refs.{peer_column}
            WHERE refs.{column} = ?
            ORDER BY refs.rowid
            LIMIT ?
            """,
            (uid, limit),
        )
        edges = []
        for row in rows:
            edge = dict(row)
            edge["derived_from_catalog"] = bool(edge["derived_from_catalog"])
            edge["url_bcn"] = self._versioned_url(self._articles_by_uid[edge[peer_column]])
            edges.append(edge)
        return edges

    def get_cross_references(
        self, code: str, article_num: str, *, direction: str = "both", limit: int = 15,
    ) -> dict[str, Any]:
        """Read incoming and outgoing edges, with the specified limit per direction."""
        if direction not in {"both", "outgoing", "incoming"}:
            raise ValueError("direction must be 'both', 'outgoing', or 'incoming'")
        article = self.get_article(code, article_num)
        result = {"article": asdict(article) if article else None, "outgoing": [], "incoming": []}
        if article and limit > 0:
            with closing(sqlite3.connect(self.db_path)) as conn:
                conn.row_factory = sqlite3.Row
                for selected in ("outgoing", "incoming"):
                    if direction in ("both", selected):
                        result[selected] = self._reference_rows(conn, article.uid, selected, limit)
        return result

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
        self, query: str, code: str | None = None, top_k: int = 15, *, include_derogated: bool = True,
    ) -> list[tuple[str, float]]:
        fts_q = self._build_fts_query(query)
        if not fts_q:
            return []
        if top_k <= 0:
            return []
        norm_code = (normalize_code_name(code) or code.strip().upper()) if code else None
        with closing(sqlite3.connect(self.db_path)) as conn:
            rows = conn.execute(
                """
                SELECT articles_fts.uid, bm25(articles_fts, 0.0, 0.0, 2.0, 1.0) AS rank
                FROM articles_fts
                JOIN articles AS a ON a.uid = articles_fts.uid
                WHERE articles_fts MATCH ?
                  AND (? IS NULL OR articles_fts.code = ?)
                  AND (? OR a.status != 'derogado')
                ORDER BY rank
                LIMIT ?
                """,
                (fts_q, norm_code, norm_code, include_derogated, top_k),
            )
            return [(uid, float(-score)) for uid, score in rows]

    def search_dense(
        self,
        query_embedding: np.ndarray,
        code: str | None = None,
        top_k: int = 15,
        *,
        include_derogated: bool = True,
    ) -> list[tuple[str, float]]:
        if not self.has_dense_index or top_k <= 0:
            return []
        q = np.asarray(query_embedding, dtype=np.float32)
        n = float(np.linalg.norm(q))
        if n == 0 or q.shape != (self._emb_matrix.shape[1],):
            return []
        q = q / n
        sims = self._emb_matrix @ q
        norm_code = (normalize_code_name(code) or code.strip().upper()) if code else None
        allowed = np.array([
            uid in self._articles_by_uid
            and (not norm_code or uid.startswith(f"{norm_code}:"))
            and (include_derogated or self._article_status(self._articles_by_uid[uid]) != "derogado")
            for uid in self._emb_uids
        ], dtype=bool)
        sims = np.where(allowed, sims, -np.inf)
        k = min(top_k, len(self._emb_uids))
        idx = np.argpartition(-sims, k - 1)[:k]
        idx = idx[np.argsort(-sims[idx])]
        return [(self._emb_uids[i], float(sims[i])) for i in idx if sims[i] > -1e8]

    def _graph_hits(
        self, seeds: dict[str, list[Citation]], code: str | None, limit: int, *, include_derogated: bool,
    ) -> list[RetrievedArticle]:
        if not seeds or limit <= 0:
            return []
        canonical_pairs = {(row["from"], row["to"]) for row in CANONICAL_REFS}
        seen = set(seeds)
        hits = []
        with closing(sqlite3.connect(self.db_path)) as conn:
            conn.row_factory = sqlite3.Row
            for uid, mentions in seeds.items():
                whole_article = any(not cite.subpart for cite in mentions)
                sections = set()
                last_inciso = None
                if not whole_article:
                    divisions = article_subparts(self._articles_by_uid[uid]["text"])
                    last_inciso = sum(key.isdecimal() for kind, key in divisions if kind == "inciso")
                    sections = {
                        key for cite in mentions if cite.subpart
                        for key in subpart_keys(cite.subpart, last_inciso=last_inciso)
                    }
                edges = self._reference_rows(conn, uid, "outgoing")
                edges.sort(key=lambda edge: (uid, edge["target_uid"]) not in canonical_pairs)
                for edge in edges:
                    target_uid = edge["target_uid"]
                    if target_uid in seen or (code and code != edge["code"]):
                        continue
                    if not include_derogated and edge["status"] == "derogado":
                        continue
                    if not whole_article:
                        origin = edge["from_subpart"]
                        if not origin or sections.isdisjoint(subpart_keys(origin, last_inciso=last_inciso)):
                            continue
                    target = self.get_by_uid(target_uid, source="graph")
                    if target:
                        hits.append(target)
                        seen.add(target_uid)
                        if len(hits) == limit:
                            return hits
        return hits

    def retrieve_hybrid(
        self,
        query: str,
        *,
        query_embedding: np.ndarray | None = None,
        code: str | None = None,
        top_k: int = 5,
        include_explicit_citations: bool = True,
        rrf_k: int = 60,
        include_derogated: bool = True,
        expand_graph_hops: int = 0,
        include_explicit_derogated: bool = True,
    ) -> list[RetrievedArticle]:
        """Retrieve explicit citations, optional one-hop references and ranked search hits."""
        if top_k <= 0:
            return []
        norm_code = (normalize_code_name(code) or code.strip().upper()) if code else None
        scores: dict[str, float] = {}
        sources: dict[str, str] = {}

        seeds: dict[str, list[Citation]] = {}
        if include_explicit_citations:
            for cite in self._citation_mentions(query):
                record = self._articles_by_uid.get(cite.uid)
                if record is None or (norm_code and norm_code != cite.code):
                    continue
                if not include_explicit_derogated and self._article_status(record) == "derogado":
                    continue
                seeds.setdefault(cite.uid, []).append(cite)

        out = []
        for uid, mentions in seeds.items():
            article = self.get_by_uid(uid, source="citation")
            if article.status != "derogado" and any(
                self._check_mention(cite, self._articles_by_uid[uid])[0] == "derogado" for cite in mentions
            ):
                article.warning = _join_warnings(article.warning, _WARNINGS["derogado"])
            out.append(article)
            if len(out) == top_k:
                return self._search_results(out)
        if expand_graph_hops >= 1:
            out.extend(self._graph_hits(seeds, norm_code, top_k - len(out), include_derogated=include_derogated))
        if len(out) == top_k:
            return self._search_results(out)

        retrieved_uids = {article.uid for article in out}
        hit_limit = max(20, top_k * 4)
        bm25_hits = self.search_bm25(query, code=norm_code, top_k=hit_limit, include_derogated=include_derogated)
        for rank, (uid, _) in enumerate(bm25_hits, start=1):
            if uid not in retrieved_uids:
                scores[uid] = 1.0 / (rrf_k + rank)
                sources[uid] = "bm25"

        if query_embedding is not None and self.has_dense_index:
            dense_hits = self.search_dense(
                query_embedding, code=norm_code, top_k=hit_limit, include_derogated=include_derogated,
            )
            for rank, (uid, _) in enumerate(dense_hits, start=1):
                if uid not in retrieved_uids:
                    scores[uid] = scores.get(uid, 0.0) + 1.2 / (rrf_k + rank)
                    sources[uid] = "hybrid" if uid in sources else "dense"

        for uid, score in sorted(scores.items(), key=lambda hit: -hit[1])[:top_k - len(out)]:
            article = self.get_by_uid(uid, source=sources[uid])
            if article:
                article.score = round(score, 5)
                out.append(article)
        return self._search_results(out)

    def retrieve_graph_rag(
        self,
        query: str,
        *,
        query_embedding: np.ndarray | None = None,
        top_k: int = 5,
        hop_budget: int = 3,
        include_derogated: bool = True,
    ) -> list[RetrievedArticle]:
        """Hybrid retrieval plus one directed hop from every retrieved article.

        Unlike ``retrieve_hybrid(expand_graph_hops=1)``, which only expands explicit
        citations, the hop also starts from search hits, so filings without article
        numbers still reach the provisions their retrieved rules refer to.
        """
        base = self.retrieve_hybrid(
            query, query_embedding=query_embedding, top_k=top_k, expand_graph_hops=1,
            include_derogated=include_derogated,
        )
        seeds = {
            article.uid: [Citation(0, 0, article.code, article.article_num, uid=article.uid)]
            for article in base if article.source != "graph"
        }
        base_uids = {article.uid for article in base}
        hops = [
            hit for hit in self._graph_hits(seeds, None, hop_budget + len(base), include_derogated=include_derogated)
            if hit.uid not in base_uids
        ]
        # ``retrieve_hybrid`` already attached the dense-index warning to the first result.
        return [*base, *hops[:hop_budget]]

    def _search_results(self, results: list[RetrievedArticle]) -> list[RetrievedArticle]:
        if results and self.dense_index_warning:
            results[0].warning = _join_warnings(results[0].warning, self.dense_index_warning)
        return results


def _join_warnings(*warnings: str | None) -> str | None:
    return " ".join(warning for warning in warnings if warning) or None


def format_articles_block(articles: list[RetrievedArticle], max_chars: int = 7000) -> str:
    """Format article text and editorial notes within the same character budget."""
    max_chars = max(0, max_chars)
    if not articles:
        return "(No se recuperaron artículos relevantes.)"[:max_chars]
    chunks: list[str] = []
    remaining = max_chars
    for art in articles:
        hierarchy = " > ".join(art.hierarchy[-2:]) if art.hierarchy else art.code
        status = " [DEROGADO]" if art.status == "derogado" else ""
        header = f"[{art.uid}]{status} ({hierarchy})"
        if art.warning:
            header += f" {art.warning}"
        body = art.text.strip()
        notes = "Notas editoriales\n" + "\n".join(art.editorial_notes) if art.editorial_notes else ""
        entry = "\n".join(filter(None, (header, body, notes)))
        if len(entry) <= remaining:
            chunks.append(entry)
            remaining -= len(entry) + 2
            continue
        usable = remaining - len(header) - 1
        if usable <= 0 or (chunks and usable < 141):
            break
        if len(body) <= usable:
            tail = _clip(notes, usable - len(body) - 1)
            chunks.append("\n".join(filter(None, (header, body, tail))))
        else:
            note_limit = min(len(notes), usable // 4) if notes and usable >= 160 else 0
            body = _clip(body, usable - note_limit - bool(note_limit))
            chunks.append("\n".join(filter(None, (header, body, _clip(notes, note_limit)))))
        break
    return "\n\n".join(chunks)


def _clip(value: str, limit: int) -> str:
    if limit <= 0:
        return ""
    return value if len(value) <= limit else value[:limit - 1].rstrip() + "…"
