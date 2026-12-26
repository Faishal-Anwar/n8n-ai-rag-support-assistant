#!/usr/bin/env python3
"""Programmatic n8n Workflow Builder for the Enterprise AI RAG Knowledge & Support Assistant."""

import json
from pathlib import Path

OUT_DIR = Path(__file__).resolve().parent.parent / "workflows"
OUT_DIR.mkdir(parents=True, exist_ok=True)


def sticky(uid, name, content, x, y, w, h, color):
    return {"parameters": {"content": content, "height": h, "width": w, "color": color}, "id": uid, "name": name, "type": "n8n-nodes-base.stickyNote", "typeVersion": 1, "position": [x, y]}


def code_node(uid, name, js_code, x, y):
    return {"parameters": {"jsCode": js_code}, "id": uid, "name": name, "type": "n8n-nodes-base.code", "typeVersion": 2, "position": [x, y]}


def http_post(uid, name, url, body_expr, x, y):
    return {
        "parameters": {"method": "POST", "url": url, "sendBody": True, "specifyBody": "json", "jsonBody": body_expr, "options": {"timeout": 25000}},
        "id": uid, "name": name, "type": "n8n-nodes-base.httpRequest", "typeVersion": 4.2, "position": [x, y],
    }


def build_error_workflow():
    return {
        "id": "ragops-error-handler-v1",
        "name": "02 — RAG Support Global Error Handler",
        "nodes": [
            sticky("r-err-st", "Global Error Handler", "## RAG Pipeline Error Handler\nLogs failures to PostgreSQL and alerts Support Ops immediately.", 160, 120, 860, 300, 3),
            {"parameters": {}, "id": "r-err-trig", "name": "Error Trigger", "type": "n8n-nodes-base.errorTrigger", "typeVersion": 1, "position": [220, 260]},
            code_node("r-err-fmt", "Format Error", "const d=$input.first().json||{}; return [{json:{workflow_name:(d.workflow||{}).name||'RAG Assistant',execution_id:String((d.execution||{}).id||'n/a'),failed_node:(d.execution||{}).lastNodeExecuted||'Unknown',error_message:((d.execution||{}).error||{}).message||'Unhandled'}}];", 470, 260),
            http_post("r-err-post", "Log Error & Notify", "http://rag-app:8092/internal/log-error", "={{ JSON.stringify($json) }}", 740, 260),
        ],
        "connections": {
            "Error Trigger": {"main": [[{"node": "Format Error", "type": "main", "index": 0}]]},
            "Format Error": {"main": [[{"node": "Log Error & Notify", "type": "main", "index": 0}]]},
        },
        "active": False, "settings": {"executionOrder": "v1"}, "tags": [],
    }


def build_main_workflow():
    sanitize_js = r"""const raw = $input.first().json || {};
const b = (raw.body && typeof raw.body === 'object') ? raw.body : raw;
const q = String(b.question || '').trim();
const userEmail = String(b.user_email || 'customer@client.io').trim().toLowerCase();
const channel = String(b.channel || 'web_widget').trim().toLowerCase();
const valid = q.length >= 4;
const riskPattern = /(human|manager|agent|chargeback|lawsuit|legal|fraud|delete all)/i;
return [{ json: { valid, question: q, user_email: userEmail, channel, force_human: riskPattern.test(q) } }];"""

    gate_js = r"""const req = $('Validate & Detect Risk').first().json;
const ret = $input.first().json || {};
const conf = Number(ret.top_confidence) || 0;
const matches = Array.isArray(ret.matches) ? ret.matches : [];
const shouldEscalate = req.force_human || conf < 0.42 || matches.length === 0;
let reason = '';
if (req.force_human) reason = 'Explicit human / high-risk billing escalation requested';
else if (conf < 0.42 || matches.length === 0) reason = `Low KB confidence (${conf.toFixed(2)} < 0.42 threshold) — hallucination blocked`;
return [{ json: { ...req, top_confidence: conf, matches, should_escalate: shouldEscalate, escalation_reason: reason } }];"""

    nodes = [
        sticky("s1", "Stage 1: Intake & Risk Gate", "## 1. Question Intake & Risk Detection\nValidates inbound support queries and flags high-risk / human-agent requests upfront.", 120, 80, 920, 480, 5),
        sticky("s2", "Stage 2: Hybrid KB Retrieval", "## 2. Hybrid PostgreSQL Retrieval & Confidence Gate\nScores indexed PDF/SOP chunks and enforces a 0.42 confidence threshold to block AI hallucinations.", 1080, 80, 760, 480, 4),
        sticky("s3", "Stage 3: Grounded Synthesis vs Escalation", "## 3. Grounded Citations vs Human Escalation\nHigh-confidence answers include exact [Doc, p.X] citations; low-confidence or high-risk tickets escalate to human support.", 1880, 80, 1140, 480, 6),

        {"parameters": {"httpMethod": "POST", "path": "rag-ask", "responseMode": "responseNode", "options": {}}, "id": "r-wh", "name": "Webhook: Support Query", "type": "n8n-nodes-base.webhook", "typeVersion": 2, "webhookId": "rag-ask-v1", "position": [180, 280]},
        code_node("r-val", "Validate & Detect Risk", sanitize_js, 430, 280),
        {
            "parameters": {"conditions": {"options": {"caseSensitive": True, "leftValue": "", "typeValidation": "strict"}, "conditions": [{"id": "cv", "leftValue": "={{ $json.valid }}", "rightValue": True, "operator": {"type": "boolean", "operation": "equals"}}], "combinator": "and"}, "options": {}},
            "id": "r-if-val", "name": "Valid Question?", "type": "n8n-nodes-base.if", "typeVersion": 2, "position": [680, 280],
        },
        {"parameters": {"respondWith": "json", "responseBody": "={{ JSON.stringify({ status: 'rejected', error: 'Question must be at least 4 characters.' }) }}", "options": {"responseCode": 400}}, "id": "r-400", "name": "Respond 400 Invalid", "type": "n8n-nodes-base.respondToWebhook", "typeVersion": 1.1, "position": [900, 430]},

        http_post("r-ret", "Hybrid KB Retrieval", "http://rag-app:8092/internal/retrieve", "={{ JSON.stringify({ question: $json.question }) }}", 1140, 240),
        code_node("r-gate", "Confidence & Abstention Gate", gate_js, 1410, 240),
        {
            "parameters": {"conditions": {"options": {"caseSensitive": True, "leftValue": "", "typeValidation": "strict"}, "conditions": [{"id": "ce", "leftValue": "={{ $json.should_escalate }}", "rightValue": True, "operator": {"type": "boolean", "operation": "equals"}}], "combinator": "and"}, "options": {}},
            "id": "r-if-esc", "name": "Escalate to Human?", "type": "n8n-nodes-base.if", "typeVersion": 2, "position": [1660, 240],
        },

        # Grounded Answer Branch
        http_post("r-syn", "Synthesize Cited Answer", "http://rag-app:8092/internal/synthesize", "={{ JSON.stringify({ question: $json.question, matches: $json.matches, top_confidence: $json.top_confidence }) }}", 1960, 170),
        http_post("r-log-ok", "Log Grounded Resolution", "http://rag-app:8092/internal/log-and-escalate", "={{ JSON.stringify({ user_email: $('Confidence & Abstention Gate').first().json.user_email, channel: $('Confidence & Abstention Gate').first().json.channel, question: $('Confidence & Abstention Gate').first().json.question, answer: $json.answer, confidence: $json.confidence, resolution_status: 'ANSWERED_GROUNDED', citations: $json.citations, synthesis_mode: $json.synthesis_mode }) }}", 2240, 170),
        {"parameters": {"respondWith": "json", "responseBody": "={{ JSON.stringify({ status: 'ANSWERED_GROUNDED', query_id: $json.query_id, confidence: $('Synthesize Cited Answer').first().json.confidence, answer: $('Synthesize Cited Answer').first().json.answer, citations: $('Synthesize Cited Answer').first().json.citations }) }}", "options": {"responseCode": 200}}, "id": "r-resp-ok", "name": "Respond 200 Grounded", "type": "n8n-nodes-base.respondToWebhook", "typeVersion": 1.1, "position": [2540, 170]},

        # Human Escalation Branch
        http_post("r-log-esc", "Create Ticket & Alert Human", "http://rag-app:8092/internal/log-and-escalate", "={{ JSON.stringify({ user_email: $json.user_email, channel: $json.channel, question: $json.question, answer: 'I do not have enough verified policy evidence to answer this accurately—or it requires specialist review. I have escalated your request to our human support team with full context.', confidence: $json.top_confidence, resolution_status: 'ESCALATED_HUMAN', citations: [], escalation_reason: $json.escalation_reason, synthesis_mode: 'abstention_guard' }) }}", 1960, 360),
        {"parameters": {"respondWith": "json", "responseBody": "={{ JSON.stringify({ status: 'ESCALATED_HUMAN', ticket_id: $json.query_id, confidence: $('Confidence & Abstention Gate').first().json.top_confidence, escalation_reason: $('Confidence & Abstention Gate').first().json.escalation_reason, escalation_alert_sent: $json.escalation_alert_sent, answer: 'I have escalated your request to our human support team with full context.' }) }}", "options": {"responseCode": 200}}, "id": "r-resp-esc", "name": "Respond 200 Escalated", "type": "n8n-nodes-base.respondToWebhook", "typeVersion": 1.1, "position": [2280, 360]},
    ]

    connections = {
        "Webhook: Support Query": {"main": [[{"node": "Validate & Detect Risk", "type": "main", "index": 0}]]},
        "Validate & Detect Risk": {"main": [[{"node": "Valid Question?", "type": "main", "index": 0}]]},
        "Valid Question?": {"main": [[{"node": "Hybrid KB Retrieval", "type": "main", "index": 0}], [{"node": "Respond 400 Invalid", "type": "main", "index": 0}]]},
        "Hybrid KB Retrieval": {"main": [[{"node": "Confidence & Abstention Gate", "type": "main", "index": 0}]]},
        "Confidence & Abstention Gate": {"main": [[{"node": "Escalate to Human?", "type": "main", "index": 0}]]},
        "Escalate to Human?": {"main": [[{"node": "Create Ticket & Alert Human", "type": "main", "index": 0}], [{"node": "Synthesize Cited Answer", "type": "main", "index": 0}]]},
        "Synthesize Cited Answer": {"main": [[{"node": "Log Grounded Resolution", "type": "main", "index": 0}]]},
        "Log Grounded Resolution": {"main": [[{"node": "Respond 200 Grounded", "type": "main", "index": 0}]]},
        "Create Ticket & Alert Human": {"main": [[{"node": "Respond 200 Escalated", "type": "main", "index": 0}]]},
    }

    return {
        "id": "ragops-main-pipeline-v1",
        "name": "01 — Enterprise AI RAG Support & Escalation Assistant",
        "nodes": nodes, "connections": connections, "active": False,
        "settings": {"executionOrder": "v1", "errorWorkflow": "ragops-error-handler-v1"}, "tags": [],
    }


def main():
    w1, w2 = build_main_workflow(), build_error_workflow()
    (OUT_DIR / "01_ai_rag_support_assistant.json").write_text(json.dumps(w1, indent=2), encoding="utf-8")
    (OUT_DIR / "02_rag_error_handler.json").write_text(json.dumps(w2, indent=2), encoding="utf-8")
    print(f"Generated RAG workflows ({len(w1['nodes'])} + {len(w2['nodes'])} nodes)")


if __name__ == "__main__":
    main()
