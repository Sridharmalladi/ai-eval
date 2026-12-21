from typing import Protocol

from pydantic import BaseModel, Field


class ToolCall(BaseModel):
    id: str
    name: str
    arguments: dict


class AgentDecision(BaseModel):
    message: str = ""
    tool_calls: list[ToolCall] = Field(default_factory=list)
    completed: bool = False
    metadata: dict = Field(default_factory=dict)


class AgentContext(BaseModel):
    messages: list[dict]
    tools: list[dict]


class AgentAdapter(Protocol):
    async def next_action(self, context: AgentContext) -> AgentDecision: ...
