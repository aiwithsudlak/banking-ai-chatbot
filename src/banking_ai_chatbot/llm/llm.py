import os
from functools import lru_cache
from langchain_openai import ChatOpenAI
from pydantic import SecretStr
from dotenv import load_dotenv

load_dotenv()


api_key_str = os.getenv("GROQ_API_KEY")  # or your env variable name
api_key = SecretStr(api_key_str) if api_key_str else None


@lru_cache(maxsize=1)
def create_llm() -> ChatOpenAI:
    return ChatOpenAI(
        model="openai/gpt-oss-120b",
        base_url="https://api.groq.com/openai/v1",
        api_key=api_key,
        use_responses_api=False,
    )
