"""Inspect the first unlock time of a single visible badge."""
from html.parser import HTMLParser
from urllib.request import Request, urlopen

from .history import instant
from .profile import MAX_BYTES, SLUG, scan


class Milestone(HTMLParser):
    def __init__(self):
        super().__init__()
        self.heading = False
        self.name = ""
        self.depth = 0
        self.dates = []

    def handle_starttag(self, tag, attrs):
        properties = dict(attrs)
        if tag == "h3":
            self.heading = True
        if tag == "div":
            classes = (properties.get("class") or "").split()
            if self.depth or "achievement-history-unlocked-at" in classes:
                self.depth += 1
        if self.depth and properties.get("datetime"):
            self.dates.append(instant(properties["datetime"]))

    def handle_data(self, text):
        if self.heading:
            self.name += text

    def handle_endtag(self, tag):
        if tag == "h3":
            self.heading = False
        if tag == "div" and self.depth:
            self.depth -= 1


def first_unlock(slug, document):
    parser = Milestone()
    parser.feed(document)
    parser.close()
    title = "-".join(parser.name.lower().split())
    if title != slug or parser.depth or len(parser.dates) != 1:
        raise ValueError("Missing or ambiguous unlock date. Check the badge on GitHub.")
    return parser.dates[0].isoformat()


def inspect_award(user, badge):
    slug = badge.strip().lower().replace(" ", "-")
    if not SLUG.fullmatch(slug):
        raise ValueError("Expected a badge name or slug")
    data = scan(user)
    if slug not in data["badges"]:
        raise ValueError("Badge is not visible on the public profile")
    url = f"https://github.com/users/{user}/achievements/{slug}/detail"
    request = Request(url, headers={"Accept": "text/html", "User-Agent": "Achievement-Ledger/1",
                                    "X-Requested-With": "XMLHttpRequest"})
    with urlopen(request, timeout=20) as response:
        body = response.read(MAX_BYTES + 1)
    if len(body) > MAX_BYTES:
        raise ValueError("Achievement detail page exceeds the input limit")
    return {"badge": slug, "tier": data["badges"][slug],
            "first_unlocked": first_unlock(slug, body.decode("utf-8")),
            "profile": f"https://github.com/{user}?achievement={slug}&tab=achievements"}
