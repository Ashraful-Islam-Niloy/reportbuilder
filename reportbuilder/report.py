"""Assembles one client-ready Markdown/HTML report from findings + timeline."""
from __future__ import annotations

import html

from .sources import SEVERITY_ORDER, ReportData

GRADE_COLOUR = {"A": "#3fb950", "B": "#58a6ff", "C": "#e3b341", "D": "#ff8c42", "F": "#f85149"}
SEV_COLOUR = {"critical": "#f85149", "high": "#ff8c42", "medium": "#e3b341", "low": "#58a6ff", "info": "#8b949e"}


def _sorted_findings(data: ReportData) -> list:
    return sorted(data.findings, key=lambda f: (f.status == "fixed", SEVERITY_ORDER.index(f.severity), f.id))


def to_markdown(data: ReportData, name: str, client: str, generated: str) -> str:
    score, grade = data.score()
    counts = data.counts()
    lines = [f"# {name}", "", f"**Client:** {client or '-'}  ", f"**Generated:** {generated}  ",
             f"**Overall risk score:** {score}/100 (Grade {grade})", ""]
    for w in data.warnings:
        lines.append(f"> ⚠️ {w}")
    if data.warnings:
        lines.append("")
    lines += ["## Executive summary", "", f"{len(data.findings)} finding(s) across the engagement: " +
              ", ".join(f"{counts[s]} {s}" for s in SEVERITY_ORDER if counts[s]) + ".", ""]
    lines += ["## Findings", "", "| ID | Severity | Status | Asset | Title | Evidence |", "|---|---|---|---|---|---|"]
    for f in _sorted_findings(data):
        lines.append(f"| {f.id} | {f.severity} | {f.status} | {f.asset or '-'} | {f.title.replace('|', '/')} | {f.evidence_count} |")
    lines.append("")
    for f in _sorted_findings(data):
        lines.append(f"### {f.id}: {f.title}")
        lines.append(f"**Severity:** {f.severity} · **Status:** {f.status} · **Asset:** {f.asset or '-'}")
        if f.description:
            lines += ["", f.description]
        lines.append("")
    if data.timeline:
        lines += ["## Activity timeline", "", "| Time (UTC) | Kind | Tag | Entry |", "|---|---|---|---|"]
        for e in data.timeline:
            lines.append(f"| {e.ts} | {e.kind} | {e.tag or '-'} | {e.text.replace('|', '/')} |")
        lines.append("")
    return "\n".join(lines)


def to_html(data: ReportData, name: str, client: str, generated: str) -> str:
    esc = html.escape
    score, grade = data.score()
    counts = data.counts()
    overview = "".join(
        f'<tr><td>{esc(f.id)}</td><td><span class="sev" style="--c:{SEV_COLOUR.get(f.severity, "#8b949e")}">{esc(f.severity)}</span></td>'
        f'<td>{esc(f.status)}</td><td>{esc(f.asset or "-")}</td><td>{esc(f.title)}</td><td>{f.evidence_count}</td></tr>'
        for f in _sorted_findings(data)
    )
    sections = "".join(
        f'<section><h2>{esc(f.id)}: {esc(f.title)}</h2><p class="meta">'
        f'<span class="sev" style="--c:{SEV_COLOUR.get(f.severity, "#8b949e")}">{esc(f.severity)}</span> '
        f'· {esc(f.status)} · {esc(f.asset or "-")} · {f.evidence_count} evidence item(s)</p>' +
        (f'<p>{esc(f.description)}</p>' if f.description else '') + '</section>'
        for f in _sorted_findings(data)
    )
    timeline = "".join(
        f'<tr><td>{esc(e.ts)}</td><td>{esc(e.kind)}</td><td>{esc(e.tag or "-")}</td><td>{esc(e.text)}</td></tr>'
        for e in data.timeline
    )
    timeline_section = f'<section><h2>Activity timeline</h2><table><tr><th>Time</th><th>Kind</th><th>Tag</th><th>Entry</th></tr>{timeline}</table></section>' if data.timeline else ""
    warn = "".join(f'<div class="warn">⚠️ {esc(w)}</div>' for w in data.warnings)
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(name)}</title><style>
:root{{--bg:#0d1117;--card:#161b22;--line:#30363d;--ink:#e6edf3;--dim:#8b949e}}
@media (prefers-color-scheme:light){{:root{{--bg:#f6f8fa;--card:#fff;--line:#d0d7de;--ink:#1f2328;--dim:#59636e}}}}
*{{box-sizing:border-box}}body{{margin:0;padding:32px 16px;background:var(--bg);color:var(--ink);font:15px/1.55 system-ui,Segoe UI,sans-serif}}
main{{max-width:1000px;margin:auto}}h1{{margin:0 0 4px}}.sub{{color:var(--dim);margin:0 0 20px}}
.chips{{display:flex;gap:10px;flex-wrap:wrap;margin-bottom:20px}}.chip{{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:12px 16px}}
.chip b{{font-size:22px;display:block}}.chip span{{color:var(--dim);font-size:13px}}
section{{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:16px 18px;margin:14px 0;overflow-x:auto}}
h2{{margin:0 0 4px;font-size:17px}}.meta{{color:var(--dim);font-size:13px}}
table{{width:100%;border-collapse:collapse;font-size:14px}}th,td{{text-align:left;padding:6px 8px;border-top:1px solid var(--line);vertical-align:top}}
th{{color:var(--dim);border-top:0}}.sev{{padding:1px 8px;border-radius:99px;font-size:12px;border:1px solid var(--c);color:var(--c)}}
.warn{{background:#bc8cff22;border:1px solid #bc8cff;border-radius:8px;padding:8px 12px;margin-bottom:10px}}
.grade{{display:inline-block;padding:2px 12px;border-radius:8px;border:1px solid {GRADE_COLOUR.get(grade, '#8b949e')};color:{GRADE_COLOUR.get(grade, '#8b949e')};font-weight:700}}
</style></head><body><main><h1>{esc(name)}</h1><p class="sub">Client: {esc(client or '-')} · Generated {esc(generated)}</p>
<div class="chips"><div class="chip"><b><span class="grade">{esc(grade)}</span> {score}/100</b><span>Overall risk score</span></div>
{''.join(f'<div class="chip"><b>{counts[s]}</b><span>{esc(s.title())}</span></div>' for s in SEVERITY_ORDER if counts[s])}</div>
{warn}<section><h2>Findings overview</h2><table><tr><th>ID</th><th>Severity</th><th>Status</th><th>Asset</th><th>Title</th><th>Evidence</th></tr>{overview}</table></section>
{sections}{timeline_section}
</main></body></html>"""
