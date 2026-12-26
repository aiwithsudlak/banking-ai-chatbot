FROM python:3.12-slim-bookworm

COPY --from=ghcr.io/astral-sh/uv:0.13.15 /uv /uvx /bin/

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    HF_HOME=/root/.cache/huggingface

WORKDIR /app
COPY pyproject.toml uv.lock README.md ./
RUN uv sync --frozen --no-dev --no-install-project

COPY src ./src
COPY lala_bank_knowledge_base ./lala_bank_knowledge_base
RUN uv sync --frozen --no-dev
RUN uv run --no-sync python -c "from sentence_transformers import SentenceTransformer; from transformers import AutoTokenizer; SentenceTransformer('BAAI/bge-small-en-v1.5', device='cpu'); AutoTokenizer.from_pretrained('BAAI/bge-small-en-v1.5')"

ENV PATH="/app/.venv/bin:$PATH"
ENV HF_HUB_OFFLINE=1 \
    TRANSFORMERS_OFFLINE=1 \
    LALA_V3_DATA_DIR=/app/data \
    PORT=8000

RUN mkdir -p /app/data

EXPOSE 8000 8001

HEALTHCHECK --interval=20s --timeout=5s --start-period=120s --retries=5 \
    CMD ["python", "-c", "import os; from urllib.request import urlopen; urlopen(f'http://127.0.0.1:{os.getenv(\"PORT\", \"8000\")}/ready', timeout=3)"]

CMD ["uvicorn", "lala_chatbot_v3.app:app", "--app-dir", "src", "--host", "0.0.0.0", "--port", "8000"]
