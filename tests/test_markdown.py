from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from ledger.history import save_snapshot
from ledger.markdown import summary
from ledger.__main__ import main
from tests.test_history import sample


class MarkdownTests(unittest.TestCase):
    def test_emits_only_measured_cards(self):
        data = dict(sample(yolo="Base", **{"pull-shark": "Silver"}), activity={"pull-shark": 375})
        self.assertEqual(summary(data), "| Achievement | Observed tier |\n| --- | --- |\n"
                                        "| Pull Shark | Silver |\n| YOLO | Base |\n")
        self.assertIn("Demo?achievement=pull-shark&tab=achievements", summary(data, linked=True))
        with self.assertRaisesRegex(ValueError, "public"):
            summary(dict(data, source="file"), linked=True)

    def test_command_writes_standalone_file(self):
        with TemporaryDirectory() as tmp:
            data = sample(quickdraw="Base")
            source = Path(tmp) / "record.json"
            target = Path(tmp) / "summary.md"
            save_snapshot(source, data)
            main(["markdown", str(source), "--out", str(target)])
            self.assertEqual(target.read_text(encoding="utf-8"), summary(data))
