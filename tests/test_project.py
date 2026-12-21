import unittest
from unittest.mock import patch

from ledger.project import MERGES, PROJECT, QUESTIONS, collaboration, inspect_project, project_text


def page(nodes, cursor=None):
    return {"nodes": nodes, "pageInfo": {"hasNextPage": bool(cursor), "endCursor": cursor}}


def commit(*roles, cursor=None):
    authors = [{"user": {"isViewer": role} if role is not None else None} for role in roles]
    return {"commit": {"authors": page(authors, cursor)}}


def envelope(**data):
    return {"login": "Sandpiper", "repository": {"id": "R1", "isPrivate": False, **data}}


def metadata(enabled=True):
    return envelope(name="sample", isFork=False, stargazerCount=17, hasDiscussionsEnabled=enabled,
                    issues={"totalCount": 1}, pullRequests={"totalCount": 2},
                    discussionCategories=page([{"isAnswerable": True}]))


def question(number, **other):
    return {"number": number, "isAnswered": False, "locked": False, "closed": False,
            "viewerDidAuthor": False, "category": {"isAnswerable": True}, **other}


class EvidenceTests(unittest.TestCase):
    def test_joint_work_requires_two_users_on_one_commit(self):
        self.assertIs(collaboration(page([commit(True), commit(False)])), False)
        self.assertIs(collaboration(page([commit(True, True)])), False)
        self.assertIs(collaboration(page([commit(True, False, None)], "more")), True)

    def test_no_negative_finding_if_evidence_is_incomplete(self):
        for data in (page([]), page([commit()]), page([commit(None)]),
                     page([commit(True, cursor="more")]), page([commit(False)], "more")):
            self.assertIsNone(collaboration(data))

    @patch("ledger.project.fetch")
    def test_filter_discussions_and_page_both_lists(self, fetch):
        fetch.side_effect = [
            metadata(),
            envelope(discussions=page([
                question(6), question(7, isAnswered=True), question(8, viewerDidAuthor=True),
                question(9, closed=True), question(10, locked=True),
                question(11, category={"isAnswerable": False})], "q")),
            envelope(discussions=page([question(2)])),
            envelope(pullRequests=page([
                {"viewerDidAuthor": False, "commits": page([commit(True, False)])}], "p")),
            envelope(pullRequests=page([
                {"viewerDidAuthor": True, "commits": page([commit(True, None)])}])),
        ]
        result = inspect_project("sample")
        self.assertEqual(result["unanswered_from_others"], [2, 6])
        self.assertEqual(result["viewer_merged_prs"], 1)
        self.assertEqual(result["merged_prs_with_joint_commits"], 1)
        self.assertEqual(result["inconclusive_prs"], 1)
        self.assertIn("https://github.com/Sandpiper/sample/discussions/6", list(project_text(result)))
        self.assertEqual([c.args[0] for c in fetch.call_args_list],
                         [PROJECT, QUESTIONS, QUESTIONS, MERGES, MERGES])
        self.assertTrue(all(c.kwargs == {"repo": "sample"} for c in fetch.call_args_list))

    @patch("ledger.project.fetch")
    def test_disabled_discussions(self, fetch):
        fetch.side_effect = [metadata(False), envelope(pullRequests=page([]))]
        result = inspect_project("sample")
        self.assertFalse(result["answerable_category"])
        self.assertIn("No active category that accepts answers.", list(project_text(result)))

    @patch("ledger.project.fetch")
    def test_restrict_to_owned_public_projects(self, fetch):
        for name in ("", "..", "user/sample", "name\n", "bad name", "a" * 101):
            with self.assertRaises(ValueError):
                inspect_project(name)
        fetch.assert_not_called()
        fetch.side_effect = [envelope(isPrivate=True), metadata()]
        for name in ("sample", "old-name"):
            with self.assertRaises(ValueError):
                inspect_project(name)

    @patch("ledger.project.fetch")
    def test_avoid_mixed_or_incomplete_evidence(self, fetch):
        repeating = envelope(pullRequests=page([], "next"))
        for replies in ([envelope(id="R2")], [envelope(isPrivate=True)],
                        [dict(envelope(), login="other")], [repeating, repeating], [envelope()]):
            fetch.side_effect = [metadata(False)] + replies
            with self.assertRaises(ValueError):
                inspect_project("sample")
