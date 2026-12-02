# DocLens AI — Grounded Document Intelligence Assistant

> **Reusable, domain-agnostic RAG assistant** for querying enterprise documents (PDF, Word, Excel, PowerPoint, CSV, Markdown, TXT) with page/sheet-level citations, refusal guardrails, and structured JSON observability.







---

## Table of Contents
- [Quick Setup Instructions](#a-quick-setup-instructions)
- [Architecture Overview](#b-architecture-overview)
- [Productionizing on Azure](#c-productionizing-on-azure-hyperscaler-target)
- [RAG & LLM Approach and Decisions](#d-rag--llm-approach-and-decisions)
- [Key Technical Decisions & Trade-offs](#e-key-technical-decisions--why)
- [Engineering Standards Followed & Skipped](#f-engineering-standards-followed-and-skipped)
- [How I Used AI Tools in Development](#g-how-i-used-ai-tools-in-development)
- [What I Would Do Differently With More Time](#h-what-i-would-do-differently-with-more-time)
- [Screenshots](#screenshots)

---

## a. Quick Setup Instructions

### Option 1: Local Setup (Python 3.12+)

1. **Clone the repository and enter the folder:**
   ```bash
   git clone https://github.com/YOUR_USERNAME/doclens-ai.git
   cd doclens-ai
   ```
2. **Create and activate a virtual environment:**
   ```bash
   python -m venv .venv
   # Windows PowerShell:
   .\.venv\Scripts\Activate.ps1
   # macOS / Linux:
   source .venv/bin/activate
   ```
3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```
4. **Configure environment variables:** Create a `.env` file in the project root:
   ```env
   GEMINI_API_KEY=your_api_key_here
   GEMINI_MODEL=gemini-3.8-flash
   EMBEDDING_MODEL=gemini-embedding-001
   ```
5. **Run automated tests and start the server:**
   ```bash
   python -m pytest
   uvicorn app:app --reload
   ```
6. Open **`http://127.0.0.1:8000`** in your browser.

### Option 2: Docker Setup
```bash
docker build -t doclens-ai .
docker run -p 8000:8000 --env-file .env doclens-ai
```

---

## b. Architecture Overview

DocLens AI is structured into three clean layers—**Presentation (`static/`)**, **API Contract (`app.py`)**, and **RAG & Guardrail Engine (`rag.py`)**—so each layer can be tested, swapped, or scaled independently. See [ARCHITECTURE.md](https://www.google.com/search?q=./ARCHITECTURE.md) for full data-flow and component details.

```mermaid
flowchart LR
    UI["Browser UI<br/>(static/index.html)"] -->|Upload / Delete / Chat| API["FastAPI + Pydantic<br/>(app.py)"]
    API --> PARSE["Multi-Format Parser<br/>(PDF, DOCX, XLSX, PPTX, TXT)"]
    PARSE --> CHUNK["Chunker<br/>(800 chars · 150 overlap)"]
    CHUNK --> EMB["Gemini Embeddings<br/>(gemini-embedding-001)"]
    EMB --> VDB[("ChromaDB<br/>Cosine Similarity")]
    API --> RET["Retriever + Threshold<br/>(max_distance <= 0.65)"]
    VDB --> RET
    RET -->|Pass| LLM["Gemini 3.8 Flash<br/>+ Injection Guardrail"]
    RET -->|Fail| REF["Grounded Refusal<br/>(Zero Hallucination)"]
    LLM --> LOG["Structured JSON Logs<br/>(Latency, Tokens, Score)"]
    LLM --> UI
    REF --> UI
```

---

## c. Productionizing on Azure (Hyperscaler Target)

To promote this prototype into an enterprise Finance or Life Sciences deployment on **Microsoft Azure**, I would evolve four layers without changing the core API contract:

| Layer | Local Prototype | Enterprise Azure Production |
| :--- | :--- | :--- |
| **Compute & Ingestion** | Single FastAPI process (`uvicorn`) | **Azure Container Apps / AKS** with autoscaling; async **Azure Service Bus** workers for large multi-hundred-page filings |
| **Retrieval & Vector Store** | Local persistent ChromaDB | **Azure AI Search** with hybrid search (BM25 + vector) and semantic reranking |
| **LLM Inference** | Direct `google-genai` API | **Azure AI Foundry / Azure OpenAI** behind private VNet endpoints with retry/circuit-breaker policies |
| **Security & Compliance** | `.env` API key | **Microsoft Entra ID** RBAC + document-level ACLs, **Azure Key Vault**, PII redaction, and immutable **SOX / GDPR / India DPDP** audit ledger |
| **Observability** | Console JSON logs | **Azure Monitor & Application Insights** dashboards for latency SLOs, token cost attribution, and retrieval drift alerts |

---

## d. RAG & LLM Approach and Decisions

| Component | Choice Made | Alternatives Considered | Reasoning |
| :--- | :--- | :--- | :--- |
| **LLM & Embeddings** | `gemini-3.8-flash` + `gemini-embedding-001` via `google-genai` | OpenAI / Azure OpenAI / Claude + local `all-MiniLM` | Single SDK for both embeddings and generation with fast latency; isolated inside `rag.py` for easy provider swapping. |
| **Chunking** | 800 characters with 150-character overlap | Fixed 500-token chunks / semantic splitting | Preserves sentence continuity across page breaks while keeping top-5 retrieved context focused and low-cost. |
| **Vector Database** | Persistent local ChromaDB (`hnsw:space: cosine`) | FAISS, Qdrant, pgvector | Zero-infrastructure persistence with native metadata filtering (used for clean per-file deletion). |
| **Orchestration** | Direct Python pipeline | LangChain / LlamaIndex / LangGraph | Kept prompt construction, similarity thresholding, and error handling transparent without framework overhead. |
| **Guardrails** | Cosine distance cutoff (`<= 0.65`) + untrusted-data system prompt | LLM-only prompting | Refuses out-of-scope queries deterministically before generation and isolates document text from prompt-injection instructions. |
| **Observability** | Structured JSON log per `/api/chat` call | Plain print statements | Captures `request_id`, `latency_ms`, `top_distance`, `chunks_used`, and token usage for downstream monitoring. |

---

## e. Key Technical Decisions & Why

* **Single-service FastAPI + Static UI:** Eliminated a separate Node.js/React build pipeline so reviewers can run the entire fullstack application in one command while preserving clean REST API boundaries (`/api/ingest`, `/api/documents`, `/api/chat`, `/api/health`).
* **Reusable Multi-Format Ingestion:** Extended beyond PDF/TXT to natively parse `.docx` (paragraphs + tables), `.xlsx` (sheet-by-sheet), `.pptx` (slide-by-slide), `.csv`, `.md`, and plain text, alongside a `DELETE /api/documents/{filename}` endpoint for full document lifecycle management.
* **Page & Sheet Metadata Preservation:** Every chunk carries `filename` and `page` (or Excel sheet / PowerPoint slide index) so users can inspect exact source snippets via expandable citation pills.

---

## f. Engineering Standards Followed (and Skipped)

* **Followed:**
  * Strict **Pydantic** request/response schemas and input length validation.
  * Environment-based secret management (`.env` excluded via `.gitignore`).
  * Automated **`pytest`** suite covering API health, chunking boundaries, and input validation.
  * Structured JSON logging for latency, retrieval scores, and token usage.
* **Intentionally Skipped for Time:**
  * Asynchronous background job queues for very large document batches.
  * Cross-encoder reranking and hybrid BM25 keyword + vector search.
  * Server-Sent Events (SSE) token streaming in the UI and automated RAGAS evaluation pipelines.

---

## g. How I Used AI Tools in Development

* **Workflow:** Used **Cursor (Grok Builder)** to rapidly scaffold the FastAPI boilerplate, Tailwind UI layout, and `Dockerfile`.
* **Human Review & Overrides:** Rather than accepting generated code blindly, I defined the API contracts and folder boundaries first, caught and fixed deprecated/unavailable model IDs (`404` / `503` handling), tuned the cosine distance refusal threshold, enforced prompt-injection guardrails, and extended the pipeline to support Office formats and document deletion.

---

## h. What I Would Do Differently With More Time

1. **Hybrid Retrieval & Table-Aware Parsing:** Combine BM25 keyword search with vector similarity and add layout-aware table extraction for dense financial statements.
2. **Offline Evaluation Harness:** Build a golden Q&A benchmark dataset to measure retrieval recall and answer faithfulness automatically before changing prompts or chunking parameters.
3. **Resilience & UX:** Add exponential-backoff retries for transient LLM `503` spikes and SSE streaming responses in the UI.

---

## Screenshots

*(Place 2–3 screenshots of your running application inside a `screenshots/` folder and update the paths below)*

* `screenshots/demo-citations.png` — Grounded answer with expandable page-level citations
* `screenshots/demo-guardrail.png` — Off-topic query blocked by the refusal guardrail
