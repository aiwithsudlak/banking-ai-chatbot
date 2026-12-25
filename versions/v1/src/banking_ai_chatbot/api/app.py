import logging
from uuid import UUID, uuid4

from fastapi import FastAPI, Header, HTTPException, Response

from ..intent_flow import IntentChatEngine
from ..schemas.schema import ChatRequest, ChatResponse

logger = logging.getLogger(__name__)
intent_chat = IntentChatEngine()
app = FastAPI(title="Lala Bank Intent Chat API")


@app.get("/health")
async def health_check() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/chat", response_model=ChatResponse)
async def chat_endpoint(
    payload: ChatRequest,
    response: Response,
    request_id: UUID | None = Header(default=None, alias="X-Request-ID"),
) -> ChatResponse:
    active_request_id = request_id or uuid4()
    response.headers["X-Request-ID"] = str(active_request_id)

    try:
        session_id, reply, options = intent_chat.respond(
            payload.message,
            payload.session_id,
        )
    except ValueError as exc:
        logger.info("Chat session rejected request_id=%s: %s", active_request_id, exc)
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    return ChatResponse(
        request_id=active_request_id,
        session_id=session_id,
        reply=reply,
        options=options,
    )
