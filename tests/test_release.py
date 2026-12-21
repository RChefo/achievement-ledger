from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

from build import ROOT, SOURCES, build
from ledger.explorer import explore, sample_archive
from release import DEMO, DIST, METADATA, WHEEL, manifest, stage


class ReleaseTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.archive = build(self.root)
        self.wheel = self.root / WHEEL

    def wheel_fixture(self, stale=False):
        with ZipFile(self.wheel, "w") as wheel:
            for name in SOURCES:
                wheel.writestr(name, b"old" if stale and name.endswith(".css")
                               else (ROOT / name).read_bytes())
            for name in METADATA:
                wheel.writestr(f"{DIST}.dist-info/{name}", b"fixture")

    def test_checksums_and_existing_destinations(self):
        self.wheel_fixture()
        lines = manifest(self.archive, self.wheel).splitlines()
        self.assertEqual([x.split()[1] for x in lines], [self.archive.name, self.wheel.name])
        with self.assertRaises(FileExistsError):
            stage(self.root)

    def test_unexpected_files_and_stale_sources_block_staging(self):
        self.wheel_fixture(stale=True)
        with self.assertRaisesRegex(ValueError, "Stale"):
            manifest(self.archive, self.wheel)
        self.wheel_fixture()
        with ZipFile(self.wheel, "a") as wheel:
            wheel.writestr("saved-profile.json", b"{}")
        with self.assertRaisesRegex(ValueError, "Unexpected"):
            manifest(self.archive, self.wheel)

    def test_example_manifest_rejects_any_nonstandard_reading(self):
        self.wheel_fixture()
        example = self.root / DEMO
        explore(sample_archive(), example, example=True)
        self.assertIn("  " + DEMO + "\n", manifest(self.archive, self.wheel, example))
        example.write_bytes(example.read_bytes().replace(b"Fictional data", b"Personal data"))
        with self.assertRaisesRegex(ValueError, "fictional"):
            manifest(self.archive, self.wheel, example)
