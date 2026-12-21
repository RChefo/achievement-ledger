import subprocess
import unittest
from unittest.mock import patch

from ledger.activity import fetch, totals
from tests.test_activity import page


class TransportTests(unittest.TestCase):
    @patch("ledger.activity.subprocess.run")
    def test_cli_errors_do_not_disclose_stderr(self, run):
        for exc, message in (
            (FileNotFoundError(), "Install GitHub CLI"),
            (subprocess.TimeoutExpired("gh", 40), "timed out"),
            (subprocess.CalledProcessError(1, "gh", stderr=b"sensitive"), "auth status"),
        ):
            run.side_effect = exc
            with self.assertRaisesRegex(ValueError, message) as caught:
                fetch("query")
            self.assertNotIn("sensitive", str(caught.exception))

    @patch("ledger.activity.subprocess.run")
    def test_partial_graphql_data_is_not_a_result(self, run):
        for raw in (b'{"data":{"viewer":{}},"errors":[{"message":"hidden"}]}',
                    b'{"data":null}', b"not JSON"):
            run.return_value.stdout = raw
            with self.assertRaisesRegex(ValueError, "Incomplete"):
                fetch("query")

    @patch("ledger.activity.fetch")
    def test_missing_counts_and_pagination_flags_are_errors(self, call):
        for count in (-1, None, False, "500"):
            call.return_value = page("repositories", [{"stargazerCount": count}])
            with self.assertRaisesRegex(ValueError, "Invalid"):
                totals("demo")
        response = page("repositories", [])
        response["repositories"]["pageInfo"]["hasNextPage"] = None
        call.return_value = response
        with self.assertRaisesRegex(ValueError, "Invalid"):
            totals("demo")
