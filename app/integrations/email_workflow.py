from app.agent import process_message

from app.integrations.gmail import (
    fetch_emails,
    to_incoming_message,
    create_reply_draft
)


def process_inbox(limit=5):

    emails = fetch_emails(limit=limit)

    results = []

    for email in emails:

        message = to_incoming_message(email)

        result = process_message(message)

        output = {
            "sender": email["sender"],
            "subject": email["subject"],
            "intent": result.analysis.intent,
            "priority": result.analysis.priority,
            "lead_id": result.lead_id,
            "status": result.status,
            "draft": None
        }

        should_draft = any(
            action.action_type == "draft_reply"
            for action in result.actions
        )

        if (
            result.status != "already_processed"
            and should_draft
            and result.analysis.suggested_reply.strip()
        ):

            output["draft"] = create_reply_draft(
                email,
                result.analysis.suggested_reply
            )

        results.append(output)

    return {
        "emails_found": len(emails),
        "results": results
    }