"""Curriculum tags: which learning goal a page practises, the line printed under it, and the pattern search."""

import re
from dataclasses import replace

from inkengine import curriculum
from inkengine.page import Settings, single_page
from inkengine.patterns import NAMES


def test_every_goal_is_well_formed():
    for key, pair in curriculum.GOALS.items():
        england, us = pair
        assert england is not None, key
        assert england.framework == "england" and england.code == "" and england.subject in ("maths", "english")
        assert all(0 <= y <= 6 for y in england.years) and england.text and not england.text.endswith(".")
        if us is not None:
            assert us.framework == "us" and re.fullmatch(r"(K|[1-6])\.[A-Z]+\.[A-Z]\.\d+|[A-Z]+\.(K|[1-6])\.\d+(\.[a-z])?",
                                                      us.code), us.code
            grade = us.code.split(".")[0 if us.code[0] in "K123456" else 1]
            assert us.years == ((0,) if grade == "K" else (int(grade),)), us.code
            assert us.text[0].isupper() and us.text[-1] in ".…"


def test_every_pattern_key_names_a_known_pattern_and_goal():
    for gen, keys in curriculum.PATTERN_KEYS.items():
        assert gen in NAMES, gen
        assert keys and all(k in curriculum.GOALS for k in keys), gen
    assert set(curriculum.GOALS) == {k for keys in curriculum.PATTERN_KEYS.values() for k in keys}


def test_the_goal_a_page_has_is_one_its_pattern_lists_at_every_level_and_option():
    from inkengine.page import _choices
    options = {"maths": "maths_kind", "early": "early_kind", "column": "column_kind", "fractions": "frac_kind",
               "charts": "chart_kind", "coords": "coord_kind", "trace": "trace_source"}
    choices = _choices()
    for gen in NAMES:
        for value in sorted(choices[options[gen]]) if gen in options else [None]:
            s = Settings(gen=gen, **({options[gen]: value} if value else {}))
            for c in range(1, 11):
                k = curriculum.key(gen, s, c)
                if gen in curriculum.PATTERN_KEYS:
                    assert k in curriculum.PATTERN_KEYS[gen], (gen, value, c, k)
                else:
                    assert k is None, gen


def test_goals_follow_what_the_page_asks():
    s = Settings(gen="maths", maths_kind="add")
    assert curriculum.goal("maths", s, 1, "england").years == (1,)       # up to 10
    assert curriculum.goal("maths", s, 10, "england").years == (3,)      # up to 1000
    assert curriculum.goal("maths", s, 10, "us").code == "3.NBT.A.2"
    times = replace(s, maths_kind="times")
    assert curriculum.goal("maths", times, 1, "england").years == (2,)   # 2, 5 and 10
    assert curriculum.goal("maths", times, 10, "england").years == (4,)  # up to 12 × 12
    clock = Settings(gen="clock")
    assert [curriculum.goal("clock", clock, c, "us").code for c in (1, 6, 10)] == ["1.MD.B.3", "2.MD.C.7", "3.MD.A.1"]
    assert curriculum.key("speed", Settings(gen="speed", speed_tables="3, 4, 8"), 10) == "tables348"
    assert curriculum.key("speed", Settings(gen="speed", speed_tables="7"), 1) == "tables12"
    assert curriculum.key("coords", Settings(gen="coords"), 9) == "coords_all"      # four quadrants
    assert curriculum.key("trace", Settings(gen="trace", trace_style="joined"), 5) == "joining"
    assert curriculum.goal("trace", Settings(gen="trace", trace_style="joined"), 5, "us") is None   # no cursive in it


def test_lines_name_the_stage_and_code():
    g = curriculum.goal("maths", Settings(gen="maths", maths_kind="times"), 1, "england")
    assert g.line().startswith("Year 2 maths: recall and use multiplication")
    assert curriculum.GOALS["spell"][0].line().startswith("Years 3 and 4 english: ")
    assert curriculum.GOALS["bonds10"][0].line().startswith("Reception EYFS: ")
    assert curriculum.GOALS["bonds10"][1].line().startswith("Kindergarten · K.OA.A.4: ")
    assert curriculum.GOALS["clock_five"][1].line().startswith("Grade 2 · 2.MD.C.7: Tell and write time")


def test_page_goal_only_when_asked_and_only_for_designs():
    s = Settings(gen="clock", complexity=1)
    assert curriculum.page_goal(single_page(s), s) is None                       # Don't print, the default
    s = replace(s, curriculum="england")
    assert curriculum.page_goal(single_page(s), s).years == (1,)
    assert curriculum.page_goal(single_page(replace(s, gen="maze")), replace(s, gen="maze")) is None
    assert "no learning goal" in curriculum.goal_hint(single_page(replace(s, gen="maze")), replace(s, gen="maze"))
    assert curriculum.goal_hint(single_page(s), s).startswith("Year 1 maths: tell the time")


def test_a_bad_curriculum_in_a_file_falls_back():
    assert Settings.from_dict({"curriculum": "mars"}).curriculum == ""
    assert Settings.from_dict({"curriculum": "us"}).curriculum == "us"


def test_the_goal_is_printed_under_the_page():
    from inkengine import page as pagemod

    class Recorder:
        def __getattr__(self, name):
            return lambda *a, **k: None

    class Ctx(Recorder):
        def __init__(self):
            self.texts = []

        def fill_text(self, text, *a, **k):
            self.texts.append(text)

    s = Settings(gen="clock", complexity=1, curriculum="us", dpi=50)
    g = pagemod.geometry(s)
    spec = single_page(s)
    ctx = Ctx()
    pagemod.draw_bands(ctx, g, spec, curriculum.page_goal(spec, s).line())
    assert any(t.startswith("Grade 1 · 1.MD.B.3") for t in ctx.texts)
    ctx = Ctx()
    pagemod.draw_bands(ctx, g, spec)
    assert not any("1.MD.B.3" in t for t in ctx.texts)


def test_search_finds_patterns_by_year_grade_and_code():
    from inkapp.layout import GROUPS, matches
    names = dict(NAMES)

    def found(q):
        return [g for _group, gens in GROUPS for g in gens if g in names and matches(g, q, names, {})]

    assert found("year 2 fractions") == ["fractions"]
    assert found("year 4 coordinates") == ["coords"]
    assert "clock" in found("year 3 time") and "clock" not in found("year 4 time")
    assert set(found("3.oa")) == {"maths", "speed", "fractions"}
    assert "coords" not in found("year 2")          # "2-D" isn't Year 2
    assert "maze" in found("maze") and found("year 9") == []
