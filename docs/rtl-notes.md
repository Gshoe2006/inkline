# Arabic and Hebrew: how right-to-left works in Inkline

Arabic (`ar`, العربية) and Hebrew (`he`, עברית) came in 7.0. Both are written from right to left, so besides the
translations they need the window and the pages laid out the other way, text whose direction Qt knows, fonts that
work everywhere, and puzzle and calendar conventions of their own. Everything here was written without a native
speaker's check (packaging/translations/review.json marks it all as needing review).

## The window

- `theme.apply_direction()` (called by `Window()` and at start) sets the application's layout direction to right to
  left in Arabic and Hebrew. Qt then mirrors every layout: the rail is on the right, the options beside it, the
  preview on the left, menus open the other way, list views and splitters (the guide's contents) are mirrored.
- What Qt doesn't mirror, Inkline does itself: the stylesheet's sides (`theme.mirror_css`: border, padding, margin
  and text-align left and right swap, so the rail's accent bar is on its outer edge; letter-spacing goes, as spaced
  letters break Arabic's joins), layout margins that differ left and right (the sub-options' indent), a closed fold's
  arrow (it points left), the pager's and the guide's ‹ › (back is on the right and points right), the Presets popup
  (its right edge under its button), the tour's card (on the other side of the part it explains), the "rendering…"
  pill (top left), and the info bar's runs (each starts with a right-to-left mark).
- Keyboard: ← turns to the next page of a booklet (it's on the left now, as in a book in Arabic or Hebrew), → to the
  previous one. In the gallery and All patterns, the arrow keys go where they point on the screen, so ← goes to the
  next picture in reading order; the first picture is the top right one.
- The guide's pages are laid out right to left (QTextDocument's default direction); menu paths are written
  **ملف** ← **حفظ المشروع**, each name in bold on its own, so the checks that every bold name is on screen still work.
- Menu letters are Arabic or Hebrew letters (&ملف, &קובץ), each different within its menu (tests/test_i18n.py checks).
- Qt's own words come from qtbase_ar and qtbase_he, which Qt ships.

## Pages

- `Canvas.mirror(axis)` draws what follows mirrored about a vertical line, each piece of text put back the right
  way round over its mirrored place (QtCanvas and SvgCanvas; the recording canvas logs the transform).
  `page.draw_design()` draws the patterns in `patterns.RTL_MIRRORED` mirrored in Arabic and Hebrew: reading,
  logic, crossword, word search, draw what you read, sound sort, fill in the blanks, word of the day, spelling test,
  look-say-cover-write-check, handwriting, unscramble, cryptogram, calendar and reward charts. So text columns,
  numbered lines and word lists start at the right; a crossword's across answers, a cryptogram's letters, an
  unscramble's boxes and a handwriting row's copies run from right to left; the calendar's first day and the
  sticker chart's first box are on the right; a token-by-token sentence (fill in the blanks) reads from the right.
- The title and "Name ____" band is mirrored (title on the right, name line on the left), and so are answer pages
  (the first answer at the top right) and several designs on a sheet (the first on the right).
- A page arranged by hand (Free layout, `arrange.py`) is drawn the same way: each box at the other side
  (`arrange.page_box`), its contents drawn as that pattern is, the Name line from the right. The layout itself is
  kept as it was made, so a template made in English puts its title on the right in Arabic and back on the left in
  English; the preview's boxes are shown, dragged and nudged where they're drawn (`arrange.shown`, mirrored back as
  they're kept). A text box's Start alignment is its right edge, and the sidebar's Alignment says Right, Centre,
  Left in that order.
- What stays left to right, decided per pattern: maths (drills, speed tests, number bonds, early maths, fractions
  and number lines, clocks, money, coordinates) is written left to right, as Hebrew writes it and as Arabic does
  with Western digits; a coordinate grid's text column is mirrored (`coords.py`), its grid isn't. The word ladder
  uses English words (neither language has a list), so only its instructions are mirrored. Pictures, mazes,
  sudoku, kakuro, nonograms and the like have no direction. Bingo's B-I-N-G-O stays as it is.
- Text direction: a line with Arabic or Hebrew letters in it (outside a left-to-right isolate) is laid out right to
  left (`linebreak.is_rtl`), so its full stop is at its left end and numbers and Latin words keep their own order
  inside it. Lines are still broken at spaces (`linebreak.wrap`); each line is its own paragraph. `i18n.ltr()` wraps
  a coordinate pair or an amount in a left-to-right isolate (U+2066…U+2069), so "(5, 10)" doesn't come out as
  "(10 ,5)" in a right-to-left line; `i18n.rtl_start()` (a right-to-left mark) starts an indented continuation line
  that has no letters of its own.
- Outlines (`canvas.text_path`): text with Arabic or Hebrew letters is laid out with QTextLayout in its direction and
  each glyph run's own font. QPainterPath.addText takes its direction from the application and, with fallback fonts,
  paired one font's glyph numbers with another's outlines (Hebrew ח came out as וו).
- SVG: Arabic and Hebrew are written as outlines, as Japanese is: an SVG viewer would need the font, Arabic shaping
  and bidi right; the outlines come from Qt's own layout, so they match the PDF and the preview.
- PDF: Qt's PDF engine embeds the subset of the font used (tests/test_rtl.py checks).
- Reading passages' answer choices are lettered أ ب ج د in Arabic and א ב ג ד in Hebrew.

## Digits

Arabic is printed with Western digits (0-9) by default, with **Page text → Digits** (shown only in Arabic) to print
Eastern Arabic digits (٠-٩) instead: the Gulf, Egypt, the Levant and Iraq teach Eastern Arabic digits in school,
Morocco, Algeria and Tunisia Western ones, and most screens use Western ones. The canvas converts digits as it draws
(`Canvas.shown`, with ٫ for a decimal point between digits); layouts, answers and the recording canvas are unchanged.
Sums stay left to right with either; schools that write sums right to left with Eastern digits would want the maths
pages mirrored too, which Inkline doesn't do (yet). Hebrew always uses Western digits.

## Calendar and money

- Hebrew weeks start on Sunday (as Israeli calendars do). Arabic weeks start on Saturday, as calendars in Egypt and
  most of the Gulf do; Morocco, Algeria and Tunisia start on Monday, so **Week starts on** now offers Saturday too.
  Month names in Arabic are the ones used in Egypt and the Gulf (يناير، فبراير…), not the Levant's (كانون الثاني…).
- Money: Hebrew uses the shekel (12.50 ₪, coins of 10 and 50 agorot and 1, 2, 5 and 10 shekels; sums in steps of
  10 agorot, the smallest coin). Arabic has no one money, so it defaults to the Saudi riyal (12.50 ر.س, coins of
  5-50 halalas and 1 and 2 riyals); **Money** chooses another (euros, dollars, pounds…). An amount is a left-to-right
  isolate, so a sum of riyals still reads left to right.

## Puzzles and words

- Arabic grids (word search, crossword, cryptogram, unscramble, word of the day's letter boxes) have one letter a
  square, unjoined (isolated forms), as Arabic word searches and crosswords print them; vowel marks and tatweel are
  dropped, the hamza forms, ta marbuta and alif maqsura kept as written. The word list writes the words joined up.
  Grids are filled from the 28 letters. A cryptogram codes a letter's forms as the letter (أ إ آ as ا, ة as ه, ى as ي)
  so there are 28 codes, few enough for symbols too.
- Hebrew grids write the five final letters (ך ם ן ף ץ) in their usual form (כ מ נ פ צ), as Hebrew crosswords do (a
  square can end one word and be in the middle of another); the list writes the words as they're spelled. Grids are
  filled from the 22 letters; vowel points are dropped.
- Word lists (14 word-search themes, 11 crossword themes with clues, sight words, the logic puzzle's names and
  things, sayings, blanks sentences, draw-what-you-read sentences, sound sorts, word-of-the-day words, picture words)
  were written for each language, not translated word by word; 30 reading passages were retold from the English
  ones with the same questions and answers.
- Logic clues are built so nothing changes with the child's gender: Arabic عند سارة الكلب ("the dog is at Sara's"),
  ملابس سارة حمراء, في صحن سارة التفاحة, رياضة سارة التنس; Hebrew הכלב גר אצל נועה, הבגדים של נועה בצבע אדום, הפרי של
  נועה הוא תפוח, הספורט של נועה הוא טניס ("the child who…" phrases use the generic masculine).
- Sound sorts: Arabic first letters, then the emphatic and throat letters (ط ض ص ظ ع), then the long vowels (ا و ي);
  Hebrew first letters, more first letters, then the final letters heard at a word's end.
- The word ladder has no Arabic or Hebrew list (ladders of real words differing by one letter would need a large
  dictionary and a native speaker): it uses English words, and the sidebar says so.

## Handwriting

- Print letters are traced in the page's fonts (Noto Naskh Arabic, Noto Sans Hebrew); **Joined-up (cursive)** uses
  Playpen Sans Arabic (TypeTogether, a hand-written Naskh made for teaching) and Playpen Sans Hebrew (the cursive
  script, כתב יד, Israeli children learn to write). Rows start at the right: the model, then copies to trace leftwards.
  Amiri was considered and left out: a classical book Naskh with many ligatures, less suited to children's tracing.
- Capital letters are the alphabet's letters; small letters are, in Arabic, each letter's shapes alone, starting,
  in the middle of and ending a word (ب بـ ـبـ ـب; two for the letters that don't join forwards), and in Hebrew the
  alphabet with its final letters in their places. The guide lines are measured from the script's letters (Hebrew
  letters hang between the middle and base lines, ל above, ק ך ן ף ץ below).

## Fonts and package size

| File | What | Size |
| --- | --- | --- |
| `NotoNaskhArabic-Regular.ttf`, `-Bold.ttf` | Noto Naskh Arabic, weights 400 and 700 of the variable font, Arabic block only | 54 KB each |
| `NotoSansHebrew-Regular.ttf`, `-Bold.ttf` | Noto Sans Hebrew, weights 400 and 700, Hebrew block and ₪ | 13 KB each |
| `PlaypenSansArabic-Regular.ttf` | Playpen Sans Arabic 400, Arabic block and basic Latin, for joined-up handwriting | 247 KB |
| `PlaypenSansHebrew-Regular.ttf` | Playpen Sans Hebrew 400 (cursive), Hebrew block and basic Latin | 198 KB |

0.58 MB in all (0.19 MB with xz, 0.32 MB with gzip), plus about 0.2 MB of translations and passages and 0.3 MB of
guide pictures. The page fonts have no Latin letters, so they can't change how Latin text looks: in Arabic and Hebrew
`qt.font_families()` puts them before DejaVu Sans (whose own Arabic and Hebrew would otherwise win on Linux); in
other languages they come after the Latin fonts. The window's stylesheet lists them in Arabic and Hebrew. They're
subset with fontTools (layout features kept, hinting dropped: Inkline prints).

## What falls back or is still to do

- Word ladders use English words.
- Maths is left to right in both languages, also with Eastern Arabic digits.
- Arabic money is the Saudi riyal unless another is chosen; there's no Egyptian pound, dirham or dinar yet.
- Arabic month names are the Egyptian/Gulf ones; there's no choice of the Levantine names.
- Joined-up handwriting in Arabic is Playpen Sans (Naskh-like); there's no Ruq'ah.
- "Easier to read" (Atkinson Hyperlegible Next) has no Arabic or Hebrew letters: their text stays in the page's fonts.
- The Japanese-specific messages ("There are more kana than symbols…") are translated but never shown in Arabic or
  Hebrew.
- Everything needs a native speaker's review.
