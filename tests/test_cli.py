"""inkline make / inkline list: Inkline without its window (inkapp/cli.py)."""

import json
import os
import subprocess
import sys

import pytest

from inkapp import cli, classset, project
from inkapp.state import State
from inkengine import ages
from inkengine.page import Settings

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def args(*argv):
    return cli.parser().parse_args(["make", *argv])


def built(*argv):
    warnings = []
    state, cs = cli.build(args(*argv, "-o", "x.pdf"), warnings.append)
    return state.settings, cs, warnings


def test_a_pattern_at_an_age_is_set_as_age_on_create_sets_it():
    s, cs, _w = built("sudoku", "--age", "4-6", "--seed", "9")
    assert (s.gen, s.seed, s.age) == ("sudoku", 9, "4-6")
    assert s.complexity == ages.COMPLEXITY["sudoku"]["4-6"]
    assert s.weight == ages.EXTRAS["4-6"]["weight"]
    assert cs == {"copies": 1, "vary": True, "answers": False, "names": [], "levels": [], "answer_book": False}
    s, _cs, _w = built("sudoku", "--age", "4-6", "--complexity", "8")
    assert s.complexity == 8                                   # what the command says wins over the age


def test_names_make_a_class_set_with_the_name_line_on_and_each_childs_level():
    s, cs, _w = built("maths", "--names", "Ava, Ben (4-6); Cara (10+)")
    assert s.name_line and cs["copies"] == 3
    assert cs["names"] == ["Ava", "Ben", "Cara"] and cs["levels"] == ["", "4-6", "10+"]


def test_names_from_a_file(tmp_path):
    f = tmp_path / "class.txt"
    f.write_text("﻿Ava\nBen (7-9)\n\n", encoding="utf-8")   # a byte-order mark, as Notepad saves
    _s, cs, _w = built("maths", "--names-file", str(f))
    assert cs["names"] == ["Ava", "Ben"] and cs["levels"] == ["", "7-9"]


def test_set_checks_each_setting_as_a_file_would():
    s, _cs, warnings = built("maths", "--set", "maths_kind=times", "--set", "complexity=99", "--set", "title=Week 3")
    assert (s.maths_kind, s.complexity, s.title) == ("times", 10, "Week 3")
    assert warnings == ["--set complexity=99: not allowed, so complexity is 10"]
    _s, _cs, warnings = built("maths", "--set", "maths_kind=nope")
    assert warnings == ['--set maths_kind=nope: not allowed, so maths_kind is "add"']
    with pytest.raises(cli.CliError, match="no setting 'wibble'"):
        built("maths", "--set", "wibble=1")
    with pytest.raises(cli.CliError, match="KEY=VALUE"):
        built("maths", "--set", "maths_kind")


def test_a_template_takes_the_seed_asked_for_and_your_words_on_every_page():
    a, _cs, _w = built("--template", "spelling-week", "--seed", "3")
    b, _cs, _w = built("--template", "spelling-week", "--seed", "3")
    c, _cs, _w = built("--template", "spelling-week", "--seed", "4")
    assert a == b and a.booklet and a.page_list
    assert all(q["seed"] == (p["seed"] + 1) & 0xFFFFFFFF for p, q in zip(a.page_list, c.page_list))   # all moved
    s, _cs, _w = built("--template", "spelling-week", "--words", "because, friend")
    for p in s.page_list:
        if p["gen"] in cli.WORDY:
            assert (p["ws_theme"], p["ws_words"]) == ("custom", "because, friend"), p
        if p["gen"] == "trace":
            assert p["trace_text"] == "because, friend"
    with pytest.raises(cli.CliError, match="no template 'nothing'"):
        built("--template", "nothing")


def test_a_pack_and_a_term():
    s, _cs, _w = built("--pack", "spelling", "--words", "cat, hat; sun, run", "--weeks", "2", "--age", "4-6",
                       "--seed", "4")
    assert s.booklet and len(s.page_list) == 10 and s.pack_weeks == 2
    s, _cs, _w = built("--pack", "animals", "--seed", "4")
    assert len(s.page_list) == 5


def test_jobs_are_what_save_pdf_makes():
    j = cli.make_job(*cli.build(args("sudoku", "--copies", "5", "--answers", "--seed", "1", "-o", "x.pdf")))
    assert (j.label, j.count, j.answers) == ("copies", 7, 2)   # five copies, their answers four to a page
    assert cli.describe(j) == "5 copies and 2 answer pages"
    j = cli.make_job(*cli.build(args("sudoku", "--answers", "--seed", "1", "-o", "x.pdf")))
    assert (j.count, cli.describe(j)) == (2, "a page and its answer page")
    j = cli.make_job(*cli.build(args("--template", "puzzle-booklet", "--copies", "3", "--answer-book", "-o", "x.pdf")))
    assert j.label == "booklets" and j.copies == 3 and j.answers > 0
    j = cli.make_job(*cli.build(args("maze", "--booklet", "4", "--fold", "-o", "x.pdf")))
    assert j.duplex and cli.describe(j).startswith("a fold-and-staple booklet")
    state, cs = cli.build(args("maze", "--booklet", "4", "-o", "x.pdf"))
    assert cli.make_job(state, cs, "cover, 2").count == 2
    with pytest.raises(cli.CliError, match="--pages"):
        cli.make_job(state, cs, "99")


def test_a_project_keeps_its_class_set_unless_the_command_gives_one(tmp_path):
    path = tmp_path / "class.inkline"
    st = State(settings=Settings(gen="maths", seed=11, name_line=True))
    path.write_text(json.dumps(project.to_json(st, "test", project.class_set_json(
        {"copies": 2, "names": "Ava, Ben (4-6)", "vary": True, "answers": True}))), encoding="utf-8")
    s, cs, _w = built("--project", str(path))
    assert s.seed == 11 and cs["names"] == ["Ava", "Ben"] and cs["levels"] == ["", "4-6"] and cs["answers"]
    _s, cs, _w = built("--project", str(path), "--copies", "4")
    assert cs["copies"] == 4 and cs["names"] == []
    with pytest.raises(cli.CliError, match="couldn't read"):
        built("--project", str(tmp_path / "missing.inkline"))


def test_main_writes_the_files_and_says_what(tmp_path, capsys):
    pdf = tmp_path / "out.pdf"
    assert cli.main(["make", "sudoku", "--copies", "2", "--seed", "5", "--set", "dpi=72", "--lang", "en",
                     "-o", str(pdf)]) == 0
    assert pdf.read_bytes().startswith(b"%PDF")
    assert f"wrote {pdf}: 2 copies (seed 5)" in capsys.readouterr().out
    png = tmp_path / "page.png"
    assert cli.main(["make", "clock", "--goal", "us", "--set", "dpi=72", "-o", str(png)]) == 0
    assert png.read_bytes().startswith(b"\x89PNG")
    assert cli.main(["make", "clock", "--copies", "3", "-o", str(tmp_path / "x.png")]) == 1
    assert "PNG saves one page" in capsys.readouterr().err
    assert cli.main(["make", "nosuch", "-o", str(pdf)]) == 1
    assert cli.main(["make", "maze", "-o", str(tmp_path / "x.doc")]) == 1


def test_mistakes_in_the_command_are_usage_errors():
    for argv in (["make", "maze", "--template", "spelling-week", "-o", "x.pdf"], ["make", "maze", "--weeks", "2", "-o", "x.pdf"],
                 ["make", "--pack", "nope", "-o", "x.pdf"], ["make", "maze"], ["make", "maze", "--answers", "--no-answers", "-o", "x.pdf"]):
        with pytest.raises(SystemExit) as e:
            cli.main(argv)
        assert e.value.code == 2, argv


def test_list(capsys):
    assert cli.main(["list", "patterns"]) == 0
    out = capsys.readouterr().out
    assert "  sudoku " in out and "  maze " in out
    cli.main(["list", "templates"])
    assert capsys.readouterr().out.startswith("spelling-week ")
    cli.main(["list", "settings"])
    out = capsys.readouterr().out
    assert 'curriculum = "" ("", "england", "us")' in out and "complexity = 5 (1 to 10)" in out
    assert "page_list" not in out


def test_inkline_py_runs_the_command_without_a_window(tmp_path):
    env = {**os.environ, "QT_QPA_PLATFORM": "offscreen"}
    r = subprocess.run([sys.executable, os.path.join(ROOT, "inkline.py"), "list", "templates"], capture_output=True,
                       text=True, env=env, timeout=120)
    assert r.returncode == 0 and "spelling-week" in r.stdout


def test_max_copies():
    with pytest.raises(cli.CliError, match="--copies"):
        built("maze", "--copies", str(classset.MAX_COPIES + 1))
