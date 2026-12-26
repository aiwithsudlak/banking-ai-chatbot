from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

import lala_chatbot_v2.app as app_module
from lala_chatbot_v2.intent_router import IntentClassification
from lala_chatbot_v2.llm.llm import (
    LLMAuthenticationError,
    LLMConfigurationError,
    LLMProviderError,
)

client = TestClient(app_module.app)


@pytest.fixture(autouse=True)
def clear_conversations(monkeypatch):
    app_module.conversations.clear()

    async def classify_as_kyc(_message, _history):
        return IntentClassification(domain="banking", intent="verify_my_identity")

    monkeypatch.setattr(app_module, "classify_intent", classify_as_kyc)
    yield
    app_module.conversations.clear()


def test_chat_returns_frontend_contract_and_uses_system_prompt(monkeypatch):
    captured_messages = []

    async def fake_generate_reply(messages):
        captured_messages.append(messages)
        return "Hello from Lala."

    monkeypatch.setattr(app_module, "generate_reply", fake_generate_reply)
    request_id = uuid4()
    response = client.post(
        "/chat",
        json={"message": "Hello"},
        headers={"X-Request-ID": str(request_id)},
    )

    assert response.status_code == 200
    data = response.json()
    assert set(data) == {"request_id", "session_id", "reply", "options"}
    assert data["request_id"] == str(request_id)
    assert data["reply"] == "Hello from Lala."
    assert data["options"] == []
    assert response.headers["X-Request-ID"] == str(request_id)
    assert captured_messages[0][0] == {
        "role": "system",
        "content": app_module.load_system_prompt(),
    }
    assert "05_kyc_and_account_updates.md" in captured_messages[0][1]["content"]
    assert "KYC and Account Updates" in captured_messages[0][1]["content"]
    assert captured_messages[0][-1] == {"role": "user", "content": "Hello"}


def test_chat_keeps_context_and_rejects_unknown_sessions(monkeypatch):
    captured_messages = []

    async def fake_generate_reply(messages):
        captured_messages.append(messages)
        return f"Reply {len(captured_messages)}"

    monkeypatch.setattr(app_module, "generate_reply", fake_generate_reply)
    first = client.post("/chat", json={"message": "What is KYC?"})
    session_id = first.json()["session_id"]

    second = client.post(
        "/chat",
        json={"message": "What about the documents?", "session_id": session_id},
    )

    assert second.status_code == 200
    assert captured_messages[1][2:] == [
        {"role": "user", "content": "What is KYC?"},
        {"role": "assistant", "content": "Reply 1"},
        {"role": "user", "content": "What about the documents?"},
    ]

    unknown = client.post(
        "/chat",
        json={"message": "Hello", "session_id": str(uuid4())},
    )
    assert unknown.status_code == 404


def test_agree_starts_chat_without_classifier_or_llm(monkeypatch):
    async def unexpected_call(*_args):
        raise AssertionError("terms acceptance should not call the LLM")

    monkeypatch.setattr(app_module, "classify_intent", unexpected_call)
    monkeypatch.setattr(app_module, "generate_reply", unexpected_call)

    response = client.post("/chat", json={"message": "Agree"})

    assert response.status_code == 200
    assert response.json()["reply"] == (
        "Thanks for agreeing. What can I help you with about Lala Bank?"
    )


@pytest.mark.parametrize(
    ("classification", "expected_reply"),
    [
        (
            IntentClassification(domain="non_banking", intent=None),
            "I'm here to help with Lala Bank banking questions. What would you like to know?",
        ),
        (
            IntentClassification(domain="banking", intent=None),
            (
                "I couldn't match that question to a verified Lala Bank document. "
                "Could you rephrase it or ask about accounts, cards, payments, "
                "fees, or security?"
            ),
        ),
    ],
)
def test_unroutable_questions_do_not_call_answer_model(
    monkeypatch,
    classification,
    expected_reply,
):
    async def classify(_message, _history):
        return classification

    async def unexpected_generation(_messages):
        raise AssertionError("an unroutable message must not be sent for an answer")

    monkeypatch.setattr(app_module, "classify_intent", classify)
    monkeypatch.setattr(app_module, "generate_reply", unexpected_generation)

    response = client.post("/chat", json={"message": "A question"})

    assert response.status_code == 200
    assert response.json()["reply"] == expected_reply


def test_action_intent_adds_secure_handoff_guidance(monkeypatch):
    captured_messages = []

    async def classify(_message, _history):
        return IntentClassification(domain="banking", intent="lost_or_stolen_card")

    async def generate(messages):
        captured_messages.append(messages)
        return "Please block your card using an authorized bank channel."

    monkeypatch.setattr(app_module, "classify_intent", classify)
    monkeypatch.setattr(app_module, "generate_reply", generate)

    response = client.post("/chat", json={"message": "I lost my debit card"})

    assert response.status_code == 200
    knowledge_message = captured_messages[0][1]["content"]
    assert "authenticated operation or human escalation" in knowledge_message
    assert "06_debit_cards.md" in knowledge_message
    assert "15_security_fraud_and_disputes.md" in knowledge_message


def test_savings_account_opening_uses_savings_and_opening_context(monkeypatch):
    captured_messages = []

    async def classify(_message, _history):
        return IntentClassification(domain="banking", intent="open_savings_account")

    async def generate(messages):
        captured_messages.append(messages)
        return "The demo KB includes basic, regular, and premium savings accounts."

    monkeypatch.setattr(app_module, "classify_intent", classify)
    monkeypatch.setattr(app_module, "generate_reply", generate)

    response = client.post(
        "/chat",
        json={"message": "How do I open a savings account?"},
    )

    assert response.status_code == 200
    knowledge_message = captured_messages[0][1]["content"]
    assert "02_savings_accounts.md" in knowledge_message
    assert "04_account_opening.md" in knowledge_message
    assert "Basic Savings Account" in knowledge_message
    assert "Account Opening Process" in knowledge_message


@pytest.mark.parametrize(
    ("error", "expected_status", "expected_detail"),
    [
        (
            LLMConfigurationError("missing key"),
            503,
            "GROQ_API_KEY is missing. Set it in the V2 environment and restart the service.",
        ),
        (
            LLMAuthenticationError("invalid key"),
            503,
            "Groq rejected the API key. Replace GROQ_API_KEY with a valid key and restart V2.",
        ),
        (
            LLMProviderError("provider unavailable"),
            502,
            "The chat provider is temporarily unavailable.",
        ),
    ],
)
def test_chat_reports_llm_failures(monkeypatch, error, expected_status, expected_detail):
    async def fail_to_generate_reply(_messages):
        raise error

    monkeypatch.setattr(app_module, "generate_reply", fail_to_generate_reply)
    response = client.post("/chat", json={"message": "Hello"})

    assert response.status_code == expected_status
    assert response.json()["detail"] == expected_detail
