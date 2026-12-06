# Temporary Library Transfer Manifest — 2026-12-06

## Recovered and staged for Matrix filing

| Item | Source | Destination | Filing status |
|---|---|---|---|
| GreenCo investor proposal | Library PDF `GreenCo_Global_Investor_Proposal.pdf` (file ID `file_00000000bee48212905a5f6cb506f6e7`) | `knowledge/inbox/greenco-global-investor-proposal-2026-11-30.md` | Staged; PostgreSQL import pending |
| GreenCo financial plan — PDF | Library PDF `GreenCo_Global_Investor_Financial_Plan.pdf` (file ID `file_000000000f1c8212ae1f39efb0f01537`) | `knowledge/inbox/greenco-global-investor-financial-plan-2026-11-30.md` | Staged; PostgreSQL import pending |
| GreenCo investor proposal — DOCX variant | Library DOCX `GreenCo_Global_Investor_Proposal.docx` (file ID `file_00000000f0b08212871bcd83fbe3d350`) | `knowledge/inbox/greenco-global-investor-proposal-docx-variant-2026-11-30.md` | Staged separately; extracted text differs from PDF; PostgreSQL import pending |
| GreenCo financial plan — DOCX variant | Library DOCX `GreenCo_Global_Investor_Financial_Plan.docx` (file ID `file_00000000fac08212ac755612704f5b4a`) | `knowledge/inbox/greenco-global-investor-financial-plan-docx-variant-2026-11-30.md` | Staged separately; extracted text differs from PDF; PostgreSQL import pending |
| Open Discovery monitoring handoff | Library Markdown `Open_Discovery_Initiative_AI_Monitoring_Handoff.md` (file ID `file_000000009d0481f5a0ebd4b71c17da1c`) | `knowledge/inbox/open-discovery-ai-monitoring-handoff-2026-10-16.md` | Staged; PostgreSQL import pending |
| Open Discovery recovery and outreach brief | Library Markdown `Open_Discovery_Initiative_Recovery_and_Outreach.md` (file ID `file_00000000d76481f8a1766a94d453d8df`) | `knowledge/inbox/open-discovery-recovery-and-outreach-2026-10-16.md` | Staged; PostgreSQL import pending |
| Open Discovery homepage markup snapshot | Library file `Pasted markdown.md` (file ID `file_00000000eb5481f59b11db2d8fc3df57`) | `knowledge/inbox/open-discovery-homepage-draft-markup.md` | Staged; PostgreSQL import pending |
| Open Discovery monitoring log template | Library JSONL `Open_Discovery_Initiative_Monitoring_Log_Template.jsonl` (file ID `file_00000000d84481f493f3c556b7fc5ae9`) | `knowledge/inbox/open-discovery-monitoring-log-template.md` | Converted to indexer-supported Markdown; staged; PostgreSQL import pending |
| Dynamic Field Resonance Apparatus design recommendation | Library Markdown `DRA_Final_Hybrid_Design_Recommendation.md` (file ID `file_000000002e8c8212b47118cc68f300eb`) | `knowledge/projects/engineering/dra-final-hybrid-design-recommendation-2026-11-29.md` | Staged in separate engineering project scope; PostgreSQL import pending |
| Unified Frequency–Energy Hypothesis — Markdown | Library Markdown `King_Greenland_Unified_Frequency_Energy_Hypothesis.md` (file ID `file_00000000e538820eb2a331b4fc32f46f`) | `knowledge/projects/research/unified-frequency-energy-hypothesis-2026-10-12.md` | Staged as canonical manuscript snapshot; PostgreSQL import pending |
| Unified Frequency–Energy Hypothesis — PDF archive A | Library PDF `King_Greenland_Unified_Frequency_Energy_Hypothesis.pdf` (file ID `file_0000000039ac81f5b050a97a193a18af`) | `knowledge/projects/research/unified-frequency-energy-hypothesis-pdf-archive-2026-10-12-a.md` | Staged as separate historical variant; content differs from Markdown; PostgreSQL import pending |
| Unified Frequency–Energy Hypothesis — PDF archive B | Library PDF `King_Greenland_Unified_Frequency_Energy_Hypothesis(1).pdf` (file ID `file_000000001fbc820cb631476d64c32b35`) | `knowledge/projects/research/unified-frequency-energy-hypothesis-pdf-archive-2026-10-12-b.md` | Staged as separate historical variant; content differs from Markdown and PDF A; PostgreSQL import pending |
| Unified Frequency–Energy publication launch kit | Library TXT `King_Greenland_Publication_Launch_Kit.txt` (file ID `file_000000006a9481f49c8d1ae499f0e094`) | `knowledge/projects/research/unified-frequency-energy-publication-launch-kit-2026-10-12.md` | Staged; PostgreSQL import pending |
| Pennsylvania property-tax research packet | Library PDF `Pennsylvania_Property_Tax_Constitutional_Research_Conversation.pdf` (file ID `file_000000007da4820d9f9dada764324919`) | `knowledge/projects/legal-research/pennsylvania-property-tax-constitutional-research-2026-10-31.md` | Staged as a separate legal-research project; legal claims remain unverified; PostgreSQL import pending |
| Concierge preview HTML | Library file `greenco-concierge-preview.html` (file ID `file_000000003d4482129001012d0d6bcfd9`) | `design-archive/greenco-concierge-preview-2026-12-02.html` | Archived as source artifact; HTML is not currently an indexer-supported Matrix document type |

## Duplicate candidates and exclusions

- Two Library files named `Open_Discovery_Initiative_Recovery_and_Outreach.md` and `Open_Discovery_Initiative_Recovery_and_Outreach(1).md` were read and found to have identical extracted text. One canonical copy was staged; the second was not imported.
- The investor proposal has both PDF and DOCX Library records. Their whitespace-normalized extracted text differs; both are staged as separate source variants with provenance.
- The financial plan also has PDF and DOCX records. Their whitespace-normalized extracted text differs; both are staged as separate source variants with provenance.
- The Unified Frequency–Energy manuscript has one Markdown source and two PDF archive snapshots. The three extracted texts differ; all are preserved separately pending canonical-version review.
- The concierge preview HTML is kept in the design archive rather than mixed into the searchable knowledge corpus.
- The Pennsylvania property-tax research packet is now staged in its own legal-research project folder, separate from GreenCo/ODI operations. The personal manuscript `The Evolution of Creation` remains preserved in the Library and is not included in this operational transfer.

## Important status

All listed knowledge documents are committed to the development branch inbox and will be discovered by the recursive `knowledge/` indexer. This does not mean they are already stored in PostgreSQL. Live ingestion remains blocked until the development database identity and separation from production are independently verified.


## Additional temporary artifacts reviewed and accounted for

- `Open_Discovery_Initiative_AI_Monitoring_Handoff_Package.zip` (Library file ID `file_00000000eaa8820e9b5e8d0cdbe039a1`) contains the already-staged monitoring handoff Markdown and the monitoring JSONL template. It is a package duplicate, not a second knowledge source; its two contents are represented once in the canonical inbox.
- `greenco-browser-e2e-report-latest.zip` (Library file ID `file_0000000048188212ad1f1fa376768bd4`) is retained as QA evidence, not ingested as reference knowledge. Its report records 22 routes (19 returned 200, two returned 401 for protected routes, and one returned 503), 94 link checks (77 internal 200, three internal 503, one 401, and 13 external links intentionally not followed), 18 control scans across 390/768/1440-pixel viewports, and zero JavaScript errors. A disposable signup/login/preferences/project-delete flow passed; outbound network was blocked and external actions were not invoked. The 503s included `/auth/login` and `/business-development`; these remain application follow-ups.
- `GreenCo-Development-Access-App.zip`, `greenco-concierge.zip`, `greenco-concierge-preview.html`, and the two concierge preview PNGs are application/source or visual artifacts. They remain Library/source artifacts and are not indexed as factual knowledge.
- The monitoring handoff ZIP and browser E2E ZIP are not treated as additional independent knowledge documents.

## Scope boundaries and still-missing material

- The Library search did not locate a complete King James Version Bible text. The KJV morality-reference requirement remains an acquisition and verification task; no incomplete excerpt is to be labeled a complete Bible.
- The Unified Frequency–Energy manuscript/publication kit, Dynamic Field Resonance Apparatus recommendation, and Pennsylvania property-tax research are now staged in separate project folders under `knowledge/projects/`; they are not mixed into GreenCo/ODI operating guidance.
- *The Evolution of Creation* manuscript remains a separate personal writing project in the Library and was not added to the operational Matrix corpus.
- No item in this manifest is counted as stored in PostgreSQL until the Matrix importer returns a matching hash/chunk receipt and a read-back check.
