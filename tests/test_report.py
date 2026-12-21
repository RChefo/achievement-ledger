from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from ledger.report import export, render
from tests.test_history import sample


class ReportTests(unittest.TestCase):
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
