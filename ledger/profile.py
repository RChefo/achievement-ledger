"""Extract only the cards from the Achievements tab, ignoring sidebar copies."""
from codecs import BOM_UTF16_BE, BOM_UTF16_LE
from datetime import datetime, timezone
from html.parser import HTMLParser
import re
from urllib.request import Request, urlopen

MAX_BYTES = 4_000_000
TIERS = ("Base", "Bronze", "Silver", "Gold")
SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")


def login(value):
    if not isinstance(value, str) or not re.fullmatch(
        r"(?!.*--)[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,37}[a-zA-Z0-9])?", value
    ):
        raise ValueError("Expected a GitHub username, e.g. octocat")
    return value


class Cards(HTMLParser):
    def __init__(self):
        super().__init__()
        self.badges = {}
        self.card = None
        self.tier = None
        self.label = None
        self.image = None
        self.in_title = False
        self.title = ""
        self.title_count = 0
        self.svg_depth = 0

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        if tag == "svg":
            self.svg_depth += 1
        if tag == "title" and not self.svg_depth:
            self.in_title = True
            self.title_count += 1
        if tag == "details" and "data-achievement-slug" in attributes:
            slug = attributes["data-achievement-slug"]
            if not SLUG.fullmatch(slug or "") or self.card or slug in self.badges:
                raise ValueError("Invalid or duplicate achievement card")
            self.card = slug
            self.tier = None
            self.image = None
        if self.card and tag == "img":
            filename = (attributes.get("src") or "").rsplit("/", 1)[-1]
            match = re.match(re.escape(self.card) + r"-(default|bronze|silver|gold)-", filename)
            if match:
                self.image = "Base" if match[1] == "default" else match[1].title()
        if self.card and tag == "span":
            classes = (attributes.get("class") or "").split()
            labels = [c.split("--", 1)[1].title() for c in classes
                      if c.startswith("achievement-tier-label--")]
            if "achievement-tier-label" in classes or labels:
                if self.tier or len(labels) != 1 or labels[0] not in TIERS[1:]:
                    raise ValueError("Unknown achievement tier on GitHub")
                self.tier = labels[0]
                self.label = ""

    def handle_data(self, data):
        if self.label is not None:
            self.label += data
        if self.in_title:
            self.title += data

    def handle_endtag(self, tag):
        if tag == "svg" and self.svg_depth:
            self.svg_depth -= 1
        if tag == "title" and not self.svg_depth:
            self.in_title = False
        if tag == "span" and self.label is not None:
            expected = TIERS.index(self.tier) + 1
            if not re.fullmatch(rf"[xX×]\s*{expected}", self.label.strip()):
                raise ValueError("Achievement multiplier disagrees with the tier")
            self.label = None
        if tag == "details" and self.card:
            if self.label is not None or (self.image and self.image != (self.tier or "Base")):
                raise ValueError("Incomplete or contradictory achievement card")
            self.badges[self.card] = self.tier or "Base"
            self.card = None


def parse_page(user, html):
    parser = Cards()
    parser.feed(html)
    parser.close()
    title = " ".join(parser.title.split()).lower()
    # GitHub optionally puts the profile display name in parentheses after the login.
    expected = re.escape(login(user).lower()) + r"(?: \(.+\))? / achievements(?: · github)?"
    if parser.title_count != 1 or parser.in_title or not re.fullmatch(expected, title):
        raise ValueError("Expected this user's GitHub Achievements tab")
    if parser.card or not parser.badges:
        raise ValueError("No complete set of visible cards. Check visibility or page format.")
    return dict(sorted(parser.badges.items()))


def scan(user, saved_page=None):
    url = f"https://github.com/{login(user)}?tab=achievements"
    if saved_page:
        with saved_page.open("rb") as stream:
            data = stream.read(MAX_BYTES + 1)
    else:
        req = Request(url, headers={"User-Agent": "Achievement-Ledger/1", "Accept": "text/html"})
        with urlopen(req, timeout=20) as response:
            data = response.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ValueError("Page exceeds the 4 MB input limit")
    # Windows PowerShell redirects native output to BOM-marked UTF-16.
    encoding = "utf-16" if saved_page and data.startswith((BOM_UTF16_LE, BOM_UTF16_BE)) else "utf-8-sig"
    return {
        "version": 1,
        "login": user,
        "read_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "source": "file" if saved_page else "public",
        "badges": parse_page(user, data.decode(encoding)),
    }
