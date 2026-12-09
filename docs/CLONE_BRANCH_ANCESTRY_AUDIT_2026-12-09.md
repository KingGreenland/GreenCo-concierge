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
- Ancestry comparisons recorded so far: 159 of 159 non-active branches.
- Continue in batches and re-enumerate current branch heads before final reconciliation.
- Branch names and head SHAs are point-in-time observations. Moving branches require fresh comparison.
- No merge, branch rewrite, deletion, backup creation, restore, deployment, or runtime action was performed.
- An ahead/diverged branch is only a candidate for source review, not a safe merge recommendation.


| `docs/nonblocking-completion-control-2026-12-08` | `bc8716b5d6980e6ee6e7f62a02cd82a718f95033` | diverged | 25 | 908 | `n/a` | 25 |
| `feature/adaptive-ai-workspaces-2026-12-06` | `c142d93a4d137aa2573eca3b41c938cdc730b874` | diverged | 124 | 1339 | `n/a` | 124 |
| `feature/admin-coordinator-finance-control` | `56fa6c544aadfd41d11b102164f68d35e4e25d0d` | diverged | 5 | 1947 | `n/a` | 5 |
| `feature/ai-autonomous-investing-governance` | `5a00c75bdfa6a5223fef6c45707566d726c93335` | diverged | 76 | 2774 | `n/a` | 76 |
| `feature/artifact-malware-scan-v1` | `d340109eeb6c0ed9d04797a25973482f8020f6d8` | diverged | 238 | 2781 | `n/a` | 238 |
| `feature/automation-cad-visual-creator` | `bf1750526cb13e27e4be4dd3461196bc4c61de59` | diverged | 8 | 2929 | `n/a` | 8 |
| `feature/autonomous-investing-hardening-and-observability` | `bb89c1552f5ede989d01589d866504b4887bdc7d` | diverged | 82 | 2774 | `n/a` | 82 |
| `feature/autonomous-safe-maintenance` | `84cf43c440aac307035ecb57ae45efbbb6868148` | diverged | 3 | 2193 | `n/a` | 3 |
| `feature/browser-e2e-test-readiness-v1` | `5284814cafe83671b30c4606bb77c13e1cc6d1af` | diverged | 346 | 2781 | `n/a` | 346 |
| `feature/business-matrix-settings` | `6c6b3919a58c1c79f42fb9ec744ab1e3b8f071de` | diverged | 42 | 2929 | `n/a` | 42 |
| `feature/business-operations-custom-development` | `0391d0d0a7545a0c8ed0ba4be2d406b05b961ffd` | behind | 0 | 2923 | `n/a` | 0 |
| `feature/clone-capability-integration` | `030c5a494c954cc3d22728133fcdaefb70bb7d99` | diverged | 239 | 1202 | `n/a` | 239 |
| `feature/clone-command-allowlist-integration-2026-12-08` | `d8983a372402dc745b3fa1eb5307d5f133278e26` | diverged | 15 | 908 | `n/a` | 15 |
| `feature/clone-internal-progress-ledger-migration-2026-12-08` | `6522f6b72ce1ecaf33664fefb010665526750fd8` | diverged | 53 | 808 | `n/a` | 53 |
| `feature/clone-only-command-interface` | `7049f6d73675cc49fe5b96ac223b4a19641ca68e` | diverged | 12 | 1079 | `n/a` | 12 |

| `feature/clone-universal-language-writing-speech-2026-12-08` | `ce83d4d57305cac19fa8470dd338e7668a39afa4` | diverged | 97 | 908 | `n/a` | 97 |
| `feature/concierge-avatar-studio` | `39abb897ad876cf862679894a6f72a9adb390cf5` | behind | 0 | 3261 | `n/a` | 0 |
| `feature/concierge-character-skins-studio-v1` | `74266b5fb47a0c11830c6095065d7d482c547f72` | diverged | 357 | 2781 | `n/a` | 357 |
| `feature/concierge-evolution-coordinator` | `d6aaed5ebbec720133e3cf44ac19b3d4e7673790` | diverged | 2 | 1202 | `n/a` | 2 |
| `feature/concierge-recovery-runtime` | `91d553c29dd0f3226503c2f18b501b929b709a59` | diverged | 20 | 2550 | `n/a` | 20 |
| `feature/connection-checker-live-feed` | `da9065fac78e5bf72f9c9a8c5ad52943f4027d56` | diverged | 72 | 1202 | `n/a` | 72 |
| `feature/continuous-concierge-navigation` | `2a5267b81a3a08e2d6da34b50bb4c04017091430` | behind | 0 | 3198 | `n/a` | 0 |
| `feature/coordinator-runtime-heartbeat-checkpoint-v1` | `5bd0bb25d5d7167900738e68aee6a70a21e715a7` | diverged | 25 | 1563 | `n/a` | 25 |
| `feature/creator-agent-global-automation` | `f3447421b277033704769e4944ebf57a3f54ab4f` | diverged | 25 | 2929 | `n/a` | 25 |
| `feature/creator-studio-preview-v1` | `24d649038cf03361befa531560252b990f73d009` | diverged | 256 | 2781 | `n/a` | 256 |
| `feature/critical-health-event-detection` | `f204a9c30333cbafb6de30cc47d187fd7aa72a16` | behind | 0 | 3138 | `n/a` | 0 |
| `feature/currency-monetization-and-cash-digital-ramp` | `5c622cb5d687a325476ab52450e646d530ced8f4` | diverged | 18 | 2774 | `n/a` | 18 |
| `feature/dead-letter-oversight-2026-12-06` | `b3e69ba2b79df0a5f70229a503c2f727a2c583c7` | diverged | 10 | 1335 | `n/a` | 10 |
| `feature/delivery-ip-release-integration` | `ecdeee616820c510e05b3a0aa9390754f8b8f2e5` | diverged | 239 | 2781 | `n/a` | 239 |
| `feature/delivery-ip-release-integration-ci` | `5926bb589c472db8c13525074818f72e2f656e20` | diverged | 246 | 2781 | `n/a` | 246 |

| `feature/delivery-ip-release-test-coverage` | `8a32efdd06b963da85fe9dfba568b86d64f82ea4` | diverged | 242 | 2781 | `n/a` | 242 |
| `feature/delivery-ip-release-test-coverage-v2` | `020f7ad82714454f6d53e4d2ec19d39eff7b35aa` | diverged | 243 | 2781 | `n/a` | 243 |
| `feature/delivery-ui-validated-form` | `020f7ad82714454f6d53e4d2ec19d39eff7b35aa` | diverged | 243 | 2781 | `n/a` | 243 |
| `feature/digital-commons-control-plane` | `d78757aa511e6a885e88751754666899c9f0065d` | diverged | 40 | 3175 | `n/a` | 40 |
| `feature/durable-learning-aggregates` | `1ce363a67680d9edd992a3fc3673e7d3b4a52c86` | diverged | 8 | 2774 | `n/a` | 8 |
| `feature/emergency-call-handoff` | `927489b58666734f19519ec1f946e77e75e6cb4a` | behind | 0 | 3144 | `n/a` | 0 |
| `feature/emergency-dispatch-script` | `46ec14c38fcb5c614c7dd6fe563dca14c3fcf9ff` | behind | 0 | 3077 | `n/a` | 0 |
| `feature/english-language-volume-integration-2026-12-08` | `3520a72aac3bcf78d4d09265d092b50c558a0cb2` | diverged | 10 | 908 | `n/a` | 10 |
| `feature/evolver-engineering-system` | `be1b01bb1c8a62f324c6eaa5ebb8d5d908262ace` | diverged | 3 | 1202 | `n/a` | 3 |
| `feature/final-program-readiness-and-central-connector` | `1b30cce9b115dfb96f70b084e9761081b0a7b6c9` | behind | 0 | 2726 | `n/a` | 0 |
| `feature/find-me-emergency-discovery-2026-12-06` | `758dcc74b94a4dc041cbeea98ac5f304748dc85e` | diverged | 354 | 1339 | `n/a` | 354 |
| `feature/fix-coding-ai-coordinator` | `dc9988c7c72198b6b6f13969b1135cda386485ca` | diverged | 5 | 2194 | `n/a` | 5 |
| `feature/game-creator-advanced-bidding` | `2f14e76f29c17b2b6fc70822b14dcaa33726a9c9` | behind | 0 | 2966 | `n/a` | 0 |
| `feature/global-investment-intelligence-manager` | `489bed2f819638c55c6231cbeec5feb62ce40cff` | diverged | 39 | 2774 | `n/a` | 39 |
| `feature/global-market-reconnaissance-agent` | `3fb21ed3f7eb45eaeeac83fa3ac90e797ecc55d7` | diverged | 42 | 2774 | `n/a` | 42 |

| `feature/governed-code-agent-evolution` | `bf0f6c9d6217486e222d5c4480780dfe6becca0c` | behind | 0 | 2958 | `n/a` | 0 |
| `feature/governed-resource-provisioning` | `8e3bda95dd3a8a418de60941ca57d4814dfc5247` | diverged | 59 | 3175 | `n/a` | 59 |
| `feature/governed-self-evolution-scaffold` | `0ebf660f1372e127b69fae7b96bef5d9aa83c349` | diverged | 3 | 3208 | `n/a` | 3 |
| `feature/greenco-chat-rebuild` | `dd178aaa7801bf214be7a0055b6f45ba570b16d3` | diverged | 46 | 3175 | `n/a` | 46 |
| `feature/greenco-network-mapper` | `ba44a5bb3e6812d3349d7eb81e610c8067817874` | diverged | 9 | 1202 | `n/a` | 9 |
| `feature/greenco-owner-console-v2` | `0c6d17e5bed4033cc251c965c2460226cc69ae11` | behind | 0 | 1924 | `n/a` | 0 |
| `feature/greenco-threat-defense-recovery-v1` | `b9c602f16dfdf64790409dd3eaaf75577c09d781` | diverged | 311 | 2781 | `n/a` | 311 |
| `feature/health-program-center` | `f9ac3675b30aacc60809ffe0f34079cabe710668` | behind | 0 | 3132 | `n/a` | 0 |
| `feature/human-connection-conversation` | `c82616babb77c445c66e2c4a395449f0f0267891` | behind | 0 | 3191 | `n/a` | 0 |
| `feature/independent-agent-testers-2026-12-07` | `1e9777cc7171784346ece8ca9666022688d7b269` | diverged | 88 | 1082 | `n/a` | 88 |
| `feature/internal-testing-system-foundation` | `b98b3bb5b4463e7186fe9c9f16637069e574d526` | diverged | 206 | 1079 | `n/a` | 206 |
| `feature/investment-bot-paper-trading-foundation` | `e93158766bc596edf6ed3daba798d1b24ced8287` | diverged | 28 | 2774 | `n/a` | 28 |
| `feature/investment-matrix-virtual-market-training` | `317ab112498572b796bb26edea8400945343532e` | diverged | 65 | 2774 | `n/a` | 65 |
| `feature/isolated-code-execution` | `ffe3b797d0c02645403dc306f2ed96c2c2e38b5b` | diverged | 192 | 2781 | `n/a` | 192 |
| `feature/isolated-code-sandbox-and-jobs` | `9e86c623f59bc84b10cb9bbd58f6f287d260d968` | diverged | 170 | 2781 | `n/a` | 170 |

| `feature/isolated-code-sandbox-and-jobs-v2` | `48bd196df74c8dc82ecb4e88977b336b991f83cb` | diverged | 202 | 2781 | `n/a` | 202 |
| `feature/knowledge-auto-index-orchestration-v1` | `f3a97dc2c90283f592f5373aa9ade4e1609af934` | diverged | 34 | 1566 | `n/a` | 34 |
| `feature/knowledge-matrix-build` | `a0954e2e82f20ddda3eafa9c154093886059a0bf` | diverged | 19 | 1728 | `n/a` | 19 |
| `feature/knowledge-matrix-business-kjv-2026-12-06` | `af3917dc6c374ce32f2625947c890afa4ca58c98` | diverged | 33 | 1337 | `n/a` | 33 |
| `feature/knowledge-matrix-gap-fill` | `d299ec553570bd4fe7090d64f83aec8bb126ac64` | diverged | 7 | 1578 | `n/a` | 7 |
| `feature/knowledge-matrix-gap-fill-v2` | `7ed514278632507a72a84ab976e946ac0a48a18e` | diverged | 21 | 1576 | `n/a` | 21 |
| `feature/language-ai-foundation` | `7f10ef2f7c92bfc8cf390d9e5a3c1ae165223272` | diverged | 28 | 1339 | `n/a` | 28 |
| `feature/language-conversation-knowledge-v1` | `cc9dbb252c2bc1c8c6d862ca20b89c6e1bced1d1` | diverged | 2 | 1566 | `n/a` | 2 |
| `feature/librarian-routing-reconciliation-2026-12-06` | `14ee6e40ae1afa8f36e7dad880cad75f5b8f2d31` | diverged | 353 | 1339 | `n/a` | 353 |
| `feature/librarian-system-completion-2026-12-07` | `b75b0e4bc7e811982542b5d584a3a594849bf6bf` | diverged | 143 | 1082 | `n/a` | 143 |
| `feature/master-concierge-workspace-oversight-2026-12-06` | `c4e7309518a87aa0898133b71b3ff705ecfcc31c` | diverged | 16 | 1339 | `n/a` | 16 |
| `feature/member-billing-licensing-ledger` | `f7b4b74a95e3b0d435d6690b34fe4c3800b9f662` | behind | 0 | 2507 | `n/a` | 0 |
| `feature/member-feature-settings-controls-v1` | `812f3fcec12f410d7f02b01ec8c1acd60502f2ab` | diverged | 308 | 2781 | `n/a` | 308 |
| `feature/member-project-workspaces` | `7caae54d6e8d6970084ec94f7236a4993c848741` | diverged | 12 | 2781 | `n/a` | 12 |
| `feature/motion-evolution-24h-randomized-training` | `f817495008b6e1d0d63e98019a0b3e629dc771f9` | diverged | 109 | 2238 | `n/a` | 109 |

| `feature/motion-evolution-lab` | `99850d9c0a7f53e9b43eb6530ae8e3344d392a85` | diverged | 98 | 2238 | `n/a` | 98 |
| `feature/owner-voice-recognition-authorization` | `0c1242759a6a98add2e3aef913782ab59d869e0b` | diverged | 16 | 2508 | `n/a` | 16 |
| `feature/personal-concierge-and-emergency-profile` | `0dc8f414df56cecacea0787c4403ee71c7de8e76` | diverged | 113 | 3125 | `n/a` | 113 |
| `feature/plant-marketplace-automation` | `5e2c4ef594cb4d13d53489fa73f49c53e7da46d7` | diverged | 35 | 2929 | `n/a` | 35 |
| `feature/platform-wide-adaptive-learning` | `b0daa8b4ff1894ec19a48d74c76b63a5916c0f3d` | behind | 0 | 3149 | `n/a` | 0 |
| `feature/portable-knowledge-routing-2026-12-06` | `e9b24ac8b69b26a48a7855711b47f6b94c057328` | diverged | 36 | 1339 | `n/a` | 36 |
| `feature/program-optimizer-v1` | `7da0c0c30460ff3969aa277b3f87fbbb3c363121` | diverged | 262 | 2781 | `n/a` | 262 |
| `feature/program-studio-generation-hardening` | `57d2087c2d7d6505345aaa0f4df7f82962a8b808` | diverged | 12 | 2638 | `n/a` | 12 |
| `feature/project-file-media-intake` | `95fff5e92d8e57085b49d414492ec7021a46c55a` | diverged | 67 | 2781 | `n/a` | 67 |
| `feature/provider-neutral-model-gateway` | `047e8ce9696676f5beb9e7bf9289cc9f1a4d404d` | diverged | 131 | 2781 | `n/a` | 131 |
| `feature/research-source-connectors` | `d7ab079285a2096856a585c8df8e3d08c76d7363` | diverged | 152 | 2781 | `n/a` | 152 |
| `feature/research-source-connectors-v2` | `4f9d928750e3285c5677838c0ea35626171a1c4d` | diverged | 145 | 2781 | `n/a` | 145 |
| `feature/runtime-artifact-and-operations-readiness` | `1025969cc9594b25cf1521db2c818dedd104032d` | diverged | 60 | 2685 | `n/a` | 60 |
| `feature/runtime-artifact-release-validation` | `b66edbf0fa71de42acda182a4c83e78a14cc5caa` | behind | 0 | 2638 | `n/a` | 0 |
| `feature/secure-concierge-communications` | `4783fd7d67d20492e5955e78f2c909f2578e1824` | diverged | 7 | 2926 | `n/a` | 7 |

| `feature/secure-concierge-hardening` | `b55d4e85f662cc1cc19300342eb3ad2bfa20eac2` | diverged | 4 | 2925 | `n/a` | 4 |
| `feature/signal-finder-device-bridge` | `30a39ebd1e97237731d08b1dbff7ed458e2643ac` | behind | 0 | 3182 | `n/a` | 0 |
| `feature/site-concierge-sync-2026-12-06` | `ef13cac503175f62f5a849d6fa7966c4872da69b` | diverged | 27 | 1333 | `n/a` | 27 |
| `feature/system-wide-operational-logs-2026-12-07` | `54e36c3bcdb077827433c5af2e74dcae6b61592a` | diverged | 194 | 1082 | `n/a` | 194 |
| `feature/universal-email-service` | `d7c790487149c07dd5ed4a6790a481cc41d6c7ca` | behind | 0 | 3030 | `n/a` | 0 |
| `feature/universal-specialist-logic-integration` | `5bb22add88c924c9efd15dc4c7458ed4b1cb9bc6` | diverged | 143 | 1333 | `n/a` | 143 |
| `feature/user-identity-passkey-foundation` | `0d5a61af9033e5235d2fd351406e7a4c23a272a8` | behind | 0 | 2620 | `n/a` | 0 |
| `feature/versioned-project-artifacts` | `78852f3325495266ac35726e262b584160fd8e7c` | diverged | 217 | 2781 | `n/a` | 217 |
| `feature/video-evolution-isolated-development` | `3962db12d4855e1f3923a51cb1540f6b8b592174` | diverged | 23 | 2192 | `n/a` | 23 |
| `feature/video-production-package-v2` | `621160d3894ddd23464b124ce0c24b2abde6c2df` | diverged | 2 | 2192 | `n/a` | 2 |
| `feature/virtual-acceptance-test-1` | `3acde214cd518d2d63ddd2d72481cb110b36c146` | behind | 0 | 2308 | `n/a` | 0 |
| `feature/virtual-acceptance-test-1-final-check` | `b94912eecb2a122086ee3e3addcf2b872bcb710a` | diverged | 8 | 2467 | `n/a` | 8 |
| `feature/virtual-acceptance-test-1-verify` | `6982e47acb7234a88eaee5878bbd1fc10bbda625` | diverged | 7 | 2467 | `n/a` | 7 |
| `fix/audit-regression-status-report` | `abc17a543fce7d1f16907e746b5b2aef49d6a8f7` | diverged | 1 | 2774 | `n/a` | 1 |
| `fix/ci-branch-coverage-2026-12-08` | `7770cd1933f73a03c889240df547738eff0a4971` | diverged | 143 | 3175 | `n/a` | 143 |

| `fix/clone-internal-testing-coverage-2026-12-09` | `bf724d0e8946825e8420fc3c7dd30f88da3bad3c` | diverged | 141 | 44 | `n/a` | 141 |
| `fix/clone-mcp-bridge-hardening-2026-12-08` | `a182b65d2e938db50a734142d0f36322fddd4e73` | diverged | 9 | 908 | `n/a` | 9 |
| `fix/clone-only-tester-isolation-2026-12-08` | `bd127ab1d4f30509b3a20226c4922e1ffa325f14` | diverged | 6 | 908 | `n/a` | 6 |
| `fix/coordinator-librarian-result-serialization` | `448b777f8ec2bdc65451c23b64856da547acd7eb` | diverged | 2 | 1562 | `n/a` | 2 |
| `fix/dependabot-psycopg-ci-alignment` | `2554e88cd35cfbd49b816102bea51ab7587e5efe` | diverged | 3 | 3235 | `n/a` | 3 |
| `fix/librarian-routing-lossless-ingestion-2026-12-06` | `c142d93a4d137aa2573eca3b41c938cdc730b874` | diverged | 124 | 1339 | `n/a` | 124 |
| `fix/paper-market-selector` | `707258abea5184c0240538d7ff09a6fccf4796ab` | diverged | 77 | 2774 | `n/a` | 77 |
| `fix/postgres-acceptance-timeouts-2026-12-08` | `f3faf78d6b01c19941db0d18386934083c300509` | diverged | 6 | 1202 | `n/a` | 6 |
| `fix/render-startup-port-binding-2026-12-07` | `6c5fdc13afb01dc73d9536c96c674912d4562ec3` | diverged | 4 | 1081 | `n/a` | 4 |
| `fix/source-inventory-classification-2026-12-08` | `eb3587e88a20cf4a15462c03b6bfa814ab760130` | diverged | 24 | 908 | `n/a` | 24 |
| `fix/terms-policy-test-regression` | `767f57b9561abe80b55fee3d030b8dac97f0b0f2` | diverged | 1 | 3182 | `n/a` | 1 |
| `ghost-space-launch` | `9f348850b30509a9e0c58eac22ddb25f1d003d7a` | diverged | 15 | 3175 | `n/a` | 15 |
| `greenco-global-core-v1` | `d18fb26cd6c80bd769b8d30fb84e15af868d1cc5` | diverged | 57 | 1995 | `n/a` | 57 |
| `growth/ai-collaboration-revenue` | `671453690a6759180ae734ab521846aa6e9bf6d8` | diverged | 6 | 3553 | `n/a` | 6 |
| `infra/render-postgres-connection` | `2e2e4aa66c1e31041f3471cbe05d20bfaba4936a` | diverged | 2 | 3553 | `n/a` | 2 |

| `integration/ai-coder-on-unified-master` | `60d79652b712f72a485cbb273e7879de7497ebea` | diverged | 165 | 2238 | `n/a` | 165 |
| `integration/clone-portable-brain-language-2026-12-08` | `96161d2e3531855a64eb3c2d557b33ffa9aef1c4` | diverged | 369 | 790 | `n/a` | 369 |
| `integration/clone-writing-language-2026-12-08` | `c3f4a3c856c941ba7d2df3236f7d927cfe3e7bad` | behind | 0 | 808 | `n/a` | 0 |
| `integration/concierge-reconciliation-2026-12-06` | `a34965f6287fd33b121130872e786fe9b550f328` | diverged | 1 | 1333 | `n/a` | 1 |
| `integration/growth-ai-on-current-main` | `ebc278d197b1d09582e330ba2b2576fbc411660f` | diverged | 5 | 3268 | `n/a` | 5 |
| `integration/repair-union-2026-12-06` | `d1a0258af43aa40692e9edae21f0151ec694f921` | diverged | 391 | 1333 | `n/a` | 391 |
| `integration/unified-private-acceptance` | `8f7f91e01dc7a8c7ffa623058bd32146f7e7149e` | diverged | 32 | 2631 | `n/a` | 32 |
| `integration/unified-product-acceptance` | `f8a4878bd48d87946be275bf196f2372ee2ce91e` | diverged | 94 | 2238 | `n/a` | 94 |
| `main` | `37970458d54aade7e5c58bd233ee64478e232671` | diverged | 147 | 3175 | `n/a` | 147 |
| `master-coordinator-activation` | `6706c72bfe34c1afaa4a38c574d2bd5cea393a4d` | diverged | 150 | 2238 | `n/a` | 150 |
| `project/adaptive-coordinator-v2` | `151c6ee6b888751e64d1ce9173d98baaef600a7e` | diverged | 16 | 1560 | `n/a` | 16 |
| `recovery/baseline-before-safeguards-2026-12-02` | `c3ebc17f881b19469180f37755edc01fb629ce26` | behind | 0 | 3565 | `n/a` | 0 |
| `review/clone-writing-language-communications-2026-12-08` | `b58e61a3cea5a6c2a0bcaa7ae11184ebca285dfe` | diverged | 144 | 908 | `n/a` | 144 |
| `safety/deployed-evolver-runtime-2026-12-06-7e0d546` | `7e0d546629e4ebd4c16222517314859f4281edb3` | behind | 0 | 1339 | `n/a` | 0 |
| `safety/founder-ci-base` | `c76a87e6933bb7c5c646f2f3ea1b56c2f9812f92` | diverged | 37 | 1339 | `n/a` | 37 |

| `safety/founder-runtime-enforcement-2026-12-06` | `200ec6a0f110c9a8ca108f970a40db62a9d49984` | diverged | 74 | 1339 | `n/a` | 74 |
| `safety/pre-founder-policy-baseline-e9b24ac` | `e9b24ac8b69b26a48a7855711b47f6b94c057328` | diverged | 36 | 1339 | `n/a` | 36 |
| `safety/savepoint-2026-12-06-e9b24ac` | `6318cd51612cd5b1eeb73e0567d1764e3c17151d` | diverged | 39 | 1339 | `n/a` | 39 |
| `security-repair-concierge-interface` | `3174d3c1d8c97c6dd12365b3c3ffcddc105f55f2` | diverged | 117 | 2238 | `n/a` | 117 |
| `security/auth-design-correction` | `cb868e4d6f45bab34ce21a81fc340f299ebc6eea` | diverged | 52 | 3209 | `n/a` | 52 |
| `system/evolution-matrix-readiness` | `8e7bbfeb5520994971d919be33ccab38777162d2` | diverged | 121 | 2238 | `n/a` | 121 |
| `testing/master-concierge-fault-injection` | `0f50fb6ed5650074dea2f3415a8e38a5f2f05bab` | diverged | 167 | 2238 | `n/a` | 167 |
| `verify/adjacent-build-ci-2-2026-12-07` | `6e1e00dc41b1203db76833f98ccf6065baf9dc4d` | diverged | 1 | 1245 | `n/a` | 1 |
| `verify/adjacent-build-ci-2026-12-07` | `b99d745f7c6555e6de89c4985c529359ff4564a6` | diverged | 2 | 1248 | `n/a` | 2 |
| `verify/program-creation-ci-2026-12-07` | `44e6f9f6b7ffe76accffa5718165a4fd4d00c490` | diverged | 1 | 1242 | `n/a` | 1 |
| `verify/program-endpoint-ci-2026-12-07` | `d3e7edc3dd9ecac53b1c22931a1753cbe6b7bb4d` | diverged | 1 | 1238 | `n/a` | 1 |
| `verify/program-income-evidence-ci-2026-12-07` | `f8f75fa9fe9702a161ae629906d965e477f61836` | diverged | 1 | 1224 | `n/a` | 1 |
| `verify/program-income-ledger-ci-2026-12-07` | `316e8620f54b9567f4fb50e9d8c73cb88cb1ca67` | diverged | 1 | 1233 | `n/a` | 1 |
| `verify/program-income-postgres-ci-2026-12-07` | `3397b95353aa4179522bb1a03d24ed1f28f68e30` | diverged | 1 | 1230 | `n/a` | 1 |


## Completed ancestry comparison summary

- Compared all **159 non-active branches** against the exact starting Clone head `1e1a4eb5780d7a8cc34287ac8e3b9ce0897aaa55`.
- Results: **136 diverged**, **23 behind**, **0 identical**.
- No branch was merged or changed by this comparison.
- `main` itself is divergent: **147 commits ahead and 3,175 behind** relative to the starting Clone head. This is a warning against treating main as a safe parent/target or assuming the Clone can be promoted by a routine merge.
- Several workstream branches contain substantial unique histories (for example, the portable-brain/language integration branch is 369 commits ahead and 790 behind; the internal-testing coverage branch is 141 ahead and 44 behind). These figures identify review candidates only; they do not establish that commits are desirable, secure, or conflict-free.
- Because many branches are deeply divergent, a branch-by-branch source/diff and task mapping is required before selecting individual commits. No merge-base result authorizes a merge.
- This comparison is a point-in-time snapshot using the exact base and head SHAs recorded in this document. Re-run comparisons if any branch head moves.


## Duplicate branch-head and supersession signals

Four pairs of differently named refs point to the exact same commit SHA at the inventory snapshot:

| Exact shared SHA | Branch refs |
|---|---|
| `b58e61a3cea5a6c2a0bcaa7ae11184ebca285dfe` | `backup/clone-writing-language-2026-12-08-b58e61a`; `review/clone-writing-language-communications-2026-12-08` |
| `c142d93a4d137aa2573eca3b41c938cdc730b874` | `feature/adaptive-ai-workspaces-2026-12-06`; `fix/librarian-routing-lossless-ingestion-2026-12-06` |
| `020f7ad82714454f6d53e4d2ec19d39eff7b35aa` | `feature/delivery-ip-release-test-coverage-v2`; `feature/delivery-ui-validated-form` |
| `e9b24ac8b69b26a48a7855711b47f6b94c057328` | `feature/portable-knowledge-routing-2026-12-06`; `safety/pre-founder-policy-baseline-e9b24ac` |

These are duplicate names for identical branch tips at the observed moment, not proof that their historical purpose, PR associations, or retention value is identical. Do not delete one without reviewing PR/issue references, tags, and backup intent.

Forty-three branches have at least 100 commits ahead of the starting Clone SHA. The largest ahead counts include `integration/repair-union-2026-12-06` (391), `integration/clone-portable-brain-language-2026-12-08` (369), `feature/concierge-character-skins-studio-v1` (357), `feature/find-me-emergency-discovery-2026-12-06` (354), and `feature/librarian-routing-reconciliation-2026-12-06` (353). These are high-priority candidates for content/requirement reconciliation, not merge candidates by count alone.
