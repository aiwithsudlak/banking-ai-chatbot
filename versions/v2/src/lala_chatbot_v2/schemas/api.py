from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class ChatAPIRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    message: Annotated[str, Field(min_length=1, max_length=4000)]
    session_id: UUID | None = None


class ChatAPIResponse(BaseModel):
    request_id: UUID
    session_id: UUID
    reply: str
    options: list[str] = Field(default_factory=list)
