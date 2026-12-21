import csv
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from ledger.table import rows, write_table
from tests.test_history import sample


class ExportTests(unittest.TestCase):
    def test_round_trip_separates_missing_zero_and_gold(self):
        data = dict(sample(**{"quickdraw": "Base", "pull-shark": "Gold"}),
                    activity={"pull-shark": 1070, "starstruck": 0})
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "milestones.csv"
            write_table([data], path)
            with path.open(encoding="utf-8-sig", newline="") as handle:
                table = {row["achievement"]: row for row in csv.DictReader(handle)}
            self.assertEqual(len(table), 5)
            self.assertEqual(table["starstruck"]["activity"], "0")
            self.assertEqual(table["starstruck"]["visible"], "0")
            self.assertEqual(table["starstruck"]["estimated_gap"], "16")
            self.assertEqual(table["galaxy-brain"]["activity"], "")
            self.assertEqual(table["quickdraw"]["next_tier"], "")
            self.assertEqual(table["pull-shark"]["tier"], "Gold")
            self.assertEqual(table["pull-shark"]["next_tier"], "")
            self.assertNotIn("Demo", path.read_text(encoding="utf-8-sig"))
            with self.assertRaises(FileExistsError):
                write_table([data], path)

    def test_export_tracks_future_badges_and_multiple_readings(self):
        data = sample(**{"future-name": "Base"})
        changes = [row for row in rows([data, data]) if row["achievement"] == "future-name"]
        self.assertEqual(len(changes), 2)
        self.assertEqual(changes[0]["visible"], 1)
