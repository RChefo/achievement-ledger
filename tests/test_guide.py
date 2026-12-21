import unittest
from ledger.activity import TARGETS
from ledger.guide import entries, guide_text


class GuideTests(unittest.TestCase):
    def test_all_planning_targets_have_sources_and_match_progress(self):
        rows = {r["badge"]: r for r in entries()}
        for key, targets in TARGETS.items():
            self.assertEqual(tuple(rows[key]["milestones"].values()), targets)
        for row in rows.values():
            self.assertTrue(row["source"].startswith("https://"))
        self.assertEqual(rows["open-sourcerer"]["milestones"], {})
        self.assertEqual(rows["mars-2020-contributor"]["availability"], "Historical")

    def test_lookup_by_name_and_no_silent_fallback(self):
        one = list(entries("Pull Shark"))
        self.assertEqual(len(one), 1)
        self.assertEqual(one, list(entries("pull-shark")))
        self.assertIn("Gold 1,024", "\n".join(guide_text(one)))
        with self.assertRaisesRegex(ValueError, "Unknown"):
            list(entries("Not a badge"))
