# Lala Bank Chatbot V1

V1 is the deterministic, rule-based implementation. It does not use an LLM,
database, agent, tool, or external API.

Run:

```sh
uv sync --locked --all-groups
uv run uvicorn banking_ai_chatbot.api.app:app --app-dir src --reload --port 8000
```

V1 exposes `GET /health` and `POST /chat`. The public reverse-proxy path is
`/api/v1/chat`.
