"""Check that a fresh installation can work without the source directory."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory


def verify():
    executable = shutil.which("achievement-ledger")
    if executable is None:
        raise SystemExit("Install the wheel first. The console command is missing.")
    archive = Path("dist/achievement-ledger.pyz").resolve(strict=True)
    with TemporaryDirectory() as tmp:
        def run(*args):
            return subprocess.check_output(args, cwd=tmp, text=True, timeout=30).strip()

        expected = run(sys.executable, "-I", str(archive), "--version")
        if run(executable, "--version") != expected:
            raise SystemExit("Archive and installed command have different versions")
        file = Path(tmp) / "profile.html"
        file.write_text(
            '<title>Demo / Achievements</title>'
            '<details data-achievement-slug="quickdraw"></details>', encoding="utf-8")
        result = run(executable, "scan", "Demo", "--from-html", str(file),
                     "--json", "--save", "sample.json")
        if json.loads(result)["badges"] != {"quickdraw": "Base"}:
            raise SystemExit("Installed scan returned unexpected cards")
        run(executable, "report", "sample.json", "report.html")
        run(sys.executable, "-I", str(archive), "report", "sample.json", "portable.html")
        installed = (Path(tmp) / "report.html").read_bytes()
        portable = (Path(tmp) / "portable.html").read_bytes()
        if installed != portable or b"@media print" not in installed:
            raise SystemExit("The reports differ or lack their packaged stylesheet")
        run(executable, "explore", "--example", "example.html")
        run(sys.executable, "-I", str(archive), "explore", "--example", "demo.html")
        explorer = (Path(tmp) / "example.html").read_bytes()
        if (explorer != (Path(tmp) / "demo.html").read_bytes() or b"function graph" not in explorer
                or b"@media (forced-colors:active)" not in explorer):
            raise SystemExit("The explorers differ or lack packaged resources")
        print(f"{expected} produced identical reports from both distributions")


if __name__ == "__main__":
    verify()
