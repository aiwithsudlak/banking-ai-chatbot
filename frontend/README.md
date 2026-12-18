# Lala Bank frontend

A responsive React + Vite + TypeScript concept frontend for the Lala Bank banking-chatbot project. It uses original Lala Bank branding and placeholder product content; it does not reproduce HSBC branding or proprietary copy.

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

The chat widget sends `POST /chat` with JSON matching the FastAPI `ChatRequest`:

```json
{"message":"How do I check my balance?"}
```

After the first successful response, it includes the returned `session_id` in
subsequent requests so the backend can continue the same conversation. The
FastAPI response contains `request_id`, `session_id`, and `reply`. The frontend
uses the `reply` field and shows a visible error if the API request fails.
For a separate backend origin, set `VITE_API_BASE_URL` in the frontend build
environment; leave it unset to use Vite's local `/chat` proxy.

Start the backend from the repository root:

```bash
uv run uvicorn banking_ai_chatbot.api.app:app --reload --host 127.0.0.1 --port 8002
```

In another terminal, start the frontend from `frontend/`:

```bash
npm run dev
```

Vite proxies `/chat` to `http://127.0.0.1:8002` by default. Override the
backend URL with `VITE_API_PROXY_TARGET` when starting Vite, for example:

```bash
VITE_API_PROXY_TARGET=http://127.0.0.1:8001 npm run dev
```

The widget does not invent a response when the API fails; it displays an error
instead. It never displays or fabricates account balances and warns users not
to share passwords, PINs or OTPs.

See [the detailed FastAPI integration guide](../fastapi_integration.md) for
the API contract, CORS and deployment options, session behavior, and error
handling.

## Before public launch

- Replace illustrative email address and placeholder support/legal links.
- Review [the FastAPI integration guide](../fastapi_integration.md) before
  deploying the frontend and API together.
- Have legal/compliance review the brand, product descriptions, privacy notice and disclaimers.
- Add real authentication only through a secure, reviewed identity flow. Never authenticate a customer based only on a chat selection.
