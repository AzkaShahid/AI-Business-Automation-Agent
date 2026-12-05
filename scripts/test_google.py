from datetime import datetime, timedelta, timezone

from app.integrations.google_auth import (
    get_gmail_service
)

from app.integrations.calendar import (
    check_availability
)


gmail = get_gmail_service()

profile = gmail.users().getProfile(
    userId="me"
).execute()

print("\n=== GMAIL CONNECTION ===")

print("Connected account:", profile["emailAddress"])

start = datetime.now(timezone.utc) + timedelta(days=1)

end = start + timedelta(minutes=30)

availability = check_availability(
    start.isoformat(),
    end.isoformat()
)

print("\n=== CALENDAR CONNECTION ===")

print(availability)