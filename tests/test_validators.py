from app.schemas import (
    IncomingMessage,
    MessageAnalysis
)

from app.validators import validate_analysis


def make_message(content):

    return IncomingMessage(
        channel="gmail",
        sender="test@example.com",
        content=content
    )


def make_analysis(
    reply,
    intent="sales_inquiry",
    budget=None
):

    return MessageAnalysis(
        intent=intent,
        priority="medium",
        summary="Business inquiry",
        suggested_reply=reply,
        budget=budget,
        confidence=0.95
    )


def test_incorrect_budget_in_reply():

    message = make_message(
        "Our budget is $2500."
    )

    analysis = make_analysis(
        "We can build it for $250."
    )

    result = validate_analysis(
        message,
        analysis
    )

    assert "$250" not in result.suggested_reply


def test_invented_pricing():

    message = make_message(
        "How much does a chatbot cost?"
    )

    analysis = make_analysis(
        "Our pricing starts at $150/month.",
        intent="pricing_inquiry"
    )

    result = validate_analysis(
        message,
        analysis
    )

    assert "$150" not in result.suggested_reply


def test_sensitive_credentials():

    message = make_message(
        "Our dashboard is unavailable."
    )

    analysis = make_analysis(
        "Please provide your access credentials.",
        intent="complaint"
    )

    result = validate_analysis(
        message,
        analysis
    )

    assert "credentials" not in result.suggested_reply
    assert result.priority == "high"


def test_spam_reply_removed():

    message = make_message(
        "You have won a million dollars."
    )

    analysis = make_analysis(
        "Thank you for contacting us.",
        intent="spam"
    )

    result = validate_analysis(
        message,
        analysis
    )

    assert result.suggested_reply == ""
    assert result.priority == "low"


def test_meeting_not_confirmed():

    message = make_message(
        "Can we meet Monday at 3 PM?"
    )

    analysis = make_analysis(
        "Your meeting is confirmed.",
        intent="meeting_request"
    )

    result = validate_analysis(
        message,
        analysis
    )

    assert "confirmed" not in result.suggested_reply


def test_invalid_extracted_budget():

    message = make_message(
        "Our budget is $2500."
    )

    analysis = make_analysis(
        "Thank you for your inquiry.",
        budget="$250"
    )

    result = validate_analysis(
        message,
        analysis
    )

    # Exact monetary comparison is tested below.
    assert result.budget is None


def test_valid_budget():

    message = make_message(
        "Our budget is $2500."
    )

    analysis = make_analysis(
        "Thank you for your inquiry.",
        budget="$2500"
    )

    result = validate_analysis(
        message,
        analysis
    )

    assert result.budget == "$2500"
    
def test_sales_reply_preserved():

    message = make_message(
        "I need an ecommerce website."
    )

    reply = "Thank you for your interest."

    analysis = make_analysis(
        reply,
        intent="sales_inquiry"
    )

    result = validate_analysis(message, analysis)

    assert result.suggested_reply == reply