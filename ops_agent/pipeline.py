"""Classify -> verify -> execute or queue for human review. Audit everything."""
import json
from dataclasses import asdict

from .classifier import RuleBasedClassifier
from .verify import verify


class Pipeline:
    def __init__(self, erp_client, classifier=None, audit_path=None):
        self.erp = erp_client
        self.classifier = classifier or RuleBasedClassifier()
        self.audit_path = audit_path
        self.review_queue = []

    def process(self, ticket: dict) -> dict:
        classification = self.classifier.classify(ticket)
        approved, reasons = verify(classification)
        record = {
            "ticket_id": ticket["id"],
            "classification": asdict(classification),
            "approved": approved,
            "reasons": reasons,
        }
        if not approved:
            record["outcome"] = "queued_for_human_review"
            self.review_queue.append(record)
        elif classification.action == "create_work_order":
            order = self.erp.create_work_order(
                {"ticket_id": ticket["id"], "category": classification.category,
                 "priority": classification.priority},
                idempotency_key=f"ticket-{ticket['id']}",
            )
            record["outcome"] = "work_order_created"
            record["work_order_id"] = order["id"]
        else:
            record["outcome"] = classification.action
        if self.audit_path:
            with open(self.audit_path, "a", encoding="utf-8") as fh:
                fh.write(json.dumps(record) + "\n")
        return record
