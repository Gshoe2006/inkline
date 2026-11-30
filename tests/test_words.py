"""The Python word search against recordings of index.html's genWords (tests/fixtures/words_js.json.gz)."""

import pytest
from recording import load_fixture, same_ops

from inkengine.box import Box
from inkengine.canvas import RecordingCanvas
from inkengine.page import Settings
from inkengine.patterns import words
from inkengine.rng import mulberry32

CASES = load_fixture("words")


def draw(k):
    ctx = RecordingCanvas()
    ctx.line_width = k["lw"]
    s = Settings(gen="words", ws_theme=k["theme"], ws_words=k["list"])
    ws = words.draw(ctx, Box(**k["box"]), mulberry32(k["seed"]), k["c"], s, lw=k["lw"], dpi=300, solve=k["solve"])
    return ctx, ws


@pytest.mark.parametrize("k", CASES, ids=lambda k: f"{k['theme']}-seed{k['seed']}-c{k['c']}{'-answer' if k['solve'] else ''}")
def test_matches_javascript(k):
    ctx, ws = draw(k)
    assert ws["size"] == k["info"]["size"]
    assert [p["word"] for p in ws["placed"]] == k["info"]["words"]
    assert ws["skipped"] == k["info"]["skipped"]
    same_ops(ctx.ops, k["ops"])


def test_recordings_cover_every_theme_and_all_eight_directions():
    themes_2x = {"animals", "ocean", "space", "food", "weather", "sports", "custom"}   # 2.x's (the seasons came later)
    assert {k["theme"] for k in CASES} == themes_2x and themes_2x <= set(words.THEME_NAMES)
    assert len(words.level(max(k["c"] for k in CASES))["dirs"]) == 8


@pytest.mark.parametrize("theme", sorted(words.THEMES))
def test_every_word_appears_exactly_once(theme):
    for c in (1, 4, 7, 10):
        rnd = mulberry32(c * 7 + len(theme))
        ws = words.make_word_search(rnd, c, words.word_pool(rnd, c, theme))
        assert ws and len(ws["placed"]) >= 5
        assert all(ch.isalpha() and len(ch) == 1 for ch in ws["grid"])
        for p in ws["placed"]:
            assert words.find_word(ws["grid"], ws["size"], p["word"]) == 1


def test_own_list_cleaning_and_what_gets_left_out():
    rnd = mulberry32(1)
    pool = words.word_pool(rnd, 4, "custom", "Mum, dad;; Ann-Marie  mum x rainbow rain")
    assert pool == ["MUM", "DAD", "ANNMARIE", "RAINBOW", "RAIN"]
    ws = words.make_word_search(rnd, 1, pool)          # 8 x 8: ANNMARIE fits, RAINBOW too
    assert "RAIN (it's inside RAINBOW)" in ws["skipped"]
    assert words.note(ws).startswith("Left out: RAIN")
    assert words.word_pool(mulberry32(1), 4, "custom", " , ") == words.word_pool(mulberry32(1), 4, "animals")


def test_find_word_counts_palindromes_once():
    grid = list("ABBA" + "XXXX" + "XXXX" + "XXXX")
    assert words.find_word(grid, 4, "ABBA") == 1


# The Dolch sight words (pre-primer to third grade, and the nouns): what the English sight-word themes are drawn from
DOLCH = set("""
a and away big blue can come down find for funny go help here i in is it jump little look make me my not one play red
run said see the three to two up we where yellow you all am are at ate be black brown but came did do eat four get good
have he into like must new no now on our out please pretty ran ride saw say she so soon that there they this too under
want was well went what white who will with yes after again an any as ask by could every fly from give going had has
her him his how just know let live may of old once open over put round some stop take thank them then think walk were
when always around because been before best both buy call cold does don't fast first five found gave goes green its
made many off or pull read right sing sit sleep tell their these those upon us use very wash which why wish work would
write your about better bring carry clean cut done draw drink eight fall far full got grow hold hot hurt if keep kind
laugh light long much myself never only own pick seven shall show six small start ten today together try warm
apple baby back ball bear bed bell bird birthday boat box boy bread brother cake car cat chair chicken children
christmas coat corn cow day dog doll door duck egg eye farm farmer father feet fire fish floor flower game garden girl
goodbye grass ground hand head hill home horse house kitty leg letter man men milk money morning mother name nest night
paper party picture pig rabbit rain ring robin santa school seed sheep shoe sister snow song squirrel stick street sun
table thing time top toy tree watch water way window wood
""".split())


@pytest.mark.parametrize("theme", ["sight1", "sight2", "sight3"])
def test_english_sight_words_are_english(theme):
    """Every English sight word is a Dolch word (none from another language's list: English and Dutch share words like
    "kind", "warm" and "open", which are Dolch words too), and none is repeated."""
    from inkengine.patterns.words import THEMES
    listed = THEMES[theme].split()
    assert len(listed) == len(set(listed)) and set(listed) <= DOLCH, sorted(set(listed) - DOLCH)
