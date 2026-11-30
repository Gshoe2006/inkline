#!/usr/bin/env python3
"""Puts better translations into Inkline: updates inkengine/locale/<code>.json and marks them as reviewed.

    python3 packaging/translations/apply.py suggestions.csv            apply, then say what changed
    python3 packaging/translations/apply.py sheet.csv --dry-run        only say what would change
    python3 packaging/translations/apply.py sheet.csv --all-checked    a review sheet whose every row was checked
    python3 packaging/translations/apply.py s.csv --note "issue #140"  noted beside each reviewed string
    python3 packaging/translations/apply.py issue.md --dry-run         an issue's text, pasted whole into a file

It reads either kind of CSV, or the text of a "Suggest a better translation" issue with one in it (the
```csv block GitHub shows under "Several suggestions"):

  key,language,new_text[,current_text,comment]
      What the review web page copies and the "Suggest a better translation" issue asks for. language is a code
      (fr) or a name (Français). An empty new_text means "checked, it's fine as it is".
  A review sheet from packaging/translation_sheet.py
      Where,English,<language>,Needs review,Better wording,Comment,Key. Each row with a better wording is
      applied; with --all-checked the rest of the rows count as checked too.

Each new text must keep the English's {placeholders} and, for a menu item, one & (the keyboard letter). If any
row is wrong, nothing is written. A string applied, or confirmed, is moved from "needs_review" to "reviewed" in
packaging/translations/review.json. The translation files are rewritten exactly as they're kept (sorted keys,
indent 1), so the only change in git diff is the strings themselves.

A page of the user guide (the key "@help: <page>", its new text the whole page) is written to
inkapp/help/<code>/<page>.md, and what changes in it is shown as a diff. It must keep the English page's headings
(as many, at the same levels), its links (the same, in the same order), and name what it puts in bold as that
language's window does; if not, nothing is written and the problem is said.

Word lists (other keys starting with @, such as "@crossword: Animals") live in Python files, so they're listed for
editing by hand rather than changed here.
"""

import csv
import difflib
import io
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import review  # noqa: E402

HELP = os.path.join(review.ROOT, "inkapp", "help")   # the user guide: HELP/<code>/<page>.md
HELP_KEY = "@help: "

NAMES = {"es": "Español", "fr": "Français", "pt": "Português", "de": "Deutsch", "it": "Italiano", "nl": "Nederlands",
         "pl": "Polski", "sv": "Svenska", "ja": "日本語", "uk": "Українська", "ru": "Русский", "zh": "简体中文", "ko": "한국어",
         "ar": "العربية", "he": "עברית"}
ENGLISH_NAMES = {"es": "Spanish", "fr": "French", "pt": "Portuguese", "de": "German", "it": "Italian", "nl": "Dutch",
                 "pl": "Polish", "sv": "Swedish", "ja": "Japanese", "uk": "Ukrainian", "ru": "Russian",
                 "zh": "Simplified Chinese", "ko": "Korean", "ar": "Arabic", "he": "Hebrew"}


class Problem(Exception):
    pass


def language(text):
    """A language code from "fr", "Français", "French" or "Français (French)"; None if it isn't one of Inkline's languages."""
    t = (text or "").strip()
    low = t.lower()
    if low in NAMES:
        return low
    for code in NAMES:
        if low.startswith(NAMES[code].lower()) or low.startswith(ENGLISH_NAMES[code].lower()):
            return code
    return None


def placeholders(s):
    return sorted(re.findall(r"\{\w+\}", s))


def has_accelerator(s):
    return bool(re.search(r"&(?!amp;)\w", s))


def check(key, new):
    """Why a new translation can't be used for an English key, or None."""
    if not new.strip():
        return "is empty"
    if new != new.strip():
        return "starts or ends with a space"
    if placeholders(key) != placeholders(new):
        return f"must keep the placeholders {' '.join(placeholders(key)) or '(none)'}"
    if has_accelerator(key) != has_accelerator(new):
        return "needs an & before a letter (a menu's keyboard letter)" if has_accelerator(key) \
            else "mustn't have an & before a letter (only menu items have one)"
    if new.count("\t") != key.count("\t"):
        return "must keep the tab before the shortcut (e.g. \\tCtrl+C)"
    return None


def from_issue(text):
    """The CSV in an issue's text: the fenced block that starts with key,language,new_text; else the text as it is."""
    for block in re.findall(r"^```[^\n]*\n(.*?)^```\s*$", text, re.M | re.S):
        if block.lstrip("\ufeff").lower().startswith("key,language,new_text"):
            return block
    return text


def read_rows(text, all_checked=False):
    """[(language, key, new_text or "", current_text or "")] from either kind of CSV, or an issue's text with one."""
    text = from_issue(text.lstrip("\ufeff").replace("\r\n", "\n"))
    reader = csv.reader(io.StringIO(text))
    try:
        header = next(reader)
    except StopIteration:
        return []
    low = [h.strip().lower() for h in header]
    out = []
    if {"key", "language", "new_text"} <= set(low):
        k, lang, new = low.index("key"), low.index("language"), low.index("new_text")
        cur = low.index("current_text") if "current_text" in low else None
        for n, row in enumerate(reader, 2):
            if not any(c.strip() for c in row):
                continue
            row += [""] * (len(header) - len(row))
            code = language(row[lang])
            if code is None:
                raise Problem(f"line {n}: {row[lang]!r} isn't one of the languages: {', '.join(NAMES)}")
            out.append((code, row[k], row[new], row[cur] if cur is not None else ""))
        return out
    if len(low) >= 5 and low[0] == "where" and low[1] == "english":
        code = language(header[2])
        if code is None:
            raise Problem(f"the sheet's third column, {header[2]!r}, isn't one of the languages")
        better = low.index("better wording")
        key_col = low.index("key") if "key" in low else None
        for row in reader:
            if not any(c.strip() for c in row):
                continue
            row += [""] * (len(header) - len(row))
            where, en, current = row[0], row[1], row[2]
            key = row[key_col] if key_col is not None and row[key_col] else (
                en if where in review.PAGE_PLACES else "@" + where)
            new = row[better].strip()
            if new or all_checked:
                out.append((code, key, new, current))
        return out
    raise Problem("the first line must be key,language,new_text or a review sheet's headings (Where,English,...)")


# --- the user guide's pages -------------------------------------------------------------------------------------

def page_text(text):
    """A page as it's kept: Unix line ends, no space at the ends of lines, one newline at the end."""
    lines = [line.rstrip() for line in text.replace("\r\n", "\n").replace("\r", "\n").split("\n")]
    return "\n".join(lines).strip("\n") + "\n"


def links(text):
    """Every link target in a page, as written (as inkapp/guide.py finds them)."""
    return re.findall(r"\]\(([^)\s]+)\)", text)


def headings(text):
    return [len(m) for m in re.findall(r"^(#+) ", text, re.M)]


def bold(text):
    """The names a page puts in bold, a menu path (File → Save project) as each of its parts."""
    return [part.replace("\xa0", " ").strip() for b in re.findall(r"\*\*(.+?)\*\*", text) for part in b.split(" → ")]


def variants(text):
    """The ways a page may name an on-screen string (as tests/test_guide.py allows): without its keyboard letter,
    the shortcut after a tab or a closing …, or only what comes before a ( or a colon. A Japanese menu's keyboard
    letter, ファイル(&F), goes with its brackets."""
    text = re.sub(r"\(&\w\)", "", text)
    text = re.sub(r"&(?=\w)", "", text.split("\t")[0].replace("&&", "\0")).replace("\0", "&").replace("\xa0", " ")
    out = {text, text.rstrip("…").rstrip()}
    for sep in (" (", ": ", " : "):
        if sep in text:
            out.add(text.split(sep)[0].strip())
    return out


def read_page(code, page, help_dir=None):
    path = os.path.join(help_dir or HELP, code, f"{page}.md")
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except FileNotFoundError:
        return None


def page_problem(code, page, new, help_dir=None, locale_dir=None):
    """Why a new text for a page of the guide can't be used, or None: it keeps the English page's headings and links
    and names in bold what that language's window shows."""
    english = read_page("en", page, help_dir)
    if english is None or not re.fullmatch(r"[a-z0-9-]+", page):
        return "isn't a page of the user guide"
    if not new.strip():
        return "is empty"
    if not new.lstrip().startswith("# "):
        return "must start with the page's title, a line starting with \"# \""
    if headings(new) != headings(english):
        return (f"must have the English page's headings, as many and at the same levels (# is a title, ## a heading):"
                f" {' '.join('#' * n for n in headings(english))}, not {' '.join('#' * n for n in headings(new))}")
    if links(new) != links(english):
        missing = [h for h in links(english) if h not in links(new)]
        extra = [h for h in links(new) if h not in links(english)]
        why = "; ".join(x for x in (missing and "missing " + ", ".join(missing),
                                    extra and "not in the English " + ", ".join(extra)) if x) or "in a different order"
        return f"must keep the English page's links, the same and in the same order ({why})"
    with open(os.path.join(locale_dir or review.LOCALE, f"{code}.json"), encoding="utf-8") as f:
        names = set()
        for value in json.load(f).values():
            names |= variants(value)
    allowed = names | set(bold(english)) | set(bold(read_page(code, page, help_dir) or ""))
    unknown = [n for n in dict.fromkeys(bold(new)) if n not in allowed]
    if unknown:
        return ("names in **bold** must be written as the window shows them in this language (or not be bold): "
                + ", ".join(unknown))
    return None


def page_diff(code, page, new, help_dir=None):
    old = read_page(code, page, help_dir) or ""
    name = f"inkapp/help/{code}/{page}.md"
    return "".join(difflib.unified_diff(old.splitlines(True), new.splitlines(True), "a/" + name, "b/" + name))


def plan(rows, locale_dir=None, help_dir=None):
    """What to do: ({code: {key: new}}, [(code, key) confirmed as they are], [hand edits], [problems]). A guide page's
    new text is in the first, under its "@help: <page>" key."""
    locale_dir = locale_dir or review.LOCALE
    changes, confirmed, by_hand, problems = {}, [], [], []
    catalogs = {}
    for code, key, new, current in rows:
        if key.startswith(HELP_KEY):
            page = key[len(HELP_KEY):].strip()
            now = read_page(code, page, help_dir)
            if not new.strip() or (now is not None and page_text(new) == now):
                confirmed.append((code, key))
                continue
            new = page_text(new)
            why = page_problem(code, page, new, help_dir, locale_dir)
            if why:
                problems.append(f"{code}: the guide's page {page!r} {why}")
                continue
            if current and now is not None and page_text(current) != now:
                print(f"note: {code}: the guide's page {page!r} has changed since the suggestion was made: "
                      "check the diff keeps both")
            changes.setdefault(code, {})[key] = new
            continue
        if key.startswith("@"):
            if new and new != current:
                by_hand.append((code, key, current, new))
            else:
                confirmed.append((code, key))
            continue
        if code not in catalogs:
            with open(os.path.join(locale_dir, f"{code}.json"), encoding="utf-8") as f:
                catalogs[code] = json.load(f)
        cat = catalogs[code]
        if key not in cat:
            problems.append(f"{code}: {key!r} isn't a string Inkline has (copy the English exactly, or the Key column)")
            continue
        if not new or new == cat[key]:
            confirmed.append((code, key))
            continue
        why = check(key, new)
        if why:
            problems.append(f"{code}: {key!r} → {new!r} {why}")
            continue
        if current and current != cat[key]:
            print(f"note: {code}: {key!r} has changed since the suggestion was made ({current!r} → {cat[key]!r})")
        changes.setdefault(code, {})[key] = new
    pending = {(code, key) for code, key, *_ in by_hand}   # a list with one entry still to edit isn't checked yet
    confirmed = [c for c in dict.fromkeys(confirmed) if c not in pending]
    return changes, confirmed, by_hand, problems


def write_catalog(path, updates):
    updates = {k: v for k, v in updates.items() if not k.startswith("@")}
    if not updates:
        return
    with open(path, encoding="utf-8") as f:
        before = f.read()
    data = json.loads(before)
    if review.dumps(data) != before:
        raise Problem(f"{path} isn't written the usual way (sorted, indent 1); not touching it")
    data.update(updates)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(review.dumps(data))


def apply(rows, locale_dir=None, review_path=None, note=None, dry_run=False, help_dir=None):
    locale_dir = locale_dir or review.LOCALE
    changes, confirmed, by_hand, problems = plan(rows, locale_dir, help_dir)
    if problems:
        raise Problem("nothing written:\n  " + "\n  ".join(problems))
    for code, updates in sorted(changes.items()):   # a page's changes, as git diff shows them, before they're made
        for key, new in sorted(updates.items()):
            if key.startswith(HELP_KEY):
                print(page_diff(code, key[len(HELP_KEY):].strip(), new, help_dir), end="")
    if not dry_run:
        for code, updates in changes.items():
            write_catalog(os.path.join(locale_dir, f"{code}.json"), updates)
            for key, new in updates.items():
                if key.startswith(HELP_KEY):
                    with open(os.path.join(help_dir or HELP, code, f"{key[len(HELP_KEY):].strip()}.md"), "w",
                              encoding="utf-8", newline="\n") as f:
                        f.write(new)
        marks = review.load(review_path)
        import datetime
        stamp = datetime.date.today().isoformat() + (f" {note}" if note else "")
        for code, updates in changes.items():
            for key in updates:
                review.mark_reviewed(marks, code, key, stamp)
        for code, key in confirmed:
            review.mark_reviewed(marks, code, key, stamp)
        review.save(marks, review_path)
    return changes, confirmed, by_hand


def main(argv):
    args = [a for a in argv[1:] if not a.startswith("--")]
    note = None
    if "--note" in argv:
        i = argv.index("--note")
        note = argv[i + 1] if i + 1 < len(argv) else None
        if note in args:
            args.remove(note)
    if not args:
        sys.exit(__doc__)
    rows = []
    try:
        for path in args:
            with open(path, encoding="utf-8-sig") as f:
                rows += read_rows(f.read(), "--all-checked" in argv)
        changes, confirmed, by_hand = apply(rows, note=note, dry_run="--dry-run" in argv)
    except Problem as e:
        sys.exit(str(e))
    verb = "would change" if "--dry-run" in argv else "changed"
    for code, updates in sorted(changes.items()):
        for key, new in sorted(updates.items()):
            if key.startswith(HELP_KEY):   # a whole page: what changes in it, as git diff would show it
                page = key[len(HELP_KEY):].strip()
                print(f"{verb} {code}: the guide's page {page} (inkapp/help/{code}/{page}.md), as shown above")
            else:
                print(f"{verb} {code}: {key!r} → {new!r}")
    print(f"{sum(len(u) for u in changes.values())} {verb}, {len(confirmed)} confirmed as they are"
          + (" (dry run: nothing written)" if "--dry-run" in argv else ""))
    for code, key, current, new in by_hand:
        print(f"edit by hand ({key[1:]}, {code}): {current!r} → {new!r}")
    if by_hand:
        print("Word lists are in inkengine/patterns/*.py; after editing, mark them checked with a CSV line "
              "key,language,new_text with an empty new_text.")


if __name__ == "__main__":
    main(sys.argv)
