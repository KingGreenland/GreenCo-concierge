# GreenCo Concierge

A responsive business website and expandable service-platform foundation.

## Run locally

```bash
python app.py
```

Open http://localhost:10000.

## Run the smoke tests

```bash
python -m unittest -v
```

The standard-library test suite exercises the homepage, privacy and terms routes, health/status endpoints, honest capability flags, 404 handling, and baseline HTTP security headers.

## Current website features

- Responsive desktop and mobile layout
- Service descriptions with expandable detail panels
- Operating principles and staged delivery process
- Expandable-platform roadmap for future AI, research, marketplace and commerce capabilities
- FAQ, privacy notice and website terms
- Inquiry form that prepares an email draft in the visitor's email application
- Health endpoint at `/health` and JSON status at `/api/status`
- Baseline HTTP security headers, restrictive content policy, and no-store status responses

## Current limitations — clearly disclosed

- The inquiry form does not transmit or store submissions; visitors must select a recipient and send the prepared email themselves.
- No customer accounts, database, payment processing, subscriptions, or live AI agent runtime are connected.
- The roadmap identifies planned features, not active functionality.
- Do not collect payment details or confidential information through this website.

## Deployment

Configured for the existing Render Python web service:

- Build: `pip install -r requirements.txt`
- Start: `python app.py`
- Reads Render's `PORT` environment variable.
- Render is configured to deploy commits from the `main` branch.

## Next implementation gates

1. Verify the latest commit is deployed and run live route checks.
2. Configure an approved business inquiry destination before changing the inquiry form from its current draft-only behavior.
3. Add persistent inquiry/task storage only after selecting and approving a database and retention policy.
4. Add authenticated administration and customer access before introducing private workspaces.
5. Connect an AI provider only after credentials, model/provider choice, usage limits, and human approval boundaries are configured.
6. Connect payment processing only after the owner creates and authorizes the merchant account and approves pricing, service terms, and refund policy.

No paid service, account, financial integration, or external commitment is activated by this repository.
