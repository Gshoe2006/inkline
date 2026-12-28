"""Languages: each translation (Spanish, French) is complete, well formed and used; English is unchanged."""

import json
import os
import re
import sys

import pytest
from PySide6.QtWidgets import QApplication

from helpers import settle_layouts
from inkengine import i18n

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "packaging"))


TRANSLATED = [code for code in i18n.LANGUAGES if code != "en"]
# a few words each window shows in its language: the File menu, and Copies
SAMPLES = {"es": ("&Archivo", "Copias"), "fr": ("&Fichier", "Exemplaires"), "pt": ("&Arquivo", "Cópias"),
           "de": ("&Datei", "Exemplare"), "it": ("&File", "Copie"), "nl": ("&Bestand", "Exemplaren"),
           "pl": ("&Plik", "Kopie"), "sv": ("&Arkiv", "Kopior"), "ja": ("ファイル(&F)", "部数"),
           "uk": ("&Файл", "Копії"), "ru": ("&Файл", "Копии"),
           "zh": ("文件(&F)", "份数"), "ko": ("파일(&F)", "부수"),
           "ar": ("&ملف", "النسخ"), "he": ("&קובץ", "עותקים")}


@pytest.fixture
def spanish():
    i18n.set_language("es")
    yield
    i18n.set_language("en")


@pytest.fixture(params=TRANSLATED)
def language(request):
    i18n.set_language(request.param)
    yield request.param
    i18n.set_language("en")


def test_every_language_has_a_file_and_samples():
    assert TRANSLATED == ["es", "fr", "pt", "de", "it", "nl", "pl", "sv", "ja", "uk", "ru", "zh", "ko", "ar", "he"]
    for code in TRANSLATED:
        assert os.path.isfile(os.path.join(ROOT, "inkengine", "locale", f"{code}.json")) and code in SAMPLES


@pytest.mark.parametrize("code", TRANSLATED)
def test_file_dialog_filters_keep_their_patterns_in_ascii_brackets(code):
    """Qt finds a file dialog's patterns only inside ASCII ( ): "画像（*.png）" lists no files at all."""
    tr = json.load(open(os.path.join(ROOT, "inkengine", "locale", f"{code}.json"), encoding="utf-8"))
    for en, text in tr.items():
        if re.search(r"\(\*", en):
            assert re.findall(r"\((\*[^)]*)\)", en) == re.findall(r"\((\*[^)]*)\)", text), (code, en, text)


@pytest.mark.parametrize("code", TRANSLATED)
def test_each_file_covers_every_string_with_the_same_placeholders(code):
    import i18n_strings
    es = json.load(open(os.path.join(ROOT, "inkengine", "locale", f"{code}.json"), encoding="utf-8"))
    missing = [s for s in i18n_strings.scan() if s not in es]
    assert missing == []
    for en, tr in es.items():
        assert sorted(re.findall(r"\{\w+\}", en)) == sorted(re.findall(r"\{\w+\}", tr)), en
        assert bool(re.search(r"&(?!amp;)\w", en)) == bool(re.search(r"&(?!amp;)\w", tr)), en   # menus keep a keyboard letter
        assert tr.strip() and tr == tr.strip(), en


def test_choosing_a_language():
    assert i18n.system_language("es_ES") == i18n.system_language("es-MX") == "es"
    assert i18n.system_language("fr_FR") == i18n.system_language("fr-CA") == "fr"
    assert i18n.system_language("pt_BR") == "pt" and i18n.system_language("de_AT") == "de"
    assert i18n.system_language("it_IT") == "it" and i18n.system_language("nl_BE") == "nl"
    assert i18n.system_language("pl_PL") == "pl" and i18n.system_language("sv_SE") == i18n.system_language("sv-FI") == "sv"
    assert i18n.system_language("ja_JP") == i18n.system_language("ja") == "ja" and i18n.system_language("") == "en"
    assert i18n.system_language("uk_UA") == i18n.system_language("uk") == "uk"
    assert i18n.system_language("ru_RU") == i18n.system_language("ru-UA") == "ru"
    i18n.set_language("xx")
    assert i18n.LANG == "en" and i18n.tr("Name") == "Name"
    i18n.set_language("es")
    try:
        assert i18n.tr("Name") == "Nombre" and i18n.tr("Answers") == "Soluciones"
        assert i18n.tr("{n} copies").format(n=3) == "3 copias"
        assert i18n.tr("not a string anyone translated") == "not a string anyone translated"
        assert "not a string anyone translated" in i18n.MISSING
    finally:
        i18n.set_language("en")


def _walk_states(w):
    """Drive the window through its states, so every string it can show is asked for."""
    from inkapp import render, theme
    from inkapp.state import State
    sb = w.sidebar

    def go(**kw):
        for k, v in kw.items():
            w.state.update(**{k: v})
            sb.load()
            w._changed(k)
        st = w.state
        sb.sync(render.view(State(st.settings, st.photos, st.sel, st.page, copy=st.copy, class_set=sb.class_set_view())))
    for gen in ("mandala", "maze", "truchet", "contour", "flow", "dots", "sudoku", "name", "words", "nonogram",
                "spot", "kakuro", "maths", "trace", "crossword", "clock", "scramble", "spelltest", "fractions", "symmetry",
                "ruled", "reward", "reading", "bingo", "early", "logic", "cryptogram", "ladder", "calendar", "lscwc", "speed",
                "drawread", "coords", "memory", "bonds", "phonics", "wordday", "blanks", "gridcopy", "frames", "glass", "calcudoku", "column", "charts", "loopcards", "futoshiki", "skyscrapers", "killer", "numberpath"):
        go(gen=gen)
    go(gen="blanks", blanks_source="custom", blanks_text="zzqx")
    go(blanks_text="")
    go(gen="phonics", phonics_stage="3")
    go(gen="speed", speed_tables="x", speed_chart=True)
    go(gen="drawread", draw_source="custom", draw_text="")
    go(gen="coords", coord_answer=True)
    go(coord_kind="battle")
    go(gen="memory", booklet=True)
    go(booklet=False)
    go(gen="memory", memory_kind="custom", memory_words="", memory_backs=True)
    go(memory_words="; ".join(f"a{k}: b{k}" for k in range(14)))
    go(gen="scramble", scramble_kind="missing")
    go(gen="cryptogram", crypto_code="symbols", crypto_source="custom", crypto_text="")
    go(crypto_text="Hola")
    go(gen="ladder", ladder_kind="marked")
    go(gen="calendar", cal_kind="week", cal_art="none", cal_start="sun")
    go(cal_kind="month", cal_month=2, cal_year=2028)
    go(gen="maze", maze_shape="word")
    go(gen="words", ws_theme="custom", ws_words="sol, luna")
    go(gen="trace", trace_source="words")
    go(trace_source="name")
    go(gen="crossword", cross_theme="custom", cross_words="zzz")
    for task in ("read", "draw", "mixed"):
        go(gen="clock", clock_task=task)
    go(gen="trace", trace_style="joined")
    go(trace_hand="us-trad")
    go(gen="maths", maths_kind="money")
    for kind in ("squared", "staff", "handwriting"):
        go(gen="ruled", ruled_kind=kind)
    go(gen="reward", reward_kind="certificate", reward_text="x")
    for kind in ("numbers", "words", "sums"):
        go(gen="bingo", bingo_kind=kind)
    for kind in ("tenframe", "bonds", "placevalue", "counting"):
        go(gen="early", early_kind=kind)
    go(bingo_kind="words", bingo_theme="custom", bingo_words="sol luna")
    go(gen="words", ws_theme="sight2")
    go(pack_theme="sight1")
    for kind in ("fractions", "numberline", "timesgrid"):
        go(gen="fractions", frac_kind=kind)
    go(gen="maths", maths_kind="divide")
    go(maths_kind="missing")
    go(gen="scramble", ws_theme="custom", ws_words="sol, luna")
    go(pack_theme="spelling", pack_words="sol, luna")
    sb.pack_btn.click()
    go(pack_theme="ocean")
    w._make_pack("x")
    go(gen="mandala", cbn=True)
    go(gen="name", name_bg="none")
    go(gen="maze", age="7-9", sheet="banner")
    sb.copies.setText("3")
    go(name_line=True)
    sb.copies_names.setText("Ana, Ben")
    go(sheet="one")
    sb.copies_names.setText("Ana")
    sb.copies_names.setText("")
    sb.copies.setText("0")
    go(booklet=True, key=True)
    sb.copies.setText("4")
    sb.copies_answer_book.setChecked(True)
    sb.only_pages.setText("1-2, cover")
    sb.only_pages.setText("99")
    go(fold=True)
    go(fold=False, mix=True)
    settle_layouts()
    sb.fit_width()
    assert sb.width() == theme.SIDEBAR_WIDTH   # longer words wrap rather than widen the sidebar
    w.history.undo()
    w.history.redo()
    w.edit_pages() if hasattr(w, "edit_pages") else None
    go(booklet=False, poster=True)
    go(poster=False, testpage=True)
    go(testpage=False, mode="convert")
    from PySide6.QtGui import QColor, QImage
    from inkengine.photo import Photo
    img = QImage(30, 20, QImage.Format.Format_ARGB32)
    img.fill(QColor("#468"))
    w.add_photos([Photo(img, name="a.png"), Photo(img.copy(), name="b.png")], False)
    w._move_photo(0, 1)
    w.history.undo()
    for style in ("fs", "atkinson", "bayer", "halftone", "engrave", "stipple", "cbn", "nono", "threshold", "line", "dots"):
        go(style=style)
    go(mode="make")
    w.offer_whats_new() if False else None


def test_the_window_in_each_language_asks_for_nothing_untranslated(language, tmp_path, monkeypatch):
    monkeypatch.setenv("INKLINE_CONFIG_DIR", str(tmp_path))
    from inkapp import theme
    theme.apply(QApplication.instance() or QApplication([]))   # Inkline's own look, as the app has (its 14 px text)
    from inkapp.window import Window
    w = Window("5.0.0", remember=False)
    w.show()
    try:
        w.sidebar.build_all()   # every pattern's options, so their words are asked for too
        _walk_states(w)
        # pages of every kind, printed: their words too
        from inkapp import jobs, render
        from inkapp.state import State
        from inkengine.canvas import RecordingCanvas
        from inkengine.page import Settings
        for s in (Settings(gen="words", dpi=36, booklet=True, pages=2, cover=True, key=True, name_line=True, title="T"),
                  Settings(gen="crossword", dpi=36), Settings(gen="sudoku", dpi=36), Settings(gen="kakuro", dpi=36),
                  Settings(gen="nonogram", dpi=36), Settings(gen="spot", dpi=36), Settings(gen="mandala", dpi=36, cbn=True),
                  Settings(gen="mandala", dpi=36, cbn=True, cbn_maths=True), Settings(dpi=36, testpage=True),
                  Settings(gen="maze", dpi=36, booklet=True, pages=4, fold=True),
                  Settings(gen="mandala", dpi=36, poster=True, grid="2x2", overlap=0.5),
                  Settings(gen="maze", dpi=36, booklet=True, pages=3, key=True, cover=True),
                  Settings(gen="clock", dpi=36, clock_task="mixed"), Settings(gen="scramble", dpi=36),
                  Settings(gen="spelltest", dpi=36), Settings(gen="symmetry", dpi=36, complexity=8),
                  Settings(gen="fractions", dpi=36, complexity=7), Settings(gen="reward", dpi=36),
                  Settings(gen="reward", reward_kind="certificate", dpi=36), Settings(gen="reading", dpi=36, complexity=9),
                  Settings(gen="reading", dpi=36, complexity=2), Settings(gen="fractions", frac_kind="numberline", dpi=36),
                  Settings(gen="bingo", dpi=36, complexity=9), Settings(gen="bingo", bingo_kind="words", dpi=36),
                  Settings(gen="bingo", bingo_kind="sums", dpi=36, complexity=5),
                  *[Settings(gen="early", early_kind=k, dpi=36, complexity=c) for k in ("tenframe", "bonds", "placevalue",
                                                                                         "counting") for c in (2, 9)],
                  *[Settings(gen=g, dpi=36, complexity=c) for g in ("logic", "cryptogram", "ladder") for c in (2, 6, 9)],
                  Settings(gen="cryptogram", crypto_code="symbols", dpi=36), Settings(gen="ladder", ladder_kind="marked", dpi=36),
                  Settings(gen="calendar", dpi=36), Settings(gen="calendar", cal_kind="week", cal_art="flow", dpi=36),
                  Settings(gen="calendar", cal_month=5, cal_year=2027, orient="landscape", dpi=36),
                  *[Settings(gen=g, dpi=36, complexity=c) for g in ("lscwc", "speed", "drawread", "coords", "memory", "bonds",
                                                                     "phonics", "wordday", "blanks") for c in (2, 9)],
                  Settings(gen="speed", speed_chart=True, dpi=36), Settings(gen="coords", coord_kind="battle", dpi=36),
                  Settings(gen="memory", memory_kind="words", memory_backs=True, dpi=36),
                  Settings(gen="memory", memory_kind="dots", dpi=36), Settings(gen="scramble", scramble_kind="missing", dpi=36)):
            j = jobs.job(State(s), copies=2, answers=True)
            for i in range(j.count):
                j.draw(RecordingCanvas(), i)
            j.amount()
            render.render_view(State(s))
        j = jobs.job(State(Settings(gen="maze", dpi=36, booklet=True, pages=2, key=True)), copies=2, answer_book=True)
        j.amount()
        j.draw(RecordingCanvas(), j.count - 1)
        jobs.describe_pages([0, 1, 3], 5)
        from inkapp.classset import ClassSet
        ClassSet(count=3, names=[]).label(1)
        from inkapp.state import BUILTIN_PRESETS
        w._apply_preset("b", next(iter(BUILTIN_PRESETS)))
        assert w.history.undoText() == i18n.tr("“{name}”").format(name=i18n.tr(next(iter(BUILTIN_PRESETS))))
        missing = sorted(m for m in i18n.MISSING if re.search(r"[A-Za-z]{2}", m))
        assert missing == []
        # and the window really is in that language
        assert w.menuBar().actions()[0].text() == SAMPLES[language][0]
        assert w.sidebar.copies_row.label.text() == SAMPLES[language][1]
        # each menu's keyboard letters are different from each other (and the menus' own)
        bar = [a.text() for a in w.menuBar().actions()]
        menus = [bar] + [[a.text() for a in m.menu().actions() if a.text()] for m in w.menuBar().actions()]
        for items in menus:
            keys = [re.search(r"&(\w)", x).group(1).lower() for x in items if re.search(r"&(\w)", x)]
            assert len(keys) == len(set(keys)), items
    finally:
        w.close()
        w.deleteLater()


def test_spanish_pages_print_spanish_words_and_keep_n_tilde(spanish):
    from inkengine.canvas import RecordingCanvas
    from inkengine.page import Settings, draw_page, geometry, single_page
    from inkengine.patterns import crossword, trace, words
    from inkengine.rng import mulberry32
    s = Settings(gen="words", seed=4, dpi=72, name_line=True)
    c = RecordingCanvas()
    draw_page(c, geometry(s), single_page(s), s)
    texts = [op[1] for op in c.ops if op[0] == "text"]
    assert "Nombre" in texts and "Encuentra estas palabras" in texts
    assert words.clean_word("Pingüino niño") == "PINGUINONIÑO"
    assert crossword.letters("niño") == "NIÑO"
    assert any("Ñ" in "".join(trace.lines_to_trace(mulberry32(k), 10, Settings(trace_source="upper"))) for k in range(40))
    _g, clues, _l = crossword.make_crossword(mulberry32(2), 6, Settings(cross_theme="animals"))
    assert all(re.search(r"[áéíóúñ]|[a-z]", cl) for _n, _w, cl, _r, _c, _a in clues)
    assert {w for _n, w, *_ in clues} <= {w for w, _c in crossword.parse_entries(crossword.THEMES_ES["animals"])}


def test_french_pages_print_french_words_without_accents_in_the_grids():
    from inkengine.canvas import RecordingCanvas
    from inkengine.page import Settings, draw_page, geometry, single_page
    from inkengine.patterns import crossword, trace, words
    from inkengine.rng import mulberry32
    i18n.set_language("fr")
    try:
        s = Settings(gen="words", seed=4, dpi=72, name_line=True)
        c = RecordingCanvas()
        draw_page(c, geometry(s), single_page(s), s)
        texts = [op[1] for op in c.ops if op[0] == "text"]
        assert i18n.tr("Find these words") in texts and i18n.tr("Find these words") != "Find these words"
        letters = {ch for op in c.ops if op[0] == "text" and len(op[1]) == 1 for ch in op[1]}
        assert letters <= set("ABCDEFGHIJKLMNOPQRSTUVWXYZ")          # French grids: plain letters, no Ñ
        assert words.clean_word("Écureuil") == "ECUREUIL" and crossword.letters("œuf") == "OEUF"
        pool = words.word_pool(mulberry32(1), 5, "animals")
        assert set(pool) <= {words.clean_word(x) for x in words.THEMES_FR["animals"].split()}
        _g, clues, _l = crossword.make_crossword(mulberry32(2), 6, Settings(cross_theme="food"))
        assert {w for _n, w, *_ in clues} <= {w for w, _c in crossword.parse_entries(crossword.THEMES_FR["food"])}
        assert trace.lines_to_trace(mulberry32(3), 4, Settings(trace_source="words"))[0] in ("chat", "chien", "soleil", "arbre")
    finally:
        i18n.set_language("en")


def test_word_lists_exist_for_every_language():
    from inkengine.patterns import crossword, trace, words
    for code in TRANSLATED:
        assert set(words.THEMES_BY_LANGUAGE[code]) == set(words.THEMES)
        assert set(crossword.THEMES_BY_LANGUAGE[code]) == set(crossword.THEMES)
        assert len(trace.DEFAULT_WORDS[code]) == 4


def test_english_pages_are_as_before():
    """English is the default and draws exactly what it drew (the word search still matches 2.x's recordings
    in tests/test_words.py); a Spanish run doesn't leave anything behind."""
    from inkengine.patterns import words
    assert i18n.LANG == "en"
    assert words.clean_word("Pingüino niño") == "PINGINONIO"
    i18n.set_language("es")
    i18n.set_language("en")
    assert words.clean_word("Pingüino niño") == "PINGINONIO" and i18n.tr("Name") == "Name"


def test_view_language_remembers_the_choice(tmp_path, monkeypatch):
    monkeypatch.setenv("INKLINE_CONFIG_DIR", str(tmp_path))
    QApplication.instance() or QApplication([])
    from inkapp import config
    from inkapp.window import Window
    w = Window("5.0.0", remember=False)
    w.show()
    try:
        assert set(w.lang_actions) == {"en", "es", "fr", "pt", "de", "it", "nl", "pl", "sv", "ja", "uk", "ru", "zh", "ko", "ar", "he"} and w.lang_actions["en"].isChecked()
        assert w.lang_actions["pl"].text() == "Polski" and w.lang_actions["sv"].text() == "Svenska"
        assert w.lang_actions["ja"].text() == "日本語"
        assert w.lang_actions["uk"].text() == "Українська" and w.lang_actions["ru"].text() == "Русский"
        assert w.lang_actions["es"].text() == "Español" and w.lang_actions["fr"].text() == "Français"
        w.lang_actions["es"].trigger()
        assert config.read("preferences.json")["language"] == "es"
        assert w.sidebar.status.text() == "Reinicia Inkline para usar Español."   # said in Spanish
        assert w.lang_actions["es"].isChecked() and not w.lang_actions["en"].isChecked()
    finally:
        w.close()
        w.deleteLater()


@pytest.mark.parametrize("code", TRANSLATED)
def test_the_review_sheet_lists_every_string_and_the_word_lists(code, tmp_path):
    import csv
    import translation_sheet
    path = tmp_path / "sheet.csv"
    translation_sheet.main(["translation_sheet.py", code, str(path)])
    rows = list(csv.reader(open(path, encoding="utf-8-sig")))
    assert rows[0] == ["Where", "English", i18n.LANGUAGES[code], "Needs review", "Better wording", "Comment", "Key"]
    catalog = i18n.catalog(code)
    assert {r[1] for r in rows[1:] if r[0] in ("window", "page", "page and window")} == set(catalog)
    assert any(r[0].startswith("word search") for r in rows) and any(r[0].startswith("crossword") for r in rows)
    assert all(r[4] == r[5] == "" for r in rows[1:])
