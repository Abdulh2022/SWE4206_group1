# Application Use Cases & Acceptance Criteria

**Project:** SWE4206 Group 1 – AI Customer Support and Routing Agent  
**Model:** Qwen2.5-1.5B  
**Interface:** Gradio Web Application  
**Author:** Abdullahi Isah (`CST/23/SWE/01131`, `@DanEesah3330`) – Product Owner / Analyst  

---

## Use Case 1: Cited Answer to a Company Question

- **Who uses it:** Customers / end users asking routine company questions (e.g., services, hours, policies, or fees).
- **What they do:** The customer opens the Gradio chat interface, types a company-related question, and submits it. The system classifies the intent, retrieves the matching entry from the company knowledge base (`knowledge_base/company_kb.json`), and generates a clear answer using Qwen2.5-1.5B with a citation pointing to the source knowledge base entry.

### Acceptance Criteria
1. Blank or whitespace-only messages are rejected with a clear validation message instead of crashing or calling the model.
2. For supported company questions in `company_kb.json`, the system returns an answer that accurately reflects the retrieved entry and includes a citation/source reference.
3. The intent classifier returns one of the defined intents along with a confidence score for the submitted message.
4. The Gradio chat window displays typing/loading feedback while generating the response and keeps the conversation history within the active session.

---

## Use Case 2: Routing & Escalating Unhandled Issues

- **Who uses it:** Customers / end users who have a complaint, bug/issue report, special request, or question the AI cannot confidently answer.
- **What they do:** The customer submits a complaint, report, or unsupported request in the chat—or clicks the **"Talk to a Human"** button. The routing pipeline detects that the AI cannot resolve it, selects the appropriate department, creates a persistent support ticket in `data/`, and notifies the customer.

### Acceptance Criteria
1. Complaints, reports, and low-confidence or unsupported questions are automatically escalated instead of returning an ungrounded guess.
2. Clicking the **"Talk to a Human"** button manually triggers escalation for the current conversation.
3. Escalated conversations are routed to the correct department and saved as a persistent ticket via the `/escalate` and `/tickets` backend endpoints.
4. An escalation banner appears in the Gradio UI showing both the assigned **department** and the **ticket number**.

---

## Use Case 3: Staff Conversation Monitoring & Ticket Resolution

- **Who uses it:** Customer support staff and department team members.
- **What they do:** Staff open the Staff Dashboard view in the Gradio app to review incoming and escalated conversations, check which department owns each ticket and when it arrived, and update/resolve escalated tickets after handling them.

### Acceptance Criteria
1. The Staff Dashboard displays active and escalated conversations retrieved from the backend (`/conversations` and `/tickets`).
2. Each listed item clearly shows the **department**, **status**, and **timestamp**.
3. Staff can identify which tickets are still open/escalated versus resolved.
4. When a new issue is escalated or a ticket's status changes, the dashboard reflects the updated state accurately.

---

## Demonstration Order (Live Presentation)

1. **Brief Introduction (PM / Product Owner):** State the project goal (AI Customer Support & Routing Agent), the selected model (`Qwen2.5-1.5B`), and the 3 core use cases.
2. **Demo Use Case 1 (Routine Enquiry):** Ask a standard company question in the Gradio chat → show typing feedback, the generated answer, and the cited knowledge base source. Also briefly test a blank input to show validation.
3. **Demo Use Case 2 (Escalation & Routing):** Submit a complaint or unsupported question → show the escalation banner displaying the assigned **department** and **ticket number** (also show the **"Talk to a Human"** button).
4. **Demo Use Case 3 (Staff Dashboard):** Switch to the Staff Dashboard view → show the newly escalated ticket listed with its **department**, **status**, and **timestamp**.
5. **Wrap-Up (QA / DevOps):** Briefly show the GitHub repository, Pull Requests, peer reviews, and passing CI checks.
