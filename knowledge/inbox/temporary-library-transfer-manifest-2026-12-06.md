# Temporary Library Transfer Manifest — 2026-12-06

## Recovered and staged for Matrix filing

| Item | Source | Destination | Filing status |
|---|---|---|---|
| GreenCo investor proposal | Library PDF `GreenCo_Global_Investor_Proposal.pdf` (file ID `file_00000000bee48212905a5f6cb506f6e7`) | `knowledge/inbox/greenco-global-investor-proposal-2026-11-30.md` | Staged; PostgreSQL import pending |
| GreenCo financial plan | Library PDF `GreenCo_Global_Investor_Financial_Plan.pdf` (file ID `file_000000000f1c8212ae1f39efb0f01537`) | `knowledge/inbox/greenco-global-investor-financial-plan-2026-11-30.md` | Staged; PostgreSQL import pending |
| Open Discovery monitoring handoff | Library Markdown `Open_Discovery_Initiative_AI_Monitoring_Handoff.md` (file ID `file_000000009d0481f5a0ebd4b71c17da1c`) | `knowledge/inbox/open-discovery-ai-monitoring-handoff-2026-10-16.md` | Staged; PostgreSQL import pending |
| Open Discovery recovery and outreach brief | Library Markdown `Open_Discovery_Initiative_Recovery_and_Outreach.md` (file ID `file_00000000d76481f8a1766a94d453d8df`) | `knowledge/inbox/open-discovery-recovery-and-outreach-2026-10-16.md` | Staged; PostgreSQL import pending |
| Open Discovery homepage markup snapshot | Library file `Pasted markdown.md` (file ID `file_00000000eb5481f59b11db2d8fc3df57`) | `knowledge/inbox/open-discovery-homepage-draft-markup.md` | Staged; PostgreSQL import pending |
| Concierge preview HTML | Library file `greenco-concierge-preview.html` (file ID `file_000000003d4482129001012d0d6bcfd9`) | `design-archive/greenco-concierge-preview-2026-12-02.html` | Archived as source artifact; HTML is not currently an indexer-supported Matrix document type |

## Duplicate candidates and exclusions

- Two Library files named `Open_Discovery_Initiative_Recovery_and_Outreach.md` and `Open_Discovery_Initiative_Recovery_and_Outreach(1).md` were read and found to have identical extracted text. One canonical copy was staged; the second was not imported.
- The investor proposal has both PDF and DOCX Library records. Their extracted text is not identical; only the PDF-derived copy is staged. DOCX remains a duplicate/version candidate pending human comparison.
- The financial plan also has PDF and DOCX records. Only the PDF-derived copy is staged pending a content/version comparison of the DOCX.
- The concierge preview HTML is kept in the design archive rather than mixed into the searchable knowledge corpus.
- Unrelated personal manuscript and Pennsylvania property-tax research files were not transferred in this GreenCo/Open Discovery pass. They remain separate projects and should be filed under their own project scopes if requested.

## Important status

All listed knowledge documents are committed to the development branch inbox and will be discovered by the recursive `knowledge/` indexer. This does not mean they are already stored in PostgreSQL. Live ingestion remains blocked until the development database identity and separation from production are independently verified.
