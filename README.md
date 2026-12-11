# Inkline

A desktop app for Linux, Windows and macOS that converts photos to, or generates, black & white images for printing.

![Inkline making a mandala colouring page: the rail on the left, the gallery of patterns and the options, and the page as it will print](docs/screenshots/colouring-page.png)

More screenshots: [a week's worksheet pack](docs/screenshots/worksheet-pack.png), [all the patterns](docs/screenshots/all-patterns.png), [spot the difference](docs/screenshots/spot-the-difference.png), [a photo in halftone dots](docs/screenshots/photo-halftone.png), [a poster across four sheets](docs/screenshots/poster.png), [a maths drill for each child in a class](docs/screenshots/names.png), [the dark theme](docs/screenshots/dark-theme.png) and [the touch-screen layout on a tablet](docs/screenshots/tablet.png). They're made by `python3 packaging/screenshots.py`.

- **Make one up:** mandala colouring pages, mazes (rectangular, or shaped like a heart, star, fish, house or any word or name), dot-to-dots, sudoku and nonograms (each with exactly one solution), spot the difference (two copies of a mandala, woven tiles or contours, 5 to 10 changes to find), kakuro (cross sums, with a few starter numbers and exactly one solution), word search (themes or your own words, each word hidden exactly once), name pages in bubble letters, woven tiles, topographic contours, flow lines; mandalas, woven tiles, contours and name pages can also be colour-by-number, with repeated spaces sharing a number, a crayon key, and shaded answer pages in booklets.
- **Convert a photo:** Floyd–Steinberg, Atkinson and ordered dithering, halftone dots, engraving lines and stippling dots (both also save as SVG), solid black & white, a line drawing (colouring page), colour by number (regions of similar colour, each numbered, with a key naming the crayon to use; also saves as SVG), a nonogram puzzle that reveals the photo (always solvable by logic alone), or a dot-to-dot of the photo's main outline (20–150 numbered dots, with the joined-up answer), with rotate, zoom and pan to crop.
- **Arrange a page yourself:** *Design → On the sheet → Free layout* turns the page into boxes to move and resize on the preview (with the mouse, a finger or the arrow keys, snapping to a grid and to the other boxes): up to twelve designs, text boxes, lines, pictures (Inkline's own line pictures, or your own photos and drawings in black and white), the title and the Name line, each design with its own pattern and options. Start from one, two, three or four designs or a blank page; answer pages show each puzzle's answer in the same place, and a booklet's page can be arranged too (Help → User guide → Arranging a page).
- **Photo books:** turn several photos into one colouring-book PDF, one page each with its own crop, plus an optional cover, title, name line and page numbers.
- **Fold-and-staple books:** booklets and photo books can print two half-size pages per side, double-sided, so the sheets fold and staple into a real little book in page order.
- **Worksheet packs:** *Booklet → Worksheet pack* makes a booklet of five worksheets, one for each school day, set for the age chosen under *Age*, with a cover, name line and answer pages. On a theme (animals, food, space, ocean, weather or sports) it's a maths drill, handwriting, a crossword, a word search and a maze; on this week's spelling words (or a week of sight words) it's a spelling week: look, say, cover, write, check on Monday, a word search, missing letters, a crossword whose clues are the words' letters mixed up, and Friday's spelling test. With *Print → Copies and names* it makes a pack for every child, and the answers can go in one teacher's book. Choose each day's sheet yourself (Monday to Friday, from maths, early maths, handwriting, puzzles, clocks, reading, bingo and more); the week you choose is kept with your presets. Move *Weeks* above 1 to plan a term: up to eight weeks in one booklet, each a little harder than the last, with a new theme, new sight words or your next week's spelling words (a `;` between weeks) every week.
- **Classroom worksheets:** maths drills (adding, taking away, times tables, number bonds, sharing, missing numbers, money), fractions of shapes, number lines and times grids, telling the time (clock faces to read, or to draw the hands on), symmetry (shade the mirror half), handwriting to trace, crosswords, unscramble sheets, spelling tests (or a spelling bee: your sheet of words in rounds that get harder to spell, spare words for a tie and a table of spellers, with what each word means when it uses Inkline's words) and reading comprehension (an original passage for the age with questions), each with an answer page. Word searches, crosswords and worksheet packs have seasonal themes (autumn, Halloween, winter, spring, summer) as well as animals, food, space, ocean, weather and sports, and word searches, unscramble sheets, spelling tests and worksheet packs can use sight words for three stages of early reading.
- **Classroom paper and rewards:** squared, dot and isometric grid paper, lined paper, handwriting lines and music staves at any spacing; sticker charts and certificates, with each child's name from *Print → Copies and names*.
- **Easier to read:** *Page text → Easier to read* (on Create, or Photo) sets the worksheets' text in Atkinson Hyperlegible Next (made for readers with low vision, and recommended for dyslexia), with letters and words spaced wider; *Page text → Large print* makes the text half as big again and the lines bolder, with fewer, bigger boxes where a pattern's words or numbers would be small (about 16 pt, as large-print guidance asks); *Paper → Cream paper* tints the page on screen and in PDFs, while Print still uses white paper.
- **Early maths with pictures:** ten frames to count, number bonds to complete, tens rods and ones cubes, and shapes to count, for ages 4–6, with the answers on an answer page.
- **Bingo:** number (1–75 under B I N G O, or smaller cards for younger children), word (any theme, sight words, or your own list) and sums bingo, a different card for every child with *Print → Copies and names*, and a caller's sheet on the answer page.
- **Logic puzzles, cryptograms and word ladders:** grid logic puzzles (who has which pet, colour, fruit or sport: 3, 4 or 5 of each, with just enough clues for one answer), cryptograms (a saying, or your own text, with each letter as a number or a symbol and a few letters given in the key) and word ladders (change one letter at a time, every step a real word), each with an answer page and words in every language Inkline speaks.
- **Spelling, speed tests and drawing:** look, say, cover, write, check sheets (fold along the line to cover the words), unscramble sheets with mixed-up or missing letters, times-table speed tests (25, 50 or 100 facts from the tables you choose, mixed up or in order, times, sharing or both, a time and score box and a progress chart to colour in, with an answer page) and draw what you read (sentences for each age, or your own, each over a box to draw in).
- **Coordinates and memory cards:** plot the points to draw a picture (a house, a star, a cat… on a 0–10 grid, or in four quadrants for older children, joined up on the answer page), Battleships grids for two players, and memory cards to cut out (pictures, words and pictures, numbers and dots, or your own pairs, 8 to 24 a page) with an optional page of card backs that lands behind each card when printed double-sided.
- **Number bonds, phonics, words of the day, vocabulary and gap fills:** number bonds as part-whole circles or bar models (up to 10, 20 or 100, the whole or a part missing, 6 to 16 a page, with an answer page), phonics sound sorts (columns headed by sounds, from first sounds and short vowels to each language's letter pairs and harder spellings, with a word bank to write in or cut out and stick, small pictures where Inkline has them, and an answer page), a word of the day sheet (your word or one for the age: write it, spell it, clap it, draw it, what it means, same and opposite, use it in a sentence, how well I know it) and fill in the blanks (Inkline's sentences, or your own words or sentences with the word in [brackets], with a word bank and an answer page) and vocabulary sheets (Inkline's words to learn, harder as Complexity goes up, a theme's words or your own, each with what it means: match each word to its meaning with a line, write the word for each meaning from a word bank, and use them in sentences, with an answer page), each written in every language Inkline speaks.
- **Calendars and planners:** a month calendar for any month (next month to start with), weeks starting on Monday, on Sunday or as usual for the language, or a weekly planner with lines for each day, with a mandala, woven tiles, flow lines or contours to colour above it.
- **Booklets:** turn any pattern (or every pattern but name pages, mixed) into a multi-page PDF with a cover, a title and name line, page numbers, difficulty that ramps up page by page, a *New design for this page* button to swap any single page (answers follow), and answer pages for mazes, dot-to-dots, sudoku, word search, nonograms, spot the difference and kakuro. Or build a booklet page by page: *Edit pages one by one* lists its pages, each with a small picture and its own pattern, options and complexity (so each word search page can have its own words, and each name page its own name), to add, drag into order, duplicate (with a new design) or remove.
- **Projects:** *File → Save project* (Ctrl+S) keeps everything you're making in one `.inkline` file, with the photos inside it, so it opens again later or on another computer even if the original pictures have moved. *File → Open project…* (Ctrl+Shift+O) and *Open recent project* bring it back; the window title shows the project's name and whether it has unsaved changes. Installed from a package, project files get their own icon in your file manager and open in Inkline with a double-click; `python3 inkline.py book.inkline` does the same from a terminal. If Inkline closes unexpectedly, the next start offers to bring back the work you hadn't saved: while there's unsaved work, a copy is kept in the settings folder at most once a minute.
- **Class sets at each child's level:** *Print → Copies and names* makes a copy (or a booklet, or a week's worksheet pack) for each child with their name on it, and each child can have their own age level: type it after the name (`Ava (4-6), Ben (7-9), Cara`) or choose it per child in *Names and levels…*. That child's copy is made at that level, easier or harder, with answers to match; saved class lists and projects keep the levels. *Import names…* takes the names from the class list your school's system exports (Excel, LibreOffice or CSV, or a text file): Inkline finds the first names (preferred names where the list has them) and surnames, adds a surname's initial where two children share a first name, and shows the names before they go in. The file never leaves your computer.
- **Stained glass, grid copies and story frames:** stained glass windows to colour (an arched or round window, or the whole page, from about 10 pieces to about 150, and colour by number if you like), copy-the-grid drawing (a picture on a numbered grid to copy square by square, larger from complexity 7, with an answer page) and comic strips and story frames (comic panels with speech bubbles, a story map from beginning, middle and end to characters, setting, problem, what happens and how it ends, or a writing frame), laid out from the right in Arabic and Hebrew.
- **More maths:** Calcudoku (cages of numbers that make a sum or product, every number once a row and column, from 3 × 3 adding to 6 × 6 with all four signs, always one solution), Futoshiki (signs between the squares say which number is bigger) and Skyscrapers (numbers round the edge say how many buildings can be seen), both from 4 × 4 to 6 × 6 with one solution, Killer sudoku (cages whose numbers add up, 6 × 6 or 9 × 9) and Number path (fill the grid so each number touches the next), written methods (column adding and taking away, short and long multiplication, and short division in squared columns, the answer page showing the working), charts and data (tally charts from pictures to count, pictograms with a key, bar charts to read or draw, with questions) and loop cards (I have… who has…? cards that run round the class in one loop).
- **My word lists:** save a list of words (with a clue for each word, if you like) once, and put it into any page that takes words from the *Word lists* button beside them: word searches, spelling sheets, worksheet packs, bingo, handwriting, fill in the blanks, crosswords, vocabulary sheets and memory cards. *Edit → My word lists…* renames, changes and deletes them, and exports a list as a small `.inklinewords` file to give to another teacher (opening one adds it). They stay on your computer. Under every field where you type a page's own sentences or words, a **reading level** note says how hard they are to read in Inkline's ages (measured against its own reading passages, in each of its languages) and which words may be hard for the age chosen.
- **Templates to share:** *File → Export template…* saves the design as a small `.inklinetemplate` file to give to another teacher, and *File → Share in the gallery…* offers it to everyone; see [Sharing templates](#sharing-templates). *File → Starter templates…* has ten ready-made ones, and, if you say yes, a gallery of templates other teachers have shared ([The shared gallery](#the-shared-gallery)).
- **Presets:** twenty-seven built-in starting points (start fresh, a week's worksheet pack, colouring page, name page, maze worksheet, maze booklet, name maze, word search booklet, sudoku booklet, nonogram booklet, dot-to-dot booklet, spot the difference booklet, logic puzzle booklet, times-table speed test, memory cards with backs, Battleships, kakuro booklet, calendar for next month, colour-by-number mandala, halftone photo, engraved photo, stippled photo, colour-by-number photo, photo dot-to-dot, photo nonogram, photo colouring page, wall poster) plus your own saved settings.
- **Picks up where you left off:** settings and the current design are restored on the next start (*Presets → Start fresh* resets them). Shortcuts: Ctrl+P print, Ctrl+Shift+P add to print queue, Ctrl+S save project, Ctrl+Shift+S save project as, Ctrl+E save PDF, Ctrl+Shift+E save PNG, Ctrl+O open image, Ctrl+Shift+N new project, Ctrl+Shift+O open project, Ctrl+N new design, Ctrl+Shift+M more designs (six to choose from), Ctrl+Z undo, Ctrl+Shift+Z redo, Ctrl+H undo history, ←/→ booklet pages; **Help → Keyboard shortcuts** lists them all (the footer shows three). Recently opened photos are under *File → Open recent image*.
- **Printer test page** (*View → Printer test page*): true-size squares and rulers, edge-margin marks, every dither style and dot size, and every line weight, to check your printer at a glance.
- **Print-ready output:** Letter or A4 at 150/300 dpi, with Print, Save PNG and Save PDF at true paper size. Booklets and photo books can print or save only some pages (*Print → Paper → Print or save only*, e.g. `3-5, 8, cover`). A **print queue** gathers the week's sheets as you make them (*File → Add to print queue*, Ctrl+Shift+P), each with its own paper, copies and names, then prints them all through one print dialog or saves them as one PDF (*File → Print queue…*); it's kept until it's printed. The preview hatches the edge your printer can't reach and warns if the design runs into it.
- **Posters:** print any design or photo big across 2×1 up to 4×4 sheets, with overlap strips, trim marks and sheet labels (A1, A2…) for assembly.
- **English, Spanish, French, Portuguese, German, Italian, Dutch, Polish, Swedish, Japanese, Ukrainian, Russian, Simplified Chinese, Korean, Arabic and Hebrew:** Inkline uses your system's language, or choose one under *View → Language*. The window and everything printed are translated; word searches, crosswords and handwriting sheets use words and an alphabet in that language (Polish and Swedish puzzles keep their own letters, such as Ł, Ż, Å and Ö; Japanese puzzles are in hiragana, one kana a square, and handwriting is practised in squares; Ukrainian and Russian puzzles are in Cyrillic, with Ukrainian Ґ Є І Ї and Russian Ё written Е as Russian crosswords do; Chinese and Korean puzzles put a hanzi or a hangul syllable in each square), and money sums use that country's money (yen, hryvnias, roubles, yuan with jiao, won, shekels, riyals). Japanese kanji and Chinese hanzi can be practised with their stroke order, and Japanese and Chinese reading and handwriting sheets can be written down in columns (縦書き). Arabic and Hebrew are laid out right to left: the window is mirrored, and pages of text (reading, crosswords, word lists, handwriting, calendars) start at the right, with Arabic letters unjoined in puzzle grids and Eastern Arabic digits as an option.
- **SVG export:** generated designs save as true vector lines at real paper size, for Inkscape, Cricut/Silhouette cutting machines and laser cutters.

## Install

Each [release](https://github.com/Gshoe2006/inkline/releases) has a package for Windows, macOS and most Linux systems:

| You use | Download | Install |
| --- | --- | --- |
| Debian 12+, Ubuntu 22.04+, Linux Mint, Pop!_OS | `inkline_<version>-1_amd64.deb` | `sudo apt install ./inkline_<version>-1_amd64.deb` |
| Fedora, openSUSE Tumbleweed or Leap 16 | `inkline-<version>-1.x86_64.rpm` | `sudo dnf install ./inkline-<version>-1.x86_64.rpm` (openSUSE: `sudo zypper install --allow-unsigned-rpm …`) |
| Arch, CachyOS, Manjaro | `inkline-<version>-1-any.pkg.tar.zst` | `sudo pacman -U inkline-<version>-1-any.pkg.tar.zst` |
| Any distro, nothing installed | `inkline-<version>-x86_64.AppImage` | `chmod +x inkline-*.AppImage`, then run it |
| Any distro, sandboxed | `inkline-<version>.flatpak` | `flatpak install --user inkline-<version>.flatpak` |
| Ubuntu and other distros with Snap | `inkline_<version>_amd64.snap` | `sudo snap install --dangerous ./inkline_<version>_amd64.snap` |
| Any distro, your own Python | `inkline-<version>.run` | `sh inkline-<version>.run` |
| Raspberry Pi 4 or 5, ARM laptops (64-bit) | `inkline_<version>-1_arm64.deb`, `inkline-<version>-1.aarch64.rpm`, `inkline-<version>-aarch64.AppImage` or `inkline_<version>_arm64.snap` | As above |
| Windows 10 or 11 (64-bit) | `inkline-<version>-windows-setup.exe` | Run it; no administrator needed |
| Windows, without installing | `inkline-<version>-windows-portable.zip` | Unzip it anywhere (a USB stick too) and run `Inkline\Inkline.exe` |
| macOS 14 (Sonoma) or later, any Mac | `inkline-<version>-macos.dmg` | Open it and drag Inkline to Applications |
| …only Apple silicon, or only Intel (smaller) | `inkline-<version>-macos-arm64.dmg`, `inkline-<version>-macos-intel.dmg` | The same |

The 64-bit Intel/AMD Linux packages (all but the Flatpak and Snap, which bring their own) need a system from 2021 or later (glibc 2.34: Ubuntu 22.04, Debian 12, Fedora 35, RHEL 9 or newer), as PySide6 6.12 does; the `.deb` and `.rpm` also need the system's Python 3.10 or newer (openSUSE Leap 15's is older). The ARM64 packages need a system from 2024 or later (glibc 2.39: Ubuntu 24.04, Debian 13, Raspberry Pi OS 13 "trixie" or newer), as PySide6's ARM64 build does.

The `.snap` file isn't from the Snap Store yet, so it's installed with `--dangerous` (not checked by the Store) and doesn't update by itself: Inkline says when there's a new one. The portable `.zip` keeps your settings in your user profile, like the installed app; to update it, Help → Check for updates downloads the new `.zip` for you to unzip in place of the old folder.

The Windows installer isn't signed yet, so Windows SmartScreen may warn that it's from an unknown publisher: choose **More info → Run anyway**. It adds Inkline to the Start menu, opens `.inkline` projects, `.inklinetemplate` templates and `.inklinewords` word lists with a double-click, and uninstalls from Settings → Apps. Settings are kept in `%APPDATA%\Inkline`.

The macOS app isn't signed with an Apple Developer ID or notarized yet, so the first time you open it macOS says it can't check it: Control-click Inkline in Applications and choose **Open** (or open it from System Settings → Privacy & Security → **Open Anyway**). `inkline-<version>-macos.dmg` holds one app for both Apple silicon and Intel Macs (and is the one Help → Check for updates installs); the `-arm64` and `-intel` disk images are smaller, each for one kind of Mac. Help → Check for updates installs a newer version in place of the app, and checking while Inkline is closed uses a launchd agent of your own (`~/Library/LaunchAgents/io.github.gshoe2006.Inkline.update.plist`); its notification has no button, so Inkline offers the update when you next open it.

The `.deb` brings its own PySide6 (Debian and Ubuntu don't package a new enough one) and uses the system's Python and numpy. The AppImage brings everything, Python included; for it to appear in your app menu and open `.inkline` projects with a double-click, use an AppImage manager such as Gear Lever or AppImageLauncher.

## The window

Since 6.0 the options come a page at a time. The rail on the left chooses what you're working on: **Create** (a pattern made up for you, chosen from pictures of the patterns you used last, or from the full list) or **Photo** (converting one), then **Booklet**, **Poster** and **Print** (paper, copies and names). **Ctrl+1** to **Ctrl+5** choose them from the keyboard. Each page fits without scrolling, and its sections take turns: opening one closes the others. **Page text** (title, name line, easier to read) is on Create, or on Photo with a photo, as it's written on the page. **All patterns…** shows every pattern as a picture, by kind, with a search box; and a booklet built page by page has its pages changed right on the Booklet page (double-click one, or **Change this page**). **Presets**, **New design**, **More designs…**, the PDF, PNG and SVG saves and **Print…** are in the toolbar over the preview (New design and More designs only on Create, where designs are made up), and what just happened shows under it for a few seconds. The design's number (its seed) is in New design's tooltip; right-click New design, or use **Edit → Copy design number** (on a touch screen, in the Menu button), to copy it.

The first time 6.0 opens, a short tour points at the rail, the gallery, the toolbar, the sections and Settings in turn (Back, Next, Skip, or Escape); **Help → Tour of the window** shows it again.

**Help → User guide** opens Inkline's guide in a window beside it: short pages on getting started, every pattern, photos, booklets and worksheet packs, class sets, word lists, posters, printing, projects and presets, touch screens, the keyboard and accessibility, languages and troubleshooting, with a search box and links between them. **F1** opens the page about the rail's page you're on (Create, Photo, Booklet, Poster or Print). It works offline, follows the theme, and is in every language Inkline speaks (a page not yet translated shows in English). The pages are Markdown files in `inkapp/help/<language>/`, and the [review pages](https://gshoe2006.github.io/inkline/) list them for native speakers to check.

**Help → Report a problem…** and **Help → Suggest a feature…** open a [bug report](https://github.com/Gshoe2006/inkline/issues/new?template=bug-report.yml) or a [feature request](https://github.com/Gshoe2006/inkline/issues/new?template=feature-request.yml) on GitHub in your browser, with Inkline's version and your system filled in (and, for a problem, the last error Inkline hit, and the page's settings if you tick them). The dialog shows all of it first, and nothing is sent until you press Submit on GitHub; **Copy the details** gives you the same text to pass on another way.

To look closer at the page, pinch the preview (a touch screen or a trackpad), use **Ctrl+wheel**, or **View → Zoom in** / **Zoom out** (Ctrl++ and Ctrl+-). While it's zoomed, drag it (one finger, or the mouse) to look round; a double tap, a double click or **View → Whole page** (Ctrl+0) shows the whole page again. The zoom only changes the view: what's printed stays the same, and with a photo open the wheel still zooms the photo.

With the touch-screen layout (always on Android, or **Edit → Settings → Appearance**), a window narrower than 1000 px shows one column with a bottom bar; a tablet held sideways keeps the rail, gives the page the window's height and the options the room beside it, and shows **More designs…** in the toolbar when there's room.

## Sharing templates

A **project** (`.inkline`) is your own work, kept whole: its photos, the class set's names, everything. A **template**
(`.inklinetemplate`) is a starting point to share: how the page is made, and nothing personal.

- **File → Export template…** asks for a name and an optional short description, then where to save the file. It
  holds the design's settings, a booklet's own pages (one by one, each with its pattern, options and words) or a
  worksheet pack's five days, the title, word lists and spelling words.
- Left out, always: photos, the class set (copies and names), the name or word typed for name pages and name mazes,
  the paper size, orientation, margin and resolution (the one who imports it keeps their own), file names and paths,
  and recent files.
- **Presets → Share…** exports one of your saved presets the same way, without opening it first.
- **File → Share in the gallery…** offers the design for [the shared gallery](#the-shared-gallery): it asks for a
  name, the ages and languages it suits and an optional author name, checks there's nothing personal in it, then
  opens the gallery's form on GitHub in the browser, filled in. Nothing is sent until you press Submit there.
- **File → Import template…**, dropping a template on the window, or double-clicking it in the file manager asks
  first, showing its name, description and what it is. Importing replaces the design and the booklet's pages; your
  photos, class names and paper stay as they are, and **Edit → Undo** takes it back. Tick **Add to Presets** to keep
  it under Presets → Saved too.
- A template is read as untrusted: Inkline only opens JSON files up to 512 KB, checks every setting against what it
  allows (its type, range, choices and length), skips settings it doesn't know, and refuses a file that's damaged,
  uses a pattern it doesn't have, or comes from a newer Inkline whose templates it can't read, saying why.

A template is JSON, so it can be read, and checked, in any text editor:

```json
{
 "app": "Inkline", "kind": "template", "format": 1, "version": "6.4.0",
 "name": "Puzzle week", "description": "Five puzzles with answers",
 "what": "booklet",
 "settings": {"gen": "maze", "booklet": true, "cover": true, "key": true, "title": "Puzzle week", "...": "...",
              "page_list": [{"gen": "maze", "seed": 11, "complexity": 3}, {"gen": "words", "seed": 12}]}
}
```

### The shared gallery

Under the starter templates, **File → Starter templates… → Gallery (online)** shows templates other teachers have
shared, with a picture of each one's first page, its ages and languages, a search box and **Language** and **Age**
filters. It's off until you say yes: the first time, Inkline asks *"Look at templates other teachers have shared?
Inkline will download the list from GitHub. Nothing is sent about you."*, and **Edit → Settings… → Gallery (online)**
changes your answer. Choosing one downloads it, checks it's exactly the file the gallery lists (its size and SHA-256),
reads it as strictly as an imported template, and asks before using it (one undo step, or **Add to Presets**).

**Privacy:** Inkline downloads the list (`index.json`), the preview pictures and the template you choose from
`https://gshoe2006.github.io/inkline/gallery/`, with the user agent `Inkline-gallery`, and keeps them in your cache
folder (at most 20 MB). Nothing about you or your work is sent: no account, no cookies, no identifiers (GitHub sees
an IP address, as for any web page).

The gallery is in this repository (`gallery/`); to share a template, open a
[Share a template](https://github.com/Gshoe2006/inkline/issues/new?template=share-template.yml) issue. How
templates are checked and added, and what Inkline does with what it downloads: [docs/gallery.md](docs/gallery.md).

## Accessibility

- **Screen readers** (Orca, NVDA, VoiceOver, TalkBack): every button, list, slider and check box has a name, in your language, and a tooltip that explains a button is read as its description. Lists are named by their labels; the rail's, the toolbar's and the booklet page list's buttons by what they do ("Move up", "Remove"); the preview says which page it shows ("Page 2 of 10: Maze"). A test (`tests/test_accessibility.py`) checks every control in the window, Settings and All patterns.
- **Keyboard:** Tab goes from the rail through the options to the toolbar and the preview, and the focused control is outlined in every theme. Ctrl+1 to Ctrl+5 choose the rail's pages, ← → turn a booklet's pages. In the gallery and **All patterns…** the arrow keys move between the pictures and Enter chooses one (Down from the search box goes into them; Enter there chooses the first match). In the booklet's page list and the photo book's list, Delete removes the selected one and Alt+↑ / Alt+↓ move it (Ctrl+D duplicates a page, Enter changes it). With the preview focused, + and - zoom it, 0 fits it and the arrow keys move round it.
- **High contrast:** turn on **High contrast** in **Edit → Settings → Appearance** and choose it: black on white, its text at least 10:1. Every theme's text is at least 4.5:1, and **Follow the system** follows your desktop's light or dark setting. Inkline draws its own colours, so it doesn't take a system high-contrast scheme (Windows' contrast themes) by itself: choose High contrast in Inkline too.
- **Larger text and touch-sized controls:** the touch-screen layout (Edit → Settings → Appearance) makes every control at least 48 px tall and its text a step larger, on any computer. The whole window also follows the system's display scaling (125%, 150%, 200%).
- **Easier-to-read pages:** *Page text → Easier to read* prints in Atkinson Hyperlegible Next (recommended for dyslexia), with wider letter and word spacing, and *Cream paper* tints the page.

## Settings

**Edit → Settings…** (Ctrl+,) keeps what Inkline starts with in one place, and each change applies at once:

- **Printing:** the printer **Print** starts with (its unprintable edges show on the preview), and the paper size, orientation, margin and resolution new projects start with. **Use for this design** puts them on the design open now (Undo takes it back); **Print → Paper** changes the paper of the design open now only.
- **Saving:** what **Ctrl+E** saves: PDF (the default), PNG or SVG. The other formats stay in the File menu and under the preview, and Ctrl+Shift+E saves PNG (or PDF, when PNG has Ctrl+E).
- **Updates:** when Inkline checks for a new version, as **Help → Check for updates automatically**, and **Check now**.
- **Language:** as **View → Language**, from the next start.
- **Appearance:** the theme: following the system's light or dark look, Light, Dark, or the extra themes you turn on there (High contrast, Warm paper, Slate); every theme's text is at least 4.5:1 against its background, and High contrast's at least 10:1. **View → Theme** switches between the ones offered. **Use my desktop's style** is here too.

## Updates

The first time Inkline starts, it asks whether to check for updates. If you say yes, it asks GitHub for the latest release at most once a day, and when there's a newer version it says so: **Update now**, **What's new**, **Later** or **Skip this version**. **What's new** shows that release's notes in Inkline before you decide. **Help → Check for updates…** checks at any time, and **Help → Check for updates automatically** chooses when Inkline checks by itself: **Never**, **When Inkline starts** (at most once a day), or also while Inkline is closed, **At login**, **Every day** or **Every week**.

Checking while Inkline is closed is set up for you alone, with no administrator password: on Linux a systemd user timer (`~/.config/systemd/user/inkline-update.timer`), on Windows a Task Scheduler task of your own (or, for **At login**, an entry under your user's Run key). It runs `inkline --check-updates`, which shows a notification when there's a new version; its **Update now** button opens Inkline's update box, and if you miss the notification Inkline offers the update when you next open it. On macOS it's a launch agent of your own (`~/Library/LaunchAgents/io.github.gshoe2006.Inkline.update.plist`). Choosing **Never** or **When Inkline starts** removes the timer, task or agent, and so does uninstalling the Windows app, the `.run` installed for you, or the Homebrew cask. However Inkline goes otherwise (a package removed, the app dragged to the Trash, the portable folder deleted, or another user's uninstall), the check looks for Inkline first each time it's due, and when Inkline isn't there it deletes its own timer, task, Run entry or launch agent rather than fail every time. A Flatpak checks only while it's open.

**Update now** downloads the package for how you installed Inkline, checks it against the SHA-256 digest GitHub lists for the release (a file that doesn't match is deleted, not installed), and installs it:

| Installed from | Updating |
| --- | --- |
| Windows installer | Runs the new installer, which closes Inkline and starts the new version |
| AppImage | Puts the new AppImage in place of the old one, then offers to restart |
| `.run` (for you) | Runs the new `.run`, then offers to restart |
| `.deb`, `.rpm`, Arch package, `.run --system` | Asks for an administrator password (through `pkexec`), installs (with `apt`, `dnf` or `zypper`, or `pacman`), then offers to restart. Without `pkexec`, it downloads the package and shows the command to install it |
| Mac app | Puts the new app (the universal one) in place of the old one, then offers to restart |
| Portable `.zip` (Windows) | Downloads the new `.zip` and opens its folder, to unzip in place of the old one once Inkline is closed |
| Flatpak, Snap, or run from source | Says there's an update and opens the release page |

On an ARM64 computer, the `.deb` and AppImage update to the ARM64 package.

The request sends nothing about you or your work: GitHub sees an ordinary web request, with the user agent `Inkline-update-check`.

## Uninstalling

Removing Inkline doesn't remove your work: projects, templates and saved pictures are wherever you saved them. If
Inkline checks for updates while it's closed, the Windows uninstaller, the `.run`'s and the Homebrew cask remove that
check for the user who uninstalls; anywhere else (the `.run --system` uninstall, dragging the app to the Trash, deleting the portable folder or the
AppImage, removing a package, and other users' checks after an uninstall for everyone) the check removes itself the next
time it's due, once it finds Inkline gone. To leave nothing behind at all, choose **Help → Check for updates
automatically → Never** before removing Inkline.

| Installed from | Remove it with |
| --- | --- |
| Windows installer | Settings → Apps → Installed apps → Inkline → **Uninstall** (or `winget uninstall Gshoe2006.Inkline`). Also removes the update check's task and Run entry |
| Windows portable `.zip` | Delete the `Inkline` folder |
| Mac app | Drag Inkline from Applications to the Trash |
| Homebrew | `brew uninstall --cask inkline`; `brew uninstall --zap --cask inkline` also deletes your settings, the update check's launch agent and macOS's preferences and saved window state for Inkline |
| `.deb` | `sudo apt remove inkline` |
| `.rpm` | `sudo dnf remove inkline` (openSUSE: `sudo zypper remove inkline`) |
| Arch package or AUR | `sudo pacman -R inkline` |
| `.run` (for you) | `sh ~/.local/share/inkline/uninstall.sh` (or `sh inkline-<version>.run --uninstall`); also removes the update check's timer |
| `.run --system` | `sudo sh /usr/local/share/inkline/uninstall.sh` (or `sudo sh inkline-<version>.run --uninstall --system`); each user's update check timer removes itself when it's next due |
| AppImage | Delete the `.AppImage` file (and, if an AppImage manager added it to your menu, remove it there) |
| Flatpak | `flatpak uninstall --user io.github.gshoe2006.Inkline`; add `--delete-data` to delete its settings too |
| Snap | `sudo snap remove inkline` (Snap deletes its settings and keeps a snapshot of them for 31 days; `--purge` keeps none) |
| Android | Hold Inkline's icon and choose Uninstall, or Settings → Apps → Inkline → Uninstall |

**Moving from the `.run` (for you) to a package or `.run --system`:** remove the copy in `~/.local` first. It comes
before an Inkline installed for everyone, so your menu and taskbar would keep showing its entry and its old icon. The
`.deb`, `.rpm` and Arch packages say so after installing if they find one, with the command that removes it, and
`sudo sh inkline-<version>.run --system` removes the copy of the person running it itself (only Inkline's files; your
settings stay). If the old icon still shows after that, delete `~/.cache/icon-cache.kcache` (KDE) and log in again.

**Your saved settings:** Inkline keeps its preferences, presets, saved class lists, recent files, the printer it
uses and the recovery copies of unsaved work in one folder, and uninstalling keeps it (except for Snap and Android),
so a new install starts where you left off. To remove them too, delete that folder:

| System | Folder |
| --- | --- |
| Windows (installer and portable `.zip`) | `%APPDATA%\Inkline` |
| macOS and Linux | `~/.config/inkline` (or `$XDG_CONFIG_HOME/inkline`) |
| Flatpak | `~/.var/app/io.github.gshoe2006.Inkline` (its settings are in `config/inkline` there) |
| Snap | `~/snap/inkline` (removed with the snap) |
| Android | The app's own storage, removed with the app |

The update check, if you didn't turn it off first, is in `~/.config/systemd/user/inkline-update.timer` and
`inkline-update.service` on Linux (`systemctl --user disable --now inkline-update.timer`, then delete both),
`~/Library/LaunchAgents/io.github.gshoe2006.Inkline.update.plist` on macOS (`launchctl bootout gui/$(id -u)` with
that path, then delete it), and on Windows the Task Scheduler task "Inkline update check" or the value of that name
under `HKCU\Software\Microsoft\Windows\CurrentVersion\Run`.

## Flatpak

One package for any distro, with PySide6 and numpy inside (about 300 MB with the shared freedesktop runtime). With `flatpak` and `flatpak-builder` installed, build and install it from a copy of the repository:

```sh
sh packaging/flatpak/build.sh            # sets up Flathub and the runtime the first time, then builds and installs
flatpak run io.github.gshoe2006.Inkline  # or start Inkline from your app menu
```

`sh packaging/flatpak/build.sh --bundle` also writes `dist/inkline-<version>.flatpak`, one file anyone can install with `flatpak install --user inkline-<version>.flatpak` (they need Flathub added for the runtime). `packaging/flatpak/inkline.sh` is the launcher inside the Flatpak; it doesn't run on its own.

The Flatpak keeps its own settings and presets, in `~/.var/app/io.github.gshoe2006.Inkline/config/inkline`. Files are opened and saved through your desktop's file dialogs, and printing goes through CUPS as usual.

## Run from source

Needs Python 3, PySide6 and numpy (Arch: `sudo pacman -S pyside6 python-numpy`). No browser engine: since 3.0 Inkline is a native Qt app.

```sh
python3 inkline.py
```

## Test

```sh
QT_QPA_PLATFORM=offscreen python3 inkline.py --selftest /tmp/inkline-test
python3 packaging/check_selftest.py /tmp/inkline-test
```

The self-test opens the window, then writes every pattern, the photo styles, the printer test page, a booklet (plain and folded), two posters and a photo book through the app's own save code, and exits non-zero if anything fails. The unit tests (`python3 -m pip install pytest pytest-xdist && QT_QPA_PLATFORM=offscreen python3 -m pytest -q -n auto tests`; `-n auto` runs them on every core) check the engine against recordings of what Inkline 2.5 drew. GitHub runs both commands on every pull request (`.github/workflows/selftest.yml`) and keeps the rendered files for 7 days.


How fast it is: `python3 inkline.py --benchmark` times start-up, every pattern and the photo styles without opening a window; [docs/performance.md](docs/performance.md) has the numbers and a Rust trial.

[docs/manual-tests.md](docs/manual-tests.md) lists what CI can't check (a real desktop, notifications, the update timer, a printer), to run on a release candidate; `inkline --check-updates --demo` shows the update notification at once.
## Command line

`inkline make` makes what the window's **Save PDF** makes, from the same settings and the same code, without opening
the window: a page, a booklet, a worksheet pack or term, or a class set with a name and level on each copy. It's for
scripts, such as a set of sheets for every class each week. [docs/command-line.md](docs/command-line.md) has the
details.

```sh
inkline make sudoku --age 7-9 --copies 30 --answers -o sudoku.pdf
inkline make maths --names-file class.txt --set maths_kind=times --goal england -o times.pdf
inkline make --template spelling-week --words "because, friend, said" -o week.pdf
inkline make --pack spelling --words "cat, hat; sun, run" --weeks 2 --age 4-6 -o term.pdf
inkline make --project "Year 2.inkline" -o year2.pdf
inkline list patterns
```

From a source checkout, run `python3 inkline.py make ...`. With Flatpak, run `flatpak run io.github.gshoe2006.Inkline make ...`.
On Windows, run `Inkline.exe make ...` from a Command Prompt. On macOS, run `/Applications/Inkline.app/Contents/MacOS/Inkline make ...`.

The engine has its own, older command line for one pattern at a time, with an option for each of its settings:

```sh
python3 -m inkengine maze -o maze.pdf
python3 -m inkengine mandala --complexity 8 --title "Colour me" -o mandala.pdf
python3 -m inkengine truchet --complexity 6 --frame -o tiles.svg
python3 -m inkengine contour --complexity 8 -o map.pdf
python3 -m inkengine flow -o flow.png
python3 -m inkengine dots --complexity 6 --answers -o dots.pdf
python3 -m inkengine sudoku --complexity 8 --answers -o sudoku.pdf
python3 -m inkengine words --theme ocean --answers -o words.pdf
python3 -m inkengine words --words "mum, dad, grandma, pizza" -o ours.pdf
python3 -m inkengine nonogram --complexity 6 --answers -o picture.pdf
python3 -m inkengine name --text "Happy Birthday Maya" --background flow -o card.pdf
python3 -m inkengine maze --booklet 10 --title "Rainy Day Mazes" -o mazes.pdf
python3 -m inkengine mandala --booklet 12 --mix --fold -o book.pdf
python3 -m inkengine mandala --poster 3x3 -o poster.pdf
python3 -m inkengine photo --image cat.jpg --style halftone -o cat.pdf
python3 -m inkengine photo --image cat.jpg --style cbn --crayons 10 -o colour-me.pdf
python3 -m inkengine photo --image a.jpg b.jpg c.jpg --style line --title "Our holiday" -o book.pdf
python3 -m inkengine mandala --cbn 6 --booklet 4 -o numbers.pdf
python3 -m inkengine testpage -o test.pdf
python3 -m inkengine maze --shape heart --complexity 7 --seed 42 --answers -o heart.pdf
python3 -m inkengine maze --shape word --word Maya --title "Maya's maze" --name-line -o maya.svg
```

The tests check every pattern and photo style against recordings of what Inkline 2.5 drew (`tests/fixtures/`). `tests/fixtures/make_fixtures.js` made them from 2.5's `index.html` in a headless browser; to record again, check that file out from the 2.5.0 release (commit `ea92479`) and pass it as `INDEX_HTML=path/to/index.html`.

## Build the installers

```sh
packaging/build.sh
```

The Debian package and the AppImage have scripts of their own (both download what they bundle, checked):

```sh
sh packaging/debian/build-deb.sh          # dist/inkline_<version>-1_amd64.deb (needs dpkg-deb); add arm64 for ARM64
sh packaging/appimage/build-appimage.sh   # dist/inkline-<version>-x86_64.AppImage, or -aarch64 on ARM64 (needs uv)
sh packaging/rpm/build-rpm.sh             # dist/inkline-<version>-1.<arch>.rpm, for this machine (needs rpmbuild)
snapcraft                                 # inkline_<version>_<arch>.snap, from snap/snapcraft.yaml (needs LXD)
```

The macOS app is built on a Mac (see the top of `packaging/macos/build.py` for the universal one):

```sh
python3 packaging/macos/build.py --arch arm64   # or intel, or universal: dist/inkline-<version>-macos[-arm64|-intel].dmg
```

The Windows installer is built on Windows, with Python, `pip install PySide6-Essentials numpy pyinstaller` and [Inno Setup 6](https://jrsoftware.org/isinfo.php):

```sh
python packaging/windows/build.py         # dist/Inkline/, the -windows-setup.exe and the -windows-portable.zip
```

`packaging/build.sh` outputs to `dist/`:

- `inkline-<version>-<rel>-any.pkg.tar.zst` — Arch / CachyOS / Manjaro package: `sudo pacman -U dist/inkline-*.pkg.tar.zst`
- `inkline-<version>.run` — universal installer for any distro: `sh dist/inkline-*.run` (`--system`, `--uninstall`, `--help`)

## Translations

Inkline is in English, Spanish (`es`), French (`fr`), Brazilian Portuguese (`pt`), German (`de`), Italian (`it`), Dutch (`nl`), Polish (`pl`), Swedish (`sv`), Japanese (`ja`), Ukrainian (`uk`), Russian (`ru`), Simplified Chinese (`zh`), Korean (`ko`), Arabic (`ar`) and Hebrew (`he`). Each translation is `inkengine/locale/<code>.json`: the
English text as written in the code, and its translation. Word search themes, crossword words and clues, the logic
puzzle's names and things, sayings, ladder words and the default handwriting words are written in each language in
`inkengine/patterns/words.py`, `crossword.py`, `logic.py`, `cryptogram.py`, `ladder.py` and `trace.py`, and the
reading passages in `inkengine/reading/<code>.json`. [docs/japanese-notes.md](docs/japanese-notes.md) says how
Japanese is laid out (line breaks without spaces, kana grids, fonts) and what still falls back; [docs/cjk-notes.md](docs/cjk-notes.md) does the same for Chinese, Korean, stroke order and vertical writing, and
[docs/rtl-notes.md](docs/rtl-notes.md) for Arabic and Hebrew (mirroring, bidi, fonts, digits, calendar and money).

**Ukrainian and Russian fonts.** Cyrillic text uses the system's fonts (Noto Sans, Inter and DejaVu Sans on Linux,
Segoe UI and Arial on Windows, Helvetica on macOS, Roboto on Android: all have Ukrainian Ґ Є І Ї). Two of
Inkline's own fonts have no Cyrillic: Atkinson Hyperlegible Next, so *Easier to read* keeps the usual font (with the
wider spacing) in these languages, and the Playwrite school styles, so their handwriting sheets are in print
letters (there's no freely licensed font of the joined letters their schools teach) and the sidebar says so.

**Arabic and Hebrew fonts.** Inkline ships Noto Naskh Arabic and Noto Sans Hebrew (Regular and Bold, subset to
their scripts, 54 KB and 13 KB each) and Playpen Sans Arabic and Hebrew for joined-up handwriting, in
`inkengine/fonts`, so Arabic and Hebrew pages look the same everywhere and need nothing installed.

**Japanese fonts.** Pages in Japanese use Noto Sans CJK JP where it's installed, else the Noto Sans JP that ships
in `inkengine/fonts` (kana and the 2,965 commonest kanji, about 1.1 MB per weight), then the system's own Japanese
fonts (Yu Gothic and Meiryo on Windows, Hiragino on macOS, Noto Sans CJK on Android) for rarer kanji. Every package
carries the bundled font, so Japanese works in the Flatpak, Snap, AppImage and `.run` installer too. A package
that leaves `inkengine/fonts` out needs a Japanese font from the system: `fonts-noto-cjk` (Debian, Ubuntu),
`google-noto-sans-cjk-fonts` (Fedora), `noto-fonts-cjk` (Arch); choosing 日本語 without one says so.

To try a page in another language from the command line, add `--lang`: `python3 -m inkengine words --lang pl -o
words.png`.

**Check a translation.** The translations were written without a native speaker's review, so corrections are
very welcome. The [review pages](https://gshoe2006.github.io/inkline/) (also *Help → Help translate Inkline…*,
which says which languages still need checking) show every string, word list and page of the user guide beside
the English, one page per language with how much of it has been reviewed: change a translation in its box (a guide
page in a big one, beside its English), or tick *Fine as it is*, then press *Send my changes* and GitHub opens a
[Suggest a better translation](https://github.com/Gshoe2006/inkline/issues/new?template=translation.yml) issue with
them filled in. Nothing to install. More in [docs/translating.md](docs/translating.md). Maintainers can make the
pages or a spreadsheet themselves, and apply what comes back (guide pages included):

```sh
python3 packaging/translation_sheet.py all inkline-review.html   # every language: search, filter, type better wording
python3 packaging/translation_sheet.py fr --needs-review         # inkline-fr-review.csv: what nobody has checked yet
python3 packaging/translations/apply.py suggestions.csv          # maintainers: put suggestions in, mark them reviewed
python3 packaging/translations/apply.py issue.md --dry-run       # or an issue's text: shows each guide page's diff
```

Which strings a native speaker has checked is kept in `packaging/translations/review.json`.

**Add a language.**

1. Copy `es.json` to `<code>.json` and translate each value. Keep every `{placeholder}`, and keep one `&` before a
   letter in menu items (letters must differ within a menu).
2. Add the language to `LANGUAGES` in `inkengine/i18n.py`. If its alphabet has letters of its own (Spanish Ñ), add
   them to `KEEP_LETTERS` and `ALPHABETS`.
3. Add its word lists to `THEMES_BY_LANGUAGE` in `words.py` and `crossword.py`, and to `DEFAULT_WORDS` in
   `trace.py`.
4. Add two sample words to `SAMPLES` in `tests/test_i18n.py`, then run it. It checks the file covers every string,
   and drives the window through every pattern and mode in the new language, failing on anything left in English.

`python3 packaging/i18n_strings.py <code>` lists strings a translation is missing.

## Project layout

| Path | What it is |
| --- | --- |
| `inkline.py` | Starts the app (with a project: `inkline.py FILE.inkline`; or `--selftest DIR`, `--benchmark`) |
| `inkapp/` | The window: sidebar, preview, menus, saving and printing, presets, project files (Qt Widgets) |
| `inkengine/` | The drawing engine: every pattern, photo style, booklet and poster, as PNG, PDF and SVG (also a command line) |
| `tests/` | Tests for `inkengine/`, with recordings of what Inkline 2.5 drew to match |
| `inkline.svg`, `icons/` | App icon; regenerate with `python3 packaging/make_icon.py` |
| `inkline.desktop` | Application menu entry |
| `inkline-mime.xml` | The `.inkline` project, `.inklinetemplate` template and `.inklinewords` word list file types, so file managers open them in Inkline |
| `rust/inkline_fast/` | Optional Rust versions of the slowest photo loops, shipped in most packages and used when installed ([docs/performance.md](docs/performance.md)) |
| `gallery/` | The shared template gallery: templates, previews and `index.json`, published at `/gallery/` on the Pages site ([docs/gallery.md](docs/gallery.md)) |
| `packaging/` | Build script, Arch PKGBUILD, self-extracting installer stub, release notes script, `gallery.py` (checks and builds the gallery) |
| `CHANGELOG.md` | What changed in each release; each section becomes that release's notes |
| `VERSION` | App version used by both installers |

## Releasing a new version

In one pull request:

1. Bump `VERSION`.
2. Add a section to the top of `CHANGELOG.md` headed `## <version>` (for example `## 3.4.3 - 2026-11-21`) saying what changed. It becomes the release notes word for word, with its `###` headings shown as `##`.
3. Add `<release version="<version>" date="<date>"/>` to `packaging/flatpak/io.github.gshoe2006.Inkline.metainfo.xml`.

The drawing engine, `inkengine/`, has its own version, `inkengine.__version__`, shown by `inkline --version`, in
**Help → About Inkline**, and in the self-test and benchmark output. Bump it in the pull request that changes the
engine, not at release time: the major number when the same settings and seed draw a different page (or code that
calls the engine has to change), the minor number for something new that leaves old pages as they were, the patch
number for a fix or speed-up that changes no page. When it changed, the release's CHANGELOG section says so.

When it merges, `.github/workflows/release.yml` checks there are notes for the version, runs the self-test, builds the `.run` installer, the Arch package, the `.flatpak`, the `.deb`, the AppImage and the Windows installer (self-testing the `.deb`, the AppImage and `Inkline.exe` with each), and publishes the GitHub Release "Inkline <version>" with all six attached. It then tells the app portal, so the release shows there within a minute or two (this needs the `PORTAL_TOKEN` secret, otherwise the portal shows it on its next 3-hourly run). If any step fails nothing is published: fix it and press *Run workflow* on the Release workflow. `python3 packaging/release_notes.py` prints the notes the release will get.

The snaps are the one exception to "if any step fails nothing is published": building a snap needs the snap store,
which has been unreachable from GitHub's runners for hours at a time, so the release then goes out with the other 14
packages and a warning. Once the store answers, Actions → **Add the snaps to a release** → *Run workflow* builds
both snaps from the release's tag, self-tests them and adds them to it (leave the version empty for the latest).

To check the release builds without publishing anything, open the Release workflow on the Actions tab, press *Run workflow*, tick *Test build only* and run it: the packages it builds are kept for 7 days under the run's *Artifacts*.

For a packaging-only change, bump `pkgrel` in `packaging/arch/PKGBUILD`, run `packaging/build.sh` and install with `sudo pacman -U dist/inkline-*.pkg.tar.zst`; no release is made.

## Code signing policy

Free code signing provided by [SignPath.io](https://signpath.io), certificate by [SignPath Foundation](https://signpath.org).

**Today the Windows installer and the macOS app are unsigned.** Windows SmartScreen may say the installer is from
an unknown publisher, and macOS asks before opening the app the first time (see [Install](#install)). The release
workflow signs them as soon as signing is set up for the repository, and until then says in each run that it
built them unsigned:

- **Windows** (`inkline-<version>-windows-setup.exe`, and `Inkline.exe` in it and in the portable zip): signed
  through SignPath Foundation from the first release after it accepts Inkline (only the installer), or with Azure
  Trusted Signing or a code signing certificate if one of those is set up instead.
- **macOS** (the `.dmg` disk images and `Inkline.app` in them): signed with an Apple Developer ID and notarized by
  Apple once a Developer ID certificate is set up. Until then the app is signed ad hoc only.

- Committers and reviewers: [Gshoe2006](https://github.com/Gshoe2006)
- Approvers: [Gshoe2006](https://github.com/Gshoe2006)

Every installer and disk image is built from this repository's source by the release workflow
(`.github/workflows/release.yml`) on GitHub's own runners. Releases signed through SignPath are each approved for
signing by hand. The options, their costs, the secrets each one needs and how to check a signed file:
[docs/code-signing.md](docs/code-signing.md).

**Privacy:** this program will not transfer any information to other networked systems unless specifically
requested by the user or the person installing or operating it. The only network requests it makes are the daily
update check and the shared template gallery, each only after the person using it says yes to it ([Updates](#updates),
[The shared gallery](#the-shared-gallery)); neither sends anything about the person or their work.

## Licence

Inkline is free software: you can redistribute it and/or modify it under the terms of the GNU General Public License as published by the Free Software Foundation, either version 3 of the License, or (at your option) any later version (GPL-3.0-or-later). See [LICENSE](LICENSE).

The joined-up handwriting fonts in `inkengine/fonts` are Playwrite GB J, US Trad, US Modern, AU NSW, NZ, IE, CA, ES, MX, FR Trad, BR, PT, DE VA, IT Moderna, NL and PL (copyright 2023 The Playwrite Project Authors), under the SIL Open Font License 1.1; see [inkengine/fonts/OFL.txt](inkengine/fonts/OFL.txt).

The easier-to-read font in `inkengine/fonts` is Atkinson Hyperlegible Next (copyright 2020-2024 The Atkinson Hyperlegible Next Project Authors), under the SIL Open Font License 1.1; see [OFL-AtkinsonHyperlegibleNext.txt](inkengine/fonts/OFL-AtkinsonHyperlegibleNext.txt).

The Japanese fonts in `inkengine/fonts` are Noto Sans JP (copyright 2014-2021 Adobe, with Reserved Font Name 'Source'; [OFL-NotoSansJP.txt](inkengine/fonts/OFL-NotoSansJP.txt)) and Klee One (copyright 2020 The Klee Project Authors; [OFL-KleeOne.txt](inkengine/fonts/OFL-KleeOne.txt)), subset to the characters Inkline prints, under the SIL Open Font License 1.1.

The Chinese and Korean fonts in `inkengine/fonts` are Noto Sans SC and Noto Sans KR (copyright 2014-2021 Adobe, with Reserved Font Name 'Source'; [OFL-NotoSansSC.txt](inkengine/fonts/OFL-NotoSansSC.txt), [OFL-NotoSansKR.txt](inkengine/fonts/OFL-NotoSansKR.txt)) and Inkline Kai, a subset of LXGW WenKai renamed as its Reserved Font Names require (copyright 2021-2026 LXGW; [OFL-InklineKai.txt](inkengine/fonts/OFL-InklineKai.txt)), under the SIL Open Font License 1.1.

The kanji stroke order (`inkengine/fonts/kanji-strokes.json.gz`) is adapted from KanjiVG, copyright Ulrich Apel and contributors (https://kanjivg.tagaini.net), under CC BY-SA 3.0 ([COPYING-KanjiVG.txt](inkengine/fonts/COPYING-KanjiVG.txt)). The hanzi stroke order (`inkengine/fonts/hanzi-strokes.json.gz`) comes from Make Me a Hanzi by way of hanzi-writer-data, derived from Arphic Technology's fonts, under the Arphic Public License ([COPYING-ArphicPL.txt](inkengine/fonts/COPYING-ArphicPL.txt)). Both are separate data files the program reads, under their own licences.

The Arabic and Hebrew fonts in `inkengine/fonts` are Noto Naskh Arabic and Noto Sans Hebrew (copyright 2022 The Noto Project Authors; [OFL-NotoNaskhArabic.txt](inkengine/fonts/OFL-NotoNaskhArabic.txt), [OFL-NotoSansHebrew.txt](inkengine/fonts/OFL-NotoSansHebrew.txt)) and Playpen Sans Arabic and Hebrew (copyright 2023 The Playpen Sans Project Authors; [OFL-PlaypenSans.txt](inkengine/fonts/OFL-PlaypenSans.txt)), subset to their scripts, under the SIL Open Font License 1.1.

The symbols font in `inkengine/fonts`, Inkline Symbols (arrows, ▾, ✕, ❐, ✓, ₽, ₴ and ₩, which some systems' fonts lack), is a subset of DejaVu Sans, renamed as its licence requires of a changed copy (copyright 2003 Bitstream, Inc.; DejaVu changes are in the public domain), under the Bitstream Vera licence; see [COPYING-DejaVu.txt](inkengine/fonts/COPYING-DejaVu.txt). `packaging/make_symbols_font.py` makes it.
