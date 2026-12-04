# Private Project Artifacts and Version History

## What this stage provides

Each member project has a private, versioned artifact library. Members can upload a source file, document, image or CAD asset, keep successive versions under the same filename, download the exact version, approve or reject a draft, and mark an approved item delivered to the project.

Artifacts are stored as PostgreSQL binary records scoped to the authenticated member and project. They do not receive public URLs and are always downloaded as attachments.

## Supported file families

The artifact library reuses the project file validator and supports common formats including:

- Source and configuration: Python, JavaScript, TypeScript, C/C++, Java, Go, Rust, JSON, YAML, TOML, text and Markdown
- CAD and geometry: DXF, STEP/STP, STL, OBJ/MTL, OpenSCAD and G-code
- Documents and data: PDF, DOCX, XLSX, PPTX, CSV, XML, HTML and CSS
- Images: PNG, JPEG, GIF and WebP
- SVG is accepted as text but downloaded only; it is never rendered inline

The format list is intentionally bounded. Proprietary CAD formats, macro-enabled Office files, archives and arbitrary executables are not accepted.

## Versioning and storage limits

- A repeated filename creates the next version; previous versions remain available.
- Maximum file size: 10 MB.
- Maximum project storage: 50 MB across all versions.
- Maximum member storage: 100 MB across projects.
- Maximum artifact records per project: 100.
- Each version records a SHA-256 hash, size, content type, source, status and timestamps.

## Approval lifecycle

- **Draft** — newly uploaded or internally generated artifact; available for private download.
- **Validated** — reserved for a future automated validation/scanning integration; not currently assigned by this stage.
- **Approved** — the member explicitly approves the artifact for the project workflow.
- **Delivered** — the member explicitly marks the approved artifact delivered to the project.
- **Rejected** — the member rejects the artifact.

Only a member action can approve, reject or mark an artifact delivered. Draft and rejected records can be deleted. Approved and delivered records are retained for audit.

Approval is a workflow decision only. It is not malware scanning, code validation, patent review, production authorization or permission to execute the file.

## Security boundary

- All artifacts are private and tenant-scoped.
- Downloads use \`application/octet-stream\`, \`Content-Disposition: attachment\`, \`X-Content-Type-Options: nosniff\` and a sandbox content policy.
- No inline previews, public file URLs, AI indexing, code execution or sandbox transfer are enabled.
- Newly uploaded artifacts remain \`unscanned\`; AI access remains off.
- Artifact storage is separate from project attachments and the code-testing queue. The existing isolated file-scanner worker can process both queues when a private ClamAV endpoint is configured.
- Project deletion cascades to stored artifacts.

## Current limitation

This stage establishes storage, versioning and human workflow. It does not yet connect the model gateway to produce files automatically, generate images/CAD, retrieve build outputs from Render Sandboxes, preview 3D/CAD models, or deliver files to customers. Malware scanning is implemented as an opt-in worker integration but remains inactive until a private ClamAV endpoint and worker are configured.
