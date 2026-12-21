"""A small, offline Markdown export that never exposes activity estimates."""
from .history import validate
from .report import title


def summary(data, *, linked=False):
    validate(data)
    if linked and data["source"] != "public":
        raise ValueError("Use a public scan to include profile links")
    lines = ["| Achievement | Observed tier |", "| --- | --- |"]
    for slug, tier in sorted(data["badges"].items()):
        name = title(slug)
        if linked:
            url = f"https://github.com/{data['login']}?achievement={slug}&tab=achievements"
            name = f"[{name}]({url})"
        lines.append(f"| {name} | {tier} |")
    return "\n".join(lines) + "\n"
