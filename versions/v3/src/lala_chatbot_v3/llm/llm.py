import os
from functools import lru_cache

from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from pydantic import SecretStr

load_dotenv()


class LLMConfigurationError(RuntimeError):
    """Raised when the Groq client cannot be configured."""


@lru_cache(maxsize=1)
def create_llm() -> ChatOpenAI:
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        raise LLMConfigurationError(
            "GROQ_API_KEY is missing. Set it for V3 and restart the chat service."
        )

    return ChatOpenAI(
        model="openai/gpt-oss-120b",
        base_url="https://api.groq.com/openai/v1",
        api_key=SecretStr(api_key),
        use_responses_api=False,
    )
