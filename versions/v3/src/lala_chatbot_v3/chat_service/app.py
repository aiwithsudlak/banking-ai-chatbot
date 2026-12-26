import logging
import os
import re
from asyncio import to_thread
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated, cast
from uuid import UUID, uuid4

from dotenv import load_dotenv
from fastapi import FastAPI, Header, HTTPException, Response
from langchain_core.runnables import RunnableConfig
from openai import APIError, AuthenticationError, RateLimitError

from ..agents.chat_agent import agent, get_rag_pipeline
from ..demo.banking_store import DEFAULT_DEMO_DATABASE, DemoBankingStore
from ..llm.llm import LLMConfigurationError
from ..rag.ingestion.pipeline import IngestionReport, RAGPipeline, run_ingestion
from ..schemas.schema import (
    ChatRequest,
    ChatResponse,
    DemoSessionRequest,
    DemoSessionResponse,
    HandoffSummary,
    PendingAction,
)

load_dotenv()
logger = logging.getLogger(__name__)

database_path = Path(os.getenv("DEMO_DATABASE_PATH", str(DEFAULT_DEMO_DATABASE)))
banking_store = DemoBankingStore(database_path)


@asynccontextmanager
async def lifespan(application: FastAPI) -> AsyncIterator[None]:
    banking_store.initialize()
    report = cast(IngestionReport, await to_thread(run_ingestion))
    if report.failed_count:
        raise RuntimeError(
            f"Knowledge-base ingestion failed for {report.failed_count} document(s)."
        )

    rag_pipeline = cast(RAGPipeline, await to_thread(get_rag_pipeline))
    if rag_pipeline.vector_store.count() == 0:
        rag_pipeline.vector_store.close()
        raise RuntimeError("The Lala Bank knowledge base has no indexed chunks.")

    application.state.rag_pipeline = rag_pipeline
    try:
        yield
    finally:
        rag_pipeline.vector_store.close()


app = FastAPI(title="Banking Chat Agent Service", lifespan=lifespan)

HANDOFF_TERMS = ("talk to a person", "human agent", "speak to someone", "human support")
BALANCE_TERMS = ("my balance", "account balance", "check balance", "balance in my")
STATEMENT_TERMS = ("mini statement", "recent transactions", "transaction history", "my transactions")
CARD_BLOCK_TERMS = ("block my card", "block card", "lost my card", "stolen card", "card is lost")
DISPUTE_TERMS = ("raise a dispute", "open a dispute", "dispute this", "report this transaction")


@app.get("/health")
async def health_check() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/ready")
async def readiness_check() -> dict[str, str]:
    try:
        banking_store.initialize()
    except Exception as exc:
        logger.exception("Demo banking store is not ready")
        raise HTTPException(status_code=503, detail="Demo banking store is unavailable") from exc
    return {"status": "ready"}


@app.post("/demo/sessions", response_model=DemoSessionResponse)
async def create_demo_session(payload: DemoSessionRequest) -> DemoSessionResponse:
    session = banking_store.create_session(payload.profile)
    return DemoSessionResponse(**session)


def _response(
    *,
    request_id: UUID,
    session_id: UUID,
    reply: str,
    **values,
) -> ChatResponse:
    return ChatResponse(
        request_id=request_id,
        session_id=session_id,
        reply=reply,
        **values,
    )


@app.post("/internal/chat", response_model=ChatResponse)
async def chat_endpoint(
    payload: ChatRequest,
    response: Response,
    request_id: Annotated[UUID | None, Header(alias="X-Request-ID")] = None,
) -> ChatResponse:
    active_request_id = request_id or uuid4()
    response.headers["X-Request-ID"] = str(active_request_id)

    if (payload.action_id is None) != (payload.confirm_action is None):
        raise HTTPException(
            status_code=422,
            detail="action_id and confirm_action must be provided together",
        )

    if payload.session_id is None:
        session = banking_store.create_session()
        active_session_id = UUID(session["session_id"])
    else:
        active_session_id = payload.session_id
        if banking_store.get_customer(str(active_session_id)) is None:
            raise HTTPException(status_code=401, detail="Unknown demo session")

    session_id = str(active_session_id)
    notice = "Synthetic demo identity, data, and actions; not a real bank."

    if payload.action_id is not None:
        try:
            outcome = banking_store.resolve_action(
                session_id,
                str(payload.action_id),
                confirm=bool(payload.confirm_action),
            )
        except ValueError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        pending_action = PendingAction(
            action_id=UUID(outcome["action_id"]),
            action_type=outcome["action_type"],
            summary=outcome["result"] or "Action cancelled.",
            status=outcome["status"],
        )
        return _response(
            request_id=active_request_id,
            session_id=active_session_id,
            reply=outcome["result"] or "Action cancelled.",
            pending_action=pending_action,
        )

    normalized = re.sub(r"\s+", " ", payload.message.casefold()).strip()

    if normalized in {"agree", "i agree"}:
        return _response(
            request_id=active_request_id,
            session_id=active_session_id,
            reply="Thanks. Ask me a question about Lala Bank accounts, cards, payments, fees, or security.",
        )

    if normalized in {"i don't agree", "i do not agree", "disagree"}:
        return _response(
            request_id=active_request_id,
            session_id=active_session_id,
            reply="I can't continue the chat without your agreement to the chat terms.",
        )

    if any(term in normalized for term in HANDOFF_TERMS) or normalized in {
        "talk to support",
        "human",
        "agent",
        "speak to a human",
    }:
        return _response(
            request_id=active_request_id,
            session_id=active_session_id,
            reply="I’ve prepared a support handoff summary. No live agent has been contacted.",
            handoff=HandoffSummary(
                reason="Customer requested human support.",
                summary=f"Customer message: {payload.message[:500]}",
            ),
        )

    try:
        if any(term in normalized for term in CARD_BLOCK_TERMS):
            action = banking_store.propose_action(session_id, "card_block")
            pending = PendingAction(**action)
            return _response(
                request_id=active_request_id,
                session_id=active_session_id,
                reply=(
                    f"{action['summary']}. This is a simulated action. "
                    "Confirm explicitly to continue, or cancel."
                ),
                pending_action=pending,
            )

        if any(term in normalized for term in DISPUTE_TERMS):
            action = banking_store.propose_action(session_id, "dispute")
            pending = PendingAction(**action)
            return _response(
                request_id=active_request_id,
                session_id=active_session_id,
                reply=(
                    f"{action['summary']}. This is a simulated action. "
                    "Confirm explicitly to continue, or cancel."
                ),
                pending_action=pending,
            )

        if "card status" in normalized or "is my card blocked" in normalized:
            status = banking_store.get_card_status(session_id)
            return _response(
                request_id=active_request_id,
                session_id=active_session_id,
                reply=f"Your synthetic demo card is {status}.",
            )

        if any(term in normalized for term in BALANCE_TERMS):
            balance = banking_store.get_balance(session_id)
            return _response(
                request_id=active_request_id,
                session_id=active_session_id,
                reply=(
                    f"Your demo account ending {balance['masked_account'][-4:]} "
                    f"has a balance of {balance['currency']} {balance['balance']:,.2f}."
                ),
            )

        if any(term in normalized for term in STATEMENT_TERMS):
            transactions = banking_store.get_recent_transactions(session_id)
            lines = [
                f"- {item['occurred_at'][:10]}: {item['description']} — "
                f"{item['currency']} {item['amount']:,.2f}"
                for item in transactions
            ]
            return _response(
                request_id=active_request_id,
                session_id=active_session_id,
                reply="Recent synthetic demo transactions:\n" + "\n".join(lines),
            )
    except ValueError as exc:
        logger.warning("Demo action rejected request_id=%s: %s", active_request_id, exc)
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    config: RunnableConfig = {
        "configurable": {"thread_id": session_id},
        "metadata": {"request_id": str(active_request_id)},
    }
    try:
        result = await agent.ainvoke(payload, config=config)
    except LLMConfigurationError as exc:
        logger.error("LLM configuration error request_id=%s: %s", active_request_id, exc)
        raise HTTPException(
            status_code=503,
            detail=str(exc),
            headers={"X-Request-ID": str(active_request_id)},
        ) from exc
    except AuthenticationError as exc:
        logger.error("Groq rejected the API key request_id=%s", active_request_id)
        raise HTTPException(
            status_code=503,
            detail="Groq rejected the API key. Replace GROQ_API_KEY and restart V3.",
            headers={"X-Request-ID": str(active_request_id)},
        ) from exc
    except RateLimitError as exc:
        logger.warning("Groq rate limit request_id=%s", active_request_id)
        raise HTTPException(
            status_code=429,
            detail="Groq rate limit reached. Please retry shortly.",
            headers={"X-Request-ID": str(active_request_id)},
        ) from exc
    except APIError as exc:
        logger.exception("Groq request failed request_id=%s", active_request_id)
        raise HTTPException(
            status_code=503,
            detail=f"Groq could not complete the chat request (request_id={active_request_id})",
            headers={"X-Request-ID": str(active_request_id)},
        ) from exc
    except Exception as exc:
        logger.exception("Agent execution failed for request_id=%s", active_request_id)
        raise HTTPException(
            status_code=503,
            detail=f"Chat response unavailable (request_id={active_request_id})",
            headers={"X-Request-ID": str(active_request_id)},
        ) from exc

    return ChatResponse.model_validate(
        {
            **result,
            "request_id": active_request_id,
            "demo_notice": notice,
        }
    )
