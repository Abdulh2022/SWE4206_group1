# FAQ retrieval and ticket rehearsal

The six records in `knowledge_base/company_kb.json` are fictional test data.
Confirm the policies with the product owner before the demo. Restart the
process after changing the file because validated entries are cached.

The classifier checks complaints and faults before action requests and
questions. Strong intent rules score 0.90–0.95, questions 0.85, short FAQ
phrases 0.70 and unknown input 0.20. These scores describe rule strength.
The retriever scores a complete phrase 1.0 or all significant keywords in
another order 0.75. Missing, malformed or competing entries return a miss
with score 0. Routing thresholds are 0.55 and 0.60 respectively.
English rules can miss paraphrases and spelling errors.

## Reproduction

Run `python -m pytest -q tests/test_retriever.py` on this branch.
For the ticket tests use a separate combined checkout with the AI files,
the backend and ticket tests from PR #6 (94b55d5), and the pipeline and
router from PR #8 (49b0ea1). Install the pinned API and test dependencies.
Start Ollama with the local model described in MODEL_CARD.md.

```powershell
$env:RUN_LIVE_QWEN = "1"
python -m pytest -q tests
```

On 28 December 2026 the combined run passed 72 tests in 25.74 seconds
with one Starlette/AnyIO deprecation warning. This included 20 mocked
wrapper tests, 38 classifier and retrieval tests, six original ticket
tests and eight workflow tests. Six workflow cases used real Qwen.
The workflow fixture connects PR #8 to PR #6 only inside FastAPI TestClient.
It uses temporary SQLite files and verifies persistence in a new interpreter.
No UI or deployed server was tested. PR #9 was excluded because it expects
title-case intents and General instead of the agreed lowercase labels and
General Support.

## Findings outside the passing suite

- Unmodified PR #6 creates a ticket even for opening hours. Replace the
  placeholder in backend/agent_client.py with delegation to the pipeline.
- Sending three spaces to POST /chat or POST /tickets returned 200 and 201
  respectively and wrote records. Trim before enforcing the 1–2000 character
  limit and verify 422 with zero writes. Both endpoints accepted 2000
  characters and rejected 2001.
- Pointing TICKETS_DB at a missing parent directory returned HTTP 500 on
  POST /tickets. Handle storage errors and return the planned 503.
