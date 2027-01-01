#!/usr/bin/env python3
"""Download public Dirección del Trabajo rulings politely and stage private candidates for review.

Policy: every URL is checked against robots.txt before the request, requests are spaced (default 2.5 s),
the client identifies itself, and nothing behind a login or CAPTCHA is touched. Raw pages stay in the
git-ignored ``data/real/raw/`` cache along with parsed candidates. Nothing is released automatically.

Pages that publish the ruling only as a PDF attachment are read from that PDF's own text layer
(``pdftotext``) for the years in ``--pdf-years``; PDFs without a text layer are skipped, never OCR'd.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import time
import urllib.robotparser
from collections import Counter
from pathlib import Path

import httpx

from legal_eval.real_sources import (
    listing_article_ids,
    parse_dt_page,
    residual_pii_fields,
)

ROOT = Path(__file__).resolve().parents[1]
BASE = "https://www.dt.gob.cl/legislacion/1624/"
USER_AGENT = "chilean-legal-eval/3.0 (open-data research benchmark; respects robots.txt)"
# dt.gob.cl facet ids: document type × year.
DOC_TYPES = {"dictamen": "22762", "ordinario": "147182"}
MIN_BODY_CHARS = 400
RETRYABLE_STATUSES = (429, 500, 502, 503, 504)
YEARS = {"2023": "184682", "2024": "188794", "2025": "191853", "2026": "193891"}


class PoliteClient:
    def __init__(self, delay: float) -> None:
        self.delay = delay
        self.client = httpx.Client(headers={"User-Agent": USER_AGENT}, timeout=40, follow_redirects=True)
        self.robots = urllib.robotparser.RobotFileParser()
        self.robots.parse(self._get("https://www.dt.gob.cl/robots.txt").splitlines())
        # Honour a Crawl-delay declared by the site when it is longer than ours.
        self.delay = max(delay, float(self.robots.crawl_delay(USER_AGENT) or 0))
        self.requests = 0

    def _get(self, url: str) -> str:
        return self._fetch(url).text

    def _fetch(self, url: str) -> httpx.Response:
        for attempt in range(4):
            try:
                response = self.client.get(url)
                if response.status_code in RETRYABLE_STATUSES:
                    raise httpx.HTTPStatusError("retryable", request=response.request, response=response)
                response.raise_for_status()
                return response
            except (httpx.TransportError, httpx.HTTPStatusError) as exc:
                status = exc.response.status_code if isinstance(exc, httpx.HTTPStatusError) else None
                if attempt == 3 or (status is not None and status not in RETRYABLE_STATUSES):
                    raise  # handled without printing the request URL
                backoff = self.delay * 2 ** (attempt + 1)
                retry_after = exc.response.headers.get("Retry-After", "") if status == 429 else ""
                time.sleep(max(backoff, float(retry_after)) if retry_after.isdigit() else backoff)
        raise AssertionError("unreachable")

    def get(self, url: str) -> str:
        return self.get_response(url).text

    def get_bytes(self, url: str) -> bytes:
        return self.get_response(url).content

    def get_response(self, url: str) -> httpx.Response:
        if not self.robots.can_fetch(USER_AGENT, url):
            raise PermissionError("robots.txt disallows request")
        time.sleep(self.delay)
        self.requests += 1
        return self._fetch(url)


def _pdf_document(client: PoliteClient, page: str, doc_id: str, url: str, raw_dir: Path):
    """Parse the ruling from its PDF attachment's text layer (cached), or None without one."""
    links = re.findall(rf'href="(articles-{doc_id}_recurso_[a-z0-9]+\.pdf)"', page)
    # The "_pdf" attachment is the signed ruling; "_doc" its Word export; numbered ones are usually scans.
    links.sort(key=lambda name: (not name.endswith("_pdf.pdf"), not name.endswith("_doc.pdf"), name))
    if not links:
        return None
    link = links[0]
    pdf_path = raw_dir / link
    if not pdf_path.is_file():
        try:
            pdf_path.write_bytes(client.get_bytes(BASE + link))
        except httpx.HTTPStatusError:
            return None
    pdf_bytes = pdf_path.read_bytes()
    if not pdf_bytes.startswith(b"%PDF"):
        return None
    result = subprocess.run(["pdftotext", str(pdf_path), "-"], check=False, capture_output=True, text=True, timeout=60)
    text = result.stdout
    if len(text.strip()) < MIN_BODY_CHARS:
        return None
    return parse_dt_page(page, doc_id=doc_id, source_url=url, pdf_text=text, pdf_bytes=pdf_bytes)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--years", nargs="+", default=list(YEARS))
    parser.add_argument("--types", nargs="+", default=list(DOC_TYPES))
    parser.add_argument("--max-per-listing", type=int, default=150,
                        help="Most recent documents kept per (type, year) listing.")
    parser.add_argument("--delay", type=float, default=2.5)
    parser.add_argument("--out-dir", type=Path, default=ROOT / "data/real/raw/candidates")
    parser.add_argument("--raw-dir", type=Path, default=ROOT / "data/real/raw/dt")
    parser.add_argument("--pdf-years", nargs="*", default=["2025"],
                        help="Years whose PDF-only rulings are read from the PDF text layer.")
    args = parser.parse_args()
    private = ROOT / "data/real/raw"
    for directory in (args.raw_dir, args.out_dir):
        if not directory.resolve().is_relative_to(private) or private.resolve() != private:
            parser.error("DT downloads and candidates must stay under data/real/raw/")
    args.out_dir.mkdir(parents=True, exist_ok=True)
    args.raw_dir.mkdir(parents=True, exist_ok=True)

    client = PoliteClient(args.delay)
    selected: dict[str, tuple[str, str]] = {}
    for doc_type in args.types:
        for year in args.years:
            listing_url = f"{BASE}w3-multipropertyvalues-{DOC_TYPES[doc_type]}-{YEARS[year]}.html"
            # Listings are cached too, so a re-run rebuilds the same selection offline.
            listing_path = args.raw_dir / "listings" / f"{doc_type}-{year}.html"
            if not listing_path.is_file():
                listing_path.parent.mkdir(parents=True, exist_ok=True)
                listing_path.write_text(client.get(listing_url), encoding="utf-8")
            listing = listing_path.read_text(encoding="utf-8")
            ids = listing_article_ids(listing)[: args.max_per_listing]
            print(f"{doc_type} {year}: {len(ids)} documents", file=sys.stderr)
            for doc_id in ids:
                selected.setdefault(doc_id, (doc_type, year))

    records, skipped = [], Counter()
    for n, (doc_id, (_, listed_year)) in enumerate(sorted(selected.items()), 1):
        url = f"{BASE}w3-article-{doc_id}.html"
        raw_path = args.raw_dir / f"{doc_id}.html"
        if raw_path.is_file():
            page = raw_path.read_text(encoding="utf-8")
        else:
            try:
                page = client.get(url)
            except httpx.HTTPStatusError as exc:
                skipped[f"HTTP {exc.response.status_code}"] += 1
                continue
            raw_path.write_text(page, encoding="utf-8")
        try:
            doc = parse_dt_page(page, doc_id=doc_id, source_url=url)
        except ValueError:
            skipped["parse_error"] += 1
            continue
        if len(doc.body) < MIN_BODY_CHARS and listed_year in args.pdf_years:
            doc = _pdf_document(client, page, doc_id, url, args.raw_dir) or doc
        if len(doc.body) < MIN_BODY_CHARS:
            reason = ("sin texto utilizable en HTML ni en la capa de texto del PDF"
                      if listed_year in args.pdf_years else "sin texto HTML (documento sólo en PDF adjunto)")
            skipped[reason] += 1
            continue
        if residual_pii_fields(doc):
            skipped["residual_pii"] += 1
            continue
        records.append(doc.to_dict())
        if n % 25 == 0:
            print(f"  {n}/{len(selected)} processed ({client.requests} requests)", file=sys.stderr)

    out = args.out_dir / "private_candidates.jsonl"
    out.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in records), encoding="utf-8")
    print(json.dumps({"private_candidates": len(records), "skipped": skipped}))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (httpx.HTTPError, OSError, subprocess.SubprocessError, ValueError):
        raise SystemExit("Private DT acquisition failed. Check network, cache and PDF tooling.") from None
