# Japanese in Inkline: how it works

Japanese (`ja`, 日本語) was added in 6.6. It was left out of 6.5 because four things assumed a language written
with spaces and a small alphabet; this note says how each was solved, so the next language with a different script
(Chinese, Korean) can follow it, and what still falls back.

## 1. Line breaks without spaces

`inkengine/linebreak.py` is the one line breaker for every page's sentences: reading passages and their questions,
logic clues and instructions (the ladder and cryptogram reuse them), crossword clues, draw what you read, the
coordinates and battleships instructions, and the words on memory cards; `inkapp/layout.two_lines` uses it for
Japanese pattern names on the tiles. It measures with the page's own `ctx.measure_text`, so lines are measured in
the font they're drawn in.

- Text with spaces breaks at spaces, exactly as the old wrappers did (`tests/test_linebreak.py` compares every
  English and German text with them at several sizes and widths).
- A run without spaces that fits on a line of its own isn't broken: Japanese written with a space between its
  phrases (分かち書き, as children's books are, and as Inkline's pages for the youngest are) breaks only at the
  spaces.
- A longer run breaks between characters, following kinsoku: no line starts with 、。」）ー, a small kana or other
  closing marks (`NO_START`), none ends with 「（ or other opening marks (`NO_END`). Latin words and numbers inside
  Japanese stay whole.

It's rule-based rather than QTextBoundaryFinder, whose UAX #14 breaks would also have changed Latin text (after
hyphens, for one).

## 2. Fonts

None of Inkline's Latin fonts has Japanese, and not every system has a Japanese font (the Flatpak runtime has none of
its own; Flatpak, Snap, AppImage and the `.run` installer see the host's fonts, which may have none). So Inkline
ships two, both SIL OFL, subset with fontTools to the characters it prints:

| File | What | Size |
| --- | --- | --- |
| `NotoSansJP-Regular.ttf`, `NotoSansJP-Bold.ttf` | Noto Sans JP: kana, punctuation, full-width forms, the 2,965 JIS X 0208 level 1 kanji | 1.09 MB each |
| `KleeOne-Regular.ttf` | Klee One: kana in a pen-written school style and the 240 kanji of school years 1 and 2, for handwriting sheets | 0.25 MB |

That's 2.4 MB added to every package: about 1.2 MB compressed with xz (deb, rpm, Arch, AppImage), 1.3 MB with zstd
and 1.5 MB with deflate (APK, the Windows installer, the macOS app). The full Noto Sans CJK JP is about 16 MB a
weight, and Noto Sans JP 5.7 MB before subsetting; JIS level 1 covers the jōyō kanji children meet and almost every name.

`qt.FONT_FAMILIES` lists the Latin fonts first (unchanged, so Latin text is drawn as before; macOS and Android name
their generic fallback, Helvetica and Roboto, before the Japanese ones), then `CJK_FAMILIES`: Noto Sans CJK JP where
installed, the bundled Noto Sans JP (registered on first use), then Source Han Sans, Hiragino, Yu Gothic, Meiryo,
IPA, Takao, VL Gothic, MS Gothic and Droid Sans Fallback for rarer kanji. Naming Japanese families stops Qt from
falling back to a Chinese font, whose kanji have Chinese shapes. PDFs embed the font (Qt writes a CID TrueType
subset, so the text is searchable); SVGs write Japanese as outlines, since the viewer may have no Japanese font. In
Japanese, the window's stylesheet lists the same fonts before its generic fallback.

`qt.japanese_family()` says which font Japanese will use, or "" when there's none (a package that left
`inkengine/fonts` out, on a system without a Japanese font): choosing 日本語 under View → Language then says so in
the language in use, and the guide's troubleshooting page says what to install. Debian and RPM packages *suggest*
fonts-noto-cjk / google-noto-sans-cjk-fonts and Arch lists noto-fonts-cjk as optional; not *recommends*, which
apt installs by default and which would add 60 MB for everyone when the bundled font already covers Japanese.

## 3. Puzzles

- **Word search and crossword**: words in hiragana (loanwords too, as books for young children write them), one
  kana a square. `i18n.kana()` writes katakana as hiragana and small kana full size (きって → きつて), as Japanese
  puzzles do; the word search's list shows the word as written (`words.shown`). Words with ー are left out of the
  lists. Gaps are filled from the 71 kana of `ALPHABETS["ja"]`, the 46 plain ones twice as often. Kana words are
  short and share fewer letters than English, so the crossword themes have 14-32 words to cross enough of them.
- **Cryptogram**: each kana is a letter (71, plus A-Z for your own text), more than the 36 symbols, so Japanese
  codes are always numbers; asking for symbols says so in the sidebar. Sayings are ことわざ in hiragana.
- **Unscramble and missing letters** work per kana.
- **Word ladder**: no Japanese list yet (a kana ladder is possible, しりとり is more usual), so it uses English words
  and says so, as other languages do when their list runs short.
- **Handwriting**: rows of squares (マス目) with a dotted cross, the text in ink, then in grey to write over, then
  empty squares; "Capital letters" and "Small letters" are hiragana and katakana, in Klee One. The joined-up styles
  don't apply.
- **Logic puzzle**: clue templates end in particles (〜は〜を かっています), so nothing changes form; colours are said
  as clothes (あかい ふく). Names are in hiragana and none is also a colour (あおい).

## 4. Everything else

- About 1,170 window strings in polite style, menu letters the Japanese way, ファイル(&F), with the English letter
  (except Save PDF, which is (&D) because Print has (&P) in the same menu); the 13 guide pages; Qt's own
  `qtbase_ja`, which Qt ships; `system_language("ja_JP")` is `ja`.
- 30 reading passages, the English ones retold with Japanese names and places, the same questions and answers: the
  youngest in hiragana with spaces, then with first- and second-year kanji, then more.
- Calendar weeks start on Sunday, weekdays 日 月 火 水 木 金 土, "2026年11月". Money is yen (1, 5, 10, 50, 100 and 500
  yen coins, change from a 1000 or 5000 yen note), written 120円. Numbers stay Western digits.
- Everything is marked as needing a native speaker's review (`packaging/translations/review.json`), and the review
  site, sheet, `apply.py` and the issue form include Japanese.

## Still to do

- A native speaker's review of everything, above all the reading passages and the children's word lists.
- A Japanese word ladder list.
- Kanji stroke order (7.0: Handwriting → Stroke order) and vertical text for reading and handwriting (7.0: Writing direction) are described in [cjk-notes.md](cjk-notes.md); other pages are written across.
- The logic grid's column labels are turned sideways, as for other languages; Japanese would usually stack them.
