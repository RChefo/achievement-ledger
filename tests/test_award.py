import unittest
from unittest.mock import patch
from ledger.award import first_unlock, inspect_award

HTML = """<h3>Pull Shark</h3>
<time datetime="2018-10-01T15:32:33Z"></time>
<div class="TimelineItem achievement-history-unlocked-at">
<div><relative-time datetime="2022-01-05T13:22:00Z"></relative-time></div>
</div><a href="/owner/private/pull/12">Sensitive title</a>"""


class AwardTests(unittest.TestCase):
    def test_ambiguous_or_wrong_details_are_rejected(self):
        for page in (HTML.replace("Pull Shark", "YOLO"), HTML + HTML, HTML.replace(
                "achievement-history-unlocked-at", "unknown")):
            with self.assertRaises(ValueError):
                first_unlock("pull-shark", page)

    @patch("ledger.award.urlopen")
    @patch("ledger.award.scan", return_value={"badges": {"pull-shark": "Silver"}})
    def test_history_date_is_independent_of_current_tier(self, scan, request):
        request.return_value.__enter__.return_value.read.return_value = HTML.encode()
        result = inspect_award("Demo", "Pull Shark")
        self.assertEqual(result["first_unlocked"], "2022-01-05T13:22:00+00:00")
        self.assertEqual(result["tier"], "Silver")
        self.assertNotIn("private", str(result))
        self.assertNotIn("Sensitive", str(result))

    @patch("ledger.award.urlopen")
    @patch("ledger.award.scan", return_value={"badges": {"quickdraw": "Base"}})
    def test_cannot_request_nonvisible_cards(self, scan, request):
        for name in ("Yolo", "../other"):
            with self.assertRaises(ValueError):
                inspect_award("Demo", name)
        request.assert_not_called()
