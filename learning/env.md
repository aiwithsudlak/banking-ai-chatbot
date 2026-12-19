uv add --dev pytest==8.3.5 ruff==0.9.10 mypy==1.15.0

uv lock
uv sync --locked

uv run pytest
uv run ruff check .
uv run mypy src

uv run pytest
uv run ruff check .
uv run mypy src

git add pyproject.toml uv.lock
git commit -m "Add pytest, ruff and mypy development dependencies"


for frontend : 

npm install
npm run dev


uv run uvicorn banking_ai_chatbot.api.app:app --app-dir src --reload --port 8002

uv run uvicorn banking_ai_chatbot.chat_service.app:app --app-dir src --reload --port 8001