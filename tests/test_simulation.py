from app.integrations.whatsapp import (
    send_whatsapp_message,
)


def test_whatsapp_simulation(monkeypatch):
    monkeypatch.setenv(
        "WHATSAPP_MODE", "simulation"
    )

    result = send_whatsapp_message(
        "+923000000000",
        "Test reply",
    )

    assert result["status"] == "simulated"
    assert result["mode"] == "simulation"
    assert result["delivery_confirmed"] is False
    assert result["message_id"].startswith("SIM-")


def test_simulation_without_meta_credentials(
    monkeypatch,
):
    monkeypatch.setenv(
        "WHATSAPP_MODE", "simulation"
    )

    monkeypatch.delenv(
        "WHATSAPP_ACCESS_TOKEN",
        raising=False,
    )

    result = send_whatsapp_message(
        "+923000000000",
        "Hello",
    )

    assert result["status"] == "simulated"


def test_simulation_unique_message_ids(
    monkeypatch,
):
    monkeypatch.setenv(
        "WHATSAPP_MODE", "simulation"
    )

    first = send_whatsapp_message(
        "+923000000000", "Hello"
    )

    second = send_whatsapp_message(
        "+923000000000", "Hello"
    )

    assert (
        first["message_id"] != second["message_id"]
    )