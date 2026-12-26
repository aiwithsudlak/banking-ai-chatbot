import asyncio
from pathlib import Path

import pytest

from lala_chatbot_v2 import intent_router
from lala_chatbot_v2.intent_router import (
    ACTION_REQUIRED_INTENTS,
    INTENT_TO_DOCS,
    IntentClassification,
    classify_intent,
    route_intent,
)
from lala_chatbot_v2.knowledge_base import load_knowledge_context
from lala_chatbot_v2.llm.llm import LLMProviderError


@pytest.mark.parametrize(
    ("classification", "expected_status"),
    [
        (None, "invalid_output"),
        ({"domain": [], "intent": None}, "invalid_output"),
        ({"domain": "non_banking", "intent": None}, "non_banking"),
        ({"domain": "banking", "intent": None}, "unsupported_intent"),
        (
            {"domain": "banking", "intent": "not_a_supported_intent"},
            "unknown_intent",
        ),
    ],
)
def test_route_intent_validates_classifier_output(classification, expected_status):
    assert route_intent(classification).status == expected_status


def test_all_mapped_documents_exist_and_are_loadable():
    filenames = tuple(
        sorted({filename for documents in INTENT_TO_DOCS.values() for filename in documents})
    )

    context = load_knowledge_context(filenames)

    assert all((Path("lala_bank_knowledge_base") / filename).is_file() for filename in filenames)
    assert all(f"Source: {filename}" in context for filename in filenames)
    assert "policy_status: demo_only" not in context


def test_action_intents_are_marked_for_escalation():
    route = route_intent(
        {"domain": "banking", "intent": "lost_or_stolen_card"}
    )

    assert route.status == "routed"
    assert route.documents == (
        "06_debit_cards.md",
        "15_security_fraud_and_disputes.md",
    )
    assert route.action_required
    assert ACTION_REQUIRED_INTENTS.issubset(INTENT_TO_DOCS)


def test_savings_account_opening_routes_to_product_and_opening_documents():
    route = route_intent(
        {"domain": "banking", "intent": "open_savings_account"}
    )

    assert route.status == "routed"
    assert route.documents == (
        "02_savings_accounts.md",
        "04_account_opening.md",
    )


def test_classifier_uses_structured_output_and_prior_turns(monkeypatch):
    captured_messages = []
    expected = IntentClassification(domain="banking", intent="pending_transfer")

    class StructuredModel:
        async def ainvoke(self, messages):
            captured_messages.extend(messages)
            return expected

    class FakeLLM:
        def with_structured_output(self, schema, *, method):
            assert schema is IntentClassification
            assert method == "function_calling"
            return StructuredModel()

    monkeypatch.setattr(intent_router, "create_llm", lambda: FakeLLM())

    result = asyncio.run(
        classify_intent(
            "It is still pending",
            [{"role": "user", "content": "My transfer has not arrived"}],
        )
    )

    assert result == expected
    assert captured_messages[-2] == {
        "role": "user",
        "content": "My transfer has not arrived",
    }
    assert captured_messages[-1] == {
        "role": "user",
        "content": "It is still pending",
    }


def test_classifier_rejects_invalid_structured_output(monkeypatch):
    class StructuredModel:
        async def ainvoke(self, _messages):
            return {"domain": "banking", "intent": []}

    class FakeLLM:
        def with_structured_output(self, _schema, *, method):
            assert method == "function_calling"
            return StructuredModel()

    monkeypatch.setattr(intent_router, "create_llm", lambda: FakeLLM())

    with pytest.raises(LLMProviderError, match="invalid intent classification"):
        asyncio.run(classify_intent("Question", []))
