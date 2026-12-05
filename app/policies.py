from app.schemas import (
    MessageAnalysis,
    BusinessAction
)


def plan_actions(
    analysis: MessageAnalysis
) -> list[BusinessAction]:

    intent = analysis.intent

    if analysis.confidence < 0.65:
        return [
            BusinessAction(
                action_type="escalate",
                requires_approval=True,
                status="pending_approval"
            )
        ]

    if intent == "spam":
        return [
            BusinessAction(
                action_type="ignore"
            )
        ]

    actions = []

    if intent in {
        "sales_inquiry",
        "pricing_inquiry",
        "meeting_request"
    }:
        actions.append(
            BusinessAction(
                action_type="create_lead"
            )
        )

    if intent == "meeting_request":
        actions.append(
            BusinessAction(
                action_type="check_calendar"
            )
        )

    if intent == "follow_up":
        actions.append(
            BusinessAction(
                action_type="schedule_follow_up",
                requires_approval=True,
                status="pending_approval"
            )
        )

    if (
        intent == "complaint"
        or analysis.priority == "high"
    ):
        actions.append(
            BusinessAction(
                action_type="escalate",
                requires_approval=True,
                status="pending_approval"
            )
        )

    actions.append(
        BusinessAction(
            action_type="draft_reply",
            requires_approval=True,
            status="pending_approval"
        )
    )

    return actions