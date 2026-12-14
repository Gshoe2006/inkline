"""Help → Report a problem… and Help → Suggest a feature…: what goes in GitHub's form, shown first, then the form opened
filled in (inkapp/report.py, inkapp/report_dialog.py, .github/ISSUE_TEMPLATE/bug-report.yml and feature-request.yml)."""

import json
import os
import sys
import threading
import urllib.parse

import re

import pytest
from PySide6.QtCore import QUrl
from PySide6.QtGui import QDesktopServices, QGuiApplication
from PySide6.QtWidgets import QDialog

from inkapp import report, share
from inkengine.i18n import tr
from inkengine.page import Settings
from conftest import settle

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PERSONAL = Settings(gen="crossword", cross_words="cat: ask jo@school.org\ndog: barks")


def _form(url):
    return dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(url).query))


def _fields(kind):
    """The form's title and its fields' ids, read from its YAML (no YAML library needed)."""
    with open(os.path.join(ROOT, ".github", "ISSUE_TEMPLATE", report.FORMS[kind]), encoding="utf-8") as f:
        text = f.read()
    title = re.search(r'^title: "(.*)"$', text, re.M).group(1)
    return {"title": title}, set(re.findall(r"^\s+id: (\w+)$", text, re.M))


@pytest.fixture(autouse=True)
def no_error():
    report.forget()
    yield
    report.forget()


def test_an_error_is_kept_from_its_end_without_the_home_folder():
    home = os.path.expanduser("~")
    report.remember("x" * (report.MAX_ERROR + 50) + f'\n  File "{home}/inkline/a.py"\nValueError: bad')
    e = report.last_error()
    assert len(e) == report.MAX_ERROR and e.endswith("ValueError: bad") and home not in e and '"~/inkline/a.py"' in e
    report.forget()
    assert report.last_error() == ""


def test_errors_nobody_caught_are_kept_and_still_passed_on(monkeypatch):
    seen = []
    monkeypatch.setattr(sys, "excepthook", lambda *a: seen.append("main"))
    monkeypatch.setattr(threading, "excepthook", lambda a: seen.append("thread"))
    report.install()
    try:
        raise KeyError("on the main thread")
    except KeyError:
        sys.excepthook(*sys.exc_info())
    assert "on the main thread" in report.last_error() and seen == ["main"]
    t = threading.Thread(target=lambda: 1 / 0)
    t.start()
    t.join()
    assert "ZeroDivisionError" in report.last_error() and seen == ["main", "thread"]


def test_the_details_say_the_versions_and_for_a_problem_the_last_error_and_chosen_settings():
    idea = report.details("idea", "8.2.1")
    assert idea.startswith("Inkline: 8.2.1\nInkengine: ") and "Qt: " in idea and "Language: " in idea
    assert "Last error" not in idea
    problem = report.details("problem", "8.2.1")
    assert problem.startswith(idea) and "(none since Inkline started)" in problem and "settings" not in problem
    report.remember("Traceback\nValueError: bad")
    s = report.page_settings(Settings(gen="maze"))
    problem = report.details("problem", "8.2.1", s)
    assert "Last error:\nTraceback\nValueError: bad" in problem and problem.endswith("This page's settings:\n" + s)
    assert json.loads(s)["gen"] == "maze"


def test_personal_data_in_the_settings_is_found():
    assert report.personal_data(report.page_settings(Settings(gen="maze"))) == ""
    assert report.personal_data(report.page_settings(PERSONAL)) == "an email address"


def test_the_link_fills_in_the_forms_own_fields():
    for kind in report.FORMS:
        form, ids = _fields(kind)
        url, whole = report.issue_url(kind, "8.2.1")
        f = _form(url)
        assert whole and url.startswith(share.ISSUE_URL) and f["template"] == report.FORMS[kind]
        assert f["title"] == report.TITLES[kind] == form["title"] and f["system"] == report.system("8.2.1")
        assert set(f) - {"template", "title"} <= ids
    report.remember("ValueError: bad")
    s = report.page_settings(Settings(gen="maze"))
    url, whole = report.issue_url("problem", "8.2.1", s)
    f = _form(url)
    assert whole and f["error"] == "ValueError: bad" and f["settings"] == s
    assert {"error", "settings"} <= _fields("problem")[1]
    assert "error" not in _form(report.issue_url("idea", "8.2.1")[0])


def test_details_too_long_for_a_link_are_left_out_of_it():
    report.remember("é" * report.MAX_ERROR)   # six characters each in a link
    url, whole = report.issue_url("problem", "8.2.1")
    assert not whole and "error" not in _form(url) and len(url) <= share.MAX_URL
    assert _form(url)["system"] == report.system("8.2.1")


@pytest.fixture
def win(tmp_path, monkeypatch):
    monkeypatch.setenv("INKLINE_CONFIG_DIR", str(tmp_path / "config"))
    from inkapp.window import Window
    w = Window("8.2.1", remember=True)
    w.show()
    settle(w)
    w.msgs = []
    w.status.connect(w.msgs.append)
    yield w
    w.history.setClean()
    w.close()


def test_the_problem_dialog_offers_the_settings_unticked_and_copies_what_it_shows(win):
    from inkapp.report_dialog import ReportDialog
    d = ReportDialog(win, "problem", "8.2.1", Settings(gen="maze"))
    assert d.objectName() == "reportProblem" and d.windowTitle() == tr("Report a problem")
    assert not d.with_settings.isHidden() and d.with_settings.isEnabled() and not d.with_settings.isChecked()
    assert d.chosen_settings() == "" and d.view.toPlainText() == report.details("problem", "8.2.1")
    d.with_settings.setChecked(True)
    assert d.chosen_settings() == report.page_settings(Settings(gen="maze"))
    assert d.view.toPlainText().endswith(d.chosen_settings())
    assert d.problem.isHidden() and d.ok.isDefault() and not d.copy.autoDefault()
    copies = []
    d.copied.connect(lambda: copies.append(1))
    d.show()
    d.copy.click()
    assert QGuiApplication.clipboard().text() == d.text() and copies == [1]
    assert d.isVisible() and d.copy.text() == tr("Copied")   # left open, to open the form too
    # it goes back when its timer ends; the test doesn't wait for a wall-clock time, which a busy machine can miss
    assert d.copy_back.isActive() and d.copy_back.isSingleShot() and d.copy_back.interval() == 2000
    d.copy_back.stop()
    d.copy_label_back()
    assert d.copy.text() == tr("Copy the details")
    d.close()


def test_settings_with_personal_data_cant_be_added(win):
    from inkapp.report_dialog import ReportDialog
    d = ReportDialog(win, "problem", "8.2.1", PERSONAL)
    assert not d.with_settings.isEnabled() and not d.with_settings.isChecked()
    assert not d.problem.isHidden() and "an email address" in d.problem.text()
    d.copy.click()
    assert "jo@school.org" not in QGuiApplication.clipboard().text()
    d.close()


def test_the_idea_dialog_has_the_versions_only(win):
    from inkapp.report_dialog import ReportDialog
    d = ReportDialog(win, "idea", "8.2.1", Settings(gen="maze"))
    assert d.objectName() == "suggestFeature" and d.windowTitle() == tr("Suggest a feature")
    assert d.with_settings.isHidden() and d.view.toPlainText() == report.details("idea", "8.2.1")
    d.close()


class _Signal:
    def __init__(self):
        self.slots = []

    def connect(self, slot):
        self.slots.append(slot)


class _Dialog:
    """The dialog as window.report sees it: copy=True presses Copy the details before it closes."""

    def __init__(self, accept, settings="", text="details", copy=False):
        self.accept, self.settings, self._text, self.copy = accept, settings, text, copy
        self.copied = _Signal()

    def exec(self):
        if self.copy:
            for slot in self.copied.slots:
                slot()
        return QDialog.DialogCode.Accepted if self.accept else QDialog.DialogCode.Rejected

    def chosen_settings(self):
        return self.settings

    def text(self):
        return self._text


def test_report_opens_the_form_and_puts_what_doesnt_fit_on_the_clipboard(win, monkeypatch):
    opened = []
    monkeypatch.setattr(QDesktopServices, "openUrl", lambda url: opened.append(url) or True)
    monkeypatch.setattr(win, "_report_dialog", lambda kind: _Dialog(True))
    for kind in ("problem", "idea"):
        assert win.report(kind)
        f = _form(opened[-1].toString(QUrl.ComponentFormattingOption.FullyEncoded))
        assert f["template"] == report.FORMS[kind] and "Add what's missing" in win.msgs[-1]

    report.remember("é" * report.MAX_ERROR)
    monkeypatch.setattr(win, "_report_dialog", lambda kind: _Dialog(True, text="the whole error"))
    assert win.report("problem")
    assert QGuiApplication.clipboard().text() == "the whole error" and "too long for the link" in win.msgs[-1]

    monkeypatch.setattr(win, "_report_dialog", lambda kind: _Dialog(False))
    assert not win.report("idea") and len(opened) == 3
    monkeypatch.setattr(win, "_report_dialog", lambda kind: _Dialog(False, copy=True))
    assert not win.report("problem") and len(opened) == 3 and win.msgs[-1] == tr("The details are on the clipboard.")

    monkeypatch.setattr(QDesktopServices, "openUrl", lambda url: False)
    monkeypatch.setattr(win, "_report_dialog", lambda kind: _Dialog(True))
    assert not win.report("idea")
    assert QGuiApplication.clipboard().text().startswith(share.ISSUE_URL) and "Couldn't open" in win.msgs[-1]
    QGuiApplication.clipboard().clear()


def test_the_help_menu_has_both_before_about(win):
    h = win.menuBar().actions()[-1].menu()
    texts = [a.text() for a in h.actions() if a.text()]
    about = texts.index(tr("&About Inkline"))
    assert texts[about - 2:about] == [tr("Report a &problem…"), tr("Suggest a &feature…")]

