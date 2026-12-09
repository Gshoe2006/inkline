"""Curriculum tags: the learning goal a page practises, in England's National Curriculum or the US Common Core.

Each goal names the year (England) or grade and standard code (US) where the curriculum first asks for it, with
the statement shortened from the published wording ("…" where a long one is cut). Which goal a page has follows
what it actually asks: a maths drill up to 20 is Year 1 adding, one up to 1000 is Year 3; a clock to the hour is
Year 1, to the minute Year 3 (each pattern's own levels, read from the pattern's module, decide).

The statements are quoted in English, as the curricula publish them: they're for the teacher, and a translation
wouldn't be the published wording. The controls around them (Page text → Learning goal) are translated as usual.

Patterns with no clear goal in a curriculum (most puzzles, colouring and classroom sheets) have none: better no
goal than a made-up one. The pattern search finds every goal a pattern can have at any level (search_text), so
"year 2 fractions" or "3.OA" finds the patterns that practise it.
"""

from dataclasses import dataclass

from .i18n import tr

# Page text → Learning goal: which curriculum's goal is printed in the bottom margin ("" prints none)
FRAMEWORKS = {"": "Don't print", "england": "England (National Curriculum)", "us": "US (Common Core)"}


@dataclass(frozen=True)
class Goal:
    framework: str        # "england" or "us"
    years: tuple          # England: school years (0 is Reception); US: grades (0 is Kindergarten)
    subject: str          # "maths" or "english"
    code: str             # US: the standard ("3.OA.C.7"); England has no codes, so ""
    text: str             # the statement, in English as published (shortened)

    def stage(self):
        """ "Year 2", "Years 3 and 4", "Reception", "Grade 3", "Kindergarten". In English, as the curricula say it."""
        if self.framework == "england":
            if self.years == (0,):
                return "Reception"
            if len(self.years) > 1:
                return f"Years {self.years[0]} and {self.years[-1]}"
            return f"Year {self.years[0]}"
        return "Kindergarten" if self.years == (0,) else f"Grade {self.years[0]}"

    def line(self):
        """The goal as printed under a page: "Year 2 maths: recall and use…" or "Grade 3 · 3.OA.C.7: Fluently…"."""
        if self.framework == "england":
            subject = "EYFS" if self.years == (0,) else self.subject
            return f"{self.stage()} {subject}: {self.text}"
        return f"{self.stage()} · {self.code}: {self.text}"


def _e(years, subject, text):
    return Goal("england", tuple(years), subject, "", text)


def _u(grade, code, text):
    return Goal("us", (grade,), "english" if code[0].isalpha() else "maths", code, text)


# key: (England, US); either may be None where that curriculum has no goal for it
GOALS = {
    # --- number and calculation ---
    "addsub20": (_e([1], "maths", "add and subtract one-digit and two-digit numbers to 20, including zero"),
                 _u(1, "1.OA.C.6", "Add and subtract within 20, demonstrating fluency for addition and subtraction "
                                   "within 10.")),
    "addsub100": (_e([2], "maths", "add and subtract numbers mentally, including a two-digit number and ones, a "
                                   "two-digit number and tens, and two two-digit numbers"),
                  _u(2, "2.NBT.B.5", "Fluently add and subtract within 100 using strategies based on place value…")),
    "addsub1000": (_e([3], "maths", "add and subtract numbers mentally, including a three-digit number and ones, a "
                                    "three-digit number and tens, and a three-digit number and hundreds"),
                   _u(3, "3.NBT.A.2", "Fluently add and subtract within 1000 using strategies and algorithms based on "
                                      "place value…")),
    "missing": (_e([1], "maths", "solve one-step problems that involve addition and subtraction, using concrete "
                                 "objects and pictorial representations, and missing number problems such as 7 = ? − 9"),
                _u(1, "1.OA.D.8", "Determine the unknown whole number in an addition or subtraction equation relating "
                                  "three whole numbers.")),
    "bonds20": (_e([1], "maths", "represent and use number bonds and related subtraction facts within 20"),
                _u(2, "2.OA.B.2", "Fluently add and subtract within 20 using mental strategies.")),
    "bonds100": (_e([2], "maths", "recall and use addition and subtraction facts to 20 fluently, and derive and use "
                                  "related facts up to 100"),
                 _u(2, "2.NBT.B.5", "Fluently add and subtract within 100 using strategies based on place value…")),
    "bonds10": (_e([0], "maths", "automatically recall number bonds up to 5 and some number bonds to 10"),
                _u(0, "K.OA.A.4", "For any number from 1 to 9, find the number that makes 10 when added to the given "
                                  "number.")),
    "counting": (_e([1], "maths", "identify and represent numbers using objects and pictorial representations"),
                 _u(0, "K.CC.B.5", "Count to answer “how many?” questions about as many as 20 things…")),
    "placevalue": (_e([2], "maths", "recognise the place value of each digit in a two-digit number (tens, ones)"),
                   _u(1, "1.NBT.B.2", "Understand that the two digits of a two-digit number represent amounts of tens "
                                      "and ones.")),
    "tables2510": (_e([2], "maths", "recall and use multiplication and division facts for the 2, 5 and 10 "
                                    "multiplication tables"),
                   _u(3, "3.OA.C.7", "Fluently multiply and divide within 100.")),
    "tables348": (_e([3], "maths", "recall and use multiplication and division facts for the 3, 4 and 8 "
                                   "multiplication tables"),
                  _u(3, "3.OA.C.7", "Fluently multiply and divide within 100.")),
    "tables12": (_e([4], "maths", "recall multiplication and division facts for multiplication tables up to 12 × 12"),
                 _u(3, "3.OA.C.7", "Fluently multiply and divide within 100. By the end of Grade 3, know from memory "
                                   "all products of two one-digit numbers.")),
    "column3": (_e([3], "maths", "add and subtract numbers with up to three digits, using formal written methods of "
                                 "columnar addition and subtraction"),
                _u(3, "3.NBT.A.2", "Fluently add and subtract within 1000 using strategies and algorithms based on "
                                   "place value…")),
    "column4": (_e([4], "maths", "add and subtract numbers with up to 4 digits using the formal written methods of "
                                 "columnar addition and subtraction where appropriate"),
                _u(4, "4.NBT.B.4", "Fluently add and subtract multi-digit whole numbers using the standard "
                                   "algorithm.")),
    "multiply1": (_e([4], "maths", "multiply two-digit and three-digit numbers by a one-digit number using formal "
                                   "written layout"),
                  _u(4, "4.NBT.B.5", "Multiply a whole number of up to four digits by a one-digit whole number, and "
                                     "multiply two two-digit numbers…")),
    "multiply2": (_e([5], "maths", "multiply numbers up to 4 digits by a one- or two-digit number using a formal "
                                   "written method, including long multiplication for two-digit numbers"),
                  _u(5, "5.NBT.B.5", "Fluently multiply multi-digit whole numbers using the standard algorithm.")),
    "shortdiv": (_e([5], "maths", "divide numbers up to 4 digits by a one-digit number using the formal written "
                                  "method of short division and interpret remainders appropriately for the context"),
                 _u(4, "4.NBT.B.6", "Find whole-number quotients and remainders with up to four-digit dividends and "
                                    "one-digit divisors…")),
    # --- counting on a number line ---
    "line_ones": (_e([1], "maths", "count to and across 100, forwards and backwards, beginning with 0 or 1, or from "
                                   "any given number"),
                  _u(1, "1.NBT.A.1", "Count to 120, starting at any number less than 120.")),
    "line_steps": (_e([1], "maths", "count in multiples of twos, fives and tens"),
                   _u(2, "2.NBT.A.2", "Count within 1000; skip-count by 5s, 10s, and 100s.")),
    "line_big": (_e([4], "maths", "count in multiples of 6, 7, 9, 25 and 1000"),
                 _u(2, "2.NBT.A.2", "Count within 1000; skip-count by 5s, 10s, and 100s.")),
    "line_negative": (_e([4], "maths", "count backwards through zero to include negative numbers"),
                      _u(6, "6.NS.C.6", "Understand a rational number as a point on the number line…")),
    "line_tenths": (_e([3], "maths", "count up and down in tenths"),
                    _u(4, "4.NF.C.6", "Use decimal notation for fractions with denominators 10 or 100…")),
    # --- fractions, money, time, data, position, shape ---
    "fractions_small": (_e([2], "maths", "recognise, find, name and write fractions 1/3, 1/4, 2/4 and 3/4 of a length, "
                                         "shape, set of objects or quantity"),
                        _u(2, "2.G.A.3", "Partition circles and rectangles into two, three, or four equal shares, "
                                         "describe the shares using the words halves, thirds, half of, a third of…")),
    "fractions": (_e([3], "maths", "recognise and use fractions as numbers: unit fractions and non-unit fractions with "
                                   "small denominators"),
                  _u(3, "3.NF.A.1", "Understand a fraction 1/b as the quantity formed by 1 part when a whole is "
                                    "partitioned into b equal parts…")),
    "money_coins": (_e([2], "maths", "recognise and use symbols for pounds (£) and pence (p); combine amounts to make "
                                     "a particular value"),
                    _u(2, "2.MD.C.8", "Solve word problems involving dollar bills, quarters, dimes, nickels, and "
                                      "pennies, using $ and ¢ symbols appropriately.")),
    "money_change": (_e([3], "maths", "add and subtract amounts of money to give change, using both £ and p in "
                                      "practical contexts"),
                     _u(2, "2.MD.C.8", "Solve word problems involving dollar bills, quarters, dimes, nickels, and "
                                       "pennies, using $ and ¢ symbols appropriately.")),
    "clock_hour": (_e([1], "maths", "tell the time to the hour and half past the hour and draw the hands on a clock "
                                    "face to show these times"),
                   _u(1, "1.MD.B.3", "Tell and write time in hours and half-hours using analog and digital clocks.")),
    "clock_five": (_e([2], "maths", "tell and write the time to five minutes, including quarter past/to the hour and "
                                    "draw the hands on a clock face to show these times"),
                   _u(2, "2.MD.C.7", "Tell and write time from analog and digital clocks to the nearest five minutes, "
                                     "using a.m. and p.m.")),
    "clock_minute": (_e([3], "maths", "tell and write the time from an analogue clock; estimate and read time with "
                                      "increasing accuracy to the nearest minute"),
                     _u(3, "3.MD.A.1", "Tell and write time to the nearest minute…")),
    "data_simple": (_e([2], "maths", "interpret and construct simple pictograms, tally charts, block diagrams and "
                                     "simple tables"),
                    _u(2, "2.MD.D.10", "Draw a picture graph and a bar graph (with single-unit scale) to represent a "
                                       "data set with up to four categories…")),
    "data_scaled": (_e([3], "maths", "interpret and present data using bar charts, pictograms and tables"),
                    _u(3, "3.MD.B.3", "Draw a scaled picture graph and a scaled bar graph to represent a data set with "
                                      "several categories…")),
    "coords_first": (_e([4], "maths", "describe positions on a 2-D grid as coordinates in the first quadrant; plot "
                                      "specified points and draw sides to complete a given polygon"),
                     _u(5, "5.G.A.2", "Represent real world and mathematical problems by graphing points in the first "
                                      "quadrant of the coordinate plane…")),
    "coords_game": (_e([4], "maths", "describe positions on a 2-D grid as coordinates in the first quadrant"),
                    _u(5, "5.G.A.1", "Use a pair of perpendicular number lines, called axes, to define a coordinate "
                                     "system…")),
    "coords_all": (_e([6], "maths", "describe positions on the full coordinate grid (all four quadrants)"),
                   _u(6, "6.NS.C.8", "Solve real-world and mathematical problems by graphing points in all four "
                                     "quadrants of the coordinate plane…")),
    "symmetry": (_e([4], "maths", "complete a simple symmetric figure with respect to a specific line of symmetry"),
                 _u(4, "4.G.A.3", "Recognize a line of symmetry for a two-dimensional figure… Identify line-symmetric "
                                  "figures and draw lines of symmetry.")),
    # --- reading and writing ---
    "phonics": (_e([1], "english", "respond speedily with the correct sound to graphemes (letters or groups of letters) "
                                   "for all 40+ phonemes"),
                _u(1, "RF.1.3", "Know and apply grade-level phonics and word analysis skills in decoding words.")),
    "blending": (_e([1], "english", "read accurately by blending sounds in unfamiliar words containing GPCs that have "
                                    "been taught"),
                 _u(1, "RF.1.3", "Know and apply grade-level phonics and word analysis skills in decoding words.")),
    "spell_early": (_e([1], "english", "spell words containing each of the 40+ phonemes already taught, and common "
                                       "exception words"),
                    _u(1, "L.1.2.d", "Use conventional spelling for words with common spelling patterns and for "
                                     "frequently occurring irregular words.")),
    "spell": (_e([3, 4], "english", "spell words that are often misspelt"),
              _u(3, "L.3.2.f", "Use spelling patterns and generalizations… in writing words.")),
    "capitals": (_e([1], "english", "form capital letters"),
                 _u(0, "L.K.1.a", "Print many upper- and lowercase letters.")),
    "lowercase": (_e([1], "english", "begin to form lower-case letters in the correct direction, starting and "
                                     "finishing in the right place"),
                  _u(0, "L.K.1.a", "Print many upper- and lowercase letters.")),
    "digits": (_e([1], "english", "form digits 0-9"),
               _u(0, "K.CC.A.3", "Write numbers from 0 to 20…")),
    "printing": (_e([2], "english", "write capital letters and digits of the correct size, orientation and "
                                    "relationship to one another and to lower case letters"),
                 _u(1, "L.1.1.a", "Print all upper- and lowercase letters.")),
    "joining": (_e([2], "english", "start using some of the diagonal and horizontal strokes needed to join letters"),
                None),   # the Common Core has no handwriting beyond printing
    "sense": (_e([1], "english", "check that the text makes sense as they read, and correct inaccurate reading"),
              _u(1, "RF.1.4.c", "Use context to confirm or self-correct word recognition and understanding, rereading "
                                "as necessary.")),
    "questions_early": (_e([2], "english", "answer and ask questions about what they read"),
                        _u(1, "RL.1.1", "Ask and answer questions about key details in a text.")),
    "questions": (_e([3, 4], "english", "ask questions to improve their understanding of a text"),
                  _u(3, "RL.3.1", "Ask and answer questions to demonstrate understanding of a text, referring "
                                  "explicitly to the text as the basis for the answers.")),
    "questions_late": (_e([5, 6], "english", "ask questions to improve their understanding; retrieve, record and "
                                             "present information"),
                       _u(5, "RL.5.1", "Quote accurately from a text when explaining what the text says explicitly and "
                                       "when drawing inferences from the text.")),
    "vocabulary": (_e([3, 4], "english", "use dictionaries to check the meaning of words that they have read"),
                   _u(4, "L.4.5.c", "Demonstrate understanding of words by relating them to their opposites (antonyms) "
                                    "and to words with similar but not identical meanings (synonyms).")),
    "planning": (_e([2], "english", "plan or say out loud what they are going to write about"),
                 _u(2, "W.2.3", "Write narratives in which they recount a well-elaborated event or short sequence of "
                                "events…")),
}

# every goal a pattern can have, at any level or option (for the search)
PATTERN_KEYS = {
    "maths": ["addsub20", "addsub100", "addsub1000", "missing", "bonds20", "bonds100", "tables2510", "tables348",
              "tables12", "money_coins", "money_change"],
    "speed": ["tables2510", "tables348", "tables12"],
    "bonds": ["bonds20", "bonds100"],
    "early": ["counting", "bonds10", "placevalue"],
    "column": ["column3", "column4", "multiply1", "multiply2", "shortdiv"],
    "fractions": ["fractions_small", "fractions", "line_ones", "line_steps", "line_big", "line_negative", "line_tenths",
                  "tables348", "tables12"],
    "clock": ["clock_hour", "clock_five", "clock_minute"],
    "charts": ["data_simple", "data_scaled"],
    "coords": ["coords_first", "coords_game", "coords_all"],
    "symmetry": ["symmetry"],
    "phonics": ["phonics"],
    "ladder": ["blending"],
    "spelltest": ["spell_early", "spell"],
    "lscwc": ["spell_early", "spell"],
    "trace": ["capitals", "lowercase", "digits", "printing", "joining"],
    "drawread": ["sense"],
    "blanks": ["sense"],
    "reading": ["questions_early", "questions", "questions_late"],
    "wordday": ["vocabulary"],
    "vocab": ["vocabulary"],
    "frames": ["planning"],
}


def _tables_key(tables):
    t = set(tables)
    if t <= {1, 2, 5, 10}:
        return "tables2510"
    if t <= {1, 2, 3, 4, 5, 8, 10}:
        return "tables348"
    return "tables12"


def _addsub_key(top):
    return "addsub20" if top <= 20 else "addsub100" if top <= 100 else "addsub1000"


def key(gen, s, c):
    """Which goal a page of pattern gen practises with settings s at complexity c (1..10), or None."""
    from .patterns import bonds, clock, column, maths, speed
    c = max(1, min(10, int(c)))
    if gen == "maths":
        kind, lv = getattr(s, "maths_kind", "add"), maths.level(c)
        if kind in ("times", "divide"):
            return _tables_key(lv["tables"])
        if kind == "bonds":
            return "bonds100" if lv["bond"] > 20 else "bonds20"
        if kind == "missing":
            return "missing"
        if kind == "money":
            return "money_coins" if c <= 4 else "money_change"
        return _addsub_key(lv["top"])   # adding, taking away, both, or all mixed
    if gen == "speed":
        return _tables_key(speed.tables_for(c, getattr(s, "speed_tables", "")))
    if gen == "bonds":
        return "bonds100" if bonds.top(c, getattr(s, "bonds_to", "auto")) > 20 else "bonds20"
    if gen == "early":
        return {"tenframe": "counting", "counting": "counting", "bonds": "bonds10",
                "placevalue": "placevalue"}.get(getattr(s, "early_kind", "tenframe"))
    if gen == "column":
        kind = getattr(s, "column_kind", "add")
        if kind == "mul":
            return "multiply1" if c <= 6 else "multiply2"
        if kind == "div":
            return "shortdiv"
        return "column3" if column.digits_for(c) <= 3 else "column4"
    if gen == "fractions":
        kind = getattr(s, "frac_kind", "fractions")
        if kind == "numberline":
            return ("line_ones" if c <= 2 else "line_steps" if c <= 4 else "line_big" if c <= 6
                    else "line_negative" if c <= 8 else "line_tenths")
        if kind == "timesgrid":
            return "tables348" if c <= 6 else "tables12"
        return "fractions_small" if c <= 3 else "fractions"
    if gen == "clock":
        step = clock.level(c)["step"]
        return "clock_hour" if step >= 30 else "clock_five" if step >= 5 else "clock_minute"
    if gen == "charts":
        kind = getattr(s, "chart_kind", "tally")
        return "data_simple" if kind == "tally" or c <= 3 else "data_scaled"   # a scale from 4 (patterns.charts)
    if gen == "coords":
        if getattr(s, "coord_kind", "plot") == "battle":
            return "coords_game"
        return "coords_all" if c >= 8 else "coords_first"   # four quadrants from 8 (patterns.coords)
    if gen == "trace":
        if getattr(s, "trace_style", "print") == "joined":
            return "joining"
        return {"upper": "capitals", "lower": "lowercase", "numbers": "digits"}.get(
            getattr(s, "trace_source", "upper"), "printing")
    if gen in ("spelltest", "lscwc"):
        return "spell_early" if c <= 3 else "spell"
    if gen == "reading":
        return "questions_early" if c <= 3 else "questions" if c <= 7 else "questions_late"   # its passage levels
    return (PATTERN_KEYS.get(gen) or [None])[0]   # one goal whatever the options


def goal(gen, s, c, framework):
    """The Goal a page practises in framework ("england" or "us"), or None."""
    pair = GOALS.get(key(gen, s, c)) if framework in ("england", "us") else None
    return pair and pair[0 if framework == "england" else 1]


def page_goal(spec, s):
    """The goal printed under a design page (Page text → Learning goal), or None: a page arranged by hand, or with
    several designs, takes its first design's pattern."""
    framework = getattr(s, "curriculum", "")
    if not framework or spec.kind != "design":
        return None
    gen = spec.gen
    if s.sheet == "free" and spec.layout:
        from .arrange import first_gen
        gen = first_gen(spec.layout, spec.gen)
    from .page import drawn_level
    return goal(gen, s, drawn_level(gen, spec.c, s), framework)   # as drawn: Large print may draw fewer, easier items


def pattern_goals(gen):
    """Every goal pattern gen can have, in both curricula (for the search)."""
    out = []
    for k in PATTERN_KEYS.get(gen, []):
        out.extend(g for g in GOALS[k] if g is not None)
    return out


def search_texts(gen):
    """For the pattern search: each goal as one text, with its year or grade written out ("Year 3 Year 4" for
    Years 3 and 4), so "year 2 fractions" finds a goal that says both. In English, as the goals are."""
    out = []
    for g in pattern_goals(gen):
        stages = [f"Year {y}" for y in g.years] if g.framework == "england" and g.years != (0,) else [g.stage()]
        out.append(" ".join(w for w in [*stages, g.code, g.subject, g.text] if w))
    return out


def goal_hint(spec, s):
    """What Page text → Learning goal says under it: the page's goal, or that its pattern has none."""
    g = page_goal(spec, s)
    if g is not None:
        return g.line()
    return tr("This pattern has no learning goal in that curriculum.")
