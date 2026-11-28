"""File → Export template… (and Presets → Share…): a name and a short description for the template, and what a
template leaves out, before the file is chosen. Laid out as Edit → Settings is: labelled rows, a hint, and the
buttons at the bottom right."""

from PySide6.QtWidgets import QDialog, QHBoxLayout, QVBoxLayout

from inkengine.i18n import tr

from . import template, theme
from .widgets import Hint, OptionRow, button, line_edit


class ExportDialog(QDialog):
    def __init__(self, parent, name=""):
        super().__init__(parent)
        self.setWindowTitle(tr("Export template"))
        self.setObjectName("exportTemplate")
        lay = QVBoxLayout(self)
        lay.setContentsMargins(theme.PAD_X, theme.PAD_X, theme.PAD_X, theme.PAD_X)
        lay.setSpacing(theme.SECTION_GAP)
        lay.addWidget(Hint("A template is a starting point to share: the design, and a booklet's pages. It leaves out "
                           "your photos, class names, names typed on name pages and the paper size. A project keeps "
                           "everything, for you."))
        self.name = line_edit(name, max_length=template.MAX_NAME)
        lay.addWidget(OptionRow("Name", self.name))
        self.description = line_edit(placeholder="e.g. A week of spelling for Year 2", max_length=template.MAX_DESCRIPTION)
        lay.addWidget(OptionRow("Description (optional)", self.description))
        row = QHBoxLayout()
        row.setSpacing(theme.PAIR_GAP)
        row.addStretch(1)
        cancel = button("Cancel")
        cancel.setAutoDefault(False)
        cancel.clicked.connect(self.reject)
        self.ok = button("Export…", "primary")
        self.ok.setDefault(True)
        self.ok.clicked.connect(self.accept)
        row.addWidget(cancel)
        row.addWidget(self.ok)
        lay.addLayout(row)
        self.name.textChanged.connect(lambda t: self.ok.setEnabled(bool(t.strip())))
        self.ok.setEnabled(bool(name.strip()))
        self.setMinimumWidth(420)
        self.name.setFocus()
        self.name.selectAll()

    def values(self):
        return self.name.text().strip(), self.description.text().strip()
