from app.agent import process_message

from app.approvals import create_approval

from app.meeting_workflow import prepare_meeting

from app.integrations.email_workflow import process_inbox

from app.followups import get_due_followups


def process_whatsapp(message):

    result = process_message(message)

    output = result.model_dump()

    reply = result.analysis.suggested_reply

    should_reply = any(
        action.action_type == "draft_reply"
        for action in result.actions
    )

    if not should_reply:
        return output

    if (
        result.analysis.intent == "meeting_request"
        and result.status != "already_processed"
        and any(
            action.action_type == "check_calendar"
            for action in result.actions
        )
    ):

        meeting = prepare_meeting(
            message,
            result.analysis
        )

        output["meeting"] = meeting

        reply = meeting["reply"]

    if reply.strip():

        approval = create_approval(
            source_key=f"{message.message_id}:reply",
            action_type="send_whatsapp",
            payload={
                "recipient": message.sender,
                "text": reply
            }
        )

        output["reply_approval_id"] = approval["id"]

    return output


def run_business_automation():

    gmail = process_inbox(limit=5)

    followups = get_due_followups(days=3)

    return {
        "status": "completed",
        "gmail": gmail,
        "followups_due": len(followups),
        "followups": followups
    }