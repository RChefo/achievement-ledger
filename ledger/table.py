"""Export a long-format table with stable columns for pivot tables."""
import csv

from .activity import TARGETS, estimate
from .history import instant, validate

FIELDS = ("read_at_utc", "source", "achievement", "visible", "tier", "activity",
          "unit", "next_tier", "estimated_gap", "estimated_gold_gap")


def rows(records):
    for item in records:
        validate(item)
        badges = item["badges"]
        for slug in sorted(badges.keys() | TARGETS.keys()):
            row = {
                "read_at_utc": instant(item["read_at"]).isoformat(),
                "source": item["source"], "achievement": slug,
                "visible": int(slug in badges), "tier": badges.get(slug),
            }
            if slug in TARGETS:
                metrics = estimate(item, slug)
                row.update(activity=metrics["count"], unit=metrics["unit"],
                           next_tier=metrics["next"], estimated_gap=metrics["gap"],
                           estimated_gold_gap=metrics["gold_gap"])
            yield row


def write_table(records, output):
    if output.suffix.lower() != ".csv":
        raise ValueError("Choose a .csv destination")
    with output.open("x", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows(records))
