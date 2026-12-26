# Lala Bank Chatbot V2

V2 is a prompt-based Lala Bank support chatbot powered by Groq. It uses the
system prompt in `src/lala_chatbot_v2/prompt/prompt.md` and keeps recent
conversation turns in process memory.

Set `GROQ_API_KEY` in the environment, then run:

```sh
uv sync --locked --all-groups
uv run uvicorn lala_chatbot_v2.app:app --app-dir src --reload --port 8000
```

When running from this directory, you can set the key in `.env` as
`GROQ_API_KEY=your-key`.
Never commit the key. Restart the V2 process after changing it. If chat reports
that Groq rejected the key, replace it with a valid Groq API key; a configured
but invalid key still fails authentication.

`GROQ_MODEL` is optional; it defaults to `openai/gpt-oss-120b`.

V2 makes a structured Groq classification call for each banking question,
routes supported intents to the mapped Markdown documents in
`lala_bank_knowledge_base/`, then sends those documents with the question to
Groq for an answer. This is deterministic document routing, not vector-search
RAG. Unsupported banking intents and non-banking questions do not receive
invented answers. Conversation sessions are process-local and are lost when
the service restarts.

The included knowledge base is fictional `demo_only` content. Do not use it
for real customer support without replacing it with approved bank policies.
Intent routing selects static documents; it does not execute transfers, block
cards, authenticate customers, or perform other account operations.
