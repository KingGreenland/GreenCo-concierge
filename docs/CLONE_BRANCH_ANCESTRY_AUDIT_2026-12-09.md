# Clone Branch Ancestry Comparison Audit — 2026-12-09

Base branch: `fix/librarian-retrieval-observability-and-gap-gating`  
Base head observed before this audit: `1e1a4eb5780d7a8cc34287ac8e3b9ce0897aaa55`  
Source inventory: `docs/CLONE_BRANCH_HEAD_INVENTORY_2026-12-09.md` (160 branch heads).  
Method: GitHub compare API, exact base/head commit SHAs. `ahead_by` and `behind_by` are relative to the base. This is ancestry comparison, not proof of safe integration or backup integrity.

| Branch | Exact head SHA | Compare status | Ahead | Behind | Merge-base SHA | Commits |
|---|---|---:|---:|---:|---|---:|
| `audit/verify-candidate-8d44-2026-12-04` | `85d6f5a586fc40c0423a5c42c0f5348c55bd4012` | diverged | 1 | 2834 | `n/a` | 1 |
| `audit/verify-consolidated-candidate-2026-12-04` | `41b08cff4cbc879962ece2adbf194c7cfb8557a2` | diverged | 1 | 2844 | `n/a` | 1 |
| `backup/clone-writing-language-2026-12-08-b58e61a` | `b58e61a3cea5a6c2a0bcaa7ae11184ebca285dfe` | diverged | 144 | 908 | `n/a` | 144 |
| `dependabot/github_actions/actions/checkout-7` | `d6f020b48fa55166d8a084d475a575a5911f6346` | diverged | 70 | 3175 | `n/a` | 70 |
| `dependabot/github_actions/actions/setup-python-7` | `0e355476485989828b0a6486039f99a5b726b2dd` | diverged | 1 | 3247 | `n/a` | 1 |
| `dependabot/github_actions/github/codeql-action-4` | `8edfeef628a82d923f7065df6ec6ee3894113c19` | diverged | 1 | 3247 | `n/a` | 1 |
| `dependabot/pip/google-auth-gte-2.63.1-and-lt-3` | `6da9b6d02d0f002f51e42bda23c26674fec29108` | diverged | 1 | 3208 | `n/a` | 1 |
| `dependabot/pip/psycopg-gte-3.3.9-and-lt-4` | `7b7f531e2d152fdef7273291e5b7e6f9c9c60ee4` | diverged | 1 | 3235 | `n/a` | 1 |
| `design/premium-green-visual-overhaul` | `d22a4537bc360939850d7a1c6b6417282e3ac9eb` | behind | 0 | 3266 | `n/a` | 0 |
| `development` | `98a9b069375ab301f932cd75a0dac4be906034c0` | diverged | 111 | 2238 | `n/a` | 111 |

## Scope and limits
- This first batch covers 10 of 159 non-active branches.
- Continue in batches and re-enumerate current branch heads before final reconciliation.
- Branch names and head SHAs are point-in-time observations. Moving branches require fresh comparison.
- No merge, branch rewrite, deletion, backup creation, restore, deployment, or runtime action was performed.
- An ahead/diverged branch is only a candidate for source review, not a safe merge recommendation.
