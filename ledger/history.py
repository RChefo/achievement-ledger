"""Versioned snapshots and visibility-aware comparisons."""
from datetime import datetime, timezone
import json
import re

from .profile import SLUG, TIERS, login

LIMIT = 128_000


def instant(value):
    if not isinstance(value, str) or not re.fullmatch(
        r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}"
        r"(?:\.[0-9]{1,6})?(?:Z|[+-](?:[01][0-9]|2[0-3]):[0-5][0-9])", value
    ):
        raise ValueError("Expected an ISO timestamp with a time zone")
    try:
        # Python 3.10 accepts only three or six digits after the decimal point.
        value = re.sub(r"\.[0-9]+", lambda m: m[0].ljust(7, "0"), value)
        return datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(timezone.utc)
    except (ValueError, OverflowError) as exc:
        raise ValueError("Invalid snapshot date") from exc


def unique_keys(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError("Duplicate JSON field in snapshot")
        obj[key] = value
    return obj


def validate(data):
    if not isinstance(data, dict) or type(data.get("version")) is not int or data["version"] != 1:
        raise ValueError("Expected an Achievement Ledger v1 snapshot")
    login(data.get("login"))
    if data.get("source") not in ("file", "public"):
        raise ValueError("Missing or invalid snapshot source")
    instant(data.get("read_at"))
    cards = data.get("badges")
    if not isinstance(cards, dict) or not cards:
        raise ValueError("Snapshot has no visible badges")
    for slug, tier in cards.items():
        if not isinstance(slug, str) or not SLUG.fullmatch(slug) or tier not in TIERS:
            raise ValueError("Snapshot contains invalid cards")
    activity = data.get("activity", {})
    if data.get("pr_scope", "all") not in ("public", "all"):
        raise ValueError("Invalid pull request scope")
    if data.get("answer_scope", "public") not in ("public", "independent"):
        raise ValueError("Invalid discussion answer scope")
    if not isinstance(activity, dict) or any(
        key not in ("pull-shark", "starstruck", "galaxy-brain")
        or type(value) is not int or value < 0
        for key, value in activity.items()
    ):
        raise ValueError("Invalid activity counts")
    return data


def load_snapshot(path):
    with path.open("rb") as stream:
        raw = stream.read(LIMIT + 1)
    if len(raw) > LIMIT:
        raise ValueError("Snapshot is too large")
    try:
        return validate(json.loads(raw, object_pairs_hook=unique_keys))
    except RecursionError as error:
        raise ValueError("Snapshot is nested too deeply") from error


def save_snapshot(path, data):
    payload = json.dumps(validate(data), indent=2, sort_keys=True) + "\n"
    encoded = payload.encode("utf-8")
    if len(encoded) > LIMIT:
        raise ValueError("Snapshot is too large to read back")
    with path.open("xb") as stream:
        stream.write(encoded)


def compare(before, after):
    validate(before)
    validate(after)
    if before["login"].lower() != after["login"].lower():
        raise ValueError("Cannot compare different profiles")
    if instant(before["read_at"]) > instant(after["read_at"]):
        raise ValueError("Supply the older snapshot first")
    past, current = before["badges"], after["badges"]
    events = []
    for slug in sorted(past.keys() | current.keys()):
        old, new = past.get(slug), current.get(slug)
        if old == new:
            continue
        if old is None:
            kind = "newly visible"
        elif new is None:
            kind = "no longer visible"
        elif TIERS.index(old) < TIERS.index(new):
            kind = "upgraded"
        else:
            kind = "lower tier shown"
        events.append({"badge": slug, "change": kind, "before": old, "after": new})
    return events


def changes(before, after):
    """Include observed totals only where both records contain a measurement."""
    events = compare(before, after)
    past = before.get("activity", {})
    current = after.get("activity", {})
    movements = []
    common = past.keys() & current.keys()
    if before.get("pr_scope", "all") != after.get("pr_scope", "all"):
        common.discard("pull-shark")
    if before.get("answer_scope", "public") != after.get("answer_scope", "public"):
        common.discard("galaxy-brain")
    for slug in sorted(common):
        delta = current[slug] - past[slug]
        if delta:
            movements.append({"badge": slug, "before": past[slug],
                              "after": current[slug], "delta": delta})
    return {"badges": events, "activity": movements,
            "comparable": sorted(common)}
