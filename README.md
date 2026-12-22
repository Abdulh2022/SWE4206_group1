# AI-Powered Customer Support & Intelligent Routing Agent

**Course:** SWE4206 — Open-Source Software Development and Applications
**Group:** 1
**Model:** Qwen2.5-1.5B-Instruct (Apache 2.0) — https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct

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
| Salma Nasir Garba | CST/22/SWE/00841 |  | QA, Testing & DevOps | QA & Test Engineer (Code Reviewer) |
| Anthony Mario Chukwudalu Aniude | CST/22/SWE/00811 |  | QA, Testing & DevOps | QA & Test Engineer (Code Reviewer) |
| Abdullahi isah | CST/23/SWE/01131 | DanEesah3330 | Frontend / Mobile Engineering | Member |

## Setup
Use Python 3.10–3.12 (the pinned torch does not support 3.13).

```bash
git clone <repo-url>
cd qwen-support-agent
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env            # Windows: copy .env.example .env
```

Run the API first, then the app in a second terminal:
```bash
uvicorn backend.main:app
python app/gradio_app.py
```
Run tests (no model download — model is mocked):
```bash
pytest -q
```

## Model
- **Model:** Qwen/Qwen2.5-1.5B-Instruct
- **Params:** 1.5B
- **License:** Apache 2.0
- **Source:** https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct
- Weights are loaded dynamically at runtime and are **never committed** to Git.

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
Project code: MIT. Model: Apache 2.0.
