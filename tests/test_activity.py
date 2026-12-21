import unittest
from unittest.mock import patch

from ledger.activity import describe, estimate, milestone_message, totals
from ledger.history import changes, validate
from tests.test_history import sample


def page(key, rows, cursor=None, login="demo"):
    return {"login": login, "pullRequests": {"totalCount": 92},
            key: {"nodes": rows, "pageInfo": {"hasNextPage": bool(cursor), "endCursor": cursor}}}


class ActivityTests(unittest.TestCase):
    @patch("ledger.activity.fetch")
    def test_independent_answers_need_both_signals(self, fetch):
        def accepted(own, picker):
            return {"isAnswer": True, "discussion": {
                "repository": {"isPrivate": False, "nameWithOwner": "example/sample"},
                "viewerDidAuthor": own, "answerChosenBy": picker}}
        other = {"isViewer": False}
        comments = [accepted(False, other), accepted(True, other),
                    accepted(False, {"isViewer": True}), accepted(False, None),
                    accepted(False, {})]
        fetch.side_effect = [page("repositories", []),
                             page("repositoryDiscussionComments", comments)] * 2
        self.assertEqual(totals("demo")["galaxy-brain"], 5)
        self.assertEqual(totals("demo", independent_answers=True)["galaxy-brain"], 1)

    def test_answer_scope_changes_do_not_imply_lost_answers(self):
        base = dict(sample(a="Base"), activity={"galaxy-brain": 4, "starstruck": 1})
        other = dict(base, answer_scope="independent", activity={"galaxy-brain": 1, "starstruck": 1})
        self.assertEqual(changes(base, other)["comparable"], ["starstruck"])
        self.assertIn("accepted by others", describe(other))
        self.assertIn("galaxy-brain", changes(other, other)["comparable"])
        with self.assertRaisesRegex(ValueError, "answer scope"):
            validate(dict(base, answer_scope=False))

    def test_silver_has_only_one_next_target(self):
        for slug, count in (("pull-shark", 128), ("starstruck", 512), ("galaxy-brain", 16)):
            data = dict(sample(**{slug: "Silver"}), activity={slug: count})
            row = estimate(data, slug)
            message = milestone_message(row)
            self.assertEqual(message, f"{row['gold_gap']:,} to Gold")
            self.assertIn(message, describe(data))

    def test_same_count_before_and_after_profile_update(self):
        reading = dict(sample(**{"pull-shark": "Bronze"}), activity={"pull-shark": 128})
        self.assertIn("Check the profile later", describe(reading))
        reading["badges"]["pull-shark"] = "Silver"
        self.assertEqual(describe(reading).count("896 to Gold"), 1)

    @patch("ledger.activity.fetch")
    def test_public_pr_scope_counts_across_pages(self, fetch):
        public = {"repository": {"isPrivate": False}}
        private = {"repository": {"isPrivate": True}}
        fetch.side_effect = [
            page("repositories", []),
            page("pullRequests", [public, private], "after"),
            page("pullRequests", [private, public]),
            page("repositoryDiscussionComments", []),
        ]
        counts = totals("demo", public_prs=True)
        self.assertEqual(counts["pull-shark"], 2)
        self.assertEqual(fetch.call_count, 4)

    def test_mixed_scopes_do_not_create_false_drops(self):
        base = dict(sample(a="Gold"), activity={"pull-shark": 42, "starstruck": 10})
        public = dict(base, pr_scope="public", activity={"pull-shark": 4, "starstruck": 12})
        self.assertEqual(changes(base, public)["comparable"], ["starstruck"])
        self.assertIn("public repositories", describe(public))
        with self.assertRaises(ValueError):
            validate(dict(base, pr_scope="unknown"))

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
