from contextlib import asynccontextmanager

import httpx

from fastapi import FastAPI, HTTPException
from pydantic import ValidationError

from app.schemas import (
    IncomingMessage,
    AgentResult
)

from app.agent import process_message

from pydantic import BaseModel

from app.integrations.email_workflow import process_inbox

from app.integrations.calendar import (
    check_availability,
    create_meeting
)
from app.database import (
    initialize_database,
    get_leads,
    get_communications
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    initialize_database()
    yield


app = FastAPI(
    title="AI Business Automation Agent",
    version="1.0.0",
    lifespan=lifespan
)


@app.get("/health")
def health():
    return {
        "status": "healthy",
        "service": "business-automation-agent"
    }


@app.post(
    "/api/messages",
    response_model=AgentResult
)
def receive_message(message: IncomingMessage):

    try:
        return process_message(message)

    except httpx.TimeoutException:
        raise HTTPException(
            status_code=504,
            detail="Local AI model timed out."
        )

    except (
        httpx.HTTPError,
        ValidationError,
        KeyError,
        ValueError
    ):
        raise HTTPException(
            status_code=502,
            detail="AI analysis failed."
        )


@app.get("/api/crm/leads")
def list_leads():
    return get_leads()


@app.get("/api/communications")
def list_communications():
    return get_communications()

class CalendarRequest(BaseModel):

    start: str
    end: str


class MeetingRequest(CalendarRequest):

    title: str
    attendee_email: str
    approved: bool = False


@app.post("/api/gmail/process")
def process_gmail(limit: int = 5):

    if not 1 <= limit <= 10:
        raise HTTPException(
            status_code=400,
            detail="Limit must be between 1 and 10."
        )

    return process_inbox(limit)


@app.post("/api/calendar/availability")
def calendar_availability(request: CalendarRequest):

    try:

        return check_availability(
            request.start,
            request.end
        )

    except ValueError as exc:

        raise HTTPException(
            status_code=400,
            detail=str(exc)
        )


@app.post("/api/calendar/book")
def book_meeting(request: MeetingRequest):

    try:

        return create_meeting(
            title=request.title,
            start=request.start,
            end=request.end,
            attendee_email=request.attendee_email,
            approved=request.approved
        )

    except ValueError as exc:

        raise HTTPException(
            status_code=400,
            detail=str(exc)
        )