# Troubleshooting

## The edge of the design is cut off

Your printer can't reach the very edge of the paper. Choose it under **Edit → Settings… → Printing → Printer**: the preview hatches the edge it can't reach, and **Print → Paper** says which **Margin** is wide enough. Choose that margin.

## The page prints too small or too big

Print **View → Printer test page** at 100% and measure its squares with a ruler. If they're the wrong size, choose "Actual size" or 100% in the print dialog, and turn off "Fit to page" or "Scale to fit". Check that **Print → Paper → Size** matches the paper in the printer: Letter or A4.

## A fold-and-staple book comes out in the wrong order

Print double-sided, flipping on the short edge, and keep the sheets in the order they came out. Memory card backs flip on the long edge.

## Letters look different on another computer

Word mazes and name pages use the fonts installed on your computer, so their letters can look slightly different from one computer to another. The handwriting and Easier to read fonts come with Inkline, and PDFs carry the fonts they use, so a PDF looks the same everywhere.

Japanese text shows as empty boxes (□) when no Japanese font is found. Inkline comes with Noto Sans JP, but some packages leave it out: install a Japanese font such as Noto Sans CJK JP (on Linux, the fonts-noto-cjk package) and restart Inkline.

## Updates

The first time Inkline starts, it asks whether to check for updates. **Help → Check for updates…** checks now, and **Help → Check for updates automatically** chooses when: **Never**, **When Inkline starts**, or also while Inkline is closed. When there's a new version, choose **Update now**, **What's new**, **Later** or **Skip this version**.

- "Couldn't check for updates": check the internet connection and try again.
- A Flatpak, a Snap or a copy run from source is updated by those, not by Inkline: it opens the release page instead.
- **Help → What's new** shows what changed in this version.

## Inkline is slow

Big booklets, posters and class sets take a while to draw: a message shows the progress, and **Cancel** (or Esc) stops it. **150 dpi** under **Print → Paper → Resolution** draws faster.

## Settings look wrong

**Presets → Start fresh (defaults)** puts every option back. **Edit → Settings…** shows what new projects start with.

## Still stuck?

**Help → About Inkline** shows your version. Report a problem on Inkline's GitHub page, and say which version and system you use.

See also: [Printing](printing.md), [Projects and presets](projects-and-presets.md).
