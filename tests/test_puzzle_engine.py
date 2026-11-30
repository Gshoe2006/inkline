"""Puzzle engine 2 (inkengine/engine.py; docs/performance.md, "Puzzle engine 2").

- Every seed gives the same puzzle every time, in any process, whatever Python's hash seed: golden digests of engine 2
  (kakuro's new; nonogram's and the maze walk's the same as engine 1, which the JavaScript recordings check too).
- The Rust module (rust/inkline_fast) and the Python fallback make exactly the same puzzles, drawing the same random
  numbers, on many seeds at every complexity (skipped when the module isn't installed, or is an older build).
- Which engine a design uses: new designs 2; projects, templates and remembered settings without one 1; presets
  never carry one; New design moves to 2; a booklet, its answer pages and a class set all use the page's engine.
- A loose guard on speed.

Digests are a SHA-256 over the puzzles of a run of seeds at one complexity (everything the maker returns, then the
next random number), cut to 16 hex digits; test_puzzle_speed.py has engine 1's.
"""

import hashlib
import json
import os
import subprocess
import sys
import time

import pytest

from inkengine import engine, fast, rng
from inkengine.page import Settings
from inkengine.patterns import kakuro, logic, maze, nonogram, sudoku
from inkengine.rng import mulberry32, pick

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

KAKURO_2 = {1: "4ff7de4a3e19f1b2", 2: "c387d2b415058758", 3: "e5948008cf41a03e", 4: "36c7c85f88e8affd",
            5: "77c66a45496ce8d2", 6: "e4469c0866134192", 7: "f38cb855903086b7", 8: "5fee67da30562168",
            9: "73c96289b6fb89f8", 10: "cc127cdcb55c9068"}   # 12 seeds each
NONOGRAM = {1: "91f974155baa054c", 2: "d15ee50dd5de91d8", 3: "7d3cfe6f5cca1042", 4: "a426796817ba35dd",
            5: "d8964e354f7fd32c", 6: "bb0582912d52d231", 7: "79d54b4cfab2d9c6", 8: "684054d7394c7465",
            9: "28b5617f27035de3", 10: "badfff0cd7e6780d"}   # 12 seeds each
MAZE = {1: "55476acc087d32ca", 2: "e7736a095634dd6e", 3: "504ae7856dc86e83", 4: "6daae4feae35050b",
        5: "7aeace9fc7616265", 6: "899ef5b9db0513e5", 7: "5838f6d1608ef119", 8: "239f8a569700f82a",
        9: "39a763af4e171abe", 10: "454e23b401699443"}       # 6 walks each

HAVE = {name: fast.fn(name) is not None for name in
        ("mulberry32_draws", "kakuro_make", "sudoku_make", "nonogram_make", "nonogram_solve", "logic_search",
         "logic_deduce", "maze_carve")}


def needs(name):
    return pytest.mark.skipif(not HAVE[name], reason=f"inkline_fast isn't installed, or has no {name}")


def _seed(i, c):
    return (i * 2654435761 + c) & 0xFFFFFFFF


def _kakuro(seed, c):
    rnd = mulberry32(seed)
    white, runs, val, given, N = kakuro.make_kakuro(rnd, c, 2)
    return repr((white, runs, list(val.items()), list(given.items()), N, rnd()))


def _nonogram(seed, c):
    rnd = mulberry32(seed)
    return repr(nonogram.make_nonogram(rnd, c)) + repr(rnd())


def _walk(seed, c):
    rnd = mulberry32(seed)
    cols, rows = 8 + c * 5, 10 + c * 6
    E, S, seen, parent = maze._carve(rnd, cols, rows, 0, lambda i: 0 <= i < cols * rows)
    return repr((bytes(E), bytes(S), bytes(seen), parent, rnd()))


def _digest(make, c, seeds):
    rng.forget_remembered()   # made afresh, not found again
    h = hashlib.sha256()
    for i in range(seeds):
        h.update(make(_seed(i, c), c).encode())
    return h.hexdigest()[:16]


def _paths(monkeypatch, module, attr, fast_too):
    """Run module's maker in Python (its Rust function set aside), or in Rust (skipped if there's none)."""
    if fast_too:
        if getattr(module, attr) is None:
            pytest.skip("inkline_fast isn't installed, or is an older build")
    else:
        monkeypatch.setattr(module, attr, None)


# --- golden digests: the same puzzles every time, in Python and in Rust ---------------------------------------------

@pytest.mark.parametrize("fast_too", [False, True])
@pytest.mark.parametrize("c", range(1, 11))
def test_kakuro_engine_2_digests(monkeypatch, c, fast_too):
    _paths(monkeypatch, kakuro, "_fast_make", fast_too)
    assert _digest(_kakuro, c, 12) == KAKURO_2[c]


@pytest.mark.parametrize("fast_too", [False, True])
@pytest.mark.parametrize("c", range(1, 11))
def test_nonogram_digests(monkeypatch, c, fast_too):
    _paths(monkeypatch, nonogram, "_fast_make", fast_too)
    if not fast_too:
        monkeypatch.setattr(nonogram, "_fast_solve", None)
    assert _digest(_nonogram, c, 12) == NONOGRAM[c]


@pytest.mark.parametrize("fast_too", [False, True])
@pytest.mark.parametrize("c", range(1, 11))
def test_maze_walk_digests(monkeypatch, c, fast_too):
    _paths(monkeypatch, maze, "_fast_carve", fast_too)
    assert _digest(_walk, c, 6) == MAZE[c]


_IN_ANOTHER_PROCESS = """
import hashlib, sys
sys.path.insert(0, {root!r})
from inkengine.rng import mulberry32, pick
from inkengine.patterns import kakuro
h = hashlib.sha256()
for i in range(12):
    rnd = mulberry32((i * 2654435761 + 7) & 0xFFFFFFFF)
    white, runs, val, given, N = kakuro.make_kakuro(rnd, 7, 2)
    h.update(repr((white, runs, list(val.items()), list(given.items()), N, rnd())).encode())
print(h.hexdigest()[:16])
"""


@pytest.mark.parametrize("hash_seed", ["0", "4242"])
def test_engine_2_doesnt_depend_on_the_hash_seed(hash_seed):
    """Another Python process, with another string-hash seed and without the Rust module, makes the same kakuros."""
    env = {**os.environ, "PYTHONHASHSEED": hash_seed, "INKLINE_NO_FAST": "1"}
    out = subprocess.run([sys.executable, "-c", _IN_ANOTHER_PROCESS.format(root=ROOT)], env=env, capture_output=True,
                         text=True, timeout=300, check=True)
    assert out.stdout.strip() == KAKURO_2[7]


def test_engine_1_is_kept():
    """Engine 1 is 6.6's maker, unchanged (its digests are test_puzzle_speed.py's); engine 2 keeps its layout and
    filling and only chooses starters in another order, so the two differ in their starters."""
    differ = 0
    for seed in range(12):
        a, b = kakuro.make_kakuro(mulberry32(seed), 8, 1), kakuro.make_kakuro(mulberry32(seed), 8, 2)
        assert a[0] == b[0] and a[1] == b[1] and a[2] == b[2]   # the same layout, clues and filling
        differ += a[3] != b[3]
    assert differ >= 6


# --- Rust and Python make the same puzzles ---------------------------------------------------------------------------

@needs("mulberry32_draws")
@pytest.mark.parametrize("seed", [0, 1, 20261117, 0x7FFFFFFF, 0xFFFFFFFF])
def test_the_same_random_numbers_in_rust(seed):
    draws, state = fast.inkline_fast.mulberry32_draws(seed, 2000)
    rnd = mulberry32(seed)
    assert draws == [rnd() for _ in range(2000)] and state == rng.state(rnd)


def test_state_and_set_state():
    rnd = mulberry32(5)
    rnd()
    st = rng.state(rnd)
    nxt = rnd()
    rng.set_state(rnd, st)
    assert rnd() == nxt and rng.state(lambda: 0.5) is None


@needs("kakuro_make")
def test_kakuro_rust_and_python_identical():
    for c in range(1, 11):
        for i in range(25):
            seed = _seed(i, c) ^ 0x5EED
            rnd = mulberry32(seed)
            slow = kakuro._make2_py(rnd, c)
            st, *quick = fast.inkline_fast.kakuro_make(seed, c)
            assert [quick[0], quick[1], quick[2], list(quick[3]), quick[4]] == list(slow), (c, seed)
            assert st == rng.state(rnd)


@needs("kakuro_make")
def test_kakuro_through_make_kakuro_identical(monkeypatch):
    rng.forget_remembered()
    quick = [kakuro.make_kakuro(mulberry32(s), c) for s in range(5) for c in (2, 9)]
    monkeypatch.setattr(kakuro, "_fast_make", None)
    rng.forget_remembered()
    assert [kakuro.make_kakuro(mulberry32(s), c) for s in range(5) for c in (2, 9)] == quick


@needs("sudoku_make")
def test_sudoku_rust_and_python_identical(monkeypatch):
    for c in range(1, 11):
        for i in range(20):
            seed = _seed(i, c) ^ 0xABC
            rng.forget_remembered()
            r = mulberry32(seed)
            quick = sudoku.make_sudoku(r, c), r()
            with monkeypatch.context() as m:
                m.setattr(sudoku, "_fast_make", None)
                m.setattr(sudoku, "_fast_count", None)
                rng.forget_remembered()
                r = mulberry32(seed)
                slow = sudoku.make_sudoku(r, c), r()
            assert quick == slow, (c, seed)


@needs("nonogram_make")
def test_nonogram_rust_and_python_identical(monkeypatch):
    for c in range(1, 11):
        for i in range(15):
            seed = _seed(i, c) ^ 0x404
            rng.forget_remembered()
            r = mulberry32(seed)
            quick = nonogram.make_nonogram(r, c), r()
            with monkeypatch.context() as m:
                m.setattr(nonogram, "_fast_make", None)
                m.setattr(nonogram, "_fast_solve", None)
                rng.forget_remembered()
                r = mulberry32(seed)
                slow = nonogram.make_nonogram(r, c), r()
            assert quick == slow, (c, seed)


@needs("nonogram_solve")
def test_nonogram_solver_identical(monkeypatch):
    """Pictures that solve, that don't, clues that can't be (another picture's columns), and squares known to start."""
    quick_solve = nonogram._fast_solve
    rnd = mulberry32(77)
    checked = 0
    for k in range(300):
        w, h = 1 + pick(rnd, 14), 1 + pick(rnd, 14)
        pic = [1 if rnd() < 0.3 + 0.4 * rnd() else 0 for _ in range(w * h)]
        rows, cols = nonogram.clues(pic, w, h)
        if k % 5 == 0:   # clues of another picture: often impossible
            other = [1 - x if rnd() < 0.2 else x for x in pic]
            cols = nonogram.clues(other, w, h)[1]
        start = None
        if k % 3 == 0:
            start = [pic[i] if rnd() < 0.15 else (1 - pic[i] if rnd() < 0.03 else -1) for i in range(w * h)]
        with monkeypatch.context() as m:
            m.setattr(nonogram, "_fast_solve", None)
            slow = nonogram.solve(rows, cols, start)
        assert quick_solve(rows, cols, start) == slow, k
        checked += slow is not None
    assert 50 < checked < 300


@needs("logic_search")
def test_logic_rust_and_python_identical(monkeypatch):
    from inkengine import i18n
    for lang in ("en", "pl"):
        monkeypatch.setattr(i18n, "LANG", lang)
        for c in range(1, 11):
            for i in range(12):
                seed = _seed(i, c) ^ 0x1061C
                rng.forget_remembered()
                r = mulberry32(seed)
                quick = logic.make_puzzle(r, c), r()
                with monkeypatch.context() as m:
                    m.setattr(logic, "_fast_search", None)
                    rng.forget_remembered()
                    r = mulberry32(seed)
                    slow = logic.make_puzzle(r, c), r()
                assert quick == slow, (lang, c, seed)


def _cells(g, n):
    if g is None:
        return None
    to = {True: 1, False: 0, None: -1}
    return g.solved(), [[to[v] for row in g.cells[p] for v in row] for p in ((0, 1), (0, 2), (1, 2))]


@needs("logic_deduce")
def test_logic_deduce_identical():
    """Clue lists as made, cut short, reversed, with a clue said the wrong way round, and at random (contradictions
    and all)."""
    rnd = mulberry32(31)
    for c in (1, 4, 6, 9, 10):
        n = logic.size_for(c)
        for s in range(6):
            cl = logic.make_puzzle(mulberry32(s * 31 + c), c)["clues"]
            for k in range(len(cl) + 1):
                for clues in (cl[:k], cl[::-1][:k], cl[:k] + [(not y, x, i, yy, j) for y, x, i, yy, j in cl[k:k + 1]]):
                    got = fast.inkline_fast.logic_deduce(n, clues)
                    assert (None if got is None else (got[0], [list(p) for p in got[1]])) == \
                        _cells(logic.deduce(n, clues), n)
        for _t in range(60):
            clues = []
            for _k in range(pick(rnd, 3 * n * n)):
                x, y = [(0, 1), (0, 2), (1, 2), (2, 1), (1, 0), (2, 0)][pick(rnd, 6)]
                clues.append((rnd() < 0.3, x, pick(rnd, n), y, pick(rnd, n)))
            got = fast.inkline_fast.logic_deduce(n, clues)
            assert (None if got is None else (got[0], [list(p) for p in got[1]])) == _cells(logic.deduce(n, clues), n)


@needs("maze_carve")
def test_maze_walk_identical_in_shapes(monkeypatch):
    rnd = mulberry32(9)
    for k in range(40):
        cols, rows = 2 + pick(rnd, 40), 2 + pick(rnd, 40)
        N = cols * rows
        mask = bytearray(1 if rnd() < 0.75 else 0 for _ in range(N)) if k % 2 else None
        start = pick(rnd, N)
        if mask is not None:
            mask[start] = 1
        inside = (lambda i: 0 <= i < N) if mask is None else (lambda i: 0 <= i < N and mask[i])
        seed = _seed(k, 3)
        r = mulberry32(seed)
        quick = maze._carve(r, cols, rows, start, inside, mask), r()
        with monkeypatch.context() as m:
            m.setattr(maze, "_fast_carve", None)
            r = mulberry32(seed)
            slow = maze._carve(r, cols, rows, start, inside, mask), r()
        assert quick == slow, k


# --- which engine a design uses --------------------------------------------------------------------------------------

def test_settings_engine_defaults_and_files():
    assert engine.CURRENT == 2 and Settings().engine == 2
    assert Settings.from_dict({}).engine == 1                       # saved before 7.0
    assert Settings.from_dict({"gen": "kakuro", "seed": 5}).engine == 1
    assert Settings.from_dict({"engine": 2}).engine == 2
    assert Settings.from_dict({"engine": "2"}).engine == 2
    assert Settings.from_dict({"engine": 9}).engine == 2            # a newer engine: this Inkline's newest
    assert Settings.from_dict({"engine": 0}).engine == 1
    for s in (Settings(), Settings(engine=1)):
        assert Settings.from_dict(json.loads(json.dumps(s.to_dict()))) == s
    assert engine.of(None) == 2 and engine.of(Settings(engine=1)) == 1 and engine.of(Settings(engine=7)) == 2


def test_projects_keep_their_engine(tmp_path):
    from inkapp import project
    from inkapp.state import State
    for e in (1, 2):
        st = State(Settings(gen="kakuro", seed=3, engine=e))
        path = str(tmp_path / f"p{e}.inkline")
        project.save(path, st, "7.0.0")
        assert project.load(path).settings.engine == e
    old = project.to_json(State(Settings(gen="kakuro", seed=3)), "6.6.0")
    del old["settings"]["engine"]   # as 6.6 wrote it
    assert project.from_json(old).settings.engine == 1
    assert State().settings.engine == 2   # a new design


def test_templates_keep_their_engine(tmp_path):
    from inkapp import template
    new = template.loads(json.dumps(template.to_json(Settings(gen="kakuro", seed=4), "Kakuro")))
    assert new.settings["engine"] == 2 and "engine" not in new.preset()
    old = template.to_json(Settings(gen="kakuro", seed=4), "Kakuro", version="6.6.0")
    del old["settings"]["engine"]
    t = template.loads(json.dumps(old))
    assert t.settings["engine"] == 1                                         # as the teacher who made it saw it
    assert template.apply(Settings(engine=2), t).engine == 1
    future = template.to_json(Settings(gen="kakuro"), "Kakuro")
    future["settings"]["engine"] = 3
    assert template.loads(json.dumps(future)).settings["engine"] == 2
    for bad in ("2", True, 0, None):
        future["settings"]["engine"] = bad
        with pytest.raises(template.TemplateError):
            template.loads(json.dumps(future))


def test_presets_never_carry_the_engine():
    from inkapp.state import BUILTIN_PRESETS, State
    st = State(Settings(gen="maze", engine=1))
    assert "engine" not in st.preset_values()
    assert all("engine" not in p for p in BUILTIN_PRESETS.values())
    for name in ("Kakuro booklet with answers", "Start fresh (defaults)"):
        st.apply_preset(BUILTIN_PRESETS[name])
        assert st.settings.engine == 1   # the design number and its engine stay as they were


def test_new_design_moves_to_engine_2(tmp_path, monkeypatch):
    monkeypatch.setenv("INKLINE_CONFIG_DIR", str(tmp_path))
    from inkapp.window import Window
    w = Window("7.0.0", remember=False)
    w.state.update(gen="kakuro", engine=1, seed=5)
    w.new_design()
    assert w.state.settings.engine == 2 and w.state.settings.seed != 5
    w.state.update(engine=1)
    candidate, chosen, _what = w.design_options()
    assert candidate(77)[0].engine == 2   # More designs… shows them as they'd be made
    chosen(77)
    assert (w.state.settings.seed, w.state.settings.engine) == (77, 2)
    w.state.update(booklet=True, engine=1, page_list=[{"gen": "kakuro", "seed": 1}, {"gen": "kakuro", "seed": 2}])
    w.new_design()   # one page of a booklet built page by page: the booklet keeps its engine (its other pages)
    assert w.state.settings.engine == 1 and w.state.settings.page_list[0]["seed"] != 1
    w.deleteLater()


@pytest.mark.parametrize("eng", [1, 2])
def test_booklets_answers_and_class_sets_use_the_pages_engine(monkeypatch, eng):
    from inkapp import jobs
    from inkapp.benchmark import null_canvas
    from inkapp.state import State
    seen = []
    real = kakuro.make_kakuro

    def spy(rnd, c, e=engine.CURRENT):
        seen.append(e)
        return real(rnd, c, e)
    monkeypatch.setattr(kakuro, "make_kakuro", spy)
    booklet = Settings(gen="kakuro", booklet=True, key=True, pages=3, dpi=36, engine=eng)
    single = Settings(gen="kakuro", key=True, dpi=36, engine=eng)
    for j in (jobs.job(State(booklet)), jobs.job(State(single), copies=3, vary=True, answers=True)):
        for i in range(j.count):
            j.draw(null_canvas(j.geometry.W, j.geometry.H), i)
    assert len(seen) >= 12 and set(seen) == {eng}   # (a class set's copies are the second job: copies with vary)


# --- speed ----------------------------------------------------------------------------------------------------------

@needs("kakuro_make")
def test_thirty_hard_kakuros_are_quick_with_rust():
    rng.forget_remembered()
    t = time.perf_counter()
    for k in range(30):
        kakuro.make_kakuro(mulberry32((20261117 + k * 7919) & 0xFFFFFFFF), 10, 2)
    assert time.perf_counter() - t < 1.0   # about 0.06 s; loose, for slow CI machines


def test_engine_2_in_python_is_no_slower_than_engine_1(monkeypatch):
    monkeypatch.setattr(kakuro, "_fast_make", None)
    seeds = [(20261117 + k * 7919) & 0xFFFFFFFF for k in range(8)]
    t = time.perf_counter()
    for s in seeds:
        kakuro._make2(mulberry32(s), 10)
    two = time.perf_counter() - t
    t = time.perf_counter()
    for s in seeds:
        kakuro._make1(mulberry32(s), 10)
    one = time.perf_counter() - t
    assert two < one * 2 + 0.5   # about 0.8 of engine 1's; loose
