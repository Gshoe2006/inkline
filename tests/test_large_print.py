"""Page text → Large print: bigger text, bolder lines, fewer and bigger items (inkengine/page.py, LARGE)."""

import pytest

from inkengine import page
from inkengine.canvas import RecordingCanvas
from inkengine.page import (GENERATORS, LARGE, LARGE_LEVEL, LARGE_LINES, Settings, design_box, draw_page, geometry,
                            single_page)

PT = 72


class Boxes(RecordingCanvas):
    """Records where each piece of text lands (drawn straight onto the page, not through a transform)."""

    def __init__(self, *a):
        super().__init__(*a)
        self.texts, self._moved = [], 0

    def translate(self, x, y):
        super().translate(x, y)
        self._moved += 1

    def transform(self, *a):
        super().transform(*a)
        self._moved += 1

    def fill_text(self, text, x, y, max_width=None):
        super().fill_text(text, x, y, max_width)
        if not text.strip() or self._moved:
            return
        w = self.measure_text(text)
        w = min(w, max_width) if max_width else w
        a, fs, base = self.st.text_align, self.st.font_size, self.st.text_baseline
        x0 = x - w if a in ("right", "end") else x - w / 2 if a == "center" else x
        y0 = y - fs * 0.5 if base == "middle" else y if base == "top" else y - fs * 0.8
        self.texts.append((x0, y0, x0 + w, y0 + fs * 0.9, fs, text))


def _draw(gen, c, large_print, **more):
    s = Settings(gen=gen, complexity=c, seed=7, dpi=72, large_print=large_print, **more)
    g = geometry(s)
    ctx = Boxes(g.W, g.H)
    draw_page(ctx, g, single_page(s), s)
    return ctx, g


def _problems(ctx, g):
    """(text off the page or out of the margins, pieces of text drawn over each other)."""
    b, tol = g.box, 2
    out = sum(1 for x0, y0, x1, y1, *_ in ctx.texts if x0 < b.x - tol or x1 > b.x + b.w + tol or y0 < 0 or y1 > g.H)
    t, over = ctx.texts, 0
    for i in range(len(t)):
        for j in range(i + 1, len(t)):
            if min(t[i][2], t[j][2]) - max(t[i][0], t[j][0]) > 3 and min(t[i][3], t[j][3]) - max(t[i][1], t[j][1]) > 3:
                over += 1
    return out, over


def _median_pt(ctx, dpi=72):
    sizes = sorted(fs for *_, fs, text in ctx.texts for _ in text.strip())
    return sizes[len(sizes) // 2] / dpi * PT if sizes else None


@pytest.mark.parametrize("gen", sorted(GENERATORS))
def test_large_print_keeps_every_patterns_text_on_the_page_and_apart(gen):
    for c in (1, 5, 10):
        normal = _problems(*_draw(gen, c, False))
        big = _problems(*_draw(gen, c, True))
        assert big[0] <= normal[0] and big[1] <= normal[1], (gen, c, normal, big)


@pytest.mark.parametrize("gen", sorted(LARGE_LEVEL))
def test_patterns_sized_by_their_cells_get_fewer_bigger_ones(gen):
    """At the most a pattern takes in large print, its main text is about 16 pt (RNIB's large print)."""
    ctx, _g = _draw(gen, 10, True)
    least = page.LARGE_MIN_PT if gen in AT_THE_FLOOR else 15
    assert _median_pt(ctx) >= least, (gen, _median_pt(ctx))


AT_THE_FLOOR = {"nonogram"}   # capped so its clues' digits stay at the floor and apart (most of its text)


@pytest.mark.parametrize("gen", sorted(GENERATORS))
def test_no_text_in_a_large_print_design_is_smaller_than_its_floor(gen):
    """A question's number, a puzzle's caption, a clue's digit: none of a design's text under LARGE_MIN_PT."""
    for c in (1, 5, 10):
        ctx, _g = _draw(gen, c, True)
        small = [(round(fs, 1), text) for *_, fs, text in ctx.texts if fs < page.LARGE_MIN_PT - 0.01]
        assert not small, (gen, c, small[:3])
    ctx, _g = _draw(gen, 5, False)   # and the floor goes with the design: the same page in normal print keeps it
    assert ctx.min_font == 0


@pytest.mark.parametrize("gen", ["calcudoku", "futoshiki", "killer", "numberpath", "skyscrapers"])
def test_a_number_puzzles_rule_goes_on_more_lines_rather_than_being_squeezed(gen):
    def rule_lines(large_print):
        ctx, _g = _draw(gen, 8, large_print)
        first = next(t for t in ctx.texts if t[5].startswith("Write"))
        return [t for t in ctx.texts if abs(t[4] - first[4]) < 0.01 and 0 <= t[1] - first[1] < first[4] * 3]

    big = rule_lines(True)
    assert len(big) >= 2, (gen, big)
    assert len(rule_lines(False)) == 1   # normal print: one line, as it always was


def test_text_from_the_resolution_grows_and_the_page_text_too():
    for gen in ("crossword", "blanks", "cryptogram", "ladder", "clock", "early"):
        small, big = _median_pt(_draw(gen, 5, False)[0]), _median_pt(_draw(gen, 5, True)[0])
        assert big >= small * 1.25 and big >= 15.5, (gen, small, big)
    small, _g = _draw("maze", 5, False, title="Week 3", name_line=True)
    big, _g = _draw("maze", 5, True, title="Week 3", name_line=True)
    size = {t: fs for *_, fs, t in small.texts}, {t: fs for *_, fs, t in big.texts}
    assert size[1]["Week 3"] == pytest.approx(size[0]["Week 3"] * LARGE)


def test_lines_are_bolder_and_the_design_moves_down_for_the_bigger_title():
    s, b = Settings(gen="maze", title="Mazes"), Settings(gen="maze", title="Mazes", large_print=True)
    g = geometry(s)
    assert page.line_width(b, g) == pytest.approx(page.line_width(s, g) * LARGE_LINES)
    spec = single_page(s)
    assert design_box(g, spec, b).y > design_box(g, spec, s).y


def test_the_level_drawn_is_capped_only_with_large_print():
    s = Settings(gen="maths", complexity=10)
    assert page.drawn_level("maths", 10, s) == 10
    assert page.drawn_level("maths", 10, Settings(large_print=True)) == LARGE_LEVEL["maths"]
    assert page.drawn_level("sudoku", 10, Settings(large_print=True)) == 10


def test_a_puzzle_and_its_answer_match_in_large_print():
    """The answer is drawn as the puzzle is: same level, same size of text (draw_design does both)."""
    from inkengine.page import answer_page, PageSpec
    s = Settings(gen="maths", complexity=10, seed=3, dpi=72, large_print=True)
    g = geometry(s)
    puzzle = RecordingCanvas(g.W, g.H)
    draw_page(puzzle, g, single_page(s), s)
    key = RecordingCanvas(g.W, g.H)
    draw_page(key, g, answer_page([PageSpec(gen="maths", seed=3, c=10, label="Maths")]), s)
    texts = lambda ctx: {op[1] for op in ctx.ops if op[0] == "text"}
    sums = {t for t in texts(puzzle) if "+" in t or "−" in t}
    assert sums and sums & texts(key)   # the answer page shows the same sums


def test_a_file_reads_it_as_the_other_switches():
    for v in ("yes", "false", 0, True, None):
        assert Settings.from_dict({"large_print": v}).large_print == Settings.from_dict({"easy_read": v}).easy_read
    assert Settings.from_dict({}).large_print is False


def test_unscrambles_letters_stay_big_with_two_columns_of_words():
    """From complexity 6 the words go in two columns; their answer lines go under the letters there, so the letters
    stay as big as with one column (they were about 7 pt with the lines beside them)."""
    for c in range(1, 11):
        ctx, _g = _draw("scramble", c, False)
        letters = [fs for *_, fs, text in ctx.texts if len(text) == 1 and text.isalpha()]
        assert min(letters) >= 15, (c, min(letters))
