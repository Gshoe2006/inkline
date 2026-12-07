"""inkline make and inkline list: Inkline without its window, for scripts (a class set for every class, every week).

    inkline make sudoku --age 7-9 --copies 30 --answers -o sudoku.pdf
    inkline make maths --names-file class.txt --set maths_kind=times -o times.pdf
    inkline make --template spelling-week --words "because, friend, said" -o week.pdf
    inkline make --pack spelling --words "cat, hat; sun, run" --weeks 2 --age 4-6 -o term.pdf
    inkline make --project "Year 2.inkline" -o year2.pdf
    inkline list patterns | templates | settings

Every PDF is made by the same code as the window's Save PDF (jobs.job), from the same settings: a class set, a booklet
or an answer book comes out exactly as the app would save it. What the page says is in --lang (default: the language
Inkline's window uses); what this command says is in English, as the engine's own command line is.

Exit codes: 0 made, 1 couldn't (a file that can't be read or written; the message says why), 2 a mistake in the
command (argparse's usage message).
"""

import argparse
import json
import os
import random
import sys
from dataclasses import fields, replace

from inkengine import ages, i18n
from inkengine.page import Settings

AGE_CHOICES = list(ages.AGES)                    # any, 4-6, 7-9, 10+
OUTPUTS = (".pdf", ".png", ".svg")


class CliError(Exception):
    """Something that stops a command, with the message to print (exit code 1)."""


# --- what to make --------------------------------------------------------------------------------------------------
def _seed(a):
    return a.seed if a.seed is not None else random.randrange(2 ** 32)


def _starter_or_file(name):
    """A template: a starter's key (spelling-week) or a .inklinetemplate file."""
    from . import starters, template
    path = name if os.path.exists(name) else starters.path(name) if name in starters.ORDER else None
    if path is None:
        raise CliError(f"no template {name!r}: give a file, or one of {', '.join(starters.ORDER)} (inkline list templates)")
    try:
        return template.load(path)
    except OSError as e:
        raise CliError(f"couldn't read {path}: {e.strerror or e}") from None
    except template.TemplateError as e:
        raise CliError(f"couldn't use {path}: it {e.text()}") from None


def base_state(a):
    """The State to start from: a project's, a template's or a pattern's, with its seed. (The class set a project
    keeps comes back as the second value: its copies and names, unless the command gives its own.)"""
    from . import project, template
    from .state import State
    if a.project:
        try:
            p = project.load(a.project)
        except OSError as e:
            raise CliError(f"couldn't read {a.project}: {e.strerror or e}") from None
        except project.ProjectError as e:
            raise CliError(f"couldn't open {a.project}: it {e}") from None
        s = p.settings if a.seed is None else reseed(p.settings, a.seed)   # a project's own designs, unless asked
        return State(settings=s, photos=list(p.photos), sel=p.sel, book_sel=p.book_sel), p.class_set
    seed = _seed(a)
    if a.template:
        return State(settings=reseed(template.apply(Settings(), _starter_or_file(a.template)), seed)), None
    from inkengine.patterns import NAMES
    gen = a.pattern or "maze"
    if gen not in NAMES:
        raise CliError(f"no pattern {gen!r} (inkline list patterns shows them)")
    return State(settings=Settings(gen=gen, seed=seed)), None


def reseed(s, seed):
    """The settings with design number seed, and a booklet's own pages (and pages swapped for new designs) moved
    along with it, so the same seed makes the same booklet again and another makes another."""
    step = (seed - s.seed) & 0xFFFFFFFF
    pages = [{**p, "seed": (int(p.get("seed", s.seed)) + step) & 0xFFFFFFFF} for p in (s.page_list or [])]
    swapped = {k: (int(v) + step) & 0xFFFFFFFF for k, v in (s.page_seeds or {}).items()}
    return replace(s, seed=seed & 0xFFFFFFFF, page_list=pages, page_seeds=swapped)


def with_age(s, age):
    """The settings for an age, as choosing Age on Create sets them (ages.for_age), and a booklet's own pages each at
    their pattern's complexity for it, as a class set's levels make them (classset.level_settings)."""
    from .classset import level_settings
    s = replace(s, age=age)
    s = replace(s, **ages.for_age(s))
    return level_settings(s, age)


WORDY = ("words", "lscwc", "scramble", "spelltest")   # the patterns that take a word list (ws_theme, ws_words)


def with_words(s, text):
    """The settings with your words in every page that uses a word list: the page's (or a booklet's pages', which
    each name their own list, as the Spelling week template's do), and handwriting tracing words."""
    text = text.strip()
    if not text:
        return s
    own = {"ws_theme": "custom", "ws_words": text[:300]}

    def page(p):
        gen = p.get("gen", s.gen)
        if gen in WORDY or "ws_theme" in p:
            p = {**p, **own}
        if gen == "trace" and p.get("trace_source", s.trace_source) == "words":
            p = {**p, "trace_text": text[:300]}
        return p
    s = replace(s, page_list=[page(dict(p)) for p in (s.page_list or [])], pack_words=text[:1200], **own)
    return replace(s, trace_text=text[:300]) if s.gen == "trace" and s.trace_source == "words" else s


def _value(text):
    """A --set value: JSON where it reads as JSON (7, true, 0.25, ["a"]), else the text as it is."""
    try:
        return json.loads(text)
    except ValueError:
        return text


def with_sets(s, pairs, warn):
    """The settings with each KEY=VALUE on top, checked as a file's settings are (Settings.from_dict): a key that
    isn't a setting is an error; a value that isn't allowed falls back, and warn() says so."""
    known = {f.name for f in fields(Settings)}
    for pair in pairs:
        key, eq, text = pair.partition("=")
        key = key.strip()
        if not eq or not key:
            raise CliError(f"--set {pair!r}: write it as KEY=VALUE, e.g. --set maths_kind=times")
        if key not in known:
            raise CliError(f"--set: there's no setting {key!r} (inkline list settings shows them)")
        value = _value(text)
        s = Settings.from_dict({**s.to_dict(), key: value})
        got = getattr(s, key)
        if got != value and not (isinstance(got, (int, float)) and not isinstance(value, bool)
                                 and isinstance(value, (int, float)) and got == value):
            warn(f"--set {key}={text}: not allowed, so {key} is {json.dumps(got, ensure_ascii=False)}")
    return s


def build(a, warn=lambda m: None):
    """(State, class set as jobs.job takes it: {copies, vary, answers, names, levels, answer_book}) for the command."""
    from . import classset
    from inkengine import pack, term
    state, kept = base_state(a)
    s = state.settings
    if a.age:
        s = with_age(s, a.age)
    if a.complexity is not None:
        s = replace(s, complexity=a.complexity)
    if a.title is not None:
        s = replace(s, title=a.title[:80])
    if a.name_line:
        s = replace(s, name_line=True)
    if a.paper:
        s = replace(s, paper=a.paper)
    if a.landscape:
        s = replace(s, orient="landscape")
    if a.goal is not None:
        s = replace(s, curriculum="" if a.goal == "none" else a.goal)
    if a.booklet:
        s = replace(s, booklet=True, pages=max(2, min(40, a.booklet)), page_list=[])
    if a.mix:
        s = replace(s, mix=True)
    if a.fold:
        s = replace(s, fold=True)
    if a.pack:
        s = replace(s, pack_theme=a.pack, pack_words=(a.words or s.pack_words)[:1200],
                    pack_weeks=max(1, min(term.MAX_WEEKS, a.weeks or 1)))
    elif a.words is not None:
        s = with_words(s, a.words)
    s = with_sets(s, a.set or [], warn)
    if a.pack:
        seeds = [(s.seed + k * 7919) & 0xFFFFFFFF for k in range(5 * term.MAX_WEEKS)]
        if s.pack_weeks > 1:
            s = replace(s, **term.term(s, seeds[:5 * term.weeks_for(s)]))
        else:
            s = replace(s, **pack.week(s, seeds[:len(pack.DAYS)]))
    # the class set: the command's, else the project's own
    rows = []
    if a.names_file:
        try:
            with open(a.names_file, encoding="utf-8-sig") as f:
                rows = classset.parse_class(f.read(), None)
        except OSError as e:
            raise CliError(f"couldn't read {a.names_file}: {e.strerror or e}") from None
    elif a.names is not None:
        rows = classset.parse_class(a.names, None)
    elif kept and not a.copies:
        rows = classset.parse_class(kept.get("names", ""), None)
    if len(rows) > classset.MAX_COPIES:
        raise CliError(f"at most {classset.MAX_COPIES} names in one class set (there are {len(rows)})")
    if rows and not classset.takes_names(s):
        s = replace(s, name_line=True)   # names go on the Name line, so it's on (as the app asks for)
    copies = len(rows) or a.copies or (kept or {}).get("copies", 1)
    if not 1 <= copies <= classset.MAX_COPIES:
        raise CliError(f"--copies: 1 to {classset.MAX_COPIES}")
    if a.no_answers:
        s = replace(s, key=False)
    elif a.answers and s.booklet:
        s = replace(s, key=True)
    state.settings = s
    cs = {"copies": copies, "vary": False if a.alike else (kept or {}).get("vary", True),
          "answers": bool(a.answers) or (bool((kept or {}).get("answers")) and not a.no_answers),
          "names": [n for n, _lv in rows], "levels": [lv for _n, lv in rows],
          "answer_book": bool(a.answer_book) or bool((kept or {}).get("answer_book"))}
    return state, cs


# --- making it -----------------------------------------------------------------------------------------------------
def make_job(state, cs, only=""):
    """The jobs.Job for the state and class set; a single page with answers (one copy) gets its answer page after it."""
    from . import jobs
    from .classset import copies_have_answers
    s = state.settings
    single = not (cs["copies"] > 1 or cs["names"]) and not s.booklet and not s.poster and s.mode == "make"
    if single and cs["answers"] and copies_have_answers(s):
        from inkengine.page import PageSpec, answer_page, draw_page, geometry, layout_answer_page, pattern_name, \
            single_page
        g, puzzle = geometry(s), single_page(s)
        key = layout_answer_page(puzzle) if puzzle.layout else answer_page(
            [PageSpec(gen=puzzle.gen, seed=puzzle.seed, c=puzzle.c, label=f"{pattern_name(s.gen, s)} {s.seed}")])
        pages = [puzzle, key]
        return jobs.Job(jobs.base_name(state) + "-with-answers", "page", 2, s.orient, g,
                        lambda ctx, i: draw_page(ctx, g, pages[i], s), answers=1)
    try:
        return jobs.job(state, only=only, copies=cs["copies"], vary=cs["vary"], answers=cs["answers"],
                        names=cs["names"], answer_book=cs["answer_book"], levels=cs["levels"])
    except ValueError as e:   # --pages that don't make sense
        raise CliError(f"--pages: {e}") from None


def write_pdf(path, state, j):
    """The job as a PDF at path, as Save PDF writes it."""
    from PySide6.QtGui import QPdfWriter
    from . import jobs
    dev = QPdfWriter(path)
    dev.setPageLayout(jobs.page_layout(state.settings, j.orient))
    dev.setResolution(j.geometry.dpi)
    dev.setTitle(j.name)
    dev.setCreator("Inkline")
    ok = jobs.run(j, dev)
    del dev   # the file is finished when the writer goes
    if not ok or not os.path.exists(path):
        raise CliError(f"couldn't write {path}: check the folder exists and can be written to")


def describe(j):
    """What was made, in English: "30 copies and 8 answer pages", "a 12-page booklet"."""
    pages = j.count - j.answers
    if j.label == "booklets":
        books = f"{j.copies} booklet{'s' if j.copies != 1 else ''}"
        return f"{books} and a {j.answers}-page answer book ({j.count} pages)" if j.answers else f"{books} ({j.count} pages)"
    if j.label == "copies":
        n = pages // 2 if j.backs else pages
        extra = f" and {j.answers} answer page{'s' if j.answers != 1 else ''}" if j.answers else ""
        return f"{n} cop{'ies' if n != 1 else 'y'}{extra}"
    if j.label == "page":
        return "a page and its answer page" if j.answers else "a page with its card backs" if j.backs else "a page"
    if j.duplex:
        return f"a fold-and-staple {j.label}, {j.count // 2} sheets (print double-sided, flipping on the short edge)"
    return f"a {j.count}-page {j.label}" if j.count != 1 else f"a {j.label}"


def make(a, out=print, warn=None):
    warn = warn or (lambda m: print(f"inkline: note: {m}", file=sys.stderr))
    ext = os.path.splitext(a.out)[1].lower()
    if ext not in OUTPUTS:
        raise CliError(f"-o {a.out}: end the name in .pdf, .png or .svg")
    state, cs = build(a, warn)
    s = state.settings
    from inkengine import output
    from inkengine.page import single_page
    from .render import view
    if ext != ".pdf":
        many = cs["copies"] > 1 or cs["names"] or view(state).kind in ("booklet", "fold", "photobook") or a.answers
        if many:
            raise CliError(f"{ext[1:].upper()} saves one page: use a .pdf for copies, booklets and answer pages")
        output.write(a.out, s, single_page(s, state.photo))
        out(f"wrote {a.out}: a page (seed {s.seed})")
        return 0
    j = make_job(state, cs, a.pages or "")
    write_pdf(a.out, state, j)
    out(f"wrote {a.out}: {describe(j)} (seed {s.seed})")
    return 0


# --- listing -------------------------------------------------------------------------------------------------------
def listing(what, out=print):
    from inkengine.i18n import tr
    if what == "patterns":
        from .layout import GROUPS, GROUP_NAMES
        from inkengine.patterns import NAMES
        for group, gens in GROUPS:
            out(f"{tr(GROUP_NAMES[group])}:")
            for g in gens:
                if g in NAMES:
                    out(f"  {g:<13} {tr(NAMES[g])}")
    elif what == "templates":
        from . import starters
        for st in starters.load_all():
            shown = st.shown()
            out(f"{st.key:<20} {shown.name}")
    else:   # settings, with the choices each takes
        from inkengine.page import RANGES, _choices
        choices = _choices()
        for f in fields(Settings):
            if f.name in ("page_list", "layout", "page_seeds"):
                continue   # a booklet's own pages and a page arranged by hand come from a template or project
            default = getattr(Settings(), f.name)
            note = (" (" + ", ".join(json.dumps(c, ensure_ascii=False) for c in sorted(choices[f.name], key=str)) + ")"
                    if f.name in choices else
                    f" ({RANGES[f.name][0]} to {RANGES[f.name][1]})" if f.name in RANGES else "")
            out(f"{f.name} = {json.dumps(default, ensure_ascii=False)}{note}")
    return 0


# --- the command line ----------------------------------------------------------------------------------------------
def parser():
    ap = argparse.ArgumentParser(prog="inkline", description="Make Inkline's pages without its window.",
                                 epilog="The window: inkline (no command). More: inkline make --help")
    sub = ap.add_subparsers(dest="command", required=True)
    mk = sub.add_parser("make", help="make a PDF (or a PNG or SVG of one page)",
                        description="Make a page, a booklet, a worksheet pack or a class set, as Save PDF does.",
                        epilog='e.g. inkline make sudoku --age 7-9 --copies 30 --answers -o sudoku.pdf')
    src = mk.add_argument_group("what to make (one of)")
    src.add_argument("pattern", nargs="?", help="a pattern (inkline list patterns)")
    src.add_argument("--template", metavar="NAME", help="a starter template (inkline list templates) or a .inklinetemplate file")
    src.add_argument("--project", metavar="FILE", help="a project saved by Inkline (.inkline), class set and all")
    mk.add_argument("-o", "--out", required=True, help="the file to write: .pdf, or .png / .svg for one page")
    pg = mk.add_argument_group("the page")
    pg.add_argument("--age", choices=AGE_CHOICES, help="set things for an age, as Age on Create does")
    pg.add_argument("--complexity", type=int, choices=range(1, 11), metavar="1-10")
    pg.add_argument("--seed", type=int, help="the design number (default: a new one each time)")
    pg.add_argument("--title")
    pg.add_argument("--name-line", action="store_true", help='a "Name ____" line')
    pg.add_argument("--lang", choices=sorted(i18n.LANGUAGES), help="the page's language (default: the window's)")
    pg.add_argument("--paper", choices=["letter", "a4"])
    pg.add_argument("--landscape", action="store_true")
    pg.add_argument("--goal", choices=["england", "us", "none"],
                    help="print the learning goal under each page (England's National Curriculum or US Common Core)")
    pg.add_argument("--words", help="your words: a word search's, or a spelling pack's (a ; between weeks)")
    pg.add_argument("--set", action="append", metavar="KEY=VALUE",
                    help="any other setting, e.g. --set maths_kind=times (inkline list settings); may be repeated")
    bk = mk.add_argument_group("booklets and worksheet packs")
    bk.add_argument("--booklet", type=int, metavar="PAGES", help="a booklet of 2-40 pages of the pattern")
    bk.add_argument("--mix", action="store_true", help="the booklet's pages each a different pattern")
    bk.add_argument("--fold", action="store_true", help="print as a fold-and-staple book")
    bk.add_argument("--pack", metavar="THEME",
                    help="a week of worksheets on a theme (animals, food, ...) or spelling with --words")
    bk.add_argument("--weeks", type=int, metavar="1-8", help="with --pack: a term of that many weeks, getting harder")
    cl = mk.add_argument_group("copies and class sets")
    cl.add_argument("--copies", type=int, metavar="N", help="how many copies, each with its own design")
    cl.add_argument("--alike", action="store_true", help="copies all the same design")
    cl.add_argument("--names", metavar="LIST", help='one copy each, the name on it: "Ava, Ben (4-6), Cara (10+)"')
    cl.add_argument("--names-file", metavar="FILE", help="the names in a text file, one per line (a level after a name too)")
    cl.add_argument("--answers", action="store_true", help="answer pages (after the copies; a booklet's at its back)")
    cl.add_argument("--no-answers", action="store_true", help="leave a booklet's answer pages out")
    cl.add_argument("--answer-book", action="store_true", help="booklets: every booklet's answers in one book at the end")
    cl.add_argument("--pages", metavar="LIST", help='only some of a booklet\'s pages: "3-5, 8, cover, answers"')
    ls = sub.add_parser("list", help="what there is to make", description="List patterns, starter templates or settings.")
    ls.add_argument("what", choices=["patterns", "templates", "settings"])
    return ap


def _language(code):
    """--lang, else View → Language's choice, else the system's: the language the window would open in."""
    if code:
        return code
    from . import config
    chosen = config.read("preferences.json").get("language")
    if chosen in i18n.LANGUAGES:
        return chosen
    from PySide6.QtCore import QLocale
    return i18n.system_language(QLocale.system().name())


def main(argv=None):
    ap = parser()
    a = ap.parse_args(argv)
    if a.command == "make":
        from inkengine import pack
        sources = [x for x in (a.pattern, a.template, a.project) if x]
        if len(sources) > 1:
            ap.error("make one thing: a pattern, --template or --project")
        if a.pack and a.pack not in pack.THEME_NAMES:
            ap.error(f"--pack: one of {', '.join(pack.THEME_NAMES)}")
        if a.weeks and not a.pack:
            ap.error("--weeks goes with --pack")
        if a.answers and a.no_answers:
            ap.error("--answers or --no-answers, not both")
        if a.names is not None and a.names_file:
            ap.error("--names or --names-file, not both")
    from inkengine.qt import ensure_app
    ensure_app()   # fonts and painting (offscreen when there's no display)
    i18n.set_language(_language(getattr(a, "lang", None)))
    try:
        return make(a) if a.command == "make" else listing(a.what)
    except CliError as e:
        print(f"inkline: {e}", file=sys.stderr)
        return 1


COMMANDS = ("make", "list")


if __name__ == "__main__":
    sys.exit(main())
