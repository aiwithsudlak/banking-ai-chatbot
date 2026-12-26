# Lala Bank Chatbot V3

V3 uses a local Qdrant vector store, BGE-small embeddings, and a Groq-backed
LangGraph agent. The chat service indexes the numbered Markdown policy
documents on startup, retrieves relevant chunks, and returns source citations.
Account balance, statement, card-block, and dispute demos use the separate
synthetic demo store; the large retail dataset is not exposed to the LLM.

## Run locally

Requirements: Python 3.12+, `uv`, and a Groq API key. The embedding model must
be available in the local Hugging Face cache; prepare it once after installing
dependencies:

```sh
uv sync --locked --all-groups
uv run python -c "from sentence_transformers import SentenceTransformer; from transformers import AutoTokenizer; SentenceTransformer('BAAI/bge-small-en-v1.5', device='cpu'); AutoTokenizer.from_pretrained('BAAI/bge-small-en-v1.5')"
```

Set `GROQ_API_KEY` in the environment, then start the internal service:

```sh
uv run lala-chatbot-v3 chat-service --host 127.0.0.1 --port 8002
```

The first start indexes the 17 numbered policy documents. Start the public
gateway in a second terminal:

```sh
uv run lala-chatbot-v3 api --host 127.0.0.1 --port 8003
```

Start the shared frontend in a third terminal:

```sh
cd ../../frontend
VITE_API_V3_PROXY_TARGET=http://127.0.0.1:8003 npm run dev -- --host 127.0.0.1
```

Open <http://127.0.0.1:5173>, open the chat widget, and select **V3 · Agent**.
The widget displays citations returned by V3. Set the key before starting the
chat service; changing it requires a service restart.

## Data paths

By default, the KB is `lala_bank_knowledge_base/` and local state is stored in
`src/lala_chatbot_v3/data/` (Qdrant plus the ingestion registry and demo DB).
Set `LALA_V3_KNOWLEDGE_BASE_DIR` or `LALA_V3_DATA_DIR` to override these paths.
Set `DEMO_DATABASE_PATH` to override the synthetic demo database alone.

## API and validation

The public gateway serves `/health`, `/ready`, and `POST /chat`. The internal
agent service listens on port 8002 locally and port 8001 in Docker Compose; it
is not published outside the Compose network.
The gateway preserves actionable Groq authentication, rate-limit, and
availability errors. Questions with no retrieved policy evidence receive a
deterministic no-match response instead of an unsupported LLM answer.

```sh
uv run --locked pytest
uv run --locked ruff check src tests
```

For the full local Compose stack, run from the repository root:

```sh
GROQ_API_KEY=your-key docker compose -f infrastructure/docker-compose.yml up --build
```

The V3 Docker image downloads the public embedding model at build time. The
V3 agent's Qdrant and SQLite state persist in the `chatbot-v3-data` volume.
