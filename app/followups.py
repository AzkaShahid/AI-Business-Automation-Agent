from app.database import get_connection


def get_due_followups(days=3):

    with get_connection() as conn:

        rows = conn.execute("""
            SELECT
                l.id,
                l.customer_name,
                l.email,
                l.phone,
                l.requested_service,
                l.status,
                MAX(c.created_at) AS last_contact

            FROM leads l

            JOIN communications c
                ON l.contact_key =
                   c.channel || ':' ||
                   LOWER(TRIM(c.sender))

            WHERE l.status = 'new'

            GROUP BY l.id

            HAVING MAX(c.created_at)
                <= datetime('now', ?)

        """, (f"-{days} days",)).fetchall()

    results = []

    for row in rows:

        lead = dict(row)

        name = lead["customer_name"] or "there"

        service = (
            lead["requested_service"]
            or "your business requirements"
        )

        results.append({
            **lead,
            "status": "follow_up_suggested",
            "suggested_reply": (
                f"Hi {name}, I wanted to follow up "
                f"regarding {service}. Please let us "
                f"know if you have any questions or "
                f"would like to discuss the next steps."
            )
        })

    return results