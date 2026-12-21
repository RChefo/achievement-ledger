"""An interactive, self-contained archive report with no remote assets."""
from html import escape
from importlib.resources import files
import json

from .activity import TARGETS, estimate
from .history import instant, validate
from .profile import TIERS
from .report import title


def sample_archive():
    """A reproducible example without profile or API data."""
    rows = []
    for month, count in enumerate((5, 11, 16, 27, 32, 56, 63, 84, 97, 116, 128, 139), 1):
        badges = {"pull-shark": "Base" if count < 16 else "Bronze" if count < 128 else "Silver"}
        if month >= 4:
            badges["quickdraw"] = "Base"
        if month >= 8:
            badges["starstruck"] = "Base"
        if month >= 6:
            badges["galaxy-brain"] = "Base"
        if month >= 3:
            badges["pair-extraordinaire"] = "Base"
        rows.append({"version": 1, "source": "file", "login": "Sandpiper", "badges": badges,
                     "read_at": f"2025-{month:02d}-01T12:00:00Z",
                     "activity": {"pull-shark": count, "starstruck": 2 * month,
                                  "galaxy-brain": month // 3}})
    return rows


def series(records):
    """Whitelist fields and let the same scope and unit rules drive all exports."""
    if not records:
        raise ValueError("An explorer needs at least one reading")
    previous = None
    for record in records:
        validate(record)
        stamp = instant(record["read_at"])
        if previous is not None and stamp <= previous:
            raise ValueError("Expected distinct readings in chronological order")
        if records[0]["login"].lower() != record["login"].lower():
            raise ValueError("Only one profile per explorer")
        previous = stamp
    extra = set().union(*(r["badges"].keys() for r in records)) - TARGETS.keys()
    groups = []
    for slug in [*TARGETS, *sorted(extra)]:
        readings = []
        for item in records:
            metric = estimate(item, slug) if slug in TARGETS else {}
            value = metric.get("count")
            if value is not None and value > 2**53 - 1:
                raise ValueError("Activity count exceeds exact JavaScript integer range")
            readings.append({"tier": item["badges"].get(slug), "count": value,
                             "unit": metric.get("unit")})
        groups.append({"name": title(slug), "readings": readings,
                       "targets": dict(zip(TIERS, TARGETS.get(slug, ())))})
    times = [instant(r["read_at"]).isoformat().replace("+00:00", "").replace("T", " ")
             for r in records]
    return {"dates": times, "groups": groups}


def render_explorer(records, *, example=False):
    data = series(records)
    values = json.dumps(data, separators=(",", ":")).replace("<", "\\u003c")
    css = files("ledger").joinpath("explorer.css").read_text(encoding="utf-8")
    script = files("ledger").joinpath("explorer.js").read_text(encoding="utf-8")
    name = "Sample archive" if example else "@" + escape(records[0]["login"])
    label = "Fictional data" if example else "Local archive"
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>{name} · Achievement Ledger</title>
<style>{css}</style></head>
<body><main>
<header>
<strong><svg width="25" height="25" viewBox="0 0 28 28" aria-hidden="true" fill="currentColor">
<path d="M1 2h5v24H1zm8 0h5v24H9zm8 0h10v5H17zm0 9h10v5H17zm0 10h10v5H17z"/></svg>
Achievement Ledger</strong><span>{label}</span></header>
<div class="intro">
<div><p id="summary"></p><h1>{name}</h1></div>
<label>Achievement<select id="badge"></select></label>
</div>
<noscript>Enable JavaScript for the explorer or use the static report command.</noscript>
<section aria-labelledby="metric">
<div class="chart">
<p id="metric"></p>
<div class="numbers" aria-live="polite"><strong id="total"></strong><span id="delta"></span></div>
<div id="plot"></div>
<div id="extent"></div>
</div>
<aside><p>Latest visible tier</p><h2 id="tier"></h2>
<p id="targets">Estimated milestones</p><dl></dl></aside>
</section>
<div class="toolbar"><h2>Observations</h2>
<label><input id="changes" type="checkbox"> Only tier or visibility changes</label></div>
<p id="count" role="status"></p>
<table><thead><tr><th scope="col">Read time · UTC</th><th scope="col">Visible tier</th>
<th scope="col">Activity</th><th scope="col">Change</th></tr></thead>
<tbody></tbody></table>
<nav aria-label="Readings"><button id="newer">Newer</button>
<span id="page"></span><button id="older">Older</button></nav>
<footer>Readings are equally spaced in collection order. A gap marks missing data or a change
of scope. Counts are estimates. Only the profile confirms a tier. A hidden card may appear absent.</footer>
</main>
<script id="records" type="application/json">{values}</script>
<script>{script}</script></body></html>"""


def explore(records, path, *, example=False):
    if path.suffix.lower() != ".html":
        raise ValueError("Choose a .html output file")
    document = render_explorer(records, example=example)
    with path.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(document)
