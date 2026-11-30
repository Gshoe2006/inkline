# Inkline's look

Every colour, corner and gap in Inkline's window comes from `inkapp/theme.py`: the tokens below, turned into a Qt
palette and one stylesheet. Widgets name their part (an object name such as `railButton`, or a `role` property such
as `primary` or `legend`) and never carry a colour of their own. With **View → Use my desktop's style** the
stylesheet is off and the desktop's style and colours are used instead; only the preview's light table and paper
still come from the tokens.

7.0's refresh matches the pen-nib icon (`inkline.svg`): its tile runs from Dark's accent `#4dc2e6` down to Light's
`#0b7ea6`, the two accents the window has used since 2.x. The surfaces take a little of the same hue, the rail sits a
step below the options so the window reads rail → options → page, what's chosen sits on an accent tint, section
headings are in ink rather than grey, and corners are a little rounder. Sizes and spacing are unchanged, so every
page still fits as before (lists at half width, each options page without scrolling at 820 px, Settings in 600 px).

## Colour tokens

| Token | Name in docs | What it colours | Light | Dark |
| --- | --- | --- | --- | --- |
| `bg` | canvas | the window behind everything (seen round the toolbar) | `#eef2f5` | `#0f1317` |
| `panel` | surface | the options, the toolbar, the menu bar, cards, popups, plain buttons | `#ffffff` | `#171c21` |
| `field` | raised | inputs and lists: a step off the surface | `#f4f7f9` | `#1f262d` |
| `rail` | rail | the rail of pages | `#eef2f5` | `#12171b` |
| `line` | line | borders and dividers | `#d6dee5` | `#2a323b` |
| `ink` | ink | text, and section headings | `#14191f` | `#e6eaee` |
| `muted` | muted | secondary text: hints, values, the rail's other pages | `#56606c` | `#9aa4af` |
| `off` | off | a disabled control's text and marks | `#a2abb5` | `#58616b` |
| `accent` | accent | the primary button, sliders, focus rings, the chosen page's bar, a chosen tile's ring | `#0b7ea6` | `#4dc2e6` |
| `accent_ink` | on accent | text on the accent | `#ffffff` | `#06222c` |
| `accent_text` | accent text | the accent as text: the rail's chosen page, a section heading under the pointer or focus | `#0a6a8c` | `#4dc2e6` |
| `tint` | tint | what's chosen (the rail's page, a gallery tile, a list entry) and what the pointer is over (a button) | `#e2f2f8` | `#16323d` |
| `table` | light table | the preview's background, round the page | `#dfe6ec` | `#0a0d10` |

The page itself is always white paper (`PAPER_COLOUR`), in every theme.

High contrast, Warm paper and Slate (offered once turned on in **Edit → Settings → Appearance**) have the same
tokens. High contrast stays at the most there is: black ink on white surfaces, a white rail, black lines, a dark
blue accent, and the rail's chosen page filled with the accent (an accent bar alone is hard to tell from the black
focus ring).

## Contrast

Every text colour on every background it's drawn on, as WCAG computes it (tests/test_themes.py checks each one: at
least 4.5:1, AA for text; High contrast at least 10:1; the accent against the surface and the tint at least 3:1, for
focus rings, sliders and the chosen page's bar). A disabled control's `off` is meant to look faint (WCAG doesn't ask
contrast of inactive controls); it is never the same colour as `ink`, `muted` or `line`.

| Text on background | Light | Dark | High contrast | Warm paper | Slate |
| --- | ---: | ---: | ---: | ---: | ---: |
| `ink` on `panel` | 17.7 | 14.2 | 21.0 | 14.6 | 12.1 |
| `ink` on `field` | 16.4 | 12.6 | 17.9 | 13.7 | 10.5 |
| `ink` on `bg` | 15.7 | 15.4 | 21.0 | 12.7 | 13.7 |
| `ink` on `rail` | 15.7 | 14.9 | 21.0 | 13.3 | 13.1 |
| `ink` on `tint` | 15.4 | 11.1 | 17.9 | 12.6 | 9.6 |
| `muted` on `panel` | 6.4 | 6.8 | 14.2 | 6.7 | 6.5 |
| `muted` on `field` | 5.9 | 6.0 | 12.1 | 6.2 | 5.7 |
| `muted` on `rail` | 5.7 | 7.1 | 14.2 | 6.1 | 7.0 |
| `muted` on `tint` | 5.6 | 5.3 | 12.1 | 5.7 | 5.2 |
| `accent_text` on `panel` | 6.1 | 8.3 | 14.1 | 6.9 | 6.7 |
| `accent_text` on `tint` | 5.3 | 6.5 | 12.1 | 5.9 | 5.4 |
| `accent_ink` on `accent` | 4.6 | 8.0 | 10.1 | 6.2 | 8.2 |
| `accent` on `panel` (non-text) | 4.6 | 8.3 | 10.1 | 5.8 | 6.7 |
| `accent` on `tint` (non-text) | 4.0 | 6.5 | 8.6 | 5.0 | 5.4 |

Light's accent is only 4.0:1 on the tint, so text on the tint is never in `accent`: the rail's chosen page is in
`accent_text`, a deeper cyan.

## Corners

| Constant | px | Used for |
| --- | ---: | --- |
| `RADIUS_MARK` | 4 | a checkbox's box, and the focus ring round a checkbox |
| `RADIUS` | 8 | buttons, lists and their entries, fields, menus' buttons, the help and What's new pages |
| `RADIUS_RAIL` | 10 | the rail's buttons |
| `RADIUS_CARD` | 12 | gallery tiles and starter cards, popups (Presets), the tour's card |

Circles and pills (the slider's handle, a section's ? button, the preview's "rendering…" label) are rounded by half
their height.

## Spacing

The sidebar's spacing, in px (unchanged in 7.0):

| Constant | px | Between |
| --- | ---: | --- |
| `LABEL_GAP` | 4 | a label and its control |
| `HEADING_GAP` | 8 | a section's heading and its first row |
| `PAIR_GAP` | 8 | two controls side by side |
| `ROW_GAP` | 10 | rows in a section |
| `SUB_INDENT` | 12 | sub-options' indent, beside a 2 px line |
| `SECTION_GAP` | 18 | sections |
| `PAD_X` | 20 | the sidebar's sides |
| `STAGE_PAD` | 24 | the page and the edge of the preview (`TOUCH_STAGE_PAD`, 12, on a tablet held sideways) |

Controls are padded 7 × 9 px (a focused one 6 × 8 inside its 2 px ring, so nothing moves). On a touch screen every
control is at least `TOUCH_TARGET` (48 px) tall and text is a step larger.

## Parts

- **Focus**: a 2 px ring in `accent` on buttons, lists, fields and checkboxes; in `ink` on the rail and the gallery's
  tiles, so it can't be mistaken for what's chosen there (which is the accent). Padding shrinks by the ring's extra
  pixel, so focus never shifts a layout.
- **The rail**: on `rail`; pages in `muted`, 12 px semibold; the chosen one on the `tint` with a 4 px `accent` bar on
  its outer edge (the right, in Arabic and Hebrew) and its name in `accent_text`; a page under the pointer gets a
  `line` border.
- **Section headings** (folds and legends): 11 px semibold capitals in `ink`, spaced 1 px (not in Arabic and Hebrew,
  where spacing breaks the letters' joins); `accent_text` under the pointer, and underlined with focus.
- **Buttons**: *primary* (`role="primary"`, one per place: Print…, a dialog's main action) filled with the `accent`,
  its text in `accent_ink`, an `ink` border under the pointer; *secondary* (plain) on the surface with a `line`
  border, the `tint` and an `accent` border under the pointer; *mini* (`role="mini"`) the same, smaller (12 px,
  3 × 8 padding). The toolbar's menus (`toolbarMenu`) look like secondary buttons.
- **Lists and list entries** (pages, photos, the guide's contents, word lists): each entry a rounded box with a
  `line` border; the chosen one on the `tint` with an `accent` border.
- **Gallery tiles** (patterns, starter templates): on the surface with a `line` border and `RADIUS_CARD`; the chosen
  one on the `tint` with a 2 px `accent` ring; an `accent` border under the pointer.
- **The preview**: the page on the `table`, with a soft shadow (black at 18%, 30 px blur); a dashed `accent` border
  while a photo is dragged over it; the info bar above it on the surface, in monospaced `muted` text.

## Right to left

In Arabic and Hebrew `mirror_css()` swaps the stylesheet's left and right (borders, padding, margins, text
alignment and four-value padding) and drops letter spacing; Qt mirrors the layouts themselves.
