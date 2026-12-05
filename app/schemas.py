from typing import Literal
from uuid import uuid4
from pydantic import BaseModel, Field


class IncomingMessage(BaseModel):
    message_id: str = Field(
        default_factory=lambda: str(uuid4())
    )

    channel: Literal["gmail", "whatsapp", "web"]

    sender: str = Field(min_length=1)
    subject: str = ""
    content: str = Field(
        min_length=1,
        max_length=20000
    )


class MessageAnalysis(BaseModel):
    intent: Literal[
        "sales_inquiry",
        "meeting_request",
        "pricing_inquiry",
        "customer_support",
        "follow_up",
        "complaint",
        "spam",
        "general"
    ]

    priority: Literal["low", "medium", "high"]

    customer_name: str | None = None
    company: str | None = None
    email: str | None = None
    phone: str | None = None
    requested_service: str | None = None
    budget: str | None = None
    preferred_meeting_time: str | None = None

    summary: str
    suggested_reply: str

    confidence: float = Field(ge=0, le=1)


class BusinessAction(BaseModel):
    action_type: Literal[
        "create_lead",
        "draft_reply",
        "check_calendar",
        "schedule_follow_up",
        "escalate",
        "ignore"
    ]

    requires_approval: bool = False

    status: Literal[
        "planned",
        "completed",
        "pending_approval"
    ] = "planned"


class AgentResult(BaseModel):
    message_id: str
    analysis: MessageAnalysis
    actions: list[BusinessAction]
    lead_id: int | None = None
    status: str