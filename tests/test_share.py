"""File → Share in the gallery…: a template checked as the gallery takes it, then GitHub's form opened filled in
(inkapp/share.py), and the maintainer's side reading the issue back (packaging/gallery.py add --issue)."""

import json
import os
import sys
import urllib.parse

import pytest
from PySide6.QtCore import QUrl
from PySide6.QtGui import QDesktopServices, QGuiApplication
from PySide6.QtWidgets import QDialog

from inkapp import share, template
from inkengine.i18n import LANGUAGES
from inkengine.page import Settings
from conftest import settle

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "packaging"))


def _raw(name="Mazes", description="", **settings):
    return share.template_bytes(Settings(**settings), name, description, "8.0.0")


def _long():
    """A template too long for a link: clues typed in Japanese take nine characters each in one."""
    return _raw("Long", gen="crossword", cross_words="\n".join(f"ねこ{i}: いぬとねこ" for i in range(150))[:2000])


def _form(url):
    """The fields a link fills in, as GitHub reads them."""
    return dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(url).query))


def _issue(fields):
    """An issue body as GitHub writes one from the form: a heading for each field, "_No response_" when empty."""
    out = []
    for key, label in share.FIELDS.items():
        v = fields.get(key, "")
        if key == "template" and v:
            v = f"```json\n{v}\n```"
        out.append(f"### {label}\n\n{v or share.NO_RESPONSE}")
    return "\n\n".join(out)


def test_the_link_fills_in_every_field_of_the_form():
    raw = _raw("Spelling", "A week of words", gen="words")
    url, whole = share.issue_url(raw, ["en"], "7-9", "Ms Jo")
    assert whole and url.startswith(share.ISSUE_URL + "?") and len(url) <= share.MAX_URL
    f = _form(url)
    assert f["template"] == share.FORM and f["title"] == "Template: Spelling"
    assert f["name"] == "Spelling — A week of words"
    assert (f["languages"], f["age"], f["author"]) == ("English", "Ages 7–9", "Ms Jo")
    assert json.loads(f["template_json"]) == json.loads(raw)
    _url, _whole = share.issue_url(raw, list(LANGUAGES), "any")
    assert _form(_url)["languages"] == share.EVERY_LANGUAGE


def test_a_template_too_long_for_a_link_is_left_out_of_it():
    raw = _long()
    url, whole = share.issue_url(raw, ["en"], "any")
    assert not whole and "template_json" not in _form(url) and len(url) < share.MAX_URL


def test_the_form_options_are_the_forms_own():
    text = open(os.path.join(ROOT, ".github", "ISSUE_TEMPLATE", share.FORM), encoding="utf-8").read()
    for label in [share.EVERY_LANGUAGE, *share.LANGUAGE_OPTIONS.values(), *share.AGE_OPTIONS.values(),
                  *share.FIELDS.values()]:
        assert label in text, label
    assert set(share.LANGUAGE_OPTIONS) == set(LANGUAGES)


def test_an_issue_reads_back_as_it_was_shared():
    raw = _raw("Clocks", gen="clock")
    url, _whole = share.issue_url(raw, ["fr", "de"], "4-6", "Mme Jo")
    f = _form(url)
    got = share.parse_issue(_issue({"template": f["template_json"], "name": f["name"], "languages": f["languages"],
                                    "age": f["age"], "author": f["author"]}))
    assert json.loads(got["raw"]) == json.loads(raw)
    assert (got["languages"], got["age"], got["author"], got["file"]) == (["fr", "de"], "4-6", "Mme Jo", "")
    assert share.check(got["raw"]).name == "Clocks"
    got = share.parse_issue(_issue({"file": "[t.zip](https://github.com/user-attachments/files/1/t.zip)",
                                    "languages": "Every language", "age": "Any age"}))
    assert got["raw"] is None and got["file"].startswith("https://github.com/user-attachments/")
    assert got["languages"] == list(LANGUAGES) and got["author"] == ""
    with pytest.raises(share.ShareError, match="isn't a Share a template issue"):
        share.parse_issue("Just a bug report")
    with pytest.raises(share.ShareError, match="languages can't be read"):
        share.parse_issue(_issue({"languages": "Klingon", "age": "Any age"}))


def test_personal_data_is_found_and_named():
    for text, what in [("write to jo@school.org", "an email address"), ("see www.example.com", "a web address"),
                       ("call 07700 900123", "a phone number"), ("follow @msjo", "an @handle")]:
        assert share.personal_data(text) == what, text
        with pytest.raises(share.ShareError) as e:
            share.check(_raw("Mazes", text, gen="maze"))
        assert e.value.what == what
    assert share.personal_data("Year 2, 10 + 20 = 30, week 3") == ""
    with pytest.raises(share.ShareError) as e:
        share.check_details(["en"], "any", "jo@school.org")
    assert e.value.what == "an email address"
    with pytest.raises(share.ShareError, match="ages"):
        share.check_details(["en"], "teens", "")


def test_typed_words_suggest_their_own_language_and_inklines_lists_every_one():
    assert share.suggested_languages(template.settings_of(Settings(gen="maze")), "de") == list(LANGUAGES)
    s = Settings(gen="words", ws_theme="custom", ws_words="Hund, Katze")
    assert share.suggested_languages(template.settings_of(s), "de") == ["de"]


@pytest.fixture
def win(tmp_path, monkeypatch):
    monkeypatch.setenv("INKLINE_CONFIG_DIR", str(tmp_path / "config"))
    from inkapp.window import Window
    w = Window("8.0.0", remember=True)
    w.show()
    settle(w)
    w.msgs = []
    w.status.connect(w.msgs.append)
    yield w
    w.history.setClean()
    w.close()


def test_the_share_dialog_waits_for_a_name_and_both_promises_and_says_whats_wrong(win):
    from inkapp.template_dialog import ShareDialog
    d = ShareDialog(win, Settings(gen="maze"), "")
    assert not d.ok.isEnabled() and d.problem.isHidden()
    d.name.setText("Mazes")
    assert not d.ok.isEnabled()
    d.clean.setChecked(True)
    d.mine.setChecked(True)
    assert d.ok.isEnabled() and d.language.value() == "all" and d.age.value() == "any"
    d.description.setText("by jo@school.org")
    assert not d.ok.isEnabled() and not d.problem.isHidden() and "an email address" in d.problem.text()
    d.description.setText("")
    d.author.setText("@msjo")
    assert not d.ok.isEnabled() and "an @handle" in d.problem.text()
    d.author.setText(" Ms Jo ")
    assert d.ok.isEnabled() and d.problem.isHidden()
    raw, languages, age, author = d.values()
    assert share.check(raw).name == "Mazes" and languages == list(LANGUAGES) and (age, author) == ("any", "Ms Jo")
    assert d.author.maxLength() == share.MAX_AUTHOR and d.name.maxLength() == template.MAX_NAME
    d.close()


class _Dialog:
    def __init__(self, values):
        self._values = values

    def exec(self):
        return QDialog.DialogCode.Accepted if self._values else QDialog.DialogCode.Rejected

    def values(self):
        return self._values


def test_share_opens_the_form_and_puts_a_long_template_on_the_clipboard(win, monkeypatch):
    opened = []
    monkeypatch.setattr(QDesktopServices, "openUrl", lambda url: opened.append(url) or True)
    raw = _raw("Mazes", gen="maze")
    monkeypatch.setattr(win, "_share_dialog", lambda s, name: _Dialog((raw, ["en"], "7-9", "Ms Jo")))
    assert win.share_template()
    assert len(opened) == 1 and isinstance(opened[0], QUrl)
    f = _form(opened[0].toString(QUrl.ComponentFormattingOption.FullyEncoded))
    assert json.loads(f["template_json"]) == json.loads(raw) and f["author"] == "Ms Jo"
    assert "Read it, then press Submit" in win.msgs[-1]

    long = _long()
    monkeypatch.setattr(win, "_share_dialog", lambda s, name: _Dialog((long, ["en"], "any", "")))
    assert win.share_template()
    assert QGuiApplication.clipboard().text() == share.compact(long)
    assert "on the clipboard" in win.msgs[-1]

    monkeypatch.setattr(win, "_share_dialog", lambda s, name: _Dialog(None))
    assert not win.share_template() and len(opened) == 2

    monkeypatch.setattr(QDesktopServices, "openUrl", lambda url: False)
    monkeypatch.setattr(win, "_share_dialog", lambda s, name: _Dialog((raw, ["en"], "any", "")))
    assert not win.share_template()
    assert QGuiApplication.clipboard().text().startswith(share.ISSUE_URL) and "Couldn't open" in win.msgs[-1]
    QGuiApplication.clipboard().clear()


def test_the_file_menu_has_share_after_export(win):
    from inkengine.i18n import tr
    f = win.menuBar().actions()[0].menu()
    texts = [a.text() for a in f.actions()]
    assert texts.index(tr("S&hare in the gallery…")) == texts.index(tr("Export te&mplate…")) + 1


def test_the_maintainer_adds_a_template_from_its_issue(tmp_path):
    import gallery
    raw = _raw("Clocks", gen="clock")
    url, _whole = share.issue_url(raw, ["en"], "7-9", "Ms Jo")
    f = _form(url)
    body = _issue({"template": f["template_json"], "name": f["name"], "languages": f["languages"], "age": f["age"],
                   "author": f["author"]})
    got = gallery.from_issue(12, body, folder=str(tmp_path))
    assert got["languages"] == ["en"] and got["age"] == "7-9" and got["author"] == "Ms Jo"
    assert json.loads(open(got["path"], encoding="utf-8").read()) == json.loads(raw)
    with pytest.raises(gallery.Refused, match="personal data"):   # what add checks, before it takes any in
        gallery.check_meta({"author": "jo@school.org", "languages": ["en"], "age": "7-9", "tags": []}, "clocks")
    with pytest.raises(gallery.Refused, match="only attached"):
        gallery.from_issue(14, _issue({"file": "https://github.com/user-attachments/files/1/t.zip",
                                       "languages": "English", "age": "Any age"}), folder=str(tmp_path))
