"""Read and order an offline collection without assuming filename chronology."""
from pathlib import Path

from .history import changes, instant, load_snapshot, save_snapshot, validate


def collection(folder: Path):
    if not folder.is_dir():
        raise ValueError("Choose a directory of Ledger snapshots")
    by_date = {}
    owner = None
    for path in sorted(folder.glob("*.json")):
        if path.is_symlink() or not path.is_file():
            raise ValueError(f"Expected a regular snapshot file: {path.name}")
        try:
            data = load_snapshot(path)
        except ValueError as error:
            raise ValueError(f"{path.name}: {error}") from error
        key = data["login"].lower()
        if owner is not None and owner != key:
            raise ValueError("A timeline must contain only one profile")
        owner = key
        stamp = instant(data["read_at"])
        if stamp in by_date and data != by_date[stamp]:
            raise ValueError(f"Conflicting snapshots at {stamp.isoformat()}")
        by_date[stamp] = data
    if not by_date:
        raise ValueError("No JSON snapshots in this directory")
    return [by_date[i] for i in sorted(by_date)]


def record(root, data):
    """Keep accounts in separate directories and refuse timestamp collisions."""
    validate(data)
    user = data["login"].lower()
    # Prefix the directory to avoid Windows device names such as CON and NUL.
    target = root / ("user-" + user)
    if target.is_symlink():
        raise ValueError("The account directory cannot be a symbolic link")
    target.mkdir(mode=0o700, parents=True, exist_ok=True)
    stamp = instant(data["read_at"])
    path = target / (stamp.strftime("%Y%m%dT%H%M%S%fZ") + ".json")
    if any(target.glob("*.json")):
        existing = collection(target)
        if existing[0]["login"].lower() != user:
            raise ValueError("Account directory contains a different profile")
        if stamp <= instant(existing[-1]["read_at"]):
            raise ValueError("Archive already has an equal or later reading")
    save_snapshot(path, data)
    return path


def timeline(records):
    rows = []
    previous = None
    for data in records:
        row = {"read_at": instant(data["read_at"]).isoformat(), "visible": len(data["badges"]),
               "source": data["source"], "changes": None}
        if previous is not None:
            row["changes"] = changes(previous, data)
        rows.append(row)
        previous = data
    return {"login": records[0]["login"], "entries": rows}


def text_timeline(result):
    yield f"@{result['login']}   {len(result['entries'])} snapshots"
    for row in result["entries"]:
        yield f"{row['read_at']}  {row['visible']} visible  ({row['source']})"
        delta = row["changes"]
        if delta is None:
            yield "  Baseline"
            continue
        if not delta["badges"]:
            yield "  No visible badge changes"
        for item in delta["badges"]:
            yield f"  {item['badge']}: {item['change']} ({item['before'] or '-'} -> {item['after'] or '-'})"
        for item in delta["activity"]:
            yield f"  {item['badge']} activity: {item['delta']:+d}"
