import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory
import unittest

from ledger.explorer import explore, render_explorer, sample_archive, series


class ExplorerTests(unittest.TestCase):
    def test_self_contained_file_uses_only_known_fields(self):
        records = sample_archive()
        records[0]["notes"] = "hidden information"
        doc = render_explorer(records, example=True)
        self.assertNotIn("hidden information", doc)
        self.assertNotIn("Sandpiper", doc)
        self.assertIn("Fictional data", doc)
        self.assertNotIn(" src=", doc)
        self.assertIn("default-src 'none'", doc)
        js = re.search('<script id="records" type="application/json">(.*?)</script>', doc)
        self.assertEqual(json.loads(js[1]), series(records))

    def test_unknown_cards_and_missing_counts_stay_visible(self):
        records = sample_archive()
        del records[0]["activity"]
        records[1]["activity"]["pull-shark"] = 0
        records[2]["pr_scope"] = "public"
        records[3]["badges"]["new-card"] = "Base"
        groups = {x["name"]: x["readings"] for x in series(records)["groups"]}
        self.assertIsNone(groups["Pull Shark"][0]["count"])
        self.assertEqual(groups["Pull Shark"][1]["count"], 0)
        self.assertNotEqual(groups["Pull Shark"][1]["unit"], groups["Pull Shark"][2]["unit"])
        self.assertEqual(groups["New Card"][3]["tier"], "Base")
        self.assertIsNone(groups["New Card"][4]["tier"])

    def test_ambiguous_or_imprecise_series_are_rejected(self):
        a, b = sample_archive()[:2]
        for rows in ([], [a, a], [b, a], [a, dict(b, login="Other")],
                     [dict(a, activity={"starstruck": 2**53})]):
            with self.assertRaises(ValueError):
                series(rows)

    def test_create_once_and_preserve_first_output(self):
        with TemporaryDirectory() as tmp:
            target = Path(tmp) / "explore.html"
            with self.assertRaises(ValueError):
                explore(sample_archive(), target.with_suffix(".txt"))
            explore(sample_archive(), target)
            self.assertIn("@Sandpiper", target.read_text(encoding="utf-8"))
            with self.assertRaises(FileExistsError):
                explore(sample_archive(), target, example=True)
