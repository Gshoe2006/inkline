"""Inkengine has a version of its own, apart from Inkline's: shown by --version, in Help → About and in the
self-test and benchmark output."""

import os
import re
import subprocess
import sys

from PySide6.QtWidgets import QApplication, QMessageBox

import inkengine

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def test_inkengine_has_a_semantic_version():
    assert re.fullmatch(r"\d+\.\d+\.\d+", inkengine.__version__)
    assert "__version__" in inkengine.__all__


def test_version_option_names_both():
    out = subprocess.run([sys.executable, os.path.join(ROOT, "inkline.py"), "--version"], capture_output=True,
                         text=True, check=True).stdout.strip()
    with open(os.path.join(ROOT, "VERSION"), encoding="utf-8") as f:
        app = f.read().strip()
    assert out == f"Inkline {app} (Inkengine {inkengine.__version__})"


def test_about_box_names_the_engine(tmp_path, monkeypatch):
    monkeypatch.setenv("INKLINE_CONFIG_DIR", str(tmp_path))
    QApplication.instance() or QApplication([])
    from inkapp.window import Window
    shown = {}
    monkeypatch.setattr(QMessageBox, "about", lambda parent, title, text: shown.update(text=text))
    w = Window("7.0.1", remember=False)
    try:
        w._about()
    finally:
        w.close()
    assert "Inkline 7.0.1" in shown["text"] and f"Inkengine {inkengine.__version__}" in shown["text"]


def test_benchmark_records_the_engine_version():
    from inkapp import benchmark
    assert benchmark.machine()["inkengine"] == inkengine.__version__
