#!/usr/bin/env python3
"""Generate static HTML dashboard from scan data or demo output."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from cost_platform.config import Config
from cost_platform.runner import run_scan

DASHBOARD_DIR = ROOT / "dashboard"
REPORTS_DIR = ROOT / "reports"


def _load_or_run_scan() -> dict:
    json_path = REPORTS_DIR / "scan_result.json"
    if json_path.exists():
        return json.loads(json_path.read_text())
    config = Config(mode="demo-seeded")
    result = run_scan(config, persist_s3=False)
    return result.to_dict()


def _bar_width(value: float, max_val: float) -> float:
    if max_val <= 0:
        return 0
    return min(100, (value / max_val) * 100)


def generate_html(data: dict) -> str:
    cost = data.get("cost_data", {})
    recs = data.get("recommendations", [])
    mode = data.get("mode", "unknown")
    mtd = cost.get("month_to_date_usd", 0)
    services = cost.get("total_by_service", {})
    daily = cost.get("daily_totals", [])
    max_svc = max(services.values()) if services else 1
    max_daily = max((d.get("total_cost_usd", 0) for d in daily), default=1)

    idle_recs = [r for r in recs if r.get("service") in ("EC2", "RDS", "EBS")]
    top_recs = sorted(recs, key=lambda r: {"critical": 0, "high": 1, "medium": 2, "low": 3}.get(r.get("severity", "low"), 4))[:8]

    demo_banner = (
        '<div class="banner demo">Synthetic demo data — not from a live AWS account</div>'
        if mode == "demo-seeded"
        else '<div class="banner live">Live AWS account data</div>'
    )

    service_bars = "".join(
        f"""<div class="bar-row">
          <span class="label">{svc[:40]}</span>
          <div class="bar-track"><div class="bar-fill" style="width:{_bar_width(v, max_svc):.1f}%"></div></div>
          <span class="value">${v:,.2f}</span>
        </div>"""
        for svc, v in sorted(services.items(), key=lambda x: -x[1])
    )

    daily_bars = "".join(
        f"""<div class="bar-row">
          <span class="label">{d['date']}</span>
          <div class="bar-track"><div class="bar-fill daily" style="width:{_bar_width(d.get('total_cost_usd', 0), max_daily):.1f}%"></div></div>
          <span class="value">${d.get('total_cost_usd', 0):,.2f}</span>
        </div>"""
        for d in daily[-14:]
    )

    rec_rows = "".join(
        f"""<tr>
          <td><span class="sev {r.get('severity')}">{r.get('severity')}</span></td>
          <td>{r.get('service')}</td>
          <td><code>{r.get('resource_id')}</code></td>
          <td>{r.get('reason', '')[:80]}…</td>
        </tr>"""
        for r in top_recs
    )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Cloud Cost Optimization Dashboard</title>
  <style>
    :root {{ --bg: #0f1419; --card: #1a2332; --text: #e7ecf3; --muted: #8899aa;
             --accent: #3b82f6; --green: #22c55e; --amber: #f59e0b; --red: #ef4444; }}
    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    body {{ font-family: system-ui, sans-serif; background: var(--bg); color: var(--text); padding: 1.5rem; }}
    h1 {{ font-size: 1.5rem; margin-bottom: 0.5rem; }}
    .banner {{ padding: 0.5rem 1rem; border-radius: 6px; margin-bottom: 1.5rem; font-size: 0.875rem; }}
    .banner.demo {{ background: #422006; color: #fcd34d; }}
    .banner.live {{ background: #052e16; color: #86efac; }}
    .grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(280px, 1fr)); gap: 1rem; margin-bottom: 1.5rem; }}
    .card {{ background: var(--card); border-radius: 10px; padding: 1.25rem; }}
    .card h2 {{ font-size: 0.75rem; text-transform: uppercase; color: var(--muted); margin-bottom: 0.5rem; }}
    .metric {{ font-size: 2rem; font-weight: 700; }}
    .bar-row {{ display: grid; grid-template-columns: 140px 1fr 70px; gap: 0.5rem; align-items: center; margin: 0.4rem 0; font-size: 0.8rem; }}
    .bar-track {{ background: #2a3544; border-radius: 4px; height: 8px; overflow: hidden; }}
    .bar-fill {{ background: var(--accent); height: 100%; border-radius: 4px; }}
    .bar-fill.daily {{ background: var(--green); }}
    .label {{ overflow: hidden; text-overflow: ellipsis; white-space: nowrap; color: var(--muted); }}
    .value {{ text-align: right; }}
    table {{ width: 100%; border-collapse: collapse; font-size: 0.85rem; }}
    th, td {{ padding: 0.5rem; text-align: left; border-bottom: 1px solid #2a3544; }}
    th {{ color: var(--muted); font-size: 0.7rem; text-transform: uppercase; }}
    .sev {{ padding: 2px 8px; border-radius: 4px; font-size: 0.7rem; text-transform: uppercase; }}
    .sev.critical, .sev.high {{ background: #450a0a; color: #fca5a5; }}
    .sev.medium {{ background: #422006; color: #fcd34d; }}
    .sev.low {{ background: #1e3a2f; color: #86efac; }}
    code {{ font-size: 0.75rem; }}
  </style>
</head>
<body>
  <h1>Cloud Cost Optimization Dashboard</h1>
  <p style="color:var(--muted);margin-bottom:1rem">Scan date: {data.get('scan_date', 'N/A')}</p>
  {demo_banner}
  <div class="grid">
    <div class="card"><h2>Month-to-date spend</h2><div class="metric">${mtd:,.2f}</div></div>
    <div class="card"><h2>Recommendations</h2><div class="metric">{len(recs)}</div></div>
    <div class="card"><h2>Idle / underutilized</h2><div class="metric">{len(idle_recs)}</div></div>
  </div>
  <div class="grid">
    <div class="card"><h2>Cost by service</h2>{service_bars or '<p>No data</p>'}</div>
    <div class="card"><h2>Daily spend trend</h2>{daily_bars or '<p>No data</p>'}</div>
  </div>
  <div class="card">
    <h2>Top recommendations</h2>
    <table>
      <thead><tr><th>Severity</th><th>Service</th><th>Resource</th><th>Reason</th></tr></thead>
      <tbody>{rec_rows or '<tr><td colspan="4">No recommendations</td></tr>'}</tbody>
    </table>
  </div>
</body>
</html>"""


def main() -> int:
    DASHBOARD_DIR.mkdir(parents=True, exist_ok=True)
    data = _load_or_run_scan()
    html = generate_html(data)
    out = DASHBOARD_DIR / "index.html"
    out.write_text(html)
    print(f"Dashboard written to {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
