import json
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import uuid4

import httpx
import pytest
from fastapi.testclient import TestClient

import banking_ai_chatbot.api.app as api_app
import banking_ai_chatbot.chat_service.app as chat_app


def test_gateway_forwards_chat_and_request_id(monkeypatch: pytest.MonkeyPatch) -> None:
    session_id = str(uuid4())
    forwarded_requests: list[httpx.Request] = []

    async def handle_request(request: httpx.Request) -> httpx.Response:
        forwarded_requests.append(request)
        return httpx.Response(
            200,
            json={
                "request_id": request.headers["X-Request-ID"],
                "session_id": session_id,
                "reply": "Hello from the chat service",
            },
            request=request,
        )

    chat_client = httpx.AsyncClient(
        base_url="http://chat-service:8001",
        transport=httpx.MockTransport(handle_request),
    )
    monkeypatch.setattr(api_app, "create_chat_client", lambda: chat_client)

    with TestClient(api_app.app) as client:
        response = client.post("/chat", json={"message": "Hello"})

    assert response.status_code == 200
    assert response.json()["session_id"] == session_id
    assert response.json()["reply"] == "Hello from the chat service"
    assert response.headers["X-Request-ID"] == response.json()["request_id"]
    assert forwarded_requests[0].url.path == "/internal/chat"
    assert json.loads(forwarded_requests[0].content) == {
        "message": "Hello",
        "session_id": None,
    }
    assert (
        forwarded_requests[0].headers["X-Request-ID"] == response.json()["request_id"]
    )


def test_gateway_reports_unavailable_chat_service(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async def fail_request(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("connection refused", request=request)

    chat_client = httpx.AsyncClient(
        base_url="http://chat-service:8001",
        transport=httpx.MockTransport(fail_request),
    )
    monkeypatch.setattr(api_app, "create_chat_client", lambda: chat_client)

    with TestClient(api_app.app) as client:
        response = client.post("/chat", json={"message": "Hello"})

    assert response.status_code == 503
    assert response.headers["X-Request-ID"] in response.json()["detail"]


def test_chat_service_invokes_agent_with_correlated_session(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    request_id = uuid4()
    session_id = uuid4()
    mock_agent = SimpleNamespace(
        ainvoke=AsyncMock(
            return_value={
                "session_id": session_id,
                "reply": "Hello from the agent",
            }
        )
    )
    monkeypatch.setattr(chat_app, "agent", mock_agent)

    with TestClient(chat_app.app) as client:
        response = client.post(
            "/internal/chat",
            headers={"X-Request-ID": str(request_id)},
            json={"message": "Hello", "session_id": str(session_id)},
        )

    assert response.status_code == 200
    assert response.json()["request_id"] == str(request_id)
    assert response.json()["session_id"] == str(session_id)
    mock_agent.ainvoke.assert_awaited_once()
    config = mock_agent.ainvoke.await_args.kwargs["config"]
    assert config["configurable"]["thread_id"] == str(session_id)
    assert config["metadata"]["request_id"] == str(request_id)
