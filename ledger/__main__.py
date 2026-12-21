"""Command line entry point."""
import argparse
from http.client import HTTPException
import json
from pathlib import Path

from .history import compare, load_snapshot, save_snapshot
from .profile import scan


def display(snapshot):
    print(f"@{snapshot['login']}   {snapshot['read_at']}   {snapshot['source']}")
    for slug, tier in snapshot["badges"].items():
        name = slug.replace("-", " ").title() if slug != "yolo" else "YOLO"
        print(f"{name:28} {tier}")


def main():
    parser = argparse.ArgumentParser(description="Inspect visible GitHub achievement cards.")
    commands = parser.add_subparsers(dest="command", required=True)
    check = commands.add_parser("scan", help="Read a profile or a saved GitHub page")
    check.add_argument("user")
    check.add_argument("--from-html", type=Path, help="Use a local Achievements tab instead")
    check.add_argument("--json", action="store_true", help="Print a machine-readable snapshot")
    check.add_argument("--save", type=Path, help="Write a new UTF-8 snapshot without overwriting")
    diff = commands.add_parser("diff", help="Compare two snapshots offline")
    diff.add_argument("before", type=Path)
    diff.add_argument("after", type=Path)
    diff.add_argument("--json", action="store_true", help="Print changes as JSON")
    args = parser.parse_args()
    try:
        if args.command == "diff":
            changes = compare(load_snapshot(args.before), load_snapshot(args.after))
            if args.json:
                print(json.dumps(changes, indent=2))
            elif not changes:
                print("No visible achievement changes.")
            else:
                for event in changes:
                    print(f"{event['badge']}: {event['change']} "
                          f"({event['before'] or '-'} -> {event['after'] or '-'})")
            return
        result = scan(args.user, args.from_html)
        if args.save:
            save_snapshot(args.save, result)
        if args.json:
            print(json.dumps(result, indent=2))
        else:
            display(result)
    except (ValueError, OSError, HTTPException) as error:
        parser.exit(1, f"ledger: {error}\n")


if __name__ == "__main__":
    main()
