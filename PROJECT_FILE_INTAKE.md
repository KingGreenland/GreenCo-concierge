# Private Project File and Media Intake

## Purpose

The member project workspace accepts reference material needed to create a website, application, document, image/media brief, product design or engineering artifact. Attachments belong to one authenticated member and one project. The upload API never trusts a member ID supplied by the browser.

## Supported formats

- Images: PNG, JPEG, GIF, WebP, HEIC, HEIF, AVIF
- Video: MP4, MOV, WebM
- Audio: MP3, WAV, M4A
- Documents: PDF, DOCX, XLSX, PPTX
- Text/data: TXT, Markdown, CSV, JSON, YAML
- Source/reference files stored as inert text: Python, JavaScript, HTML, CSS, XML
- CAD/3D references: DXF, STEP/STP, STL, OBJ, MTL

The server validates the file extension and content structure/signature. The browser's MIME declaration is not trusted. Office Open XML archives are checked for expected entries, unsafe paths, excessive expansion and suspicious archive structure. This is intake validation, not a guarantee that every document is harmless or semantically valid.

## Limits and storage

- 10 MB per file
- 30 MB per project
- 100 MB per member
- 30 files per project
- PostgreSQL BYTEA private storage; no public object URL or static file path
- Every file is associated with a project and member foreign key
- Owner-scoped list, download and deletion; download responses are attachments with `nosniff`, no-store and sandbox headers

These limits are conservative initial defaults and can be tuned after measured use. Database storage is suitable for the current beta-sized intake but is not the eventual large-media storage architecture. A future private object-storage adapter should preserve tenant-scoped authorization, private bucket policy, signed short-lived downloads, encryption, retention and deletion semantics. No paid storage service is configured.

## Malware scanning and processing gate

Uploads enter a durable `quarantined` scan queue. The optional `project_file_scanner.py` worker uses `clamd_scanner.py` and ClamAV's INSTREAM protocol:

- Configure either `CLAMD_SOCKET_PATH` for a local Unix socket or `CLAMD_HOSTPORT` for a private `host:port`.
- TCP mode rejects any DNS result that is not private, loopback or link-local. ClamAV TCP must never be exposed to the public internet.
- Scanner timeouts, errors, malformed responses and missing configuration never count as clean.
- A malware signature moves the file to `rejected`; a successful verdict moves it to `clean`.
- Scan attempts are bounded and claimed transactionally so concurrent workers do not scan the same file.
- Scan events are recorded in the project event history and a dedicated scan audit table.

Run the worker only after a private ClamAV service is available:

```bash
python project_file_scanner.py
```

Without scanner configuration the worker exits with `scanner_not_configured` and claims no files. Do not mark uploads clean manually to bypass this control.

A clean scan is not permission to run a program or to disclose a customer's content to an AI provider. The future model gateway may retrieve only a clean file through `get_ai_eligible_file(member_id, project_id, file_id)`; that function enforces both ownership and clean scan status. Agent access remains disabled until a separate, explicit customer consent and model-provider privacy gate is implemented.

## Current completion boundary

Implemented in draft PR #49:

- Member workspace upload, list, download and delete controls
- Authenticated same-origin API routes and rate limits
- Filename/content validation, quota enforcement and member/project isolation
- Private PostgreSQL persistence and audit events
- ClamAV scanner client, fail-closed durable scan queue and worker entrypoint
- Unit tests, HTTP route tests and PostgreSQL integration tests

Not yet activated or completed:

- A private ClamAV service and worker deployment
- Runtime acceptance through a signed-in browser against a configured staging database
- Private object storage for large video/audio/media workloads
- Image/document extraction, OCR, CAD parsing, preview generation and AI ingestion
- Customer consent controls and model-gateway access to clean files

No production merge, deployment, paid service, public file sharing, file execution or live AI access is part of this stage.
