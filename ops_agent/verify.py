"""Verification layer: model output is a proposal, never an instruction."""
from .classifier import Classification

CATEGORIES = {"billing", "logistics", "it", "other"}
PRIORITIES = {"low", "normal", "high", "critical"}
ACTIONS = {"create_work_order", "reply_customer", "escalate", "auto_close"}
CONFIDENCE_THRESHOLD = 0.70


def verify(c: Classification) -> tuple[bool, list[str]]:
    """Return (safe_to_execute, reasons). Empty reasons means approved."""
    reasons = []
    if c.category not in CATEGORIES:
        reasons.append(f"unknown category: {c.category!r}")
    if c.priority not in PRIORITIES:
        reasons.append(f"unknown priority: {c.priority!r}")
    if c.action not in ACTIONS:
        reasons.append(f"unknown action: {c.action!r}")
    if not 0.0 <= c.confidence <= 1.0:
        reasons.append(f"confidence out of range: {c.confidence}")
    elif c.confidence < CONFIDENCE_THRESHOLD:
        reasons.append(f"confidence {c.confidence:.2f} below threshold {CONFIDENCE_THRESHOLD}")
    # Business rules that hold no matter what the model says.
    if c.priority == "critical" and c.action == "auto_close":
        reasons.append("critical tickets are never auto-closed")
    if c.action == "auto_close" and c.category != "other":
        reasons.append("only 'other' tickets may be auto-closed")
    return (not reasons, reasons)
