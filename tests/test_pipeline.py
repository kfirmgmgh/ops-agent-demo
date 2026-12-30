import threading
import unittest

from ops_agent.classifier import Classification, RuleBasedClassifier
from ops_agent.erp_client import ERPClient
from ops_agent.mock_erp import MockERP, make_server
from ops_agent.pipeline import Pipeline
from ops_agent.verify import verify


class TestVerify(unittest.TestCase):
    def test_low_confidence_is_queued(self):
        ok, reasons = verify(Classification("billing", "normal", "create_work_order", 0.4))
        self.assertFalse(ok)
        self.assertTrue(any("confidence" in r for r in reasons))

    def test_critical_never_auto_closed(self):
        ok, _ = verify(Classification("other", "critical", "auto_close", 0.99))
        self.assertFalse(ok)

    def test_unknown_action_rejected(self):
        ok, _ = verify(Classification("billing", "normal", "delete_everything", 0.99))
        self.assertFalse(ok)

    def test_clean_classification_approved(self):
        ok, reasons = verify(Classification("logistics", "high", "create_work_order", 0.9))
        self.assertTrue(ok, reasons)


class TestPipelineAndERP(unittest.TestCase):
    def setUp(self):
        self.erp = MockERP()
        self.server = make_server(self.erp)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.client = ERPClient(f"http://127.0.0.1:{self.server.server_address[1]}")

    def tearDown(self):
        self.server.shutdown()

    def test_idempotent_retry_creates_one_work_order(self):
        payload = {"ticket_id": "T-1", "category": "billing", "priority": "normal"}
        first = self.client.create_work_order(payload, idempotency_key="ticket-T-1")
        second = self.client.create_work_order(payload, idempotency_key="ticket-T-1")
        self.assertEqual(first["id"], second["id"])
        self.assertEqual(len(self.erp.work_orders), 1)

    def test_ambiguous_ticket_goes_to_review_not_erp(self):
        pipeline = Pipeline(self.client)
        record = pipeline.process({"id": "T-9", "subject": "Hi", "body": "Call me maybe"})
        self.assertEqual(record["outcome"], "queued_for_human_review")
        self.assertEqual(len(self.erp.work_orders), 0)

    def test_classifier_contract(self):
        c = RuleBasedClassifier().classify(
            {"subject": "Invoice", "body": "billing invoice charge"})
        self.assertEqual(c.category, "billing")
        self.assertGreaterEqual(c.confidence, 0.7)


if __name__ == "__main__":
    unittest.main()
