"""Build an offline HTML document from a validated snapshot."""
from datetime import datetime, timezone
from html import escape
from importlib.resources import files

from .activity import TARGETS, estimate
from .history import validate


def title(slug):
    return "YOLO" if slug == "yolo" else slug.replace("-", " ").title()


def section(data, slug):
    row = estimate(data, slug)
    name = title(slug)
    count = row["count"]
    unit = row["unit"]
    amount = f"{count:,} {unit}" if count is not None else f"No count for {unit}"
    if not row["next"]:
        next_step = "Highest known tier displayed"
    elif count is None:
        next_step = f"Next tier · {row['next']}"
    elif not row["gap"]:
        next_step = "Activity reached the target. Check the profile."
    elif row["next"] == "Gold":
        next_step = f"{row['gap']:,} to Gold"
    else:
        next_step = f"{row['gap']:,} to {row['next']} · {row['gold_gap']:,} to Gold"
    steps = []
    for tier, target in row["targets"].items():
        current = ' class="current" aria-current="step"' if tier == row["tier"] else ""
        steps.append(f"<div{current}><dt>{tier}</dt><dd>{target:,}</dd></div>")
    return f"""<article>
    <div><h3>{name}</h3><p>{amount}</p><p class="next">{next_step}</p></div>
    <dl aria-label="{name} thresholds">{''.join(steps)}</dl>
</article>"""


def render(data):
    validate(data)
    user = escape(data["login"])
    date = datetime.fromisoformat(data["read_at"]).astimezone(timezone.utc)
    source = "Public profile" if data["source"] == "public" else "Saved page"
    badges = sorted(data["badges"].items())
    items = "".join(f"<li>{escape(title(s))}<span>{t}</span></li>" for s, t in badges)
    activity = "".join(section(data, slug) for slug in TARGETS)
    css = files("ledger").joinpath("report.css").read_text(encoding="utf-8")
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'">
<title>@{user} · Achievement Ledger</title>
<style>{css}</style></head>
<body><main>
<header><strong>
<svg width="28" height="28" viewBox="0 0 28 28" aria-hidden="true" fill="currentColor">
<path d="M1 2h5v24H1zm8 0h5v24H9zm8 0h10v5H17zm0 9h10v5H17zm0 10h10v5H17z"/></svg>
Achievement Ledger</strong>
<time datetime="{date.isoformat()}">{date:%d %b %Y · %H:%M} UTC</time></header>
<div class="intro"><div><p class="label">{source}</p><h1>@{user}</h1></div>
<p>Only visible cards confirm a tier. A missing badge may be hidden.</p></div>
<section><h2>Visible achievements ({len(badges)})</h2><ul>{items}</ul></section>
<section><div class="line"><h2>Progress toward Gold</h2>
<span class="label">Estimated targets</span></div>{activity}
<p class="note">Highlighted cells show the tier on the profile. The numbers are community estimates.
GitHub keeps its exact rules private. Activity totals may include private work and may differ from eligible counts.</p></section>
<footer><a href="https://github.com/{user}?tab=achievements">Open profile achievements</a>
<a href="https://docs.github.com/en/account-and-profile/reference/profile-reference#earning-achievements">GitHub guidance</a>
<a href="https://github.com/Schweinepriester/github-profile-achievements#tiers">Tier estimates</a></footer>
</main></body></html>"""


def export(data, path):
    if path.suffix.lower() != ".html":
        raise ValueError("Choose a .html output file")
    document = render(data)
    with path.open("x", encoding="utf-8") as stream:
        stream.write(document)
