"""A tiny mock ERP REST server (stdlib only).

POST /work-orders with an Idempotency-Key header. Replaying the same key
returns the original work order instead of creating a duplicate.
"""
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


class MockERP:
    def __init__(self):
        self.work_orders = {}
        self._by_key = {}
        self._lock = threading.Lock()
        self._seq = 0

    def create(self, payload: dict, idempotency_key: str) -> tuple[int, dict]:
        with self._lock:
            if idempotency_key in self._by_key:
                return 200, self._by_key[idempotency_key]
            self._seq += 1
            order = {"id": f"WO-{self._seq:04d}", "status": "open", **payload}
            self.work_orders[order["id"]] = order
            self._by_key[idempotency_key] = order
            return 201, order


def make_server(erp: MockERP, port: int = 0) -> ThreadingHTTPServer:
    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            if self.path != "/work-orders":
                return self._send(404, {"error": "not found"})
            key = self.headers.get("Idempotency-Key")
            if not key:
                return self._send(400, {"error": "missing Idempotency-Key"})
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            status, order = erp.create(body, key)
            self._send(status, order)

        def _send(self, status, obj):
            data = json.dumps(obj).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, *args):
            pass

    return ThreadingHTTPServer(("127.0.0.1", port), Handler)
