import unittest
from unittest.mock import patch

from ledger.doctor import diagnose, healthy


class DoctorTests(unittest.TestCase):
    @patch("ledger.doctor.shutil.which", return_value=None)
    @patch("ledger.doctor.fetch", side_effect=AssertionError("gh"))
    @patch("ledger.doctor.scan", side_effect=AssertionError("network"))
    def test_default_offline_and_optional_gh(self, scan, fetch, which):
        result = diagnose()
        self.assertTrue(healthy(result))
        self.assertNotIn("account", result)

    @patch("ledger.doctor.shutil.which", return_value="sensitive-path")
    @patch("ledger.doctor.fetch", return_value={"login": "owner"})
    @patch("ledger.doctor.scan", side_effect=OSError("sensitive-host"))
    def test_independent_checks_do_not_reveal_names_or_details(self, scan, fetch, which):
        result = diagnose("other")
        self.assertEqual(result["account"], "mismatch")
        self.assertEqual(result["public_profile"], "request failed")
        self.assertFalse(healthy(result))
        for private in ("sensitive", "owner", "other"):
            self.assertNotIn(private, str(result))

    @patch("ledger.doctor.files", side_effect=FileNotFoundError)
    def test_broken_install(self, files):
        self.assertFalse(healthy(diagnose()))
