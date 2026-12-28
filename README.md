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

The FastAPI adapter still escalates all messages and the standalone Gradio
chat uses demo replies. They run separately with `python -m uvicorn backend.main:app`
and `python gradio_app.py`. The [workflow tests](tests/test_ticket_workflow.py)
temporarily connect the real pipeline inside their fixture.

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
