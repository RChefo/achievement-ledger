from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from ledger.profile import login, parse_page, scan

PAGE = """
<title>Demo / Achievements · GitHub</title>
<span class="achievement-tier-label achievement-tier-label--silver">x3</span>
<details data-achievement-slug="quickdraw"><summary>Quickdraw</summary></details>
<details data-achievement-slug="pull-shark">
<span class="achievement-tier-label other achievement-tier-label--bronze">x2</span>
</details>
"""


class ProfileTests(unittest.TestCase):
    def test_display_name_is_optional_and_never_substitutes_for_login(self):
        for display in ("The Example", "Nadia (she/her)", "山田 &amp; Zoë"):
            page = PAGE.replace("Demo /", f"Demo ({display}) /")
            self.assertEqual(parse_page("demo", page), parse_page("Demo", PAGE))
        for prefix in ("Different (Demo)", "Demo-2 (Demo)", "Demo alternative", "Demo ()"):
            with self.assertRaises(ValueError):
                parse_page("demo", PAGE.replace("Demo /", prefix + " /"))
        with self.assertRaises(ValueError):
            parse_page("demo", PAGE + "<title></title>")

    def test_ignores_sidebar_and_reads_tiers(self):
        social_link = '<svg role="img"><title id="social">Network</title></svg>'
        self.assertEqual(parse_page("Demo", PAGE + social_link), parse_page("Demo", PAGE))
        with self.assertRaises(ValueError):
            parse_page("Demo", "<svg><title>Demo / Achievements</title></svg>"
                       '<details data-achievement-slug="quickdraw"></details>')
        self.assertEqual(parse_page("demo", PAGE), {"quickdraw": "Base", "pull-shark": "Bronze"})
        for tier, multiplier in (("silver", "×3"), ("gold", "x4")):
            page = PAGE.replace("bronze", tier).replace("x2", multiplier)
            self.assertEqual(parse_page("DEMO", page)["pull-shark"], tier.title())

    def test_contradictory_or_missing_tier_signals_fail_closed(self):
        img = '<img src="https://example.org/pull-shark-silver-123.png">'
        for page in (PAGE.replace("x2", "x4"), PAGE.replace("x2", ""),
                     PAGE.replace("Achievements", "AchievementsArchive"),
                     PAGE.replace(">x2", ">" + img + "x2"),
                     PAGE.replace("</span>\n</details>", "</details>")):
            with self.subTest(page=page), self.assertRaises(ValueError):
                parse_page("Demo", page)

    def test_tier_modifier_alone_cannot_silently_downgrade(self):
        page = PAGE.replace("achievement-tier-label other ", "")
        self.assertEqual(parse_page("Demo", page)["pull-shark"], "Bronze")
        stripped = page.replace('class="achievement-tier-label--bronze"',
                                'class="renamed"').replace(">x2", '><img src="pull-shark-bronze-abc.png">x2')
        with self.assertRaises(ValueError):
            parse_page("Demo", stripped)

    def test_rejects_unsafe_logins(self):
        for name in ("", "x" * 40, "x--y", "a/", "a?", "-x", "x-", "x.exe", None):
            with self.subTest(name=name), self.assertRaises(ValueError):
                login(name)
        self.assertEqual(login("demo-2"), "demo-2")

    def test_fails_closed_on_mismatched_empty_or_partial_pages(self):
        for page in ("", "<title>Demo / Achievements</title>", PAGE.replace("Demo", "other"),
                     PAGE.rstrip()[:-10], PAGE + PAGE, PAGE.replace("bronze", "platinum")):
            with self.subTest(page=page), self.assertRaises(ValueError):
                parse_page("demo", page)

    @patch("ledger.profile.urlopen", side_effect=AssertionError("offline"))
    def test_local_page_never_needs_network(self, _):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "saved.html"
            path.write_text(PAGE, encoding="utf-8")
            result = scan("Demo", path)
            self.assertEqual(result["source"], "file")
            self.assertNotIn("html", str(result))

    @patch("ledger.profile.urlopen")
    def test_public_request_has_no_authorization(self, opened):
        opened.return_value.__enter__.return_value.read.return_value = PAGE.encode()
        self.assertEqual(scan("demo")["source"], "public")
        req = opened.call_args.args[0]
        self.assertEqual(req.full_url, "https://github.com/demo?tab=achievements")
        self.assertFalse(req.has_header("Authorization"))

    @patch("ledger.profile.MAX_BYTES", 20)
    @patch("ledger.profile.urlopen")
    def test_response_size_limit(self, opened):
        opened.return_value.__enter__.return_value.read.return_value = PAGE.encode()
        with self.assertRaisesRegex(ValueError, "limit"):
            scan("Demo")
