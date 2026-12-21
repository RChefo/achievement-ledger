from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from ledger.history import changes, compare, load_snapshot, save_snapshot, validate


def sample(**cards):
    return {"version": 1, "login": "Demo", "source": "public",
            "read_at": "2026-10-12T13:32:00+00:00", "badges": cards}


class HistoryTests(unittest.TestCase):
    def test_threshold_crossing_is_not_a_badge_change(self):
        base = sample(**{"pull-shark": "Bronze"})
        old = dict(base, activity={"pull-shark": 127, "starstruck": 3})
        new = dict(base, activity={"pull-shark": 128, "starstruck": 1, "galaxy-brain": 4})
        result = changes(old, new)
        self.assertEqual(result["badges"], [])
        self.assertEqual(result["comparable"], ["pull-shark", "starstruck"])
        self.assertEqual([r["delta"] for r in result["activity"]], [1, -2])
        self.assertEqual(changes(base, new)["comparable"], [])

    def test_measured_zero_is_distinct_from_missing(self):
        base = sample(a="Base")
        observed = dict(base, activity={"starstruck": 0})
        result = changes(observed, observed)
        self.assertEqual(result["comparable"], ["starstruck"])
        self.assertEqual(result["activity"], [])

    def test_version_and_time_are_unambiguous(self):
        data = sample(a="Base")
        for version in (True, 1.0):
            with self.assertRaises(ValueError):
                validate(dict(data, version=version))
        for stamp in ("0001-01-01T00:00:00+12:00", "2026-01-01X13:32:00+00:00",
                      "2026-10-12T13:32:00+01:70"):
            with self.assertRaises(ValueError):
                validate(dict(data, read_at=stamp))
        self.assertEqual(compare(data, dict(data, read_at="2026-10-12T13:32:00Z")), [])

    def test_duplicate_keys_and_excess_size(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "record.json"
            with self.assertRaisesRegex(ValueError, "too large"):
                save_snapshot(path, sample(**{"a" * 128000: "Base"}))
            self.assertFalse(path.exists())
            path.write_bytes(b'{"badges":{"x":"Gold","x":"Base"}}')
            with self.assertRaisesRegex(ValueError, "Duplicate"):
                load_snapshot(path)

    def test_visibility_is_distinct_from_a_tier_change(self):
        old = sample(a="Bronze", b="Silver", c="Gold", d="Base")
        new = sample(a="Gold", b="Bronze", d="Base", e="Base")
        new["login"] = "demo"
        events = compare(old, new)
        self.assertEqual([row["change"] for row in events],
                         ["upgraded", "lower tier shown", "no longer visible", "newly visible"])
        self.assertIsNone(events[-1]["before"])
        self.assertEqual(compare(old, old), [])

    def test_rejects_mixed_users_and_reversed_dates(self):
        data = sample(a="Gold")
        with self.assertRaisesRegex(ValueError, "profiles"):
            compare(data, dict(data, login="someone"))
        with self.assertRaisesRegex(ValueError, "older"):
            compare(data, dict(data, read_at="2026-10-12T14:30:00+02:00"))

    def test_bad_formats(self):
        data = sample(a="Gold")
        for item in (None, [], {}, sample(), sample(a="x5"), sample(**{"<b>": "Bronze"}),
                     dict(data, version=2), dict(data, read_at="2020-01-01"), dict(data, source="x")):
            with self.subTest(item=item), self.assertRaises(ValueError):
                validate(item)

    def test_immutable_save_and_roundtrip(self):
        with TemporaryDirectory() as tmp:
            file = Path(tmp) / "before.json"
            data = sample(a="Silver")
            save_snapshot(file, data)
            with self.assertRaises(FileExistsError):
                save_snapshot(file, sample(a="Gold"))
            self.assertEqual(load_snapshot(file), data)
            file.write_bytes(b"x" * 130000)
            with self.assertRaisesRegex(ValueError, "too large"):
                load_snapshot(file)
