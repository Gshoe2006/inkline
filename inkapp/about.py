"""Help → About Inkline: the versions, what Inkline is, who made it and the work by others it ships (credits.py)."""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QDialog, QHBoxLayout, QTextBrowser, QVBoxLayout

from inkengine import __version__ as ENGINE
from inkengine.i18n import tr

from . import credits, theme
from .widgets import button


class AboutDialog(QDialog):
    def __init__(self, parent, version):
        super().__init__(parent)
        self.setWindowTitle(tr("About Inkline"))
        lay = QVBoxLayout(self)
        lay.setContentsMargins(theme.PAD_X, theme.PAD_X, theme.PAD_X, theme.PAD_X)
        lay.setSpacing(theme.SECTION_GAP)
        self.view = QTextBrowser()
        self.view.setObjectName("about")
        self.view.setOpenExternalLinks(True)
        self.view.setMarkdown(credits.markdown(version, ENGINE))
        lay.addWidget(self.view, 1)
        row = QHBoxLayout()
        row.addStretch(1)
        close = button("Close", "primary")
        close.clicked.connect(self.accept)
        close.setDefault(True)
        row.addWidget(close)
        lay.addLayout(row)
        self.resize(560, 560)
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
