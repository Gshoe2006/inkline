"""The shared line breaker (inkengine/linebreak.py): Japanese breaks between characters as its rules say, and every
other language's lines come out exactly as the space-only wrappers it replaced made them."""

import pytest

from inkengine import i18n, linebreak
from inkengine.canvas import RecordingCanvas
from inkengine.patterns import coords, crossword, drawread, ladder, logic, reading


def old_wrap(measure, text, width):
    """The wrappers reading.py, logic.py, drawread.py and coords.py each had before 6.6."""
    lines, line = [], ""
    for word in text.split():
        trial = f"{line} {word}".strip()
        if line and measure(trial) > width:
            lines.append(line)
            line = word
        else:
            line = trial
    return lines + ([line] if line else [])


def old_crossword_wrap(measure, text, width):
    lines, line = [], ""
    for word in text.split():
        trial = f"{line} {word}".strip()
        if line and measure(trial) > width:
            lines.append(line)
            line = "  " + word
        else:
            line = trial if not line.startswith("  ") else f"{line} {word}"
    return lines + ([line] if line else [])


def texts(lang):
    i18n.set_language(lang)
    try:
        out = [i18n.tr(logic.INSTRUCTIONS), i18n.tr(ladder.INSTRUCTIONS), i18n.tr(coords.INSTRUCTIONS["battle"])]
        for p in reading.passages(lang):
            out += p["text"].split("\n\n") + [q["q"] for q in p["questions"]]
        for group in drawread.READ_SENTENCES.get(lang, drawread.READ_SENTENCES["en"]):
            out += group
        themes = crossword.THEMES_BY_LANGUAGE.get(lang, crossword.THEMES)
        for theme in themes.values():
            out += [f"{k + 1}. {clue} ({len(w)})" for k, (w, clue) in enumerate(crossword.parse_entries(theme))]
        return out
    finally:
        i18n.set_language("en")


@pytest.mark.parametrize("lang", ["en", "de"])
def test_spaced_languages_wrap_as_before(lang):
    ctx = RecordingCanvas(1000, 1000)
    for size, weight in ((40, 400), (55, 700)):
        ctx.set_font(size, weight)
        for width in (300, 700, 1400):
            for text in texts(lang):
                assert linebreak.wrap(ctx.measure_text, text, width) == old_wrap(ctx.measure_text, text, width), text
                assert (linebreak.wrap(ctx.measure_text, text, width, indent="  ")
                        == old_crossword_wrap(ctx.measure_text, text, width)), text


def test_each_page_uses_the_shared_wrapper():
    ctx = RecordingCanvas(1000, 1000)
    ctx.set_font(40)
    text = "これは とても ながい ぶんしょうです。ねこが にわで あそんでいます。"
    for wrap in (reading._wrap, logic._wrap, drawread._wrap, coords._wrap_text):
        assert wrap(ctx, text, 300) == linebreak.wrap(ctx.measure_text, text, 300)
    assert crossword._wrap(ctx, text, 300) == linebreak.wrap(ctx.measure_text, text, 300, indent="  ")


def chars(text):   # a stand-in measure: every character one unit wide
    return len(text)


def test_japanese_breaks_between_characters_inside_the_width():
    text = "むかしむかし、あるところに、おじいさんとおばあさんがすんでいました。"
    lines = linebreak.wrap(chars, text, 8)
    assert "".join(lines) == text and len(lines) > 3
    assert all(len(line) <= 9 for line in lines)   # 8, or 9 where a 、 or 。 had to stay with what's before it


def test_kinsoku_no_line_starts_with_closing_marks_or_ends_with_opening_ones():
    text = "「おはよう。」と、たろうくんが いいました。ちいさな ねこ（みけ）が ニャーと なきました。きょうは がっこうへ いきます。"
    for width in range(3, 20):
        lines = linebreak.wrap(chars, text, width)
        assert "".join(lines).replace(" ", "") == text.replace(" ", "")
        for line in lines:
            assert line[0] not in linebreak.NO_START, (width, lines)
            assert line[-1] not in linebreak.NO_END, (width, lines)


def test_latin_words_inside_japanese_stay_whole():
    lines = linebreak.wrap(chars, "わたしは Inkline で 100まいの ページを つくりました", 6)
    assert "Inkline" in lines and any("100" in line for line in lines)
    assert linebreak.tokens("ABCかな") == [("", "ABC"), ("", "か"), ("", "な")]
    assert linebreak.tokens("one two") == [("", "one"), (" ", "two")]


def test_spaces_in_japanese_text_still_join_as_spaces():
    assert linebreak.join(linebreak.tokens("ねこが います。")) == "ねこが います。"
    assert linebreak.wrap(chars, "ねこが いぬと あそぶ", 100) == ["ねこが いぬと あそぶ"]
    assert not linebreak.has_cjk("Straße café") and linebreak.has_cjk("ねこ")


def test_japanese_written_with_spaces_breaks_only_at_the_spaces():
    text = "そうたは あかい たこを もって います。たこには ながくて あおい しっぽが あります。"
    chunks = text.split()
    for width in range(8, 30):
        lines = linebreak.wrap(chars, text, width)
        assert all(c in chunks for line in lines for c in line.split()), (width, lines)
    # a run too long for any line still breaks inside, by the rules
    assert len(linebreak.wrap(chars, "あ " + "かきくけこさしすせそ" * 3, 8)) >= 4
