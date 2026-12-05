from app.schemas import (
    IncomingMessage,
    AgentResult
)
from app.validators import validate_analysis
from app.llm import analyze_message
from app.policies import plan_actions

from app.database import (
    get_connection,
    upsert_lead
)


def process_message(
    message: IncomingMessage
) -> AgentResult:

    # Check whether the message was already processed.
    with get_connection() as conn:

        existing = conn.execute("""
            SELECT result_json
            FROM communications
            WHERE message_id = ?
        """, (message.message_id,)).fetchone()

        if existing:
            result = AgentResult.model_validate_json(
                existing["result_json"]
            )

            result.status = "already_processed"
            return result

    # Understand the incoming communication.
    analysis = analyze_message(message)

    analysis = validate_analysis(
    message,
    analysis
)

    if analysis.intent == "complaint":
        analysis.priority = "high"

    # Determine permitted business actions.
    actions = plan_actions(analysis)

    lead_id = None

    with get_connection() as conn:

        conn.execute("BEGIN IMMEDIATE")

        # Recheck inside the transaction to prevent
        # concurrent duplicate processing.
        existing = conn.execute("""
            SELECT result_json
            FROM communications
            WHERE message_id = ?
        """, (message.message_id,)).fetchone()

        if existing:
            result = AgentResult.model_validate_json(
                existing["result_json"]
            )

            result.status = "already_processed"
            return result

        for action in actions:

            if action.action_type == "create_lead":

                lead_id = upsert_lead(
                    conn,
                    message,
                    analysis
                )

                action.status = "completed"

            elif action.action_type == "ignore":
                action.status = "completed"

        needs_approval = any(
            action.requires_approval
            for action in actions
        )

        result = AgentResult(
            message_id=message.message_id,
            analysis=analysis,
            actions=actions,
            lead_id=lead_id,
            status=(
                "pending_approval"
                if needs_approval
                else "processed"
            )
        )

        conn.execute("""
            INSERT INTO communications (
                message_id,
                channel,
                sender,
                content,
                intent,
                priority,
                result_json
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            message.message_id,
            message.channel,
            message.sender,
            message.content,
            analysis.intent,
            analysis.priority,
            result.model_dump_json()
        ))

    return result