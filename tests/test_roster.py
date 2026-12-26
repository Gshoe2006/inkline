"""Copies and names → Import names…: a class list file from the school's system into Names (inkapp/roster.py)."""

import io
import zipfile

import pytest
from PySide6.QtWidgets import QDialog

from inkapp import roster
from conftest import settle

SIMS = ("Legal Surname,Legal Forename,Preferred forename,Year Group,UPN\n"
        "Smith,Avaline,Ava,Year 2,A123\nJones,Benjamin,Ben,Year 2,A124\nBrown,Ava,,Year 2,A125\n")


def _names(data, style="first"):
    rows = roster.read_bytes(data)
    return roster.names(roster.children(rows, *roster.columns(rows)), style)


def test_a_schools_export_gives_first_names_with_an_initial_where_two_are_alike():
    assert _names(SIMS.encode()) == ["Ava S.", "Ben", "Ava B."]   # preferred names; Brown has none: her legal one
    assert _names(SIMS.encode(), "initial") == ["Ava S.", "Ben J.", "Ava B."]
    assert _names(SIMS.encode(), "full") == ["Ava Smith", "Ben Jones", "Ava Brown"]


def test_a_brazilian_export_uses_the_nome_social():
    data = "Nome,Sobrenome,Nome social\nGabriel,Souza,Gabi\nLucas,Lima,\n".encode()
    assert _names(data) == ["Gabi", "Lucas"]   # the nome social; Lima has none: his registered name
    assert _names(data, "full") == ["Gabi Souza", "Lucas Lima"]


@pytest.mark.parametrize("data, expect", [
    (b"Ava Smith\nBen Jones\n", ["Ava", "Ben"]),                                   # a plain list
    (b"Smith, Ava\nJones, Ben\n", ["Ava", "Ben"]),                                 # surname first
    ("Nom;Prénom\nDurand;Léa\nMartin;Hugo\n".encode("utf-16"), ["Léa", "Hugo"]),   # French, semicolons, UTF-16
    ("Nachname\tVorname\nMüller\tJonas\n".encode("cp1252"), ["Jonas"]),           # German, tabs, Windows' encoding
    ("﻿id,name,email\n1,Ava Smith,a@school.org\n2,Ben Jones,b@school.org\n".encode(), ["Ava", "Ben"]),
    ("氏名\n山田 花子\n".encode(), ["山田"]),
])
def test_any_usual_text_file(data, expect):
    assert _names(data) == expect


def _xlsx(rows):
    """A minimal workbook: shared strings, as Excel writes text, and a number cell."""
    strings, xml_rows = [], []
    for r, row in enumerate(rows, 1):
        cells = []
        for c, v in enumerate(row):
            ref = f"{chr(65 + c)}{r}"
            if isinstance(v, int):
                cells.append(f'<c r="{ref}"><v>{v}</v></c>')
            else:
                strings.append(v)
                cells.append(f'<c r="{ref}" t="s"><v>{len(strings) - 1}</v></c>')
        xml_rows.append(f'<row r="{r}">{"".join(cells)}</row>')
    ns = 'xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"'
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("xl/sharedStrings.xml", f"<sst {ns}>" + "".join(f"<si><t>{s}</t></si>" for s in strings) + "</sst>")
        z.writestr("xl/worksheets/sheet1.xml", f"<worksheet {ns}><sheetData>{''.join(xml_rows)}</sheetData></worksheet>")
    return buf.getvalue()


def _ods(rows):
    t = 'xmlns:table="urn:oasis:names:tc:opendocument:xmlns:table:1.0"'
    x = 'xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0"'
    o = 'xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0"'
    body = "".join("<table:table-row>" + "".join(f"<table:table-cell><text:p>{v}</text:p></table:table-cell>"
                                                 for v in row) + "</table:table-row>" for row in rows)
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("mimetype", "application/vnd.oasis.opendocument.spreadsheet")
        z.writestr("content.xml", f"<office:document-content {o} {t} {x}><office:body><office:spreadsheet>"
                                  f"<table:table>{body}</table:table></office:spreadsheet></office:body>"
                                  "</office:document-content>")
    return buf.getvalue()


def test_spreadsheets_from_excel_and_libreoffice():
    rows = [["Student ID", "First Name", "Last Name"], [1001, "Ava", "Smith"], [1002, "Ben", "Jones"]]
    assert _names(_xlsx(rows), "full") == ["Ava Smith", "Ben Jones"]
    assert _names(_ods([["Prénom", "Nom"], ["Léa", "Durand"]]), "initial") == ["Léa D."]


@pytest.mark.parametrize("data, why", [
    (b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1" + b"\0" * 100, "old Excel"),
    (b"\x89PNG\r\n\x1a\n\0\0\0\rIHDR", "isn't a spreadsheet or text file"),
    (b"PK\x03\x04garbage", "damaged"),
    (b"\n \n", "no names"),
    (b"a" * (roster.MAX_BYTES + 1), "too big"),
])
def test_files_that_arent_class_lists_say_why(data, why):
    with pytest.raises(roster.RosterError) as e:
        roster.read_bytes(data)
    assert why in e.value.text()


def test_a_spreadsheet_that_unpacks_too_far_is_refused(monkeypatch):
    monkeypatch.setattr(roster, "MAX_UNZIPPED", 100)
    with pytest.raises(roster.RosterError, match="too big"):
        roster.read_bytes(_xlsx([["Name"]] + [[f"Child {i}"] for i in range(50)]))


def test_names_are_cleaned_and_kept_to_a_class_set():
    rows = [["Name"], ["  Ava ;  Smith "], ["Ben\tJones"]] + [[f"Kid {a}{b}"] for a in "ABCDEFGHIJ" for b in "abcdefghijklmnopqrst"]
    kids = roster.children(rows, 0, 0)
    assert roster.names(kids, "full")[:2] == ["Ava Smith", "Ben Jones"]   # no separators left to split a name in two
    text = roster.names_text(roster.names(kids, "full"))
    assert text.count(",") == 99


# --- in the window ------------------------------------------------------------------------------------------------
@pytest.fixture
def win(tmp_path, monkeypatch):
    monkeypatch.setenv("INKLINE_CONFIG_DIR", str(tmp_path / "config"))
    from inkapp.window import Window
    w = Window("8.0.0", remember=False)
    w.show()
    settle(w)
    w.msgs = []
    w.status.connect(w.msgs.append)
    yield w
    w.history.setClean()
    w.close()


def test_the_dialog_chooses_columns_and_how_names_are_written(win):
    from inkapp.class_dialog import ImportNamesDialog
    d = ImportNamesDialog(win, roster.read_bytes(SIMS.encode()), "class.csv", typed=3)
    assert d.names_col.currentText() == "Preferred forename" and d.surnames_col.currentText() == "Legal Surname"
    assert d.text() == "Ava S., Ben, Ava B." and d.count.text() == "3 names." and d.ok.isEnabled()
    assert any("replace the 3 names" in h.text() for h in d.findChildren(type(d.count)))
    d.style.set_value("full")
    assert d.found.item(0).text() == "Ava Smith"
    d.names_col.set_value(4)   # UPN: no names
    assert d.count.text().startswith("No names") and not d.ok.isEnabled()
    d.names_col.set_value(1)
    assert d.found.item(0).text() == "Avaline Smith"
    d.close()


def test_import_puts_the_names_in_names(win, tmp_path, monkeypatch):
    f = tmp_path / "Class 2B.csv"
    f.write_text(SIMS)

    class Accept:
        def __init__(self, real):
            self.real = real
            self.names = real.names

        def exec(self):
            return QDialog.DialogCode.Accepted

        def text(self):
            return self.real.text()

        def deleteLater(self):
            self.real.deleteLater()
    made = win._import_names_dialog
    monkeypatch.setattr(win, "_import_names_dialog", lambda *a: Accept(made(*a)))
    assert win.import_names(str(f))
    assert win.sidebar.copies_names.text() == "Ava S., Ben, Ava B."
    assert "Put 3 names from Class 2B.csv in Names." in win.msgs[-1]
    bad = tmp_path / "old.xls"
    bad.write_bytes(b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1" + b"\0" * 64)
    assert not win.import_names(str(bad)) and "old Excel file" in win.msgs[-1]
    assert win.sidebar.copies_names.text() == "Ava S., Ben, Ava B."   # left as it was
    assert not win.import_names(str(tmp_path / "gone.csv")) and "Couldn't find" in win.msgs[-1]


def test_the_button_sits_under_save_names_as_a_list(win, monkeypatch):
    sb = win.sidebar
    assert sb.class_list_import_btn.parentWidget() is sb.class_list_import_row
    asked = []
    monkeypatch.setattr(win, "import_names", lambda path=None: asked.append(path))
    sb.class_list_import_btn.click()
    assert asked == [None]
