# Troubleshooting

## The edge of the design is cut off

Your printer can't reach the very edge of the paper. Choose it under **Edit → Settings… → Printing → Printer**: the preview hatches the edge it can't reach, and **Print → Paper** says which **Margin** is wide enough. Choose that margin.

## The page prints too small or too big

Print **View → Printer test page** at 100% and measure its squares with a ruler. If they're the wrong size, choose "Actual size" or 100% in the print dialog, and turn off "Fit to page" or "Scale to fit". Check that **Print → Paper → Size** matches the paper in the printer: Letter or A4.

## A fold-and-staple book comes out in the wrong order

Print double-sided, flipping on the short edge, and keep the sheets in the order they came out. Memory card backs flip on the long edge.

## Letters look different on another computer

Word mazes and name pages use the fonts installed on your computer, so their letters can look slightly different from one computer to another. The handwriting and Easier to read fonts come with Inkline, and PDFs carry the fonts they use, so a PDF looks the same everywhere.

Japanese, Chinese or Korean text shows as empty boxes (□) when no font for it is found. Inkline comes with Noto Sans JP, SC and KR, but some packages leave them out: install Noto Sans CJK (on Linux, the fonts-noto-cjk package) and restart Inkline.

## Updates

The first time Inkline starts, it asks whether to check for updates. **Help → Check for updates…** checks now, and **Help → Check for updates automatically** chooses when: **Never**, **When Inkline starts**, or also while Inkline is closed. When there's a new version, choose **Update now**, **What's new**, **Later** or **Skip this version**.

- "Couldn't check for updates": check the internet connection and try again.
- A Flatpak, a Snap or a copy run from source is updated by those, not by Inkline: it opens the release page instead.
- **Help → What's new** shows what changed in this version.

## Inkline is slow

Big booklets, posters and class sets take a while to draw: a message shows the progress, and **Cancel** (or Esc) stops it. **150 dpi** under **Print → Paper → Resolution** draws faster.

## Settings look wrong

**Presets → Start fresh (defaults)** puts every option back. **Edit → Settings…** shows what new projects start with.

## Puzzles from older projects

Projects, templates and settings saved with Inkline 6.6 or earlier show exactly the puzzles they always did. Inkline 7.0 makes kakuros a little differently, so after **New design** an older project's kakuros are made the new way, with different starting numbers. Every other puzzle is made as before.

## Still stuck?

**Help → About Inkline** shows your version. **Help → Report a problem…** opens a bug report on Inkline's GitHub page with your version and system filled in, and **Help → Suggest a feature…** opens one for an idea. You need a GitHub account; **Copy the details** gives you the text to pass on another way.

## Uninstalling Inkline

If Inkline checks for updates while it's closed, turn that off first: **Help → Check for updates automatically → Never**. Then remove Inkline the way you installed it:

- Windows: Settings → Apps → Inkline → Uninstall, or `winget uninstall Gshoe2006.Inkline`. A portable copy: delete its folder.
- Mac: drag Inkline from Applications to the Trash, or `brew uninstall --cask inkline`.
- Linux: `sudo apt remove inkline`, `sudo dnf remove inkline` or `sudo pacman -R inkline`; `flatpak uninstall io.github.gshoe2006.Inkline`; `sudo snap remove inkline`; for the `.run`, `sh ~/.local/share/inkline/uninstall.sh`. An AppImage: delete the file.
- Android: hold Inkline's icon and choose Uninstall.

Your projects and saved pages stay where you saved them. Inkline's settings, presets and class lists stay too, so a new install starts where you left off: to remove them, delete the folder `%APPDATA%\Inkline` on Windows, or `~/.config/inkline` on a Mac or Linux (Flatpak: `~/.var/app/io.github.gshoe2006.Inkline`). A Snap and Android remove them with the app.

See also: [Printing](printing.md), [Projects and presets](projects-and-presets.md).
