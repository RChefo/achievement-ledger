"""Prepare and verify both distributions locally. Never publish or tag."""
from hashlib import sha256
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from build import ROOT, SOURCES, build
from ledger import __version__

DIST = f"achievement_ledger-{__version__}"
WHEEL = f"{DIST}-py3-none-any.whl"
METADATA = {"METADATA", "WHEEL", "entry_points.txt", "top_level.txt", "RECORD"}


def verify_members(path, extras):
    expected = set(SOURCES) | extras
    with ZipFile(path) as package:
        names = package.namelist()
        if len(names) != len(expected) or set(names) != expected:
            raise ValueError(f"Unexpected distribution contents in {path.name}")
        for name in SOURCES:
            raw = (ROOT / name).read_bytes().replace(b"\r\n", b"\n")
            if package.read(name).replace(b"\r\n", b"\n") != raw:
                raise ValueError(f"Stale runtime file in {path.name}: {name}")


def manifest(portable, wheel):
    verify_members(portable, {"__main__.py"})
    verify_members(wheel, {f"{DIST}.dist-info/{name}" for name in METADATA})
    return "".join(f"{sha256(path.read_bytes()).hexdigest()}  {path.name}\n"
                   for path in (portable, wheel))


def stage(destination):
    if destination.exists():
        raise FileExistsError(f"Choose a new staging directory: {destination}")
    with TemporaryDirectory() as tmp:
        folder = Path(tmp)
        portable = build(folder)
        wheel = folder / WHEEL
        env = dict(os.environ, SOURCE_DATE_EPOCH="946684800")
        subprocess.run([sys.executable, "-m", "pip", "wheel", "--no-deps", "--wheel-dir",
                        str(folder), str(ROOT)], env=env, check=True)
        checksums = manifest(portable, wheel)
        destination.mkdir(parents=True)
        for path in (portable, wheel):
            (destination / path.name).write_bytes(path.read_bytes())
        (destination / "SHA256SUMS.txt").write_bytes(checksums.encode("ascii"))
        return destination


if __name__ == "__main__":
    print(stage(ROOT / "dist" / f"v{__version__}"))
