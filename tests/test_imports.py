import codecs
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from ledger.history import instant, load_snapshot, save_snapshot
from ledger.profile import scan
from tests.test_history import sample
from tests.test_profile import PAGE


class FileImports(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "input"

    def test_native_redirects_preserve_labels_and_json(self):
        for encoding, marker in (("utf-16-le", codecs.BOM_UTF16_LE),
                                 ("utf-16-be", codecs.BOM_UTF16_BE),
                                 ("utf-8", codecs.BOM_UTF8)):
            with self.subTest(encoding=encoding):
                data = sample(example="Gold")
                self.path.write_bytes(marker + json.dumps(data).encode(encoding))
                self.assertEqual(load_snapshot(self.path), data)
                self.path.write_bytes(marker + PAGE.encode(encoding))
                self.assertEqual(scan("Demo", self.path)["badges"]["pull-shark"], "Bronze")

    def test_duplicate_key_and_truncation_checks_still_apply(self):
        self.path.write_bytes('{"version":1,"version":2}'.encode("utf-16"))
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            load_snapshot(self.path)
        self.path.write_bytes(PAGE.encode("utf-16")[:-1])
        with self.assertRaises(ValueError):
            scan("Demo", self.path)

    def test_native_saves_are_utf8_and_reusable(self):
        data = sample(a="Silver")
        save_snapshot(self.path, data)
        self.assertEqual(json.loads(self.path.read_bytes().decode("utf-8")), data)

    def test_varying_fraction_widths_have_identical_semantics(self):
        for length in range(1, 7):
            digits = "123456"[:length]
            time = instant(f"2026-04-01T00:00:01.{digits}+02:00")
            self.assertEqual(time.microsecond, int(digits.ljust(6, "0")))
            self.assertEqual(time.day, 31)
