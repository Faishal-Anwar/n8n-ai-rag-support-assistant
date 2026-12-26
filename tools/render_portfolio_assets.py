#!/usr/bin/env python3
"""Render unified Dark-Studio 4:3 (1600x1200) Upwork Portfolio visuals for Project #3 (AI RAG Support Assistant)."""

import base64
import shutil
import subprocess
from pathlib import Path

PROJ = Path(__file__).resolve().parent.parent
DOCS = PROJ / "docs"
PORTFOLIO_DIR = Path("/home/faishal-anwar/kerjaan/brand-assets/upwork-portfolio")
PORTFOLIO_DIR.mkdir(parents=True, exist_ok=True)

dash_b64 = base64.b64encode((DOCS / "live_dashboard.png").read_bytes()).decode("ascii")

COVER_HTML = f"""<!DOCTYPE html><html lang="en"><head><meta charset="UTF-8"><style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{
    width: 1600px; height: 1200px; overflow: hidden;
    font-family: 'Inter', system-ui, sans-serif;
    background: radial-gradient(circle at 14% 12%, rgba(168,85,247,0.22), transparent 40%),
                radial-gradient(circle at 88% 16%, rgba(56,189,248,0.18), transparent 38%),
                linear-gradient(160deg, #070b14 0%, #0b1222 55%, #070c17 100%);
    color: #eef4fc; padding: 52px 64px 46px; display: flex; flex-direction: column; justify-content: space-between;
  }}
  .top {{ display: flex; justify-content: space-between; align-items: flex-start; gap: 24px; }}
  .eyebrow {{ display: inline-flex; font-size: 14.5px; font-weight: 700; letter-spacing: .1em; text-transform: uppercase; color: #d8b4fe; background: rgba(168,85,247,.14); border: 1px solid rgba(168,85,247,.42); padding: 8px 18px; border-radius: 999px; margin-bottom: 16px; }}
  h1 {{ font-size: 46px; font-weight: 800; line-height: 1.08; letter-spacing: -0.03em; }}
  h1 span {{ background: linear-gradient(90deg, #c084fc, #38bdf8); -webkit-background-clip: text; -webkit-text-fill-color: transparent; }}
  .sub {{ font-size: 19.5px; color: #94a3b8; margin-top: 12px; }}
  .stat-pill {{ background: rgba(15,23,42,.88); border: 1px solid rgba(168,85,247,.45); border-radius: 18px; padding: 16px 22px; text-align: right; min-width: 245px; }}
  .stat-pill .big {{ font-size: 34px; font-weight: 800; color: #c084fc; line-height: 1; }}
  .stat-pill .lbl {{ font-size: 13.5px; color: #94a3b8; margin-top: 6px; font-weight: 600; }}
  .frame {{ margin-top: 22px; border-radius: 22px; overflow: hidden; border: 1.5px solid rgba(168,85,247,.38); box-shadow: 0 28px 80px rgba(0,0,0,.65); background: #0a101d; height: 760px; }}
  .frame-bar {{ height: 36px; background: #101828; border-bottom: 1px solid #1e2d47; display: flex; align-items: center; padding: 0 16px; gap: 8px; }}
  .dot {{ width: 11px; height: 11px; border-radius: 50%; }} .r{{background:#fb7185}} .y{{background:#fbbf24}} .g{{background:#34d399}}
  .url {{ margin-left: 14px; font-size: 13px; color: #94a3b8; font-family: ui-monospace, monospace; background: #070b14; padding: 4px 14px; border-radius: 7px; border: 1px solid #1f2e48; }}
  .frame img {{ width: 100%; height: 724px; object-fit: cover; object-position: top center; display: block; }}
  .bottom {{ display: flex; justify-content: space-between; align-items: center; margin-top: 18px; }}
  .tags {{ display: flex; gap: 10px; flex-wrap: nowrap; }}
  .tag {{ font-size: 14px; font-weight: 600; color: #cbd5e1; background: rgba(15,23,42,.9); border: 1px solid #24344f; padding: 8px 14px; border-radius: 10px; white-space: nowrap; }}
  .tag b {{ color: #c084fc; }}
  .sig {{ font-size: 14px; color: #64748b; font-weight: 600; white-space: nowrap; }}
</style></head><body>
  <div class="top">
    <div>
      <div class="eyebrow">● Enterprise RAG &amp; Support AI · Zero-Hallucination Guardrails</div>
      <h1>AI RAG Knowledge &amp; <span>Support Assistant</span></h1>
      <p class="sub">Self-Hosted n8n (Docker) &middot; PostgreSQL PDF Indexing &middot; Page-Level Citations &middot; Confidence Abstention &amp; Human Handoff</p>
    </div>
    <div class="stat-pill">
      <div class="big">100% Cited</div>
      <div class="lbl">Auto Human Escalation<br/>7/7 E2E RAG Tests Passed</div>
    </div>
  </div>
  <div class="frame">
    <div class="frame-bar"><span class="dot r"></span><span class="dot y"></span><span class="dot g"></span><span class="url">self-hosted-docker://ragops-engine &middot; n8n + PostgreSQL KB + Grounded Synthesis</span></div>
    <img src="data:image/png;base64,{dash_b64}" />
  </div>
  <div class="bottom">
    <div class="tags">
      <span class="tag"><b>n8n</b> 15-Node RAG + Error Handler</span>
      <span class="tag"><b>PostgreSQL</b> Indexed PDF Chunks</span>
      <span class="tag"><b>Abstention Gate</b> &lt;0.42 Escalate</span>
      <span class="tag"><b>Slack / Email</b> Human Handoff</span>
    </div>
    <div class="sig">Live Production Demo · 100% Private VPC Ready</div>
  </div>
</body></html>"""

DETAIL_HTML = f"""<!DOCTYPE html><html lang="en"><head><meta charset="UTF-8"><style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{
    width: 1600px; height: 1200px; overflow: hidden;
    font-family: 'Inter', system-ui, sans-serif;
    background: radial-gradient(circle at 12% 10%, rgba(168,85,247,.15), transparent 36%),
                radial-gradient(circle at 88% 88%, rgba(16,185,129,.14), transparent 40%), #070b14;
    color: #e8f0fa; padding: 44px 54px; display: flex; flex-direction: column; justify-content: space-between;
  }}
  .hdr {{ display: flex; justify-content: space-between; align-items: flex-end; padding-bottom: 18px; border-bottom: 1px solid #1c2a42; }}
  .hdr h1 {{ font-size: 33px; font-weight: 800; letter-spacing: -0.02em; }}
  .hdr p {{ font-size: 15px; color: #94a3b8; margin-top: 5px; }}
  .chips {{ display: flex; gap: 10px; }}
  .chip {{ font-size: 13px; font-weight: 700; padding: 6px 14px; border-radius: 999px; background: rgba(168,85,247,.14); border: 1px solid rgba(168,85,247,.42); color: #d8b4fe; }}
  .chip.g {{ background: rgba(16,185,129,.13); border-color: rgba(16,185,129,.38); color: #6ee7b7; }}
  .arch {{ margin-top: 18px; background: #0c1322; border: 1px solid #1e2d48; border-radius: 18px; padding: 20px 22px; }}
  .arch-title {{ font-size: 13px; font-weight: 700; text-transform: uppercase; letter-spacing: .09em; color: #c084fc; margin-bottom: 14px; display: flex; justify-content: space-between; }}
  .stages {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 14px; }}
  .stage {{ background: #10192c; border: 1px solid #223454; border-radius: 14px; padding: 15px 16px; }}
  .stage.s1 {{ border-top: 3px solid #38bdf8; }} .stage.s2 {{ border-top: 3px solid #a855f7; }}
  .stage.s3 {{ border-top: 3px solid #10b981; }} .stage.s4 {{ border-top: 3px solid #f59e0b; }}
  .st-num {{ font-size: 11.5px; font-weight: 800; text-transform: uppercase; color: #94a3b8; margin-bottom: 6px; }}
  .st-name {{ font-size: 16.5px; font-weight: 700; margin-bottom: 10px; color: #f8fafc; }}
  .nodes {{ display: flex; flex-direction: column; gap: 7px; }}
  .node {{ font-size: 12.5px; background: #09101d; border: 1px solid #1f304d; border-radius: 8px; padding: 7px 10px; color: #cbd5e1; display: flex; justify-content: space-between; align-items: center; }}
  .node span.b {{ font-size: 10.5px; font-weight: 700; padding: 2px 7px; border-radius: 5px; background: rgba(56,189,248,.14); color: #7dd3fc; }}
  .node span.b.g {{ background: rgba(16,185,129,.16); color: #34d399; }} .node span.b.a {{ background: rgba(245,158,11,.16); color: #fbbf24; }} .node span.b.r {{ background: rgba(244,63,94,.16); color: #fda4af; }}
  .err-bar {{ margin-top: 12px; background: rgba(244,63,94,.08); border: 1px dashed rgba(244,63,94,.42); border-radius: 10px; padding: 9px 14px; font-size: 13px; color: #fecdd3; display: flex; justify-content: space-between; align-items: center; }}
  .lower {{ display: grid; grid-template-columns: 1.55fr 1fr; gap: 18px; margin-top: 18px; flex: 1; }}
  .shot-box {{ background: #0c1322; border: 1px solid #223454; border-radius: 16px; overflow: hidden; display: flex; flex-direction: column; }}
  .shot-hdr {{ padding: 10px 16px; background: #111b2e; border-bottom: 1px solid #1f2f4c; font-size: 12.5px; font-weight: 700; color: #93c5fd; display: flex; justify-content: space-between; }}
  .shot-box img {{ width: 100%; height: 472px; object-fit: cover; object-position: top center; display: block; }}
  .proof-col {{ display: flex; flex-direction: column; gap: 14px; }}
  .pcard {{ background: #0c1322; border: 1px solid #1e2d48; border-radius: 16px; padding: 18px 20px; flex: 1; }}
  .pcard h3 {{ font-size: 14px; text-transform: uppercase; letter-spacing: .07em; color: #c084fc; margin-bottom: 12px; }}
  .plist {{ list-style: none; display: flex; flex-direction: column; gap: 9px; font-size: 13.5px; color: #cbd5e1; line-height: 1.38; }}
  .plist li::before {{ content: "✓ "; color: #34d399; font-weight: 800; }}
  .metrics {{ display: grid; grid-template-columns: repeat(2, 1fr); gap: 10px; }}
  .m {{ background: #101a2d; border: 1px solid #223454; border-radius: 11px; padding: 12px 14px; }}
  .m .v {{ font-size: 24px; font-weight: 800; color: #34d399; }} .m .v.a {{ color: #fbbf24; }} .m .v.p {{ color: #c084fc; }}
  .m .l {{ font-size: 12px; color: #94a3b8; margin-top: 3px; }}
</style></head><body>
  <div class="hdr">
    <div>
      <h1>Enterprise AI RAG Knowledge &amp; Support Assistant — Architecture &amp; Proof</h1>
      <p>Grounded document Q&amp;A over private company SOPs with mandatory page citations, abstention threshold &amp; human handoff</p>
    </div>
    <div class="chips"><span class="chip">Hallucination Guard</span><span class="chip g">Page-Level Citations</span></div>
  </div>
  <div class="arch">
    <div class="arch-title"><span>Production n8n RAG Topology (01_ai_rag_support_assistant.json + 02_rag_error_handler.json)</span><span style="color:#64748b">Strict Groundedness · Private Data</span></div>
    <div class="stages">
      <div class="stage s1"><div class="st-num">Stage 01</div><div class="st-name">Query &amp; Risk Gate</div><div class="nodes">
        <div class="node"><span>Webhook: Support Query</span><span class="b">POST</span></div>
        <div class="node"><span>Validate Length &amp; Input</span><span class="b r">400</span></div>
        <div class="node"><span>Detect Legal / Human</span><span class="b a">Risk</span></div>
      </div></div>
      <div class="stage s2"><div class="st-num">Stage 02</div><div class="st-name">Hybrid KB Retrieval</div><div class="nodes">
        <div class="node"><span>Indexed PDF Chunks</span><span class="b">SQL</span></div>
        <div class="node"><span>IDF + Cosine Scoring</span><span class="b">Top-3</span></div>
        <div class="node"><span>Confidence Gate (&ge;0.42)</span><span class="b a">Guard</span></div>
      </div></div>
      <div class="stage s3"><div class="st-num">Stage 03</div><div class="st-name">Grounded Synthesis</div><div class="nodes">
        <div class="node"><span>OpenAI / Grounded Synth</span><span class="b g">LLM</span></div>
        <div class="node"><span>Attach [Doc, p.X] Cites</span><span class="b g">Cite</span></div>
        <div class="node"><span>Persist Audit Log</span><span class="b">SQL</span></div>
      </div></div>
      <div class="stage s4"><div class="st-num">Stage 04</div><div class="st-name">Human Escalation</div><div class="nodes">
        <div class="node"><span>Abstain on Low Conf.</span><span class="b r">Safe</span></div>
        <div class="node"><span>Create Support Ticket</span><span class="b a">DB</span></div>
        <div class="node"><span>Slack / Email Handoff</span><span class="b a">Push</span></div>
      </div></div>
    </div>
    <div class="err-bar"><span><strong>Workflow 02 — Global Error Trigger:</strong> Logs failed RAG executions to PostgreSQL <code>workflow_errors</code> and alerts Support Ops immediately.</span><span style="font-weight:700;color:#fda4af">Zero Unanswered Failures</span></div>
  </div>
  <div class="lower">
    <div class="shot-box">
      <div class="shot-hdr"><span>Live Execution Proof — Grounded Answers, Citations &amp; Human Escalation</span><span style="color:#34d399">● Live Container Capture</span></div>
      <img src="data:image/png;base64,{dash_b64}" />
    </div>
    <div class="proof-col">
      <div class="pcard"><h3>Verified E2E RAG Results</h3><div class="metrics">
        <div class="m"><div class="v">7 / 7</div><div class="l">Automated RAG Checks Passed</div></div>
        <div class="m"><div class="v p">100%</div><div class="l">Grounded Answers Cited</div></div>
        <div class="m"><div class="v a">2 / 2</div><div class="l">Out-of-Scope / Risk Escalated</div></div>
        <div class="m"><div class="v">0</div><div class="l">Hallucinated Policies</div></div>
      </div></div>
      <div class="pcard"><h3>Why Companies Deploy This</h3><ul class="plist">
        <li>Answers repetitive SLA, billing &amp; SOP questions 24/7 across Web, Slack, and WhatsApp.</li>
        <li>Refuses to invent policies when confidence falls below 0.42—protecting brand &amp; legal compliance.</li>
        <li>Routes high-risk chargeback/legal requests straight to a human agent with full query context.</li>
        <li>100% self-hosted in Docker so private PDFs &amp; internal manuals never train external models.</li>
      </ul></div>
    </div>
  </div>
</body></html>"""

def render(html, out):
    tmp = DOCS / f"_tmp_{out.stem}.html"
    tmp.write_text(html, encoding="utf-8")
    subprocess.run(["google-chrome", "--headless=new", "--disable-gpu", "--no-sandbox", "--window-size=1600,1200", "--hide-scrollbars", f"--screenshot={out}", tmp.as_uri()], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    tmp.unlink(missing_ok=True)

c, d = DOCS / "portfolio_06_rag_cover.png", DOCS / "portfolio_06_rag_detail_en.png"
render(COVER_HTML, c)
render(DETAIL_HTML, d)
shutil.copy2(c, PORTFOLIO_DIR / c.name)
shutil.copy2(d, PORTFOLIO_DIR / d.name)
print(f"Rendered RAG visuals: {c.stat().st_size // 1024} KB & {d.stat().st_size // 1024} KB")
