from uuid import uuid4
from fastapi import FastAPI, HTTPException, Response
from dotenv import load_dotenv
from langchain_core.runnables import RunnableConfig

from ..schemas.schema import ChatRequest, ChatResponse
from ..agents.chat_agent import agent

load_dotenv()


app = FastAPI(title="LangGraph Groq Chatbot API")


@app.get("/health")
async def health_check():
    return {"status": "ok"}


@app.post("/chat", response_model=ChatResponse)
async def chat_endpoint(payload: ChatRequest, response: Response) -> ChatResponse:
    # 1. Generate a fresh UUID for this specific HTTP request
    req_id = uuid4()

    # 2. Use the client's session_id if provided, or start a new session
    active_session = payload.session_id or uuid4()

    # 3. Attach the request UUID to the HTTP response headers for easy debugging
    response.headers["X-Request-ID"] = str(req_id)

    config: RunnableConfig = {"configurable": {"thread_id": str(active_session)}}

    try:
        raw_output = await agent.ainvoke(payload, config=config)
        return ChatResponse(**raw_output, request_id=req_id)
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Agent execution failed (request_id={req_id}): {str(e)}"
        )
