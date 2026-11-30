"""Number bonds, phonics sound sorts, word of the day and fill in the blanks: each made the same way from a seed, right,
in every language, fitting the page on Letter and A4 both ways (alone, in a booklet, in a worksheet pack and as one
of several designs on a sheet), with answer pages where there's something to solve, and what's typed checked."""

import re
import subprocess
import sys
from dataclasses import replace

import pytest
from PySide6.QtWidgets import QApplication

from inkengine import ages, book, i18n, pack
from inkengine.box import Box
from inkengine.canvas import RecordingCanvas
from inkengine.page import (PageSpec, Settings, answer_page, design_box, draw_page, geometry, has_answer, panel_specs,
                            single_page)
from inkengine.patterns import GENERATORS, HAS_ANSWER, NAMES, blanks, bonds, phonics, wordday
from inkengine.rng import mulberry32

NEW = ("bonds", "phonics", "wordday", "blanks")
LANGS = ["en", "es", "fr", "pt", "de", "it", "nl", "pl", "sv", "ja", "uk", "ru", "zh", "ko", "ar", "he"]
ROOT = __import__("os").path.dirname(__import__("os").path.dirname(__import__("os").path.abspath(__file__)))


@pytest.fixture(autouse=True)
def app():
    QApplication.instance() or QApplication([])
    yield
    i18n.set_language("en")


class Measuring(RecordingCanvas):
    """A recording that also notes where each line of text starts and ends, by its alignment."""

    def fill_text(self, text, x, y, max_width=None):
        super().fill_text(text, x, y, max_width)
        w = self.measure_text(text)
        if max_width is not None:
            w = min(w, max_width)
        left = {"center": x - w / 2, "right": x - w, "end": x - w}.get(self.st.text_align, x)
        self.ops.append(("extent", text, left, left + w, y))


def _texts(ctx):
    return [op[1] for op in ctx.ops if op[0] == "text"]


def _draw(gen, c=5, seed=1, solve=False, box=Box(0, 0, 2400, 3000), **kw):
    ctx = Measuring()
    out = GENERATORS[gen](ctx, box, mulberry32(seed), c, Settings(gen=gen, **kw), lw=4, seed=seed, dpi=300, solve=solve)
    return ctx, out


def _outside(ctx, box, pad):
    for op in ctx.ops:
        if op[0] in ("M", "L"):
            x, y = op[1:3]
            if not (box.x - pad <= x <= box.x + box.w + pad and box.y - pad <= y <= box.y + box.h + pad):
                return op
        elif op[0] in ("fill_rect", "stroke_rect"):
            x, y, w, h = op[1:5]
            if x < box.x - pad or y < box.y - pad or x + w > box.x + box.w + pad or y + h > box.y + box.h + pad:
                return op
        elif op[0] == "A":
            cx, cy, r = op[1:4]
            if cx - r < box.x - pad or cx + r > box.x + box.w + pad or cy - r < box.y - pad or cy + r > box.y + box.h + pad:
                return op
        elif op[0] == "extent":
            _t, left, right, y = op[1:5]
            if left < box.x - pad or right > box.x + box.w + pad or not box.y - pad <= y <= box.y + box.h + pad:
                return op
    return None


def test_they_are_patterns():
    for gen in NEW:
        assert gen in GENERATORS and gen in NAMES and set(ages.COMPLEXITY[gen]) == {"4-6", "7-9", "10+"}
    assert {"bonds", "phonics", "blanks"} <= HAS_ANSWER and "wordday" not in HAS_ANSWER
    assert set(NEW) <= set(pack.DAY_CHOICES) and set(NEW) <= book.WORKSHEETS


VARIANTS = [("bonds", {}), ("bonds", {"bonds_style": "bar", "bonds_count": 16, "bonds_to": "100"}),
            ("bonds", {"bonds_missing": "whole", "bonds_count": 6, "bonds_to": "10"}),
            ("bonds", {"bonds_style": "bar", "bonds_missing": "part", "bonds_count": 12}),
            ("phonics", {}), ("phonics", {"phonics_task": "cut"}), ("phonics", {"phonics_stage": "1"}),
            ("phonics", {"phonics_stage": "3", "phonics_task": "cut"}),
            ("wordday", {}), ("wordday", {"wotd_word": "magnificent", "wotd_boxes": "all"}),
            ("wordday", {"wotd_word": "hippopotamus monstrosities", "wotd_boxes": "young"}),
            ("wordday", {"wotd_boxes": "vocab"}),
            ("blanks", {}), ("blanks", {"blanks_bank": False, "blanks_count": 12}),
            ("blanks", {"blanks_source": "custom", "blanks_text": "cat, sun; The [extraordinarily] long word was here.",
                        "blanks_count": 6})]


@pytest.mark.parametrize("gen,extra", VARIANTS)
def test_the_same_seed_draws_the_same_page(gen, extra):
    for c in (1, 5, 10):
        a, _ = _draw(gen, c, 7, **extra)
        b, _ = _draw(gen, c, 7, **extra)
        assert a.ops == b.ops
    pages = {repr(_draw(gen, 6, seed, **extra)[0].ops) for seed in range(6)}
    fixed = gen == "wordday" and extra.get("wotd_word")
    assert len(pages) == 1 if fixed else len(pages) > 1


@pytest.mark.parametrize("gen,extra", VARIANTS)
@pytest.mark.parametrize("paper,orient", [("letter", "portrait"), ("letter", "landscape"), ("a4", "portrait"),
                                          ("a4", "landscape")])
def test_each_page_fits_letter_and_a4_both_ways(gen, extra, paper, orient):
    for c in (1, 3, 5, 8, 10):
        s = Settings(gen=gen, complexity=c, seed=c * 5, paper=paper, orient=orient, dpi=100, title="T", name_line=True,
                     **extra)
        g = geometry(s)
        spec = single_page(s)
        box = design_box(g, spec, s)
        ctx = Measuring()
        GENERATORS[gen](ctx, box, mulberry32(spec.seed), c, s, lw=2, seed=spec.seed, dpi=g.dpi)
        assert _outside(ctx, box, 2) is None, (c, _outside(ctx, box, 2))
        if has_answer(gen, s):
            key = answer_page([PageSpec(gen=gen, seed=spec.seed, c=c, label="x")])
            ctx = Measuring()
            draw_page(ctx, g, key, s)
            ctx.ops = ctx.ops[1:]   # (after the white paper)
            assert _outside(ctx, g.box, 2) is None


@pytest.mark.parametrize("lang", LANGS)
def test_each_page_draws_in_each_language(lang):
    i18n.set_language(lang)
    i18n.MISSING.clear()
    for gen, extra in VARIANTS:
        for orient in ("portrait", "landscape"):
            s = Settings(gen=gen, dpi=60, orient=orient, **extra)
            g = geometry(s)
            box = design_box(g, single_page(s), s)
            for c in (2, 5, 9):
                ctx = Measuring()
                GENERATORS[gen](ctx, box, mulberry32(3), c, s, lw=1, seed=3, dpi=g.dpi)
                assert _outside(ctx, box, 2) is None, (lang, gen, extra, orient, c, _outside(ctx, box, 2))
            if has_answer(gen, s):
                draw_page(RecordingCanvas(), g, answer_page([PageSpec(gen=gen, seed=s.seed, c=5, label="x")]), s)
    assert sorted(m for m in i18n.MISSING if re.search(r"[A-Za-z]{2}", m)) == []


@pytest.mark.parametrize("sheet", ["halves", "sides", "quarters", "banner"])
def test_several_on_a_sheet(sheet):
    for gen in NEW:
        s = Settings(gen=gen, sheet=sheet, panel_gens=",".join(g for g in NEW if g != gen), dpi=60)
        g = geometry(s)
        spec = single_page(s)
        panels = panel_specs(g, spec, s)
        assert [p.gen for p in panels][0] == gen
        for p in panels:
            ctx = Measuring()
            GENERATORS[p.gen](ctx, p.panel_box, mulberry32(p.seed), p.c, s, lw=1, seed=p.seed, dpi=g.dpi)
            assert _outside(ctx, p.panel_box, 2) is None, (sheet, p.gen)


def test_booklets_and_a_worksheet_pack_with_them():
    for gen in NEW:
        s = Settings(gen=gen, booklet=True, pages=4, dpi=40)
        pages = book.book_pages(s)
        kinds = [p.kind for p in pages]
        assert kinds.count("design") == 4 and (("answers" in kinds) == (gen in HAS_ANSWER))
        for p in pages:
            draw_page(RecordingCanvas(), geometry(s), p, s)
    week = pack.week(Settings(pack_theme="spelling", pack_words="because, friend, said",
                              pack_days="bonds,phonics,wordday,blanks,maths"), [1, 2, 3, 4, 5])
    s = replace(Settings(dpi=40), **week)
    assert [p["gen"] for p in s.page_list][:4] == list(NEW)
    assert s.page_list[2]["wotd_word"] == "because" and s.page_list[3]["blanks_text"] == "because, friend, said"
    pages = book.book_pages(s)
    for p in pages:
        draw_page(RecordingCanvas(), geometry(s), p, s)
    keyed = [d.gen for p in pages if p.kind == "answers" for d in p.items]
    assert {"bonds", "phonics", "blanks"} <= set(keyed) and "wordday" not in keyed


# --- number bonds -------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("rng,hi", [("10", 10), ("20", 20), ("100", 100)])
def test_bonds_add_up_and_stay_in_range(rng, hi):
    for c in range(1, 11):
        for missing in bonds.MISSING:
            got = bonds.make_bonds(mulberry32(c), c, Settings(bonds_to=rng, bonds_missing=missing, bonds_count=16))
            assert len(got) == 16
            for (whole, a, b, blank), nxt in zip(got, got[1:] + [None]):
                assert a + b == whole <= hi and a >= 1 and b >= 1
                assert blank in {"whole": (0,), "part": (1, 2), "mixed": (0, 1, 2)}[missing]
                if hi == 100 and c < 8:
                    assert whole % 10 == 0 and a % 10 == 0
                if nxt:
                    assert (whole, a) != nxt[:2]
    assert bonds.top(2) == 10 and bonds.top(5) == 20 and bonds.top(9) == 100


def test_bonds_hide_the_missing_number_and_the_answer_shows_it():
    ctx, out = _draw("bonds", 5, 3, bonds_count=6)
    shown = [t for t in _texts(ctx) if not t.endswith(".")]
    solved, _ = _draw("bonds", 5, 3, solve=True, bonds_count=6)
    allnums = [t for t in _texts(solved) if not t.endswith(".")]
    assert len(shown) == 12 and len(allnums) == 18
    assert sorted(allnums) == sorted(shown + [str(a) for a in out["answers"]])


# --- phonics -------------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("lang", LANGS)
def test_each_language_has_three_stages_of_real_sounds(lang):
    stages = phonics.SOUNDS[lang]
    assert len(stages) == 3
    for how, table in stages:
        assert how in phonics.HOW and 3 <= len(table) <= 6
        seen = set()
        for sound, words in table.items():
            assert len(words) >= 6 and len(set(words)) == len(words), (lang, sound)
            assert not seen & set(words), (lang, sound)   # no word in two columns
            seen |= set(words)
            if lang in ("zh", "ko"):   # pinyin initials and jamo: test_cjk_languages checks them
                continue
            if how == "start":
                assert all(w.lower().startswith(sound.lower()) for w in words), (lang, sound)
            else:
                spellings = sound.split("/")
                assert all(any(sp in w.lower() for sp in spellings) for w in words), (lang, sound)
                # a word never holds another column's (longer) sound
                for other in table:
                    theirs = other.split("/")
                    nested = any(o in sp or sp in o for o in theirs for sp in spellings)   # German ch inside sch
                    if other != sound and len(other) > 1 and len(sound) > 1 and not nested:
                        assert not any(any(o in w.lower() for o in theirs) for w in words), (lang, sound, other)


def test_sound_sort_columns_and_bank_match():
    for c in (1, 3, 5, 8, 10):
        sort = phonics.make_sort(mulberry32(c), c, Settings())
        cols = sort["columns"]
        assert len(cols) == (2 if c <= 2 else 3 if c < 8 else 4)
        assert all(len(ws) == (3 if c <= 3 else 4) for _s, _e, ws in cols)
        assert sorted(w for w, _s in sort["bank"]) == sorted(w for _s, _e, ws in cols for w in ws)
        assert all(e not in ws for _s, e, ws in cols)
    assert phonics.stage_for(2) == 0 and phonics.stage_for(5) == 1 and phonics.stage_for(9) == 2
    assert phonics.stage_for(9, Settings(phonics_stage="1")) == 0


def test_sound_sort_answers_and_cut_lines():
    ctx, out = _draw("phonics", 5, 2)
    solved, _ = _draw("phonics", 5, 2, solve=True)
    words = [w for _s, _e, ws in out["columns"] for w in ws]
    assert all(_texts(solved).count(w) == 2 for w in words) and all(_texts(ctx).count(w) == 1 for w in words)
    cut, _ = _draw("phonics", 5, 2, phonics_task="cut")
    assert any(op[0] == "stroke_rect" for op in cut.ops)
    i18n.set_language("fr")
    _ctx, fr = _draw("phonics", 9, 1)
    assert {s for s, _e, _w in fr["columns"]} <= set(phonics.SOUNDS["fr"][2][1])


def test_sound_sort_draws_pictures_it_has():
    assert phonics.picture_of("cat", "en") == "cat" and phonics.picture_of("bateau", "fr") == "boat"
    assert phonics.picture_of("zzz", "en") is None


# --- word of the day ------------------------------------------------------------------------------------------------------

def test_word_of_the_day_typed_or_picked():
    _ctx, out = _draw("wordday", 5, wotd_word="  enormous‮\x00 ")
    assert out["word"] == "enormous"
    assert len(wordday.clean_word("x" * 99)) == wordday.MAX_WORD
    for c, level in ((2, 0), (5, 1), (9, 2)):
        _ctx, out = _draw("wordday", c, 4)
        assert out["word"] in wordday.WORDS["en"][level]
    i18n.set_language("sv")
    assert _draw("wordday", 9, 4)[1]["word"] in wordday.WORDS["sv"][2]


def test_word_of_the_day_boxes():
    assert _draw("wordday", 2)[1]["style"] == "young" and _draw("wordday", 5)[1]["style"] == "all"
    assert _draw("wordday", 9)[1]["style"] == "vocab"
    ctx, out = _draw("wordday", 2, wotd_boxes="vocab", wotd_word="cat")
    assert "draw" not in out["boxes"] and "What it means" in _texts(ctx)
    ctx, _ = _draw("wordday", 9, wotd_boxes="young", wotd_word="cat")
    assert "Draw it" in _texts(ctx) and "Word of the day" in _texts(ctx) and "cat" in _texts(ctx)
    letters = [op for op in ctx.ops if op[0] == "stroke_rect"]
    assert len(letters) >= 3 + 6   # the boxes and a letter box for each of c, a, t


@pytest.mark.parametrize("lang", LANGS)
def test_word_lists_in_each_language(lang):
    assert [len(level) for level in wordday.WORDS[lang]] == [12, 12, 12]
    assert len(blanks.SENTENCES[lang]) == 24 and len(blanks.PLAIN[lang]) == 3
    for sentence in blanks.SENTENCES[lang]:
        before, word, after = blanks.split(sentence)
        assert word and "[" not in before + after and len(sentence) <= blanks.MAX_SENTENCE
    words = [blanks.split(s)[1].lower() for s in blanks.SENTENCES[lang]]
    assert len(set(words)) == len(words)


# --- fill in the blanks ------------------------------------------------------------------------------------------------

def test_blanks_bank_holds_every_answer():
    for c in (1, 5, 8):
        for n in (6, 8, 10, 12):
            sheet = blanks.make_sheet(mulberry32(c), c, Settings(blanks_count=n))
            words = [w for _b, w, _a in sheet["sentences"]]
            assert len(words) == n
            assert {w.lower() for w in words} <= {w.lower() for w in sheet["bank"]}
            assert len(sheet["bank"]) == n + (2 if c >= 7 else 0)
    i18n.set_language("pl")   # a word starting its sentence is in the bank without its capital
    sheet = blanks.make_sheet(mulberry32(1), 5, Settings(blanks_source="custom", blanks_text="[Kot] śpi."))
    assert sheet["bank"] == ["kot"] and sheet["sentences"][0][1] == "Kot"
    i18n.set_language("de")
    assert blanks.make_sheet(mulberry32(1), 5, Settings(blanks_source="custom", blanks_text="[Katze] schläft."))["bank"] == ["Katze"]


def test_blanks_from_your_words_and_sentences():
    sentences, plain = blanks.parse("cat, Sun zzqx; The [dog] barked.\n[ ] nothing; cat")
    assert sentences[0] == "The [cat] sat on the mat." and sentences[1] == "The [sun] is hot today."   # as the sentence writes it
    assert sentences[2] == "My word is [zzqx]." and plain == ["zzqx"] and sentences[3] == "The [dog] barked."
    assert len(sentences) == 4   # "[ ]" has no word, and cat isn't asked twice
    s = Settings(blanks_source="custom", blanks_text="cat, zzqx")
    assert "zzqx" in blanks.note(s) and blanks.note(Settings()) == ""
    assert blanks.note(Settings(blanks_source="custom", blanks_text=" ; ")) != ""
    many = "; ".join(f"I saw [w{k}x] today" for k in range(14))
    assert "8" in blanks.note(Settings(blanks_source="custom", blanks_text=many))
    _ctx, out = _draw("blanks", 5, blanks_source="custom", blanks_text=many)
    assert len(out["sentences"]) == 8
    # control and direction characters go, long words are cut, and nothing typed means Inkline's own
    sentences, _ = blanks.parse("The [d‮og\x07] ran." + "; " + "y" * 50)
    assert sentences[0] == "The [dog] ran." and "y" * 20 + "]" in sentences[1] and "y" * 21 not in sentences[1]
    assert _draw("blanks", 5, blanks_source="custom", blanks_text="")[1]["sentences"]


def test_blanks_gaps_hide_the_word_and_the_answer_page_writes_it():
    ctx, out = _draw("blanks", 5, 2, blanks_bank=False)
    texts = " ".join(_texts(ctx))
    assert not any(re.search(rf"(?<!\w){re.escape(w)}(?!\w)", texts) for w in out["answers"] if len(w) > 3)
    solved, _ = _draw("blanks", 5, 2, solve=True, blanks_bank=False)
    assert all(w in _texts(solved) for w in out["answers"])
    i18n.set_language("fr")
    ctx, out = _draw("blanks", 5, 3, blanks_source="custom", blanks_text="Peux-tu m'[aider] ?")
    assert "m'" in _texts(ctx) and out["answers"] == ["aider"]


# --- settings, the sidebar, the gallery, the command line --------------------------------------------------------------

def test_settings_from_a_file_are_checked():
    s = Settings.from_dict({"bondsTo": "1000", "bondsCount": 7, "bondsStyle": "bar", "phonicsStage": "9",
                            "phonicsTask": "cut", "wotdWord": "w" * 99, "wotdBoxes": "x", "blanksText": "b" * 900,
                            "blanksCount": 12, "blanksBank": "false", "blanksSource": "custom"})
    assert (s.bonds_to, s.bonds_count, s.bonds_style, s.phonics_stage, s.phonics_task) == ("auto", 8, "bar", "auto", "cut")
    assert len(s.wotd_word) == 30 and s.wotd_boxes == "auto" and len(s.blanks_text) == blanks.MAX_TEXT
    assert (s.blanks_count, s.blanks_bank, s.blanks_source) == (12, False, "custom")


@pytest.fixture
def win(tmp_path, monkeypatch):
    monkeypatch.setenv("INKLINE_CONFIG_DIR", str(tmp_path))
    from inkapp.window import Window
    w = Window("6.1.0", remember=False)
    w.show()
    yield w


def _set(w, **kw):
    for key, value in kw.items():
        w.state.update(**{key: value})
        w.sidebar.load()
        w._changed(key)


def test_the_sidebar_shows_each_ones_options(win):
    sb = win.sidebar
    _set(win, gen="bonds")
    assert sb.shown(sb.bonds_opts) and not sb.shown(sb.speed_opts)
    sb.bonds_style.set_value("bar")
    assert win.state.settings.bonds_style == "bar" and win.history.undoText() == "Drawn as"
    sb.bonds_count.set_value(16)
    assert win.state.settings.bonds_count == 16
    assert "100" in sb.complexity_hint.text()
    _set(win, gen="phonics")
    assert sb.shown(sb.phonics_opts) and sb.phonics_note.text().startswith("Sounds: ")
    _set(win, phonics_stage="2")
    assert "sh" in sb.phonics_note.text()
    sb.phonics_task.set_value("cut")
    assert win.state.settings.phonics_task == "cut"
    _set(win, gen="wordday")
    assert sb.shown(sb.wordday_opts) and sb.wotd_word.maxLength() == wordday.MAX_WORD
    sb.wotd_word.setText("enormous")
    assert win.state.settings.wotd_word == "enormous"
    _set(win, gen="blanks")
    assert sb.shown(sb.blanks_opts) and not sb.shown(sb.blanks_text_row) and not sb.shown(sb.blanks_note)
    _set(win, blanks_source="custom")
    assert sb.shown(sb.blanks_text_row) and sb.shown(sb.blanks_note) and sb.blanks_text.maxLength() == blanks.MAX_TEXT
    _set(win, blanks_text="cat, sun")
    assert not sb.shown(sb.blanks_note)
    sb.blanks_bank_check.setChecked(False)
    assert win.state.settings.blanks_bank is False


def test_the_gallery_finds_them():
    from inkapp import layout, sidebar
    descriptions = dict(sidebar.GEN_OPTIONS)
    found = {q: [g for g in NEW if layout.matches(g, q, NAMES, descriptions)]
             for q in ("part-whole", "phonics", "vocabulary", "cloze")}
    assert found == {"part-whole": ["bonds"], "phonics": ["phonics"], "vocabulary": ["wordday"], "cloze": ["blanks"]}
    assert all(any(g in gens for _group, gens in layout.GROUPS) for g in NEW)
    i18n.set_language("de")
    assert [any(layout.matches(g, q, NAMES, descriptions) for g in NEW) for q in ("Laute", "Lückentext", "Wortschatz")] == [True] * 3


def test_the_command_line(tmp_path):
    env = {**__import__("os").environ, "QT_QPA_PLATFORM": "offscreen"}

    def run(*args):
        return subprocess.run([sys.executable, "-m", "inkengine", *args, "--dpi", "150"], cwd=ROOT, env=env, check=True,
                              capture_output=True, text=True)

    def pages(p):
        return int(re.search(rb"/Type\s*/Pages[^>]*?/Count\s+(\d+)", p.read_bytes()).group(1))
    for name, args in (("bonds", ["--bonds-to", "20", "--bonds-style", "bar", "--how-many", "12", "--answers"]),
                       ("phonics", ["--sounds", "2", "--cut", "--lang", "pl", "--answers"]),
                       ("blanks", ["--blank-words", "jump; The [dog] barked.", "--no-word-bank", "--answers"]),
                       ("wordday", ["--day-word", "enormous", "--boxes", "vocab"])):
        out = tmp_path / f"{name}.pdf"
        run(name, *args, "-o", str(out))
        assert pages(out) == (1 if name == "wordday" else 2)
