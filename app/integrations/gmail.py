import base64

from email.message import EmailMessage
from email.utils import parseaddr

from app.schemas import IncomingMessage

from app.integrations.google_auth import (
    get_gmail_service
)


def decode_body(data):

    if not data:
        return ""

    data += "=" * (-len(data) % 4)

    return base64.urlsafe_b64decode(
        data
    ).decode("utf-8", errors="replace")


def extract_body(payload):

    if payload.get("filename"):
        return ""

    if payload.get("mimeType") == "text/plain":

        return decode_body(
            payload.get("body", {}).get("data", "")
        )

    for part in payload.get("parts", []):

        body = extract_body(part)

        if body:
            return body

    return ""


def fetch_emails(
    query="in:inbox subject:AI-BUSINESS-TEST",
    limit=5
):

    service = get_gmail_service()

    response = service.users().messages().list(
        userId="me",
        q=query,
        maxResults=limit
    ).execute()

    emails = []

    for item in response.get("messages", []):

        raw = service.users().messages().get(
            userId="me",
            id=item["id"],
            format="full"
        ).execute()

        payload = raw["payload"]

        headers = {
            header["name"].lower(): header["value"]
            for header in payload.get("headers", [])
        }

        sender_name, sender_email = parseaddr(
            headers.get("from", "")
        )

        body = extract_body(payload)

        if not body.strip() or not sender_email:
            continue

        emails.append({
            "message_id": raw["id"],
            "thread_id": raw["threadId"],
            "sender": sender_email,
            "sender_name": sender_name,
            "subject": headers.get("subject", ""),
            "content": body[:20000],
            "internet_message_id": headers.get(
                "message-id", ""
            ),
            "references": headers.get("references", "")
        })

    return emails


def to_incoming_message(email):

    return IncomingMessage(
        message_id=f"gmail:{email['message_id']}",
        channel="gmail",
        sender=email["sender"],
        subject=email["subject"],
        content=email["content"]
    )


def create_reply_draft(email, reply):

    service = get_gmail_service()

    message = EmailMessage()

    message["To"] = email["sender"]

    subject = email["subject"]

    if not subject.lower().startswith("re:"):
        subject = f"Re: {subject}"

    message["Subject"] = subject

    original_id = email.get("internet_message_id")

    if original_id:

        message["In-Reply-To"] = original_id

        message["References"] = (
            f"{email.get('references', '')} "
            f"{original_id}"
        ).strip()

    message.set_content(reply)

    encoded = base64.urlsafe_b64encode(
        message.as_bytes()
    ).decode("utf-8")

    draft = service.users().drafts().create(
        userId="me",
        body={
            "message": {
                "raw": encoded,
                "threadId": email["thread_id"]
            }
        }
    ).execute()

    return {
        "draft_id": draft["id"],
        "status": "draft_created"
    }