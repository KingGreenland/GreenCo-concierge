"""Public scholarly metadata connectors with fixed HTTPS endpoints.

Only provider search endpoints are contacted. No user-supplied URL is fetched.
Returned titles, abstracts and metadata are untrusted source data, never policy.
"""
from __future__ import annotations

import hashlib
import html
import json
import re
import urllib.parse
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from html.parser import HTMLParser
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, Request, build_opener

MAX_RESPONSE_BYTES = 2 * 1024 * 1024
MAX_EXCERPT_CHARS = 600
MAX_RESULTS = 10
TIMEOUT_SECONDS = 12

PROVIDERS = {
    "crossref": {
        "label": "Crossref scholarly works",
        "description": "Journal articles, books, conference papers and DOI metadata",
        "host": "api.crossref.org",
        "minimum_interval_seconds": 1.1,
    },
    "arxiv": {
        "label": "arXiv preprints",
        "description": "Physics, mathematics, computer science and related preprints",
        "host": "export.arxiv.org",
        "minimum_interval_seconds": 3.1,
    },
    "europe_pmc": {
        "label": "Europe PMC",
        "description": "Biomedical and life-sciences publications and preprints",
        "host": "www.ebi.ac.uk",
        "minimum_interval_seconds": 1.1,
    },
}


class ResearchProviderError(RuntimeError):
    code = "research_provider_error"


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class _TextExtractor(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []

    def handle_data(self, data):
        self.parts.append(data)

    def text(self):
        return re.sub(r"\s+", " ", " ".join(self.parts)).strip()


def _strip_markup(value):
    if not isinstance(value, str):
        return ""
    parser = _TextExtractor()
    try:
        parser.feed(value)
        parser.close()
        return html.unescape(parser.text())
    except Exception:
        return re.sub(r"\s+", " ", re.sub(r"<[^>]*>", " ", value)).strip()


def _fetch(url, expected_host, accept):
    parsed = urllib.parse.urlsplit(url)
    if parsed.scheme != "https" or parsed.hostname != expected_host or parsed.username or parsed.password or parsed.fragment:
        raise ResearchProviderError("Research connector attempted an unapproved endpoint.")
    request = Request(url, headers={
        "Accept": accept,
        "User-Agent": "GreenCoGlobal-Research/1.0 (scholarly metadata search)",
    })
    try:
        opener = build_opener(_NoRedirect)
        with opener.open(request, timeout=TIMEOUT_SECONDS) as response:
            if response.status != 200:
                raise ResearchProviderError("The research provider returned an unsuccessful response.")
            raw = response.read(MAX_RESPONSE_BYTES + 1)
    except HTTPError as exc:
        if exc.code == 429:
            raise ResearchProviderError("The research provider rate limit was reached; try again later.") from exc
        raise ResearchProviderError("The research provider could not complete the search.") from exc
    except (URLError, TimeoutError, OSError) as exc:
        raise ResearchProviderError("The research provider is temporarily unavailable.") from exc
    if len(raw) > MAX_RESPONSE_BYTES:
        raise ResearchProviderError("The research provider response exceeded the safe size limit.")
    return raw


def _safe_query(query):
    if not isinstance(query, str):
        raise ValueError("Enter a research search phrase.")
    query = re.sub(r"\s+", " ", query).strip()
    if len(query) < 3 or len(query) > 240:
        raise ValueError("Research queries must be between 3 and 240 characters.")
    if any(ord(char) < 32 for char in query):
        raise ValueError("The research query contains unsupported control characters.")
    return query


def _rights(license_url="", open_access=False, license_name=""):
    value = ((license_url or "") + " " + (license_name or "")).lower()
    if any(marker in value for marker in ("creativecommons.org/licenses/by-sa/", "creativecommons.org/licenses/by-nc/", "cc by-sa", "cc by-nc")):
        return "open_license_restrictions_apply"
    if any(marker in value for marker in ("creativecommons.org/publicdomain/zero", "creativecommons.org/licenses/by/", "cc0", "cc by ", "creative commons attribution")):
        return "open_license"
    if license_url:
        return "license_known_review_terms"
    if open_access:
        return "open_access_license_unverified"
    return "unknown_rights"


def _result(provider, external_id, title, authors=None, publisher="", published_at="", doi="", source_url="", license_url="", open_access=False, excerpt="", license_name=""):
    title = _strip_markup(title)[:500]
    authors = authors if isinstance(authors, list) else []
    authors = [_strip_markup(name)[:120] for name in authors[:20] if isinstance(name, str) and name.strip()]
    publisher = _strip_markup(publisher)[:200]
    published_at = str(published_at or "")[:40]
    doi = str(doi or "").strip()[:255]
    source_url = str(source_url or "").strip()[:2048]
    license_url = str(license_url or "").strip()[:2048]
    excerpt = _strip_markup(excerpt)[:MAX_EXCERPT_CHARS]
    if not external_id or not title or not source_url.startswith("https://"):
        return None
    metadata = {
        "provider_id": provider,
        "external_id": str(external_id)[:300],
        "title": title,
        "authors": authors,
        "publisher": publisher,
        "published_at": published_at,
        "doi": doi,
        "source_url": source_url,
        "license_url": license_url,
        "license_name": str(license_name or "")[:120],
        "rights_status": _rights(license_url, open_access, license_name),
        "abstract_excerpt": excerpt,
    }
    canonical = json.dumps(metadata, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    metadata["source_hash"] = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
    metadata["retrieved_at"] = datetime.now(timezone.utc).isoformat()
    metadata["citation_label"] = _citation_label(metadata)
    return metadata


def _citation_label(source):
    authors = source["authors"]
    author_label = authors[0] + " et al." if len(authors) > 1 else (authors[0] if authors else source["publisher"] or source["provider_id"])
    year = source["published_at"][:4] if source["published_at"] else "n.d."
    doi = " DOI: " + source["doi"] if source["doi"] else ""
    return (author_label + " (" + year + "). " + source["title"] + "." + doi)[:900]


def search_crossref(query, limit=5):
    query = _safe_query(query)
    limit = max(1, min(MAX_RESULTS, int(limit)))
    params = urllib.parse.urlencode({
        "query.bibliographic": query,
        "rows": limit,
        "select": "DOI,title,author,publisher,published,published-print,published-online,URL,license,type,abstract,container-title",
    })
    raw = _fetch("https://api.crossref.org/works?" + params, "api.crossref.org", "application/json")
    try:
        items = json.loads(raw.decode("utf-8"))["message"]["items"]
    except (UnicodeDecodeError, json.JSONDecodeError, KeyError, TypeError) as exc:
        raise ResearchProviderError("Crossref returned an unexpected metadata response.") from exc
    results = []
    for item in items[:limit]:
        doi = item.get("DOI", "")
        title = (item.get("title") or [""])[0]
        authors = [
            " ".join(part for part in (author.get("given", ""), author.get("family", "")) if part)
            for author in item.get("author", []) if isinstance(author, dict)
        ]
        date = item.get("published-print") or item.get("published-online") or item.get("published") or {}
        date_parts = date.get("date-parts", [[]])[0] if isinstance(date, dict) else []
        published = "-".join(str(value).zfill(2) if index > 0 else str(value) for index, value in enumerate(date_parts)) if date_parts else ""
        licenses = item.get("license") or []
        license_url = licenses[0].get("URL", "") if licenses and isinstance(licenses[0], dict) else ""
        url = item.get("URL") or ("https://doi.org/" + doi if doi else "")
        result = _result(
            "crossref", "doi:" + doi if doi else url, title, authors,
            (item.get("container-title") or [item.get("publisher", "")])[0],
            published, doi, url, license_url, False, item.get("abstract", ""),
        )
        if result:
            results.append(result)
    return results


def _arxiv_query(query):
    safe = re.sub(r"[^A-Za-z0-9 _.-]", " ", query)
    safe = re.sub(r"\s+", " ", safe).strip()
    if len(safe) < 3:
        raise ValueError("Use at least three letters or numbers for an arXiv search.")
    return "all:" + safe


def search_arxiv(query, limit=5):
    query = _safe_query(query)
    limit = max(1, min(MAX_RESULTS, int(limit)))
    params = urllib.parse.urlencode({
        "search_query": _arxiv_query(query),
        "start": 0,
        "max_results": limit,
        "sortBy": "relevance",
        "sortOrder": "descending",
    })
    raw = _fetch("https://export.arxiv.org/api/query?" + params, "export.arxiv.org", "application/atom+xml")
    if b"<!DOCTYPE" in raw.upper() or b"<!ENTITY" in raw.upper():
        raise ResearchProviderError("arXiv returned an unsupported XML document type.")
    try:
        root = ET.fromstring(raw)
    except ET.ParseError as exc:
        raise ResearchProviderError("arXiv returned invalid XML metadata.") from exc
    atom = "{http://www.w3.org/2005/Atom}"
    arxiv = "{http://arxiv.org/schemas/atom}"
    results = []
    for entry in root.findall(atom + "entry")[:limit]:
        entry_id = (entry.findtext(atom + "id") or "").strip()
        external_id = entry_id.rsplit("/abs/", 1)[-1].split("v", 1)[0] if "/abs/" in entry_id else entry_id
        authors = [author.findtext(atom + "name", default="") for author in entry.findall(atom + "author")]
        license_url = ""
        for link in entry.findall(atom + "link"):
            if link.attrib.get("rel") == "license":
                license_url = link.attrib.get("href", "")
        result = _result(
            "arxiv", "arxiv:" + external_id, entry.findtext(atom + "title", default=""),
            authors, "arXiv", entry.findtext(atom + "published", default=""),
            "", entry_id.replace("http://", "https://", 1), license_url, False, entry.findtext(atom + "summary", default=""),
        )
        if result:
            results.append(result)
    return results


def search_europe_pmc(query, limit=5):
    query = _safe_query(query)
    limit = max(1, min(MAX_RESULTS, int(limit)))
    phrase = '"' + query.replace("\\", "\\\\").replace('"', '\\"') + '"'
    params = urllib.parse.urlencode({
        "query": "TITLE_ABS:" + phrase,
        "format": "json",
        "resultType": "core",
        "pageSize": limit,
    })
    raw = _fetch(
        "https://www.ebi.ac.uk/europepmc/webservices/rest/search?" + params,
        "www.ebi.ac.uk", "application/json",
    )
    try:
        items = json.loads(raw.decode("utf-8"))["resultList"]["result"]
    except (UnicodeDecodeError, json.JSONDecodeError, KeyError, TypeError) as exc:
        raise ResearchProviderError("Europe PMC returned an unexpected metadata response.") from exc
    results = []
    for item in items[:limit]:
        doi = item.get("doi", "")
        pmcid = item.get("pmcid", "")
        pmid = item.get("pmid", "")
        if not (doi or pmcid or pmid):
            continue
        external = "doi:" + doi if doi else ("pmcid:" + pmcid if pmcid else "pmid:" + pmid)
        url = "https://doi.org/" + doi if doi else (
            "https://europepmc.org/articles/" + pmcid if pmcid else "https://europepmc.org/article/MED/" + pmid
        )
        license_name = item.get("license", "")
        license_url = license_name if isinstance(license_name, str) and license_name.startswith("https://") else ""
        open_access = str(item.get("isOpenAccess", "")).upper() == "Y"
        result = _result(
            "europe_pmc", external, item.get("title", ""),
            [item.get("authorString", "")] if item.get("authorString") else [],
            item.get("journalTitle", ""), item.get("firstPublicationDate") or item.get("pubYear", ""),
            doi, url, license_url, open_access, item.get("abstractText", ""), license_name,
        )
        if result:
            # _rights already distinguishes a known license label from an
            # open-access flag with no license information. Do not overwrite
            # verified CC license classifications merely because Europe PMC
            # supplies the license as a label rather than a URL.
            results.append(result)
    return results


def search(provider, query, limit=5):
    handlers = {
        "crossref": search_crossref,
        "arxiv": search_arxiv,
        "europe_pmc": search_europe_pmc,
    }
    handler = handlers.get(provider)
    if handler is None:
        raise ValueError("Choose Crossref, arXiv or Europe PMC.")
    return handler(query, limit)


def capability_status():
    return {
        "providers": [
            {"id": key, "label": value["label"], "description": value["description"]}
            for key, value in PROVIDERS.items()
        ],
        "arbitrary_url_fetching": False,
        "full_text_download": False,
        "api_keys_required": False,
        "metadata_only": True,
        "abstract_excerpt_max_chars": MAX_EXCERPT_CHARS,
        "maximum_results_per_provider": MAX_RESULTS,
    }
