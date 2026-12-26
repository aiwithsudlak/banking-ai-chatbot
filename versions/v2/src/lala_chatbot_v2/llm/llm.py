from __future__ import annotations

import os
from functools import lru_cache
from typing import TYPE_CHECKING, Literal, TypedDict

if TYPE_CHECKING:
    from langchain_openai import ChatOpenAI


class ChatMessage(TypedDict):
    role: Literal["system", "user", "assistant"]
    content: str


class LLMConfigurationError(RuntimeError):
    pass


class LLMAuthenticationError(LLMConfigurationError):
    pass


class LLMProviderError(RuntimeError):
    pass


@lru_cache(maxsize=1)
def create_llm() -> ChatOpenAI:
    from dotenv import load_dotenv
    from langchain_openai import ChatOpenAI
    from pydantic import SecretStr

    load_dotenv()
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        raise LLMConfigurationError("GROQ_API_KEY is not configured.")

    return ChatOpenAI(
        model=os.getenv("GROQ_MODEL", "openai/gpt-oss-120b"),
        base_url="https://api.groq.com/openai/v1",
        api_key=SecretStr(api_key),
        use_responses_api=False,
    )


async def generate_reply(messages: list[ChatMessage]) -> str:
    from openai import APIError, AuthenticationError

    try:
        result = await create_llm().ainvoke(messages)
    except AuthenticationError as exc:
        raise LLMAuthenticationError("Groq rejected the configured API key.") from exc
    except APIError as exc:
        raise LLMProviderError("The Groq request failed.") from exc

    if not isinstance(result.content, str) or not result.content.strip():
        raise LLMProviderError("Groq returned an empty or non-text response.")

    return result.content.strip()
