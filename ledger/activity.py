"""Optional read-only viewer totals via GitHub CLI. Never fetch tokens or PR titles."""
import json
import subprocess

from .profile import TIERS, scan

# Planning estimates. GitHub intentionally does not publish its eligibility rules.
TARGETS = {
    "pull-shark": (2, 16, 128, 1024),
    "pair-extraordinaire": (1, 10, 24, 48),
    "galaxy-brain": (2, 8, 16, 32),
    "starstruck": (16, 128, 512, 4096),
}
UNITS = {
    "pull-shark": "authored PRs merged",
    "pair-extraordinaire": "coauthored PRs merged",
    "galaxy-brain": "answers accepted",
    "starstruck": "stars on one project",
}
PAGE = "pageInfo { hasNextPage endCursor }"
PUBLIC_MERGES = """
query($cursor: String) {
  viewer {
    login
    pullRequests(first: 100, after: $cursor, states: MERGED) {
      nodes { repository { isPrivate } }
      %s
    }
  }
}
""" % PAGE
PROJECTS = """
query($cursor: String) {
  viewer {
    login
    pullRequests(states: MERGED) { totalCount }
    repositories(first: 100, after: $cursor, ownerAffiliations: OWNER,
                 privacy: PUBLIC, isFork: false) {
      nodes { stargazerCount }
      %s
    }
  }
}
""" % PAGE
ANSWERS = """
query($cursor: String) {
  viewer {
    login
    repositoryDiscussionComments(first: 100, after: $cursor) {
      nodes {
        isAnswer
        discussion {
          repository { isPrivate nameWithOwner }
          viewerDidAuthor
          answerChosenBy { ... on User { isViewer } }
        }
      }
      %s
    }
  }
}
""" % PAGE


def fetch(query, cursor=None, *, repo=None):
    args = ["gh", "api", "--hostname", "github.com", "graphql", "-f", "query=" + query]
    if cursor:
        args += ["-f", "cursor=" + cursor]
    if repo is not None:
        args += ["-f", "repo=" + repo]
    try:
        result = subprocess.run(args, timeout=40, capture_output=True, check=True)
    except FileNotFoundError as exc:
        raise ValueError("Install GitHub CLI for progress and project. Public scans work without gh.") from exc
    except subprocess.TimeoutExpired as exc:
        raise ValueError("GitHub CLI timed out. Try again later.") from exc
    except (subprocess.SubprocessError, OSError) as exc:
        raise ValueError("GitHub query failed. Check gh auth status and connectivity.") from exc
    try:
        response = json.loads(result.stdout)
        if not isinstance(response, dict) or response.get("errors"):
            raise ValueError("Incomplete response")
        return response["data"]["viewer"]
    except (ValueError, TypeError, KeyError) as exc:
        raise ValueError("Incomplete GitHub response. No estimates saved.") from exc


def checked(value, kind):
    if type(value) is not kind or (kind is int and value < 0):
        raise ValueError("Invalid GitHub activity data. No estimates saved.")
    return value


def pages(query, field, user):
    cursor = None
    seen = set()
    while True:
        viewer = fetch(query, cursor)
        if checked(viewer["login"], str).lower() != user.lower():
            raise ValueError("Use the same username as the active GitHub CLI account")
        section = viewer[field]
        yield viewer, checked(section["nodes"], list)
        if not checked(section["pageInfo"]["hasNextPage"], bool):
            return
        cursor = checked(section["pageInfo"]["endCursor"], str)
        if not cursor or cursor in seen:
            raise ValueError("Incomplete GitHub results. Retry later.")
        seen.add(cursor)


def independent(discussion):
    """Both the question and the selection must come from outside the account."""
    if checked(discussion["viewerDidAuthor"], bool):
        return False
    picker = discussion["answerChosenBy"]
    if picker is None or "isViewer" not in checked(picker, dict):
        return False
    return not checked(picker["isViewer"], bool)


def totals(user, public_prs=False, independent_answers=False):
    stars = accepted = 0
    try:
        for viewer, projects in pages(PROJECTS, "repositories", user):
            merged = checked(viewer["pullRequests"]["totalCount"], int)
            stars = max([stars] + [checked(row["stargazerCount"], int) for row in projects])
        if public_prs:
            merged = 0
            for _, pulls in pages(PUBLIC_MERGES, "pullRequests", user):
                for pull in pulls:
                    if not checked(pull["repository"]["isPrivate"], bool):
                        merged += 1
        for _, comments in pages(ANSWERS, "repositoryDiscussionComments", user):
            for comment in comments:
                if not checked(comment["isAnswer"], bool):
                    continue
                repo = comment["discussion"]["repository"]
                if (not checked(repo["isPrivate"], bool)
                        and checked(repo["nameWithOwner"], str).lower() != "community/community"
                        and (not independent_answers or independent(comment["discussion"]))):
                    accepted += 1
    except (KeyError, TypeError) as exc:
        raise ValueError("Incomplete GitHub results. Retry later.") from exc
    return {"pull-shark": merged, "starstruck": stars, "galaxy-brain": accepted}


def estimate(data, slug):
    tier = data["badges"].get(slug)
    targets = TARGETS[slug]
    next_index = TIERS.index(tier) + 1 if tier else 0
    count = data.get("activity", {}).get(slug)
    row = {"tier": tier, "count": count, "unit": UNITS[slug],
           "targets": dict(zip(TIERS, targets)), "next": None, "gap": None, "gold_gap": None}
    if slug == "pull-shark" and data.get("pr_scope") == "public":
        row["unit"] = "authored PRs merged in public repositories"
    if slug == "galaxy-brain" and data.get("answer_scope") == "independent":
        row["unit"] = "answers accepted by others on questions from others"
    if next_index < len(TIERS):
        row["next"] = TIERS[next_index]
        if count is not None:
            row["gap"] = max(0, targets[next_index] - count)
            row["gold_gap"] = max(0, targets[-1] - count)
    return row


def progress(user, public_prs=False, independent_answers=False):
    data = scan(user)
    data["activity"] = totals(user, public_prs, independent_answers)
    if public_prs:
        data["pr_scope"] = "public"
    if independent_answers:
        data["answer_scope"] = "independent"
    return data


def milestone_message(row):
    """Explain the next step without equating a measured total with an award."""
    if row["next"] is None:
        return "Highest known tier displayed"
    if row["gap"] is None:
        return f"Next tier: {row['next']}. Eligible count unavailable."
    if row["gap"] == 0:
        return (f"Activity reached the {row['next']} target. Check the profile later. "
                "Check eligibility and visibility if the tier stays unchanged.")
    next_step = f"{row['gap']:,} to {row['next']}"
    if row["next"] == "Gold":
        return next_step
    return f"{next_step} / {row['gold_gap']:,} to Gold"


def describe(data):
    lines = ["Profile tiers are observed. Targets and gaps are estimates."]
    for slug in TARGETS:
        row = estimate(data, slug)
        count = row["count"] if row["count"] is not None else "unknown"
        tier = row["tier"] or "not visible"
        name = slug.replace("-", " ").title()
        lines.append(f"{name} ({tier})  |  {count} {row['unit']}")
        lines.append("  " + milestone_message(row))
        lines.append("  " + "  /  ".join(f"{t} {n}" for t, n in row["targets"].items()))
    return "\n".join(lines)
