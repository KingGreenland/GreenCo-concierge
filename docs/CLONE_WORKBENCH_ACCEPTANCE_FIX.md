# Clone workbench acceptance contract correction

Date: 2026-12-09 (ET)

## Finding
The site-level Clone acceptance check was reading a capability response using keys that the workbench does not return. The workbench contract exposes `available` and `not_available`, with `allowlisted_source_read`; the acceptance check expected `capabilities`, `unavailable_capabilities`, and `allowlisted_program_source_read`. This caused a false-negative workbench_access result for every Clone agent facade even though the bounded methods were implemented.

## Correction
- Align the site acceptance check with the actual capability schema.
- Advertise portable bundle integrity verification as an available bounded workbench capability.
- Add regression assertions for static review, hash-pinned proposals, portable bundle verification, and the existing repository-write denial.

## Safety boundary
The workbench remains clone-repository-only and read/review/proposal-only. Repository writes, commits, PR creation by agents, code execution, network access, database/Matrix access, secret access, and deployment remain unavailable through the agent facade. Owner review remains required for proposed changes.

## Verification
The source correction is committed on the isolated Clone service branch. A pull-request CI run is requested to verify the exact candidate. The live Clone deployment is not changed by this verification branch.
