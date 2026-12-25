# Lala Bank Multi-Version Chatbot

This monorepo contains a shared website frontend and three independently
deployable chatbot implementations.

```text
banking-ai-chatbot/
├── frontend/                 # Shared React website and version selector
├── versions/
│   ├── v1/                   # Deterministic rule-based chatbot
│   ├── v2/                   # Future prompt + Groq API implementation
│   └── v3/                   # Future agent + tools implementation
├── infrastructure/
│   └── docker-compose.yml    # Local/development multi-version deployment
└── .github/workflows/ci.yml
```

## Version switching

The frontend sends requests to version-specific API paths:

- `POST /api/v1/chat`
- `POST /api/v2/chat`
- `POST /api/v3/chat`

Switching versions starts a new version-scoped conversation. V1 uses
process-local sessions; V2 and V3 remain placeholders until implemented.

## Run V1 locally

Start V1:

```sh
cd versions/v1
uv sync --locked --all-groups
uv run uvicorn banking_ai_chatbot.api.app:app --app-dir src --reload --port 8000
```

Start the shared frontend:

```sh
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`.

## Run all containers locally

```sh
docker compose -f infrastructure/docker-compose.yml up --build
```

Open `http://localhost:8080`. V2 and V3 are intentionally not implemented
and return a clear 503 response.

## Validation

From `versions/v1`:

```sh
uv run pytest
uv run ruff check .
uv run mypy src
```

From `frontend`:

```sh
npm ci
npm run build
```
