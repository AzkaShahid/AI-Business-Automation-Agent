import json
import httpx


BASE_URL = "http://127.0.0.1:8000"


messages = [
    {
        "message_id": "DEMO-001",
        "channel": "gmail",
        "sender": "sarah@example.com",
        "subject": "Website development inquiry",
        "content": (
            "Hi, I am Sarah from Bright Solutions. "
            "We need an ecommerce website with "
            "payment integration. Our budget is "
            "$2500. Can you share your proposal?"
        )
    },
    {
        "message_id": "DEMO-002",
        "channel": "whatsapp",
        "sender": "+15550100101",
        "content": (
            "Hello, this is Ahmed. I would like "
            "to schedule a meeting on Monday "
            "at 3 PM to discuss AI automation "
            "for my business."
        )
    },
    {
        "message_id": "DEMO-003",
        "channel": "gmail",
        "sender": "customer@example.com",
        "subject": "Urgent complaint",
        "content": (
            "Our business dashboard has been "
            "unavailable for two days. We are "
            "losing customers. Please resolve "
            "this immediately."
        )
    },
    {
        "message_id": "DEMO-004",
        "channel": "whatsapp",
        "sender": "+15550100102",
        "content": (
            "How much do you charge for an "
            "AI customer support chatbot?"
        )
    },
    {
        "message_id": "DEMO-005",
        "channel": "gmail",
        "sender": "promo@example.com",
        "subject": "Congratulations!",
        "content": (
            "You have won a million dollars. "
            "Send your bank details to claim "
            "your prize immediately."
        )
    }
]


with httpx.Client(timeout=210) as client:

    for message in messages:

        print(
            f"\nProcessing {message['message_id']}..."
        )

        response = client.post(
            f"{BASE_URL}/api/messages",
            json=message
        )

        if response.status_code != 200:
            print(response.status_code, response.text)
            continue

        result = response.json()

        print(json.dumps(result, indent=2))

    print("\n=== CRM LEADS ===")

    response = client.get(
        f"{BASE_URL}/api/crm/leads"
    )

    print(json.dumps(response.json(), indent=2))

    print("\n=== IDEMPOTENCY CHECK ===")

    response = client.post(
        f"{BASE_URL}/api/messages",
        json=messages[0]
    )

    print("Status:", response.json().get("status"))