"""Assemble a reproducible, source-only Python zip application."""
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parent
SOURCES = (
    "ledger/__init__.py",
    "ledger/__main__.py",
    "ledger/activity.py",
    "ledger/history.py",
    "ledger/profile.py",
    "ledger/project.py",
    "ledger/report.py",
    "ledger/report.css",
    "ledger/explorer.py",
    "ledger/explorer.js",
    "ledger/explorer.css",
    "ledger/timeline.py",
    "ledger/table.py",
    "ledger/guide.py",
    "ledger/award.py",
    "ledger/doctor.py",
    "ledger/markdown.py",
)


def build(folder):
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / "achievement-ledger.pyz"
    files = {"__main__.py": b"from ledger.__main__ import main\nmain()\n"}
    for name in SOURCES:
        files[name] = (ROOT / name).read_bytes().replace(b"\r\n", b"\n")
    with ZipFile(path, "w") as archive:
        for name, content in sorted(files.items()):
            info = ZipInfo(name, (1980, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(info, content)
    checksum = sha256(path.read_bytes()).hexdigest()
    (folder / "SHA256SUMS.txt").write_bytes(f"{checksum}  {path.name}\n".encode("ascii"))
    return path


if __name__ == "__main__":
    print(build(ROOT / "dist"))
