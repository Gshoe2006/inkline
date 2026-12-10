"""inkline.py --benchmark (inkapp/benchmark.py) and the CI summary (packaging/benchmark_summary.py), kept small."""

import json
import os
import sys

from inkapp import benchmark

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "packaging"))
import benchmark_summary  # noqa: E402


def _small():
    return benchmark.run(runs=1, dpi=36, patterns=["maze", "contour"], photo_styles=["fs"], booklet_pages=2,
                         startup=False, log=lambda *_a: None)


def test_run_times_each_item():
    r = _small()
    names = [x["name"] for x in r["results"]]
    assert names == ["page: blank sheet (fill + PNG only)", "page: maze", "pdf: maze", "page: contour", "pdf: contour",
                     "photo: fs", "booklet: 2 pages of sudoku (PDF)"]
    for x in r["results"]:
        assert x["seconds"] > 0 and len(x["runs"]) == 1
    m = r["machine"]
    assert m["cpu_count"] and m["python"] and m["qt"] and isinstance(m["inkline_fast"], bool)
    assert r["settings"]["dpi"] == 36
    json.dumps(r)   # it can be written out


def test_table_slowest_first():
    r = {"results": [{"name": "a", "seconds": 0.1, "runs": [0.1]}, {"name": "b", "seconds": 2.5, "runs": [2.5]}]}
    lines = benchmark.table(r).splitlines()
    assert lines[2].startswith("b ") and lines[3].startswith("a ")
    assert "2.600" in lines[-1]


def test_median_time():
    med, times = benchmark.median_time(lambda: None, 3)
    assert len(times) == 3 and med == sorted(times)[1]


def test_made_up_photo():
    p = benchmark.made_up_photo(40, 30)
    assert (p.image.width(), p.image.height()) == (40, 30)


def test_main_writes_json(tmp_path):
    out = tmp_path / "b.json"
    assert benchmark.main([str(out), "--runs", "1", "--dpi", "36", "--patterns", "maze", "--no-startup"]) == 0
    r = json.loads(out.read_text())
    assert "page: maze" in {x["name"] for x in r["results"]}


def test_startup_times():
    t = benchmark.startup_times(1)
    assert list(t) == benchmark.STARTUP_ITEMS and all(len(v) == 1 and v[0] > 0 for v in t.values())


def test_the_startup_run_lets_the_window_finish_before_exiting():
    """A start-up run that exits while the first preview is drawing on its worker thread can abort ("terminate called
    without an active exception", on a busy CI runner): after the timings it waits for the preview and closes the
    window. Run here, nothing but the main thread is left at the end."""
    import os
    import subprocess
    import sys
    import tempfile
    script = benchmark._STARTUP + "\nimport threading\nprint('LEFT', len(threading.enumerate()), win.preview_settled)\n"
    with tempfile.TemporaryDirectory() as cfg:
        r = subprocess.run([sys.executable, "-c", script, benchmark.HERE], capture_output=True, text=True, timeout=300,
                           env=dict(os.environ, QT_QPA_PLATFORM="offscreen", INKLINE_CONFIG_DIR=cfg))
    assert r.returncode == 0, r.stderr[-500:]
    assert "LEFT 1 True" in r.stdout


def test_summary(tmp_path):
    def rep(system, items):
        return {"machine": {"platform": system, "machine": "x86_64", "cpu_count": 4, "python": "3.12", "qt": "6.12.0",
                            "inkline_fast": False},
                "settings": {"dpi": 300}, "results": [{"name": k, "seconds": v, "runs": [v]} for k, v in items]}
    d = tmp_path / "benchmark-ubuntu-latest"
    d.mkdir()
    (d / "benchmark-ubuntu-latest.json").write_text(json.dumps(rep("Linux", [("page: maze", 0.3), ("photo: fs", 1.5)])))
    (tmp_path / "benchmark-windows-latest.json").write_text(json.dumps(rep("Windows", [("page: maze", 0.4)])))
    files = benchmark_summary.find([str(tmp_path)])
    assert [benchmark_summary.label(f) for f in files] == ["ubuntu-latest", "windows-latest"]
    md = benchmark_summary.markdown([(benchmark_summary.label(f), json.loads(open(f).read())) for f in files])
    assert "| item | ubuntu-latest | windows-latest |" in md
    lines = md.splitlines()
    assert lines.index("| photo: fs | 1.500 | - |") < lines.index("| page: maze | 0.300 | 0.400 |")   # slowest first
    assert "| **total** | **1.80** | **0.40** |" in md
    assert benchmark_summary.markdown([]).startswith("## Benchmark")
    assert "Bulk work" not in md   # no --bulk rows, no table for them


def test_bulk_items():
    """--bulk: class sets (PDF, unpainted, a copy's preview), booklets and packs (PDF, unpainted), and the split; the
    summary puts them in a table of their own, out of the total."""
    r = benchmark.run(runs=1, dpi=36, patterns=["maze"], photo_styles=[], booklet_pages=0, startup=False, pdf=False,
                      log=lambda *_a: None, bulk=True,
                      bulk_options={"gens": ["maze"], "complexities": (5,), "copies": 2, "book_pages": 3, "ages": ("7-9",),
                                    "split": ["contour"]})
    names = [x["name"] for x in r["results"]]
    assert names[2:] == ["class set: 2 maze c5 (PDF)", "class set: 2 maze c5, unpainted",
                         "class set: 2 maze c5, preview of one copy",
                         "booklet: 3 mixed puzzles c10 + answers (PDF)", "booklet: 3 mixed puzzles c10 + answers, unpainted",
                         "booklet: 3 sudoku c10 + answers (PDF)", "booklet: 3 sudoku c10 + answers, unpainted",
                         "pack: ages 7-9 (PDF)", "pack: ages 7-9, unpainted",
                         "split: contour, Python (unpainted)", "split: contour, Qt painting + PNG (page less Python)"]
    assert {x["group"] for x in r["results"][2:]} == {"classset", "bulkbook", "pack", "split"}
    assert all(x["seconds"] >= 0 and len(x["runs"]) == 1 for x in r["results"]) and r["settings"]["bulk"]
    md = benchmark_summary.markdown([("here", r)])
    main, bulk = md.split("### Bulk work")
    assert "| page: maze |" in main and "class set" not in main and "| class set: 2 maze c5 (PDF) |" in bulk
    small = sum(x["seconds"] for x in r["results"][:2])
    assert f"| **total** | **{small:.2f}** |" in main and "**total**" not in bulk


def test_bulk_jobs_are_what_print_makes():
    jobs = {name: (j, shown) for name, _g, _s, j, shown in benchmark.bulk_jobs(dpi=36, gens=["sudoku"], complexities=(10,))}
    j, shown = jobs["class set: 30 sudoku c10"]
    assert j.count == 30 and j.label == "copies" and shown.class_set.count == 30 and shown.copy == 7
    j, _ = jobs["booklet: 40 sudoku c10 + answers"]
    assert j.count == 1 + 40 + 10   # the cover, the pages and their answers, four to a page
    j, _ = jobs["booklet: 40 mixed puzzles c10 + answers"]
    assert j.count > 41
    assert jobs["pack: ages 10+"][0].count > 5


def test_null_canvas_paints_nothing():
    c = benchmark.null_canvas(10, 10)
    c.begin_path()
    c.rect(0, 0, 5, 5)
    c.stroke()
    c.fill_text("x", 1, 1)
    c.translate(1, 1)
    assert c.path and c.width == 10 and type(c) is type(benchmark.null_canvas(1, 1))
