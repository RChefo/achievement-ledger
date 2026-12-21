import unittest
from unittest.mock import patch
from ledger.award import first_unlock, inspect_award, verified_history, verify

HTML = """<h3>Pull Shark</h3>
<time datetime="2018-10-01T15:32:33Z"></time>
<div class="TimelineItem achievement-history-unlocked-at">
<div><relative-time datetime="2022-01-05T13:22:00Z"></relative-time></div>
</div><a href="/owner/private/pull/12">Sensitive title</a>"""


class AwardTests(unittest.TestCase):
    def history(self, *entries, title="Pull Shark"):
        page = HTML.replace("Pull Shark", title)
        rows = "".join(f'<div class="achievement-history-tier"><div>'
                       f'<a href="/hidden">sensitive#42</a> \u00b7 <span>{event}</span></div></div>'
                       for event in entries)
        return f'<badge tier-count="{len(entries)}"></badge>' + page + rows

    def test_verify_only_reports_explicit_ordinals(self):
        page = self.history("2nd pull request merged", "16th pull request merged")
        result = verified_history("pull-shark", "Bronze", page)
        self.assertEqual(result["milestones"], [{"tier": "Base", "count": 2},
                                               {"tier": "Bronze", "count": 16}])
        self.assertNotIn("sensitive", str(result))
        for event, title, count in (("Coauthored with @other123", "Pair Extraordinaire", None),
                                    ("\u2b50 4096 stars", "Starstruck", 4096),
                                    ("2nd accepted answer", "Galaxy Brain", 2),
                                    ("unknown event #12", "Pull Shark", None)):
            item = verified_history(title.lower().replace(" ", "-"), "Base",
                                    self.history(event, title=title))
            self.assertEqual(item["milestones"][0]["count"], count)
            self.assertNotIn("other123", str(item))

    def test_verify_rejects_partial_or_stale_detail(self):
        page = self.history("2nd pull request merged")
        for document in (page, page.replace('tier-count="1"', 'tier-count="2"'),
                         self.history("one", "two")[:-6]):
            with self.assertRaises(ValueError):
                verified_history("pull-shark", "Bronze", document)

    def test_historical_repositories_do_not_create_extra_tiers(self):
        for title in ("Arctic Code Vault Contributor", "Mars 2020 Contributor"):
            slug = title.lower().replace(" ", "-")
            doc = self.history("example/one", "example/two", "summary", title=title)
            doc = doc.replace('tier-count="3"', 'tier-count="1"')
            result = verified_history(slug, "Base", doc)
            self.assertEqual(result["milestones"], [{"tier": "Base", "count": None}])
            self.assertNotIn("example", str(result))
            with self.assertRaises(ValueError):
                verified_history(slug, "Silver", doc.replace('tier-count="1"', 'tier-count="3"'))

    @patch("ledger.award.detail_page")
    @patch("ledger.award.scan")
    def test_verify_reads_the_profile_once_and_all_visible_details(self, scan, read):
        scan.return_value = {"login": "Demo", "read_at": "2026-04-01T00:00:00Z",
                             "badges": {"pull-shark": "Base", "yolo": "Base"}}
        read.side_effect = [self.history("2nd pull request merged"),
                            self.history("Merged without a review", title="YOLO")]
        self.assertEqual([item["badge"] for item in verify("Demo")["awards"]],
                         ["pull-shark", "yolo"])
        scan.assert_called_once_with("Demo")
        self.assertEqual(read.call_count, 2)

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
