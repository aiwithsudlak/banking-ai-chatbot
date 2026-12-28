# Lala Bank Multi-Version Chatbot

This monorepo contains a shared website frontend and three independently
deployable chatbot implementations.

```text
banking-ai-chatbot/
├── frontend/                 # Shared React website and version selector
├── versions/
│   ├── v1/                   # Deterministic rule-based chatbot
│   ├── v2/                   # Prompt-based Groq chatbot
│   └── v3/                   # Qdrant RAG + Groq/LangGraph agent
├── infrastructure/
│   └── docker-compose.yml    # Local/development multi-version deployment
└── .github/workflows/ci.yml
```

## Version switching

The frontend sends requests to version-specific API paths:

- `POST /api/v1/chat`
- `POST /api/v2/chat`
- `POST /api/v3/chat`

Switching versions starts a new version-scoped conversation. V1 and V2 use
process-local sessions. V3 uses a local Qdrant index, retrieves numbered Lala
Bank policy documents, and returns citations with Groq-generated answers.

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

## Run V2 locally

Set `GROQ_API_KEY`, then start V2:

```sh
cd versions/v2
uv sync --locked --all-groups
uv run uvicorn lala_chatbot_v2.app:app --app-dir src --reload --port 8000
```

V2 classifies banking requests, routes supported intents to the matching
Markdown documents in `lala_bank_knowledge_base/`, and provides that context to
Groq. The included knowledge base is fictional demo content; V2 does not perform
authenticated account operations.

## Test V1 and V2 together in the browser

Run each service in a separate terminal. Start V1 on port 8000 as shown above.
For V2, set `GROQ_API_KEY`, then run it on port 8001:

```sh
cd versions/v2
uv sync --locked --all-groups
uv run uvicorn lala_chatbot_v2.app:app --app-dir src --reload --port 8001
```

Start the frontend with version-specific proxy targets:

```sh
cd frontend
VITE_API_V1_PROXY_TARGET=http://127.0.0.1:8000 \
VITE_API_V2_PROXY_TARGET=http://127.0.0.1:8001 \
npm run dev -- --host 127.0.0.1
```

Open `http://127.0.0.1:5173`, open the chat widget, and select **V1 · Basic**
or **V2 · Prompt** from the version menu. Set `VITE_API_V3_PROXY_TARGET` too
when running V3 locally. Without a Groq API key, V2's chat endpoint returns
HTTP 503; its automated tests use a mocked LLM and do not need a key.

## Run V3 locally

```sh
cd versions/v3
uv sync --locked --all-groups
```

The embedding model must be cached locally once (the model is downloaded only
for this preparation step):

```sh
uv run python -c "from sentence_transformers import SentenceTransformer; from transformers import AutoTokenizer; SentenceTransformer('BAAI/bge-small-en-v1.5', device='cpu'); AutoTokenizer.from_pretrained('BAAI/bge-small-en-v1.5')"
```

Set `GROQ_API_KEY` in the environment. Start the services in separate
terminals from `versions/v3`:

```sh
uv run lala-chatbot-v3 chat-service --host 127.0.0.1 --port 8002
```

```sh
uv run lala-chatbot-v3 api --host 127.0.0.1 --port 8003
```

The chat service automatically indexes the 17 numbered V3 policy documents on
first start. In a third terminal, run the frontend with
`VITE_API_V3_PROXY_TARGET=http://127.0.0.1:8003`, then open
`http://127.0.0.1:5173` and select **V3 · Agent**.

```sh
cd frontend
VITE_API_V3_PROXY_TARGET=http://127.0.0.1:8003 npm run dev -- --host 127.0.0.1
```

## Run all containers locally

Create or update the repository-root `.env` file and add your Groq API key:

```dotenv
GROQ_API_KEY=your-groq-api-key
```

Keep this key private and do not commit `.env`. The same key is used by V2 and
V3. Docker Compose will report a configuration error if it is missing.

From the repository root, build and start the complete stack:

```sh
docker compose -f infrastructure/docker-compose.yml up --build
```

Open `http://localhost:8080`. The V3 agent indexes the policy documents into
its persistent local Qdrant volume on startup. To run it in the background,
add `-d`; view service status with `docker compose -f infrastructure/docker-compose.yml ps`
and logs with `docker compose -f infrastructure/docker-compose.yml logs -f`.
Stop the stack with `docker compose -f infrastructure/docker-compose.yml down`.

## Validation

From `versions/v1`:

```sh
uv run pytest
uv run ruff check .
uv run mypy src
```

From `versions/v2`:

```sh
uv run pytest
```

From `versions/v3`:

```sh
uv run --locked pytest
uv run --locked ruff check src tests
```

From `frontend`:

```sh
npm ci
npm run build
```
