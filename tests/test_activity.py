import unittest
from unittest.mock import patch

from ledger.activity import describe, estimate, totals
from ledger.history import validate
from tests.test_history import sample


def page(key, rows, cursor=None, login="demo"):
    return {"login": login, "pullRequests": {"totalCount": 92},
            key: {"nodes": rows, "pageInfo": {"hasNextPage": bool(cursor), "endCursor": cursor}}}


class ActivityTests(unittest.TestCase):
    @patch("ledger.activity.fetch")
    def test_pages_count_only_public_answers_and_one_project(self, fetch):
        def answer(repo, private=False):
            repository = {"isPrivate": private, "nameWithOwner": repo}
            return {"isAnswer": True, "discussion": {"repository": repository}}
        fetch.side_effect = [
            page("repositories", [{"stargazerCount": 14}], "A"),
            page("repositories", [{"stargazerCount": 18}]),
            page("repositoryDiscussionComments", [answer("Community/community"),
                                                   answer("hidden/id", True)], "B"),
            page("repositoryDiscussionComments", [answer("project/open"), {"isAnswer": False}]),
        ]
        self.assertEqual(totals("Demo"), {"pull-shark": 92, "starstruck": 18, "galaxy-brain": 1})
        self.assertEqual(fetch.call_count, 4)

    @patch("ledger.activity.fetch")
    def test_no_data_mixing_or_cursor_loops(self, fetch):
        fetch.return_value = page("repositories", [], "repeat")
        with self.assertRaisesRegex(ValueError, "username"):
            totals("someone")
        with self.assertRaisesRegex(ValueError, "Incomplete"):
            totals("demo")

    def test_gap_does_not_override_profile(self):
        data = sample(**{"pull-shark": "Bronze"})
        data["activity"] = {"pull-shark": 92}
        row = estimate(data, "pull-shark")
        self.assertEqual((row["next"], row["gap"], row["gold_gap"]), ("Silver", 36, 932))
        self.assertIsNone(estimate(data, "pair-extraordinaire")["gap"])
        data["activity"]["pull-shark"] = 130
        self.assertEqual(estimate(data, "pull-shark")["tier"], "Bronze")
        self.assertIn("Check eligibility", describe(data))
        data["badges"]["pull-shark"] = "Gold"
        self.assertIsNone(estimate(data, "pull-shark")["next"])

    def test_reject_bad_counts(self):
        for value in (False, -1, [], "18"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                validate(dict(sample(a="Base"), activity={"starstruck": value}))
