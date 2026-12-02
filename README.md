# GreenCo Concierge

A responsive business website and expandable service platform foundation.

## Run locally

```bash
python app.py
```

Open http://localhost:10000.

## Current website features

- Responsive desktop and mobile layout
- Service descriptions with expandable detail panels
- Operating principles and staged delivery process
- Expandable-platform roadmap for future AI, research, marketplace and commerce capabilities
- FAQ, privacy notice and website terms
- Inquiry form that prepares an email draft in the visitor's email application
- Health endpoint at /health and JSON status at /api/status

## Important current limitations

- The inquiry form does not transmit or store submissions; visitors must select a recipient and send the prepared email themselves.
- No customer accounts, database, payment processing, subscriptions, or live AI agent runtime are connected.
- The roadmap identifies planned features, not active functionality.
- Do not collect payment details or confidential information through this website.

## Render

Configured for the existing Python web service:
- Build: `pip install -r requirements.txt`
- Start: `python app.py`
- Reads Render's `PORT` environment variable.
