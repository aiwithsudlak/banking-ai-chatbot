from uuid import UUID, uuid4

import httpx
from fastapi.testclient import TestClient

from lala_chatbot_v3.api import app as gateway
from lala_chatbot_v3.app import app


class FakeChatServiceClient:
    def __init__(self, status_code: int = 200, response_data: dict | None = None):
        self.status_code = status_code
        self.response_data = response_data or {}
        self.forwarded_payload = None
        self.forwarded_headers = None

    async def __aenter__(self):
        return self

    async def __aexit__(self, *_args):
        return None

    async def get(self, _path: str):
        return httpx.Response(
            200,
            json={"status": "ready"},
            request=httpx.Request("GET", "http://chat-service/ready"),
        )

    async def post(self, _path: str, *, json: dict, headers: dict):
        self.forwarded_payload = json
        self.forwarded_headers = headers
        data = dict(self.response_data)
        if "request_id" in data:
            data["request_id"] = headers["X-Request-ID"]
        return httpx.Response(
            self.status_code,
            json=data,
            request=httpx.Request("POST", "http://chat-service/internal/chat"),
        )


def test_health_identifies_v3():
    with TestClient(app) as client:
        response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "version": "v3"}


def test_gateway_forwards_chat_and_returns_rag_citations(monkeypatch):
    session_id = str(uuid4())
    fake_client = FakeChatServiceClient(
        response_data={
            "request_id": str(uuid4()),
            "session_id": session_id,
            "reply": "You can open a savings account.",
            "citations": [
                {
                    "source": "02_savings_accounts.md",
                    "section": "Opening an account",
                    "score": 0.83,
                }
            ],
        }
    )
    monkeypatch.setattr(gateway, "create_chat_client", lambda: fake_client)

    with TestClient(app) as client:
        response = client.post("/chat", json={"message": "How do I save?"})

    assert response.status_code == 200
    assert response.json()["reply"] == "You can open a savings account."
    assert response.json()["citations"][0]["source"] == "02_savings_accounts.md"
    assert UUID(response.headers["X-Request-ID"])
    assert fake_client.forwarded_payload == {
        "message": "How do I save?",
        "session_id": None,
    }
    assert fake_client.forwarded_headers["X-Request-ID"] == response.headers["X-Request-ID"]


def test_gateway_preserves_provider_error_detail(monkeypatch):
    fake_client = FakeChatServiceClient(
        status_code=503,
        response_data={
            "detail": "Groq rejected the API key. Replace GROQ_API_KEY and restart V3."
        },
    )
    monkeypatch.setattr(gateway, "create_chat_client", lambda: fake_client)

    with TestClient(app) as client:
        response = client.post("/chat", json={"message": "How do I save?"})

    assert response.status_code == 503
    assert "Groq rejected the API key" in response.json()["detail"]


def test_chat_validates_request_contract():
    with TestClient(app) as client:
        empty_message = client.post("/chat", json={"message": ""})
        unknown_field = client.post(
            "/chat",
            json={"message": "Hello", "unexpected": True},
        )

    assert empty_message.status_code == 422
    assert unknown_field.status_code == 422
