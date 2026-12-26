# Lala Bank shared website and chatbot frontend

A responsive React + Vite + TypeScript concept website with the Lala Bank
chatbot in its floating chat widget. A version selector switches between V1,
V2 and V3; V2 and V3 require a running Groq-backed API. V3 responses include
citations to retrieved Lala Bank policy documents.

V1 offers 187 fixed menu choices across 25 menus. V2 and V3 accept natural
language; V3 grounds policy answers in cited Markdown documents. The account
balance, statement, card-block, and dispute paths are isolated synthetic demo
operations, not real banking services.

## Run locally

Requirements: Node.js 20+ and npm.

```bash
npm install
npm run dev
```

Open http://localhost:5173.

## Production build

```bash
npm run build
npm run preview
```

## Chatbot API integration

The frontend sends version-specific requests:

```json
POST /api/v1/chat
{"message":"Agree","session_id":null}
```

Each response includes the `session_id`, `reply`, and available `options`;
V3 may also return document citations. The UI sends the session ID on later
turns. V1 session state is held in memory by the API process and resets when it
restarts. Switching versions starts a new conversation.

Start the API from the repository root:

```bash
cd versions/v1
uv run uvicorn banking_ai_chatbot.api.app:app --app-dir src --reload --host 127.0.0.1 --port 8000
```

In another terminal, start the frontend from `frontend/`:

```bash
npm run dev
```

Vite proxies `/api/v1`, `/api/v2` and `/api/v3` to
`http://127.0.0.1:8000` by default. Set `VITE_API_PROXY_TARGET` to change the
default target, or set `VITE_API_V1_PROXY_TARGET`,
`VITE_API_V2_PROXY_TARGET` and `VITE_API_V3_PROXY_TARGET` to run separate
version services. V3 uses a gateway on port 8003 and an internal agent service
on port 8002. Start V1 on port 8000, V2 on port 8001, the V3 agent on port
8002, and the V3 gateway on port 8003, then start the frontend with:

```bash
VITE_API_V1_PROXY_TARGET=http://127.0.0.1:8000 \
VITE_API_V2_PROXY_TARGET=http://127.0.0.1:8001 \
VITE_API_V3_PROXY_TARGET=http://127.0.0.1:8003 \
npm run dev -- --host 127.0.0.1
```

The widget displays a visible error if the API request fails. V1 uses
predefined replies. V2 uses Groq for intent classification and answers grounded
in mapped Markdown documents; it has no live customer database or authenticated
banking operations.
