# Lala Bank website and chatbot — V1

A responsive React + Vite + TypeScript concept website with the deterministic
Lala Bank V1 chatbot in its floating chat widget.

The chatbot offers 187 fixed menu choices across 25 menus, including payments,
international transfers, accounts, loans, cards, online banking, statements,
and security. It only provides predefined banking guidance; it cannot access
accounts, complete transactions, or answer unrelated questions.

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

The frontend sends `POST /chat` with:

```json
{"message":"Agree"}
```

Each response includes the `session_id`, `reply`, and available `options`; the
UI sends the session ID on later turns. V1 session state is held in memory by
the API process and resets when it restarts.

Start the API from the repository root:

```bash
uv run uvicorn banking_ai_chatbot.api.app:app --app-dir src --reload --host 127.0.0.1 --port 8000
```

In another terminal, start the frontend from `frontend/`:

```bash
npm run dev
```

Vite proxies `/chat` to `http://127.0.0.1:8000` by default. Set
`VITE_API_PROXY_TARGET` to use another backend URL.

The widget displays a visible error if the API request fails. It does not
connect to a model, customer database, or banking tool.
