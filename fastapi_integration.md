# Integrating FastAPI endpoints with frontends

This guide explains how the Lala Bank React/Vite frontend connects to the
FastAPI chatbot, then generalizes the same HTTP integration steps for other
frontend frameworks. It covers the API contract, local development, request
and response handling, conversation sessions, CORS, deployment, errors, and
security.

## 1. Architecture and request flow

The browser does not call the language-model provider. The frontend sends
JSON over HTTP to FastAPI; FastAPI validates the request, invokes the
LangGraph agent, and returns a validated JSON response:

```text
React chat widget
    POST /chat (JSON)
        -> FastAPI ChatRequest validation
        -> LangGraph agent
    <- JSON ChatResponse
```

In local development, Vite forwards the browser's `/chat` request to the
backend at `http://127.0.0.1:8002`. In production, route `/chat` through the
same-origin web server or configure a separate API origin and allow it
explicitly in FastAPI's CORS settings.

## 2. Current API contract

The API is defined in `src/banking_ai_chatbot/api/app.py`; request and response
models are defined in `src/banking_ai_chatbot/schemas/schema.py`.

### Health check

```http
GET /health
```

Successful response:

```json
{"status":"ok"}
```

### Send a chat message

```http
POST /chat
Content-Type: application/json
```

First message in a conversation:

```json
{
  "message": "How do I view my account balance?"
}
```

Follow-up message: use the `session_id` returned by the first response:

```json
{
  "message": "Can I do that in the mobile app?",
  "session_id": "returned-session-uuid"
}
```

`message` is required. `session_id` is an optional UUID; omit it when starting
a new conversation. The server creates a session UUID if one was not supplied.

Successful response (`200 OK`):

```json
{
  "request_id": "unique-request-uuid",
  "session_id": "conversation-session-uuid",
  "reply": "The assistant's response text."
}
```

Keep the two identifiers distinct:

- `session_id` identifies a conversation. Send it on later turns if the user
  should have continuity.
- `request_id` identifies one HTTP request. It is useful when reporting or
  tracing a failed request; it is not the conversation key.

### Errors

- `422 Unprocessable Entity`: the JSON body is invalid (for example, missing
  `message` or malformed `session_id`). FastAPI returns validation details.
- `500 Internal Server Error`: the agent failed. The endpoint includes the
  request ID in its error detail and sets the `X-Request-ID` response header.
- Network errors: the browser could not reach the API, or the connection was
  interrupted before an HTTP response arrived.

Check `response.ok` before treating a response as a successful chat result.
Do not assume that every response body contains `reply`.

## 3. Start the backend and frontend locally

### Backend

From the repository root, install the Python project if it is not already
installed:

```bash
uv sync
```

The backend needs its Groq API key in the server environment. For local
development, put it in the root `.env` file, which is loaded by the backend:

```dotenv
GROQ_API_KEY=replace_with_your_key
```

Never put this provider key in frontend code or in a `VITE_` variable. Vite
variables are bundled into browser-visible assets.

Run FastAPI:

```bash
uv run uvicorn banking_ai_chatbot.api.app:app --reload --host 127.0.0.1 --port 8002
```

Verify that the server is available:

```bash
curl -i http://127.0.0.1:8002/health
```

You can test the actual chat contract independently of the frontend:

```bash
curl -i http://127.0.0.1:8002/chat \
  -H 'Content-Type: application/json' \
  -d '{"message":"How do I view my balance securely?"}'
```

Use the returned `session_id` in a second request to test continuity:

```bash
curl -i http://127.0.0.1:8002/chat \
  -H 'Content-Type: application/json' \
  -d '{"message":"Can you explain that another way?","session_id":"returned-session-uuid"}'
```

### Frontend

In another terminal:

```bash
cd frontend
npm ci
npm run dev
```

Open the Vite URL printed in the terminal (by default
`http://localhost:5173`). The existing `frontend/vite.config.ts` proxies
`/chat` to `http://127.0.0.1:8002`. To use another backend address in local
development, set the proxy target when starting Vite:

```bash
VITE_API_PROXY_TARGET=http://127.0.0.1:8001 npm run dev
```

The browser still requests the same-origin path `/chat`; the Vite development
server forwards it to the configured backend. This is a reverse proxy, not a
redirect, so frontend code does not need to know the backend host.

## 4. How the current frontend connects

The HTTP wrapper in `frontend/src/api.ts` centralizes the endpoint path,
request shape, response parsing, and error checks. It treats JSON from the
network as `unknown` until the required response fields have been checked.
The React component in `frontend/src/App.tsx` then:

1. Adds the user's message to the chat.
2. Calls `sendChatMessage(message, sessionId)`.
3. Renders `reply` and saves the returned `session_id` in React state.
4. Sends that session ID with the next turn.
5. Shows a visible failure message instead of inventing an assistant answer
   if the request fails.

For a different frontend framework, keep the same HTTP request and contract.
For example, the essential browser `fetch` flow is:

```js
async function sendMessage(message, sessionId) {
  const body = sessionId
    ? { message, session_id: sessionId }
    : { message };

  const response = await fetch('/chat', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  });

  let data;
  try {
    data = await response.json();
  } catch {
    data = null;
  }
  if (!response.ok) {
    const requestId = response.headers.get('X-Request-ID');
    throw new Error(
      `Chat request failed (${response.status})${requestId ? `: ${requestId}` : ''}`,
    );
  }

  if (
    typeof data.reply !== 'string' ||
    typeof data.session_id !== 'string' ||
    typeof data.request_id !== 'string'
  ) {
    throw new Error('Chat API returned an unexpected response.');
  }

  return data;
}
```

In a UI framework, keep the session ID in the state for the active
conversation, set it only after a successful response, and display loading
and error states. Do not silently substitute canned text for a failed API
request: that makes a broken integration look successful.

## 5. Session lifecycle and conversation continuity

The current frontend keeps `session_id` in component state. It is used for
follow-up messages while that page instance remains open. Reloading the page
starts a new frontend conversation because the message transcript and session
ID are not persisted by the UI.

The backend currently uses LangGraph's `InMemorySaver`. This has important
operational limits:

- Conversation state is held in server memory and is lost when the process
  restarts.
- A session is not shared between independent worker processes.
- Persisting a UUID in browser storage does not make server-side history
  durable or available to every worker.

If conversations must survive reloads, deployments, or multiple workers,
choose and configure a durable shared LangGraph checkpointer first. Then
persist the session ID on the frontend only if the product's privacy and
retention requirements allow it. Treat session IDs as identifiers, not as
authentication credentials or authorization to view customer data.

## 6. Same-origin proxy versus direct cross-origin requests

### Recommended: same-origin routing

For production, serving the frontend and routing `/chat` through the same
public origin is usually simplest:

```text
https://bank.example/       -> static frontend
https://bank.example/chat   -> reverse proxy to FastAPI
```

Configure the production web server or platform ingress to forward `/chat`
to FastAPI. The frontend can keep calling `/chat`, cookies (if later added)
remain same-origin, and browser CORS configuration is unnecessary for that
request.

### Separate frontend and API origins

If the frontend calls a different origin directly, for example
`https://api.example.com/chat`, set `VITE_API_BASE_URL` in the frontend's
build environment:

```dotenv
VITE_API_BASE_URL=https://api.example.com
```

The client uses this base URL when it is set; otherwise, it calls the
same-origin `/chat` path and local Vite proxy. A `VITE_` value is public
configuration, not a place for API keys or secrets.

The browser will enforce CORS. Add explicit trusted frontend origins to
FastAPI if direct cross-origin access is required:

```python
from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "https://bank.example",
    ],
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
    expose_headers=["X-Request-ID"],
)
```

Place this middleware configuration after creating the FastAPI `app`. Only
list origins you control. If cookie-based credentials are introduced, review
the authentication and CSRF design; use exact origins and the appropriate
credential settings rather than combining wildcard origins with credentials.
CORS is a browser access policy, not authentication or authorization.

## 7. Error handling and diagnostics

An API client should distinguish transport errors from HTTP errors:

1. A rejected `fetch` usually means network, DNS, TLS, or browser-policy
   failure; no HTTP response was received.
2. A non-2xx response means FastAPI or an upstream returned an HTTP error.
   Check its status and, when available, the `X-Request-ID`.
3. A 2xx response with an invalid body is still an integration error; validate
   the response shape before rendering it.

The frontend displays a simple, non-technical error and includes the request
reference when FastAPI supplied one. Do not display raw exception details to
customers. Use the request ID to correlate with trusted server-side logs.
For direct cross-origin requests, the backend must expose `X-Request-ID` for
browser JavaScript to read it; the CORS example above does this.

Useful checks when debugging:

- `GET /health` fails: check that Uvicorn is running, the port is correct, and
  the proxy target matches the backend.
- `POST /chat` returns `404`: check the path. This project serves `/chat`, not
  `/api/chat`.
- `POST /chat` returns `422`: compare the JSON property names and types with
  the contract above; the property is `session_id` in snake_case.
- `POST /chat` returns `500`: check backend logs and the `GROQ_API_KEY`
  configuration without putting secrets in browser logs.
- Browser reports a CORS error: use same-origin proxy routing or configure
  the exact frontend origin in FastAPI. Do not try to solve CORS by exposing
  provider credentials to the browser.
- The first turn works but later turns lose context: confirm that the frontend
  sends back the response's `session_id` and that the server uses a
  checkpointer with the required persistence and worker-sharing behavior.

## 8. Security and production checklist

- Keep provider credentials and private service keys exclusively on the
  backend. Do not prefix secrets with `VITE_`.
- Use HTTPS for public frontend and API traffic.
- Do not send passwords, PINs, one-time passcodes, card numbers, or other
  sensitive banking credentials to the assistant. The current UI warns users
  not to provide them; a production system also needs appropriate server-side
  controls, logging hygiene, retention limits, and compliance review.
- Treat user messages as untrusted input. Validate limits and content on the
  server; frontend validation is only a usability aid.
- Add authentication and authorization on the backend before exposing
  account-specific functions. A chat session ID is not proof of identity.
- Apply appropriate rate limits, request-size limits, monitoring, and
  operational timeouts at the API boundary.
- Use a durable shared checkpointer only after deciding how conversation
  history is protected, retained, and deleted.
- Test successful responses, validation failures, server errors, offline
  behavior, session continuity, and production routing.
- Replace illustrative frontend content and contact details, and complete
  legal, privacy, security, and banking-compliance review before public use.
