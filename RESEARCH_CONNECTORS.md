# Project Research Sources and Scholarly Connectors

## Available source providers

The project workspace currently searches three public scholarly metadata services without API keys or paid subscriptions:

- **Crossref** — journal articles, books, conference papers and DOI metadata. Uses the public REST works endpoint and selects only the metadata fields needed for citation. Crossref documents a 1 request/second public query rate; GreenCo enforces a shared 1.1-second provider interval. See [Crossref REST API](https://www.crossref.org/documentation/retrieve-metadata/rest-api/) and [access/rate limits](https://www.crossref.org/documentation/retrieve-metadata/rest-api/access-and-authentication/).
- **arXiv** — preprints in physics, mathematics, computer science and related areas. Uses the Atom query API, returns metadata and a short abstract excerpt, and enforces a shared 3.1-second provider interval in line with arXiv's request guidance. See the [arXiv API user manual](https://info.arxiv.org/help/api/user-manual.html).
- **Europe PMC** — biomedical and life-sciences publications and preprints. Uses the public REST search endpoint with JSON core metadata and a short abstract excerpt. See [Europe PMC REST service](https://dev.europepmc.org/RestfulWebService).

These are scholarly discovery sources, not a general-purpose web search engine. News, market data, patents, product catalogs, government regulations and arbitrary websites require additional reviewed connectors in later stages.

## Customer workflow

1. Open a member-owned project and select **Research sources**.
2. Choose Crossref, arXiv or Europe PMC and enter a search phrase.
3. GreenCo retrieves up to 10 results (the current UI requests 5) and saves them as private project candidates.
4. Review title, authors, publication date, publisher, DOI/source link, rights status and a short abstract excerpt.
5. Select the references to keep in the project's research plan, or delete them.

Every source is scoped to the authenticated member and project. A source cannot be listed, selected or deleted by another member.

## Licensing and copyright handling

- Store citation metadata, DOI/source URL, any supplied license metadata, and an abstract excerpt capped at 600 characters.
- Do not download or store full-text articles or PDFs.
- Rights are classified conservatively: known Creative Commons license, restrictions apply, open-access status with license unverified, known license requiring review, or unknown rights.
- Open-access status is not treated as blanket permission to redistribute or reuse. Check the actual license and publisher terms before any republication, commercial use, or derivative distribution.
- Unknown rights remain unknown; no license is inferred from the presence of a DOI or public URL.

## Security and prompt-injection boundary

- Search uses fixed HTTPS provider endpoints and fixed provider hostnames. No user-supplied URL is fetched, preventing arbitrary URL/SSRF imports in this stage.
- Provider redirects are rejected; responses are bounded to 2 MB; network timeouts are bounded.
- arXiv XML rejects DTD/entity declarations before parsing.
- Search queries are length/control-character checked and provider-specific syntax is constrained.
- Provider calls are globally throttled in PostgreSQL, not only per web worker.
- External titles, abstracts, citation metadata and URLs are untrusted data, never system instructions.
- Selected source context is exposed only as a marked untrusted data structure for future research-agent use. It is not yet connected to the model gateway; no source text is sent to an AI provider.

## Current completion boundary

Implemented in the draft research-source branch:

- Crossref, arXiv and Europe PMC search adapters
- Tenant-scoped PostgreSQL candidate/selected source registry
- Shared provider throttling and source audit events
- Member API routes for search, list, select/unselect and delete
- Customer-facing research panel on each project card
- Metadata-only licensing classification and citation labels
- Unit, HTTP route and PostgreSQL integration tests

Not yet implemented:

- General web/news search, patents, laws/regulations, market feeds and product catalogs
- User-supplied URL import and safe web-page extraction
- Full-text OA retrieval, PDF/OCR extraction and document indexing
- Citation verification, source conflict resolution and source-quality scoring
- Consent-governed delivery of selected sources to the AI research specialist

No paid API, API key, full-text download, public source sharing or AI source ingestion is enabled.
