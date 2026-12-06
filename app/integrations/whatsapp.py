import os
import hmac
import hashlib

import httpx

from dotenv import load_dotenv

from app.schemas import IncomingMessage


load_dotenv()


def verify_signature(body, signature):

    secret = os.environ["WHATSAPP_APP_SECRET"]

    expected = "sha256=" + hmac.new(
        secret.encode(),
        body,
        hashlib.sha256
    ).hexdigest()

    return hmac.compare_digest(
        expected,
        signature or ""
    )


def send_whatsapp_message(recipient, text):

    token = os.environ["WHATSAPP_ACCESS_TOKEN"]
    phone_id = os.environ["WHATSAPP_PHONE_NUMBER_ID"]
    version = os.environ["WHATSAPP_GRAPH_VERSION"]

    recipient = recipient.lstrip("+")

    allowed_recipient = os.environ[
        "WHATSAPP_TEST_RECIPIENT"
    ].lstrip("+")

    if recipient != allowed_recipient:
        raise ValueError("Recipient is not authorized for testing.")

    url = (
        f"https://graph.facebook.com/"
        f"{version}/{phone_id}/messages"
    )

    response = httpx.post(
        url,
        headers={
            "Authorization": f"Bearer {token}"
        },
        json={
            "messaging_product": "whatsapp",
            "to": recipient,
            "type": "text",
            "text": {
                "body": text
            }
        },
        timeout=30
    )

    response.raise_for_status()

    data = response.json()

    return {
        "status": "sent",
        "message_id": data["messages"][0]["id"]
    }


def parse_whatsapp_messages(payload):

    messages = []

    for entry in payload.get("entry", []):

        for change in entry.get("changes", []):

            value = change.get("value", {})

            for message in value.get("messages", []):

                if message.get("type") != "text":
                    continue

                content = message.get(
                    "text", {}
                ).get("body", "")

                if not content.strip():
                    continue

                messages.append(
                    IncomingMessage(
                        message_id=(
                            f"whatsapp:{message['id']}"
                        ),
                        channel="whatsapp",
                        sender=f"+{message['from']}",
                        content=content[:20000]
                    )
                )

    return messages