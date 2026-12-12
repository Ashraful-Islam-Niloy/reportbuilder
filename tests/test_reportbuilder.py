import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from reportbuilder.cli import main
from reportbuilder.demo import write_demo
from reportbuilder.report import to_html, to_markdown
from reportbuilder.sources import (
    Finding,
    ReportData,
    SourceError,
    grade_for,
    load_generic_findings,
    load_timeline,
    load_vault_findings,
    normalize_severity,
)


class SeverityTests(unittest.TestCase):
    def test_normalize_aliases(self):
        self.assertEqual(normalize_severity("Moderate"), "medium")
        self.assertEqual(normalize_severity("SEVERE"), "critical")
        self.assertEqual(normalize_severity("bogus"), "info")
        self.assertEqual(normalize_severity(None), "info")

    def test_grade_bands(self):
        self.assertEqual([grade_for(s) for s in (100, 90, 89, 75, 74, 60, 59, 40, 39, 0)], list("AABBCCDDFF"))


class ReportDataTests(unittest.TestCase):
    def test_score_ignores_fixed_findings(self):
        d = ReportData([Finding("1", "x", "critical"), Finding("2", "y", "critical", status="fixed")])
        score, grade = d.score()
        self.assertEqual((score, grade), (70, "C"))

    def test_counts_exclude_fixed(self):
        d = ReportData([Finding("1", "x", "high"), Finding("2", "y", "high", status="fixed")])
        self.assertEqual(d.counts()["high"], 1)


class SourceLoadTests(unittest.TestCase):
    def test_load_vault_findings_with_evidence_counts(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d, "vault.json")
            p.write_text(json.dumps({
                "findings": [{"id": "F-001", "title": "X", "severity": "high", "asset": "a", "status": "open"}],
                "evidence": [{"id": "E-1", "finding": "F-001"}, {"id": "E-2", "finding": "F-001"}, {"id": "E-3", "finding": None}],
            }))
            findings = load_vault_findings(p)
            self.assertEqual(findings[0].evidence_count, 2)

    def test_load_vault_rejects_wrong_shape(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d, "x.json")
            p.write_text(json.dumps({"not_findings": []}))
            with self.assertRaises(SourceError):
                load_vault_findings(p)

    def test_load_generic_findings_both_shapes(self):
        with tempfile.TemporaryDirectory() as d:
            a = Path(d, "a.json")
            a.write_text(json.dumps({"findings": [{"id": "x1", "title": "T", "severity": "low"}]}))
            b = Path(d, "b.json")
            b.write_text(json.dumps([{"check": "x2", "title": "T2", "severity": "info", "detail": "d"}]))
            self.assertEqual(load_generic_findings(a)[0].id, "x1")
            self.assertEqual(load_generic_findings(b)[0].id, "x2")
            c = Path(d, "c.json")
            c.write_text(json.dumps({"findings": "not a list"}))
            with self.assertRaises(SourceError):
                load_generic_findings(c)

    def test_load_timeline(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d, "t.jsonl")
            p.write_text('{"ts": "t1", "kind": "note", "text": "hi"}\n{"ts":"t2","kind":"action","command":["nmap"],"exit_code":0}\n')
            entries = load_timeline(p)
            self.assertEqual(len(entries), 2)
            self.assertIn("nmap", entries[1].text)

    def test_load_timeline_bad_line_and_missing_file(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d, "t.jsonl")
            p.write_text("not json\n")
            with self.assertRaises(SourceError):
                load_timeline(p)
            with self.assertRaises(SourceError):
                load_timeline(Path(d, "nope.jsonl"))


class ReportRenderTests(unittest.TestCase):
    def test_html_escapes_untrusted_text(self):
        data = ReportData([Finding("F-1", "<script>alert(1)</script>", "high", "<b>asset</b>", "<img onerror=1>")])
        page = to_html(data, "<b>Report</b>", "<i>Client</i>", "now")
        self.assertNotIn("<script>alert(1)</script>", page)
        self.assertIn("&lt;script&gt;", page)
        self.assertIn("|", to_markdown(data, "Report", "Client", "now"))

    def test_fixed_findings_sort_last(self):
        data = ReportData([Finding("1", "a", "low", status="fixed"), Finding("2", "b", "critical")])
        md = to_markdown(data, "R", "C", "now")
        self.assertLess(md.index("| 2 |"), md.index("| 1 |"))


class CliTests(unittest.TestCase):
    def cli(self, *argv):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = main(list(argv))
        return code, buf.getvalue()

    def test_build_from_vault_and_findings_and_timeline(self):
        with tempfile.TemporaryDirectory() as d:
            paths = write_demo(Path(d, "in"))
            md, html_ = f"{d}/r.md", f"{d}/r.html"
            code, out = self.cli("build", "--vault", str(paths["vault"]), "--findings", str(paths["findings"]),
                                 "--timeline", str(paths["timeline"]), "--md", md, "--html", html_, "--name", "Acme")
            self.assertEqual(code, 0)
            self.assertIn("risk score", out)
            self.assertTrue(Path(md).exists() and Path(html_).exists())

    def test_fail_under_threshold(self):
        with tempfile.TemporaryDirectory() as d:
            paths = write_demo(Path(d, "in"))
            code, _ = self.cli("build", "--vault", str(paths["vault"]), "--md", f"{d}/r.md", "--html", f"{d}/r.html", "--fail-under", "100")
            self.assertEqual(code, 1)

    def test_no_sources_is_usage_error(self):
        self.assertEqual(self.cli("build")[0], 2)

    def test_bad_file_produces_warning_not_crash(self):
        with tempfile.TemporaryDirectory() as d:
            code, out = self.cli("build", "--vault", "/no/such/vault.json", "--md", f"{d}/r.md", "--html", f"{d}/r.html")
            self.assertEqual(code, 0)
            self.assertIn("warning", out)
            self.assertIn("No findings were loaded", out)

    def test_demo(self):
        with tempfile.TemporaryDirectory() as d:
            code, out = self.cli("demo", "--out", d)
            self.assertEqual(code, 0)
            self.assertIn("risk score", out)
            self.assertTrue(Path(d, "report.html").exists())


if __name__ == "__main__":
    unittest.main()
