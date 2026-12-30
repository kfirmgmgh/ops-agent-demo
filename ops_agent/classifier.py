"""Classifier interface.

In production this is an LLM returning structured output. The demo ships a
deterministic rule-based stand-in with the same output contract, so the
verification layer in front of it is exercised exactly as it would be with
a real model.
"""
from dataclasses import dataclass


@dataclass
class Classification:
    category: str      # billing | logistics | it | other
    priority: str      # low | normal | high | critical
    action: str        # create_work_order | reply_customer | escalate | auto_close
    confidence: float  # 0..1


class RuleBasedClassifier:
    RULES = [
        (("invoice", "billing", "charge"), "billing", "create_work_order"),
        (("shipment", "container", "delivery", "customs"), "logistics", "create_work_order"),
        (("password", "login", "vpn", "printer"), "it", "reply_customer"),
        (("thank", "thanks", "resolved"), "other", "auto_close"),
    ]
    URGENT = ("urgent", "critical", "down", "blocked", "asap")

    def classify(self, ticket: dict) -> Classification:
        text = (ticket.get("subject", "") + " " + ticket.get("body", "")).lower()
        priority = "critical" if any(w in text for w in self.URGENT) else "normal"
        for keywords, category, action in self.RULES:
            hits = sum(1 for k in keywords if k in text)
            if hits:
                # More keyword evidence -> higher confidence, capped.
                confidence = min(0.55 + 0.15 * hits, 0.95)
                if priority == "critical" and action == "auto_close":
                    action = "escalate"
                return Classification(category, priority, action, confidence)
        # No evidence: low confidence on purpose, so verification queues it.
        return Classification("other", priority, "escalate", 0.30)
