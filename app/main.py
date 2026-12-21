from contextlib import asynccontextmanager

import httpx

from fastapi import FastAPI, HTTPException
from pydantic import ValidationError

from app.schemas import (
    IncomingMessage,
    AgentResult
)

import os

from fastapi import Request
from fastapi.responses import PlainTextResponse

from app.approvals import (
    initialize_approvals,
    get_approvals,
    resolve_approval
)

from app.integrations.whatsapp import (
    parse_whatsapp_messages,
    verify_signature
)

from app.automation import (
    process_whatsapp,
    run_business_automation
)

from app.followups import get_due_followups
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
from fastapi.middleware.cors import CORSMiddleware

@asynccontextmanager
async def lifespan(app: FastAPI):
    initialize_database()
    initialize_approvals()
    yield


app = FastAPI(
    title="AI Business Automation Agent",
    version="1.0.0",
    lifespan=lifespan
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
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
        
class ApprovalDecision(BaseModel):

    approved: bool


@app.get("/api/approvals")
def list_approvals(status: str = None):

    return get_approvals(status)


@app.post("/api/approvals/{approval_id}/resolve")
def decide_approval(
    approval_id: str,
    decision: ApprovalDecision
):

    try:

        return resolve_approval(
            approval_id,
            decision.approved
        )

    except ValueError as exc:

        raise HTTPException(
            status_code=400,
            detail=str(exc)
        )


@app.get("/api/followups")
def followups(days: int = 3):

    if not 1 <= days <= 90:

        raise HTTPException(
            status_code=400,
            detail="Days must be between 1 and 90."
        )

    return get_due_followups(days)


@app.post("/api/automation/run")
def automation_run():

    return run_business_automation()


@app.get("/api/whatsapp/webhook")
def verify_whatsapp_webhook(request: Request):

    params = request.query_params

    token = params.get("hub.verify_token")

    if (
        params.get("hub.mode") == "subscribe"
        and token == os.environ["WHATSAPP_VERIFY_TOKEN"]
    ):

        return PlainTextResponse(
            params.get("hub.challenge", "")
        )

    raise HTTPException(
        status_code=403,
        detail="Verification failed."
    )


@app.post("/api/whatsapp/webhook")
async def receive_whatsapp_webhook(request: Request):

    body = await request.body()

    signature = request.headers.get(
        "X-Hub-Signature-256"
    )

    if not verify_signature(body, signature):

        raise HTTPException(
            status_code=403,
            detail="Invalid signature."
        )

    payload = await request.json()

    messages = parse_whatsapp_messages(payload)

    from starlette.concurrency import run_in_threadpool

    results = []

    for message in messages:

        result = await run_in_threadpool(
            process_whatsapp,
            message
        )

        results.append(result)

    return {
        "processed": len(results),
        "results": results
    }


@app.post("/api/whatsapp/test")
def test_whatsapp_message(message: IncomingMessage):

    if message.channel != "whatsapp":

        raise HTTPException(
            status_code=400,
            detail="WhatsApp channel required."
        )

    return process_whatsapp(message)
@app.get("/api/integrations/status")
def integration_status():
    return {
        "gmail": {
            "mode": "live",
            "credentials_present": os.path.exists(
                "credentials.json"
            ),
            "token_present": os.path.exists("token.json"),
        },
        "calendar": {
            "mode": "live",
            "token_present": os.path.exists("token.json"),
        },
        "whatsapp": {
            "mode": os.getenv(
                "WHATSAPP_MODE", "simulation"
            ),
        },
        "n8n": {
            "mode": "local",
            "endpoint": "/api/automation/run",
        },
        "ai": {
            "provider": "Ollama",
            "model": os.getenv(
                "OLLAMA_MODEL", "qwen3:4b"
            ),
        },
    }