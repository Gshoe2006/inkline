# Chinese, Korean, stroke order and vertical writing: how they work

Simplified Chinese (`zh`, 简体中文) and Korean (`ko`, 한국어) were added in 7.0, with stroke-order practice for
Japanese kanji and Chinese hanzi and vertical writing (縦書き) for Japanese and Chinese. They follow what
[japanese-notes.md](japanese-notes.md) describes for Japanese; this note says what's different and what was decided.

## Which Chinese

Inkline's Chinese is Simplified, as written in mainland China, Singapore and Malaysia. `i18n.system_language` gives
`zh` for zh_CN, zh_SG, zh_MY and anything marked Hans; for Traditional-Chinese systems (zh_TW, zh_HK, zh_MO, Hant)
it gives English rather than imposing Simplified characters: 简体中文 is one click away under View → Language, and the
Chinese guide's languages page says so. A Traditional translation (zh_TW) would be a language of its own: its own
catalog, Traditional word lists and passages, and Noto Sans TC.

## Fonts

| File | What | Size |
| --- | --- | --- |
| `NotoSansSC-Regular.ttf`, `-Bold.ttf` | Noto Sans SC: the 3,755 hanzi of GB 2312 level 1 (which hold the 3,500 常用字 all but a few), Chinese punctuation and full-width forms, every hanzi Inkline's Chinese uses; **minus** the ~710 whose outlines are exactly those of the bundled Noto Sans JP | 1.03 MB each |
| `NotoSansKR-Regular.ttf`, `-Bold.ttf` | Noto Sans KR: the 2,350 hangul syllables of KS X 1001 (every syllable of everyday Korean), the compatibility jamo, every syllable Inkline's Korean uses; no hanja, no Latin | 0.43 MB each |
| `InklineKai-Regular.ttf` | LXGW WenKai (霞鹜文楷, a pen-written kai style made from Klee One) subset to the ~300 handwriting hanzi; renamed, as the OFL requires of a modified font with Reserved Font Names | 0.10 MB |
| `kanji-strokes.json.gz` | KanjiVG stroke paths and number places, 240 kanji | 61 KB |
| `hanzi-strokes.json.gz` | Make Me a Hanzi stroke outlines and medians, ~300 hanzi | 186 KB |

**Sharing with Japanese.** Noto Sans SC and JP are the same Source Han design; about 710 of the GB 2312 hanzi have
byte-identical outlines in both. Those are left out of the SC subset (`packaging/make_cjk_fonts.py` compares the
outlines per weight), and Chinese's font list puts the bundled Noto Sans JP straight after Noto Sans SC, ahead of any
system font, so Qt draws them from JP, identically. It saves 0.1 MB a weight; a hanzi whose Chinese shape differs from
the Japanese (骨, 直, 角...) stays in SC. Korean shares nothing useful: hangul is its own script, and Korean pages don't
print hanja. Bold is shipped as for Japanese (titles and grids are bold; Qt's synthetic bold looks poor in CJK).

`qt.cjk_families(lang)` orders the East Asian lists for a language: its own first, then the others' Noto fonts, then
the systems' (so a Chinese system font that happens to have hangul doesn't draw Korean in a Japanese window). Every
language registers all three bundled fonts, since View → Language shows 日本語, 简体中文 and 한국어 everywhere. Korean
handwriting uses Noto Sans KR itself: a Korean school-style font subset to 2,350 syllables would add ~0.8 MB.

One Qt quirk: Qt caches a font's fallback chain by its first family, so a process that switches language keeps the
first language's fallbacks. The app chooses its language once at start; the font tests run in a subprocess.

**Package growth.** Fonts, stroke data and licences are 3.33 MB uncompressed: 1.70 MB with xz (deb, rpm, Arch,
AppImage), 1.80 MB with zstd, 2.07 MB with deflate (APK, Windows installer, macOS app). The catalogs, passages and
word lists add 0.32 MB (about 0.1 MB compressed) and the two guides 0.37 MB (mostly their pictures, which don't
compress), so each package grows by about 4 MB unpacked, 2.1 MB as xz, 2.5 MB as deflate, on top of Japanese's
2.4 MB (1.2 / 1.5 MB). Reproduce them with `python3 packaging/make_cjk_fonts.py SOURCES` (the
Google Fonts static instances; the @expo-google-fonts npm packages have them) and `packaging/make_stroke_data.py`.

## Licences

- Noto Sans SC and KR, LXGW WenKai: SIL OFL 1.1, like the fonts already shipped (OFL-*.txt beside them).
- **KanjiVG**: CC BY-SA 3.0. The data file is an adaptation, distributed under CC BY-SA 3.0 with the licence text and
  the attribution KanjiVG asks for (COPYING-KanjiVG.txt); each stroke-order sheet prints "Stroke order: KanjiVG (CC
  BY-SA 3.0)". It is a separate data file the GPL program reads, not code combined with it, which is how Inkline
  already ships OFL fonts; CC BY-SA 3.0 itself isn't one-way compatible with the GPL (4.0 is), so it is kept apart
  rather than relicensed.
- **Make Me a Hanzi** (via hanzi-writer-data): Arphic Public License (its shapes come from Arphic's AR PL fonts).
  Copyleft and GPL-incompatible for combined code, but fine as a separate data file under its own licence with its
  text and the changes made (COPYING-ArphicPL.txt); the JSON is plain text, so it is its own source. The sheet prints
  "Stroke order: Make Me a Hanzi (Arphic Public License)".
- Arch installs `COPYING-*.txt`; Android packs `.gz`; the other packages ship `inkengine/fonts` whole.

## Line breaking

- Chinese is laid out character by character like Japanese (`linebreak._CJK` already covered hanzi and full-width
  punctuation); kinsoku is the same table: no line starts with ，。！？；：、」）》 or ”, none ends with “（《. A curly
  quote is a Latin character to the breaker, and joins the hanzi it belongs to.
- Korean is written with spaces between words (eojeol), so it breaks at spaces exactly as Latin text does. Only a
  word wider than a line breaks, between hangul syllables (`_hangul_pieces`, a separate section at the end of
  linebreak.py), punctuation staying with the syllable before it.
- SVGs write Korean as outlines too (`has_east_asian`).

## Puzzles

- One hanzi or one hangul syllable to a square (`i18n.grid_letters`), as Chinese 填字游戏 and Korean 낱말 퍼즐 do.
  Word searches fill gaps with characters from the language's own word lists, weighted as they occur.
- Hanzi and syllables number in the thousands, so few words share one: the crossword themes add linking words
  (`LINKS` in words_zh.py / words_ko.py) that share characters with the others. Chinese and Korean crosswords still
  cross fewer words than alphabetic ones (4-9 at complexity 5 against Japanese's 9); better-connected lists are a
  good job for a native reviewer.
- Chinese clues carry the answer's pinyin, printed in brackets up to complexity 4 (看拼音写词语, which first-years
  do), left off above.
- Cryptogram: each character of the saying is a letter, numbered for that saying only (codes stay under 30).
- Word ladder: no list yet in either language; English words with the usual note, as for Japanese.
- Logic puzzle: Korean particles depend on the word's last sound (을/를, 은/는), so each clue form carries its own
  particle (사과를, 귤을) and the children's names all end in a vowel; Chinese templates need no inflection.
- Sound sort: Chinese children learn pinyin first, so the stages sort words (each with its pinyin) by the initial
  of their first syllable: b p m f d t, then n l g k h j, then q x zh ch sh z. Radicals were the alternative; they
  come later, with characters. Korean sorts by first consonant (ㄱ-ㅂ, then ㅅ ㅇ ㅈ ㅊ ㅍ ㅎ), then by the final consonant
  (받침) heard, each word having exactly one.

## Handwriting and stroke order

- Chinese: hanzi in 田字格 (the squares with a dotted cross Japanese uses), in Inkline Kai; "Small letters" are
  pinyin on four lines (四线三格), Latin print. Korean: the 24 jamo, then syllables of the 가갸거겨 chart, in squares.
- **Stroke order** (Japanese and Chinese): each character large, its strokes numbered where they start (KanjiVG's
  number positions; for hanzi just up and left of the median's first point, with a white edge so a number on a stroke
  still reads), a strip of small squares adding one stroke at a time (the new one in ink, the earlier ones grey),
  grey copies to trace and empty squares. Kanji: school year 1 up to complexity 5, years 1-2 from 6. Hanzi: the first
  120 of ~300 first-year characters, then all. KanjiVG strokes are centre lines drawn with a round pen; Make Me a
  Hanzi's are filled outlines (a kai shape), so the two languages' sheets look a little different.
- Korean stroke order isn't offered: no comparable free data was at hand, and hangul strokes follow a few general
  rules children learn from the jamo.

## Vertical writing

`inkengine/vertical.py` lays text out in columns, right to left, one character per cell (Qt has no vertical layout):
brackets, ー, dashes, ellipses and ：； turned a quarter turn (so 「 reads as ﹁), 、。，． moved to the top right of
their cell, small kana nudged up and right, ！？ centred by their ink (Chinese fonts set them left), curly quotes
written as corner brackets, one or two digits upright across a cell (縦中横), longer Latin runs turned. Columns break
with linebreak's rules. It draws through the ordinary canvas (translate + transform), so PNG, PDF and SVG all work.

**Writing direction** (Across / Down) is on the reading pattern and handwriting, in Japanese and Chinese only (hidden
in other languages). A reading page written down is in tiers (段): the title and passage, then the questions in a tier
of their own, with a circle at the head of each choice (ア イ ウ in Japanese) and a tall box for written answers;
2 or 3 tiers, at the largest size that fits. Handwriting squares become columns, the model at the top.

## Still to do

- A native speaker's review of everything: the catalogs, guide pages, word lists, passages, clue pinyin.
- Word ladders in Chinese and Korean; better-connected crossword lists.
- Traditional Chinese as a language of its own.
- Vertical text for the logic grid's labels and the crossword's clues (pages other than reading and handwriting are
  written across).
