from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from ledger.report import export, render
from tests.test_history import sample


class ReportTests(unittest.TestCase):
    def test_history_keeps_intermediate_changes_and_endpoint_deltas(self):
        first = dict(sample(a="Base"), activity={"pull-shark": 6})
        second = dict(sample(a="Bronze"), read_at="2026-11-01T11:00:00Z")
        last = dict(first, read_at="2026-12-01T11:00:00Z", activity={"pull-shark": 10})
        readings = [first, second, last]
        html = render(last, records=readings)
        self.assertIn("upgraded (Base → Bronze)", html)
        self.assertIn("lower tier shown (Bronze → Base)", html)
        self.assertIn("6 → 10 (+4)", html)
        self.assertEqual(render(last, redact=True, records=readings), render(last, redact=True))
        self.assertNotIn("Changes since", render(first, records=[first]))

    def test_progress_does_not_rely_on_color_alone(self):
        doc = render(sample(**{"pull-shark": "Silver"}))
        self.assertIn("Current tier · Silver", doc)
        self.assertEqual(doc.count("Not visible on profile"), 3)
        self.assertIn('aria-labelledby="pull-shark"', doc)
        self.assertIn('id="pull-shark"', doc)
        self.assertIn("forced-colors:active", doc)
        self.assertIn("prefers-color-scheme:dark", doc)

    def test_redaction_removes_identifiers_and_derived_gaps_from_source(self):
        data = dict(sample(**{"pull-shark": "Bronze"}), login="private-account-75",
                    activity={"pull-shark": 117}, source="file")
        page = render(data, redact=True)
        for token in ("private-account-75", "2026", "117 authored", "11 to Silver",
                      "907 to Gold", "Saved page", "?tab=achievements", "<time"):
            self.assertNotIn(token, page)
        self.assertIn("Redacted copy", page)
        self.assertIn("Pull Shark<span>Bronze", page)
        self.assertIn("117 authored", render(data))

    def test_share_copy_independent_of_private_measurements(self):
        base = sample(quickdraw="Base")
        other = dict(base, login="Second", source="file", activity={"starstruck": 47})
        self.assertEqual(render(base, redact=True), render(other, redact=True))

    def test_observed_tier_is_highlighted_even_if_totals_are_higher(self):
        data = sample(**{"pull-shark": "Bronze", "yolo": "Base"})
        data["activity"] = {"pull-shark": 130, "starstruck": 0}
        document = render(data)
        self.assertIn('aria-current="step"><dt>Bronze', document)
        self.assertEqual(document.count('aria-current="step"'), 1)
        self.assertIn("16 to Base", document)
        self.assertIn("Check the profile", document)
        self.assertIn("YOLO", document)
        self.assertNotIn("<script", document)
        self.assertNotIn(" src=", document)

    def test_local_only_and_missing_totals(self):
        doc = render(dict(sample(quickdraw="Base"), source="file"))
        self.assertIn("Saved page", doc)
        self.assertIn("No count for", doc)
        self.assertNotIn("0 authored", doc)
        self.assertIn("@media print", doc)

    def test_invalid_username_is_rejected(self):
        with self.assertRaises(ValueError):
            render(dict(sample(a="Base"), login="<b>"))

    def test_export_refuses_wrong_extension_or_overwrite(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "result.html"
            data = sample(a="Base")
            with self.assertRaises(ValueError):
                export(data, path.with_suffix(".py"))
            export(data, path)
            self.assertIn("@Demo", path.read_text(encoding="utf-8"))
            with self.assertRaises(FileExistsError):
                export(data, path)
