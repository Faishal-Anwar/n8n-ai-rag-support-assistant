import io
import json
import math
import os
import re
import smtplib
import time
from collections import Counter
from datetime import datetime, timezone
from email.message import EmailMessage
from pathlib import Path
from typing import Any

import httpx
import psycopg
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import HTMLResponse
from psycopg.rows import dict_row
from pypdf import PdfReader

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://rag_ops_user:rag_ops_secure_pass@postgres:5432/rag_ops",
)
N8N_WEBHOOK_URL = os.getenv("N8N_WEBHOOK_URL", "http://n8n:5678/webhook/rag-ask")

LLM_API_URL = os.getenv("LLM_API_URL", "https://api.openai.com/v1/chat/completions")
LLM_API_KEY = os.getenv("LLM_API_KEY", "").strip()
LLM_MODEL = os.getenv("LLM_MODEL", "gpt-4o-mini")
LLM_TIMEOUT_SECONDS = float(os.getenv("LLM_TIMEOUT_SECONDS", "25"))

SMTP_HOST = os.getenv("SMTP_HOST", "mailpit")
SMTP_PORT = int(os.getenv("SMTP_PORT", "1025"))
SMTP_USER = os.getenv("SMTP_USER", "").strip()
SMTP_PASS = os.getenv("SMTP_PASS", "").strip()
SMTP_FROM = os.getenv("SMTP_FROM", "support-ai@faishal-ragops.local")
ESCALATION_ALERT_EMAIL = os.getenv(
    "ESCALATION_ALERT_EMAIL", "human-support@faishal-ragops.local"
)
SLACK_WEBHOOK_URL = os.getenv("SLACK_WEBHOOK_URL", "").strip()
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "").strip()

STOPWORDS = {
    "the", "a", "an", "and", "or", "for", "to", "of", "in", "on", "at", "is", "are",
    "was", "were", "be", "been", "with", "how", "what", "when", "where", "do", "does",
    "can", "i", "we", "you", "your", "our", "it", "this", "that", "from", "by", "as",
    "if", "my", "me", "about", "please", "tell",
}

SEED_DOCS = [
    {
        "title": "Enterprise_SLA_and_Refund_Policy.pdf",
        "category": "billing_policy",
        "pages": [
            (1, "Refund Policy: All annual and monthly SaaS plans include a 14-day full money-back guarantee from the initial invoice date. Requests submitted after day 14 are eligible for prorated account credit only, never cash refunds. Enterprise custom onboarding fees are non-refundable once kickoff begins."),
            (2, "Support SLA Tiers: Production outages (Severity 1) receive a guaranteed 15-minute initial response time 24/7. High-priority workflow failures (Severity 2) receive a 2-hour response SLA. Standard technical questions (Severity 3) are answered within 1 business day."),
        ],
    },
    {
        "title": "Security_and_Data_Ownership_SOP.pdf",
        "category": "security",
        "pages": [
            (1, "Data Ownership & Self-Hosting: Clients retain 100% ownership of all source code, n8n workflows, PostgreSQL databases, and API credentials. Self-hosted Docker deployments keep all customer documents inside the client's private VPC with zero third-party model training on private data."),
            (2, "Access Controls & Encryption: Webhook endpoints enforce HTTPS TLS 1.3 and X-Webhook-Secret header authentication. API keys are stored exclusively in environment variables (.env) or secret managers and are never committed to Git repositories."),
        ],
    },
    {
        "title": "API_Integration_and_Migration_Guide.pdf",
        "category": "engineering",
        "pages": [
            (1, "Zapier and Make Migration: Existing Zapier Zaps and Make scenarios can be migrated to self-hosted n8n in Docker within 3 to 5 business days. Typical recurring SaaS savings range from 70% to 90% when moving high-volume workflows to a $6-$12/month VPS."),
            (2, "Supported Integrations: Native connectors and REST webhook adapters support HubSpot, GoHighLevel, Airtable, PostgreSQL, Google Sheets, Slack, Telegram, WhatsApp Business Cloud API, and OpenAI / Claude / Gemini APIs."),
        ],
    },
]

app = FastAPI(title="Enterprise AI RAG Knowledge & Support Assistant", version="1.0.0")
TEMPLATE_PATH = Path(__file__).parent / "templates" / "dashboard.html"


def get_conn():
    return psycopg.connect(DATABASE_URL, row_factory=dict_row)


def tokenize(text: str) -> list[str]:
    words = re.findall(r"[a-z0-9]{2,}", text.lower())
    return [w for w in words if w not in STOPWORDS]


def send_smtp_email(to_email: str, subject: str, body: str) -> bool:
    msg = EmailMessage()
    msg["From"] = SMTP_FROM
    msg["To"] = to_email
    msg["Subject"] = subject
    msg.set_content(body)
    with smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=10) as server:
        if SMTP_USER and SMTP_PASS:
            server.starttls()
            server.login(SMTP_USER, SMTP_PASS)
        server.send_message(msg)
    return True


def seed_default_kb():
    with get_conn() as conn:
        count = conn.execute("SELECT COUNT(*)::int AS c FROM kb_documents").fetchone()["c"]
        if count > 0:
            return
        for doc in SEED_DOCS:
            row = conn.execute(
                "INSERT INTO kb_documents (title, category, page_count, chunk_count) VALUES (%s, %s, %s, %s) RETURNING id",
                (doc["title"], doc["category"], len(doc["pages"]), len(doc["pages"])),
            ).fetchone()
            for idx, (page_num, content) in enumerate(doc["pages"]):
                toks = tokenize(content)
                conn.execute(
                    "INSERT INTO kb_chunks (document_id, doc_title, page_number, chunk_index, content, tokens) VALUES (%s, %s, %s, %s, %s, %s::jsonb)",
                    (row["id"], doc["title"], page_num, idx, content, json.dumps(toks)),
                )
        conn.commit()


@app.on_event("startup")
def startup():
    for _ in range(10):
        try:
            seed_default_kb()
            break
        except Exception:
            time.sleep(1)


@app.get("/health")
def health():
    with get_conn() as conn:
        conn.execute("SELECT 1")
    return {"status": "ok", "service": "ragops-app"}


@app.get("/", response_class=HTMLResponse)
def dashboard():
    return TEMPLATE_PATH.read_text(encoding="utf-8")


@app.get("/api/overview")
def api_overview():
    with get_conn() as conn:
        doc_count = conn.execute("SELECT COUNT(*)::int AS c FROM kb_documents").fetchone()["c"]
        chunk_count = conn.execute("SELECT COUNT(*)::int AS c FROM kb_chunks").fetchone()["c"]
        qstats = conn.execute(
            """
            SELECT
                COUNT(*)::int AS total_queries,
                COUNT(*) FILTER (WHERE resolution_status = 'ANSWERED_GROUNDED')::int AS answered_count,
                COUNT(*) FILTER (WHERE resolution_status = 'ESCALATED_HUMAN')::int AS escalated_count,
                COALESCE(ROUND(AVG(confidence), 2), 0)::float AS avg_confidence
            FROM support_queries
            """
        ).fetchone()
        err_count = conn.execute("SELECT COUNT(*)::int AS c FROM workflow_errors").fetchone()["c"]
        docs = conn.execute("SELECT id, title, category, page_count, chunk_count, created_at FROM kb_documents ORDER BY id ASC").fetchall()
        queries = conn.execute(
            """
            SELECT id, user_email, channel, question, answer, confidence,
                   resolution_status, citations, escalation_reason, synthesis_mode, created_at
            FROM support_queries
            ORDER BY created_at DESC
            LIMIT 20
            """
        ).fetchall()

    return {
        "stats": {
            "doc_count": doc_count,
            "chunk_count": chunk_count,
            "error_count": err_count,
            **qstats,
        },
        "docs": docs,
        "queries": queries,
        "llm_mode": f"OpenAI Live ({LLM_MODEL})" if LLM_API_KEY else "OpenAI / Grounded Synthesis Fallback",
    }


@app.post("/api/ingest")
async def api_ingest(file: UploadFile = File(...)):
    raw = await file.read()
    filename = file.filename or "uploaded_doc.txt"
    pages = []
    if filename.lower().endswith(".pdf"):
        reader = PdfReader(io.BytesIO(raw))
        for i, p in enumerate(reader.pages, start=1):
            t = (p.extract_text() or "").strip()
            if t:
                pages.append((i, t))
    else:
        text = raw.decode("utf-8", errors="ignore").strip()
        if text:
            # split into ~600-char chunks
            for i in range(0, len(text), 600):
                pages.append((i // 600 + 1, text[i : i + 650]))

    if not pages:
        raise HTTPException(status_code=400, detail="Document contains no extractable text")

    with get_conn() as conn:
        doc = conn.execute(
            """
            INSERT INTO kb_documents (title, category, page_count, chunk_count)
            VALUES (%s, 'uploaded', %s, %s)
            ON CONFLICT (title) DO UPDATE SET page_count = EXCLUDED.page_count, chunk_count = EXCLUDED.chunk_count
            RETURNING id
            """,
            (filename, len(pages), len(pages)),
        ).fetchone()
        conn.execute("DELETE FROM kb_chunks WHERE document_id = %s", (doc["id"],))
        for idx, (pnum, content) in enumerate(pages):
            conn.execute(
                "INSERT INTO kb_chunks (document_id, doc_title, page_number, chunk_index, content, tokens) VALUES (%s, %s, %s, %s, %s, %s::jsonb)",
                (doc["id"], filename, pnum, idx, content, json.dumps(tokenize(content))),
            )
        conn.commit()
    return {"ingested": True, "filename": filename, "chunks": len(pages)}


@app.post("/api/ask")
async def api_ask(payload: dict[str, Any]):
    t0 = time.perf_counter()
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(N8N_WEBHOOK_URL, json=payload)
            elapsed_ms = round((time.perf_counter() - t0) * 1000, 1)
            try:
                body = resp.json()
            except Exception:
                body = {"raw": resp.text}
            return {"http_status": resp.status_code, "elapsed_ms": elapsed_ms, "n8n_response": body}
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Failed to reach n8n webhook: {exc}")


# ==============================================================================
# Internal Endpoints Called by n8n RAG Workflow
# ==============================================================================


@app.post("/internal/retrieve")
def internal_retrieve(payload: dict[str, Any]):
    question = str(payload.get("question") or "").strip()
    q_tokens = tokenize(question)
    q_counts = Counter(q_tokens)

    with get_conn() as conn:
        chunks = conn.execute("SELECT id, doc_title, page_number, content, tokens FROM kb_chunks").fetchall()

    if not chunks or not q_tokens:
        return {"question": question, "top_confidence": 0.0, "matches": []}

    # Compute IDF across chunks for clean hybrid BM25/TF-IDF cosine scoring
    n_docs = len(chunks)
    df: Counter[str] = Counter()
    for ch in chunks:
        for t in set(ch["tokens"]):
            df[t] += 1

    scored = []
    q_set = set(q_tokens)
    for ch in chunks:
        c_tokens = ch["tokens"]
        if not c_tokens:
            continue
        c_counts = Counter(c_tokens)
        overlap = q_set.intersection(c_counts.keys())
        if not overlap:
            continue

        # Weighted IDF overlap + cosine blend
        idf_hit = sum(math.log((n_docs + 1) / (df[t] + 0.5)) + 1.0 for t in overlap)
        idf_total = sum(math.log((n_docs + 1) / (df.get(t, 0) + 0.5)) + 1.0 for t in q_set)
        coverage = idf_hit / max(idf_total, 1e-6)

        dot = sum(q_counts[t] * c_counts[t] for t in overlap)
        q_norm = math.sqrt(sum(v * v for v in q_counts.values()))
        c_norm = math.sqrt(sum(v * v for v in c_counts.values()))
        cosine = dot / max(q_norm * c_norm, 1e-6)

        # Hybrid score boosted cleanly when strong keyword coverage exists
        score = round(min(0.99, 0.72 * coverage + 0.45 * cosine), 3)
        scored.append(
            {
                "chunk_id": ch["id"],
                "doc_title": ch["doc_title"],
                "page_number": ch["page_number"],
                "content": ch["content"],
                "score": score,
            }
        )

    scored.sort(key=lambda x: x["score"], reverse=True)
    top = scored[:3]
    top_conf = top[0]["score"] if top else 0.0
    return {"question": question, "top_confidence": top_conf, "matches": top}


@app.post("/internal/synthesize")
async def internal_synthesize(payload: dict[str, Any]):
    question = str(payload.get("question") or "")
    matches = payload.get("matches") or []
    top_conf = float(payload.get("top_confidence") or 0.0)
    citations = [f"{m['doc_title']} (p.{m['page_number']})" for m in matches[:2]]

    if LLM_API_KEY and matches:
        context = "\n\n".join(
            f"[{m['doc_title']}, p.{m['page_number']}]: {m['content']}" for m in matches
        )
        req_body = {
            "model": LLM_MODEL,
            "temperature": 0.1,
            "messages": [
                {
                    "role": "system",
                    "content": "Answer ONLY from the provided policy excerpts. Always include exact [Document, p.X] citations. Never fabricate facts.",
                },
                {"role": "user", "content": f"Context:\n{context}\n\nQuestion: {question}"},
            ],
        }
        try:
            async with httpx.AsyncClient(timeout=LLM_TIMEOUT_SECONDS) as client:
                r = await client.post(
                    LLM_API_URL,
                    headers={"Authorization": f"Bearer {LLM_API_KEY}", "Content-Type": "application/json"},
                    json=req_body,
                )
                r.raise_for_status()
                ans = r.json()["choices"][0]["message"]["content"].strip()
                return {
                    "answer": ans,
                    "citations": citations,
                    "confidence": top_conf,
                    "synthesis_mode": f"llm:{LLM_MODEL}",
                }
        except Exception:
            pass

    # Strictly grounded extractive synthesis (zero hallucination!)
    primary = matches[0]
    ans = f"{primary['content']} [Source: {primary['doc_title']}, p.{primary['page_number']}]"
    return {
        "answer": ans,
        "citations": citations,
        "confidence": top_conf,
        "synthesis_mode": "grounded_extractive",
    }


@app.post("/internal/log-and-escalate")
async def internal_log_and_escalate(payload: dict[str, Any]):
    user_email = str(payload.get("user_email") or "customer@client.io")
    channel = str(payload.get("channel") or "web_widget")
    question = str(payload.get("question") or "")
    answer = str(payload.get("answer") or "")
    confidence = float(payload.get("confidence") or 0.0)
    status = str(payload.get("resolution_status") or "ANSWERED_GROUNDED")
    citations = payload.get("citations") or []
    reason = str(payload.get("escalation_reason") or "")
    mode = str(payload.get("synthesis_mode") or "grounded_extractive")

    with get_conn() as conn:
        row = conn.execute(
            """
            INSERT INTO support_queries (
                user_email, channel, question, answer, confidence,
                resolution_status, citations, escalation_reason, synthesis_mode
            ) VALUES (%s, %s, %s, %s, %s, %s, %s::jsonb, %s, %s)
            RETURNING id, resolution_status, confidence
            """,
            (user_email, channel, question, answer, confidence, status, json.dumps(citations), reason, mode),
        ).fetchone()
        conn.commit()

    escalated_alert = False
    if status == "ESCALATED_HUMAN":
        subject = f"[HUMAN ESCALATION #{row['id']}] {reason} — {user_email}"
        body = (
            f"AI RAG SUPPORT — HUMAN HANDOFF REQUIRED\n"
            f"=======================================\n"
            f"Ticket ID:  #{row['id']}\n"
            f"Customer:   {user_email} ({channel})\n"
            f"Confidence: {confidence:.2f}\n"
            f"Reason:     {reason}\n\n"
            f"Question:\n{question}\n\n"
            f"AI Abstention Reply Sent to User:\n{answer}\n"
        )
        send_smtp_email(ESCALATION_ALERT_EMAIL, subject, body)
        escalated_alert = True

        if SLACK_WEBHOOK_URL:
            try:
                async with httpx.AsyncClient(timeout=8.0) as client:
                    await client.post(SLACK_WEBHOOK_URL, json={"text": body})
            except Exception:
                pass

    return {"query_id": row["id"], "resolution_status": row["resolution_status"], "escalation_alert_sent": escalated_alert}


@app.post("/internal/log-error")
def internal_log_error(payload: dict[str, Any]):
    wf_name = str(payload.get("workflow_name", "AI RAG Support Assistant"))
    exec_id = str(payload.get("execution_id", "n/a"))
    failed_node = str(payload.get("failed_node", "Unknown Node"))
    err_msg = str(payload.get("error_message", "Unhandled error"))
    alert_sent = False
    try:
        send_smtp_email(ESCALATION_ALERT_EMAIL, f"[n8n ERROR] {wf_name} — {failed_node}", f"{err_msg} (Exec {exec_id})")
        alert_sent = True
    except Exception:
        pass
    with get_conn() as conn:
        conn.execute(
            "INSERT INTO workflow_errors (workflow_name, execution_id, failed_node, error_message, alert_sent) VALUES (%s, %s, %s, %s, %s)",
            (wf_name, exec_id, failed_node, err_msg, alert_sent),
        )
        conn.commit()
    return {"logged": True}
