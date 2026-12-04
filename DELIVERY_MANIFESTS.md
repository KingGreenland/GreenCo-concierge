# Project Delivery Manifests

## Purpose

A delivery manifest is the review packet for a member-owned project. It identifies the editable/source files and records build/run instructions, declared dependencies and licenses, test evidence, limitations, change log and acceptance criteria.

## Member APIs

- `GET /api/member/projects/{project_id}/deliveries` lists the signed-in member's delivery records.
- `GET /api/member/projects/{project_id}/deliveries/{delivery_id}` retrieves one owner-scoped manifest.
- `POST /api/member/projects/{project_id}/deliveries` submits a manifest while the project is in `review`.
- `POST /api/member/projects/{project_id}/deliveries/{delivery_id}/accept` requires `{"accept_delivery": true}` and changes the project to `delivered`.
- `POST /api/member/projects/{project_id}/deliveries/{delivery_id}/reject` requires `{"reject_delivery": true}` and may include a review note.

All routes require same-origin requests and member authentication. Records are tenant-scoped by member and project.

## Manifest requirements

- 1–20 project files, each identified by file ID, role and SHA-256.
- Every file must belong to the member/project, match its stored hash and have a completed clean malware scan.
- Include a test report file. Software/code deliverables also require at least one passing test.
- Failed test count must be zero to submit as ready for review.
- Build/run instructions, dependencies, licenses, limitations, change log and acceptance criteria must be explicit.
- The database retains a snapshot of the manifest and file references. Referenced files cannot be deleted while a delivery record retains them.
- Source file contents are not copied into the manifest.

## Approval and release boundary

Member acceptance is an acknowledgement that the described deliverable was received. It is not a patent clearance, legal opinion, production/manufacturing approval, public publishing authorization, vendor handoff approval, or production deployment authorization. The separate IP/security release gate remains mandatory and is not bypassed by delivery acceptance.

License and dependency entries are declarations supplied for review; they are not independently verified by this module. A human reviewer must check them before consequential use.

## Current limitations

- This stage stores and validates the manifest and acceptance state; it does not create build artifacts, package applications, execute acceptance tests or generate downloadable bundles.
- File scanning depends on a configured private ClamAV service and scanner worker. When scanning is unavailable, files remain quarantined and cannot be included in a delivery.
- No customer-facing UI for manifest authoring or acceptance is added yet.
- Exact-head regression, PostgreSQL integration and CodeQL checks must pass before this stage is accepted.
