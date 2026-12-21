"""Build an offline HTML document from a validated snapshot."""
from html import escape
from importlib.resources import files

from .activity import TARGETS, estimate
from .history import changes, instant, validate
from .timeline import timeline


def title(slug):
    return "YOLO" if slug == "yolo" else slug.replace("-", " ").title()


def section(data, slug):
    row = estimate(data, slug)
    name = title(slug)
    visible = f"Current tier · {row['tier']}" if row["tier"] else "Not visible on profile"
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
    return f"""<article aria-labelledby="{slug}">
    <div><h3 id="{slug}">{name} <small>{visible}</small></h3>
    <p>{amount}</p><p class="next">{next_step}</p></div>
    <dl aria-label="{name} thresholds">{''.join(steps)}</dl>
</article>"""


def trend(records):
    """Show net movement and intermediate card changes, including reversals."""
    result = timeline(records)
    first, last = records[0], records[-1]
    delta = changes(first, last)
    items = []
    for key in delta["comparable"]:
        start, end = first["activity"][key], last["activity"][key]
        unit = estimate(last, key)["unit"]
        items.append(f"<li>{unit}<span>{start:,} → {end:,} ({end-start:+,})</span></li>")
    activity = '<ul role="list">' + "".join(items) + "</ul>" if items else ""
    events = []
    for entry in result["entries"][1:]:
        for row in entry["changes"]["badges"]:
            when = instant(entry["read_at"]).strftime("%Y-%m-%d %H:%M:%S UTC")
            name = escape(title(row["badge"]))
            pair = f"{row['before'] or '—'} → {row['after'] or '—'}"
            events.append(f"<li><time>{when}</time> {name} · {row['change']} ({pair})</li>")
    history = ('<ol>' + "".join(events) + '</ol>') if events else "<p>No visible badge changes.</p>"
    start_date = instant(first["read_at"]).strftime("%d %b %Y")
    return f"""<section class="trend" aria-labelledby="history">
    <h2 id="history">Changes since {start_date}</h2>
    <p>{len(records)} readings · Dates show when each change was observed.</p>
    {activity}{history}</section>"""


def render(data, *, redact=False, records=None):
    validate(data)
    user = escape(data["login"])
    date = instant(data["read_at"])
    source = "Public profile" if data["source"] == "public" else "Saved page"
    heading = f"@{user}"
    stamp = f'<time datetime="{date.isoformat()}">{date:%d %b %Y · %H:%M} UTC</time>'
    profile = f'<a href="https://github.com/{user}?tab=achievements">Open profile achievements</a>'
    if redact:
        data = {"badges": data["badges"]}
        heading = "Achievement tiers"
        stamp = '<span class="label">Redacted copy</span>'
        source = "Badge summary"
        profile = ""
    badges = sorted(data["badges"].items())
    items = "".join(f"<li>{escape(title(s))}<span>{t}</span></li>" for s, t in badges)
    activity = "".join(section(data, slug) for slug in TARGETS)
    history = trend(records) if records and len(records) > 1 and not redact else ""
    css = files("ledger").joinpath("report.css").read_text(encoding="utf-8")
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'">
<title>{heading} · Achievement Ledger</title>
<style>{css}</style></head>
<body><main>
<header><strong>
<svg width="28" height="28" viewBox="0 0 28 28" aria-hidden="true" fill="currentColor">
<path d="M1 2h5v24H1zm8 0h5v24H9zm8 0h10v5H17zm0 9h10v5H17zm0 10h10v5H17z"/></svg>
Achievement Ledger</strong>
{stamp}</header>
<div class="intro"><div><p class="label">{source}</p><h1>{heading}</h1></div>
<p>Only visible cards confirm a tier. A missing badge may be hidden.</p></div>
<section aria-labelledby="cards"><h2 id="cards">Visible achievements ({len(badges)})</h2>
<ul role="list">{items}</ul></section>
<section aria-labelledby="goals"><div class="line"><h2 id="goals">Progress toward Gold</h2>
<span class="label">Estimated targets</span></div>{activity}
<p class="note">Highlighted cells show the tier on the profile. The numbers are community estimates.
GitHub keeps its exact rules private. Activity totals may include private work and may differ from eligible counts.</p></section>
{history}
<footer>{profile}
<a href="https://docs.github.com/en/account-and-profile/reference/profile-reference#earning-achievements">GitHub guidance</a>
<a href="https://github.com/Schweinepriester/github-profile-achievements#tiers">Tier estimates</a></footer>
</main></body></html>"""


def export(data, path, *, redact=False, records=None):
    if path.suffix.lower() != ".html":
        raise ValueError("Choose a .html output file")
    document = render(data, redact=redact, records=records)
    with path.open("x", encoding="utf-8") as stream:
        stream.write(document)
