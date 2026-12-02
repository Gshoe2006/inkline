"""Help → About Inkline: the versions, the contributors, and credits for the fonts, data and software Inkline ships."""

import os
import re

from PySide6.QtGui import QFontDatabase
from PySide6.QtWidgets import QApplication

import inkengine
from inkapp import credits
from inkengine import i18n

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONTS = os.path.join(ROOT, "inkengine", "fonts")


def dialog(tmp_path, monkeypatch, version="7.0.1"):
    monkeypatch.setenv("INKLINE_CONFIG_DIR", str(tmp_path))
    QApplication.instance() or QApplication([])
    from inkapp.about import AboutDialog
    return AboutDialog(None, version)


def test_about_shows_versions_contributors_and_credits(tmp_path, monkeypatch):
    d = dialog(tmp_path, monkeypatch)
    text = d.view.toPlainText()
    assert "Inkline 7.0.1" in text and f"Inkengine {inkengine.__version__}" in text
    for heading in ("Contributors", "Credits", "Fonts", "Stroke order data", "Built with", "Licence"):
        assert heading in text
    for name, role in credits.CONTRIBUTORS:
        assert name in text and role in text
    assert "KanjiVG" in text and "Make Me a Hanzi" in text and "PySide6" in text
    assert credits.LICENCE_URL in d.view.toMarkdown()   # the licence line links to the GPL
    d.close()


def test_about_headings_follow_the_language(tmp_path, monkeypatch):
    i18n.set_language("de")
    try:
        d = dialog(tmp_path, monkeypatch)
        text = d.view.toPlainText()
    finally:
        i18n.set_language("en")
    assert "Mitwirkende" in text and "Schriften" in text and "Urheber und Betreuer" in text
    assert "SIL Open Font License 1.1" in text   # licence names stay as their licences give them


def test_every_shipped_font_is_credited():
    QApplication.instance() or QApplication([])
    listed = " ".join(credits.FONTS)
    for f in sorted(os.listdir(FONTS)):
        if not f.endswith(".ttf"):
            continue
        fid = QFontDatabase.addApplicationFont(os.path.join(FONTS, f))
        family = QFontDatabase.applicationFontFamilies(fid)[0]
        if family.startswith("Playwrite "):
            assert family[len("Playwrite "):] in credits.FONTS[0], f
        elif family.startswith("Playpen Sans "):
            assert "Playpen Sans" in listed and family.split()[-1] in listed, f
        else:
            assert family in listed, f


def test_every_licence_file_has_a_credit():
    text = " ".join(credits.FONTS + credits.STROKES)
    for f in os.listdir(FONTS):
        m = re.match(r"(?:OFL|COPYING)-?(.*)\.txt$", f)
        if not m:
            continue
        what = m.group(1) or "Playwrite"   # OFL.txt is the Playwrite fonts'
        words = {"ArphicPL": "Arphic", "InklineKai": "Inkline Kai", "NotoSansJP": "Noto Sans JP", "NotoSansSC": "Noto Sans SC",
                 "NotoSansKR": "Noto Sans KR", "KleeOne": "Klee One", "NotoNaskhArabic": "Noto Naskh Arabic",
                 "NotoSansHebrew": "Noto Sans Hebrew", "PlaypenSans": "Playpen Sans",
                 "AtkinsonHyperlegibleNext": "Atkinson Hyperlegible Next", "DejaVu": "DejaVu Sans"}.get(what, what)
        assert words in text, f
