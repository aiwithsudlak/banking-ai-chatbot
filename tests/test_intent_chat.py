from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient

import banking_ai_chatbot.api.app as api_app
from banking_ai_chatbot.intent_flow import IntentChatEngine


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr(api_app, "intent_chat", IntentChatEngine())
    return TestClient(api_app.app)


def _chat(client):
    session_id: str | None = None

    def say(message: str) -> dict:
        nonlocal session_id
        payload = {"message": message}
        if session_id:
            payload["session_id"] = session_id
        response = client.post("/chat", json=payload)
        assert response.status_code == 200
        result = response.json()
        session_id = result["session_id"]
        return result

    return say


def test_main_menu_and_more_options_expose_a_broad_topic_catalog(client):
    say = _chat(client)
    say("Agree")
    welcome = say("No")

    assert len(welcome["options"]) >= 10
    assert {
        "Payments",
        "International payments",
        "Change personal details",
        "Account opening",
        "Loans / mortgages",
        "Card queries",
        "Internet banking enquiries",
        "Statements / balances",
        "More options",
    }.issubset(welcome["options"])

    extra_topics = say("More options")
    assert len(extra_topics["options"]) >= 8
    assert {
        "Accounts and savings",
        "Fees and charges",
        "Branches and contact",
        "Mobile banking",
        "Security and fraud",
        "Cheques and cash",
        "Standing orders",
    }.issubset(extra_topics["options"])


def test_payments_include_many_fixed_choices_and_safe_login_guidance(client):
    say = _chat(client)
    say("Agree")
    say("No")
    payments = say("Payments")

    assert len(payments["options"]) >= 9
    assert {
        "Add a biller",
        "Add a beneficiary",
        "Make credit card payments",
        "Make a transfer",
        "Make an instant payment",
        "Generate a transaction code",
        "Make a loan payment",
        "More payment options",
    }.issubset(payments["options"])

    biller = say("Add a biller")
    assert "official online or mobile banking channel" in biller["reply"]
    assert biller["options"] == ["Yes, show sign-in steps", "No, back to topics"]

    sign_in_steps = say("Yes, show sign-in steps")
    assert "Never share your password, PIN or one-time code" in sign_in_steps["reply"]
    assert sign_in_steps["options"] == [
        "I signed in",
        "I still need help",
        "Back to topics",
    ]

    more_payments = say("Back to topics")
    assert "More options" in more_payments["options"]


def test_existing_customer_account_queries_are_never_authenticated(client):
    say = _chat(client)
    say("Agree")
    assert say("Yes")["reply"] == (
        "Are you registered for Lala Bank online or mobile banking?"
    )
    assert say("Yes")["reply"] == (
        "Is your query about your Lala Bank account or card?"
    )

    restricted = say("Yes")
    assert "cannot service account or card queries" in restricted["reply"]
    assert restricted["options"] == ["Yes, show sign-in steps", "No, back to topics"]

    sign_in_steps = say("Yes, show sign-in steps")
    assert "I signed in" in sign_in_steps["options"]
    continued = say("I signed in")
    assert continued["reply"].startswith("I can’t verify a sign-in")
    assert "Payments" in continued["options"]


def test_account_opening_and_loan_paths_return_to_large_topic_menu(client):
    say = _chat(client)
    say("Agree")
    say("No")
    say("Account opening")
    assert say("Savings account")["options"] == [
        "Resident",
        "Non-resident Indian",
    ]
    resident = say("Resident")
    assert "identity and address proof" in resident["reply"]
    assert len(resident["options"]) >= 10

    say("Loans / mortgages")
    assert say("Home loan")["options"] == ["Salaried", "Self-employed", "Other"]
    documents = say("Salaried")
    assert documents["reply"] == (
        "Keep recent salary slips, bank statements and property papers ready."
    )
    assert len(documents["options"]) >= 10


def test_out_of_scope_and_account_specific_questions_get_fixed_safe_replies(client):
    say = _chat(client)
    say("Agree")
    say("No")

    unsupported = say("What is the capital of France?")
    assert "Choose a banking topic" in unsupported["reply"]
    assert "Payments" in unsupported["options"]

    say("Payments")
    account_specific = say("What is my account balance?")
    assert "cannot view account or card information" in account_specific["reply"]
    assert "Add a biller" in account_specific["options"]

    unrecognized = say("Tell me a joke")
    assert "payment topic" in unrecognized["reply"]
    assert "Add a beneficiary" in unrecognized["options"]


def test_sessions_are_process_local_and_unknown_sessions_are_rejected(client):
    session_id = client.post("/chat", json={"message": "Agree"}).json()["session_id"]
    other_engine = IntentChatEngine()
    with pytest.raises(ValueError, match="Unknown chat session"):
        other_engine.respond("Yes", uuid4())
    with pytest.raises(ValueError, match="Unknown chat session"):
        other_engine.respond("Yes", UUID(session_id))
