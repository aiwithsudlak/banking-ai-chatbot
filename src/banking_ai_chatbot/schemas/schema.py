from typing import Annotated
from uuid import UUID, uuid4

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    message: Annotated[str, Field(min_length=1, max_length=4000)]
    session_id: UUID | None = None


class ChatResponse(BaseModel):
    request_id: UUID = Field(default_factory=uuid4)
    session_id: UUID
    reply: str
    options: list[str] = Field(default_factory=list)
