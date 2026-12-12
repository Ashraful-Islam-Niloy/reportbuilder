"""Readers for the other tools' own file formats. No dependency on their
packages: each is just a small, forgiving reader for their JSON/JSONL.

- EvidenceVault: vault.json (findings + evidence list) -- see evidencevault's vault.py
- LootLog: a JSON Lines timeline -- see lootlog's log.py
- Generic findings: the JSON shape RetestDiff and HeaderAudit both produce/consume:
  {"findings": [{"id", "title", "severity", "asset", "detail"}]}
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

SEVERITY_ORDER = ["critical", "high", "medium", "low", "info"]
SEVERITY_WEIGHT = {"critical": 30, "high": 18, "medium": 9, "low": 4, "info": 0}
GRADE_CUTOFFS = [(90, "A"), (75, "B"), (60, "C"), (40, "D"), (0, "F")]


class SourceError(ValueError):
    pass


def grade_for(score: int) -> str:
    for cutoff, letter in GRADE_CUTOFFS:
        if score >= cutoff:
            return letter
    return "F"


def normalize_severity(value: object) -> str:
    text = str(value or "info").strip().lower()
    aliases = {"informational": "info", "information": "info", "moderate": "medium", "severe": "critical"}
    text = aliases.get(text, text)
    return text if text in SEVERITY_ORDER else "info"


@dataclass
class Finding:
    id: str
    title: str
    severity: str
    asset: str = ""
    description: str = ""
    status: str = "open"
    evidence_count: int = 0
    source: str = ""  # which input file this came from


@dataclass
class TimelineEntry:
    ts: str
    kind: str
    text: str
    tag: str = ""


@dataclass
class ReportData:
    findings: list[Finding] = field(default_factory=list)
    timeline: list[TimelineEntry] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    def score(self) -> tuple[int, str]:
        penalty = sum(SEVERITY_WEIGHT.get(f.severity, 0) for f in self.findings if f.status != "fixed")
        s = max(0, 100 - penalty)
        return s, grade_for(s)

    def counts(self) -> dict[str, int]:
        out = {s: 0 for s in SEVERITY_ORDER}
        for f in self.findings:
            if f.status != "fixed":
                out[f.severity] += 1
        return out


def _read_json(path: Path) -> dict | list:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise SourceError(f"file not found: {path}") from None
    except json.JSONDecodeError as exc:
        raise SourceError(f"{path}: invalid JSON ({exc})") from None


def load_vault_findings(path: str | Path) -> list[Finding]:
    p = Path(path)
    data = _read_json(p)
    if not isinstance(data, dict) or "findings" not in data:
        raise SourceError(f"{p} does not look like an EvidenceVault vault.json (no 'findings' list)")
    evidence = data.get("evidence", [])
    counts: dict[str, int] = {}
    for e in evidence:
        link = e.get("finding")
        if link:
            counts[link] = counts.get(link, 0) + 1
    out = []
    for row in data["findings"]:
        fid = str(row.get("id", "")).strip()
        if not fid:
            continue
        out.append(Finding(fid, str(row.get("title", "(untitled)")), normalize_severity(row.get("severity")),
                           str(row.get("asset", "")), str(row.get("description", "")), str(row.get("status", "open")),
                           counts.get(fid, 0), p.name))
    return out


def load_generic_findings(path: str | Path) -> list[Finding]:
    p = Path(path)
    data = _read_json(p)
    items = data.get("findings") if isinstance(data, dict) else data
    if not isinstance(items, list):
        raise SourceError(f'{p}: expected a list of findings, or {{"findings": [...]}}')
    out = []
    for n, row in enumerate(items, 1):
        if not isinstance(row, dict):
            raise SourceError(f"{p}: entry {n} is not an object")
        fid = str(row.get("id") or row.get("check") or f"F-{n}")
        out.append(Finding(fid, str(row.get("title", "(untitled)")), normalize_severity(row.get("severity")),
                           str(row.get("asset", "")), str(row.get("detail", "")), "open", 0, p.name))
    return out


def load_timeline(path: str | Path) -> list[TimelineEntry]:
    p = Path(path)
    if not p.exists():
        raise SourceError(f"file not found: {p}")
    out = []
    for n, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
        line = line.strip()
        if not line:
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError:
            raise SourceError(f"{p}:{n}: not valid JSON") from None
        text = row.get("text") or (f"`{' '.join(row['command'])}` (exit {row.get('exit_code', '?')})" if row.get("command") else "")
        out.append(TimelineEntry(row.get("ts", ""), row.get("kind", "note"), text, row.get("tag", "")))
    return out
