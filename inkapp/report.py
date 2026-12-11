"""Help → Report a problem… and Help → Suggest a feature…: GitHub's bug report or feature request form, opened in the
browser with what helps filled in.

As File → Share in the gallery… does (share.py), Inkline sends nothing itself: it has no server. It opens the form
with the versions, the system and, for a problem, the last error Inkline hit (and, if the person ticks it, the page's
settings, so the problem can be repeated), and the person describes the rest there and presses Submit, or doesn't.
The dialog shows everything that goes in the form first (report_dialog.py). The details are in English: they're for
whoever reads the issue.

The last error: drawing that fails (the preview, thumbnails) and errors nobody caught are printed for a bug report,
but a windowed app's printed output goes nowhere, so the last one is also kept here (remember, install). A path in it
under the person's home folder is shown from "~", so it doesn't carry their user name.
"""

import json
import os
import platform
import sys
import threading
import traceback
import urllib.parse

from . import share, template

FORMS = {"problem": "bug-report.yml", "idea": "feature-request.yml"}
TITLES = {"problem": "Problem: ", "idea": "Idea: "}
MAX_ERROR = 3000   # characters of the last error kept: its end, where the error itself is

_last = {"error": ""}


def scrub(text):
    """text with the person's home folder written "~" (a user name is personal data)."""
    home = os.path.expanduser("~")
    if len(home) > 1:
        text = text.replace(home, "~")
        if os.sep == "\\":
            text = text.replace(home.replace("\\", "/"), "~")
    return text


def remember(text):
    """Keep text (a traceback) as the last error, for a problem report."""
    text = scrub((text or "").strip())
    _last["error"] = text[-MAX_ERROR:]


def last_error():
    return _last["error"]


def forget():
    _last["error"] = ""


def install():
    """Keep errors nobody caught, on any thread, as the last error, and still print them as Python does."""
    before, before_thread = sys.excepthook, threading.excepthook

    def hook(kind, value, tb):
        remember("".join(traceback.format_exception(kind, value, tb)))
        before(kind, value, tb)

    def thread_hook(args):
        if args.exc_type is not SystemExit:
            remember("".join(traceback.format_exception(args.exc_type, args.exc_value, args.exc_traceback)))
        before_thread(args)

    sys.excepthook, threading.excepthook = hook, thread_hook


def system(version):
    """The versions and the system, one "name: value" a line."""
    from PySide6 import __version__ as pyside
    from PySide6.QtCore import qVersion
    from inkengine import __version__ as engine
    from inkengine.i18n import LANG
    lines = [("Inkline", version), ("Inkengine", engine), ("System", platform.platform()),
             ("Python", platform.python_version()), ("Qt", f"{qVersion()} (PySide6 {pyside})"), ("Language", LANG)]
    return "\n".join(f"{k}: {v}" for k, v in lines)


def page_settings(s):
    """The page's settings, as a template keeps them (no photos, class names or names on name pages): compact JSON."""
    return json.dumps(template.settings_of(s), ensure_ascii=False, separators=(",", ":"), sort_keys=True)


def personal_data(settings_json):
    """What personal data the settings seem to hold ("an email address"...), or ""."""
    for text in share.strings(json.loads(settings_json)):
        what = share.personal_data(text)
        if what:
            return what
    return ""


def details(kind, version, settings_json=""):
    """Everything the form is filled in with, as the dialog shows it and Copy the details copies it."""
    parts = [system(version)]
    if kind == "problem":
        parts.append("Last error:\n" + (last_error() or "(none since Inkline started)"))
        if settings_json:
            parts.append("This page's settings:\n" + settings_json)
    return "\n\n".join(parts)


def issue_url(kind, version, settings_json=""):
    """(the link that opens the form filled in, whether everything fits in it). What doesn't fit (a long error, the
    settings) is left out of the link, to paste from the clipboard (details)."""
    params = {"template": FORMS[kind], "title": TITLES[kind], "system": system(version)}
    base = f"{share.ISSUE_URL}?{urllib.parse.urlencode(params, quote_via=urllib.parse.quote)}"
    if kind != "problem":
        return base, True
    extra = {"error": last_error()} if last_error() else {}
    if settings_json:
        extra["settings"] = settings_json
    if not extra:
        return base, True
    whole = f"{base}&{urllib.parse.urlencode(extra, quote_via=urllib.parse.quote)}"
    return (whole, True) if len(whole) <= share.MAX_URL else (base, False)
