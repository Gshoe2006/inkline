"""Help → Report a problem… and Help → Suggest a feature…: what Inkline adds to GitHub's form, shown before the form
opens (report.py), with the page's settings to add or not for a problem. Laid out as File → Share in the gallery…
is: a hint, the rows, what stops it under them, and the buttons at the bottom right."""

from PySide6.QtCore import QTimer, Signal
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import QDialog, QHBoxLayout, QTextBrowser, QVBoxLayout

from inkengine.i18n import tr

from . import report, theme
from .template_dialog import PERSONAL_WORDS
from .widgets import Hint, button, check

COPIED_MS = 2000   # how long Copy the details reads Copied

REPORT_TITLES = {"problem": "Report a problem", "idea": "Suggest a feature"}
REPORT_INTROS = {
    "problem": "Inkline opens a bug report on GitHub in your browser, with what's below filled in. Say there what you "
               "did and what happened. You need a GitHub account. Nothing is sent until you press Submit there.",
    "idea": "Inkline opens a feature request on GitHub in your browser, with what's below filled in. Describe your "
            "idea there. You need a GitHub account. Nothing is sent until you press Submit there.",
}


class ReportDialog(QDialog):
    """kind: "problem" or "idea". s: the page's settings, offered (unticked) for a problem."""

    copied = Signal()   # Copy the details put them on the clipboard: the window says so, as it does for other copies

    def __init__(self, parent, kind, version, s=None):
        super().__init__(parent)
        self.kind, self.version = kind, version
        self.settings_json = report.page_settings(s) if kind == "problem" and s is not None else ""
        personal = report.personal_data(self.settings_json) if self.settings_json else ""
        self.setWindowTitle(tr(REPORT_TITLES[kind]))
        self.setObjectName("reportProblem" if kind == "problem" else "suggestFeature")
        lay = QVBoxLayout(self)
        lay.setContentsMargins(theme.PAD_X, theme.PAD_X, theme.PAD_X, theme.PAD_X)
        lay.setSpacing(theme.SECTION_GAP)
        lay.addWidget(Hint(REPORT_INTROS[kind]))
        self.view = QTextBrowser()
        self.view.setObjectName("reportDetails")
        lay.addWidget(self.view, 1)
        self.with_settings = check("Add this page's settings, so the problem can be repeated")
        self.with_settings.setVisible(bool(self.settings_json))
        self.with_settings.setEnabled(not personal)
        self.with_settings.toggled.connect(self.refresh)
        lay.addWidget(self.with_settings)
        self.personal = tr("This page's settings seem to hold personal data ({what}), so they can't be added.").format(
            what=tr(PERSONAL_WORDS.get(personal, personal))) if personal else ""
        self.problem = Hint()
        self.problem.setText(self.personal)
        self.problem.setVisible(bool(personal))
        lay.addWidget(self.problem)
        row = QHBoxLayout()
        row.setSpacing(theme.PAIR_GAP)
        row.addStretch(1)
        cancel = button("Cancel")
        cancel.setAutoDefault(False)
        cancel.clicked.connect(self.reject)
        self.copy = button("Copy the details")
        self.copy.setAutoDefault(False)
        self.copy.clicked.connect(self.copy_details)
        self.copy_back = QTimer(self)   # Copied goes back to Copy the details after a moment
        self.copy_back.setSingleShot(True)
        self.copy_back.setInterval(COPIED_MS)
        self.copy_back.timeout.connect(self.copy_label_back)
        self.ok = button("Open the form…", "primary")
        self.ok.setDefault(True)
        self.ok.clicked.connect(self.accept)
        row.addWidget(cancel)
        row.addWidget(self.copy)
        row.addWidget(self.ok)
        lay.addLayout(row)
        self.setMinimumWidth(460)
        self.resize(520, 480)
        self.refresh()
        self.ok.setFocus()

    def chosen_settings(self):
        """The settings to add (compact JSON), or "" when they're not ticked."""
        return self.settings_json if self.with_settings.isChecked() else ""

    def text(self):
        return report.details(self.kind, self.version, self.chosen_settings())

    def refresh(self, *_):
        self.view.setPlainText(self.text())

    def copy_details(self):
        """The details on the clipboard, the dialog left open (to open the form too): the button says Copied for a
        moment, and the window's status bar says where they are."""
        QGuiApplication.clipboard().setText(self.text())
        self.copy.setMinimumWidth(self.copy.sizeHint().width())   # the row doesn't shift for the shorter word
        self.copy.setText(tr("Copied"))
        self.copy_back.start()
        self.copied.emit()

    def copy_label_back(self):
        self.copy.setText(tr("Copy the details"))
