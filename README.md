# AI-Powered Customer Support & Intelligent Routing Agent

**Course:** SWE4206 — Open-Source Software Development and Applications
**Group:** 1
**Model:** [Qwen2.5-3B-Instruct via Ollama](docs/MODEL_CARD.md)

## Overview
A customer support agent that understands enquiries, complaints, reports, and
requests, answers from a company knowledge base, and escalates to the right
department when it cannot confidently resolve an issue.

## Subteams & Roles

| Name | Reg No. | GitHub Username | Subteam | Role |
|------|---------|-----------------|---------|------|
| Abdulhalim Abdullahi Tukur | CST/22/SWE/00801 | Abdulh2022 | Product & Project Management | Project Manager (Group Lead) and Product Owner |
| Ahmad Tijjani Imam | CST/22/SWE/00830 |  | AI / ML Engineering | Subteam Lead |
| Nafisatu Mukhtar Aliyu | CST/22/SWE/00810 |  | AI / ML Engineering | Member |
| Abbas Yakubu | CST/22/SWE/00850 |  | Backend & API Engineering | Subteam Lead |
| Muhammad Muhammad Nataala | CST/22/SWE/00861 |  | Frontend / Mobile Engineering | Member |
| Hassan Hassan | CST/22/SWE/00821 | Husnain134 | QA, Testing & DevOps | Subteam Lead, DevOps / Repository Manager |
| Ali Yakubu | CST/22/SWE/00851 |  | Frontend / Mobile Engineering | Subteam Lead |
| Maryam Musa | CST/22/SWE/00840 |  | Backend & API Engineering | Member |
| Salma Nasir Garba | CST/22/SWE/00841 | miss-naseer | QA, Testing & DevOps | QA & Test Engineer (Code Reviewer) |
| Anthony Mario Chukwudalu Aniude | CST/22/SWE/00811 |  | QA, Testing & DevOps | QA & Test Engineer (Code Reviewer) |
| Abdullahi Isah | cst/23/SWE/OO1131| 

## Setup

Use Python 3.11 or 3.12 from the repository root. Activate a separate
environment before installing the dependencies.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pip check
python -m pytest -q tests/test_retriever.py tests/test_qwen_wrapper.py
```

On Linux or macOS use `python3 -m venv .venv` and `source .venv/bin/activate`.
The two test files above run without model weights.

## Model

Ollama runs [Qwen2.5-3B-Instruct](https://huggingface.co/Qwen/Qwen2.5-3B-Instruct-GGUF)
locally. Follow the [model card](docs/MODEL_CARD.md) to install or import the
model. Check `ollama list` for `qwen2.5:3b` before trying a live enquiry.
Model files stay outside Git. The Qwen Research License limits model use to
noncommercial research or evaluation.

```bash
python -c "from agent.pipeline import handle_message; print(handle_message('When do you open?'))"
```

A successful run returns the weekday opening time and `escalate=False`.
If the model is unavailable, the agent requests a handoff. This direct check
does not create tickets.

## Run the customer chat, staff dashboard and API

Start Ollama, then run `python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000`.
Open [FastAPI docs](http://127.0.0.1:8000/docs) to try the routes with fictional data.
In a second terminal, activate the same environment and run
`python -m app.gradio_app` from the project root. Open the local URL printed
by Gradio. The original `python gradio_app.py` command also works.
If the API uses a different port, set `API_BASE_URL` in the frontend environment
or the project-root `.env` before starting Gradio.

Use **Send** or Enter to ask a question. **Talk to a Human** sends a typed
description or reuses the last question if the composer is empty. A confirmed
handoff shows the saved ID and department. An uncertain response requires
checking the queue before retrying. **New Session** clears only the browser
session's chat state.

Open **Staff Dashboard** in the same window. The queue starts with open
tickets. Select a row or enter its ID and click **Load ticket**. Check the
customer message, choose **In progress** or **Resolved**, then click
**Save status**. The queue reloads with the same filter. Select **All** to
see a ticket that moved out of the current view. Use **Refresh** to see
changes from another session. Anyone with access to this demo can view and
edit tickets, so keep it local and use fictional messages.

To test the same workflow directly in FastAPI, use these requests.

- Send `{"message":"When do you open?"}` to `POST /chat`. A successful FAQ
  answer has a null ticket ID and leaves the queue unchanged.
- Send `{"message":"You charged me twice"}` to the same endpoint. The API
  creates one Billing ticket. Verify its `ticket_id` with `GET /tickets/{ticket_id}`.
- Use `POST /tickets` for an independent manual request only. Posting the same
  escalation again creates another record. Confirm a handoff only after a
  successful response with an ID.

Settings are optional. Copy `.env.example` to `.env` for local overrides.
Existing environment variables take priority. The default database is
`data/tickets.db`. If your earlier checkout used `tickets.db` at the project
root, set `TICKETS_DB=tickets.db` to keep reading that queue. The application
creates missing parent folders. It does not move existing databases.
See [workflow verification](docs/FAQ_AND_TICKET_TESTS.md) for API and browser checks.

## Use Cases (max 3)
1. Customer enquiry answered from the company knowledge base.
2. Complaint/request classified and routed to the correct department.
3. Low-confidence or uncovered issue escalated to a human with context.

## Architecture
Gradio UI → FastAPI backend → Agent layer (classifier + retriever + router +
Qwen2.5 wrapper) → Knowledge base + ticket store.

## Limitations
- Demo only: the API and dashboard have no login.
- Complaints, reports and requests always go to staff.
- Keyword rules miss some phrasings and are English only.

## Contributing
See [CONTRIBUTING.md](CONTRIBUTING.md).

## License
Project code: MIT. Model: [Qwen Research License](https://huggingface.co/Qwen/Qwen2.5-3B-Instruct-GGUF/blob/main/LICENSE).
