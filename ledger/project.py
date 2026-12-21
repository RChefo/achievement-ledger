"""Repository evidence for a single project owned by the active account."""
import re

from .activity import checked, fetch
from .profile import login

PROJECT = """
query($repo:String!) {
  viewer {
    login
    repository(name:$repo) {
      id name isPrivate isFork stargazerCount hasDiscussionsEnabled
      issues(states:OPEN) { totalCount }
      pullRequests(states:OPEN) { totalCount }
      discussionCategories(first:100) {
        nodes { isAnswerable }
        pageInfo { hasNextPage }
      }
    }
  }
}
"""

QUESTIONS = """
query($repo:String!, $cursor:String) {
  viewer {
    login
    repository(name:$repo) {
      id isPrivate
      discussions(first:50, after:$cursor) {
        nodes { number isAnswered closed locked viewerDidAuthor category { isAnswerable } }
        pageInfo { hasNextPage endCursor }
      }
    }
  }
}
"""

MERGES = """
query($repo:String!, $cursor:String) {
  viewer {
    login
    repository(name:$repo) {
      id isPrivate
      pullRequests(first:25, states:MERGED, after:$cursor) {
        nodes {
          viewerDidAuthor
          commits(first:20) {
            nodes {
              commit {
                authors(first:10) {
                  nodes { user { isViewer } }
                  pageInfo { hasNextPage }
                }
              }
            }
            pageInfo { hasNextPage }
          }
        }
        pageInfo { hasNextPage endCursor }
      }
    }
  }
}
"""


def _items(query, field, user, name, repo_id):
    cursor = None
    seen = set()
    while True:
        viewer = fetch(query, cursor, repo=name)
        project = viewer["repository"]
        if (viewer["login"] != user or not project or project["id"] != repo_id
                or project["isPrivate"] is not False):
            raise ValueError("Account or project changed during inspection")
        connection = project[field]
        yield from checked(connection["nodes"], list)
        info = connection["pageInfo"]
        if not checked(info["hasNextPage"], bool):
            break
        cursor = checked(info["endCursor"], str)
        if not cursor or cursor in seen:
            raise ValueError("Incomplete project pagination")
        seen.add(cursor)


def collaboration(commits):
    """True for linked joint work, None where coverage cannot rule it out."""
    incomplete = checked(commits["pageInfo"]["hasNextPage"], bool)
    nodes = checked(commits["nodes"], list)
    if not nodes:
        return None
    for item in nodes:
        authors = item["commit"]["authors"]
        if checked(authors["pageInfo"]["hasNextPage"], bool):
            incomplete = True
        roles = set()
        for author in checked(authors["nodes"], list):
            if author["user"] is None:
                incomplete = True
            else:
                roles.add(checked(author["user"]["isViewer"], bool))
        if not roles:
            incomplete = True
        if roles == {True, False}:
            return True
    return None if incomplete else False


def _project(name):
    viewer = fetch(PROJECT, repo=name)
    user = login(checked(viewer["login"], str))
    project = viewer["repository"]
    if not project or project["isPrivate"] is not False:
        raise ValueError("Choose a public project owned by the active GitHub account")
    if project["name"].lower() != name.lower():
        raise ValueError("Project was renamed. Use its current name.")
    category = project["discussionCategories"]
    if checked(category["pageInfo"]["hasNextPage"], bool):
        raise ValueError("Incomplete category list")
    enabled = checked(project["hasDiscussionsEnabled"], bool)
    qa = enabled and any(checked(c["isAnswerable"], bool) for c in category["nodes"])
    questions = []
    if qa:
        for row in _items(QUESTIONS, "discussions", user, name, project["id"]):
            if (checked(row["category"]["isAnswerable"], bool)
                    and all(checked(row[key], bool) is False
                            for key in ("closed", "locked", "viewerDidAuthor", "isAnswered"))):
                questions.append(checked(row["number"], int))

    merged = joint = uncertain = 0
    for pull in _items(MERGES, "pullRequests", user, name, project["id"]):
        merged += checked(pull["viewerDidAuthor"], bool)
        evidence = collaboration(pull["commits"])
        joint += evidence is True
        uncertain += evidence is None
    return {
        "repository": f"{user}/{project['name']}",
        "fork": checked(project["isFork"], bool),
        "stars": checked(project["stargazerCount"], int),
        "open_issues": checked(project["issues"]["totalCount"], int),
        "open_prs": checked(project["pullRequests"]["totalCount"], int),
        "viewer_merged_prs": merged,
        "merged_prs_with_joint_commits": joint,
        "inconclusive_prs": uncertain,
        "answerable_category": qa,
        "unanswered_from_others": sorted(questions),
    }


def inspect_project(name):
    if not re.fullmatch(r"[A-Za-z0-9_.-]{1,100}", name) or name in (".", ".."):
        raise ValueError("Use the repository name without an owner or URL")
    try:
        return _project(name)
    except (KeyError, TypeError, AttributeError) as error:
        raise ValueError("Incomplete GitHub project data") from error


def project_text(data):
    yield data["repository"] + (" (fork)" if data["fork"] else "")
    yield f"Stars: {data['stars']}  |  Open issues: {data['open_issues']}  |  Open PRs: {data['open_prs']}"
    yield f"Merged PRs you opened: {data['viewer_merged_prs']}"
    yield f"Merged PRs with linked joint commits: {data['merged_prs_with_joint_commits']}"
    yield f"Inconclusive collaboration records: {data['inconclusive_prs']}"
    if not data["answerable_category"]:
        yield "No active category that accepts answers."
    else:
        numbers = data["unanswered_from_others"]
        yield f"Open unanswered questions from others: {len(numbers)}"
        for number in numbers:
            yield f"https://github.com/{data['repository']}/discussions/{number}"
    yield "Repository evidence only. Confirm awards on the profile."
