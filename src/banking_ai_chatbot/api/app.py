import logging
import os
from contextlib import asynccontextmanager
from typing import AsyncIterator
from uuid import uuid4

import httpx
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Request, Response

from ..schemas.schema import ChatRequest, ChatResponse

load_dotenv()

logger = logging.getLogger(__name__)


def create_chat_client() -> httpx.AsyncClient:
    return httpx.AsyncClient(
        base_url=os.getenv("CHAT_SERVICE_URL", "http://127.0.0.1:8001"),
        timeout=httpx.Timeout(connect=5.0, read=180.0, write=10.0, pool=5.0),
    )


@asynccontextmanager
async def lifespan(application: FastAPI) -> AsyncIterator[None]:
    async with create_chat_client() as client:
        application.state.chat_service_client = client
        yield


app = FastAPI(title="Banking Chat API Gateway", lifespan=lifespan)


@app.get("/health")
async def health_check() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/ready")
async def readiness_check(request: Request) -> dict[str, str]:
    try:
        service_response = await request.app.state.chat_service_client.get("/health")
        service_response.raise_for_status()
    except httpx.HTTPError as exc:
        logger.warning("Chat service is not ready: %s", exc)
        raise HTTPException(
            status_code=503, detail="Chat service is unavailable"
        ) from exc
    return {"status": "ready"}


@app.post("/chat", response_model=ChatResponse)
async def chat_endpoint(
    payload: ChatRequest,
    request: Request,
    response: Response,
) -> ChatResponse:
    request_id = uuid4()
    response.headers["X-Request-ID"] = str(request_id)

    try:
        service_response = await request.app.state.chat_service_client.post(
            "/internal/chat",
            json=payload.model_dump(mode="json"),
            headers={"X-Request-ID": str(request_id)},
        )
        service_response.raise_for_status()
    except httpx.TimeoutException as exc:
        logger.warning("Chat service timed out for request_id=%s", request_id)
        raise HTTPException(
            status_code=504,
            detail=f"Chat service timed out (request_id={request_id})",
            headers={"X-Request-ID": str(request_id)},
        ) from exc
    except httpx.RequestError as exc:
        logger.warning(
            "Chat service unavailable for request_id=%s: %s", request_id, exc
        )
        raise HTTPException(
            status_code=503,
            detail=f"Chat service unavailable (request_id={request_id})",
            headers={"X-Request-ID": str(request_id)},
        ) from exc
    except httpx.HTTPStatusError as exc:
        logger.error(
            "Chat service returned HTTP %s for request_id=%s",
            exc.response.status_code,
            request_id,
        )
        raise HTTPException(
            status_code=502,
            detail=f"Chat service request failed (request_id={request_id})",
            headers={"X-Request-ID": str(request_id)},
        ) from exc

    return ChatResponse.model_validate(service_response.json())
