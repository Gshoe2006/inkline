# Japanese in Inkline: what it would take

Inkline's eighth and ninth languages, Polish and Swedish, were added the same way as the others: translate the window's
words, write word lists in the language and let the patterns use them. Japanese was looked at too and left out for
now. Done that way, it would ship pages that are broken, not just pages that need polishing. This note says why
and what would make it work, so it can be done properly later.

## What's in the way

### 1. Text layout assumes spaces between words

Every pattern that prints sentences wraps them by splitting at spaces: the reading passages and their questions
(`patterns/reading.py`), the logic puzzle's clues and instructions (`patterns/logic.py` `_wrap`, which the ladder,
cryptogram and others reuse), the crossword clues, draw what you read, the reward certificate, the worksheet
instructions and the sidebar notes drawn on pages. There are about six wrap functions, all `text.split()`-based.
Japanese has no spaces, so a whole paragraph is one "word": it would run off the page or shrink to an unreadable
size. Wrapping needs to break between characters, following the Japanese line-breaking rules (kinsoku: no 。、」
at the start of a line, no 「 at the end). Qt's `QTextLayout` does this correctly and could replace the hand-written
wrappers in one shared helper, but every pattern's layout and its tests (which measure lines) would change.

### 2. Fonts: none of Inkline's own fonts has Japanese

Pages are drawn with `qt.FONT_FAMILIES` (Cantarell, Noto Sans, Inter, DejaVu Sans, then Segoe UI and Arial on
Windows, then the generic sans-serif) and the bundled fonts in `inkengine/fonts` (Atkinson Hyperlegible and the
Playwrite handwriting fonts), all Latin only. Japanese text would fall back to whatever the system has:

| Where | Japanese font usually there |
| --- | --- |
| Windows 10/11 | Yu Gothic, Meiryo (MS Gothic on older systems) |
| macOS | Hiragino Sans |
| Android | Noto Sans CJK (system fallback) |
| Linux desktops | often Noto Sans CJK JP, IPAGothic or Takao, but not always installed |
| Flatpak | the freedesktop runtime ships no CJK font; only the host's fonts if exposed |
| AppImage / Snap / the `.run` installer | the host's fonts, which may have none |

So it needs: `FONT_FAMILIES` to name the Japanese families above (after the Latin ones, so Latin text is unchanged),
a check at start-up (`QFontDatabase.writingSystems` / `families(QFontDatabase.WritingSystem.Japanese)`) that says
plainly in the window when no Japanese font is found ("Install a Japanese font such as Noto Sans CJK to print in
Japanese"), and a README note per package. Bundling Noto Sans CJK JP is possible (SIL OFL) but costs about 5 MB per
weight even subset to JIS level 1, plus the bold weight the titles use: more than all of Inkline's fonts today. PDFs
embed the subset, so printing works wherever the font was found.

### 3. The word puzzles are built on an alphabet

Word search, crossword, word ladder, cryptogram, unscramble, missing letters, the spelling week and handwriting
tracing all assume a small alphabet of capital letters (`i18n.grid_letters`, `alphabet()`, `KEEP_LETTERS`):

- **Word search and crossword** can work in kana: words written in hiragana (or katakana for loanwords), one kana
  per square, gaps filled from the 46 basic kana (plus dakuten forms). Needs Japanese word lists in kana, a
  `grid_letters` that keeps kana and converts katakana/hiragana consistently, and small kana (ゃ ゅ ょ っ) decided
  (crossword convention writes them full size). Kanji words would be listed with their kana reading. Crossword clues
  need the new wrapping.
- **Word ladder**: changing one kana at a time is a known Japanese puzzle (しりとり is more common), but would need
  its own word list; until then it falls back to English with the note it already has.
- **Cryptogram**: 46+ kana need 46+ symbols (there are 36 shapes now) or numbers up to ~70; doable with numbers only.
- **Unscramble / missing letters / spelling**: work per kana, but "spelling" means something different in Japanese
  (kanji writing practice); a kanji practice sheet would be a new pattern.
- **Handwriting tracing**: Japanese children practise in a square grid (マス目), one character per square, with
  stroke order, not on four lines. The four-line layout in `patterns/trace.py` doesn't fit; it needs a grid layout
  and a kana font with clear school shapes (e.g. a kyōkasho-tai font, which no system reliably has).

### 4. Everything else

- About 1,150 window strings, written in a consistent polite style (です/ます for messages, short noun phrases for
  buttons), with menu accelerators shown the Japanese way, `ファイル(&F)`: the existing test that each menu item
  keeps one `&` still holds.
- Reading passages and questions (30), draw-what-you-read sentences, sayings, logic puzzle names and clue
  sentences (Japanese particles: 〜は〜を飼っています / 飼っていません work as templates without cases), picture words.
- Calendar: month names are numbers (11月), weekday headings 月 火 水 木 金 土 日; Japanese calendars usually start on
  Sunday, so `planner.first_weekday` needs `ja`. The "{month} {year}" title becomes "{year}年{month}".
- Money: yen (1, 5, 10, 50, 100, 500 coins; no subunit), written ¥120 or 120円.
- Numbers on pages stay Western digits; fractions and decimals as in English.
- `system_language("ja_JP")` → `ja`, Qt's `qtbase_ja` (Qt ships it), and the review site's language lists.

## A plan

1. One shared text-wrapping helper using `QTextLayout` (breaks between characters where the script needs it),
   used by every pattern; tests that a long unspaced string wraps inside its box. Useful on its own (long German
   compounds, URLs).
2. Japanese families in `FONT_FAMILIES`, the missing-font message, README and package notes; decide whether to
   bundle Noto Sans CJK JP (size vs. Flatpak/AppImage users).
3. `ja` in `LANGUAGES` with the UI translation, calendar, money, reading passages, sentences and logic templates.
4. Kana grids for word search and crossword; numbers-only cryptogram; ladder falls back to English with its note.
5. A マス目 handwriting layout for kana, and later a kanji practice pattern.

Steps 1 and 2 are the ones that touch every page; they're the bulk of the work and should land and be checked on
Windows, macOS, Android and a Flatpak before any Japanese text ships.
