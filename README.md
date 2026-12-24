# Lala Bank chatbot — V1

V1 is a deterministic, rule-based demo with 187 fixed menu choices across 25
menus. It covers payments, international transfers, personal details, account
opening, loans, cards, digital banking, statements, and additional topics.
Unsupported questions are not answered, and account-specific requests are
directed to official secure channels.

V1 uses no LLM, external API provider, agent, tool, customer database, or
persistent conversation storage. Session state lives in process memory and
resets when the API restarts. Do not enter personal or account details.

## Run locally

Start the API:

```sh
uv run uvicorn banking_ai_chatbot.api.app:app --app-dir src --reload --port 8000
```

In another terminal, start the frontend:

```sh
cd frontend
npm run dev
```

The frontend guides users through consent and customer status, then offers
nested topic and subtopic menus. It does not collect credentials or claim to
authenticate users. Its default `/chat` proxy targets the local API on port
8000.

The previous full project snapshot is preserved outside this V1 worktree at
`../banking-ai-chatbot-v1-archive`. V2 and V3 will be organized separately
when those versions are built.