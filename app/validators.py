import re

from app.schemas import (
    IncomingMessage,
    MessageAnalysis
)


MONEY_PATTERN = re.compile(
    r"(?:USD|PKR|EUR|GBP|\$|€|£)\s*"
    r"\d[\d,]*(?:\.\d+)?",
    re.IGNORECASE
)


SENSITIVE_TERMS = [
    "password",
    "credentials",
    "access token",
    "api key",
    "otp",
    "verification code",
    "bank details",
    "private key"
]


SAFE_REPLIES = {
    "sales_inquiry": (
        "Thank you for your interest in our services. "
        "Could you share more details about your "
        "requirements so we can prepare a proposal?"
    ),

    "pricing_inquiry": (
        "Thank you for your inquiry. Pricing depends "
        "on your specific requirements. Please share "
        "more details so we can prepare a quote."
    ),

    "meeting_request": (
        "Thank you for requesting a meeting. "
        "We will check our availability and "
        "get back to you with confirmation."
    ),

    "complaint": (
        "We are sorry to hear about this issue. "
        "Your concern will be forwarded for review. "
        "Please share any relevant error messages."
    ),

    "customer_support": (
        "Thank you for contacting us. "
        "Please provide additional details about "
        "the issue so we can assist you."
    ),

    "spam": ""
}


def get_safe_reply(intent):

    return SAFE_REPLIES.get(
        intent,
        "Thank you for contacting us. "
        "We will review your message."
    )


def validate_analysis(
    message: IncomingMessage,
    analysis: MessageAnalysis
) -> MessageAnalysis:

    reply = analysis.suggested_reply

    source = (
        f"{message.subject} {message.content}"
    )

    source_amounts = {
        amount.replace(",", "").replace(" ", "").lower()
        for amount in MONEY_PATTERN.findall(source)
    }

    reply_amounts = {
        amount.replace(",", "").replace(" ", "").lower()
        for amount in MONEY_PATTERN.findall(reply)
    }

    # Reject monetary amounts not present
    # in the original communication.
    invented_amounts = (
        reply_amounts - source_amounts
    )

    contains_sensitive_terms = any(
        term in reply.lower()
        for term in SENSITIVE_TERMS
    )

    if (
        invented_amounts
        or contains_sensitive_terms
    ):
        analysis.suggested_reply = get_safe_reply(
            analysis.intent
        )

    
        # Validate extracted budget using exact amounts.
    if analysis.budget:

        budget_amounts = {
            amount.replace(",", "")
            .replace(" ", "").lower()
            for amount in MONEY_PATTERN.findall(
                analysis.budget
            )
        }

        if (
            not budget_amounts
            or not budget_amounts.issubset(
                source_amounts
            )
        ):
            analysis.budget = None

    # Meeting confirmations must be controlled
    # by the calendar integration.
    if analysis.intent == "meeting_request":
        analysis.suggested_reply = get_safe_reply(
            "meeting_request"
        )

    if analysis.intent == "complaint":
        analysis.priority = "high"
        analysis.suggested_reply = get_safe_reply(
            "complaint"
        )

    if analysis.intent == "spam":
        analysis.priority = "low"
        analysis.suggested_reply = ""

    return analysis