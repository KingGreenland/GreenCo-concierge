"""Fetch a small allowlisted set of U.S. federal business guidance pages into the matrix.

Only official SBA and IRS pages are accepted. This explicit command is not run at app
startup. Content is reference data, not instructions. Re-check agency terms and source
availability before use; the U.S.-government-work classification is limited to the
official agency-authored material extracted from these pages.
"""
from __future__ import annotations

from datetime import datetime, timezone
from html.parser import HTMLParser
import os
import re
import sys
from pathlib import Path
from urllib.parse import urlparse
import urllib.request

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
    },
    {
        "url": "https://www.sba.gov/counseling/launch-your-business/",
        "title": "SBA — Launch Your Business",
        "publisher": "U.S. Small Business Administration",
    },
    {
        "url": "https://www.irs.gov/businesses/small-businesses-self-employed",
        "title": "IRS — Small Businesses and Self-Employed",
        "publisher": "Internal Revenue Service",
    },
    {
        "url": "https://www.irs.gov/businesses/small-businesses-self-employed/how-should-i-record-my-business-transactions",
        "title": "IRS — How to Record Business Transactions",
        "publisher": "Internal Revenue Service",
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


def fetch_page(source: dict) -> tuple[str, str]:
    url = source["url"]
    host = urlparse(url).hostname
    if host not in ALLOWED_HOSTS:
        raise BusinessSourceError("Source host is not allowlisted.")
    request = urllib.request.Request(
        url, headers={"User-Agent": "GreenCo-Knowledge-Matrix/1.0", "Accept": "text/html"},
    )
    with urllib.request.urlopen(request, timeout=45) as response:
        final_host = urlparse(response.geturl()).hostname
        if final_host not in ALLOWED_HOSTS:
            raise BusinessSourceError("Redirect left the official-source allowlist.")
        content_type = response.headers.get("Content-Type", "")
        if "text/html" not in content_type.lower():
            raise BusinessSourceError("Expected an HTML source page.")
        raw = response.read(MAX_PAGE_BYTES + 1)
    if len(raw) > MAX_PAGE_BYTES:
        raise BusinessSourceError("Source page exceeded the bounded download size.")
    try:
        html = raw.decode("utf-8")
    except UnicodeDecodeError:
        html = raw.decode("utf-8", errors="replace")
    return extract_visible_text(html), final_host


def seed() -> dict:
    if os.environ.get("GREENCO_BUSINESS_KNOWLEDGE_JURISDICTION", "").strip().upper() != "US":
        raise BusinessSourceError("Set GREENCO_BUSINESS_KNOWLEDGE_JURISDICTION=US for this federal-source pack.")
    if not matrix.database.database_url():
        raise BusinessSourceError("DATABASE_URL is required.")
    retrieved_at = datetime.now(timezone.utc).isoformat()
    ingested = []
    for item in SOURCES:
        content, host = fetch_page(item)
        if len(content) > matrix.MAX_DOCUMENT_CHARS:
            raise BusinessSourceError("Extracted source exceeds the knowledge-matrix document limit.")
        source = matrix.register_source(
            canonical_url=item["url"], title=item["title"], publisher=item["publisher"],
            source_type="official_guidance", authority_level="official_guidance",
            jurisdiction_code="US", version_label="current",
            license_status="public_domain", review_status="approved",
            metadata={
                "retrieved_at": retrieved_at, "final_host": host,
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
    import json
    print(json.dumps(seed(), indent=2, default=str))
