import asyncio
import logging
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path
from typing import Annotated
from uuid import UUID, uuid4

from fastapi import FastAPI, Header, HTTPException, Response

from .intent_router import classify_intent, route_intent
from .knowledge_base import build_knowledge_message, load_knowledge_context
from .llm.llm import (
    ChatMessage,
    LLMAuthenticationError,
    LLMConfigurationError,
    LLMProviderError,
    generate_reply,
)
from .schemas.api import ChatAPIRequest, ChatAPIResponse

logger = logging.getLogger(__name__)
MAX_HISTORY_MESSAGES = 20


@dataclass
class Conversation:
    messages: list[ChatMessage] = field(default_factory=list)
    lock: asyncio.Lock = field(default_factory=asyncio.Lock)


conversations: dict[UUID, Conversation] = {}


@lru_cache(maxsize=1)
def load_system_prompt() -> str:
    prompt_path = Path(__file__).parent / "prompt" / "prompt.md"
    prompt = prompt_path.read_text(encoding="utf-8").strip()
    if not prompt:
        raise RuntimeError(f"V2 system prompt is empty: {prompt_path}")
    return prompt


app = FastAPI(title="Lala Bank V2 Chat API")


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok", "version": "v2"}


@app.post("/chat")
async def chat(
    payload: ChatAPIRequest,
    response: Response,
    request_id: Annotated[UUID | None, Header(alias="X-Request-ID")] = None,
) -> ChatAPIResponse:
    active_request_id = request_id or uuid4()
    response.headers["X-Request-ID"] = str(active_request_id)

    is_new_conversation = payload.session_id is None
    session_id = payload.session_id or uuid4()
    conversation = conversations.get(session_id)
    if conversation is None:
        if not is_new_conversation:
            raise HTTPException(
                status_code=404,
                detail="Unknown chat session. Start a new chat.",
            )
        conversation = Conversation()

    async with conversation.lock:
        try:
            is_terms_acceptance = (
                not conversation.messages
                and payload.message.strip().casefold() in {"agree", "i agree"}
            )
            if is_terms_acceptance:
                reply = "Thanks for agreeing. What can I help you with about Lala Bank?"
            else:
                classification = await classify_intent(
                    payload.message,
                    conversation.messages,
                )
                route = route_intent(classification.model_dump())

                if route.status == "non_banking":
                    reply = (
                        "I'm here to help with Lala Bank banking questions. "
                        "What would you like to know?"
                    )
                elif route.status != "routed":
                    reply = (
                        "I couldn't match that question to a verified Lala Bank "
                        "document. Could you rephrase it or ask about accounts, "
                        "cards, payments, fees, or security?"
                    )
                else:
                    context = load_knowledge_context(route.documents)
                    messages: list[ChatMessage] = [
                        {"role": "system", "content": load_system_prompt()},
                        {
                            "role": "system",
                            "content": build_knowledge_message(route, context),
                        },
                        *conversation.messages,
                        {"role": "user", "content": payload.message},
                    ]
                    reply = await generate_reply(messages)
        except LLMAuthenticationError as exc:
            logger.error("Groq rejected the API key request_id=%s", active_request_id)
            raise HTTPException(
                status_code=503,
                detail=(
                    "Groq rejected the API key. Replace GROQ_API_KEY with a valid "
                    "key and restart V2."
                ),
            ) from exc
        except LLMConfigurationError as exc:
            logger.error(
                "Chat service is not configured request_id=%s", active_request_id
            )
            raise HTTPException(
                status_code=503,
                detail=(
                    "GROQ_API_KEY is missing. Set it in the V2 environment and "
                    "restart the service."
                ),
            ) from exc
        except LLMProviderError as exc:
            logger.exception("Groq request failed request_id=%s", active_request_id)
            raise HTTPException(
                status_code=502,
                detail="The chat provider is temporarily unavailable.",
            ) from exc

        conversation.messages.extend(
            [
                {"role": "user", "content": payload.message},
                {"role": "assistant", "content": reply},
            ]
        )
        if len(conversation.messages) > MAX_HISTORY_MESSAGES:
            del conversation.messages[:-MAX_HISTORY_MESSAGES]

        if is_new_conversation:
            conversations[session_id] = conversation

    return ChatAPIResponse(
        request_id=active_request_id,
        session_id=session_id,
        reply=reply,
    )
