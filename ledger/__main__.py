"""Command line entry point."""
import argparse
from http.client import HTTPException
import json
import sys
from pathlib import Path

from . import __version__
from .activity import UNITS, describe, progress
from .award import inspect_award, verify
from .doctor import diagnose, healthy
from .explorer import explore, sample_archive
from .guide import entries, guide_text
from .history import changes, load_snapshot, save_snapshot
from .markdown import summary
from .profile import scan
from .project import inspect_project, project_text
from .report import export
from .table import write_table
from .timeline import collection, record, text_timeline, timeline


def destinations(command):
    output = command.add_mutually_exclusive_group()
    output.add_argument("--save", type=Path, help="Write a new UTF-8 snapshot without overwriting")
    output.add_argument("--archive", type=Path, help="Keep dated snapshots in an account folder")


def persist(args, snapshot):
    if args.save:
        save_snapshot(args.save, snapshot)
    if args.archive:
        path = record(args.archive, snapshot)
        print(f"Saved {path}", file=sys.stderr)


def display(snapshot):
    print(f"@{snapshot['login']}   {snapshot['read_at']}   {snapshot['source']}")
    for slug, tier in snapshot["badges"].items():
        name = slug.replace("-", " ").title() if slug != "yolo" else "YOLO"
        print(f"{name:28} {tier}")


def scan_command(args):
    result = scan(args.user, args.from_html)
    persist(args, result)
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        display(result)


def progress_command(args):
    snapshot = progress(args.user, public_prs=args.public_prs,
                        independent_answers=args.independent_answers)
    persist(args, snapshot)
    print(json.dumps(snapshot, indent=2) if args.json else describe(snapshot))


def project_command(args):
    data = inspect_project(args.name)
    print(json.dumps(data, indent=2) if args.json else "\n".join(project_text(data)))


def diff_command(args):
    result = changes(load_snapshot(args.before), load_snapshot(args.after))
    events = result["badges"]
    if args.json:
        print(json.dumps(result if args.activity else events, indent=2))
        return
    if not events:
        print("No visible achievement changes.")
    for event in events:
        print(f"{event['badge']}: {event['change']} "
              f"({event['before'] or '-'} -> {event['after'] or '-'})")
    if args.activity:
        if not result["comparable"]:
            print("No shared activity measurements.")
        elif not result["activity"]:
            print("No changes in shared activity measurements.")
        for row in result["activity"]:
            print(f"{UNITS[row['badge']]}: {row['before']} -> {row['after']} "
                  f"({row['delta']:+d})")


def guide_command(args):
    records = list(entries(args.badge))
    print(json.dumps(records, indent=2) if args.json else "\n".join(guide_text(records)))


def csv_command(args):
    records = collection(args.source) if args.source.is_dir() else [load_snapshot(args.source)]
    write_table(records, args.out)
    print(f"Created {args.out}")


def timeline_command(args):
    result = timeline(collection(args.folder))
    print(json.dumps(result, indent=2) if args.json else "\n".join(text_timeline(result)))


def explore_command(args):
    records = sample_archive() if args.example else collection(args.archive)
    explore(records, args.out, example=args.example)
    print(f"Created {args.out}")


def report_command(args):
    records = collection(args.snapshot) if args.snapshot.is_dir() else [load_snapshot(args.snapshot)]
    export(records[-1], args.out, redact=args.redact, records=records)
    print(f"Created {args.out}")


def verify_command(args):
    result = verify(args.user)
    if args.json:
        print(json.dumps(result, indent=2))
        return
    print(f"@{result['login']}   {result['read_at']}   public history")
    for item in result["awards"]:
        trail = [entry["tier"] + (f" ({entry['count']:,})" if entry["count"] is not None else "")
                 for entry in item["milestones"]]
        print(f"{item['badge']:28} {' -> '.join(trail)}")
        print(f"  First unlocked: {item['first_unlocked']}")


def award_command(args):
    item = inspect_award(args.user, args.badge)
    if args.json:
        print(json.dumps(item, indent=2))
        return
    print(f"{item['badge']}  |  Current tier: {item['tier']}")
    print(f"First unlocked: {item['first_unlocked']}\n{item['profile']}")


def doctor_command(args):
    result = diagnose(args.github)
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        for field, value in result.items():
            print(f"{field:18} {value}")
    if not healthy(result):
        raise SystemExit(1)


def markdown_command(args):
    text = summary(load_snapshot(args.snapshot), linked=args.link_profile)
    if args.out is None:
        print(text, end="")
        return
    if args.out.suffix.lower() != ".md":
        raise ValueError("Choose a .md output file")
    with args.out.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(text)


def make_parser():
    parser = argparse.ArgumentParser(description="Inspect visible GitHub achievement cards.")
    parser.add_argument("--version", action="version", version=f"Achievement Ledger {__version__}")
    commands = parser.add_subparsers(dest="command", required=True)
    markdown = commands.add_parser("markdown", help="Export just the observed cards as a Markdown table")
    markdown.set_defaults(handler=markdown_command)
    markdown.add_argument("snapshot", type=Path)
    markdown.add_argument("--out", type=Path, help="Write a new .md file instead of stdout")
    markdown.add_argument("--link-profile", action="store_true", help="Include public profile links")
    doctor = commands.add_parser("doctor", help="Check the installation without revealing account details")
    doctor.set_defaults(handler=doctor_command)
    doctor.add_argument("--github", metavar="USER", help="Also test public cards and gh account match")
    doctor.add_argument("--json", action="store_true")
    award = commands.add_parser("award", help="Check a visible card and its first unlock time")
    award.set_defaults(handler=award_command)
    award.add_argument("user")
    award.add_argument("badge")
    award.add_argument("--json", action="store_true")
    verify = commands.add_parser("verify", help="Cross-check all visible tiers against award history")
    verify.set_defaults(handler=verify_command)
    verify.add_argument("user")
    verify.add_argument("--json", action="store_true")
    check = commands.add_parser("scan", help="Read a profile or a saved GitHub page")
    check.set_defaults(handler=scan_command)
    check.add_argument("user")
    check.add_argument("--from-html", type=Path, help="Use a local Achievements tab instead")
    check.add_argument("--json", action="store_true", help="Print a machine-readable snapshot")
    destinations(check)
    diff = commands.add_parser("diff", help="Compare two snapshots offline")
    diff.set_defaults(handler=diff_command)
    diff.add_argument("before", type=Path)
    diff.add_argument("after", type=Path)
    diff.add_argument("--json", action="store_true", help="Print changes as JSON")
    diff.add_argument("--activity", action="store_true", help="Also compare measured totals")
    activity = commands.add_parser("progress", help="Estimate milestones for the signed-in gh account")
    activity.set_defaults(handler=progress_command)
    activity.add_argument("user")
    activity.add_argument("--public-prs", action="store_true",
                          help="Count only merged PRs in currently public repositories")
    activity.add_argument("--independent-answers", action="store_true",
                          help="Exclude questions you opened and answers you selected")
    activity.add_argument("--json", action="store_true", help="Print the snapshot with counts")
    destinations(activity)
    explorer = commands.add_parser("explore", help="Build an interactive offline history viewer")
    explorer.set_defaults(handler=explore_command)
    source = explorer.add_mutually_exclusive_group(required=True)
    source.add_argument("--archive", type=Path, help="One account's folder of JSON readings")
    source.add_argument("--example", action="store_true", help="Use only built-in fictional data")
    explorer.add_argument("out", type=Path, help="New .html file")
    project = commands.add_parser("project", help="Check one public project owned by the gh account")
    project.set_defaults(handler=project_command)
    project.add_argument("name", help="Repository name without owner")
    project.add_argument("--json", action="store_true")
    report = commands.add_parser("report", help="Render a snapshot or a folder of readings as HTML")
    report.set_defaults(handler=report_command)
    report.add_argument("snapshot", type=Path)
    report.add_argument("out", type=Path)
    report.add_argument("--redact", action="store_true",
                        help="Omit the account, timestamp, source and activity from the HTML")
    history = commands.add_parser("timeline", help="Show chronological changes in a snapshot folder")
    history.set_defaults(handler=timeline_command)
    history.add_argument("folder", type=Path)
    history.add_argument("--json", action="store_true")
    table = commands.add_parser("csv", help="Export one snapshot or a timeline for spreadsheets")
    table.set_defaults(handler=csv_command)
    table.add_argument("source", type=Path)
    table.add_argument("out", type=Path)
    guide = commands.add_parser("guide", help="Look up evidence and estimated badge milestones offline")
    guide.set_defaults(handler=guide_command)
    guide.add_argument("badge", nargs="?")
    guide.add_argument("--json", action="store_true")
    return parser


def main(argv=None):
    parser = make_parser()
    args = parser.parse_args(argv)
    try:
        args.handler(args)
    except (ValueError, OSError, HTTPException) as error:
        parser.exit(1, f"ledger: {error}\n")


if __name__ == "__main__":
    main()
