"""Command line for the engine: one pattern at a time, with an option for each of its settings.

For what the window's Save PDF makes (class sets, templates, projects, worksheet packs), use `inkline make`
(inkapp/cli.py, docs/command-line.md).

    python3 -m inkengine maze -o maze.pdf
    python3 -m inkengine maze --shape heart --complexity 7 --seed 42 -o heart.svg
    python3 -m inkengine maze --shape word --word Maya --answers -o maya.pdf
    python3 -m inkengine mandala --complexity 8 -o mandala.svg
    python3 -m inkengine truchet --complexity 6 --frame -o tiles.pdf    (woven tiles)
    python3 -m inkengine contour --complexity 8 -o map.pdf
    python3 -m inkengine flow -o flow.png
    python3 -m inkengine dots --complexity 6 --answers -o dots.pdf    (dot-to-dot)
    python3 -m inkengine sudoku --complexity 8 --answers -o sudoku.pdf
    python3 -m inkengine words --theme ocean --answers -o words.pdf    (word search)
    python3 -m inkengine words --words "mum, dad, grandma, pizza" -o ours.pdf
    python3 -m inkengine nonogram --complexity 6 --answers -o picture.pdf
    python3 -m inkengine name --text "Happy Birthday Maya" --background flow -o card.pdf    (name page)
    python3 -m inkengine maze --booklet 10 --title "Rainy Day Mazes" -o mazes.pdf
    python3 -m inkengine mandala --booklet 12 --mix --fold -o book.pdf    (fold-and-staple)
    python3 -m inkengine mandala --poster 3x3 -o poster.pdf    (nine sheets to tape together)
    python3 -m inkengine photo --image cat.jpg --style halftone -o cat.pdf
    python3 -m inkengine photo --image cat.jpg --style cbn --crayons 10 -o colour-me.pdf
    python3 -m inkengine photo --image a.jpg b.jpg c.jpg --style line --title "Our holiday" -o book.pdf    (photo book)
    python3 -m inkengine mandala --cbn 6 --booklet 4 -o numbers.pdf    (colour-by-number booklet with shaded answers)
    python3 -m inkengine logic --complexity 6 --answers -o logic.pdf    (logic grid puzzle)
    python3 -m inkengine cryptogram --code symbols --answers -o code.pdf
    python3 -m inkengine cryptogram --sentence "Happy birthday, Maya!" -o birthday.pdf
    python3 -m inkengine ladder --complexity 5 --mark-changes --answers -o ladders.pdf    (word ladders)
    python3 -m inkengine calendar --month 3 --year 2027 --week-start sun -o march.pdf
    python3 -m inkengine calendar --planner week --art flow -o week.pdf    (weekly planner)
    python3 -m inkengine photo --image cat.jpg --style dots --dots 80 -o cat-dots.pdf    (photo dot-to-dot)
    python3 -m inkengine lscwc --words "because, friend, said" -o learn.pdf    (look, say, cover, write, check)
    python3 -m inkengine scramble --scramble missing --words "because, friend" --answers -o gaps.pdf
    python3 -m inkengine words --spelling-pack "because, friend, said, which" -o week.pdf    (a week of spelling sheets)
    python3 -m inkengine speed --facts 100 --tables 6,7,8 --progress-chart --answers -o speed.pdf
    python3 -m inkengine drawread --complexity 2 -o draw.pdf    (draw what you read)
    python3 -m inkengine drawread --draw-sentences "A red car; A dog in the rain" -o mine.pdf
    python3 -m inkengine coords --complexity 9 --answers -o plot.pdf    (plot the points: a picture)
    python3 -m inkengine coords --coords battle -o battleships.pdf
    python3 -m inkengine gridcopy --complexity 8 --answers -o copy.pdf    (copy the grid, an enlargement)
    python3 -m inkengine frames --frames story -o story.pdf    (comic strip, story map or writing frame)
    python3 -m inkengine glass --window round -o window.pdf    (stained glass)
    python3 -m inkengine calcudoku --complexity 8 --answers -o calcudoku.pdf
    python3 -m inkengine futoshiki --complexity 6 --answers -o futoshiki.pdf    (signs say which is bigger)
    python3 -m inkengine skyscrapers --complexity 6 --answers -o skyscrapers.pdf    (how many buildings can be seen)
    python3 -m inkengine killer --complexity 7 --answers -o killer.pdf    (a sudoku of cages that add up)
    python3 -m inkengine numberpath --complexity 5 --answers -o path.pdf    (each number touches the next)
    python3 -m inkengine column --method div --complexity 8 --answers -o division.pdf    (written methods)
    python3 -m inkengine charts --chart bar --answers -o bars.pdf    (tally chart, pictogram or bar chart)
    python3 -m inkengine loopcards --complexity 6 -o loop.pdf    (I have... who has...?)
    python3 -m inkengine memory --cards words --card-backs -o cards.pdf    (memory cards, backs on page 2)
    python3 -m inkengine memory --cards custom --pairs "cat: chat; dog: chien" -o french.pdf
    python3 -m inkengine bonds --bonds-to 20 --bonds-style bar --answers -o bonds.pdf    (number bonds)
    python3 -m inkengine phonics --sounds 2 --cut --answers -o sounds.pdf    (phonics sound sort)
    python3 -m inkengine wordday --day-word enormous -o word.pdf    (word of the day)
    python3 -m inkengine spelltest --bee --theme space -o bee.pdf    (a spelling bee's caller sheet)
    python3 -m inkengine vocab --vocab-from space --sections all --answers -o vocab.pdf    (vocabulary)
    python3 -m inkengine vocab --meanings "enormous: very big; fragile: easily broken" -o mywords.pdf
    python3 -m inkengine blanks --blank-words "jump, happy; The [dog] barked." --answers -o gaps.pdf
    python3 -m inkengine testpage -o test.pdf    (printer test page)
    python3 -m inkengine crossword --lang pl --answers -o krzyzowka.pdf    (in Polish: --lang es, fr, pt, de, it, nl, pl, sv, ja, uk, ru)
"""

import argparse
import random
import sys

from .page import PageSpec, Settings, answer_page, backs_page, has_answer, pattern_name, single_page
from . import i18n, photo, poster
from .patterns import (GENERATORS, blanks, bonds, charts, column, frames, glass, phonics, vocab, wordday, coords, cryptogram, drawread, maze, memory, name, planner, scramble, speed, spot,
                       words)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="inkengine", description="Draw an Inkline page without the HTML app.")
    ap.add_argument("pattern", choices=sorted(GENERATORS) + ["photo", "testpage"],
                    help="a pattern, photo to convert --image, or testpage for the printer test page")
    ap.add_argument("-o", "--out", required=True, help="output file: .pdf, .png or .svg")
    ap.add_argument("--seed", type=int, help="design number (default: random)")
    ap.add_argument("--complexity", type=int, default=5, choices=range(1, 11), metavar="1-10")
    ap.add_argument("--weight", type=int, default=4, choices=range(1, 11), metavar="1-10", help="line weight")
    ap.add_argument("--lang", default="en", choices=sorted(i18n.LANGUAGES),
                    help="the language of the page's words, word lists and money (default: en)")
    ap.add_argument("--shape", default="rect", choices=maze.SHAPES, help="maze shape")
    ap.add_argument("--word", default="Maze", help="word or name for --shape word (up to 12 letters)")
    ap.add_argument("--theme", default="animals", choices=sorted(words.THEME_NAMES), help="word search words")
    ap.add_argument("--words", default="", help='word search: your own words, e.g. "mum, dad, pizza" (sets --theme custom)')
    ap.add_argument("--text", default="Hello", help="name page: the name or word (up to 40 characters)")
    ap.add_argument("--background", default="none", choices=sorted(name.BACKGROUNDS), help="name page: pattern under the letters")
    ap.add_argument("--picture", default="mandala", choices=sorted(spot.BASES), help="spot the difference: the picture drawn twice")
    ap.add_argument("--code", default="numbers", choices=sorted(cryptogram.KINDS), help="cryptogram: numbers or symbols")
    ap.add_argument("--sentence", default="", help="cryptogram: your own text to put in code (instead of a saying)")
    ap.add_argument("--mark-changes", action="store_true", help="word ladder: shade the letter that changes on each rung")
    ap.add_argument("--scramble", default="mixed", choices=sorted(scramble.KINDS), help="unscramble: mixed-up or missing letters")
    ap.add_argument("--spelling-pack", metavar="WORDS", default="",
                    help="a week of spelling sheets for these words (PDF): look, say, cover, write, check; word search; "
                         "missing letters; crossword; spelling test; answers (the pattern argument is ignored)")
    sp = ap.add_argument_group("times-table speed tests (pattern: speed)")
    sp.add_argument("--facts", type=int, default=50, choices=[n for n, _t in speed.COUNTS], help="how many facts")
    sp.add_argument("--tables", default="", help='the tables, e.g. "3,4,8" (default: as complexity sets)')
    sp.add_argument("--in-order", action="store_true", help="1 x 3, 2 x 3, 3 x 3... instead of mixed up")
    sp.add_argument("--sharing", default="times", choices=sorted(speed.OPS), help="times, divide (sharing) or both")
    sp.add_argument("--progress-chart", action="store_true", help="a chart to colour in after each try")
    ap.add_argument("--draw-sentences", default="", help="draw what you read: your own sentences, separated by ;")
    ap.add_argument("--frames", default="comic", choices=sorted(frames.KINDS), help="comic and story frames: which page")
    ap.add_argument("--method", default="add", choices=sorted(column.KINDS), help="written methods: which method")
    ap.add_argument("--chart", default="tally", choices=sorted(charts.KINDS), help="charts and data: which chart")
    ap.add_argument("--window", default="arch", choices=sorted(glass.SHAPES), help="stained glass: the window's shape")
    ap.add_argument("--coords", default="plot", choices=sorted(coords.KINDS), help="coordinate grid: plot the points or battleships")
    mc = ap.add_argument_group("memory cards (pattern: memory)")
    mc.add_argument("--cards", default="pictures", choices=sorted(memory.KINDS), help="what the pairs are")
    mc.add_argument("--pairs", default="", help='your own pairs, e.g. "cat: chat; dog: chien" (sets --cards custom)')
    mc.add_argument("--card-backs", action="store_true",
                    help="PDF only: a second page of card backs (print double-sided, flipping on the long edge)")
    ws = ap.add_argument_group("number bonds, sound sorts, word of the day, vocabulary, fill in the blanks")
    ws.add_argument("--bonds-to", default="auto", choices=sorted(bonds.RANGES), help="number bonds: up to 10, 20 or 100")
    ws.add_argument("--bonds-missing", default="mixed", choices=sorted(bonds.MISSING), help="number bonds: which is missing")
    ws.add_argument("--bonds-style", default="circles", choices=sorted(bonds.DRAWN), help="number bonds: circles or bar model")
    ws.add_argument("--how-many", type=int, default=8, choices=sorted({n for n, _t in bonds.COUNTS + blanks.COUNTS}),
                    help="number bonds or fill in the blanks: how many on the page")
    ws.add_argument("--sounds", default="auto", choices=sorted(phonics.STAGES_NAMES), help="sound sort: the stage (1-3)")
    ws.add_argument("--cut", action="store_true", help="sound sort: cut out the words and stick them in")
    ws.add_argument("--day-word", default="", help="word of the day: the word (default: one of Inkline's for the age)")
    ws.add_argument("--boxes", default="auto", choices=sorted(wordday.BOXES), help="word of the day: which boxes")
    ws.add_argument("--bee", action="store_true", help="spelling test: a spelling bee's caller sheet instead")
    ws.add_argument("--bee-meanings", action="store_true",
                    help="spelling bee: Inkline's words for the level, each with what it means")
    ws.add_argument("--vocab-from", default="words", choices=sorted(t for t in vocab.SOURCES if t != "custom"),
                    help="vocabulary: where its words come from (words: words to learn, harder as complexity goes up)")
    ws.add_argument("--meanings", default="", help='vocabulary: your own words, e.g. "enormous: very big; fragile: easily broken"')
    ws.add_argument("--sections", default="auto", choices=sorted(vocab.KINDS), help="vocabulary: match, match and write, or all")
    ws.add_argument("--blank-words", default="", help='fill in the blanks: your words, or sentences with the word in [brackets]')
    ws.add_argument("--no-word-bank", action="store_true", help="fill in the blanks: leave out the word bank")
    ws.add_argument("--down", action="store_true",
                    help="reading and handwriting in Japanese or Chinese: written down in columns, right to left (縦書き)")
    ws.add_argument("--stroke-order", action="store_true",
                    help="handwriting in Japanese or Chinese: kanji (hanzi) with their stroke order")
    cal = ap.add_argument_group("calendars (pattern: calendar)")
    cal.add_argument("--planner", default="month", choices=sorted(planner.KINDS), help="a month calendar or a weekly planner")
    cal.add_argument("--month", type=int, default=0, choices=range(0, 13), metavar="1-12", help="the month (default: next month)")
    cal.add_argument("--year", type=int, default=0, help="the year (default: the next time the month comes round)")
    cal.add_argument("--week-start", default="auto", choices=sorted(planner.WEEK_STARTS), help="the first day of the week")
    cal.add_argument("--art", default="mandala", choices=sorted(planner.BACKGROUNDS), help="the picture to colour above it")
    ph = ap.add_argument_group("photos (pattern: photo)")
    ph.add_argument("--image", nargs="+", metavar="PICTURE",
                    help="the picture to convert (PNG, JPEG...); several make a photo book (PDF): a page each, plus a cover")
    ph.add_argument("--style", default="fs", choices=photo.STYLES, help="photo style")
    ph.add_argument("--brightness", type=int, default=0, metavar="-100..100")
    ph.add_argument("--contrast", type=int, default=110, metavar="20..300")
    ph.add_argument("--threshold", type=int, default=128, metavar="1..254", help="threshold, or detail for line drawings")
    ph.add_argument("--dot", type=int, default=2, choices=range(1, 9), metavar="1-8", help="dot size")
    ph.add_argument("--fill", action="store_true", help="fill the page (crop) instead of fitting inside")
    ph.add_argument("--invert", action="store_true")
    ph.add_argument("--rotate", type=int, default=0, choices=[0, 90, 180, 270])
    ph.add_argument("--zoom", type=int, default=100, metavar="100..400")
    ph.add_argument("--squares", type=int, default=15, metavar="10..30", help="photo nonogram squares across")
    ph.add_argument("--crayons", type=int, default=8, metavar="4..16", help="colour by number (--style cbn): crayons to use")
    ph.add_argument("--dots", type=int, default=60, metavar="20..150", help="photo dot-to-dot (--style dots): how many dots")
    ph.add_argument("--solved", action="store_true", help="photo nonogram or dot-to-dot: draw it solved")
    ap.add_argument("--title", default="")
    ap.add_argument("--name-line", action="store_true", help='add a "Name ____" line')
    ap.add_argument("--frame", action="store_true", help="draw a border around the design")
    ap.add_argument("--cbn", type=int, metavar="CRAYONS", help="colour by number with 3-12 crayons (mandala, truchet, contour, name)")
    ap.add_argument("--paper", default="letter", choices=["letter", "a4"])
    ap.add_argument("--landscape", action="store_true")
    ap.add_argument("--margin", type=float, default=0.5, choices=[0.25, 0.5, 0.75, 1.0])
    ap.add_argument("--dpi", type=int, default=300, choices=[150, 300])
    ap.add_argument("--answers", action="store_true", help="PDF only: add an answer page")
    bk = ap.add_argument_group("booklets (PDF only)")
    bk.add_argument("--booklet", type=int, metavar="PAGES", help="a booklet of 2-40 design pages")
    bk.add_argument("--mix", action="store_true", help="every pattern in turn (the pattern argument is ignored)")
    bk.add_argument("--same-difficulty", action="store_true", help="don't ramp difficulty up page by page")
    bk.add_argument("--no-cover", action="store_true")
    bk.add_argument("--no-page-numbers", action="store_true")
    bk.add_argument("--no-answers", action="store_true", help="leave out the answer pages")
    bk.add_argument("--fold", action="store_true", help="fold-and-staple: two half-size pages per side, print double-sided")
    po = ap.add_argument_group("posters")
    po.add_argument("--poster", choices=poster.GRIDS, metavar="GRID",
                    help="print big across sheets: " + ", ".join(poster.GRIDS) + " (across x down); PDF gives the sheets, SVG the whole poster")
    po.add_argument("--overlap", type=float, default=0.25, choices=[0, 0.25, 0.5], help="inches neighbouring sheets share")
    a = ap.parse_args(argv)
    i18n.set_language(a.lang)

    s = Settings(gen=a.pattern if a.pattern in GENERATORS else "maze", seed=a.seed if a.seed is not None else random.randrange(10**9),
                 complexity=a.complexity, weight=a.weight, frame=a.frame, title=a.title, name_line=a.name_line,
                 paper=a.paper, orient="landscape" if a.landscape else "portrait", margin=a.margin, dpi=a.dpi,
                 maze_shape=a.shape, maze_word=a.word[:12],
                 ws_theme="custom" if a.words else a.theme, ws_words=a.words[:300],
                 name_text=a.text[:40], name_bg=a.background, spot_base=a.picture,
                 pages=max(2, min(40, a.booklet or 10)), mix=a.mix, ramp=not a.same_difficulty, cover=not a.no_cover,
                 page_nums=not a.no_page_numbers, key=not a.no_answers, fold=a.fold,
                 poster=bool(a.poster), grid=a.poster or "2x2", overlap=a.overlap,
                 mode="convert" if a.pattern == "photo" else "make", style=a.style, brightness=a.brightness,
                 contrast=a.contrast, threshold=a.threshold, dot=a.dot, fit="cover" if a.fill else "contain",
                 invert=a.invert, pnono_size=a.squares, pnono_answer=a.solved, pdots_n=max(20, min(150, a.dots)),
                 pdots_answer=a.solved, crypto_code=a.code, crypto_source="custom" if a.sentence else "sayings",
                 crypto_text=a.sentence[:cryptogram.MAX_TEXT], ladder_kind="marked" if a.mark_changes else "plain",
                 cal_kind=a.planner, cal_month=a.month, cal_year=a.year if planner.FIRST_YEAR <= a.year <= planner.LAST_YEAR else 0,
                 cal_start=a.week_start, cal_art=a.art, scramble_kind=a.scramble, speed_count=a.facts,
                 speed_tables=a.tables[:speed.MAX_TABLES], speed_order="order" if a.in_order else "mixed",
                 speed_op=a.sharing, speed_chart=a.progress_chart,
                 draw_source="custom" if a.draw_sentences.strip() else "sentences", draw_text=a.draw_sentences[:drawread.MAX_TEXT],
                 coord_kind=a.coords, frame_kind=a.frames, glass_shape=a.window, column_kind=a.method, chart_kind=a.chart, memory_kind="custom" if a.pairs.strip() else a.cards,
                 memory_words=a.pairs[:memory.MAX_TEXT], memory_backs=a.card_backs,
                 bonds_to=a.bonds_to, bonds_missing=a.bonds_missing, bonds_style=a.bonds_style,
                 bonds_count=a.how_many if a.how_many in dict(bonds.COUNTS) else 8,
                 blanks_count=a.how_many if a.how_many in dict(blanks.COUNTS) else 8,
                 phonics_stage=a.sounds, phonics_task="cut" if a.cut else "write",
                 wotd_word=wordday.clean_word(a.day_word), wotd_boxes=a.boxes,
                 vocab_theme="custom" if a.meanings.strip() else a.vocab_from, vocab_words=a.meanings[:vocab.MAX_TEXT],
                 vocab_kind=a.sections, spell_kind="bee" if a.bee or a.bee_meanings else "test",
                 bee_from="words" if a.bee_meanings else "theme",
                 blanks_source="custom" if a.blank_words.strip() else "sentences", blanks_text=a.blank_words[:blanks.MAX_TEXT],
                 blanks_bank=not a.no_word_bank, read_dir="down" if a.down else "across",
                 trace_dir="down" if a.down else "across", trace_source="strokes" if a.stroke_order else "upper",
                 pcbn_colours=max(4, min(16, a.crayons)), cbn=bool(a.cbn), cbn_colours=max(3, min(12, a.cbn or 6)),
                 pcover=not a.no_cover, ppage_nums=not a.no_page_numbers)
    from . import output   # imported here so --help works without starting Qt
    if a.pattern == "testpage":
        import os
        version_file = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "VERSION")
        version = open(version_file).read().strip() if os.path.exists(version_file) else ""
        output.write_test_page(a.out, s, version)
        print(f"wrote {a.out}: print it at 100% (actual size) to check your printer")
        return
    pic = None
    if a.pattern == "photo":
        if not a.image:
            ap.error("photo needs --image PICTURE")
        if a.booklet or a.answers:
            ap.error("photo can't make booklets or answer pages: give several --image files for a photo book")
        pics = [photo.load_photo(f) for f in a.image]
        for pic in pics:
            pic.rot, pic.zoom = a.rotate, max(100, min(400, a.zoom))
        if len(pics) > 1:
            if a.poster:
                ap.error("a photo book can't also be a poster")
            if not a.out.lower().endswith(".pdf"):
                ap.error("a photo book (several --image files) needs a .pdf output")
            n = output.write_book_pdf(a.out, s, pics)
            print(f"wrote {a.out}: a photo book, {n} {'printed sides' if s.fold else 'pages'}")
            if s.fold:
                print("Print double-sided, flipping on the short edge, then stack, fold and staple.")
            return
        pic = pics[0]
    if a.poster:
        if a.booklet or a.answers:
            ap.error("--poster can't be combined with --booklet or --answers")
        if a.out.lower().endswith(".pdf"):
            n = output.write_poster_pdf(a.out, s, single_page(s, pic))
            print(f"wrote {a.out}: {n} sheets (seed {s.seed})")
        elif a.out.lower().endswith(".svg"):
            output.write_svg(a.out, s, single_page(s, pic))
            print(f"wrote {a.out}: the whole poster (seed {s.seed})")
        else:
            ap.error("--poster needs a .pdf (the sheets) or .svg (the whole poster) output")
        print(poster.size_note(s))
        return
    if a.spelling_pack:
        from dataclasses import replace
        from . import pack
        if not pack.spelling_list(a.spelling_pack):
            ap.error("--spelling-pack needs some words")
        if not a.out.lower().endswith(".pdf"):
            ap.error("--spelling-pack needs a .pdf output")
        week = pack.week(replace(s, pack_theme="spelling"), [(s.seed + k * 7919) & 0xFFFFFFFF for k in range(5)],
                         spelling=a.spelling_pack)
        s = replace(s, **week)
        n = output.write_book_pdf(a.out, s)
        print(f"wrote {a.out}: a week of spelling sheets, {n} pages (seed {s.seed})")
        return
    if a.booklet:
        if not a.out.lower().endswith(".pdf"):
            ap.error("--booklet needs a .pdf output")
        n = output.write_book_pdf(a.out, s)
        print(f"wrote {a.out}: {n} {'printed sides' if s.fold else 'pages'} (seed {s.seed})")
        if s.fold:
            print("Print double-sided, flipping on the short edge, then stack, fold and staple.")
        return
    if a.card_backs and s.gen == "memory":
        if not a.out.lower().endswith(".pdf"):
            ap.error("--card-backs needs a .pdf output (the backs are a second page)")
        cards = single_page(s)
        output.write_pdf(a.out, s, [cards, backs_page(cards)])
        print(f"wrote {a.out}: cards, then their backs (seed {s.seed}). Print double-sided, flipping on the long edge.")
        return
    if a.answers:
        if not has_answer(s.gen, s):
            ap.error(f"--answers: {s.gen} pages have no answers")
        if not a.out.lower().endswith(".pdf"):
            ap.error("--answers needs a .pdf output (the answer is a second page)")
        puzzle = single_page(s)
        key = answer_page([puzzle]) if puzzle.layout else answer_page([PageSpec(gen=puzzle.gen, seed=puzzle.seed, c=puzzle.c, title=puzzle.title,
                                    name=puzzle.name, label=f"{pattern_name(s.gen, s)} {s.seed}")])
        output.write_pdf(a.out, s, [puzzle, key])
    else:
        output.write(a.out, s, single_page(s, pic))
    print(f"wrote {a.out} (seed {s.seed})")
    if s.gen == "words":   # tell the person about words that didn't fit, as the 2.x app does
        from .canvas import RecordingCanvas
        from .page import design_box, geometry
        from .rng import mulberry32
        g = geometry(s)
        ws = words.draw(RecordingCanvas(), design_box(g, single_page(s), s), mulberry32(s.seed), s.complexity, s, dpi=g.dpi)
        if words.note(ws):
            print(words.note(ws))


if __name__ == "__main__":
    sys.exit(main())
