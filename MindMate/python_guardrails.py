"""Rule-based safety and supportive replies for the MindMate demo.

Delegates to backend.app.guardrails so rule definitions live in a single place.
"""

from backend.app.guardrails import (
    CLINICAL_MESSAGE,
    URGENT_MESSAGE,
    SafetyResult,
    check_message,
    guided_response,
    validate_llm_output,
)

__all__ = [
    "CLINICAL_MESSAGE",
    "URGENT_MESSAGE",
    "SafetyResult",
    "check_message",
    "guided_response",
    "validate_llm_output",
]
