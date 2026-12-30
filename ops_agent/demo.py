"""End-to-end demo: python3 -m ops_agent.demo"""
import json
import pathlib
import threading

from .erp_client import ERPClient
from .mock_erp import MockERP, make_server
from .pipeline import Pipeline


def main():
    root = pathlib.Path(__file__).resolve().parent.parent
    tickets = json.loads((root / "data" / "tickets.json").read_text())
    erp = MockERP()
    server = make_server(erp)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    port = server.server_address[1]
    pipeline = Pipeline(ERPClient(f"http://127.0.0.1:{port}"),
                        audit_path=root / "audit.jsonl")
    for ticket in tickets:
        r = pipeline.process(ticket)
        c = r["classification"]
        print(f"{r['ticket_id']}: {c['category']}/{c['priority']} "
              f"conf={c['confidence']:.2f} -> {r['outcome']}"
              + (f" ({r['work_order_id']})" if "work_order_id" in r else "")
              + (f" [{'; '.join(r['reasons'])}]" if r["reasons"] else ""))
    print(f"\nWork orders in ERP: {len(erp.work_orders)} | "
          f"Queued for human review: {len(pipeline.review_queue)}")
    server.shutdown()


if __name__ == "__main__":
    main()
