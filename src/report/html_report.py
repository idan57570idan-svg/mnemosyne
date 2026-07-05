"""Generate an HTML memory graph report."""
from __future__ import annotations
import json
import time
from pathlib import Path
from src.memory.store import MemoryStore
from src.memory.forgetting import compute_retention

TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>Mnemosyne — Memory Report</title>
<style>
  body {{ font-family: 'Segoe UI', sans-serif; background: #0d1117; color: #c9d1d9; margin: 0; padding: 24px; }}
  h1 {{ color: #58a6ff; border-bottom: 1px solid #30363d; padding-bottom: 12px; }}
  .stats {{ display: flex; gap: 16px; flex-wrap: wrap; margin: 16px 0; }}
  .stat-card {{ background: #161b22; border: 1px solid #30363d; border-radius: 8px; padding: 16px 24px; min-width: 140px; }}
  .stat-card .label {{ font-size: 12px; color: #8b949e; text-transform: uppercase; }}
  .stat-card .value {{ font-size: 28px; font-weight: bold; color: #58a6ff; }}
  .section {{ margin: 24px 0; }}
  h2 {{ color: #f0883e; font-size: 16px; margin-bottom: 8px; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 13px; }}
  th {{ background: #161b22; color: #8b949e; padding: 8px 12px; text-align: left; border-bottom: 1px solid #30363d; }}
  td {{ padding: 8px 12px; border-bottom: 1px solid #21262d; vertical-align: top; }}
  tr:hover td {{ background: #161b22; }}
  .tier-episodic {{ color: #79c0ff; }}
  .tier-semantic {{ color: #56d364; }}
  .status-active {{ color: #56d364; }}
  .status-soft_deleted {{ color: #e3b341; }}
  .status-archived {{ color: #f0883e; }}
  .status-pruned {{ color: #f85149; }}
  .retention-bar {{ display: inline-block; height: 8px; border-radius: 4px; background: #388bfd; vertical-align: middle; }}
  .footer {{ margin-top: 32px; font-size: 11px; color: #484f58; }}
  .badge {{ display: inline-block; padding: 2px 8px; border-radius: 10px; font-size: 11px; font-weight: bold; }}
  .badge-fact {{ background: #1f4788; color: #79c0ff; }}
  .badge-preference {{ background: #1a4731; color: #56d364; }}
  .badge-constraint {{ background: #5a1e02; color: #ffa657; }}
</style>
</head>
<body>
<h1>Mnemosyne — Memory Graph Report</h1>
<p style="color:#8b949e">Generated: {generated_at}</p>

<div class="stats">
  <div class="stat-card"><div class="label">Episodic Active</div><div class="value" style="color:#79c0ff">{ep_active}</div></div>
  <div class="stat-card"><div class="label">Soft-deleted</div><div class="value" style="color:#e3b341">{ep_soft}</div></div>
  <div class="stat-card"><div class="label">Archived</div><div class="value" style="color:#f0883e">{ep_arch}</div></div>
  <div class="stat-card"><div class="label">Pruned</div><div class="value" style="color:#f85149">{ep_pruned}</div></div>
  <div class="stat-card"><div class="label">Semantic Facts</div><div class="value" style="color:#56d364">{sem_active}</div></div>
</div>

<div class="section">
<h2>Episodic Memories (top 50 by recency)</h2>
<table>
  <tr><th>Session</th><th>Status</th><th>Salience</th><th>Retention</th><th>Content</th><th>Age (h)</th></tr>
  {episodic_rows}
</table>
</div>

<div class="section">
<h2>Semantic Facts (active)</h2>
<table>
  <tr><th>Category</th><th>Confidence</th><th>Content</th><th>Sources</th></tr>
  {semantic_rows}
</table>
</div>

<div class="footer">Mnemosyne — Global AI Hackathon with Qwen Cloud 2026 | Track 1: MemoryAgent</div>
</body>
</html>
"""


def generate_report(store: MemoryStore, output_path: Path = Path("memory_report.html")) -> Path:
    now = time.time()
    episodics = store.load_episodic(limit=50)
    semantics = store.load_semantic(active_only=True, limit=100)

    ep_rows = []
    for m in episodics:
        ret = compute_retention(m, now)
        bar_w = int(ret * 80)
        age_h = round((now - m.created_at) / 3600, 1)
        status_cls = f"status-{m.status.value}"
        ep_rows.append(
            f"<tr>"
            f"<td>{m.session_id}</td>"
            f"<td><span class='{status_cls}'>{m.status.value}</span></td>"
            f"<td>{m.salience:.2f}</td>"
            f"<td><span class='retention-bar' style='width:{bar_w}px'></span> {ret:.2f}</td>"
            f"<td>{m.content[:100]}</td>"
            f"<td>{age_h}</td>"
            f"</tr>"
        )

    sem_rows = []
    for s in semantics:
        badge_cls = f"badge-{s.category}" if s.category in ("fact", "preference", "constraint") else "badge-fact"
        sem_rows.append(
            f"<tr>"
            f"<td><span class='badge {badge_cls}'>{s.category}</span></td>"
            f"<td>{s.confidence:.2f}</td>"
            f"<td>{s.content[:120]}</td>"
            f"<td>{len(s.source_ids)}</td>"
            f"</tr>"
        )

    html = TEMPLATE.format(
        generated_at=time.strftime("%Y-%m-%d %H:%M:%S"),
        ep_active=store.count_episodic("active"),
        ep_soft=store.count_episodic("soft_deleted"),
        ep_arch=store.count_episodic("archived"),
        ep_pruned=store.count_episodic("pruned"),
        sem_active=store.count_semantic(),
        episodic_rows="\n".join(ep_rows) or "<tr><td colspan='6'>No memories</td></tr>",
        semantic_rows="\n".join(sem_rows) or "<tr><td colspan='4'>No facts</td></tr>",
    )

    output_path.write_text(html, encoding="utf-8")
    return output_path
