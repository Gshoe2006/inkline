"""Translation review: the needs-review marks, the review sheet and page, applying suggestions, Help → Help translate."""

import csv
import json
import os
import re
import shutil
import sys

import pytest

from inkengine import i18n

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "packaging"))
sys.path.insert(0, os.path.join(ROOT, "packaging", "translations"))

import apply  # noqa: E402
import review  # noqa: E402
import translation_sheet  # noqa: E402

LANGS = [c for c in i18n.LANGUAGES if c != "en"]
HELP_TRANSLATE = "Help t&ranslate Inkline…"


# --- review.json -------------------------------------------------------------------------------------------------

def test_review_file_names_only_the_eight_languages_and_is_written_like_the_translations():
    with open(review.PATH, encoding="utf-8") as f:
        text = f.read()
    raw = json.loads(text)
    assert set(raw) == {"needs_review", "reviewed"}
    for part in raw.values():
        assert set(part) <= set(LANGS)
    assert review.dumps(raw) == text   # sorted, indent 1: merges stay clean
    assert tuple(LANGS) == review.LANGS


@pytest.mark.parametrize("code", LANGS)
def test_every_mark_is_a_string_or_word_list_that_language_has(code):
    data = review.load()
    catalog = review.catalog(code)
    lists = review.list_keys(code)
    need, done = data["needs_review"][code], data["reviewed"][code]
    assert not set(need) & set(done), "marked both needing review and reviewed"
    for key in list(need) + list(done):
        if key.startswith("@"):
            assert key in lists, f"{code}: no word list {key!r} on the review sheet"
        else:
            assert key in catalog, f"{code}: {key!r} isn't in {code}.json"
    for note in need.values():
        assert note == review.NEW or re.fullmatch(r"\d+\.\d+\.\d+", note), note
    assert need, "seeded: nothing has had a native speaker's review yet"


def test_the_help_translate_string_needs_review_in_every_language():
    data = review.load()
    for code in LANGS:
        assert review.status(data, code, HELP_TRANSLATE) == review.NEW


def test_status_and_marks(tmp_path):
    path = tmp_path / "review.json"
    data = review.load(str(path))   # no file yet: nothing marked
    assert review.status(data, "fr", "Copies") == review.NEW   # unknown counts as needing review
    review.mark_needs_review(data, "fr", "Copies", "5.1.0")
    assert review.status(data, "fr", "Copies") == "5.1.0"
    review.mark_reviewed(data, "fr", "Copies", "2026-11-27")
    review.save(data, str(path))
    again = review.load(str(path))
    assert review.status(again, "fr", "Copies") is None and "Copies" not in again["needs_review"]["fr"]
    assert sorted(["unreleased", "6.1.0", "5.10.0", "5.9.0"], key=review.version_key) == \
        ["5.9.0", "5.10.0", "6.1.0", "unreleased"]


# --- the export --------------------------------------------------------------------------------------------------

@pytest.fixture
def marks(tmp_path, monkeypatch):
    """A review.json of our own: Copies checked in French, Print… written for 5.1.0, the rest unknown."""
    path = tmp_path / "review.json"
    data = review.load(str(path))
    review.mark_reviewed(data, "fr", "Copies", "2026-11-27")
    review.mark_needs_review(data, "fr", "Paper", "5.1.0")
    review.mark_reviewed(data, "fr", "@word ladder: words", "2026-11-27")
    review.save(data, str(path))
    monkeypatch.setattr(review, "PATH", str(path))
    return path


def test_the_sheet_marks_what_needs_review_and_filters_to_it(marks):
    rows = translation_sheet.sheet("fr")
    by_key = {r["key"]: r for r in rows}
    assert by_key["Copies"]["note"] is None and by_key["Paper"]["note"] == "5.1.0"
    assert by_key["@word ladder: words"]["note"] is None
    assert by_key["@cryptogram: sayings"]["note"] == review.NEW
    only = translation_sheet.sheet("fr", needs_review=True)
    keys = [r["key"] for r in only]
    assert "Copies" not in keys and "@word ladder: words" not in keys and "Paper" in keys
    assert len(only) == len(rows) - 2
    notes = [review.version_key(r["note"]) for r in only]
    assert notes == sorted(notes, reverse=True)   # newest first


def test_the_csv_has_a_needs_review_column_and_the_flag(marks, tmp_path):
    path = tmp_path / "fr.csv"
    translation_sheet.main(["translation_sheet.py", "fr", str(path), "--needs-review"])
    rows = list(csv.reader(open(path, encoding="utf-8-sig")))
    assert rows[0][3] == "Needs review" and rows[0][6] == "Key"
    assert all(r[3].startswith("yes (") for r in rows[1:])
    assert "Copies" not in {r[6] for r in rows[1:]}
    paper = next(r for r in rows if r[6] == "Paper")
    assert paper[3] == "yes (5.1.0)" and paper[1] == "Paper"
    everything = tmp_path / "all.csv"
    translation_sheet.main(["translation_sheet.py", "fr", str(everything)])
    full = list(csv.reader(open(everything, encoding="utf-8-sig")))
    assert next(r for r in full if r[6] == "Copies")[3] == ""
    assert any(r[0] == "handwriting: words" for r in full)


def _page_data(path):
    text = open(path, encoding="utf-8").read()
    blob = re.search(r'<script type="application/json" id="data">(.*?)</script>', text, re.S).group(1)
    return text, json.loads(blob)


def test_the_web_page_is_self_contained_and_filters(marks, tmp_path):
    path = tmp_path / "fr.html"
    translation_sheet.main(["translation_sheet.py", "fr", str(path), "--needs-review"])
    text, data = _page_data(path)
    assert data["languages"] == {"fr": "Français"}
    assert len(data["rows"]) == len(translation_sheet.sheet("fr", needs_review=True))
    assert all(r[4] for r in data["rows"]) and "Copies" not in {r[5] for r in data["rows"]}
    # no outside files: scripts and styles are in the page
    assert not re.search(r"<script[^>]+src=|<link[^>]+stylesheet|@import|url\(", text)
    assert 'id="q"' in text and 'id="needs"' in text and "Copy my suggestions" in text
    assert "{{" not in text


def test_the_web_page_for_every_language_and_strings_that_look_like_html(tmp_path):
    path = tmp_path / "all.html"
    translation_sheet.main(["translation_sheet.py", "all", str(path)])
    text, data = _page_data(path)
    assert list(data["languages"]) == LANGS
    assert {r[0] for r in data["rows"]} == set(LANGS)
    # "Black &amp; white …" and the like can't end the script early
    body = re.search(r'id="data">(.*?)</script>', text, re.S).group(1)
    assert "<" not in body and "&" not in body
    assert any("&amp;" in r[2] for r in data["rows"])
    with pytest.raises(SystemExit):
        translation_sheet.main(["translation_sheet.py", "all", str(tmp_path / "all.csv")])


# --- the review site (GitHub Pages) ------------------------------------------------------------------------------

def test_the_site_index_links_each_language_with_its_counts():
    page = translation_sheet.index_page({"fr": (12, 40), "de": (0, 38), "xx": (3, 3)},
                                        {"fr": "Français", "de": "Deutsch", "xx": "<b>X & Y</b>"}, commit="abcdef0123456789")
    assert '<a href="fr.html">Français <span class="en">(French)</span></a>' in page
    assert "12 of 40 need review" in page and "all 38 reviewed" in page and "3 of 3 need review" in page
    assert '<a href="all.html">' in page and "15 of 81 need review" in page   # every language: the totals
    assert page.index('href="fr.html"') < page.index('href="de.html"') < page.index('href="all.html"')
    assert "&lt;b&gt;X &amp; Y&lt;/b&gt;" in page and "<b>X" not in page   # names are escaped
    assert "abcdef012345" in page and "abcdef0123456" not in page
    assert "template=translation.yml" in page and "docs/translating.md" in page
    assert not re.search(r"<script[^>]+src=|<link[^>]+stylesheet|@import|url\(", page)   # nothing to fetch
    assert "prefers-color-scheme: dark" in page and 'name="viewport"' in page
    assert "Made from commit" not in translation_sheet.index_page({"fr": (1, 2)}, {"fr": "Français"})


def test_the_site_has_a_page_per_language_and_an_index(marks, tmp_path):
    out = tmp_path / "site"
    translation_sheet.main(["translation_sheet.py", "site", str(out)])
    assert sorted(os.listdir(out)) == sorted([f"{c}.html" for c in LANGS] + ["all.html", "index.html"])
    index = (out / "index.html").read_text(encoding="utf-8")
    for code in LANGS:
        _text, data = _page_data(out / f"{code}.html")
        assert list(data["languages"]) == [code]
        need = sum(1 for r in data["rows"] if r[4])
        assert f'href="{code}.html"' in index and f"{need} of {len(data['rows'])} need review" in index
    _text, data = _page_data(out / "all.html")
    assert list(data["languages"]) == LANGS


def _site_workflow():
    return open(os.path.join(ROOT, ".github", "workflows", "translations-site.yml"), encoding="utf-8").read()


def test_the_site_workflow_builds_and_deploys_with_pages():
    yaml = pytest.importorskip("yaml")
    text = _site_workflow()
    flow = yaml.safe_load(text)
    on = flow[True]   # YAML 1.1 reads the key `on` as true
    assert "workflow_dispatch" in on and on["push"]["branches"] == ["main"]
    paths = on["push"]["paths"]
    for p in ("inkengine/locale/**", "packaging/translations/**", "packaging/translation_sheet.py",
              "inkengine/patterns/**"):
        assert p in paths
    assert flow["permissions"]["pages"] == "write" and flow["permissions"]["id-token"] == "write"
    build, deploy = flow["jobs"]["build"], flow["jobs"]["deploy"]
    uses = [s.get("uses", "").split("@")[0] for s in build["steps"]]
    runs = "\n".join(s.get("run", "") for s in build["steps"])
    assert uses.index("actions/checkout") < uses.index("actions/setup-python") < uses.index("actions/configure-pages") \
        < uses.index("actions/upload-pages-artifact")
    assert "PySide6-Essentials==6.12.0" in runs and "numpy" in runs
    assert "sh packaging/apt_install.sh" in runs   # apt with tries, and without the apt source that fails at times
    site = re.search(r"translation_sheet\.py site (\S+)", runs).group(1)
    upload = [s for s in build["steps"] if s.get("uses", "").startswith("actions/upload-pages-artifact")][0]
    assert upload["with"]["path"] == site
    assert deploy["needs"] == "build" and deploy["environment"]["name"] == "github-pages"
    assert "steps.deployment.outputs.page_url" in deploy["environment"]["url"]
    step = deploy["steps"][-1]
    assert step["uses"].startswith("actions/deploy-pages@") and step["id"] == "deployment"


def test_the_guide_and_issue_form_point_reviewers_to_the_site():
    guide = open(os.path.join(ROOT, "docs", "translating.md"), encoding="utf-8").read()
    form = open(os.path.join(ROOT, ".github", "ISSUE_TEMPLATE", "translation.yml"), encoding="utf-8").read()
    assert translation_sheet.SITE_URL == "https://gshoe2006.github.io/inkline/"
    assert translation_sheet.SITE_URL in guide and translation_sheet.SITE_URL in form
    assert "GitHub Actions" in guide and "Settings → Pages" in guide   # what the owner does once
    assert "python3" not in form   # reviewers aren't asked to run anything
    assert guide.index(translation_sheet.SITE_URL) < guide.index("python3 packaging/translation_sheet.py")


# --- apply.py ----------------------------------------------------------------------------------------------------

@pytest.fixture
def copy(tmp_path):
    """The French and German files and an empty review.json, to change without touching the real ones."""
    locale = tmp_path / "locale"
    locale.mkdir()
    for code in ("fr", "de"):
        shutil.copy(os.path.join(review.LOCALE, f"{code}.json"), locale / f"{code}.json")
    path = tmp_path / "review.json"
    data = review.load(str(path))
    review.mark_needs_review(data, "fr", "Copies", "5.1.0")
    review.mark_needs_review(data, "fr", "Paper", "5.1.0")
    review.save(data, str(path))
    return locale, path


def _changed_lines(before, after):
    a, b = before.splitlines(), after.splitlines()
    assert len(a) == len(b)
    return [(x, y) for x, y in zip(a, b) if x != y]


def test_apply_changes_one_line_and_marks_it_reviewed(copy):
    locale, path = copy
    before = (locale / "fr.json").read_text(encoding="utf-8")
    rows = apply.read_rows("key,language,new_text,current_text,comment\n"
                           "Copies,Français (French),Copies à imprimer,Exemplaires,plus clair\n"
                           "Paper,fr,,,\n")
    changes, confirmed, by_hand = apply.apply(rows, str(locale), str(path), note="issue #1")
    assert changes == {"fr": {"Copies": "Copies à imprimer"}} and confirmed == [("fr", "Paper")] and not by_hand
    after = (locale / "fr.json").read_text(encoding="utf-8")
    assert _changed_lines(before, after) == [(' "Copies": "Exemplaires",', ' "Copies": "Copies à imprimer",')]
    assert review.dumps(json.loads(after)) == after
    marks = review.load(str(path))
    assert review.status(marks, "fr", "Copies") is None and review.status(marks, "fr", "Paper") is None
    assert marks["reviewed"]["fr"]["Copies"].endswith(" issue #1")
    assert (locale / "de.json").read_text(encoding="utf-8") == open(os.path.join(review.LOCALE, "de.json"),
                                                                       encoding="utf-8").read()


@pytest.mark.parametrize("key, new", [
    ("{n} copies", "exemplaires"),                     # lost its placeholder
    ("&File", "Fichier"),                              # lost the menu letter
    ("Copies", "&Exemplaires"),                        # a menu letter where there's no menu
    ("&Copy page\tCtrl+C", "&Copier la page Ctrl+C"),  # lost the tab before the shortcut
    ("Not a string Inkline has", "Rien"),
    ("Copies", "  Exemplaires"),
])
def test_apply_refuses_a_bad_row_and_writes_nothing(copy, key, new):
    locale, path = copy
    if key == "{n} copies" and key not in review.catalog("fr"):
        key = next(k for k in review.catalog("fr") if "{n}" in k)
    before = (locale / "fr.json").read_text(encoding="utf-8")
    review_before = path.read_text(encoding="utf-8")
    good = ("fr", "Paper", "Papier à dessin", "")
    with pytest.raises(apply.Problem):
        apply.apply([good, ("fr", key, new, "")], str(locale), str(path))
    assert (locale / "fr.json").read_text(encoding="utf-8") == before
    assert path.read_text(encoding="utf-8") == review_before


def test_apply_reads_a_filled_in_review_sheet(copy, tmp_path, monkeypatch):
    locale, path = copy
    monkeypatch.setattr(review, "PATH", str(path))
    sheet = tmp_path / "fr.csv"
    translation_sheet.main(["translation_sheet.py", "fr", str(sheet)])
    rows = list(csv.reader(open(sheet, encoding="utf-8-sig")))
    for r in rows:
        if r[6] == "Copies":
            r[4] = "Copies à imprimer"
        elif r[6] == "@crossword: Animals" and not any(x[4] for x in rows if x[6] == r[6]):
            r[4] = r[2] + " (mieux)"
    with open(sheet, "w", encoding="utf-8-sig", newline="") as f:
        csv.writer(f).writerows(rows)
    text = sheet.read_text(encoding="utf-8-sig")
    only_filled = apply.read_rows(text)
    assert {k for _c, k, _n, _cur in only_filled} == {"Copies", "@crossword: Animals"}
    every = apply.read_rows(text, all_checked=True)
    assert len(every) == len(rows) - 1
    changes, confirmed, by_hand = apply.apply(every, str(locale), str(path))
    assert changes == {"fr": {"Copies": "Copies à imprimer"}}
    assert [k for _c, k, *_ in by_hand] == ["@crossword: Animals"]   # word lists are edited by hand
    marks = review.load(str(path))
    assert review.status(marks, "fr", "Paper") is None                     # read and fine
    assert review.status(marks, "fr", "@crossword: Animals") is not None   # still to edit
    assert review.status(marks, "fr", "@crossword: Food") is None


def test_apply_command_line(copy, tmp_path, monkeypatch, capsys):
    locale, path = copy
    monkeypatch.setattr(review, "LOCALE", str(locale))
    monkeypatch.setattr(review, "PATH", str(path))
    csv_path = tmp_path / "s.csv"
    csv_path.write_text("key,language,new_text\nCopies,fr,Copies à imprimer\n", encoding="utf-8")
    before = (locale / "fr.json").read_text(encoding="utf-8")
    apply.main(["apply.py", str(csv_path), "--dry-run"])
    assert "would change fr: 'Copies'" in capsys.readouterr().out
    assert (locale / "fr.json").read_text(encoding="utf-8") == before
    apply.main(["apply.py", str(csv_path), "--note", "issue #2"])
    assert json.loads((locale / "fr.json").read_text(encoding="utf-8"))["Copies"] == "Copies à imprimer"
    assert review.load(str(path))["reviewed"]["fr"]["Copies"].endswith("issue #2")
    bad = tmp_path / "bad.csv"
    bad.write_text("key,language,new_text\nCopies,Klingon,Copies\n", encoding="utf-8")
    with pytest.raises(SystemExit):
        apply.main(["apply.py", str(bad)])


def test_language_names():
    assert apply.language("fr") == apply.language("Français") == apply.language("Français (French)") == "fr"
    assert apply.language("German") == apply.language("Deutsch (German)") == "de"
    assert apply.language("Português (Brazilian Portuguese)") == "pt" and apply.language("en") is None


# --- Help → Help translate Inkline… ------------------------------------------------------------------------------

def test_help_translate_has_a_different_menu_letter_in_every_language():
    help_menu = ["&What's new", "T&our of the window", "Check for &updates…", "Check for updates au&tomatically",
                 HELP_TRANSLATE, "&About Inkline"]
    for code in ["en"] + LANGS:
        cat = i18n.catalog(code)
        letters = [re.search(r"&(\w)", cat.get(s, s)).group(1).lower() for s in help_menu]
        assert len(set(letters)) == len(letters), (code, letters)


def _help_translate(tmp_path, monkeypatch, lang="en", answer="open"):
    """Help → Help translate Inkline… in a window: (what the box said, the URLs opened)."""
    from PySide6.QtWidgets import QApplication, QMessageBox
    monkeypatch.setenv("INKLINE_CONFIG_DIR", str(tmp_path))
    QApplication.instance() or QApplication([])
    from inkapp import window
    opened, said = [], []

    class Desktop:
        @staticmethod
        def openUrl(url):
            opened.append(url.toString())
            return True

    class Box(QMessageBox):
        def exec(self):   # answer at once: the default button (open), or Cancel
            said.append((self.windowTitle(), self.text(), self.informativeText()))
            (self.defaultButton() if answer == "open" else self.button(QMessageBox.StandardButton.Cancel)).click()
            return 0

    monkeypatch.setattr(window, "QDesktopServices", Desktop)
    monkeypatch.setattr(window, "QMessageBox", Box)
    i18n.set_language(lang)
    w = window.Window("5.0.0", remember=False)
    try:
        help_menu = w._top_menus[-1]
        texts = [a.text() for a in help_menu.actions()]
        name = i18n.tr(HELP_TRANSLATE)
        # last of its group, before Report a problem…, Suggest a feature… and About
        assert name in texts and texts[texts.index(name) + 1] == "" and texts.index(name) == texts.index(i18n.tr("&About Inkline")) - 4
        w.act_translate.trigger()
    finally:
        w.close()
        w.deleteLater()
        i18n.set_language("en")
    return said, opened


def test_help_translate_names_the_languages_to_check_and_opens_the_review_site(tmp_path, monkeypatch):
    from inkapp import window
    assert window.TRANSLATE_URL == translation_sheet.SITE_URL
    said, opened = _help_translate(tmp_path, monkeypatch)
    (title, text, more), = said
    assert title == "Help translate Inkline"
    for code in LANGS:
        assert i18n.LANGUAGES[code] in text   # each in its own name: anyone finds theirs
    assert "Nothing is sent from Inkline itself" in more
    assert opened == [translation_sheet.SITE_URL]   # in English: the list of languages


def test_help_translate_opens_the_page_for_inklines_language(tmp_path, monkeypatch):
    said, opened = _help_translate(tmp_path, monkeypatch, lang="de")
    assert said[0][0] == i18n.catalog("de")["Help translate Inkline"] and "Deutsch" in said[0][1]
    assert opened == [translation_sheet.SITE_URL + "de.html"]


def test_help_translate_can_be_cancelled(tmp_path, monkeypatch):
    said, opened = _help_translate(tmp_path, monkeypatch, answer="cancel")
    assert said and opened == []


def test_help_translate_leaves_out_languages_that_are_checked(tmp_path, monkeypatch):
    monkeypatch.setattr(i18n, "CHECKED", ("fr",))
    assert "fr" not in i18n.needs_review() and "de" in i18n.needs_review()
    said, _opened = _help_translate(tmp_path, monkeypatch)
    assert "Français" not in said[0][1] and "Deutsch" in said[0][1]
    monkeypatch.setattr(i18n, "CHECKED", tuple(LANGS))
    said, opened = _help_translate(tmp_path, monkeypatch)
    assert said[0][1] == "Every translation has been checked by a native speaker."
    assert opened == [translation_sheet.SITE_URL]


def test_the_languages_said_to_be_checked_are_the_ones_review_json_says():
    """i18n.CHECKED (what Help → Help translate Inkline leaves out) follows review.json: a language is checked when
    none of its strings, word lists or guide pages still needs review. Add it there when this fails."""
    data = review.load()
    done = [c for c in LANGS if not any(review.status(data, c, k) is not None for k in review.all_keys(c))]
    assert sorted(i18n.CHECKED) == sorted(done)


def test_the_issue_form_and_guide_are_linked():
    form = open(os.path.join(ROOT, ".github", "ISSUE_TEMPLATE", "translation.yml"), encoding="utf-8").read()
    assert "name: Suggest a better translation" in form
    for name in ("Español", "Français", "Português", "Deutsch", "Italiano", "Nederlands"):
        assert f"- {name} (" in form
        assert apply.language(re.search(rf"- ({name} \([^)]*\))", form).group(1)) is not None
    assert "type: dropdown" in form and form.count("type: textarea") >= 4
    readme = open(os.path.join(ROOT, "README.md"), encoding="utf-8").read()
    assert "docs/translating.md" in readme


# --- the review page: guide pages in a big box, progress, filters, Send my changes --------------------------------

NASTY = "<script>window.pwned = 1</script> & <img src=x onerror=\"window.pwned = 2\">   </script>"


def _crafted_rows(code, needs_review=False):
    """A short string, a checked one, a menu item, a word list and a guide page whose text tries to be HTML."""
    page_en = ("# Printing\n\nPrint with **File → Print…** or see [Posters](posters.md).\n\n## Paper\n\n"
               "- A4 or Letter\n- " + NASTY + "\n")
    page_fr = "# Impression\n\nImprime avec **Fichier → Imprimer…**.\n\n## Papier\n\n- A4 ou Letter\n"
    return [
        {"where": "window", "english": "Copies", "text": "Exemplaires", "note": "5.1.0", "key": "Copies"},
        {"where": "window", "english": "Paper", "text": "Papier", "note": None, "key": "Paper"},
        {"where": "window", "english": "&File", "text": "&Fichier", "note": "5.1.0", "key": "&File"},
        {"where": "page", "english": "{n} copies", "text": "{n} exemplaires", "note": "5.1.0", "key": "{n} copies"},
        {"where": "word ladder: words", "english": "", "text": "chat chut", "note": "unreleased",
         "key": "@word ladder: words"},
        {"where": "window", "english": NASTY, "text": NASTY, "note": "5.1.0", "key": NASTY},
        {"where": "help: printing", "english": page_en, "text": page_fr, "note": "unreleased",
         "key": "@help: printing"},
    ]


@pytest.fixture
def crafted_page(tmp_path, monkeypatch):
    monkeypatch.setattr(translation_sheet, "sheet", _crafted_rows)
    path = tmp_path / "fr.html"
    translation_sheet.write_html(["fr"], str(path), site=True)
    return path


def test_the_page_carries_what_send_needs_and_escapes_everything(crafted_page):
    text, data = _page_data(crafted_page)
    assert data["issue"] == translation_sheet.ISSUE_URL and data["form_names"] == {"fr": "Français (French)"}
    form = open(os.path.join(ROOT, ".github", "ISSUE_TEMPLATE", "translation.yml"), encoding="utf-8").read()
    assert "- Français (French)" in form   # the dropdown's option, so the link can choose it
    assert "id: rows" in form and "id: language" in form   # the fields the link fills in
    body = re.search(r'id="data">(.*?)</script>', text, re.S).group(1)
    assert "<" not in body and ">" not in body and "&" not in body
    assert "window.pwned" not in text.split('id="data">')[0]   # only in the data, never as markup
    assert '<a href="index.html">' in text   # a site page links back to the list of languages
    # the controls: search, language, where (with the guide's pages), needs review, mine; progress; send
    for part in ('id="q"', 'id="lang"', 'id="where"', 'value="help"', 'id="needs"', 'id="mine"', 'id="progress"',
                 'id="send"', 'id="send-dialog"', 'id="out"', 'id="open"', "Send my changes", "Fine as it is",
                 "Copy my suggestions"):
        assert part in text, part
    # nothing put in as HTML from the data: text only
    script = text.split('id="data">')[1]
    assert "innerHTML" not in script and "insertAdjacentHTML" not in script and "document.write" not in script
    assert not re.search(r"<script[^>]+src=|<link[^>]+stylesheet|@import|url\(", text)


def test_a_page_written_alone_has_no_link_back_and_its_title_is_escaped(tmp_path, monkeypatch):
    monkeypatch.setattr(translation_sheet, "sheet", _crafted_rows)
    monkeypatch.setitem(i18n.LANGUAGES, "fr", "<b>Fr</b>")
    path = tmp_path / "fr.html"
    translation_sheet.write_html(["fr"], str(path))
    text = path.read_text(encoding="utf-8")
    assert "index.html" not in text and "{{" not in text
    assert "<title>Inkline in &lt;b&gt;Fr&lt;/b&gt;</title>" in text


def test_the_index_says_how_to_send():
    page = translation_sheet.index_page({"fr": (1, 2)}, {"fr": "Français"})
    assert "Send my changes" in page and "Fine as it is" in page and "Copy my suggestions" not in page


def _node_with_playwright():
    import shutil
    import subprocess
    node = shutil.which("node")
    if not node:
        return None, None
    env = dict(os.environ)
    try:
        root = subprocess.run(["npm", "root", "-g"], capture_output=True, text=True, timeout=30).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        root = ""
    env["NODE_PATH"] = os.pathsep.join(x for x in (env.get("NODE_PATH", ""), root) if x)
    ok = subprocess.run([node, "-e", "require('playwright')"], env=env, capture_output=True, timeout=60)
    return (node, env) if ok.returncode == 0 else (None, None)


BROWSER_TEST = r"""
const { chromium } = require('playwright');
(async () => {
  const out = {};
  const browser = await chromium.launch();
  try {
    const page = await (await browser.newContext({ viewport: { width: 1300, height: 900 } })).newPage();
    const errors = [];
    page.on('pageerror', e => errors.push(e.message));
    page.on('dialog', d => d.accept());
    await page.goto(process.argv[2]);
    const rows = () => page.locator('#rows > tr').count();
    out.all = await rows();
    out.longRows = await page.locator('#rows > tr.long').count();
    out.renderedHeading = await page.locator('tr.long .md h4').first().textContent();
    out.renderedBold = await page.locator('tr.long .md strong').first().textContent();
    out.nastyShown = (await page.locator('tr.long .md').first().textContent()).includes('<script>window.pwned');
    out.pageBox = await page.locator('tr.long textarea').first().inputValue();
    out.progress = await page.locator('#progress').textContent();
    await page.check('#needs'); out.needs = await rows(); await page.uncheck('#needs');
    await page.selectOption('#where', 'help'); out.help = await rows();
    await page.selectOption('#where', 'lists'); out.lists = await rows();
    await page.selectOption('#where', ''); await page.fill('#q', 'exemplaires'); out.search = await rows();
    await page.fill('#q', '');
    out.sendDisabled = await page.locator('#send').isDisabled();
    // a short string changed, one ticked fine, one changed so it loses its placeholder
    const row = key => page.locator('#rows > tr').filter({ has: page.locator('td.en', { hasText: key }) }).first();
    await row('Copies').locator('textarea').fill('Copies à imprimer');
    await row('Copies').locator('input[type=text]').fill('plus clair');
    await row('&File').locator('.fine input').check();
    await row('{n} copies').locator('textarea').fill('exemplaires');
    out.warning = await row('{n} copies').locator('.warn').textContent();
    out.quietWarnings = await page.locator('.warn:visible').count();
    await row('{n} copies').locator('.undo').click();
    out.undone = await row('{n} copies').locator('textarea').inputValue();
    // the guide page: changed in its big box, expanded
    const box = page.locator('tr.long textarea').first();
    await box.fill('# Impression\n\nPlus de titre.\n');
    out.pageWarning = await page.locator('tr.long .warn').textContent();
    await box.fill(out.pageBox + '\nUne ligne de plus, "entre guillemets", avec une virgule.\n');
    await page.locator('tr.long button', { hasText: 'Expand' }).click();
    out.expanded = await page.locator('tr.long').first().getAttribute('class');
    out.tray = await page.locator('#tray-text').textContent();
    out.progressAfter = await page.locator('#progress').textContent();
    await page.check('#mine'); out.mine = await rows(); await page.uncheck('#mine');
    await page.click('#send');
    out.dialogOpen = await page.locator('#send-dialog').evaluate(d => d.open);
    out.issueText = await page.inputValue('#out');
    out.openLabel = await page.locator('#open').textContent();
    out.openHref = await page.locator('#open').getAttribute('href');
    await page.click('#close');
    // kept in the browser: still there after a reload
    await page.reload();
    out.keptTray = await page.locator('#tray-text').textContent();
    // too long for a link: copied instead, and the link opens the form without the rows
    await page.locator('tr.long textarea').first().fill('# Impression\n\n' + 'Très long. '.repeat(900));
    await page.click('#send');
    out.longLabel = await page.locator('#open').textContent();
    out.longHref = await page.locator('#open').getAttribute('href');
    out.longNote = await page.locator('#send-note').textContent();
    await page.locator('#open').evaluate(a => a.addEventListener('click', e => e.preventDefault()));
    await page.click('#open');
    await page.click('#sent');
    out.cleared = await page.locator('#tray-text').textContent();
    out.pwned = await page.evaluate(() => window.pwned === undefined ? null : window.pwned);
    out.errors = errors;
  } finally {
    await browser.close();
  }
  console.log(JSON.stringify(out));
})().catch(e => { console.error(e); process.exit(1); });
"""


def test_the_page_works_in_a_browser(crafted_page, tmp_path):
    """In headless Chromium: the filters, editing a string and a guide page, the tick, the warning, progress, and the
    issue Send my changes makes (in the link, or copied when too long), with no script run from the data."""
    import subprocess
    from urllib.parse import parse_qs, urlparse
    node, env = _node_with_playwright()
    if node is None:
        pytest.skip("needs node with playwright (and its Chromium)")
    script = tmp_path / "check.js"
    script.write_text(BROWSER_TEST, encoding="utf-8")
    # Served over HTTP, as the review site is: on a file:// page, Chromium sometimes reloads into an empty
    # localStorage under load (the edits are still there on the next reload), which isn't the page's doing.
    import functools
    import http.server
    import threading

    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *args):
            pass
    server = http.server.ThreadingHTTPServer(
        ("127.0.0.1", 0), functools.partial(Quiet, directory=str(crafted_page.parent)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        url = f"http://127.0.0.1:{server.server_address[1]}/{crafted_page.name}"
        run = subprocess.run([node, str(script), url], env=env, capture_output=True, text=True, timeout=180)
    finally:
        server.shutdown()
        server.server_close()
    if run.returncode and "Executable doesn't exist" in run.stderr:
        pytest.skip("playwright's Chromium isn't installed")
    assert run.returncode == 0, run.stderr
    out = json.loads(run.stdout.strip().splitlines()[-1])
    assert out["errors"] == [] and out["pwned"] is None
    assert out["all"] == 7 and out["longRows"] == 1
    assert out["needs"] == 6 and out["help"] == 1 and out["lists"] == 1 and out["search"] == 2
    # the English of the guide page reads as a page; the HTML in it is shown as text
    assert out["renderedHeading"] == "Paper" and out["renderedBold"] == "File → Print…" and out["nastyShown"]
    assert out["pageBox"].startswith("# Impression")   # the box starts with the translation as it is
    assert out["progress"].strip() == "Français1 of 7 reviewed"   # Paper is checked; nothing done here yet
    assert out["sendDisabled"]
    assert out["quietWarnings"] == 1   # only the row with the problem says anything
    assert "{n}" in out["warning"] and out["undone"] == "{n} exemplaires"
    assert "headings" in out["pageWarning"]
    assert "expanded" in out["expanded"]
    assert out["tray"].startswith("2 changes, 1 marked fine") and "3 by you" in out["progressAfter"]
    assert out["mine"] == 3 and out["dialogOpen"]
    # the issue: one line per row changed or ticked, read back as apply.py reads it
    rows = apply.read_rows(out["issueText"])
    by_key = {key: (code, new, cur) for code, key, new, cur in rows}
    assert set(by_key) == {"Copies", "&File", "@help: printing"}
    assert by_key["Copies"] == ("fr", "Copies à imprimer", "Exemplaires")
    assert by_key["&File"] == ("fr", "", "&Fichier")   # fine as it is
    assert by_key["@help: printing"][1].endswith('Une ligne de plus, "entre guillemets", avec une virgule.\n')
    assert "plus clair" in out["issueText"]
    assert out["openLabel"] == "Open GitHub with this filled in"
    query = parse_qs(urlparse(out["openHref"]).query)
    assert out["openHref"].startswith(translation_sheet.ISSUE_URL) and len(out["openHref"]) <= 8000
    assert query["template"] == ["translation.yml"] and query["language"] == ["Français (French)"]
    assert query["rows"] == [out["issueText"]] and query["title"][0].startswith("Translation: Français")
    assert out["keptTray"] == out["tray"]
    assert out["longLabel"] == "Copy and open GitHub" and "rows=" not in out["longHref"]
    assert "too long" in out["longNote"]
    assert out["cleared"].startswith("Nothing to send yet")


FILE_TEST = r"""
const { chromium } = require('playwright');
(async () => {
  const out = {};
  const browser = await chromium.launch();
  try {
    const page = await (await browser.newContext()).newPage();
    const errors = [];
    page.on('pageerror', e => errors.push(e.message));
    // a suggestion kept from an earlier visit, there before the page's script reads it
    await page.addInitScript(() => {
      if (!sessionStorage.getItem('seeded')) {
        sessionStorage.setItem('seeded', '1');
        localStorage.setItem('inkline-translation-suggestions',
                             JSON.stringify({'fr\u0001Copies\u0001Exemplaires': {text: 'Copies à imprimer'}}));
      }
    });
    await page.goto('file://' + process.argv[2]);
    out.tray = await page.locator('#tray-text').textContent();
    out.copies = await page.locator('#rows > tr').filter({ has: page.locator('td.en', { hasText: /^Copies$/ }) })
      .locator('textarea').inputValue();
    await page.locator('#rows > tr').filter({ has: page.locator('td.en', { hasText: '&File' }) })
      .locator('.fine input').check();
    out.stored = await page.evaluate(() => JSON.parse(localStorage.getItem('inkline-translation-suggestions')));
    out.errors = errors;
  } finally {
    await browser.close();
  }
  console.log(JSON.stringify(out));
})().catch(e => { console.error(e); process.exit(1); });
"""


def test_the_page_opened_from_a_file_keeps_its_changes_in_the_browser(crafted_page, tmp_path):
    """Opened from disk (file://), as a saved page is used offline: what was kept from an earlier visit comes back, and
    a change made now is written to localStorage at once. Read in the page itself, without a reload: on file:// pages,
    Chromium under load at times reloads into an empty localStorage (the browser test above is served over HTTP)."""
    import subprocess
    node, env = _node_with_playwright()
    if node is None:
        pytest.skip("needs node with playwright (and its Chromium)")
    script = tmp_path / "file_check.js"
    script.write_text(FILE_TEST, encoding="utf-8")
    run = subprocess.run([node, str(script), str(crafted_page)], env=env, capture_output=True, text=True, timeout=180)
    if run.returncode and "Executable doesn't exist" in run.stderr:
        pytest.skip("playwright's Chromium isn't installed")
    assert run.returncode == 0, run.stderr
    out = json.loads(run.stdout.strip().splitlines()[-1])
    assert out["errors"] == []
    assert out["tray"].startswith("1 change — not sent yet") and out["copies"] == "Copies à imprimer"
    assert out["stored"] == {"fr\u0001Copies\u0001Exemplaires": {"text": "Copies à imprimer"},
                             "fr\u0001&File\u0001&Fichier": {"fine": True}}


# --- apply.py: the guide's pages ----------------------------------------------------------------------------------

@pytest.fixture
def guide_copy(copy, tmp_path):
    help_dir = tmp_path / "help"
    for code in ("en", "fr"):
        shutil.copytree(os.path.join(apply.HELP, code), help_dir / code)
    return copy[0], copy[1], help_dir


def test_apply_writes_a_guide_page_and_shows_the_diff(guide_copy, capsys):
    locale, path, help_dir = guide_copy
    before = (help_dir / "fr" / "printing.md").read_text(encoding="utf-8")
    new = before.replace("\n", "\r\n") + "Une ligne de plus.   \r\n\r\n"   # as a browser and an issue may send it
    rows = [("fr", "@help: printing", new, ""), ("fr", "@help: photos", "", "")]
    changes, confirmed, by_hand = apply.apply(rows, str(locale), str(path), help_dir=str(help_dir), dry_run=True)
    assert (help_dir / "fr" / "printing.md").read_text(encoding="utf-8") == before   # a dry run writes nothing
    shown = capsys.readouterr().out
    assert "+++ b/inkapp/help/fr/printing.md" in shown and "\n+Une ligne de plus.\n" in shown
    changes, confirmed, by_hand = apply.apply(rows, str(locale), str(path), help_dir=str(help_dir), note="issue #3")
    assert list(changes) == ["fr"] and list(changes["fr"]) == ["@help: printing"] and not by_hand
    assert confirmed == [("fr", "@help: photos")]
    assert (help_dir / "fr" / "printing.md").read_text(encoding="utf-8") == before + "Une ligne de plus.\n"
    assert "@help: printing" not in json.loads((locale / "fr.json").read_text(encoding="utf-8"))
    marks = review.load(str(path))
    assert marks["reviewed"]["fr"]["@help: printing"].endswith("issue #3")
    assert review.status(marks, "fr", "@help: photos") is None


@pytest.mark.parametrize("change, why", [
    (lambda t: t.replace("](", "](x", 1), "links"),
    (lambda t: t.replace("\n## ", "\n### ", 1), "headings"),
    (lambda t: t + "\n**Un bouton inventé**\n", "bold"),
    (lambda t: t.split("\n", 1)[1], "title"),
])
def test_apply_refuses_a_guide_page_that_lost_its_shape(guide_copy, change, why):
    locale, path, help_dir = guide_copy
    before = (help_dir / "fr" / "printing.md").read_text(encoding="utf-8")
    with pytest.raises(apply.Problem) as e:
        apply.apply([("fr", "@help: printing", change(before), ""), ("fr", "Paper", "Papier à dessin", "")],
                    str(locale), str(path), help_dir=str(help_dir))
    assert why in str(e.value) and "printing" in str(e.value)
    assert (help_dir / "fr" / "printing.md").read_text(encoding="utf-8") == before
    assert "Papier à dessin" not in (locale / "fr.json").read_text(encoding="utf-8")


def test_apply_refuses_a_page_the_guide_hasnt(guide_copy):
    locale, path, help_dir = guide_copy
    with pytest.raises(apply.Problem, match="isn't a page"):
        apply.apply([("fr", "@help: ../../etc", "# x\n", "")], str(locale), str(path), help_dir=str(help_dir))


def test_every_guide_page_as_it_is_passes_the_checks():
    for code in LANGS:
        for name in os.listdir(os.path.join(apply.HELP, code)):
            if not name.endswith(".md"):   # (the img folder of the guide's pictures)
                continue
            page = name[:-3]
            text = apply.read_page(code, page)
            assert apply.page_problem(code, page, text) is None, (code, page)
            assert apply.page_text(text) == text, (code, page)   # kept as apply.py writes them


def test_apply_reads_the_csv_out_of_an_issue():
    issue = ("### Language\n\nFrançais (French)\n\n### Where it appears\n\n_No response_\n\n"
             "### Several suggestions (optional)\n\n```csv\nkey,language,new_text,current_text,comment\r\n"
             'Copies,fr,Copies à imprimer,Exemplaires,\r\n"@help: printing",fr,"# Impression\n\n'
             'Texte, avec ""guillemets"".\n",,\n```\n')
    rows = apply.read_rows(issue)
    assert rows[0] == ("fr", "Copies", "Copies à imprimer", "Exemplaires")
    assert rows[1] == ("fr", "@help: printing", '# Impression\n\nTexte, avec "guillemets".\n', "")
    with pytest.raises(apply.Problem):
        apply.read_rows("### Language\n\nFrançais\n\nNo rows here.\n")
