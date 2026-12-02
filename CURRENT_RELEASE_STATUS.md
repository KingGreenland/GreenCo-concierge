# GreenCo Current Release Status
**Checked:** 2026-12-02  
**Repository:** `KingGreenland/GreenCo-concierge`  
**Branch:** `main`  
**Latest source/test commit:** `4e4b167e013ac36ab5f92ceeb34d6bc42e2ce51f`  
**Latest documentation commit:** `295d5c9de40aa276cf19e0dc2ed34b7e8155ba2e`

## Completed in source
- Homepage includes the platform-wide 5% commission disclosure and independent IP/security release-gate explanation.
- Product marketplace page covers qualifying GreenCo-created and approved outside-vendor listings.
- Website terms explain the 5% model, vendor acceptance requirement and IP-review boundary.
- Current platform-wide commercial/IP policy is documented in `PLATFORM_COMMISSION_AND_IP_RELEASE_POLICY.md`.
- Earlier product-only revenue policy is marked superseded.
- Legacy product-specific agreement draft warns that it is not a vendor marketplace agreement.
- Independent reviewer worker now requires an explicitly configured model ID and API key; it has no guessed default model.
- Regression tests were added for homepage, marketplace, terms and independent-review configuration.

## Verification evidence
- GitHub Actions run `46976739318` for commit `8e4083066127a357f1a7f1df0e9efe57bf376892` completed successfully. The regression-test job and all listed steps passed.
- GitHub Actions run `46976986710` for commit `4e4b167e013ac36ab5f92ceeb34d6bc42e2ce51f` completed successfully. Its regression-test job passed, including the independent-review configuration tests.
- The latest Render deployment record still reports live commit `90d3c78f6d594525b80582b50488b739e6ed0992`, deployment `dep-dc85q9rm8hqs73b2hm0g`.
- Render service is configured for automatic deployment from `main`, but no deployment event for the newer commits was present at this checkpoint. The live site has therefore **not** been verified to contain these changes.
- External direct HTTP verification was unavailable from this execution environment. Do not claim the updated site is live until Render deploys the latest commit and live route checks pass.

## Remaining activation work
1. Resolve why Render automatic deployment has not picked up current `main` commits; then deploy the exact latest commit.
2. Verify `/`, `/products`, `/terms`, `/health`, `/api/status` and `/ip-clearance` against the live service.
3. Run and record the full regression suite on the latest commit.
4. Deploy the independent IP reviewer only after selecting a verified API model, adding credentials through Render secrets, confirming its cost, and obtaining explicit owner approval for any spend.
5. Connect the clearance gate to actual product publication/manufacturing workflows; the current admin case workflow is a scaffold and is not automatic production enforcement.
6. Implement provider OAuth/onboarding, signed transaction webhooks, 5% commission ledger reconciliation, vendor agreements and provider-supported settlement. Payment collection and payouts remain disabled.
7. Confirm repository access controls. The GitHub repository is currently public; do not store confidential inventions, credentials or patent documents in it.

## Capital guardrail
Initial capital ceiling: **$300**. No spending or external commitment is authorized by this status document. No paid service or API usage may be activated without explicit owner approval.
