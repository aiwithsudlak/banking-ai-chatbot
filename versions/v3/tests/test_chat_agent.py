import asyncio
from types import SimpleNamespace
from uuid import uuid4

from langchain_core.messages import AIMessage

from lala_chatbot_v3.agents import chat_agent
from lala_chatbot_v3.schemas.schema import ChatRequest


def test_graph_uses_retrieved_context_and_returns_citations(monkeypatch):
    result = SimpleNamespace(
        payload={
            "source_path": "02_savings_accounts.md",
            "heading_path": "Opening an account",
            "content": "Ask a banker to open the account.",
        },
        score=0.83,
    )

    class FakeLLM:
        async def ainvoke(self, messages):
            assert "02_savings_accounts.md" in messages[0].content
            assert "Ask a banker to open the account" in messages[0].content
            return AIMessage(content="Ask a banker to open a savings account.")

    monkeypatch.setattr(
        chat_agent,
        "retrieve_context",
        lambda _query: ([result], "[Source 1: 02_savings_accounts.md]\nAsk a banker to open the account."),
    )
    monkeypatch.setattr(chat_agent, "create_llm", lambda: FakeLLM())
    session_id = uuid4()

    response = asyncio.run(
        chat_agent.agent.ainvoke(
            ChatRequest(message="How do I open a savings account?"),
            config={"configurable": {"thread_id": str(session_id)}},
        )
    )

    assert response["reply"] == "Ask a banker to open a savings account."
    assert response["session_id"] == session_id
    assert response["citations"][0].source == "02_savings_accounts.md"


def test_agent_does_not_call_llm_without_retrieved_documents(monkeypatch):
    monkeypatch.setattr(chat_agent, "retrieve_context", lambda _query: ([], ""))
    monkeypatch.setattr(
        chat_agent,
        "create_llm",
        lambda: (_ for _ in ()).throw(AssertionError("LLM must not run")),
    )

    response = asyncio.run(
        chat_agent.chat_node(
            chat_agent.ChatState(message="How do I open an unknown product?"),
            {"configurable": {"thread_id": str(uuid4())}},
        )
    )

    assert "couldn't match" in response["reply"]
    assert response["citations"] == []
