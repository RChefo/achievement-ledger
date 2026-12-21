from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from ledger.history import save_snapshot
from ledger.timeline import collection, record, text_timeline, timeline
from tests.test_history import sample


class TimelineTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def put(self, filename, **data):
        save_snapshot(self.root / filename, dict(sample(a="Bronze"), **data))

    def test_archive_isolates_accounts_and_normalizes_names(self):
        base = sample(x="Gold")
        first = record(self.root, base)
        second = record(self.root, dict(base, login="DEMO", read_at="2026-10-13T12:00:00Z"))
        other = record(self.root, dict(base, login="CON"))
        self.assertEqual(first.parent, second.parent)
        self.assertEqual(other.parent.name, "user-con")
        self.assertEqual(len(collection(first.parent)), 2)
        self.assertIn("20261012T133200", first.name)

    def test_archive_preserves_existing_readings(self):
        base = sample(x="Silver")
        path = record(self.root, base)
        for stamp in (base["read_at"], "2021-01-01T00:00:00Z"):
            with self.assertRaisesRegex(ValueError, "already"):
                record(self.root, dict(base, read_at=stamp))
        self.assertEqual(collection(path.parent), [base])

    def test_chronological_across_timezones_and_identical_copies(self):
        self.put("z.json", read_at="2026-04-02T01:00:00+03:00")
        self.put("a.json", read_at="2026-04-01T23:00:00Z", badges={"a": "Silver"})
        self.put("copy.json", read_at="2026-04-01T23:00:00Z", badges={"a": "Silver"})
        items = collection(self.root)
        self.assertEqual(len(items), 2)
        result = timeline(items)
        self.assertIsNone(result["entries"][0]["changes"])
        self.assertIn("upgraded (Bronze -> Silver)", "\n".join(text_timeline(result)))

    def test_mixed_accounts_and_collisions(self):
        self.put("base.json")
        self.put("next.json", badges={"x": "Base"})
        with self.assertRaisesRegex(ValueError, "Conflicting"):
            collection(self.root)
        self.put("another.json", login="other")
        with self.assertRaisesRegex(ValueError, "one profile"):
            collection(self.root)

    def test_bad_input_does_not_produce_partial_output(self):
        with self.assertRaisesRegex(ValueError, "No JSON"):
            collection(self.root)
        self.put("first.json")
        (self.root / "incomplete.json").write_bytes(b"{")
        with self.assertRaisesRegex(ValueError, "incomplete.json"):
            collection(self.root)
