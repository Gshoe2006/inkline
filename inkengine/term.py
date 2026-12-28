"""Term planner: several weeks of worksheet packs in one booklet, getting harder week by week, without repeats.

A term is 2 to 8 weeks (a booklet holds at most 40 pages, so 8 weeks of five sheets). Each week is a worksheet
pack (pack.py) with the same five days, and it changes from week to week:

- on a theme, each week has the next theme in turn (animals, food, space, ocean, weather, sports), starting with
  the theme chosen, so the crosswords and word searches don't repeat their words; a seasonal theme chosen comes
  first, then the topics;
- on sight words, each week has twelve words the term hasn't used yet, until the stage's list runs out (about
  three weeks), then the list starts again in a new order, so later weeks revise the earlier words;
- on spelling words, the weeks' words are separated by ";" (or typed on lines of their own): the term is as long
  as the weeks typed, up to Weeks.

Every week starts at the age's level (ages.py), and the last week has gone half the way to the next age's (at least
one step harder; for ages 10+, two steps), the weeks in between evenly spread. The age's sums and handwriting
stay the same all term.

It's an ordinary booklet afterwards, as a pack is: a cover with a name line, page numbers, and the answer pages
at the end, and any page can be changed in the page list.
"""

import re

from . import ages, i18n, pack
from .listsep import SEMICOLONS
from .patterns import words
from .rng import mulberry32

MIN_WEEKS, MAX_WEEKS = 2, 8   # a booklet holds 40 pages: 8 weeks of five
TOPICS = ("animals", "food", "space", "ocean", "weather", "sports")   # the themes a term goes round, a week each
RISE = 0.5   # how far towards the next age's level the last week goes


def themes(first, n):
    """The theme of each of n weeks: the one chosen, then the topics in turn from there."""
    if first not in pack.THEMES:
        first = "animals"
    if first in TOPICS:
        start = TOPICS.index(first)
        return [TOPICS[(start + w) % len(TOPICS)] for w in range(n)]
    return [first] + [TOPICS[w % len(TOPICS)] for w in range(n - 1)]   # a seasonal theme, then the topics


def week_lists(text):
    """A term's spelling words: a list of words for each week typed, the weeks separated by ";" (or the Arabic or full-width one) or new lines (the
    words in a week as in pack.spelling_list), weeks with no words left out."""
    out = [pack.spelling_list(part) for part in re.split(rf"[{SEMICOLONS}\r\n]+", text or "")]
    return [w for w in out if w]


def sight_weeks(stage, n, seed):
    """Twelve sight words for each of n weeks, from the stage's list in the current language: none repeated until
    every word has had a week, then round again in a new order."""
    pool = words.THEMES_BY_LANGUAGE.get(i18n.LANG, words.THEMES)[stage].split()
    rnd = mulberry32(seed ^ 0x7E2A)
    size = min(pack.SIGHT_WEEK, len(set(pool)))
    queue, out = [], []
    for _ in range(n):
        week = []
        while len(week) < size:
            if not queue:   # every word has had its turn: round again, in a new order
                queue = pool[:]
                for i in range(len(queue) - 1, 0, -1):
                    j = int(rnd() * (i + 1))
                    queue[i], queue[j] = queue[j], queue[i]
            # a word already in this week (where a round ends and the next begins) waits for the week after
            k = next((i for i, x in enumerate(queue) if x not in week), None)
            if k is None:
                queue = []
                continue
            week.append(queue.pop(k))
        out.append(week)
    return out


def harder(gen, age, base, week, n):
    """A sheet's complexity in week (0-based) of n: the age's level (base) at first, rising evenly to the last week's."""
    if n < 2:
        return base
    nxt = {"4-6": "7-9", "7-9": "10+"}.get(age)
    top = base + 2 if nxt is None else base + max(1, round((ages.COMPLEXITY.get(gen, {}).get(nxt, base) - base) * RISE))
    top = min(10, max(base, top))
    return base + round((top - base) * week / (n - 1))


def weeks_for(s):
    """How many weeks the term will have: Weeks, but no more than the weeks of spelling words typed."""
    n = max(MIN_WEEKS, min(MAX_WEEKS, int(getattr(s, "pack_weeks", MIN_WEEKS))))
    if getattr(s, "pack_theme", "") == "spelling":
        n = min(n, len(week_lists(getattr(s, "pack_words", ""))))
    return n


def term(s, seeds):
    """The settings for a term: {setting: value}, with page_list holding every week's five pages in order. s: the
    settings now (pack_theme, pack_words, pack_days, pack_weeks and the age); seeds: one per page, five per week
    (at least 5 × weeks_for(s)). A spelling term with no words is a term on animals."""
    age = s.age if s.age in ages.EXTRAS else pack.DEFAULT_AGE
    chosen = getattr(s, "pack_theme", "animals")
    n = weeks_for(s)
    if chosen == "spelling":
        lists = week_lists(s.pack_words)
        if not lists:
            chosen, n = "animals", max(MIN_WEEKS, min(MAX_WEEKS, int(s.pack_weeks)))
    if chosen == "spelling":
        plan = [("spelling", ", ".join(w)) for w in lists[:n]]
    elif chosen in pack.SIGHT:
        plan = [("spelling", ", ".join(w)) for w in sight_weeks(chosen, n, seeds[0])]
    else:
        plan = [(t, None) for t in themes(chosen, n)]
    pages = []
    out = {}
    for w, (theme, spelling) in enumerate(plan):
        out = pack.week(s, list(seeds[w * 5:w * 5 + 5]), theme=theme, age=age, spelling=spelling)
        for p in out["page_list"]:
            p["complexity"] = harder(p["gen"], age, p["complexity"], w, n)
        pages += out["page_list"]
    first = pages[0]
    return {**out, "page_list": pages, "pages": len(pages), "pack_theme": chosen,
            **{k: v for k, v in first.items() if k != "seed"}}


def pages_needed(s, weeks):
    """How many seeds a pack takes: five for a week (weeks 1), five a week for a term."""
    return 5 * (weeks_for(s) if weeks > 1 else 1)


def plan(s, seeds, weeks):
    """The settings Make a week (weeks 1) or Make a term would give: {setting: value}. seeds: pages_needed(s, weeks)
    of them. The preview draws these before anything changes; Make uses the same seeds, so it makes what was shown."""
    return term(s, seeds) if weeks > 1 else pack.week(s, list(seeds[:5]))
