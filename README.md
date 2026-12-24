# ReportBuilder
![ReportBuilder demo](reportbuilder-demo.gif)

![Sample report](reportbuilder-report-screenshot.png)

**Assemble EvidenceVault findings and a LootLog timeline into one client-ready pentest report.**

By the end of an engagement you usually have findings in one place, a LootLog timeline in another, and maybe a
RetestDiff/HeaderAudit JSON export too. ReportBuilder reads all of them and writes one Markdown and HTML report:
an executive summary, a severity-weighted overall risk score (A–F), the findings table with evidence counts, and
an activity timeline appendix.

- No dependencies: Python 3.10+ standard library only. Kali, Linux, macOS and Windows.
- Reads [EvidenceVault](https://github.com/Ashraful-Islam-Niloy/evidencevault)'s `vault.json`,
  [LootLog](https://github.com/Ashraful-Islam-Niloy/lootlog)'s `.jsonl` timeline, and the generic findings JSON
  that [RetestDiff](https://github.com/Ashraful-Islam-Niloy/retestdiff) and
  [HeaderAudit](https://github.com/Ashraful-Islam-Niloy/headeraudit) both produce — mix and match any of them.
- A fixed finding (`status: fixed` in the vault) is excluded from the score and listed last, not deleted.
- Accepts several of each file type, so one report can cover several hosts, retests or scan rounds.

> **What this is not:** it does not write your prose findings for you, and it is not a substitute for a human
> reviewing the final report before it goes to a client.

## Quick start

```bash
unzip reportbuilder.zip && cd reportbuilder

python3 -m reportbuilder demo    # made-up vault/timeline/findings files, assembled into a sample report

python3 -m reportbuilder build \
    --name "Acme external pentest" --client "Acme Corp" \
    --vault ../evidencevault-engagement/vault.json \
    --timeline ../acme-pentest.jsonl \
    --findings ../headeraudit-findings.json \
    --md report.md --html report.html
```

Optional: `pip install .` gives a plain `reportbuilder` command. On Windows use `py -m reportbuilder ...`.

## Options

`build [--name] [--client] [--vault FILE]... [--findings FILE]... [--timeline FILE]... --md FILE --html FILE [--fail-under N]`

Each of `--vault`, `--findings` and `--timeline` can be repeated. Exit codes: `0` ok, `1` the risk score is below
`--fail-under` (useful in CI to fail a build until criticals are fixed), `2` no source file given.

## Things you should know

- **The risk score is a simple severity-weighted heuristic** (critical 30, high 18, medium 9, low 4, info 0 points
  off 100), not a formal risk methodology (e.g. CVSS/DREAD). Treat the grade as a talking point, not a verdict.
- A bad or missing input file produces a warning in the report and in the terminal output, not a crash — the report
  is still built from whatever did load.
- ReportBuilder does not verify evidence integrity itself; that is EvidenceVault's `verify` command's job.

## Development

```bash
python3 -m pytest tests        # 16 tests
```

MIT licensed, by Ashraful Islam Niloy.
