# Ops Agent Demo — AI triage with verification, ERP integration

A small, runnable demo of the pattern I use in production work: an AI-style
classifier proposes an action, a verification layer decides whether that
proposal is safe to execute, and only then does the system call an external
API (here, a mock ERP over REST).

Built by **Kfir Mutzary** — Technical AI Solutions Engineer (internal
products, AI agents, enterprise integrations: ERP, REST APIs, databases,
Microsoft 365, RPA/automation).

## Why this exists

Employers keep asking for a sample project. My production work is internal
and can't be shared, so this demo rebuilds the same architecture on fake
data:

1. **Classify** — each incoming operations ticket is classified into a
   category, priority and suggested action, with a confidence score.
   The classifier is behind a small interface (`Classifier`), so a real
   LLM can replace the built-in rule-based one without touching the rest.
2. **Verify before acting** — model output is never trusted blindly:
   - schema validation (known category/action, confidence in range),
   - confidence threshold — low-confidence tickets go to a human-review
     queue instead of being auto-executed,
   - business rules (e.g. a "critical" priority can never auto-close).
3. **Integrate** — approved actions are sent to the ERP as REST calls with
   an idempotency key and bounded retries, so a network retry can't
   create a duplicate work order.
4. **Audit** — every decision (executed, queued for review, rejected and
   why) is written to a JSONL audit log.

## Run it

```bash
python3 -m ops_agent.demo          # end-to-end run on sample tickets
python3 -m unittest discover tests # tests
```

No dependencies beyond the Python 3 standard library.

## Layout

- `ops_agent/classifier.py` — classifier interface + rule-based stand-in
- `ops_agent/verify.py` — schema/confidence/business-rule verification
- `ops_agent/erp_client.py` — REST client with idempotency + retries
- `ops_agent/mock_erp.py` — local mock ERP server (stdlib `http.server`)
- `ops_agent/pipeline.py` — classify → verify → execute/queue, audit log
- `data/tickets.json` — sample operations tickets (fake data)
- `tests/` — verification rules, idempotency, pipeline behaviour

## What I'd do next in production

- Swap the rule-based classifier for an LLM with structured output, keeping
  the same verification layer in front of it.
- Persist the review queue and audit log to a database; add a small UI for
  the human-review step.
- Add metrics: auto-execution rate, review overturn rate, time saved.
