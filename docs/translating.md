# Helping translate Inkline

Inkline is in English, Spanish, French, Brazilian Portuguese, German, Italian, Dutch, Polish, Swedish, Japanese, Ukrainian,
Russian, Simplified Chinese, Korean, Arabic and Hebrew. The
translations were written without a native speaker, so they're probably understandable but not always natural, and
some may be plain wrong. If you speak one of these languages, you can help a lot by reading through them and
suggesting better wording. You don't need to know any programming.

In Inkline, **Help → Help translate Inkline…** says which languages still need a native speaker's check and
opens the review pages, at your language's page if it's one of them.

## 1. Open the review page

Every string Inkline shows in its window or prints on a page, the word lists its puzzles use and each page of the
user guide are listed side by side with the English at
**[gshoe2006.github.io/inkline](https://gshoe2006.github.io/inkline/)**: one page for each language (and one with
every language), with how many strings in each have been reviewed. Nothing to install and no programming:

1. Open your language's page in any browser. Search, or filter to what still needs review, to one kind of text
   (the window, printed pages, word lists, pages of the user guide), or, on the page with every language, to one
   language (its box at the top shows how far its review has got: "120 of 1490 reviewed").
2. Each translation is in a box: **change it right there**. A page of the user guide gets a big box, beside its
   English shown as it reads (headings, lists, bold), and **Expand** puts the two one above the other, full width.
   If a translation is right, tick **Fine as it is**: that counts too. A short note on why goes in **Why**. A
   change that loses a `{placeholder}` or a menu's `&`, or a guide page's headings or links, is pointed out as you
   type.
3. Press **Send my changes** at the bottom. It lists what you changed and ticked, and **Open GitHub with this
   filled in** opens a "Suggest a better translation" issue with them already in it: read it over and press
   *Create*. If the changes are too long to fit in a link (a few guide pages), the button is **Copy and open
   GitHub** instead: paste into the issue's *Several suggestions* box. **Save as a file** makes a CSV to attach
   instead. You need a free GitHub account.

What you type is kept in your browser (on that computer) until you send or clear it; after sending, **I've sent
them: clear them here** clears what was in the issue.

The pages are remade from the main branch whenever a translation or word list changes, so they always show what
the next release will say.

If you'd rather use a spreadsheet (CSV, for Excel, LibreOffice Calc or Google Sheets, with *Better wording* and
*Comment* columns to fill in and attach to an issue), open a
[Suggest a better translation](https://github.com/Gshoe2006/inkline/issues/new?template=translation.yml) issue
saying which language you'd like to check, and a maintainer will attach one for you.

### Making the pages and sheets yourself (maintainers)

With Python 3, PySide6 and a copy of Inkline's source:

```sh
python3 packaging/translation_sheet.py all inkline-review.html        # every language, one web page (works offline)
python3 packaging/translation_sheet.py fr inkline-fr-review.html      # just French
python3 packaging/translation_sheet.py fr                             # inkline-fr-review.csv
python3 packaging/translation_sheet.py fr --needs-review              # only what nobody has checked, newest first
python3 packaging/translation_sheet.py site out/                      # the whole site: out/index.html and a page each
```

### The review site (for the repository's owner)

[`.github/workflows/translations-site.yml`](../.github/workflows/translations-site.yml) runs `translation_sheet.py
site` and publishes the result with GitHub Pages whenever a push to `main` changes `inkengine/locale/`,
`packaging/translations/`, `packaging/translation_sheet.py` or the word lists in `inkengine/patterns/` (or when run
by hand from the Actions tab). GitHub Pages has to be switched on once, by the owner:

1. On GitHub, open the repository's **Settings → Pages**.
2. Under **Build and deployment**, set **Source** to **GitHub Actions** (not "Deploy from a branch").
3. Run the workflow once: **Actions → Translation review site → Run workflow**.

The site is then at **https://gshoe2006.github.io/inkline/**. Until Pages is switched on, the workflow's deploy
step fails; nothing else depends on it.

### What's on each row

Each row says **where** the text appears (*window*, *page* — printed on a page — a puzzle's word list, or a page
of the user guide), the **English**, the **translation**, whether it **needs review**, and a **Key** (the English
text, or for word lists and guide pages something like `@crossword: Animals` or `@help: printing`), which is what
tells the maintainers exactly which string you mean. The spreadsheet has the Key as a column; the web page puts it
in what it sends.

### What "needs review" means

A row marked *needs review* hasn't been checked by a native speaker yet. At the moment that's everything: no
translation has had a native speaker's review so far. The mark says which release the text was written (or last
rewritten) for, such as `6.1.0` or `unreleased`, and `--needs-review` puts the newest first, since those have had
the least use. Once a native speaker has checked a string — whether they changed it or said it's fine — it's
marked as reviewed and the mark goes away.

The marks are kept in [`packaging/translations/review.json`](../packaging/translations/review.json), apart from
the translations themselves.

## 2. What to look for

Read each translation as a parent, teacher or child in your country would. Is it what you'd expect to see in an
app or on a worksheet? Some things to keep in mind:

- **Keep placeholders exactly.** Anything in curly brackets — `{name}`, `{n}`, `{age}` — is filled in by Inkline
  with a number, name or word. Keep each one, spelled exactly as in the English (don't translate `{name}`), but
  move it wherever your language's word order needs it.
- **Menu letters (`&`).** In menu items an `&` goes before the letter you press with Alt to choose it: `&File`
  shows as **F**ile. Keep exactly one `&` in each menu item, before a letter of the word, and make the letters
  different from the other items in the same menu (the Help menu has *What's new*, *Tour of the window*, *Check for
  updates…*, *Check for updates automatically*, *Help translate Inkline…* and *About Inkline*: in French these use
  N, V, M, T, D and P, each once). Only
  menu items have an `&`; elsewhere, write "and".
- **Shortcuts.** Some menu items end in a tab and a shortcut, like `&Copy page⇥Ctrl+C`: keep the tab and the
  shortcut as they are.
- **Length.** Buttons, sidebar labels and menu items have little room: aim for no more than about a third longer
  than the English, and shorter is better. A long label wraps or is cut off, especially on a phone. Printed titles
  and instructions have more room but should still fit on one or two lines. If the only good translation is much
  longer, say so in the comment and the maintainers will check it fits.
- **Formal or informal.** The translations use the informal form throughout (*tú*, *tu*, *du*, *jij*, *ty*…), in the
  window and on printed pages, which children read. Keep to it unless it really sounds wrong, and say why.
- **Consistency.** The same thing should have the same name everywhere ("booklet", "pattern", "answer pages").
  The search box on the web page helps check.
- **The same language variety.** Portuguese is Brazilian Portuguese. For Spanish, French and the others, use
  wording that works across countries where you can, and say in a comment if a word is only used in one country.

### Word lists for puzzles

The word search themes, crossword words and clues, the logic puzzle's names and things, the cryptogram's sayings,
the word ladder's words and the handwriting words are written in each language rather than translated from
English. They're printed for children to solve, so:

- **Real, common words that a child would know**, spelled the usual way. No rare, adult, rude or upsetting words,
  no brand names. Clues should be short and simple.
- **Letters**: puzzle grids drop accents (É → E), except Spanish Ñ, Polish Ą Ć Ę Ł Ń Ó Ś Ź Ż and Swedish Å Ä Ö,
  which are letters of their own in those alphabets and stay as they are (and fill the grids' gaps too). German
  writes Ä Ö Ü as AE OE UE and ß as SS. A word that's ambiguous without its accent may be a poor choice.
- **Lengths**: word search words of up to 8 letters fit every grid (longer words only appear in the bigger ones);
  crossword answers are at most 15 letters; cryptogram sayings at most 120 characters; ladder words are three,
  four or five letters, and every step of a ladder must be a real word, so a list with lots of words one letter
  apart works best.
- **Names** in the logic puzzle should be common children's first names in your language's countries, short and
  easy to tell apart.
- **Logic puzzle clues** are built from a sentence ("{who} has {x}.") and each thing's words. Where a language
  changes a word's form with the verb, a thing can give a second form for the "does not" sentences: Polish says
  *Zosia ma psa* but *Zosia nie ma psa* / *nie ma rybki* (accusative, then genitive), so each Polish pet and fruit
  lists both. Colours are said in a way that doesn't change (Polish *ubiera się na czerwono*, Swedish *har röda
  kläder*). Check a few printed clues read naturally.
- **Reading passages** (`inkengine/reading/<code>.json`) are the English ones retold in each language, with the
  same questions and the same right answers (the multiple-choice answers stay in the same order).
- **Money**: Polish sums are in złoty and grosze (1,20 zł, 45 gr) and Swedish ones in whole kronor (there are no
  öre coins any more). Japanese sums are in yen, written 120円.
- **Japanese**: the window is written in polite style (です/ます) with menu letters shown the Japanese way,
  ファイル(&F), using the English menu letter. Text printed for children is in hiragana with a space between
  phrases for the youngest (as children's books write it), adding first- and second-year kanji for older children.
  Puzzle words are in hiragana, one kana a square: small kana (ゃ ゅ ょ っ) are written full size in the grids, as
  Japanese puzzles do, and words with the long-vowel mark ー are left out. "Capital letters" and "Small letters" on
  handwriting sheets mean hiragana and katakana in Japanese, so they're translated that way. The word ladder has no
  Japanese words yet and uses English ones (the sidebar says so). See [japanese-notes.md](japanese-notes.md).
- **Ukrainian and Russian**: puzzles use the whole Cyrillic alphabet and nothing else. Ukrainian grids leave out the
  apostrophe (м'яч is МЯЧ, as Ukrainian crosswords write it) while word lists keep it; Russian grids and codes write
  Ё as Е, as Russian crosswords do, though word lists and the tracing alphabet keep Ё. Ukrainian logic clues take
  the genitive after "не" (*Оля має собаку*, *Оля не має собаки*); Russian ones keep the names in the nominative
  (*Маша держит дома собаку*, as Russian logic puzzles put it) and the accusative after "не" for a definite
  thing. Sums are in hryvnias (1,20 грн, 50 коп.; no coins under 10 kopiyok) and roubles (1,20 ₽, 45 коп.).
  Handwriting is in print letters: Playwrite has no Cyrillic. Plurals in the window avoid number agreement
  ("копій: 3" rather than "3 копії").
- **Simplified Chinese** and **Korean**: menu letters as in Japanese (文件(&F), 파일(&F)). Their word lists, clues, sayings and sentences are in `inkengine/words_zh.py` and `words_ko.py`. Chinese crossword clues end with the answer's pinyin after a `|` (printed for the youngest only); "Capital letters" and "Small letters" mean hanzi and pinyin in Chinese, jamo and syllables in Korean. Korean clue forms carry their particle (사과를, 귤을), and the logic puzzle's names end in a vowel so 는 and 예요 fit; keep it so. "There are more kana than symbols" is translated for each language's own characters. See [cjk-notes.md](cjk-notes.md).
- **Arabic and Hebrew** are written right to left; the review pages' boxes are too. Menu letters are Arabic or
  Hebrew letters (&ملف, &קובץ), each different within its menu. Menu paths are written with ← (عرض ← اللغة).
  Arabic is Modern Standard Arabic, with commands as verbal nouns (حفظ) and instructions in the imperative;
  Hebrew uses infinitives or impersonal plurals for instructions (מקלידים, לבחור) to avoid writing for one
  gender. The logic puzzle's clues are built so nothing changes with the child's gender (عند سارة الكلب,
  הכלב גר אצל נועה). Arabic grids write each letter unjoined, without vowel marks; Hebrew grids write the
  final letters in their usual form. Arabic money is the Saudi riyal (12.50 ر.س), Hebrew the shekel (12.50 ₪).
  The word ladder uses English words. See [rtl-notes.md](rtl-notes.md).

## 3. Suggest changes

**With an issue** (no programming needed): open a
[Suggest a better translation](https://github.com/Gshoe2006/inkline/issues/new?template=translation.yml) issue.
The review page's **Send my changes** fills it in for you (see step 1). By hand: fill in one suggestion —
language, where it appears, what it says now, what it should say and why — or paste several rows (what
**Copy my suggestions** on the review page gives) into the *Several suggestions* box. You can also attach a filled-in
spreadsheet. If you checked a lot of strings and found them fine, say which (for example "all of the Help menu"
or "every row in the attached sheet"): that's just as useful, since they can then be marked as reviewed.

**With a pull request**: edit `inkengine/locale/<code>.json` (the English text is the key; change only the text
after the colon), and in `packaging/translations/review.json` move each string you checked from `needs_review` to
`reviewed` for your language, with the date. Keep the files sorted and indented as they are: the easiest way is to
write your changes as a CSV and let `apply.py` (below) make the edit. Word lists are in
`inkengine/patterns/words.py`, `crossword.py`, `logic.py`, `cryptogram.py`, `ladder.py`, `trace.py`,
`drawread.py`, `phonics.py` (the sound sort's sounds and words), `wordday.py` (the words of the day) and `blanks.py`
(the fill in the blanks sentences), the memory cards' picture words in `inkengine/pictures.py`, and the reading passages in
`inkengine/reading/<code>.json`.

## 4. For maintainers: applying suggestions

`packaging/translations/apply.py` takes a CSV, checks every row, updates the translation files and the guide's
pages, and marks the strings as reviewed:

```sh
python3 packaging/translations/apply.py suggestions.csv --dry-run          # what would change
python3 packaging/translations/apply.py suggestions.csv --note "issue #140"
python3 packaging/translations/apply.py issue-140.md --dry-run             # an issue's text, copied whole into a file
python3 packaging/translations/apply.py inkline-fr-review.csv --all-checked   # a sheet whose every row was read
```

For an issue, copy its whole text (or just the ```` ```csv ```` block under *Several suggestions*) into a file:
apply.py finds the block itself. (`gh issue view 140 --json body -q .body > issue-140.md` does the same.)

It reads either the lines from **Copy my suggestions** or the issue form (`key,language,new_text`, optionally
`current_text,comment`; an empty `new_text` means "checked, fine as it is") or a filled-in review sheet (each row
with a *Better wording*; with `--all-checked` the other rows count as checked too). A new text must keep the
English's placeholders, its `&` (or lack of one) and its tab; if any row fails, nothing is written. The JSON files
are rewritten exactly as they're kept (sorted keys, one space of indent, accents as they are), so `git diff` shows
only the strings that changed.

A suggestion for a page of the user guide (`@help: <page>`, the new text the whole page) is written to
`inkapp/help/<code>/<page>.md`, and what changes in it is printed as a diff first (with `--dry-run`, only printed).
It must keep the English page's headings (as many, at the same levels), its links (the same targets, in the same
order) and name everything it puts in bold as that language's window does (as `tests/test_guide.py` checks);
otherwise nothing is written and the problem is named, so fix the text or ask the reviewer. Line ends and spaces at
the ends of lines are tidied. Suggestions for word lists are printed for editing by hand; once edited, confirm them
with a line such as `@crossword: Animals,fr,` (empty `new_text`).

`inkengine/i18n.py`'s `CHECKED` lists the languages a native speaker has checked throughout, which *Help → Help
translate Inkline…* leaves out of its list; a test says when `review.json` shows one is done.

`python3 packaging/translations/review.py` says how many strings in each language still need review, and
`--sync` marks strings added since (which count as needing review anyway) and drops strings that no longer
exist. Accelerator letters aren't checked automatically: when applying menu items, look at the other items in
the same menu.

When adding a new string in English, add its translations to all eight files as before; it counts as needing review
until someone checks it, with no change to `review.json` needed (run `review.py --sync` to record when it was
written).
