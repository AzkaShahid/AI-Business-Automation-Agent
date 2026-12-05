import pytest

from app import database
from app import agent

from app.schemas import (
    IncomingMessage,
    MessageAnalysis
)

from app.policies import plan_actions


def make_analysis(
    intent="sales_inquiry",
    priority="medium",
    confidence=0.95
):
    return MessageAnalysis(
        intent=intent,
        priority=priority,
        confidence=confidence,
        customer_name="Test Customer",
        requested_service="AI Automation",
        summary="Customer business inquiry",
        suggested_reply="Thank you for contacting us."
    )


@pytest.mark.parametrize(
    "intent,expected_action",
    [
        ("sales_inquiry", "create_lead"),
        ("pricing_inquiry", "create_lead"),
        ("meeting_request", "check_calendar"),
        ("customer_support", "draft_reply"),
        ("complaint", "escalate"),
        ("follow_up", "schedule_follow_up"),
        ("spam", "ignore"),
        ("general", "draft_reply")
    ]
)
def test_intent_actions(intent, expected_action):

    actions = plan_actions(
        make_analysis(intent=intent)
    )

    assert expected_action in [
        action.action_type
        for action in actions
    ]


def test_low_confidence_escalation():

    actions = plan_actions(
        make_analysis(confidence=0.30)
    )

    assert len(actions) == 1
    assert actions[0].action_type == "escalate"
    assert actions[0].requires_approval is True


def test_reply_requires_approval():

    actions = plan_actions(make_analysis())

    reply = next(
        action for action in actions
        if action.action_type == "draft_reply"
    )

    assert reply.requires_approval is True


def test_high_priority_escalation():

    actions = plan_actions(
        make_analysis(priority="high")
    )

    assert "escalate" in [
        action.action_type
        for action in actions
    ]


def test_spam_has_no_other_actions():

    actions = plan_actions(
        make_analysis(intent="spam")
    )

    assert len(actions) == 1
    assert actions[0].action_type == "ignore"


@pytest.fixture
def setup_database(tmp_path, monkeypatch):

    monkeypatch.setattr(
        database,
        "DATABASE_PATH",
        str(tmp_path / "test.db")
    )

    database.initialize_database()

    monkeypatch.setattr(
        agent,
        "analyze_message",
        lambda message: make_analysis()
    )


def test_agent_creates_lead(setup_database):

    message = IncomingMessage(
        channel="gmail",
        sender="test@example.com",
        content="I need AI automation."
    )

    result = agent.process_message(message)

    assert result.lead_id is not None
    assert len(database.get_leads()) == 1
    assert result.status == "pending_approval"


def test_duplicate_message(setup_database):

    message = IncomingMessage(
        message_id="TEST-001",
        channel="gmail",
        sender="test@example.com",
        content="I need AI automation."
    )

    agent.process_message(message)
    result = agent.process_message(message)

    assert result.status == "already_processed"
    assert len(database.get_leads()) == 1
    assert len(database.get_communications()) == 1


def test_existing_customer_upsert(setup_database):

    for i in range(2):

        agent.process_message(
            IncomingMessage(
                message_id=f"TEST-{i}",
                channel="gmail",
                sender="test@example.com",
                content="Business inquiry."
            )
        )

    assert len(database.get_leads()) == 1
    assert len(database.get_communications()) == 2