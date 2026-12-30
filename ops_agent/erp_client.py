"""ERP REST client: idempotency key + bounded retries with backoff."""
import json
import time
import urllib.request
import uuid


class ERPClient:
    def __init__(self, base_url: str, max_retries: int = 3, backoff: float = 0.1):
        self.base_url = base_url.rstrip("/")
        self.max_retries = max_retries
        self.backoff = backoff

    def create_work_order(self, payload: dict, idempotency_key: str | None = None) -> dict:
        # One key per logical operation: retries reuse it, so the ERP can
        # deduplicate instead of creating a second work order.
        key = idempotency_key or str(uuid.uuid4())
        data = json.dumps(payload).encode()
        last_error = None
        for attempt in range(self.max_retries):
            req = urllib.request.Request(
                f"{self.base_url}/work-orders", data=data, method="POST",
                headers={"Content-Type": "application/json", "Idempotency-Key": key},
            )
            try:
                with urllib.request.urlopen(req, timeout=5) as resp:
                    return json.loads(resp.read())
            except Exception as exc:  # network error / 5xx: retry, same key
                last_error = exc
                time.sleep(self.backoff * (2 ** attempt))
        raise RuntimeError(f"ERP call failed after {self.max_retries} attempts") from last_error
