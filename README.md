# Intelligent Query & Insight Engine

A demo-ready FastAPI backend that converts a narrow set of natural language finance questions into safe SQL, executes them on SQLite, and returns a human-readable insight.

## Features

- `POST /query` endpoint for natural language transaction questions
- `GET /health` endpoint with cache and database readiness metadata
- `GET /capabilities` endpoint to advertise supported query shapes and examples
- Guardrailed question parser instead of unrestricted SQL generation
- Parameterized SQL for injection safety
- Alias-aware parsing for more natural category phrasing like `restaurants` or `utilities`
- Idempotent SQLite bootstrap with performance indexes and WAL mode
- Thread-safe in-memory TTL cache for repeated questions
- Graceful error handling for unsupported questions and empty results
- Lightweight regression tests with zero extra test dependencies
- Optional external LLM summarization through environment variables with deterministic fallback

## Supported question patterns

- `How much did I spend on food last month?`
- `Show spending by category this month`
- `Which merchant did I spend the most at in the last 30 days?`
- `What is my average spend on travel this month?`
- `How many transactions did I make in the last 7 days?`
- `Show my category breakdown this week`
- `How much did I spend on restaurants last month?`
- `How many transactions did I make yesterday?`

## Quickstart

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
python -m unittest discover -s tests -v
```

Open [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs) for the interactive API docs.

## Optional LLM integration

If you have access to an OpenAI-compatible or other chat-completions endpoint, set:

```bash
export LLM_API_URL="https://your-provider.example/v1/chat/completions"
export LLM_MODEL="your-model-name"
export LLM_API_KEY="your-api-key"
```

If these variables are not present, the API automatically falls back to a template-based insight so the demo still works offline.

## Demo request

```bash
curl -X POST http://127.0.0.1:8000/query \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": 1,
    "question": "How much did I spend on food last month?"
  }'
```

## Design

1. Normalize the user question.
2. Detect the supported query type and filters.
3. Build parameterized SQL from a constrained internal representation.
4. Execute on SQLite and summarize the result.
5. Cache repeated requests by `user_id + normalized_question`.

## Notes

- The insight layer is template-driven for reliability during the demo.
- If `LLM_API_URL` and `LLM_MODEL` are configured, the insight layer will try the external LLM first and fall back on failure.
- The database is auto-seeded on first startup into `transactions.db`, and missing indexes are repaired on later startups.
- This implementation intentionally keeps the NLP scope narrow so the system is stable in a live assignment setting.
- Each query response now includes `query_kind`, a short `request_hash`, and `execution_time_ms` for easier debugging and profiling.
