"""Versioned snapshots and visibility-aware comparisons."""
from datetime import datetime
import json

from .profile import SLUG, TIERS, login

LIMIT = 128_000


def validate(data):
    if not isinstance(data, dict) or data.get("version") != 1:
        raise ValueError("Expected an Achievement Ledger v1 snapshot")
    login(data.get("login"))
    if data.get("source") not in ("file", "public"):
        raise ValueError("Missing or invalid snapshot source")
    timestamp = data.get("read_at")
    if not isinstance(timestamp, str) or not datetime.fromisoformat(timestamp).tzinfo:
        raise ValueError("Expected a timestamp with a time zone")
    cards = data.get("badges")
    if not isinstance(cards, dict) or not cards:
        raise ValueError("Snapshot has no visible badges")
    for slug, tier in cards.items():
        if not SLUG.fullmatch(slug) or tier not in TIERS:
            raise ValueError("Snapshot contains invalid cards")
    activity = data.get("activity", {})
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
        return validate(json.loads(raw.decode("utf-8-sig")))
    except RecursionError as error:
        raise ValueError("Snapshot is nested too deeply") from error


def save_snapshot(path, data):
    payload = json.dumps(validate(data), indent=2, sort_keys=True) + "\n"
    with path.open("x", encoding="utf-8") as stream:
        stream.write(payload)


def compare(before, after):
    validate(before)
    validate(after)
    if before["login"].lower() != after["login"].lower():
        raise ValueError("Cannot compare different profiles")
    if datetime.fromisoformat(before["read_at"]) > datetime.fromisoformat(after["read_at"]):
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
