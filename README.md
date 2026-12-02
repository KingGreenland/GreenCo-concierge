# GreenCo Concierge

Initial executive dashboard foundation for the GreenCo planetary initiative.

## Run locally

```bash
python app.py
```

Open `http://localhost:10000`. Health endpoint: `/health`.

## Render deployment
- Runtime: Python
- Build command: `pip install -r requirements.txt`
- Start command: `python app.py`
- Reads Render's `PORT` environment variable.

## Scope
This release provides the dashboard shell and health endpoint only. It does not yet implement authentication, database persistence, AI agents, autonomous actions, scheduled jobs, or external integrations. Consequential decisions and spending remain under authorized human control.
