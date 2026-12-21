"""Check visible cards against the public achievement detail pages."""
from html.parser import HTMLParser
import re
from urllib.request import Request, urlopen

from .history import instant
from .profile import MAX_BYTES, SLUG, TIERS, scan


class Milestone(HTMLParser):
    def __init__(self):
        super().__init__()
        self.heading = False
        self.name = ""
        self.depth = 0
        self.dates = []
        self.tier_counts = []
        self.row_depth = 0
        self.rows = []

    def handle_starttag(self, tag, attrs):
        properties = dict(attrs)
        if "tier-count" in properties:
            self.tier_counts.append(properties["tier-count"])
        if tag == "h3":
            self.heading = True
        if tag == "div":
            classes = (properties.get("class") or "").split()
            if self.depth or "achievement-history-unlocked-at" in classes:
                self.depth += 1
            if "achievement-history-tier" in classes:
                if self.row_depth:
                    raise ValueError("Overlapping award entries")
                self.rows.append([])
                self.row_depth = 1
            elif self.row_depth:
                self.row_depth += 1
        if self.depth and properties.get("datetime"):
            self.dates.append(instant(properties["datetime"]))

    def handle_data(self, text):
        if self.heading:
            self.name += text
        if self.row_depth:
            self.rows[-1].append(text)

    def handle_endtag(self, tag):
        if tag == "h3":
            self.heading = False
        if tag == "div" and self.depth:
            self.depth -= 1
        if tag == "div" and self.row_depth:
            self.row_depth -= 1


def parse(slug, document):
    parser = Milestone()
    parser.feed(document)
    parser.close()
    title = "-".join(parser.name.lower().split())
    if title != slug or parser.depth or len(parser.dates) != 1:
        raise ValueError("Missing or ambiguous unlock date. Check the badge on GitHub.")
    return parser


def first_unlock(slug, document):
    return parse(slug, document).dates[0].isoformat()


ORDINALS = {
    "pull-shark": r"(\d+)(?:st|nd|rd|th) pull request merged",
    "galaxy-brain": r"(\d+)(?:st|nd|rd|th) accepted answer",
    "starstruck": r"[^0-9]*(\d+) stars",
    "finishing-touch": r"(\d+)(?:st|nd|rd|th) UI quality pull request merged",
}


def verified_history(slug, tier, document):
    parser = parse(slug, document)
    expected = TIERS.index(tier) + 1
    historical = slug in ("arctic-code-vault-contributor", "mars-2020-contributor")
    # Historical timelines list repositories and a summary for one award.
    valid_rows = (expected == 1 and bool(parser.rows)) if historical else len(parser.rows) == expected
    if (parser.tier_counts != [str(expected)] or parser.row_depth
            or not valid_rows):
        raise ValueError(f"Card and history disagree for {slug}. Check the profile again later.")
    milestones = []
    for label, parts in zip(TIERS[:expected], parser.rows):
        # Only expose a number when GitHub explicitly describes a numbered milestone.
        detail = " ".join("".join(parts).split())
        if not detail:
            raise ValueError(f"Empty history entry for {slug}")
        event = detail.rpartition("\u00b7")[2].strip()
        pattern = ORDINALS.get(slug)
        match = re.fullmatch(pattern, event, flags=re.ASCII) if pattern else None
        milestones.append({"tier": label, "count": int(match[1]) if match else None})
    return {"badge": slug, "tier": tier, "first_unlocked": parser.dates[0].isoformat(),
            "milestones": milestones}


def detail_page(user, slug):
    url = f"https://github.com/users/{user}/achievements/{slug}/detail"
    request = Request(url, headers={"Accept": "text/html", "User-Agent": "Achievement-Ledger/1",
                                    "X-Requested-With": "XMLHttpRequest"})
    with urlopen(request, timeout=20) as response:
        body = response.read(MAX_BYTES + 1)
    if len(body) > MAX_BYTES:
        raise ValueError("Achievement detail page exceeds the input limit")
    return body.decode("utf-8")


def verify(user):
    data = scan(user)
    awards = [verified_history(slug, tier, detail_page(user, slug))
              for slug, tier in data["badges"].items()]
    return {"login": data["login"], "read_at": data["read_at"], "awards": awards}


def inspect_award(user, badge):
    slug = badge.strip().lower().replace(" ", "-")
    if not SLUG.fullmatch(slug):
        raise ValueError("Expected a badge name or slug")
    data = scan(user)
    if slug not in data["badges"]:
        raise ValueError("Badge is not visible on the public profile")
    return {"badge": slug, "tier": data["badges"][slug],
            "first_unlocked": first_unlock(slug, detail_page(user, slug)),
            "profile": f"https://github.com/{user}?achievement={slug}&tab=achievements"}
