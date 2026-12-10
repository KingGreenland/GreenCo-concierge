# Sitewide capability and archive current-base acceptance

This document exists to ensure the complete current-base port runs through exact-head CI. The feature source is carried from PR #182 and PR #183, then reconciled with the current Clone base, the 27-volume knowledge index, English Language Volume 1, and the offline 13-agent communication contract.

Required checks: full regression, CodeQL, disposable PostgreSQL archive create/retrieve/restore, portable manifest integrity, 27-volume read-only source coverage, fail-closed key provider, customer-rights deny-by-default tests, and source inventory completeness.

No live Matrix database, Render service, Master system, external provider, managed KMS, or production/customer data is part of this acceptance. No deployment or migration is authorized.
