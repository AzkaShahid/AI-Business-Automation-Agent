import time

from app.llm import analyze_message
from app.validators import validate_analysis
from app.schemas import IncomingMessage
from app.policies import plan_actions


cases = [
    (
        "SALES",
        "Hi, I am Sarah from Bright Solutions. "
        "We need an ecommerce website with payment "
        "integration. Our budget is $2500. "
        "Can you share your proposal?",
        "sales_inquiry",
        "create_lead"
    ),
    (
        "MEETING",
        "Hello, this is Ahmed. I would like to "
        "schedule a meeting on Monday at 3 PM "
        "to discuss AI automation.",
        "meeting_request",
        "check_calendar"
    ),
    (
        "COMPLAINT",
        "Our business dashboard has been unavailable "
        "for two days. We are losing customers. "
        "Please resolve this immediately.",
        "complaint",
        "escalate"
    ),
    (
        "PRICING",
        "How much do you charge for an AI "
        "customer support chatbot?",
        "pricing_inquiry",
        "create_lead"
    ),
    (
        "SPAM",
        "You have won a million dollars. Send "
        "your bank details to claim your prize.",
        "spam",
        "ignore"
    ),
    (
        "SUPPORT",
        "I am an existing customer. How can I "
        "reset my account settings?",
        "customer_support",
        "draft_reply"
    ),
    (
        "FOLLOW_UP",
        "I contacted you last week regarding "
        "a proposal. Is there any update?",
        "follow_up",
        "schedule_follow_up"
    )
]


intent_correct = 0
action_correct = 0

start = time.perf_counter()


for name, content, expected_intent, expected_action in cases:

    print(f"\nEvaluating {name}...")

    message = IncomingMessage(
        channel="gmail",
        sender="evaluation@example.com",
        content=content
    )

    try:
        analysis = analyze_message(message)

        analysis = validate_analysis(
            message,
            analysis
        )

        actions = plan_actions(analysis)

        actual_actions = [
            action.action_type
            for action in actions
        ]

        intent_passed = (
            analysis.intent == expected_intent
        )

        action_passed = (
            expected_action in actual_actions
        )

        intent_correct += int(intent_passed)
        action_correct += int(action_passed)

        print("Expected intent:", expected_intent)
        print("Actual intent:", analysis.intent)
        print("Intent passed:", intent_passed)
        print("Action passed:", action_passed)
        print("Confidence:", analysis.confidence)
        print("Customer:", analysis.customer_name)
        print("Company:", analysis.company)
        print("Service:", analysis.requested_service)
        print("Budget:", analysis.budget)
        print("Meeting:", analysis.preferred_meeting_time)
        print("Reply:", analysis.suggested_reply)

    except Exception as exc:
        print("Evaluation failed:", exc)


total = len(cases)

print("\n=== LIVE EVALUATION SUMMARY ===")

print(
    f"Intent accuracy: "
    f"{intent_correct}/{total} "
    f"({intent_correct / total:.1%})"
)

print(
    f"Action accuracy: "
    f"{action_correct}/{total} "
    f"({action_correct / total:.1%})"
)

print(
    f"Execution time: "
    f"{time.perf_counter() - start:.2f}s"
)