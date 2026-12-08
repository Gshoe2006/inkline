#!/usr/bin/env python3
"""The shared template gallery: checks the templates in gallery/, draws their previews and writes gallery/index.json,
which Inkline downloads (File → Starter templates… → Gallery (online); inkapp/gallery.py) from GitHub Pages.

    python3 packaging/gallery.py build              check every template, draw the previews, write index.json
    python3 packaging/gallery.py check              only check (exit 1 if a template is refused or index.json is stale)
    python3 packaging/gallery.py add FILE --id ID --age AGE --languages fr,en [--tags a,b] [--author NAME]
                                                    take in a shared template (checked first), then build
    python3 packaging/gallery.py add --issue N --id ID [--tags a,b]
                                                    the same, from a Share a template issue (File → Share in the
                                                    gallery… fills it in): its template, languages, ages and author
    python3 packaging/gallery.py publish FOLDER     check, then copy the gallery into FOLDER (the Pages site's gallery/)

gallery/ holds, for each template, an id (lowercase letters, digits and hyphens):
    templates/<id>.inklinetemplate   the template, as File → Export template writes it
    templates/<id>.json              what the index says of it: {"author": "", "languages": ["fr"], "age": "7-9",
                                     "tags": ["spelling"]}, and "starter": true for a copy of a starter template
                                     (build copies inkapp/templates/<id>.inklinetemplate over it)
    previews/<id>.png                its first page, drawn by build with Inkline's own engine
and index.json, listing them all with each file's SHA-256 and size (docs/gallery.md).

A template is refused unless it's one Inkline's strict reader (inkapp/template.py) takes whole, with nothing in it
the reader would skip (no paper, no names typed on name pages or name mazes, no test page, no settings it doesn't
know), and nothing that looks like personal data anywhere in it or its .json: an email address, a web address, a
phone number or an @handle. The author is a display name the contributor chooses, or nothing.
"""

import argparse
import hashlib
import html
import json
import os
import re
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

from inkapp import gallery, starters, template  # noqa: E402

FOLDER = os.path.join(ROOT, "gallery")
PREVIEW_HEIGHT = 192          # px: twice the card's picture, sharp on a high-density screen
META_KEYS = {"author", "languages", "age", "tags", "starter"}
# what a template may hold, and what personal data looks like: Inkline's own (inkapp/share.py), so what File → Share
# in the gallery… checks before it opens the form is what's checked here
from inkapp.share import PERSONAL, TOP_KEYS, ShareError, personal_data  # noqa: E402,F401
from inkapp.share import strings as _strings  # noqa: E402


class Refused(Exception):
    """A template the gallery can't take: the message says which and why."""


def paths(entry_id, folder=FOLDER):
    file, preview = gallery.entry_paths(entry_id)
    return (os.path.join(folder, file), os.path.join(folder, "templates", f"{entry_id}.json"),
            os.path.join(folder, preview))


def ids(folder=FOLDER):
    d = os.path.join(folder, "templates")
    if not os.path.isdir(d):
        return []
    return sorted(f[:-len(template.EXT) - 1] for f in os.listdir(d) if f.endswith("." + template.EXT))


def check_meta(meta, entry_id):
    """A template's .json, checked: {author, languages, age, tags, starter}."""
    if not isinstance(meta, dict):
        raise Refused(f"{entry_id}: its .json isn't an object")
    extra = set(meta) - META_KEYS
    if extra:
        raise Refused(f"{entry_id}: its .json has fields the gallery doesn't take: {', '.join(sorted(extra))}")
    author = meta.get("author", "")
    if not isinstance(author, str) or len(author) > gallery.MAX_AUTHOR or template.clean_text(author, 99) != author:
        raise Refused(f"{entry_id}: the author must be a display name of at most {gallery.MAX_AUTHOR} characters")
    langs, age, tags = meta.get("languages"), meta.get("age"), meta.get("tags", [])
    from inkengine.i18n import LANGUAGES
    if not isinstance(langs, list) or not langs or any(c not in LANGUAGES for c in langs) or len(set(langs)) != len(langs):
        raise Refused(f"{entry_id}: languages must list some of {', '.join(LANGUAGES)}")
    if age not in gallery.AGE_KEYS:
        raise Refused(f"{entry_id}: age must be one of {', '.join(gallery.AGE_KEYS)}")
    if not isinstance(tags, list) or len(tags) > gallery.MAX_TAGS or any(
            not isinstance(t, str) or not re.fullmatch(r"[^\W_][\w -]*", t) or t != t.lower() or len(t) > gallery.MAX_TAG
            for t in tags):
        raise Refused(f"{entry_id}: tags must be at most {gallery.MAX_TAGS} short lowercase words")
    if not isinstance(meta.get("starter", False), bool):
        raise Refused(f"{entry_id}: starter must be true or false")
    for text in _strings({k: v for k, v in meta.items() if k != "starter"}):
        what = personal_data(text)
        if what:
            raise Refused(f"{entry_id}: its .json seems to hold personal data ({what}); the gallery doesn't take any")
    return {"author": author, "languages": list(langs), "age": age, "tags": list(tags),
            "starter": meta.get("starter", False)}


def check_template(raw, entry_id):
    """A template file's bytes, checked as the gallery takes them (inkapp/share.check): the Template."""
    if not gallery.ID.match(entry_id):
        raise Refused(f"{entry_id}: an id is lowercase letters, digits and hyphens")
    from inkapp import share
    try:
        return share.check(raw)
    except ShareError as e:
        raise Refused(f"{entry_id}: {e}") from None


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def preview_png(t):
    """The template's first page as a PNG (the bytes): drawn with Inkline's engine on Letter paper, portrait."""
    from PySide6.QtCore import QBuffer, QIODevice
    from inkapp import thumbs
    from inkengine.page import Settings
    s, page = starters.first_page(template.apply(Settings(paper="letter", orient="portrait", margin="normal"), t))
    img = thumbs.draw(s, page, thumbs.Look(h=PREVIEW_HEIGHT, dpi=48, thicken=1.3, darken=1.4))
    buf = QBuffer()
    buf.open(QIODevice.OpenModeFlag.WriteOnly)
    img.save(buf, "PNG", 9)
    return bytes(buf.data())


def entry(entry_id, folder=FOLDER, draw=False):
    """The index entry for one template, every file checked (the preview drawn first with draw)."""
    tpath, mpath, ppath = paths(entry_id, folder)
    try:
        with open(tpath, "rb") as f:
            raw = f.read(template.MAX_BYTES + 1)
    except OSError:
        raise Refused(f"{entry_id}: its template can't be read") from None
    if len(raw) > template.MAX_BYTES:
        raise Refused(f"{entry_id}: it's too big to be a template")
    try:
        with open(mpath, encoding="utf-8") as f:
            meta = json.load(f)
    except (OSError, ValueError):
        raise Refused(f"{entry_id}: it has no .json saying its languages and age (templates/{entry_id}.json)") from None
    meta = check_meta(meta, entry_id)
    t = check_template(raw, entry_id)
    if draw:
        os.makedirs(os.path.dirname(ppath), exist_ok=True)
        with open(ppath, "wb") as f:
            f.write(preview_png(t))
    try:
        with open(ppath, "rb") as f:
            png = f.read(gallery.MAX_PREVIEW_BYTES + 1)
    except OSError:
        raise Refused(f"{entry_id}: it has no preview (python3 packaging/gallery.py build draws it)") from None
    if len(png) > gallery.MAX_PREVIEW_BYTES:
        raise Refused(f"{entry_id}: its preview is too big")
    file, preview = gallery.entry_paths(entry_id)
    pages = len(t.settings.get("page_list") or []) if t.what == "booklet" else 1
    e = {"id": entry_id, "name": t.name, "description": t.description, "author": meta["author"],
         "languages": meta["languages"], "age": meta["age"], "tags": meta["tags"], "what": t.what,
         "pages": max(1, pages), "file": file, "sha256": sha256(raw), "size": len(raw), "preview": preview,
         "preview_sha256": sha256(png), "preview_size": len(png)}
    gallery.check_entry(e)   # what Inkline itself accepts: never an entry it would skip
    return e


def index(folder=FOLDER, draw=False):
    """index.json's data: every template's entry, in id order, the starters first."""
    entries = [entry(i, folder, draw) for i in ids(folder)]
    order = {k: n for n, k in enumerate(starters.ORDER)}
    entries.sort(key=lambda e: (order.get(e["id"], len(order)), e["id"]))
    if len(entries) > gallery.MAX_ENTRIES:
        raise Refused(f"the gallery has more than {gallery.MAX_ENTRIES} templates")
    return {"app": gallery.APP, "kind": gallery.KIND, "format": gallery.FORMAT, "templates": entries}


def dumps(data):
    return json.dumps(data, ensure_ascii=False, indent=1) + "\n"


def copy_starters(folder=FOLDER):
    """Copy each starter template marked "starter": true over its gallery copy (so they never drift apart)."""
    for i in ids(folder):
        _t, mpath, _p = paths(i, folder)
        try:
            with open(mpath, encoding="utf-8") as f:
                starter = json.load(f).get("starter") is True
        except (OSError, ValueError, AttributeError):
            continue
        if starter and i in starters.ORDER:
            shutil.copyfile(starters.path(i), paths(i, folder)[0])


def build(folder=FOLDER):
    copy_starters(folder)
    data = index(folder, draw=True)
    text = dumps(data)
    if len(text.encode("utf-8")) > gallery.MAX_INDEX_BYTES:
        raise Refused("index.json would be bigger than Inkline reads")
    with open(os.path.join(folder, gallery.INDEX), "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    return data


def stale(folder=FOLDER):
    """What's wrong with the gallery as it is: a list of reasons (empty when it's ready to publish)."""
    try:
        want = dumps(index(folder))
    except (Refused, ValueError) as e:
        return [str(e)]
    out = []
    for i in ids(folder):
        _t, mpath, _p = paths(i, folder)
        with open(mpath, encoding="utf-8") as f:
            if json.load(f).get("starter") is True and i in starters.ORDER:
                with open(starters.path(i), "rb") as a, open(paths(i, folder)[0], "rb") as b:
                    if a.read() != b.read():
                        out.append(f"{i}: differs from the starter template (build copies it again)")
    try:
        with open(os.path.join(folder, gallery.INDEX), encoding="utf-8") as f:
            have = f.read()
    except OSError:
        have = ""
    if have != want:
        out.append("index.json is out of date (python3 packaging/gallery.py build)")
    stray = sorted(f for f in os.listdir(os.path.join(folder, "previews")) if f.endswith(".png")
                   and f[:-4] not in ids(folder)) if os.path.isdir(os.path.join(folder, "previews")) else []
    out += [f"previews/{f}: no template of that id" for f in stray]
    return out


def read_issue(number):
    """A Share a template issue's text, read with the gh command (it must be signed in to GitHub)."""
    import subprocess
    try:
        r = subprocess.run(["gh", "api", f"repos/Gshoe2006/inkline/issues/{int(number)}", "--jq", ".body"],
                           capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.TimeoutExpired) as e:
        raise Refused(f"issue {number}: couldn't run gh ({e})") from None
    if r.returncode:
        raise Refused(f"issue {number}: gh couldn't read it: {r.stderr.strip()}")
    return r.stdout


def from_issue(number, body=None, folder=None):
    """{"path": the template written to a scratch file, "languages", "age", "author"} from a Share a template issue
    (body: its text, if already read). Refused when it holds no template to take (an attachment only: download it and
    give the file)."""
    import tempfile
    from inkapp import share
    try:
        offered = share.parse_issue(read_issue(number) if body is None else body)
    except ShareError as e:
        raise Refused(f"issue {number}: {e}") from None
    if offered["raw"] is None:
        where = f" ({offered['file']})" if offered["file"] else ""
        raise Refused(f"issue {number}: the template is only attached{where}: download it and run add FILE --id ...")
    fd, path = tempfile.mkstemp(suffix="." + template.EXT, dir=folder)
    with os.fdopen(fd, "wb") as f:
        f.write(offered["raw"])
    return {**offered, "path": path}


def add(path, entry_id, age, languages, tags=(), author="", folder=FOLDER):
    """Take in a shared template: checked, then copied in with its .json, and the gallery built again."""
    with open(path, "rb") as f:
        raw = f.read(template.MAX_BYTES + 1)
    if len(raw) > template.MAX_BYTES:
        raise Refused(f"{entry_id}: it's too big to be a template")
    if entry_id in ids(folder):
        raise Refused(f"{entry_id}: the gallery has a template of that id already")
    meta = check_meta({"author": author, "languages": list(languages), "age": age, "tags": list(tags)}, entry_id)
    check_template(raw, entry_id)
    tpath, mpath, _p = paths(entry_id, folder)
    os.makedirs(os.path.dirname(tpath), exist_ok=True)
    with open(tpath, "wb") as f:
        f.write(raw)
    with open(mpath, "w", encoding="utf-8", newline="\n") as f:
        f.write(dumps({k: v for k, v in meta.items() if k != "starter"}))
    return build(folder)


def page(data):
    """gallery/index.html on the site: the templates as a list to look through, each with its download."""
    rows = []
    for e in data["templates"]:
        by = f" · {html.escape(e['author'])}" if e["author"] else ""
        rows.append(f'<li><img src="{e["preview"]}" alt="" width="74" height="96" loading="lazy">'
                    f'<div><b>{html.escape(e["name"])}</b><p>{html.escape(e["description"])}</p>'
                    f'<small>{html.escape(", ".join(e["languages"]))} · {html.escape(e["age"])}{by}</small> '
                    f'<a href="{e["file"]}" download>Download</a></div></li>')
    return ("<!doctype html>\n<html lang=\"en\"><head><meta charset=\"utf-8\">"
            "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\"><title>Inkline template gallery</title>"
            "<style>body{font:16px/1.4 system-ui,sans-serif;max-width:46rem;margin:2rem auto;padding:0 16px;color:#222;"
            "background:#fafafa}ul{list-style:none;padding:0}li{display:flex;gap:12px;padding:10px 0;border-bottom:1px solid"
            " #ddd}img{border:1px solid #bbb;background:#fff;object-fit:contain}p{margin:.2rem 0}small{color:#555}"
            "@media (prefers-color-scheme:dark){body{background:#1d1d1d;color:#eee}small{color:#aaa}li{border-color:#444}"
            "a{color:#8cf}}</style></head><body><h1>Inkline template gallery</h1><p>Templates teachers have shared. "
            "Open them in Inkline with File → Starter templates… → Gallery (online), or download one and use File → "
            "Import template…. To share yours, see <a href=\"https://github.com/Gshoe2006/inkline/blob/main/docs/"
            "gallery.md\">how to share a template</a>.</p><p><a href=\"../\">← Translation review</a></p><ul>\n"
            + "\n".join(rows) + "\n</ul></body></html>\n")


def publish(out, folder=FOLDER):
    """Copy what Inkline downloads (index.json, the templates, the previews) and a page listing them into out."""
    bad = stale(folder)
    if bad:
        raise Refused("; ".join(bad))
    with open(os.path.join(folder, gallery.INDEX), encoding="utf-8") as f:
        data = json.load(f)
    for sub in ("templates", "previews"):
        os.makedirs(os.path.join(out, sub), exist_ok=True)
    shutil.copyfile(os.path.join(folder, gallery.INDEX), os.path.join(out, gallery.INDEX))
    for e in data["templates"]:
        for rel in (e["file"], e["preview"]):
            shutil.copyfile(os.path.join(folder, rel), os.path.join(out, rel))
    with open(os.path.join(out, "index.html"), "w", encoding="utf-8", newline="\n") as f:
        f.write(page(data))
    return data


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="command", required=True)
    sub.add_parser("build")
    sub.add_parser("check")
    a = sub.add_parser("add")
    a.add_argument("file", nargs="?", help="the template file (or --issue)")
    a.add_argument("--issue", type=int, help="take the template, its languages, ages and author from a Share a template "
                                             "issue (read with gh); --age, --languages and --author then override it")
    a.add_argument("--id", required=True)
    a.add_argument("--age", choices=gallery.AGE_KEYS)
    a.add_argument("--languages", help="comma-separated codes, e.g. fr or en,es")
    a.add_argument("--tags", default="")
    a.add_argument("--author")
    p = sub.add_parser("publish")
    p.add_argument("folder")
    args = ap.parse_args(argv)
    from PySide6.QtGui import QGuiApplication
    app = QGuiApplication.instance() or QGuiApplication(["gallery"])   # noqa: F841 — fonts, for drawing previews
    try:
        if args.command == "build":
            data = build()
            print(f"gallery/index.json: {len(data['templates'])} templates")
        elif args.command == "check":
            bad = stale()
            print("\n".join(bad) if bad else f"Gallery up to date: {len(ids())} templates.")
            return 1 if bad else 0
        elif args.command == "add":
            if bool(args.file) == bool(args.issue):
                ap.error("add: give the template FILE or --issue N")
            offered = from_issue(args.issue) if args.issue else {}
            path = offered.get("path") or args.file
            split = ([x.strip() for x in args.languages.split(",") if x.strip()] if args.languages
                     else offered.get("languages"))
            age = args.age or offered.get("age")
            if not split or not age:
                ap.error("add: --age and --languages (or an --issue that says them)")
            tags = [x.strip() for x in args.tags.split(",") if x.strip()]
            author = args.author if args.author is not None else offered.get("author", "")
            try:
                add(path, args.id, age, split, tags, author)
            finally:
                if offered:
                    os.remove(path)   # the issue's template, written to a scratch file
            print(f"added {args.id}; review the preview in gallery/previews/{args.id}.png, then commit gallery/")
        elif args.command == "publish":
            data = publish(args.folder)
            print(f"wrote {args.folder}: {len(data['templates'])} templates")
    except Refused as e:
        print(f"gallery: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
