#!/usr/bin/env python3
"""End-to-end verification suite for the Enterprise AI RAG Knowledge & Support Assistant."""

import json
import sys
import urllib.request

ASK_URL = "http://127.0.0.1:8092/api/ask"
OVERVIEW_URL = "http://127.0.0.1:8092/api/overview"
MAILPIT_URL = "http://127.0.0.1:8028/api/v1/messages"


def post_json(url, payload):
    req = urllib.request.Request(url, data=json.dumps(payload).encode("utf-8"), headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=25) as r:
        return r.status, json.loads(r.read().decode("utf-8"))


def get_json(url):
    with urllib.request.urlopen(url, timeout=15) as r:
        return r.status, json.loads(r.read().decode("utf-8"))


def main():
    print("Running 6 end-to-end live RAG support tests through n8n...")

    # 1. Grounded Refund Policy Query
    _, r1 = post_json(ASK_URL, {"user_email": "maya@acme-ops.io", "channel": "web_widget", "question": "What is your refund policy after 14 days on an annual plan?"})
    print("1. Refund Query:   ", r1["http_status"], r1["n8n_response"]["status"], r1["n8n_response"].get("citations"))
    assert r1["http_status"] == 200 and r1["n8n_response"]["status"] == "ANSWERED_GROUNDED" and len(r1["n8n_response"]["citations"]) >= 1

    # 2. Grounded Sev-1 SLA Query
    _, r2 = post_json(ASK_URL, {"user_email": "cto@fintechcore.com", "channel": "slack_bot", "question": "What is the guaranteed response time SLA for Severity 1 production outages?"})
    print("2. SLA Query:      ", r2["http_status"], r2["n8n_response"]["status"], r2["n8n_response"].get("citations"))
    assert r2["http_status"] == 200 and r2["n8n_response"]["status"] == "ANSWERED_GROUNDED" and "15-minute" in r2["n8n_response"]["answer"]

    # 3. Grounded Security/Docker Query
    _, r3 = post_json(ASK_URL, {"user_email": "sec@novaclinics.com", "channel": "web_widget", "question": "Who owns our n8n workflows and PostgreSQL data in a self-hosted Docker setup?"})
    print("3. Security Query: ", r3["http_status"], r3["n8n_response"]["status"], r3["n8n_response"].get("citations"))
    assert r3["http_status"] == 200 and r3["n8n_response"]["status"] == "ANSWERED_GROUNDED"

    # 4. Out-of-Scope Abstention Guard (Blocks Hallucination -> Escalates!)
    _, r4 = post_json(ASK_URL, {"user_email": "curious@startup.co", "channel": "whatsapp", "question": "Do you offer helicopter shipping to Antarctica for hardware servers?"})
    print("4. Abstention Guard:", r4["http_status"], r4["n8n_response"]["status"], r4["n8n_response"].get("escalation_reason"))
    assert r4["http_status"] == 200 and r4["n8n_response"]["status"] == "ESCALATED_HUMAN" and r4["n8n_response"]["escalation_alert_sent"] is True

    # 5. Explicit Human / Chargeback Risk Escalation
    _, r5 = post_json(ASK_URL, {"user_email": "billing@enterprise.io", "channel": "web_widget", "question": "I need to speak to a human manager urgently regarding a billing chargeback."})
    print("5. Human Escalation:", r5["http_status"], r5["n8n_response"]["status"], r5["n8n_response"].get("escalation_reason"))
    assert r5["http_status"] == 200 and r5["n8n_response"]["status"] == "ESCALATED_HUMAN"

    # 6. Invalid Empty Query (HTTP 400) + Verify Postgres & Mailpit Alerts
    _, r6 = post_json(ASK_URL, {"user_email": "bad@test.io", "question": "hi"})
    print("6. Invalid Guard:  ", r6["http_status"], r6["n8n_response"])
    assert r6["http_status"] == 400

    _, ov = get_json(OVERVIEW_URL)
    _, mp = get_json(MAILPIT_URL)
    print("7. Overview & Mailpit:", ov["stats"], f"| Mailpit escalation emails: {mp.get('total', 0)}")
    assert ov["stats"]["answered_count"] >= 3 and ov["stats"]["escalated_count"] >= 2 and mp.get("total", 0) >= 2
    print("\nALL 7 END-TO-END RAG ASSERTIONS PASSED!")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"TEST FAILED: {exc}", file=sys.stderr)
        sys.exit(1)
