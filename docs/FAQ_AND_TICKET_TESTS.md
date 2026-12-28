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

## Verify the integrated backend

Run from the repository root after installing the dependencies. The workflow
tests use the real adapter and a fresh SQLite database in each test.
The offline FAQ and outage checks replace only model generation. The original
ticket unit tests also include isolated checks with a simulated adapter.

```powershell
python -m pytest -q tests/test_tickets.py tests/test_ticket_workflow.py
```

For six additional live FAQ checks, start the local model service described
in the [model card](MODEL_CARD.md), then run the following in PowerShell.

```powershell
$env:RUN_LIVE_QWEN = "1"
python -m pytest -q tests/test_ticket_workflow.py
Remove-Item Env:RUN_LIVE_QWEN
```

| Check | Expected behavior |
| --- | --- |
| Supported FAQ | Exact FAQ answer and no new ticket |
| Duplicate charge | One open Billing complaint with matching chat and database IDs |
| Model outage | Inference is attempted and one ticket is saved |
| Manual request | HTTP 201 with an open ticket |
| Validation | Trim messages before checking 1–2,000 characters. Reject blank messages and unknown departments with 422. |
| Status changes | Filter by status and confirm the resolved record persists in a fresh Python process |
| Storage failure | HTTP 503 without a confirmation ID. Verify normal writes resume when storage is restored. |

## Earlier rehearsal

The original combined run of PRs #6 and #8 with the AI files passed 72
checks using a test-only adapter replacement. Those results predate the
permanent FastAPI connection. They exclude the separate PR #9 tests that
expect title-case intents and General instead of the agreed lowercase
labels and General Support. The Gradio frontend needs its own integration test.
