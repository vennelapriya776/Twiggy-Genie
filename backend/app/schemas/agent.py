from typing import Literal

from pydantic import BaseModel, Field


class AgentChatTurn(BaseModel):
    role: Literal["user", "model"]
    content: str = Field(min_length=1, max_length=4000)


class AgentChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)
    history: list[AgentChatTurn] = Field(
        default_factory=list,
        max_length=12,
    )


class AgentToolActivity(BaseModel):
    name: str
    arguments: dict
    status: str
    error: str | None = None


class AgentChatResponse(BaseModel):
    reply: str
    tool_calls: list[AgentToolActivity]
    pending_confirmation_id: str | None = None