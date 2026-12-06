import sqlite3

from contextlib import contextmanager
from unittest.mock import patch

import pytest

from app import approvals

from app.integrations.whatsapp import (
    parse_whatsapp_messages
)


@pytest.fixture
def approval_db(tmp_path, monkeypatch):

    path = tmp_path / "approvals.db"

    @contextmanager
    def connection():

        conn = sqlite3.connect(path)
        conn.row_factory = sqlite3.Row

        try:
            yield conn
            conn.commit()

        except Exception:
            conn.rollback()
            raise

        finally:
            conn.close()

    monkeypatch.setattr(
        approvals,
        "get_connection",
        connection
    )

    approvals.initialize_approvals()


def make_approval():

    return approvals.create_approval(
        source_key="TEST-001:reply",
        action_type="send_whatsapp",
        payload={
            "recipient": "+923000000000",
            "text": "Thank you for your inquiry."
        }
    )


def test_duplicate_approval(approval_db):

    first = make_approval()
    second = make_approval()

    assert first["id"] == second["id"]

    assert len(approvals.get_approvals()) == 1


def test_rejected_action_not_executed(approval_db):

    approval = make_approval()

    with patch(
        "app.approvals.send_whatsapp_message"
    ) as send:

        result = approvals.resolve_approval(
            approval["id"],
            False
        )

        assert result["status"] == "rejected"

        send.assert_not_called()


def test_approved_action_executes_once(approval_db):

    approval = make_approval()

    with patch(
        "app.approvals.send_whatsapp_message",
        return_value={"status": "sent"}
    ) as send:

        first = approvals.resolve_approval(
            approval["id"],
            True
        )

        second = approvals.resolve_approval(
            approval["id"],
            True
        )

        assert first["status"] == "completed"

        assert second["status"] == "completed"

        send.assert_called_once()


def test_uncertain_action_requires_review(approval_db):

    approval = make_approval()

    with patch(
        "app.approvals.send_whatsapp_message",
        side_effect=TimeoutError
    ) as send:

        result = approvals.resolve_approval(
            approval["id"],
            True
        )

        assert result["status"] == "needs_review"

        approvals.resolve_approval(
            approval["id"],
            True
        )

        send.assert_called_once()


def test_whatsapp_message_parsing():

    payload = {
        "entry": [{
            "changes": [{
                "value": {
                    "messages": [{
                        "id": "wamid.test123",
                        "from": "923000000000",
                        "type": "text",
                        "text": {
                            "body": "I need AI automation."
                        }
                    }]
                }
            }]
        }]
    }

    messages = parse_whatsapp_messages(payload)

    assert len(messages) == 1

    assert messages[0].channel == "whatsapp"

    assert messages[0].message_id == (
        "whatsapp:wamid.test123"
    )