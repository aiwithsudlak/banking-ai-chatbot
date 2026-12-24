from uuid import uuid4

from fastapi.testclient import TestClient

from banking_ai_chatbot.api.app import app


def test_chat_api_returns_a_deterministic_reply_and_request_id():
    request_id = uuid4()
    with TestClient(app) as client:
        response = client.post(
            "/chat",
            headers={"X-Request-ID": str(request_id)},
            json={"message": "Agree"},
        )

    assert response.status_code == 200
    assert response.headers["X-Request-ID"] == str(request_id)
    assert response.json()["request_id"] == str(request_id)
    assert response.json()["reply"] == "Are you an existing Lala Bank customer?"
    assert response.json()["options"] == ["Yes", "No"]


def test_chat_api_rejects_an_empty_message():
    with TestClient(app) as client:
        response = client.post("/chat", json={"message": ""})

    assert response.status_code == 422
