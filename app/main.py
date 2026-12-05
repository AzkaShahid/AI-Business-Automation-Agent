from contextlib import asynccontextmanager

import httpx

from fastapi import FastAPI, HTTPException
from pydantic import ValidationError

from app.schemas import (
    IncomingMessage,
    AgentResult
)

from app.agent import process_message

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