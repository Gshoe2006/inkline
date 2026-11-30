"""make_font() reuses its fonts, and on macOS names only the families the computer has (7.0's longer family lists
made Core Text look up every missing name whenever text was laid out: the Mac self-test took 34 minutes, not 22 s)."""

import sys

from inkengine import qt


def test_make_font_hands_out_copies_of_one_font():
    a = qt.make_font(20, 700)
    b = qt.make_font(20, 700)
    assert a == b and a is not b
    b.setPixelSize(5)
    assert qt.make_font(20, 700).pixelSize() == 20   # changing a copy leaves the kept one alone


def test_macos_gets_only_installed_families(monkeypatch):
    from PySide6.QtGui import QFontDatabase
    qt.ensure_app()
    have = set(QFontDatabase.families())
    fams = ["No Such Family Anywhere"] + qt.font_families()
    monkeypatch.setattr(qt, "_PRESENT", {})
    monkeypatch.setattr(sys, "platform", "darwin")
    kept = qt._present(fams)
    assert kept and all(f in have for f in kept)
    assert kept == [f for f in fams if f in have]   # same order
    monkeypatch.setattr(sys, "platform", "linux")
    assert qt._present(fams) == fams   # elsewhere unchanged, so output stays the same
