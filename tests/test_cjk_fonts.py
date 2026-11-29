"""Japanese text has a font everywhere: Inkline's own Noto Sans JP (a subset), after the Latin fonts so other text is
drawn as before; PDFs embed it, SVGs carry Japanese as outlines, and the window can tell when there's none."""

import os
import re

from PySide6.QtGui import QFontInfo, QPainter, QPdfWriter, QTextLayout

from inkengine import qt
from inkengine.canvas import QtCanvas, SvgCanvas

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def families_used(text, weight=400):
    layout = QTextLayout(text, qt.make_font(40, weight))
    layout.beginLayout()
    layout.createLine()
    layout.endLayout()
    return [run.rawFont().familyName() for run in layout.glyphRuns()]


def test_latin_fonts_come_first_and_japanese_ones_before_the_generic_fallback():
    assert qt.FONT_FAMILIES[:4] == ["Cantarell", "Noto Sans", "Inter", "DejaVu Sans"]
    assert qt.FONT_FAMILIES[-1] == "sans-serif" and "Noto Sans JP" in qt.FONT_FAMILIES
    assert qt.FONT_FAMILIES.index("Noto Sans CJK JP") < qt.FONT_FAMILIES.index("Noto Sans JP") < qt.FONT_FAMILIES.index("Yu Gothic")
    before = QFontInfo(qt.make_font(40)).family()
    assert before not in qt.CJK_FAMILIES   # Latin text keeps its Latin font


def test_the_bundled_fonts_load_and_cover_kana_and_common_kanji():
    for file in qt.JAPANESE_FILES + (qt.JAPANESE_HAND, "OFL-NotoSansJP.txt", "OFL-KleeOne.txt"):
        assert os.path.isfile(os.path.join(qt.FONTS_DIR, file)), file
    assert qt.japanese_family() in qt.CJK_FAMILIES
    assert qt.japanese_hand_family() == "Klee One"
    used = families_used("ねこ ネコ 学校 abc")
    assert any(f in qt.CJK_FAMILIES for f in used)


def test_a_pdf_with_japanese_embeds_a_font_with_its_glyphs(tmp_path):
    path = str(tmp_path / "ja.pdf")
    pdf = QPdfWriter(path)
    pdf.setResolution(300)
    p = QPainter(pdf)
    ctx = QtCanvas(p, 2550, 3300)
    ctx.fill_style = "#000"
    ctx.set_font(60, 400)
    ctx.fill_text("ことばさがし 日本語", 200, 300)
    ctx.set_font(60, 700)
    ctx.fill_text("タイトル", 200, 500)
    p.end()
    data = open(path, "rb").read()
    names = [n.decode() for n in re.findall(rb"/FontName\s*/(?:[A-Z]{6}\+)?([^\s/>\]]+)", data)]
    jp = [n for n in names if "JP" in n or "CJK" in n or "Gothic" in n]
    assert jp, names
    assert b"/FontFile2" in data or b"/FontFile3" in data   # embedded, not just named


def test_an_svg_writes_japanese_as_outlines():
    svg = SvgCanvas(400, 200, 4, 2)
    svg.fill_style = "#000"
    svg.set_font(40)
    svg.fill_text("ねこ", 10, 100)
    svg.fill_text("cat", 10, 150)
    out = str(svg)
    assert "ねこ" not in out and "<path" in out and ">cat</text>" in out


def test_japanese_family_is_empty_without_any_japanese_font(monkeypatch):
    monkeypatch.setattr(qt, "CJK_FAMILIES", ["No Such Font JP"])
    assert qt.japanese_family() == ""
