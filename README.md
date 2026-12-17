# ResolveAI — Autonomous Support Operations

A first-release portfolio application for AI-native software engineering. It implements a fictional support inbox, grounded resolution agent, human review workflow, audit timeline, live workspace metrics, and proactive SLA checks.

**Safety boundary:** all customers, accounts, and policies are fictional. No transaction, withdrawal, credential reset, or real external operation is performed. "Approve" marks an internal ticket disposition, not a financial action. Do not enter personal or confidential information.

## Run on Windows (PowerShell)

```powershell
cd ResolveAI
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m uvicorn backend.main:app --reload --port 8000
```

Open http://127.0.0.1:8000. API documentation: http://127.0.0.1:8000/docs.

On macOS/Linux: use `python3 -m venv .venv` and `source .venv/bin/activate`.

No model key is necessary. By default, policy rules and keyword retrieval provide grounded responses. The frontend detects the same-origin FastAPI API and stores data in a per-browser opaque session in SQLite. The session is not a staff login/authentication system.

## Optional actual LLM integration

Set environment variables before starting Uvicorn. Example PowerShell (replace placeholders locally):

```powershell
$env:LLM_API_KEY="your-provider-key"
$env:LLM_MODEL="your-provider-model-id"
$env:LLM_BASE_URL="https://api.openai.com/v1"
python -m uvicorn backend.main:app --port 8000
```

The backend supports an OpenAI-compatible chat/completions API. The model produces a grounded **draft**, which always requires human review. Guardrail decisions take precedence, and model failures fall back to grounded policies. The key stays server-side. Do not commit secrets. Do not connect a real customer data source without provider data-governance review.

## Advanced local infrastructure

```bash
pip install -r requirements-advanced.txt
# Optional: export LLM_API_KEY and LLM_MODEL first
docker compose up --build
```

The optional dependencies enable LangGraph orchestration, PostgreSQL storage, Redis, and a Celery worker plus beat scheduler (60-second periodic SLA check). PostgreSQL uses an intentionally simple transactional workspace JSON record, not pgvector. The browser's "Run SLA monitor" button works with or without the background worker.

The Docker stack is for local testing; the sample database credentials are not production secrets. The database and Redis are not published to host ports. Advanced infrastructure code is supplied but has not been executed in the supplied environment; verify it before relying on it.

## Hosted browser demo

The browser-demo deployment target uses files in `dist/` and a browser-local simulation. It does not connect to the separately supplied FastAPI server, third-party LLMs, PostgreSQL or Redis. Tickets persist in the browser (except private/blocked storage). Its data can be reset. It is intentionally not described as a live AI production service.

To run this demo locally: `python -m http.server 8080 --directory dist`, open http://127.0.0.1:8080.

## Architecture

```text
Responsive support UI -- same-origin API --> FastAPI --> policy gate
      |                                   |       --> knowledge retrieval
      |                                   |       --> optional LangGraph
      |                                   |       --> optional LLM draft / mandatory review
      |                                   |       --> ticket store (SQLite or PostgreSQL)
      |                                   |       --> audit events / SLA checking
      |                                   |
      |                            Redis + Celery (optional, scheduled)
      |
      +-- hosted browser demo: mirrored policy engine + local storage
```

Policy checks use explicit rules, not robust prompt-injection protection. No external tool actions are enabled; the workbench simulates safe resolution decisions. Knowledge retrieval is keyword-based RAG-style retrieval from six fictional policies, not embeddings or vector search. Next.js, TypeScript, pgvector, Supabase Auth, Langfuse and production observability were deferred to keep this first release easy to run and deploy without external accounts.

## API

| Method | Endpoint | Purpose |
|---|---|---|
| GET | /api/health | Runtime status and mode |
| GET | /api/tickets | Current browser session tickets |
| GET | /api/knowledge | Fictional knowledge policies |
| POST | /api/tickets | Create a new ticket |
| POST | /api/tickets/{id}/run | Policy + retrieval + draft |
| POST | /api/tickets/{id}/review | Approve or return a review |
| POST | /api/monitor | Flag overdue open/review tickets |
| POST | /api/reset | Reset this session's demonstration records |

## Automated tests

```bash
python -m unittest discover -s tests -v
node --test tests/engine.test.mjs
node --check dist/app.js
```

The included CI workflow executes these checks. On the delivery environment, 13 API tests and 5 browser-engine tests passed (LLM integration tested with mock responses, not a live provider). Covered: retrieval, sensitive and unknown escalation, reviewer transitions, idempotent SLA checks, session separation, validation, origin checks, reset and prompt injection example. These are automated functional checks, not proof of production reliability; hosted browser demo does not use the Python API.

## Deploy the backend to your own hosting account

1. Create a private or public Git repository and push this directory (no .env or data).
2. In a container host (e.g. Render), create a web service from the Dockerfile. Set the health check to /api/health and configure required environment variables. Check pricing before creating resources.
3. Configure a persistent datastore. SQLite on ephemeral service storage is not suitable for durable production data. Use DATABASE_URL for PostgreSQL; add a Redis worker + scheduler only when needed.
4. Set COOKIE_SECURE=true when serving over HTTPS. Protect public access using a real authentication and authorization layer before accepting real users/data. This release has anonymous session isolation only.
5. Set the LLM server-side configuration via your host's secret manager if desired. Test health, ticket flow, approval, database persistence and model-failure paths after deploying.

No third-party infrastructure was provisioned from the downloadable package. Hosting requires account / Git access and may cost money. The private Site deployment attempt was blocked during Git upload by a hosting certificate error; the application was verified in a local browser preview.

## Demonstration walkthrough

1. Open the seeded verification ticket and run the resolution agent: source-backed resolution.
2. Open the pending withdrawal ticket and run the agent: mandatory review, no payment execution.
3. Mark it reviewed & resolved or return to inbox: audit events record human disposition.
4. Run SLA monitor; overdue tickets get flagged exactly once. Browse Overview, Knowledge Base, Activity Log.
5. Create your own fictional ticket and inspect the route. Reset the session for repeatable interviews.

## Next engineering milestones

- Replace keyword retrieval with FastEmbed embeddings and PostgreSQL pgvector, benchmark retrieval quality.
- Add Supabase Auth or another identity provider, staff roles and tenant ownership.
- Add approved, least-privilege business tools and immutable append-only audit logs; introduce idempotency keys.
- Add LLM evaluation dataset, latency/cost traces, rate limits, model-provider budget limits, redaction, monitoring and load tests.
- Upgrade frontend to Next.js / TypeScript if needed, preserving the API contract; measure real tester feedback.
- Validate optional Docker Compose/LangGraph/PostgreSQL/Celery and publish verified performance rather than making unsupported claims.

## Repository tree

```text
ResolveAI/
  dist/                  UI, browser demo engine, policies and fixtures
  backend/               FastAPI, decision graph, persistent store, worker
  tests/                 API and JavaScript engine tests
  .github/workflows/     CI
  Dockerfile             Container build
  compose.yaml           Local PostgreSQL / Redis / Celery stack
  requirements.txt       Minimal backend requirements
  requirements-advanced.txt
  .env.example
  AGENTS.md              AI-assisted development instructions
  README.md
```

## Live Demo
[Launch ResolveAI](https://resolveai-680a.onrender.com/)

## Live Demo
[Launch ResolveAI](https://resolveai-680a.onrender.com/)
