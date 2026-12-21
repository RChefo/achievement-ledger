"""Diagnostics safe to paste into a support request."""
from http.client import HTTPException
from importlib.resources import files
import platform
import shutil

from . import __version__
from .activity import fetch
from .profile import login, parse_page, scan


def diagnose(user=None):
    result = {"ledger": __version__, "python": platform.python_version(),
              "system": platform.system(), "gh": "available" if shutil.which("gh") else "missing"}
    try:
        css = files("ledger").joinpath("report.css").read_text(encoding="utf-8")
        result["stylesheet"] = "ok" if "@media print" in css else "incomplete"
    except (OSError, KeyError, UnicodeError):
        result["stylesheet"] = "unavailable"
    try:
        parse_page("Example", '<title>Example / Achievements</title>'
                   '<details data-achievement-slug="quickdraw"></details>')
        result["parser"] = "ok"
    except ValueError:
        result["parser"] = "failed"
    if user is None:
        return result
    login(user)
    try:
        scan(user)
        result["public_profile"] = "readable"
    except ValueError:
        result["public_profile"] = "check visibility or page format"
    except (OSError, HTTPException):
        result["public_profile"] = "request failed"
    if result["gh"] == "available":
        try:
            actual = login(fetch("query { viewer { login } }")["login"])
            result["account"] = "match" if actual.lower() == user.lower() else "mismatch"
        except (KeyError, TypeError, ValueError):
            result["account"] = "unavailable"
    else:
        result["account"] = "not checked"
    return result


def healthy(result):
    return (result["parser"] == result["stylesheet"] == "ok"
            and result.get("account", "match") == "match"
            and result.get("public_profile", "readable") == "readable")
