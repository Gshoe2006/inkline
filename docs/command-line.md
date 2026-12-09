# The command line: `inkline make`

`inkline make` makes the same files as the window's **Save PDF**, without opening the window. It starts from the
same settings and draws with the same code (`inkapp/jobs.py`), so a class set, a booklet or an answer book comes out
exactly as the app would save it. Use it in scripts, for example to make next week's sheets for every class in one go.
The code is in `inkapp/cli.py` and the tests are in `tests/test_cli.py`.

| Installed with | Run |
|---|---|
| the Linux installer, a `.deb`, `.rpm`, AppImage or Snap | `inkline make ...` |
| Flatpak | `flatpak run io.github.gshoe2006.Inkline make ...` |
| Windows | `Inkline.exe make ...` from a Command Prompt or PowerShell, in Inkline's folder |
| macOS | `/Applications/Inkline.app/Contents/MacOS/Inkline make ...` |
| a source checkout | `python3 inkline.py make ...` |

## What to make

Choose one of these, or nothing for a maze:

- **A pattern**, by its key: `inkline make sudoku`. `inkline list patterns` lists the keys, grouped as the gallery
  groups them.
- **A starter template**, by its key, or **a template file**: `--template spelling-week` or
  `--template "Our week.inklinetemplate"`. `inkline list templates` lists the starter templates.
- **A project** saved by Inkline: `--project "Year 2.inkline"`. A project is made with its own designs and photos,
  and with its own class set (its copies, names and answer settings), unless the command gives its own.

`-o FILE` names the file to write. A `.pdf` can hold anything. A `.png` or `.svg` holds one page, so it can't be
used for copies, booklets or answer pages.

## The page

- `--age 4-6`, `7-9`, `10+` or `any` sets things up for an age, as **Age** on Create does: complexity, line weight
  and the age's options. A booklet's own pages each get their pattern's complexity for that age.
- `--complexity 1-10`, `--title "..."`, `--name-line`, `--paper letter|a4`, `--landscape`.
- `--seed N` sets the design number. Without it, each run makes new designs, including a template's or booklet's own
  pages. The same seed makes the same file again. A project keeps its own designs unless `--seed` is given.
- `--lang es` sets the language of the page: its words, word lists and money. Without it, the page uses the language
  of Inkline's window (**View → Language**, or the system's language). The command's own messages are in English.
- `--goal england|us|none` prints the learning goal under each page (**Page text → Learning goal**).
- `--words "because, friend, said"` puts your words on every page that uses a word list: a word search, look-say-cover,
  missing letters, a spelling test, and handwriting set to trace words. With `--pack spelling`, a `;` goes between
  the weeks' words.
- `--set KEY=VALUE` sets any other setting, for example `--set maths_kind=times` or `--set clock_task=draw`. It can be
  given more than once. Each value is checked as when a project is opened. A key that isn't a setting is an error. A
  value that isn't allowed is replaced, and the command says what it used instead. `inkline list settings` lists every
  setting with its default and the values it takes.

## Booklets and worksheet packs

- `--booklet PAGES` makes a booklet of 2 to 40 pages of the pattern. Add `--mix` to make each page a different
  pattern, and `--fold` to make a fold-and-staple book.
- `--pack THEME` makes a week of worksheets, as **Booklet → Worksheet pack** does. The theme is `animals`, `food`,
  `space` and so on, `sight1` to `sight3`, or `spelling` with `--words`. `--weeks 2` to `8` makes a term of that many
  weeks, getting harder.
- `--answers` turns a booklet's answer pages on, and `--no-answers` leaves them out.
- `--pages "cover, 3-5, answers"` makes only some of a booklet's pages, as **Print → Pages** does.

## Copies and class sets

- `--copies 30` makes 30 copies, each with its own design. Add `--alike` to make them all the same design.
- `--names "Ava, Ben (4-6), Cara (10+)"` makes one copy for each name, with the name on its Name line. A level after a
  name makes that child's copy at that age's complexity. The Name line is turned on for you.
- `--names-file class.txt` reads the names from a file instead, one per line (or separated by commas), with the same
  levels.
- `--answers` adds the answer pages after the copies. Alike copies share one answer.
- `--answer-book` collects every booklet's answers into one teacher's book after them all.

At most 100 copies or names go in one file, as in the window.

## Examples

```sh
inkline make sudoku --age 7-9 --copies 30 --answers -o sudoku.pdf
inkline make maths --names-file class.txt --set maths_kind=times --goal england -o times.pdf
inkline make --template spelling-week --words "because, friend, said, which" -o week.pdf
inkline make --template puzzle-booklet --names-file class.txt --answer-book -o puzzles.pdf
inkline make --pack spelling --words "cat, hat, mat; sun, fun, run" --weeks 2 --age 4-6 -o term.pdf
inkline make clock --age 7-9 --set clock_task=draw -o clocks.png
inkline make --project "Year 2.inkline" --pages "1-3" -o first-three.pdf
```

A week's sheets for every class, with one names file per class:

```sh
for class in classes/*.txt; do
  inkline make --template spelling-week --words "$(cat words.txt)" --names-file "$class" \
    -o "out/$(basename "$class" .txt).pdf"
done
```

## Exit codes

| Code | Meaning |
|---|---|
| 0 | the file was written; the command says what it holds and its seed |
| 1 | it couldn't be made: a file that can't be read or written, or a pattern, template or setting that doesn't exist. The message says which |
| 2 | a mistake in the command, such as two things to make, `--weeks` without `--pack`, or no `-o` |

Notes, such as a `--set` value that was replaced, go to standard error.
