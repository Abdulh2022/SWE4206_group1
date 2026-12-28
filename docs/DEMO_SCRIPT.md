# Demo Script — Qwen Support Agent (`swe4206_group1`)

**Presenter Goal:** Demonstrate the 3 core use cases (KB answering, complaint/request routing, and low-confidence/uncovered escalation) plus one known limitation in under 5 minutes.

**Pre-Demo Checklist**
- Start API backend in Terminal 1: `uvicorn backend.main:app`
- Start Gradio UI in Terminal 2: `python app/gradio_app.py`
- Open the **Chat tab** and the **Dashboard / Ticket Store view** side by side (or in separate tabs).
- Confirm `.env` is configured and `Qwen/Qwen2.5-1.5B-Instruct` is loaded.

---

## Live Demo Sequence

| Step | Message to Type | Expected Behavior | Talking Point for Presenter |
|---|---|---|---|
| **1. Standard Enquiry (KB Answer)** | `"What is your refund policy?"` | Agent retrieves context from the knowledge base and generates a direct answer using Qwen2.5-1.5B-Instruct. **No escalation banner.** | "First, a routine question. The retriever pulls from our company KB and Qwen answers directly without involving a human." |
| **2. Second Enquiry (KB Answer)** | `"How long does standard shipping take?"` | Agent answers from the KB with clear, grounded details. | "Consistent answers from the knowledge base reduce repetitive Tier-1 ticket volume." |
| **3. Complaint (Auto-Routed to Staff)** | `"I was charged twice for my order and I want this fixed immediately."` | Classifier flags this as a **complaint**. **Escalation banner appears** and a ticket is created/routed to the appropriate department (e.g., Billing). | "Notice the escalation banner. By policy, all complaints are routed to staff with full context—never left solely to the AI." |
| **4. Technical Report (Auto-Routed)** | `"The checkout page crashes whenever I apply a promo code."` | Classifier flags this as a **report**, escalates, and logs a ticket in the store. | "Bug and incident reports are also escalated automatically so engineering/support can act fast." |
| **5. Uncovered / Low-Confidence Issue** | `"Do you offer corporate bulk pricing for government agencies?"` | Not covered in KB / low confidence → agent triggers **escalation to a human** with conversation context. | "When the agent isn't confident or the topic isn't in the KB, it refuses to hallucinate and hands off to a human." |
| **6. Dashboard Review** | *(No message — switch to Dashboard tab)* | Show the newly logged tickets from Steps 3, 4, and 5 with their classification and status. | "On the dashboard, staff can immediately see every escalated ticket created during our demo." |

---

## Known Limitations to Mention (If Asked by Tutor)
- **Demo only:** No authentication on the API or dashboard.
- **Strict escalation rule:** Complaints, reports, and requests always go to staff.
- **Language & keyword rules:** Keyword-based rules can miss unusual phrasings and currently support English only.
