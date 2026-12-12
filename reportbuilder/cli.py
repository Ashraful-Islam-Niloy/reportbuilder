"""reportbuilder command line.

Exit codes: 0 ok   1 overall risk score falls below --fail-under   2 usage or file error
"""
from __future__ import annotations

import argparse
import sys
from datetime import datetime, timezone
from pathlib import Path

from . import __version__
from .demo import write_demo
from .report import to_html, to_markdown
from .sources import ReportData, SourceError, load_generic_findings, load_timeline, load_vault_findings
from .ui import style


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _assemble(args: argparse.Namespace) -> ReportData:
    data = ReportData()
    for path in args.vault or []:
        try:
            data.findings += load_vault_findings(path)
        except SourceError as exc:
            data.warnings.append(str(exc))
    for path in args.findings or []:
        try:
            data.findings += load_generic_findings(path)
        except SourceError as exc:
            data.warnings.append(str(exc))
    for path in args.timeline or []:
        try:
            data.timeline += load_timeline(path)
        except SourceError as exc:
            data.warnings.append(str(exc))
    data.timeline.sort(key=lambda e: e.ts)
    ids = [f.id for f in data.findings]
    if len(ids) != len(set(ids)):
        data.warnings.append("Two or more findings share the same ID across your input files; both are shown, but check they are not duplicates.")
    if not data.findings:
        data.warnings.append("No findings were loaded. Check --vault/--findings point at the right files.")
    return data


def cmd_build(args: argparse.Namespace) -> int:
    if not args.vault and not args.findings:
        print("Give at least one --vault or --findings file.")
        return 2
    data = _assemble(args)
    for w in data.warnings:
        print(style(f"warning: {w}", "yellow"))
    score, grade = data.score()
    counts = data.counts()
    print(f"\n{args.name}: {len(data.findings)} finding(s), risk score {score}/100 (grade {grade})")
    print("  " + "   ".join(f"{counts[s]} {s}" for s in counts if counts[s]))
    generated = _now()
    Path(args.md).write_text(to_markdown(data, args.name, args.client, generated), encoding="utf-8")
    Path(args.html).write_text(to_html(data, args.name, args.client, generated), encoding="utf-8")
    print(f"\nMarkdown: {args.md}\nHTML:     {args.html}")
    return 1 if score < args.fail_under else 0


def cmd_demo(args: argparse.Namespace) -> int:
    out = Path(args.out)
    paths = write_demo(out)
    print(f"Wrote made-up vault/findings/timeline files to {out}/\n")
    ns = argparse.Namespace(vault=[str(paths["vault"])], findings=[str(paths["findings"])], timeline=[str(paths["timeline"])],
                            name="Demo Corp pentest report", client="Demo Corp", md=str(out / "report.md"), html=str(out / "report.html"), fail_under=0)
    return cmd_build(ns)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="reportbuilder", description="Assemble EvidenceVault findings and a LootLog timeline into one client-ready report.")
    parser.add_argument("--version", action="version", version=f"reportbuilder {__version__}")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("build", help="assemble a report")
    p.add_argument("--name", default="Pentest report")
    p.add_argument("--client", default="")
    p.add_argument("--vault", action="append", help="an EvidenceVault vault.json file (repeatable)")
    p.add_argument("--findings", action="append", help="a RetestDiff/HeaderAudit-style findings JSON file (repeatable)")
    p.add_argument("--timeline", action="append", help="a LootLog .jsonl timeline file (repeatable)")
    p.add_argument("--md", default="report.md")
    p.add_argument("--html", default="report.html")
    p.add_argument("--fail-under", type=int, default=0, help="exit 1 if the risk score is below this (default: never)")
    p.set_defaults(func=cmd_build)

    p = sub.add_parser("demo", help="try it on made-up sample files")
    p.add_argument("--out", default="reportbuilder-demo")
    p.set_defaults(func=cmd_demo)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except KeyboardInterrupt:
        return 130


if __name__ == "__main__":
    sys.exit(main())
