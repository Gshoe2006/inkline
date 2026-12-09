# The shared template gallery

Inkline can show templates other teachers have shared, under **File → Starter templates… → Gallery (online)**. The
gallery is read-only and opt-in: nothing is downloaded until the person using Inkline says yes (asked once there;
**Edit → Settings… → Gallery (online)** turns it off again). It lives in this repository, in `gallery/`, and is
published with the translation review site at <https://gshoe2006.github.io/inkline/gallery/>.

## Share a template

1. In Inkline, make the design or booklet, then **File → Share in the gallery…**. Give it a clear name and a one-line
   description, and choose the ages and languages it suits (every language when it uses only Inkline's own word
   lists; the language its words are in when you typed your own). An author name is optional: a display name you
   choose, or none. A template already leaves out photos, class names, the names typed on name pages and the paper.
2. Check it has nothing personal in it: no child's name in a word list or title, no school name. Inkline won't open
   the form while it finds an email address, a web address, a phone number or an @handle in any of its text.
3. **Open the form…** opens the [Share a template](https://github.com/Gshoe2006/inkline/issues/new?template=share-template.yml)
   issue form in the browser with every field filled in, the template itself included (`inkapp/share.py`). Read it,
   and press Submit. Nothing is sent until then, and Inkline sends nothing itself: it has no server. A template too
   long for a link (about 7,000 characters, which few are) goes on the clipboard, to paste into the form's template
   field.

The form can also be filled in by hand: save the template with **File → Export template…** and attach the
`.inklinetemplate` file (zip it first if GitHub won't take the extension).

Or, if you're comfortable with Git, open a pull request that adds `gallery/templates/<id>.inklinetemplate` and
`gallery/templates/<id>.json`, then runs `python3 packaging/gallery.py build` (below).

By sharing, you agree to the template being published under Inkline's licence (GPL-3.0) for anyone to use.

## For the maintainer: review and add one

```sh
python3 packaging/gallery.py add --issue 151 --id halloween-maths --tags "halloween,maths"
python3 packaging/gallery.py add shared.inklinetemplate --id halloween-maths --age 7-9 --languages en \
        --tags "halloween,maths" --author "Ms Jo"     # optional; a display name only
```

`--issue N` reads a Share a template issue with `gh` and takes the template, its languages, ages and author from it
(`--age`, `--languages` and `--author` still win when given). An issue with the template only attached says so:
download it and give the file.

`add` refuses the file unless Inkline's strict template reader (`inkapp/template.py`) takes it whole and it holds
nothing the reader would skip (paper, names typed on name pages or name mazes, the printer test page, settings
Inkline doesn't know), and nothing that looks like personal data in any text, its name, description and word lists
included: an email address, a web address, a phone number or an @handle. Then it copies the file in, writes its
`.json` and builds the gallery again. Before committing, still read the template's words yourself (a child's first
name in a spelling list can't be told from a word) and look at its preview in `gallery/previews/<id>.png`.

`python3 packaging/gallery.py check` says whether everything is ready to publish (the Pages workflow runs it and
won't deploy a gallery that fails it, and `tests/test_gallery.py` runs it too); `build` draws every preview with
Inkline's own engine and writes `gallery/index.json` again. A starter template's copy (`"starter": true` in its
`.json`) is copied from `inkapp/templates/` by `build`, so the two never drift apart.

## What's in gallery/

| Path | What it is |
|---|---|
| `templates/<id>.inklinetemplate` | The template, as File → Export template writes it. An id is lowercase letters, digits and hyphens. |
| `templates/<id>.json` | `{"author": "", "languages": ["fr"], "age": "7-9", "tags": ["spelling"]}`: what the index says of it. Ages are `any`, `4-6`, `7-9`, `10+`; languages are Inkline's codes. |
| `previews/<id>.png` | Its first page, 192 px tall, drawn by `build`. |
| `index.json` | Every template, made by `build`: what Inkline downloads first. |

`index.json`:

```json
{"app": "Inkline", "kind": "gallery", "format": 1, "templates": [
  {"id": "times-tables-week", "name": "Times tables week", "description": "A table a day with a speed test, ...",
   "author": "", "languages": ["en", "es", "..."], "age": "7-9", "tags": ["maths", "times tables", "week"],
   "what": "booklet", "pages": 5,
   "file": "templates/times-tables-week.inklinetemplate", "sha256": "…", "size": 2979,
   "preview": "previews/times-tables-week.png", "preview_sha256": "…", "preview_size": 3205}]}
```

## What Inkline does with it (inkapp/gallery.py)

- **What's sent:** plain HTTPS GET requests to `gshoe2006.github.io` for `index.json`, the previews, and the one
  template chosen, with the generic User-Agent `Inkline-gallery` and, for the index, the ETag and Last-Modified the
  server gave last time (so an unchanged list isn't downloaded again). No cookies, no account, nothing about the
  person or their work. GitHub sees an IP address, as for any web page.
- **Everything from the network is untrusted.** Each answer is read only up to a size cap (512 KB for the index,
  256 KB for a preview, the size the index gives for a template, never more than 512 KB) and with a 10 s timeout;
  redirects are followed only to the same host. The index's nesting is checked before it's parsed (at most 6
  deep), and every entry field by field; an entry that isn't right is skipped. An entry's files are at paths fixed by
  its id, so an index can't point Inkline anywhere else. A preview is decoded only if it's a PNG whose header says
  it's at most 800 px a side. A template must be exactly the size and SHA-256 the index gives, then pass the same
  strict checks as File → Import template, and Inkline asks before using it.
- **Cache:** the index (with its ETag) and the previews and templates, by SHA-256, in the user's cache folder
  (`~/.cache/inkline/gallery`, `%LOCALAPPDATA%\Inkline\Cache\gallery`, `~/Library/Caches/Inkline/gallery`), at most
  20 MB; offline, the list from last time is shown and said to be so.
- **Where it can't go online:** the Flatpak has no network permission, so it says the gallery isn't available
  there. On Android the app has the INTERNET permission (normal, granted at install; `packaging/android/deploy.py`
  makes sure it's declared), and nothing else.
