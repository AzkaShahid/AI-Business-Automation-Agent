import json
from uuid import uuid4

from app.database import get_connection

from app.integrations.whatsapp import (
    send_whatsapp_message
)

from app.integrations.calendar import (
    create_meeting
)


def initialize_approvals():

    with get_connection() as conn:

        conn.execute("""
            CREATE TABLE IF NOT EXISTS approvals (
                id TEXT PRIMARY KEY,
                source_key TEXT UNIQUE NOT NULL,
                action_type TEXT NOT NULL,
                payload TEXT NOT NULL,
                status TEXT DEFAULT 'pending',
                result TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)


def create_approval(source_key, action_type, payload):

    approval_id = str(uuid4())

    with get_connection() as conn:

        conn.execute("""
            INSERT OR IGNORE INTO approvals
            (id, source_key, action_type, payload)
            VALUES (?, ?, ?, ?)
        """, (
            approval_id,
            source_key,
            action_type,
            json.dumps(payload)
        ))

        row = conn.execute("""
            SELECT * FROM approvals
            WHERE source_key = ?
        """, (source_key,)).fetchone()

        return dict(row)


def get_approvals(status=None):

    with get_connection() as conn:

        if status:

            rows = conn.execute("""
                SELECT * FROM approvals
                WHERE status = ?
                ORDER BY created_at DESC
            """, (status,)).fetchall()

        else:

            rows = conn.execute("""
                SELECT * FROM approvals
                ORDER BY created_at DESC
            """).fetchall()

    return [
        {
            **dict(row),
            "payload": json.loads(row["payload"]),
            "result": (
                json.loads(row["result"])
                if row["result"] else None
            )
        }
        for row in rows
    ]


def resolve_approval(approval_id, approved):

    with get_connection() as conn:

        conn.execute("BEGIN IMMEDIATE")

        row = conn.execute("""
            SELECT * FROM approvals
            WHERE id = ?
        """, (approval_id,)).fetchone()

        if not row:
            raise ValueError("Approval not found.")

        if row["status"] != "pending":
            return {
                "status": row["status"]
            }

        if not approved:

            conn.execute("""
                UPDATE approvals
                SET status = 'rejected'
                WHERE id = ?
            """, (approval_id,))

            return {"status": "rejected"}

        conn.execute("""
            UPDATE approvals
            SET status = 'executing'
            WHERE id = ?
        """, (approval_id,))

    payload = json.loads(row["payload"])

    try:

        if row["action_type"] == "send_whatsapp":

            result = send_whatsapp_message(
                payload["recipient"],
                payload["text"]
            )

        elif row["action_type"] == "book_meeting":

            result = create_meeting(
                **payload,
                approved=True
            )

        else:
            raise ValueError("Unsupported action.")

        status = (
            "completed"
            if result["status"] in ["sent", "booked", "simulated"]
            else "blocked"
        )

    except Exception as exc:

        status = "needs_review"

        result = {
            "status": status,
            "error_type": type(exc).__name__
        }

    with get_connection() as conn:

        conn.execute("""
            UPDATE approvals
            SET status = ?, result = ?
            WHERE id = ?
        """, (
            status,
            json.dumps(result),
            approval_id
        ))

    return {
        "approval_id": approval_id,
        "status": status,
        "result": result
    }