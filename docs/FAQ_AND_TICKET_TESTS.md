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

## Check the customer chat

Run `python -m pytest -q tests/test_chat.py` for the offline HTTP and session tests.
The [startup instructions](../README.md) cover running FastAPI and Gradio
in separate terminals. Use an isolated `TICKETS_DB` for demonstrations.

| Browser action | Check |
| --- | --- |
| Click Talk to a Human without a message | Ask for a description and keep the queue unchanged. |
| Type “When do you open?” and press Enter | Show the full [live FAQ response](evidence/live-faq.png) without a ticket. |
| Click Talk to a Human twice after the FAQ | POST /tickets saves the last question once. The banner uses the returned id. |
| Start a new session and send “You charged me twice” | POST /chat returns a [Billing ticket](evidence/billing.png). Verify ticket_id against GET /tickets/{ticket_id}. The manual button must reuse this ID. |
| Open a second private browser session | Start with a blank chat. A new manual request must leave the first session unchanged. |
| Ask about unsupported corporate pricing | A General Support ticket is created. |
| Stop the API and send a question | Show the [connection warning](evidence/offline.png) and retain the draft. |

The screenshots use fictional messages and a temporary database. IDs will
vary. Duplicate protection applies to the latest message within one session.
The server does not deduplicate independent submissions across sessions.
If a response times out the client cannot determine whether a ticket was saved.
Check the queue instead of automatically resending.

## Check the staff dashboard

Run `python -m pytest -q tests/test_dashboard.py` for the offline queue and
save checks. For a browser test, start both services as above with a fresh
test database. Keep the same database path when restarting FastAPI.

| Browser action | Expected result |
| --- | --- |
| Open Staff Dashboard before sending a message | The Open filter shows an empty queue. |
| Send "You charged me twice" and "My server is not working" in Customer Support | The dashboard lists two open tickets. Select the [Billing row](evidence/phase4-open.png) and compare its ID and message with chat. |
| Save the Billing ticket as In progress | Only the technical ticket remains under Open. Find the Billing ticket under In progress. |
| Enter the Billing ID, load it and save as Resolved | The In progress queue empties. The [Resolved filter](evidence/phase4-resolved.png) shows the same ID. |
| Choose All, then try a fractional ID and a missing ID | The previous details clear and Save status stays disabled. |
| Load the open ticket, stop FastAPI and try to save it as Resolved | The save reports a connection error. Refresh reports an unavailable queue. |
| Restart FastAPI and refresh | Billing stays resolved and Technical Support stays open. |
| Ask "When do you open?" in a new session with Ollama running | The answer leaves the count at two. Talk to a Human then creates a third ticket visible under All. |

## Check classifier and router compatibility

Run `python -m pytest -q tests/test_classifier.py tests/test_router.py` to
compare the agent's labels with the ticket schema. Categories are `enquiry`,
`complaint`, `report` and `request`. The default department is `General Support`.

An enquiry qualifies for a model answer at intent confidence 0.55 and
retrieval score 0.60. The tests lower each score separately to verify which
condition triggers a handoff. A request to speak to a person takes priority
even when both scores are high.

## Run the full regression suite

From the repository root, use the activated environment and run the offline
checks first. The six live FAQ cases require Ollama with `qwen2.5:3b`.

```powershell
python -m pip check
ruff check .
$env:RUN_LIVE_QWEN = "0"
python -m pytest -q -rs
$env:RUN_LIVE_QWEN = "1"
python -m pytest -q
Remove-Item Env:RUN_LIVE_QWEN
```

The browser checks above are separate from the automated suite.

## Earlier rehearsal

The original rehearsal of PRs #6 and #8 with the AI files passed 72 checks
using a test adapter. It predated the FastAPI integration, Gradio browser
tests and the PR #9 checks for classifier and router labels.
