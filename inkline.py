#!/usr/bin/env python3
"""Inkline: photos to, or generated, black & white images for printing.

Starts the native window (inkapp) over the drawing engine (inkengine). No browser engine: 3.0 draws
everything with Qt and Python.

    python3 inkline.py                     the app
    python3 inkline.py FILE.inkline        the app, with that project open
    python3 inkline.py FILE.inklinetemplate   the app, asking to import that template
    python3 inkline.py --selftest DIR      headless check: writes every kind of output into DIR
    python3 inkline.py --version           prints the version
    python3 inkline.py make PATTERN -o OUT.pdf [--age 7-9 --copies 30 --answers ...]   no window: makes a PDF, as
                                           Save PDF does (inkapp/cli.py; inkline make --help)
    python3 inkline.py list patterns|templates|settings   what make can make
    python3 inkline.py --benchmark [OUT.json] [--runs N]   no window: times start-up, every pattern, photo styles and a
                                           booklet; prints a table, slowest first (docs/performance.md)
    python3 inkline.py --check-updates     no window: looks for a new version and says so in a notification
                                           (what Help → Check for updates automatically runs while Inkline is closed)
    python3 inkline.py --check-updates --demo   the notification at once, for a made-up next version (to see it)
    python3 inkline.py --update            the app, with its update box open (that notification's button)
"""

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)


def app_version():
    """The VERSION file shipped next to this script (installed by both installers), or "dev"."""
    try:
        with open(os.path.join(HERE, "VERSION"), encoding="utf-8") as f:
            return f.read().strip() or "dev"
    except OSError:
        return "dev"


def startup_project(args):
    """The file to open at start: the first .inkline project, .inklinetemplate template or .inklinewords word list
    named (a double-click in the file manager runs `inkline FILE`), or None."""
    return next((a for a in args if a.lower().endswith((".inkline", ".inklinetemplate", ".inklinewords"))
                 and not a.startswith("-")), None)


def window_icon(QIcon, svg):
    """The app's icon for windows and the About box: the PNG sizes packaging/make_icon.py draws (16 to 32 px from
    its simplified drawing, for title bars) when they're beside this script, as in a source checkout; else
    inkline.svg (installed copies: the desktop takes the small sizes from its icon theme)."""
    pngs = [os.path.join(HERE, "icons", "hicolor", f"{n}x{n}", "apps", "inkline.png")
            for n in (16, 22, 24, 32, 48, 64, 128, 256, 512)]
    pngs = [p for p in pngs if os.path.exists(p)]
    if not pngs:
        return QIcon(svg)
    icon = QIcon()
    for png in pngs:
        icon.addFile(png)
    return icon


def attach_console():
    """Windows: the console of the Command Prompt (or PowerShell) the app was started from, for sys.stdout and
    sys.stderr, if there is one. The installed app is built without a console of its own (it's a window), so this is
    how `Inkline.exe make ...` can say what it wrote, and why it couldn't."""
    if os.name != "nt":
        return
    try:
        import ctypes
        if not ctypes.windll.kernel32.AttachConsole(-1):   # ATTACH_PARENT_PROCESS: none when double-clicked
            return
        sys.stdout = open("CONOUT$", "w", encoding="utf-8", errors="replace")
        sys.stderr = open("CONOUT$", "w", encoding="utf-8", errors="replace")
    except (AttributeError, OSError):
        pass


def main():
    if sys.stdout is None and len(sys.argv) > 1 and sys.argv[1] in ("make", "list"):
        attach_console()   # the Windows app run from a Command Prompt: inkline make's messages go to it
    if sys.stdout is None:   # the Windows app has no console: messages (the self-test's) go nowhere, not to a crash
        sys.stdout = sys.stderr = open(os.devnull, "w", encoding="utf-8")
    if len(sys.argv) > 1 and sys.argv[1] == "--version":   # what this copy is, and that it finds its own files
        from inkengine import __version__ as engine
        print(f"Inkline {app_version()} (Inkengine {engine})")
        return
    if len(sys.argv) > 1 and sys.argv[1] in ("make", "list"):   # no window: inkline make ... (inkapp/cli.py)
        from inkapp import cli
        sys.exit(cli.main(sys.argv[1:]))
    if len(sys.argv) > 1 and sys.argv[1] == "--benchmark":   # before anything imports Qt, so start-up is timed fresh
        from inkapp import benchmark
        sys.exit(benchmark.main(sys.argv[2:]))
    if os.name == "nt":      # its own taskbar button and icon on Windows, not Python's
        try:
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("Gshoe2006.Inkline")
        except (AttributeError, OSError):
            pass
    from PySide6.QtGui import QGuiApplication, QIcon
    from PySide6.QtWidgets import QApplication

    QApplication.setApplicationName("Inkline")
    QGuiApplication.setDesktopFileName(os.environ.get("FLATPAK_ID") or "inkline")   # a Flatpak names it by its app ID
    app = QApplication(sys.argv)
    from inkapp import gcguard
    gcguard.install(app)   # garbage collected on this thread only, never a worker's (Qt objects must die here)
    from inkapp import popups
    popups.install(app)   # Android, iOS: menus kept inside the window, clear of the system's navigation buttons
    from inkapp import android_print
    if android_print.available():   # the file chooser's answers reach Qt (python-for-android's activity keeps them)
        android_print.forward_activity_results()
    icon = os.path.join(HERE, "inkline.svg")
    if os.path.exists(icon):
        app.setWindowIcon(window_icon(QIcon, icon))
    if len(sys.argv) > 2 and sys.argv[1] == "--selftest":
        from inkapp import selftest
        sys.exit(selftest.main(sys.argv[2]))
    from inkapp import config, theme
    from inkengine import i18n
    from PySide6.QtCore import QLocale
    # the language: View → Language's choice, else the system's (Spanish if it's Spanish), before any window is built
    chosen = config.read("preferences.json").get("language")
    i18n.set_language(chosen if chosen in i18n.LANGUAGES else i18n.system_language(QLocale.system().name()))
    theme.apply_direction(app)   # Arabic and Hebrew: right to left, for every window and dialog from here on
    if i18n.LANG != "en":   # Qt's own words too (Save and Cancel buttons, a text field's right-click menu)
        from PySide6.QtCore import QLibraryInfo, QTranslator
        qt_words = QTranslator(app)
        where = QLibraryInfo.path(QLibraryInfo.LibraryPath.TranslationsPath)
        # Qt ships Portuguese only as Brazilian Portuguese (qtbase_pt_BR)
        names = [f"qtbase_{i18n.LANG}"] + (["qtbase_pt_BR"] if i18n.LANG == "pt" else []) + \
            (["qtbase_zh_CN"] if i18n.LANG == "zh" else [])   # and Chinese as qtbase_zh_CN
        if any(qt_words.load(name, where) for name in names):
            app.installTranslator(qt_words)
    if "--check-updates" in sys.argv[1:]:
        from inkapp import update_check
        sys.exit(update_check.main(app_version(), demo="--demo" in sys.argv[1:]))
    from inkapp.window import Window
    theme.remember_desktop(app)   # the desktop's own look, for View → Use my desktop's style
    prefs = config.read("preferences.json")
    theme.DESKTOP["on"] = bool(theme.desktop_style_name()) and prefs.get("desktop_style") is True
    theme.restore(prefs)   # Edit → Settings → Appearance
    theme.TOUCH["on"] = theme.touch_wanted(prefs)   # larger controls, menus in the toolbar: on Android, or as chosen
    theme.apply(app)
    from inkapp import report
    report.install()   # the last error nobody caught, for Help → Report a problem…
    win = Window(app_version())
    if sys.platform == "ios":   # the whole screen (Qt keeps it inside the notch's and home bar's safe area)
        from PySide6.QtCore import Qt
        win.setWindowState(win.windowState() | Qt.WindowState.WindowMaximized)
        win.setAttribute(Qt.WidgetAttribute.WA_ContentsMarginsRespectsSafeArea, True)   # (Qt's default, made sure of)
    win.show()
    from inkapp.window import FileOpener
    app.installEventFilter(FileOpener(win, app))   # macOS: a file opened from the Finder comes as an event
    if os.environ.get("INKLINE_PRINT_TEST") == "1":   # the Android build's CI check: Print, once the window is up
        from PySide6.QtCore import QTimer               # (set before the first start's questions, which wait)
        QTimer.singleShot(8000, win.print_)
    recovered = win.offer_recovery()   # work from a session that closed without saving, if there is any
    path = startup_project(sys.argv[1:])
    if not recovered and not path:
        win.offer_whats_new()          # the first start after an update (not when opening a project): what's changed
        # the first start: a short tour of the window; then (after it, not over it) ask once whether to check for
        # updates, and at most once a day after that, in the background
        if not win.offer_tour(then=win.updates.at_start):
            win.updates.at_start()
    if path and not recovered:   # recovered work isn't put aside for the project named: it can be opened next
        win.open_file(path)
    if "--update" in sys.argv[1:]:   # from the update notification's button
        win.updates.check(asked=True)
    from inkapp import workers
    workers.finish(app.exec())   # once the drawing threads have finished (see inkapp/workers.py)


if __name__ == "__main__":
    main()
