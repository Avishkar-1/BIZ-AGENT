# BizAgent – Level 3 Autonomous Business Operator (Hackathon Build)

A Python-first, agent-assisted business operations platform for the Agentic Arena challenge. It includes a Streamlit interface, FastAPI backend, SQLite persistence, specialist agents, a multi-agent coordinator, optional LLM reasoning, document extraction, persistent business notes, an idempotent reminder scan, and approval-gated SMTP email sending.

## Level 3 capabilities

- **Business command center:** invoices, payments, customer requests, suppliers, tasks and activity.
- **Specialist agents:** invoice, payment, customer, supplier and task workflows.
- **Multi-agent orchestration:** routes a business objective to relevant specialists and combines their outputs.
- **Optional LLM reasoning:** OpenAI-compatible Chat Completions adapter. Without a key, the app safely falls back to deterministic Python rules.
- **Document intelligence:** upload PDF/TXT/CSV in the dashboard; extract candidate invoice fields for human review. Extraction never creates an invoice automatically.
- **Persistent business memory:** save and retrieve non-sensitive operating notes used as orchestrator context.
- **Automation center:** run a repeat-safe scan that creates internal reminders for overdue invoices/tasks. Optionally enable a daily background job; it does not send notifications.
- **Approval-gated email:** prepare an email approval, approve it in the UI, then explicitly send it using configured SMTP. No email is sent by the agent automatically.
- **Audit trail:** activity logs for business and agent operations.

## Architecture

`Streamlit UI -> FastAPI routes -> Orchestrator / specialist agents -> SQLite`

Optional services:
- LLM provider through `agents/llm.py` (OpenAI-compatible API)
- SMTP email provider after human approval
- PDF text extraction through `pypdf`

## Requirements

- Python 3.10+
- Internet access for installing Python packages and optional hosted LLM/SMTP services
- No API key is needed for local deterministic mode

## Install and run (Linux / Kali Linux / macOS)

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Terminal 1 – backend:

```bash
python -m uvicorn backend.main:app --reload
```

Terminal 2 – frontend:

```bash
source .venv/bin/activate
python -m streamlit run app.py
```

Open Streamlit at `http://localhost:8501`; API docs at `http://127.0.0.1:8000/docs`.

## Windows

```powershell
python -m venv .venv
.venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Run backend and frontend in separate terminals:

```powershell
python -m uvicorn backend.main:app --reload
python -m streamlit run app.py
```

## Optional LLM configuration

Copy `.env.example` to `.env`, then set:

```text
BIZAGENT_LLM_API_KEY=your_provider_key
BIZAGENT_LLM_BASE_URL=https://api.openai.com/v1
BIZAGENT_LLM_MODEL=gpt-4o-mini
```

The app does not automatically load `.env`; export variables in the shell or use a local environment loader if you add one. Keep `.env` out of Git. Any OpenAI-compatible provider endpoint can be configured. Without a key, multi-agent routing remains available in deterministic local mode.

## Optional daily scheduler

Set `BIZAGENT_ENABLE_SCHEDULER=true` and optionally configure `BIZAGENT_SCHEDULE_HOUR` / `BIZAGENT_SCHEDULE_MINUTE` (24-hour local server time). The scheduler creates internal reminders only. Keep a single API worker when using the in-process scheduler; database uniqueness prevents duplicate reminders. You can also run the daily scan manually from the dashboard.

## Optional email integration

Configure `BIZAGENT_SMTP_HOST`, `BIZAGENT_SMTP_PORT`, `BIZAGENT_SMTP_USERNAME`, `BIZAGENT_SMTP_PASSWORD`, and `BIZAGENT_SMTP_FROM` in your local environment. Use an email provider's app password where required. Never commit credentials.

Email workflow:
1. Prepare an email in the Approval Queue.
2. Review the recipient, subject and body.
3. Approve the request.
4. Explicitly select the approved email and confirm sending.

The app will not send an email before these steps. SMTP configuration is optional.

## Main API endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/health` | Health check |
| GET | `/dashboard` | Business metrics |
| GET/POST | `/invoices` | List/create invoices |
| GET/POST | `/payments` | List/record payments |
| GET/POST | `/customers` | List/create customer requests |
| GET/POST | `/suppliers` | List/create suppliers |
| GET/POST | `/tasks` | List/create tasks |
| POST | `/agent/run` | Run one specialist agent |
| POST | `/agent/orchestrate` | Multi-agent workflow coordination |
| GET/POST/DELETE | `/memory` | Persistent business notes |
| POST | `/documents/analyze` | Extract candidate invoice fields from text |
| POST | `/automation/run-daily-check` | Create internal overdue reminders |
| GET | `/automation/reminders` | List reminders |
| POST | `/integrations/email/prepare` | Queue an email approval |
| POST | `/integrations/email/send-approved/{id}` | Send only an approved email using SMTP |
| GET | `/approvals` | List approval requests |
| GET | `/activity` | Activity history |

## Tests

```bash
pytest -q
```

Tests use a temporary SQLite database. Run tests before every submission and report only the actual results from your machine.

## GitHub upload

```bash
git init
git add .
git commit -m "Upgrade BizAgent to Level 3 multi-agent platform"
git branch -M main
git remote add origin YOUR_GITHUB_REPOSITORY_URL
git push -u origin main
```

## Honest capability and safety boundaries

This is a hackathon prototype, not a production business operator. LLM reasoning is optional and depends on your provider credentials/network. The document extractor produces candidate fields that must be checked against the original. The reminder scanner creates internal records only. SMTP sending is possible only after a human prepares and approves a message and explicitly confirms sending. No bank, accounting, ERP, WhatsApp or supplier portal integration is included. Payments are records only; the app never moves money or places orders.

Before real business use, add authentication, role-based access, secrets management, rate limits, database backups, privacy controls, robust monitoring and security review.
