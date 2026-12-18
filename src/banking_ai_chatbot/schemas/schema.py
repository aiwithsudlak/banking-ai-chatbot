from typing import Annotated, Optional
from uuid import UUID, uuid4
from pydantic import BaseModel, Field
from langchain_core.messages import BaseMessage
from langgraph.graph.message import add_messages


class ChatRequest(BaseModel):
    message: str
    session_id: Optional[UUID] = None


class ChatState(BaseModel):
    # Holds incoming fields + full message history
    message: str = ""
    session_id: Optional[UUID] = None
    messages: Annotated[list[BaseMessage], add_messages] = []
    reply: str = ""


class ChatResponse(BaseModel):
    request_id: UUID = Field(default_factory=uuid4)
    session_id: UUID
    reply: str
