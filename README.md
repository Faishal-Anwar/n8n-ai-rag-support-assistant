# Enterprise AI RAG Knowledge & Support Assistant (n8n + Docker + PostgreSQL)

![Self-Hosted n8n](https://img.shields.io/badge/n8n-Self--Hosted%20Docker-ea4b71?style=flat-square&logo=n8n&logoColor=white)
![PostgreSQL 16](https://img.shields.io/badge/PostgreSQL-16-4169e1?style=flat-square&logo=postgresql&logoColor=white)
![FastAPI + pypdf](https://img.shields.io/badge/Python%203.12-FastAPI%20%2B%20pypdf-009688?style=flat-square&logo=python&logoColor=white)
![E2E Verified](https://img.shields.io/badge/E2E%20RAG%20Tests-7%2F7%20Passing-10b981?style=flat-square)
![License: MIT](https://img.shields.io/badge/License-MIT-38bdf8?style=flat-square)

A production-ready, self-hosted **Retrieval-Augmented Generation (RAG) Support Assistant** orchestrated with **n8n**, **PostgreSQL**, **FastAPI**, and **SMTP/Slack escalation alerts**. Unlike fragile chatbots that fabricate refund policies, this pipeline enforces **mandatory page-level source citations**, a **confidence-based abstention gate**, and **instant human escalation** for low-confidence or high-risk billing/legal queries.

![Cover](docs/portfolio_06_rag_cover.png)

---

## Key Capabilities
1. **PDF & Policy Knowledge Ingestion (`POST /api/ingest`):** Parses real `.pdf`, `.txt`, and `.md` SOPs into page-numbered chunks indexed in PostgreSQL (`kb_documents`, `kb_chunks`).
2. **Hybrid Lexical + Cosine Retrieval:** Scores query tokens against indexed company documents using IDF-weighted coverage + cosine similarity (pluggable to OpenAI embeddings / `pgvector` via `.env`).
3. **Strict Confidence & Abstention Gate (Hallucination Prevention):**
   - Queries scoring **≥ 0.42** with clean risk signals generate strictly grounded answers citing exact `[Document, p.X]` sources.
   - Queries scoring **< 0.42** (out-of-scope questions) or containing high-risk triggers (*human, manager, chargeback, legal, fraud*) **refuse to hallucinate**, create a tracked support ticket in PostgreSQL, and fire an immediate **Human Handoff Alert** (Email / Slack / Telegram).
4. **Full Audit Trail & Global Error Handler:** Every grounded answer, citation list, confidence score, and escalation reason is persisted in `support_queries` alongside a dedicated n8n Error Trigger workflow.

![Architecture & Live Proof](docs/portfolio_06_rag_detail_en.png)

---

## Quick Start

```bash
cp .env.example .env
python3 tools/build_workflows.py
docker compose up -d --build
```

Import and publish both workflows in n8n:

```bash
docker exec ragops-n8n n8n import:workflow --input=/workflows/02_rag_error_handler.json
docker exec ragops-n8n n8n import:workflow --input=/workflows/01_ai_rag_support_assistant.json
docker exec ragops-n8n n8n publish:workflow --id=ragops-error-handler-v1
docker exec ragops-n8n n8n publish:workflow --id=ragops-main-pipeline-v1
docker restart ragops-n8n
```

Run the 7-assertion end-to-end verification suite:

```bash
python3 tests/test_pipeline.py
```

Live local ports:
- **RAG Support Console:** `http://localhost:8092`
- **n8n Canvas:** `http://localhost:5682`
- **Mailpit Escalation Inbox:** `http://localhost:8028`
