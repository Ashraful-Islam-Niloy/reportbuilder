"""Writes tiny made-up EvidenceVault/LootLog/generic-findings files and
assembles them, so the tool can be tried without a real engagement.
"""
from __future__ import annotations

import json
from pathlib import Path


def write_demo(out: Path) -> dict[str, Path]:
    out.mkdir(parents=True, exist_ok=True)
    vault = {
        "name": "Demo Corp external pentest (made-up data)",
        "findings": [
            {"id": "F-001", "title": "Admin panel exposed without authentication", "severity": "high", "asset": "10.0.0.5", "status": "open", "description": "/admin is reachable with no login."},
            {"id": "F-002", "title": "Apache 2.4.49 vulnerable to CVE-2021-41773", "severity": "critical", "asset": "10.0.0.5", "status": "fixed", "description": "Patched during the retest."},
        ],
        "evidence": [{"id": "E-001", "finding": "F-001"}, {"id": "E-002", "finding": "F-001"}, {"id": "E-003", "finding": "F-002"}],
    }
    generic = {"findings": [
        {"id": "hsts-missing", "title": "Strict-Transport-Security header is missing", "severity": "medium", "asset": "https://app.example.test", "detail": "HeaderAudit scan"},
    ]}
    timeline = [
        {"ts": "2026-11-01T09:00:00+00:00", "kind": "note", "text": "Kick-off call. Scope confirmed.", "tag": "reporting"},
        {"ts": "2026-11-01T09:30:00+00:00", "kind": "action", "command": ["nmap", "-sV", "10.0.0.0/24"], "exit_code": 0, "tag": "recon"},
        {"ts": "2026-11-02T14:00:00+00:00", "kind": "finding", "text": "Confirmed admin panel is reachable externally", "tag": "scanning"},
    ]
    paths = {"vault": out / "vault.json", "findings": out / "findings.json", "timeline": out / "timeline.jsonl"}
    paths["vault"].write_text(json.dumps(vault, indent=2), encoding="utf-8")
    paths["findings"].write_text(json.dumps(generic, indent=2), encoding="utf-8")
    paths["timeline"].write_text("\n".join(json.dumps(e) for e in timeline) + "\n", encoding="utf-8")
    return paths
