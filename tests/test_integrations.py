from unittest.mock import patch

from app.integrations.calendar import create_meeting

from app.integrations.gmail import to_incoming_message


def test_gmail_message_identity():

    email = {
        "message_id": "12345",
        "sender": "customer@example.com",
        "subject": "Business inquiry",
        "content": "I need AI automation."
    }

    first = to_incoming_message(email)
    second = to_incoming_message(email)

    assert first.message_id == second.message_id
    assert first.channel == "gmail"


def test_meeting_requires_approval():

    with patch(
        "app.integrations.calendar.get_calendar_service"
    ) as service:

        result = create_meeting(
            title="Test meeting",
            start="2026-12-10T15:00:00+05:00",
            end="2026-12-10T15:30:00+05:00",
            attendee_email="test@example.com",
            approved=False
        )

        assert result["status"] == "pending_approval"

        service.assert_not_called()


def test_busy_calendar_prevents_booking():

    with patch(
        "app.integrations.calendar.check_availability",
        return_value={
            "available": False,
            "conflicts": [{"start": "busy"}]
        }
    ):

        with patch(
            "app.integrations.calendar.get_calendar_service"
        ) as service:

            result = create_meeting(
                title="Test meeting",
                start="2026-12-10T15:00:00+05:00",
                end="2026-12-10T15:30:00+05:00",
                attendee_email="test@example.com",
                approved=True
            )

            assert result["status"] == "conflict"

            service.assert_not_called()