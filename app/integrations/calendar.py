from datetime import datetime

from app.integrations.google_auth import (
    get_calendar_service
)


def validate_time_range(start, end):

    start_dt = datetime.fromisoformat(
        start.replace("Z", "+00:00")
    )

    end_dt = datetime.fromisoformat(
        end.replace("Z", "+00:00")
    )

    if (
        start_dt.utcoffset() is None
        or end_dt.utcoffset() is None
    ):
        raise ValueError(
            "Timezone is required."
        )

    if end_dt <= start_dt:
        raise ValueError(
            "End time must be after start time."
        )


def check_availability(start, end):

    validate_time_range(start, end)

    service = get_calendar_service()

    response = service.freebusy().query(
        body={
            "timeMin": start,
            "timeMax": end,
            "items": [
                {"id": "primary"}
            ]
        }
    ).execute()

    calendar = response["calendars"]["primary"]

    if calendar.get("errors"):
        raise RuntimeError(
            "Calendar availability could not be verified."
        )

    busy = calendar["busy"]

    return {
        "available": len(busy) == 0,
        "start": start,
        "end": end,
        "conflicts": busy
    }


def create_meeting(
    title,
    start,
    end,
    attendee_email,
    approved=False
):

    if not approved:
        return {
            "status": "pending_approval"
        }

    availability = check_availability(
        start,
        end
    )

    if not availability["available"]:

        return {
            "status": "conflict",
            "conflicts": availability["conflicts"]
        }

    service = get_calendar_service()

    event = service.events().insert(
        calendarId="primary",
        body={
            "summary": title,
            "start": {
                "dateTime": start
            },
            "end": {
                "dateTime": end
            },
            "attendees": [
                {"email": attendee_email}
            ]
        },
        sendUpdates="all"
    ).execute()

    return {
        "status": "booked",
        "event_id": event["id"],
        "event_link": event.get("htmlLink")
    }