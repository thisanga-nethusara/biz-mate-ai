"""Pydantic schemas for the controlled BizMate AI Assistant (Business Brain)."""

from datetime import date
from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator

ApprovedToolName = Literal[
    "get_total_sales",
    "get_total_expenses",
    "get_operating_result",
    "get_recent_transactions",
    "get_expense_breakdown",
]


class AssistantChatTurn(BaseModel):
    """Prior message in the current chat session."""

    role: Literal["user", "assistant"]
    content: str = Field(..., min_length=1, max_length=2000)


class AssistantChatRequest(BaseModel):
    """User question sent to the Business Brain assistant."""

    question: str = Field(..., min_length=2, max_length=1000)
    history: list[AssistantChatTurn] = Field(default_factory=list, max_length=10)

    @field_validator("question")
    @classmethod
    def clean_question(cls, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 2:
            raise ValueError("Please enter a question.")
        return cleaned


class AssistantToolCall(BaseModel):
    """Single approved backend calculation tool call selected by Gemini."""

    tool_name: ApprovedToolName
    start_date: date | None = None
    end_date: date | None = None
    limit: int | None = Field(default=5, ge=1, le=20)


class AssistantToolPlan(BaseModel):
    """Structured tool-selection plan returned by Gemini."""

    tools: list[AssistantToolCall] = Field(default_factory=list, max_length=5)
    include_insights: bool = True


class AssistantSynthesizedReply(BaseModel):
    """Structured natural-language explanation generated strictly from tool outputs."""

    answer: str = Field(..., min_length=1, max_length=4000)


class AssistantToolResult(BaseModel):
    """Verified tool execution record returned for transparency."""

    tool_name: ApprovedToolName
    parameters: dict[str, Any]
    result: dict[str, Any]


class AssistantChatResponse(BaseModel):
    """Final verified assistant answer with tool provenance and insights."""

    answer: str
    tools_used: list[AssistantToolResult]
    insights: list[str]
    insufficient_data: bool = False
