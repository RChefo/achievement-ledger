from contextlib import redirect_stdout, redirect_stderr
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from ledger.__main__ import main
from tests.test_history import sample


class CommandTests(unittest.TestCase):
    def capture(self, *args, exit_code=None):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            if exit_code is None:
                main(args)
            else:
                with self.assertRaises(SystemExit) as stop:
                    main(args)
                self.assertEqual(stop.exception.code, exit_code)
        return out.getvalue(), err.getvalue()

    @patch("ledger.__main__.progress")
    def test_progress_json_is_a_reusable_snapshot(self, fetch):
        fetch.return_value = dict(sample(test="Bronze"), activity={"starstruck": 0})
        with TemporaryDirectory() as tmp:
            out, err = self.capture("progress", "Demo", "--json", "--archive", tmp)
            self.assertEqual(json.loads(out), fetch.return_value)
            self.assertIn("Saved", err)
            self.assertEqual(len(list(Path(tmp).rglob("*.json"))), 1)

    def test_bad_args_and_unreadable_files_have_different_exit_codes(self):
        out, err = self.capture("diff", exit_code=2)
        self.assertEqual(out, "")
        self.assertIn("required", err)
        with TemporaryDirectory() as tmp:
            out, err = self.capture("diff", tmp + "/none", tmp + "/other", exit_code=1)
            self.assertFalse(out)
            self.assertIn("ledger:", err)
            self.assertNotIn("Traceback", err)

    def test_guide_json_has_no_diagnostics(self):
        out, err = self.capture("guide", "Quickdraw", "--json")
        self.assertEqual(json.loads(out)[0]["badge"], "quickdraw")
        self.assertEqual(err, "")
