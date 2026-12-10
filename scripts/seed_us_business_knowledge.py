"""Load a small reviewed set of U.S. federal business guidance pages from local files into the matrix.

Only official SBA and IRS source references are accepted. This explicit command is not run at app
startup. Content is reference data, not instructions. Supply reviewed local HTML files; this
module performs no network acquisition. The U.S.-government-work classification is limited
to official agency-authored material extracted from those files.
"""
from __future__ import annotations

from datetime import datetime, timezone
from html.parser import HTMLParser
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import greenco_knowledge_matrix as matrix

MAX_PAGE_BYTES = 2_000_000
ALLOWED_HOSTS = {"www.sba.gov", "www.irs.gov"}
SOURCES = (
    {
        "url": "https://www.sba.gov/counseling/plan-your-business/",
        "title": "SBA — Plan Your Business",
        "publisher": "U.S. Small Business Administration",
        "local_filename": "sba-plan-your-business.html",
    },
    {
        "url": "https://www.sba.gov/counseling/launch-your-business/",
        "title": "SBA — Launch Your Business",
        "publisher": "U.S. Small Business Administration",
        "local_filename": "sba-launch-your-business.html",
    },
    {
        "url": "https://www.irs.gov/businesses/small-businesses-self-employed",
        "title": "IRS — Small Businesses and Self-Employed",
        "publisher": "Internal Revenue Service",
        "local_filename": "irs-small-businesses-self-employed.html",
    },
    {
        "url": "https://www.irs.gov/businesses/small-businesses-self-employed/how-should-i-record-my-business-transactions",
        "title": "IRS — How to Record Business Transactions",
        "publisher": "Internal Revenue Service",
        "local_filename": "irs-record-business-transactions.html",
    },
)


class BusinessSourceError(ValueError):
    pass


class VisibleText(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []
        self.skip_depth = 0
        self.title_parts = []
        self.in_title = False

    def handle_starttag(self, tag, attrs):
        if tag in {"script", "style", "noscript", "svg"}:
            self.skip_depth += 1
        if tag == "title":
            self.in_title = True
        if tag in {"p", "li", "h1", "h2", "h3", "h4", "tr", "br"}:
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if tag in {"script", "style", "noscript", "svg"} and self.skip_depth:
            self.skip_depth -= 1
        if tag == "title":
            self.in_title = False
        if tag in {"p", "li", "h1", "h2", "h3", "h4", "tr", "br"}:
            self.parts.append("\n")

    def handle_data(self, data):
        if self.skip_depth:
            return
        clean = re.sub(r"\s+", " ", data).strip()
        if clean:
            self.parts.append(clean)
            if self.in_title:
                self.title_parts.append(clean)

    def text(self):
        return re.sub(r"\n{3,}", "\n\n", "\n".join(self.parts)).strip()


def extract_visible_text(html: str) -> str:
    parser = VisibleText()
    parser.feed(html)
    result = parser.text()
    if len(result) < 300:
        raise BusinessSourceError("Page text was unexpectedly short; do not ingest.")
    return result


def load_local_page(source: dict, corpus_dir: str | Path) -> tuple[str, str]:
    """Load one reviewed agency page from a local corpus directory; never access the network."""
    root = Path(corpus_dir).expanduser().resolve(strict=True)
    if not root.is_dir():
        raise BusinessSourceError("Local business corpus path must be a directory.")
    filename = source.get("local_filename")
    if not isinstance(filename, str) or not filename or Path(filename).name != filename:
        raise BusinessSourceError("Source has no safe local corpus filename.")
    path = (root / filename).resolve(strict=True)
    if path.parent != root or not path.is_file():
        raise BusinessSourceError("Local source file must be a regular file inside the corpus directory.")
    if path.stat().st_size > MAX_PAGE_BYTES:
        raise BusinessSourceError("Local source page exceeded the bounded input size.")
    try:
        html = path.read_text(encoding="utf-8")
    except UnicodeDecodeError as exc:
        raise BusinessSourceError("Local source page is not valid UTF-8.") from exc
    return extract_visible_text(html), "local_file"


def seed(corpus_dir: str | Path | None = None) -> dict:
    if os.environ.get("GREENCO_BUSINESS_KNOWLEDGE_JURISDICTION", "").strip().upper() != "US":
        raise BusinessSourceError("Set GREENCO_BUSINESS_KNOWLEDGE_JURISDICTION=US for this federal-source pack.")
    if not matrix.database.database_url():
        raise BusinessSourceError("DATABASE_URL is required.")
    if corpus_dir is None:
        raise BusinessSourceError("Provide a local corpus directory; direct network downloads are disabled.")
    retrieved_at = datetime.now(timezone.utc).isoformat()
    ingested = []
    for item in SOURCES:
        content, acquisition_method = load_local_page(item, corpus_dir)
        if len(content) > matrix.MAX_DOCUMENT_CHARS:
            raise BusinessSourceError("Extracted source exceeds the knowledge-matrix document limit.")
        source = matrix.register_source(
            canonical_url=item["url"], title=item["title"], publisher=item["publisher"],
            source_type="official_guidance", authority_level="official_guidance",
            jurisdiction_code="US", version_label="current",
            license_status="public_domain", review_status="approved",
            metadata={
                "retrieved_at": retrieved_at, "acquisition_method": acquisition_method,
                "local_filename": item["local_filename"],
                "storage_basis": "official U.S. federal agency-authored material; verify before redistribution",
            },
        )
        result = matrix.ingest_document(
            source["source_id"], content, title=item["title"],
            metadata={"retrieved_at": retrieved_at, "jurisdiction": "US", "source_url": item["url"]},
        )
        ingested.append({"title": item["title"], "characters": len(content), **result})
    results = matrix.search(
        "business transactions journals ledgers recordkeeping",
        limit=10, jurisdiction_code="US",
    )
    if not results:
        raise BusinessSourceError("Post-ingestion business retrieval smoke test returned no results.")
    return {
        "status": "completed", "sources_ingested": len(ingested),
        "documents": ingested, "retrieval_smoke_test": "passed",
        "jurisdiction": "US", "retrieved_at": retrieved_at,
    }


if __name__ == "__main__":
    import argparse
    import json
    parser = argparse.ArgumentParser(description="Seed U.S. agency guidance from locally supplied HTML files.")
    parser.add_argument("--corpus-dir", required=True, help="Directory containing the four reviewed local HTML files")
    args = parser.parse_args()
    print(json.dumps(seed(args.corpus_dir), indent=2, default=str))
