# Dellivery NDR Rescue

Production-oriented pilot implementation for India AI Open Round 2.

## Local run
1. `cd backend && python -m venv .venv`
2. Activate the venv and `pip install -r requirements.txt`
3. Copy `.env.example` to `.env`, set the verified TMS base URL and sandbox key.
4. Run `uvicorn app.main:app --reload --port 8000`.
5. In another terminal: `cd frontend && npm install && npm run dev`.

## Evaluation APIs
- `POST /api/eval/conversations` body: `{"awb":"...","tms_api_key":"..."}`
- `POST /api/eval/conversations/{id}/messages` body: `{"text":"..."}`

Set `EVAL_ENABLED=false` outside the evaluation deployment. Never commit `.env` or sandbox keys.

## Important status
This is an initial implementation scaffold, not yet production-certified. Before public deployment, replace in-memory conversation/timeline/idempotency stores with PostgreSQL transactions, add durable opt-out/reminder scheduling, verify exact TMS request/response schemas against the sandbox, enforce authentication for ops routes, add integration tests, and validate every supported language/outcome against the 300-case gold set.
