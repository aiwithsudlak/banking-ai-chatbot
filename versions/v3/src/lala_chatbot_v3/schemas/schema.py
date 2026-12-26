from typing import Annotated, Literal
from uuid import UUID, uuid4

from langchain_core.messages import BaseMessage
from langgraph.graph.message import add_messages
from pydantic import BaseModel, ConfigDict, Field


class ChatRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    message: Annotated[str, Field(min_length=1, max_length=4000)]
    session_id: UUID | None = None
    action_id: UUID | None = None
    confirm_action: bool | None = None


class DemoSessionRequest(BaseModel):
    profile: Literal["alex", "sam"] = "alex"


class DemoSessionResponse(BaseModel):
    session_id: UUID
    display_name: str
    masked_account: str
    profile: str
    notice: str


class Citation(BaseModel):
    source: str
    section: str | None = None
    score: float | None = None


class PendingAction(BaseModel):
    action_id: UUID
    action_type: Literal["card_block", "dispute"]
    summary: str
    status: Literal["pending", "confirmed", "cancelled"]


class HandoffSummary(BaseModel):
    reason: str
    summary: str
    status: Literal["prepared"] = "prepared"


class ChatState(BaseModel):
    message: str = ""
    session_id: UUID | None = None
    messages: Annotated[list[BaseMessage], add_messages] = Field(default_factory=list)
    reply: str = ""
    citations: list[Citation] = Field(default_factory=list)


class ChatResponse(BaseModel):
    model_config = ConfigDict(extra="ignore")

    request_id: UUID = Field(default_factory=uuid4)
    session_id: UUID
    reply: str
    options: list[str] = Field(default_factory=list)
    citations: list[Citation] = Field(default_factory=list)
    pending_action: PendingAction | None = None
    handoff: HandoffSummary | None = None
    demo_notice: str = "Synthetic demo identity, data, and actions; not a real bank."
