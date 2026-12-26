import asyncio
from types import SimpleNamespace
from uuid import uuid4

from fastapi.testclient import TestClient

from lala_chatbot_v3.chat_service import app as service
from lala_chatbot_v3.llm.llm import LLMConfigurationError


class FakeVectorStore:
    def count(self) -> int:
        return 1

    def close(self) -> None:
        return None


def prepare_service(monkeypatch):
    session_id = uuid4()
    monkeypatch.setattr(service.banking_store, "initialize", lambda: None)
    monkeypatch.setattr(
        service.banking_store,
        "create_session",
        lambda _profile="alex": {"session_id": str(session_id)},
    )
    monkeypatch.setattr(
        service.banking_store,
        "get_customer",
        lambda _session: {"customer_id": "demo"},
    )
    monkeypatch.setattr(
        service,
        "run_ingestion",
        lambda: SimpleNamespace(failed_count=0),
    )
    monkeypatch.setattr(
        service,
        "get_rag_pipeline",
        lambda: SimpleNamespace(vector_store=FakeVectorStore()),
    )
    return session_id


def test_agreement_starts_chat_without_an_llm_call(monkeypatch):
    session_id = prepare_service(monkeypatch)
    monkeypatch.setattr(
        service,
        "agent",
        SimpleNamespace(
            ainvoke=lambda *_args, **_kwargs: asyncio.sleep(
                0, result=(_ for _ in ()).throw(AssertionError("LLM must not run"))
            )
        ),
    )

    with TestClient(service.app) as client:
        response = client.post("/internal/chat", json={"message": "Agree"})

    assert response.status_code == 200
    assert response.json()["session_id"] == str(session_id)
    assert "Ask me a question" in response.json()["reply"]


def test_missing_groq_key_is_reported_to_the_chat_client(monkeypatch):
    prepare_service(monkeypatch)

    async def fail_for_missing_key(*_args, **_kwargs):
        raise LLMConfigurationError("GROQ_API_KEY is missing for V3.")

    monkeypatch.setattr(
        service,
        "agent",
        SimpleNamespace(ainvoke=fail_for_missing_key),
    )

    with TestClient(service.app) as client:
        response = client.post(
            "/internal/chat",
            json={"message": "How do I open a savings account?"},
        )

    assert response.status_code == 503
    assert response.json()["detail"] == "GROQ_API_KEY is missing for V3."
