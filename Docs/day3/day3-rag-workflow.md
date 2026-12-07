# Day 3 – Retrieval-Augmented Generation (RAG) Workflow

> **Scope Notice:** This document describes the conceptual RAG architecture for Niwara AI from the Day 3 learning handbook. No live embeddings, vector database, or LLM API calls are implemented in the React frontend at Day 3.

---

## 1. Overview

Retrieval-Augmented Generation (RAG) grounds the guest assistant's answers in verified property knowledge rather than relying on general model memory. It separates into two phases:

1. **Knowledge Ingestion** (offline/indexing pipeline)
2. **Guest Question Processing** (runtime query pipeline)

---

## 2. Knowledge Ingestion Workflow

1. **Hotel documents** — Gather structured hotel facts and policies (such as `data/hotel-faq.json` sample records).
2. **Text extraction** — Convert source documents into clean plain text.
3. **Chunking** — Split text into small, focused semantic units (for example, one fact per chunk such as breakfast hours or check-in time).
4. **Embedding generation** — Convert each chunk into a numerical vector representing its semantic meaning.
5. **Vector database storage** — Store embeddings alongside chunk text and metadata (`id`, `category`) for similarity lookup.

---

## 3. Guest Question Processing Workflow

1. **Guest question** — Guest submits a natural-language question in the Ask Niwara interface.
2. **Question embedding** — Convert the guest question into a vector using the same embedding model used during ingestion.
3. **Similarity search** — Compare the question vector against stored knowledge chunks in the vector database.
4. **Retrieve relevant chunks** — Select the top matching chunks above a minimum similarity threshold.
5. **Context injection** — Insert the retrieved chunks into the system prompt as grounded reference context.
6. **LLM response** — Instruct the language model to answer strictly from the injected context.
7. **Display grounded answer** — Render the grounded response to the guest in an accessible status/live region.

---

## 4. Workflow Diagram

```mermaid
flowchart TD
    subgraph Ingestion["Knowledge Ingestion Workflow"]
        A["Hotel Documents (e.g. Sample FAQ JSON)"] --> B["Text Extraction"]
        B --> C["Chunking"]
        C --> D["Embedding Generation"]
        D --> E["Vector Database Storage"]
    end

    subgraph Query["Guest Question Processing Workflow"]
        F["Guest Question"] --> G["Question Embedding"]
        G --> H["Similarity Search"]
        E --> H
        H --> I{"Relevant Chunks Found?"}
        I -- "Yes" --> J["Retrieve Relevant Chunks"]
        J --> K["Context Injection"]
        K --> L["LLM Response (Grounded)"]
        L --> M["Display Grounded Answer"]
        I -- "No (Retrieval Failure)" --> N["Safe Fallback: Refer Guest to Reception"]
        N --> M
    end
```

---

## 5. Handling Retrieval Failure & Preventing Hallucination

A **retrieval failure** occurs when a guest asks about something absent from the knowledge base (for example, *"Can I use the spa?"* when no spa policy chunk exists) or when all candidate chunks fall below the similarity threshold.

**Why the model must never guess:**
- Guessing or fabricating amenities, timings, fees, or safety rules misleads hotel guests and damages trust.
- An ungrounded answer may contradict actual property operations (e.g., claiming a spa is open or complimentary when none exists).
- When no matching context is retrieved, the system must explicitly state that the information is unavailable and direct the guest to **Reception / Front Desk (available 24/7)**.
