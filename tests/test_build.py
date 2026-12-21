from hashlib import sha256
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

from build import build, SOURCES
from ledger import __version__
from tests.test_profile import PAGE


class PortableTests(unittest.TestCase):
    def test_two_builds_match_and_include_only_runtime_files(self):
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            first, second = build(folder / "a"), build(folder / "b")
            self.assertEqual(first.read_bytes(), second.read_bytes())
            with ZipFile(first) as archive:
                self.assertEqual(set(archive.namelist()), {"__main__.py", *SOURCES})
            digest = sha256(first.read_bytes()).hexdigest()
            self.assertEqual((first.parent / "SHA256SUMS.txt").read_text(),
                             f"{digest}  {first.name}\n")

    def test_archive_runs_from_outside_checkout(self):
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            executable = build(folder)

            def run(*args):
                proc = subprocess.run([sys.executable, "-I", str(executable), *args],
                                      cwd=folder, capture_output=True, text=True, timeout=30)
                self.assertEqual(proc.returncode, 0, proc.stderr)
                return proc.stdout

            self.assertIn(__version__, run("--version"))
            (folder / "profile.html").write_text(PAGE, encoding="utf-8")
            self.assertIn("Bronze", run("scan", "Demo", "--from-html", "profile.html",
                                        "--save", "snapshot.json"))
            self.assertIn("No visible", run("diff", "snapshot.json", "snapshot.json"))
            run("report", "snapshot.json", "local.html")
            report = (folder / "local.html").read_text(encoding="utf-8")
            self.assertIn("@media print", report)
            self.assertIn("Quickdraw", report)
