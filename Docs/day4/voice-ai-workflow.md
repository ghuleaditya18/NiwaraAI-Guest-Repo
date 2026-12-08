# Day 4 – Voice AI & Human Escalation Workflow

> **Learning & Architecture Notice:** This document illustrates the conceptual Voice AI architecture for learning purposes. The Voice Assistant tab in this React prototype is a local UI simulation (`idle`, `connecting`, `connected`, `ended` states with sample transcripts) and does not integrate speech recognition, text-to-speech, microphone capture, or a live voice service.

---

## 1. End-to-End Voice AI Pipeline

1. **Guest Speaks** — The guest speaks a question or service request into a voice channel.
2. **Speech-to-Text (STT)** — Audio is transcribed into text so the language pipeline can inspect intent and entities.
3. **LLM / RAG / AI Agent** — The text transcript is evaluated against hotel knowledge (RAG) and safe tool-calling rules, checking whether human escalation is required.
4. **Text-to-Speech (TTS)** — The grounded text response (or escalation message) is synthesized into natural spoken audio.
5. **Guest Hears the Response** — The synthesized audio response plays back to the guest while the transcript updates in the UI.

---

## 2. Workflow Diagram

```mermaid
flowchart TD
    A["Guest Speaks"] --> B["Speech-to-Text (STT)"]
    B --> C["LLM / RAG / AI Agent"]
    C --> D{"Requires Human Escalation?"}
    D -- "No (FAQ / Confirmed Demo Action)" --> E["Generate Grounded Text Response"]
    D -- "Yes (Refund / Booking / Payment / Complaint)" --> F["Trigger Reception Escalation"]
    F --> E
    E --> G["Text-to-Speech (TTS)"]
    G --> H["Guest Hears the Response"]
```

---

## 3. When Human Escalation Is Necessary

Automated voice responses must immediately route or escalate to **Reception / Human Support** whenever:

- **Refund or billing disputes** arise (e.g., *"I want a refund."*).
- **Booking modifications or cancellations** require policy checks and human approval.
- **Payment issues** involve sensitive card or billing details.
- **Guest complaints or urgent room issues** require empathy, accountability, and staff follow-up.
- **Unrecognized or low-confidence transcripts** occur where guessing could mislead the guest.
