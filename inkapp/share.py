"""File → Share in the gallery…: a template offered for the shared gallery from inside Inkline.

Inkline has no server and no account of its own, so it doesn't send the template anywhere itself. It checks the
template as the gallery's maintainer will (check: the strict template reader, nothing a template leaves out, nothing
that looks like personal data), then opens GitHub's "Share a template" form in the browser with every field filled in,
the template itself included (issue_url). The person reads it there and presses Submit, or doesn't: nothing leaves the
computer until they do. A template too long for a link is put on the clipboard instead, to paste into the form.

The maintainer takes it in with `python3 packaging/gallery.py add --issue N`, which reads the issue back
(parse_issue) and checks it all again (packaging/gallery.py uses this module's checks, so the two never differ).
"""

import json
import re
import urllib.parse

from inkengine.ages import AGES
from inkengine.i18n import LANGUAGES

from . import template

ISSUE_URL = "https://github.com/Gshoe2006/inkline/issues/new"
FORM = "share-template.yml"
MAX_URL = 7000          # characters: GitHub refuses much longer links; a longer template goes on the clipboard
MAX_AUTHOR = 40         # as gallery.MAX_AUTHOR

# the form's options (.github/ISSUE_TEMPLATE/share-template.yml), which parse_issue reads back
EVERY_LANGUAGE = "Every language"
LANGUAGE_OPTIONS = {"en": "English", "es": "Español (Spanish)", "fr": "Français (French)",
                    "pt": "Português (Brazilian Portuguese)", "de": "Deutsch (German)", "it": "Italiano (Italian)",
                    "nl": "Nederlands (Dutch)", "pl": "Polski (Polish)", "sv": "Svenska (Swedish)",
                    "ja": "日本語 (Japanese)", "uk": "Українська (Ukrainian)", "ru": "Русский (Russian)",
                    "zh": "简体中文 (Simplified Chinese)", "ko": "한국어 (Korean)", "ar": "العربية (Arabic)",
                    "he": "עברית (Hebrew)"}
AGE_OPTIONS = {"any": "Any age", "4-6": "Ages 4–6", "7-9": "Ages 7–9", "10+": "Ages 10+"}
FIELDS = {"template": "The template (filled in by Inkline)", "file": "The template", "name": "Name and one-line description",
          "languages": "Languages it suits", "age": "Ages", "author": "Author name to show (optional)"}

# what personal data looks like, in any text of a template or what's said about it
PERSONAL = [
    ("an email address", re.compile(r"[\w.+-]+@[\w-]+(\.[\w-]+)+")),
    ("a web address", re.compile(r"(https?://|www\.)\S+|\b[\w-]+\.(com|org|net|edu|gov|io|co|uk|fr|de|es|it|nl|pl|se"
                                 r"|jp|pt|br|info|me)\b", re.I)),
    ("a phone number", re.compile(r"\+?\(?\d[\d ().-]{7,}\d")),
    ("an @handle", re.compile(r"(?<![\w.])@\w{2,}")),
]
# settings in which a teacher types their own words: a template with any is for that language
TYPED = ("ws_words", "pack_words", "bingo_words", "memory_words", "crypto_text", "draw_text", "blanks_text",
         "trace_text", "cross_words", "vocab_words", "wotd_word", "reward_text")


class ShareError(Exception):
    """What stops a template being shared: the message says what (English, for the maintainer's script). what: the
    kind of personal data found ("an email address"...), for the share dialog to say in the language in use, or ""."""

    def __init__(self, message, what=""):
        super().__init__(message)
        self.what = what


def personal_data(text):
    """What personal data text seems to hold ("an email address"...), or ""."""
    for what, pattern in PERSONAL:
        m = pattern.search(text)
        if m and (what != "a phone number" or sum(c.isdigit() for c in m.group(0)) >= 9):
            return what
    return ""


def strings(value):
    """Every piece of text in a JSON value, keys included."""
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for k, v in value.items():
            yield str(k)
            yield from strings(v)
    elif isinstance(value, list):
        for v in value:
            yield from strings(v)


TOP_KEYS = {"app", "kind", "format", "version", "name", "description", "what", "settings"}


def check(raw):
    """A template file's bytes, checked as the gallery takes them: the Template, or ShareError saying why not."""
    try:
        t = template.loads(raw, "")
    except template.TemplateError as e:
        raise ShareError(f"it {e.text()}") from None
    data = json.loads(raw.decode("utf-8"))
    extra = set(data) - TOP_KEYS
    if extra:
        raise ShareError(f"it has fields a template doesn't: {', '.join(sorted(extra))}")
    settings = data["settings"]
    for k in settings:
        if k in template.LEFT_OUT:
            raise ShareError(f"it holds {k}, which a template leaves out (paper, names or the test page)")
    for p in settings.get("page_list") or []:
        for k in p:
            if k in template.PERSONAL_KEYS:
                raise ShareError(f"a page holds {k} (a name typed on a page), which a template leaves out")
    if template.check_settings(settings) != settings:
        raise ShareError("it holds settings this Inkline doesn't know, or can't use")
    for text in strings({"name": data.get("name", ""), "description": data.get("description", ""), "settings": settings}):
        what = personal_data(text)
        if what:
            raise ShareError(f"it seems to hold personal data ({what}); the gallery doesn't take any", what)
    if not t.name:
        raise ShareError("it has no name")
    return t


def typed_words(settings):
    """Whether a template's settings (or a booklet's pages) hold words the teacher typed."""
    pages = [settings, *(settings.get("page_list") or [])]
    return any(isinstance(p.get(k), str) and p.get(k).strip() for p in pages for k in TYPED)


def suggested_languages(settings, lang):
    """The languages a template suits, as the share dialog first suggests them: every one when it uses only
    Inkline's own word lists (they come in each language), else the language its words were typed in."""
    return [lang] if typed_words(settings) else list(LANGUAGES)


def template_bytes(s, name, description, version):
    """The template for settings s, as File → Export template writes it (bytes)."""
    return (json.dumps(template.to_json(s, name, description, version), ensure_ascii=False, indent=1) + "\n").encode(
        "utf-8")


def compact(raw):
    """The template's JSON on one line, as short as it goes (for a link)."""
    return json.dumps(json.loads(raw.decode("utf-8")), ensure_ascii=False, separators=(",", ":"))


def check_details(languages, age, author):
    """The gallery's details about a template, checked: ShareError saying what's wrong."""
    if not languages or any(c not in LANGUAGES for c in languages):
        raise ShareError("choose the languages it suits")
    if age not in AGES:
        raise ShareError("choose the ages it suits")
    if len(author) > MAX_AUTHOR:
        raise ShareError(f"the author name is longer than {MAX_AUTHOR} characters")
    what = personal_data(author)
    if what:
        raise ShareError(f"the author name seems to hold personal data ({what}): use a display name, such as Ms Jo", what)


def issue_url(raw, languages, age, author=""):
    """(the link that opens the "Share a template" form filled in, whether the template itself is in it). A template
    too long for a link is left out of it, to paste from the clipboard."""
    t = template.loads(raw, "")
    langs = [EVERY_LANGUAGE] if set(languages) == set(LANGUAGES) else [LANGUAGE_OPTIONS[c] for c in languages]
    params = {"template": FORM, "title": f"Template: {t.name}",
              "name": f"{t.name} — {t.description}" if t.description else t.name,
              "languages": ",".join(langs), "age": AGE_OPTIONS[age], "author": author.strip()}
    base = f"{ISSUE_URL}?{urllib.parse.urlencode(params, quote_via=urllib.parse.quote)}"
    whole = f"{base}&{urllib.parse.urlencode({'template_json': compact(raw)}, quote_via=urllib.parse.quote)}"
    return (whole, True) if len(whole) <= MAX_URL else (base, False)


# --- the maintainer's side: an issue made from the form, read back -------------------------------------------------
NO_RESPONSE = "_No response_"


def issue_sections(body):
    """{heading: text} of an issue made from a form: each "### Heading" and what's under it."""
    out, head = {}, None
    for line in (body or "").replace("\r\n", "\n").split("\n"):
        m = re.match(r"^###\s+(.*?)\s*$", line)
        if m:
            head = m.group(1)
            out[head] = []
        elif head is not None:
            out[head].append(line)
    return {h: "\n".join(lines).strip() for h, lines in out.items()}


def parse_issue(body):
    """What a "Share a template" issue offers: {"raw": the template's bytes or None (only attached, as a link),
    "file": the attachment's link or "", "languages": [codes], "age": key, "author": text}. ShareError when it isn't
    one of those issues, or its languages or ages can't be read."""
    sec = issue_sections(body)
    if FIELDS["languages"] not in sec or FIELDS["age"] not in sec:
        raise ShareError("it isn't a Share a template issue")
    raw = None
    text = sec.get(FIELDS["template"], "")
    m = re.search(r"```(?:json)?\s*\n(.*?)\n```", text, re.S)
    text = m.group(1) if m else ("" if text == NO_RESPONSE else text)
    if text.strip():
        raw = text.strip().encode("utf-8")
    link = re.search(r"https://github\.com/\S+?\.(?:inklinetemplate|zip)\b|https://github\.com/user-attachments/\S+",
                     sec.get(FIELDS["file"], ""))
    by_label = {v: k for k, v in LANGUAGE_OPTIONS.items()}
    picked = [x.strip() for x in sec[FIELDS["languages"]].split(",") if x.strip()]
    if EVERY_LANGUAGE in picked:
        languages = list(LANGUAGES)
    elif picked and all(x in by_label for x in picked):
        languages = [by_label[x] for x in picked]
    else:
        raise ShareError(f"its languages can't be read: {sec[FIELDS['languages']]!r}")
    ages = {v: k for k, v in AGE_OPTIONS.items()}
    if sec[FIELDS["age"]] not in ages:
        raise ShareError(f"its ages can't be read: {sec[FIELDS['age']]!r}")
    author = sec.get(FIELDS["author"], "")
    return {"raw": raw, "file": link.group(0) if link else "", "languages": languages, "age": ages[sec[FIELDS["age"]]],
            "author": "" if author == NO_RESPONSE else author}
