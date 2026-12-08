# Day 4 – Agent & Tool-Calling Workflow

> **Learning & Architecture Notice:** This document describes the conceptual AI agent and tool-calling workflow for Niwara AI. The React frontend prototype simulates validation, confirmation, and ticket creation locally without connecting to a real LLM, backend server, or hotel management system.

---

## 1. End-to-End Tool-Calling Workflow

1. **Guest Request** — The guest enters a message or selects a quick prompt in the Guest Assistant chat.
2. **LLM / Agent decides whether a tool is needed** — Determine whether the request can be answered from read-only knowledge (hotel FAQ) or requires calling an application action/tool (e.g., housekeeping request) or human escalation.
3. **Application validates tool name and arguments** — Verify that the requested tool name is whitelisted (`create_housekeeping_request`) and required arguments (`item`, `quantity`) are present and within valid bounds.
4. **Application checks permissions and approval requirements** — Enforce confirmation before mutating state and block automated execution for restricted actions (refunds, booking changes, payments, complaints).
5. **Application executes the simulated tool** — Run the local tool handler only after validation passes and explicit guest confirmation is received.
6. **Tool returns its result** — Return a structured status payload (`success`, `ticketId`, `status: "pending"`).
7. **Assistant prepares the response** — Format the returned result (or escalation notice) into a clear guest-facing message.
8. **Guest receives the status** — Display the demonstration ticket number and pending status (or escalation guidance) in the live chat region.

---

## 2. Workflow Diagram

```mermaid
flowchart TD
    A["Guest Request"] --> B["LLM / Agent Decides Whether a Tool Is Needed"]
    B -- "Read-Only FAQ" --> C["Lookup Sample Hotel FAQ"]
    C --> H["Assistant Prepares Grounded Response"]

    B -- "Sensitive Request (Refund / Booking / Payment / Complaint)" --> E1["Block Tool Execution & Flag Escalation"]
    E1 --> H

    B -- "Operational Tool (e.g. Housekeeping)" --> D["Application Validates Tool Name & Arguments"]
    D -- "Invalid" --> E2["Return Validation Error"]
    E2 --> H
    D -- "Valid" --> F["Application Checks Permissions & Confirmation"]
    F -- "Awaiting Approval" --> F1["Ask Guest for Confirmation"]
    F1 -- "Guest Confirms" --> G["Execute Simulated Tool"]
    F1 -- "Guest Cancels" --> H
    G --> R["Tool Returns Result (Demo Ticket ID & Pending Status)"]
    R --> H
    H --> I["Guest Receives Status"]
```

---

## 3. Scenario Examples

### A. Read-Only Action (Hotel FAQ)
- **Guest Request:** `"What time is breakfast?"`
- **Decision:** No state-changing tool required; query read-only FAQ dataset (`data/hotel-faq.json`).
- **Response:** Returns sample breakfast window (`7:00 AM to 10:00 AM`).

### B. Housekeeping Request (Confirmation-Gated Simulated Tool)
- **Guest Request:** `"Can I get an extra towel?"`
- **Decision:** Agent selects `create_housekeeping_request` with `{ item: "Extra Towels", quantity: 1 }`.
- **Validation & Permission Check:** Tool name and arguments validate, and `requiresConfirmation: true` pauses execution until the guest confirms.
- **Result After Confirmation:** Simulated executor returns `{ success: true, ticketId: "DEMO-HK-XXXX", status: "pending" }` and displays a demonstration ticket card.

### C. Refund Request (Escalated to Reception)
- **Guest Request:** `"I want a refund."`
- **Permission Check:** Refunds are sensitive financial actions disallowed for autonomous agent tools.
- **Outcome:** Escalated directly to Reception (24/7) for human verification.

### D. Booking Modification (Human Approval Required)
- **Guest Request:** `"Can I change my booking dates?"`
- **Permission Check:** Reservation modifications require human approval from Front Desk / Reservations.
- **Outcome:** Assistant explains that human approval is required and directs the guest to Reception.
