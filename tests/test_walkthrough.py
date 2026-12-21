"""Run the offline walkthrough with a virtual clock so dates never collide."""
import contextlib
from datetime import datetime, timezone
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from ledger.__main__ import main


class WalkthroughTests(unittest.TestCase):
    @patch("ledger.profile.urlopen", side_effect=AssertionError("unexpected network call"))
    @patch("ledger.profile.datetime")
    def test_documented_timeline(self, clock, network):
        examples = Path(__file__).resolve().parents[1] / "examples"
        clock.now.side_effect = [datetime(2026, 1, n, tzinfo=timezone.utc) for n in (1, 2)]
        with TemporaryDirectory() as tmp, contextlib.redirect_stdout(StringIO()) as output, \
                contextlib.redirect_stderr(StringIO()):
            for name in ("first", "later"):
                main(["scan", "Sandpiper", "--from-html", str(examples / (name + ".html")),
                      "--archive", tmp])
            folder = str(Path(tmp) / "user-sandpiper")
            main(["timeline", folder])
            self.assertIn("pull-shark: upgraded (Base -> Bronze)", output.getvalue())
            self.assertIn("quickdraw: no longer visible (Base -> -)", output.getvalue())
            for filename, extra in (("history", []), ("summary", ["--redact"])):
                path = Path(tmp) / (filename + ".html")
                main(["report", folder, str(path), *extra])
                self.assertEqual("Sandpiper" in path.read_text(encoding="utf-8"), not extra)
            main(["csv", folder, tmp + "/table.csv"])
            self.assertIn("pull-shark", (Path(tmp) / "table.csv").read_text(encoding="utf-8-sig"))
