import logging
from uuid import UUID, uuid4

from dotenv import load_dotenv
from fastapi import FastAPI, Header, HTTPException, Response
from langchain_core.runnables import RunnableConfig

from ..agents.chat_agent import agent
from ..schemas.schema import ChatRequest, ChatResponse

load_dotenv()

logger = logging.getLogger(__name__)

app = FastAPI(title="Banking Chat Agent Service")


@app.get("/health")
async def health_check() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/internal/chat", response_model=ChatResponse)
async def chat_endpoint(
    payload: ChatRequest,
    response: Response,
    request_id: UUID | None = Header(default=None, alias="X-Request-ID"),
) -> ChatResponse:
    active_request_id = request_id or uuid4()
    active_session_id = payload.session_id or uuid4()
    response.headers["X-Request-ID"] = str(active_request_id)

    config: RunnableConfig = {
        "configurable": {"thread_id": str(active_session_id)},
        "metadata": {"request_id": str(active_request_id)},
    }

    try:
        result = await agent.ainvoke(payload, config=config)
    except Exception as exc:
        logger.exception("Agent execution failed for request_id=%s", active_request_id)
        raise HTTPException(
            status_code=500,
            detail=f"Agent execution failed (request_id={active_request_id})",
        ) from exc

    return ChatResponse(**result, request_id=active_request_id)
