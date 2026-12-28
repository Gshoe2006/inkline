"""Copies and names → Import names…: a class list from the school's system, as a spreadsheet or text file, into the
Names field.

A roster is read into rows of cells (read), whatever it came as: CSV or tab-separated text in any of the usual
encodings and separators, a plain list (one name a line), an Excel workbook (.xlsx) or an OpenDocument spreadsheet
(.ods), the last two read with the standard library (zip and XML), first sheet only. Its header row, if it has one, says
which column is the first names and which the surnames, in any of Inkline's languages (columns); otherwise the first
column that looks like names is used. names() then writes each child as the Names field holds them: first names
(with a surname's initial where two children share one), first name and initial, or full names.

Nothing leaves the computer: the file is read where it is, and only the names chosen go into the Names field."""

import csv
import io
import re
import zipfile
import xml.etree.ElementTree as ET

from inkengine.listsep import COMMAS, SEMICOLONS

from .classset import MAX_COPIES

FILTER = "Class lists (*.csv *.txt *.tsv *.xlsx *.ods);;All files (*)"
MAX_BYTES = 5 * 1024 * 1024        # a class list is a few kilobytes; a bigger file isn't one
MAX_UNZIPPED = 40 * 1024 * 1024    # what a spreadsheet's sheet may unpack to (a zip can unpack to far more than it is)
MAX_ROWS = 2000
MAX_CELLS = 40
MAX_NAME = 40                      # one child's name, as Names and levels… keeps it

STYLES = ("first", "initial", "full")   # names(): how each child is written
STYLE_NAMES = {"first": "First names (with an initial where two are alike)",
               "initial": "First name and the surname's initial",
               "full": "Full names"}

# header words, folded (lower case, no accents or punctuation), in Inkline's languages
PREFERRED = {"preferred first name", "preferred name", "preferred forename", "known as", "chosen name", "nickname",
             "rufname", "prenom usuel", "nombre preferido", "nome social", "nome preferido",
             "roepnaam", "tilltalsnamn"}
FIRST = {"first name", "firstname", "first", "given name", "given names", "forename", "forenames", "legal forename",
         "legal first name", "student first name", "pupil first name", "vorname", "prenom", "nombre", "nombres",
         "nome", "voornaam", "imie", "primeiro nome", "fornamn", "имя", "імя", "ім'я", "名", "名前", "이름",
         "الاسم الاول", "שם פרטי"}
LAST = {"last name", "lastname", "last", "surname", "family name", "legal surname", "student last name",
        "pupil surname", "nachname", "familienname", "nom", "nom de famille", "apellido", "apellidos", "cognome",
        "achternaam", "nazwisko", "sobrenome", "apelido", "efternamn", "фамилия", "прізвище", "姓", "苗字", "성",
        "اسم العائلة", "שם משפחה"}
FULL = {"name", "full name", "student", "student name", "pupil", "pupil name", "child", "child name", "learner",
        "names", "nom complet", "nombre completo", "nome completo", "volledige naam", "imie i nazwisko",
        "namn", "fullstandigt namn", "фио", "піб", "氏名", "姓名", "学生", "生徒", "학생", "الاسم", "اسم الطالب", "שם",
        "שם התלמיד", "naam", "nome e cognome", "nombre y apellidos"}


class RosterError(Exception):
    """A file that can't be read as a class list: the message (in English, for tr) says why, after "it"."""

    def text(self):
        from inkengine.i18n import tr
        return tr(str(self))


def _fold(text):
    """A header with case, accents and punctuation set aside ("Prénom" → "prenom")."""
    import unicodedata
    t = unicodedata.normalize("NFKD", str(text)).lower()
    t = "".join(ch for ch in t if not unicodedata.combining(ch))
    t = re.sub(r"[_\-.:/*()\[\]#]+", " ", t)
    return unicodedata.normalize("NFC", " ".join(t.split()))


PREFERRED, FIRST, LAST, FULL = ({_fold(w) for w in words} for words in (PREFERRED, FIRST, LAST, FULL))


# --- reading ----------------------------------------------------------------------------------------------------
def _decode(data):
    """Text in UTF-16 (with its mark), UTF-8, or else Windows' Western encoding, as spreadsheets save CSV."""
    if data[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return data.decode("utf-16", errors="replace")
    try:
        return data.decode("utf-8-sig")
    except UnicodeDecodeError:
        return data.decode("cp1252", errors="replace")


def _text_rows(text):
    """CSV, semicolon- or tab-separated text, or a plain list: rows of cells."""
    lines = [ln for ln in text.splitlines() if ln.strip()][:MAX_ROWS]
    if not lines:
        return []
    counts = {sep: sum(ln.count(sep) for ln in lines[:50]) for sep in ("\t", ";", ",")}
    sep = max(counts, key=counts.get)
    if counts[sep] == 0:
        return [[ln.strip()] for ln in lines]
    if sep == "," and all(ln.count(",") == 1 for ln in lines[:50]) and not counts["\t"] and not counts[";"]:
        # "Smith, Ava" a line, with no header: a plain list whose names have a comma in them
        if not any(_fold(c) in FIRST | LAST | FULL | PREFERRED for c in lines[0].split(",")):
            return [[ln.strip()] for ln in lines]
    rows = list(csv.reader(io.StringIO("\n".join(lines)), delimiter=sep))
    return [[c.strip() for c in r[:MAX_CELLS]] for r in rows]


def _zipped(z, name):
    info = z.getinfo(name)
    if info.file_size > MAX_UNZIPPED:
        raise RosterError("is too big to be a class list")
    with z.open(info) as f:
        data = f.read(MAX_UNZIPPED + 1)
    if len(data) > MAX_UNZIPPED:
        raise RosterError("is too big to be a class list")
    return data


def _col_index(ref):
    """'C12' → 2."""
    n = 0
    for ch in re.match(r"[A-Z]*", ref).group():
        n = n * 26 + ord(ch) - 64
    return max(0, n - 1)


def _xlsx_rows(z):
    ns = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
    shared = []
    if "xl/sharedStrings.xml" in z.namelist():
        for si in ET.fromstring(_zipped(z, "xl/sharedStrings.xml")).iterfind("m:si", ns):
            shared.append("".join(t.text or "" for t in si.iter("{%s}t" % ns["m"])))
    sheets = sorted(n for n in z.namelist() if re.fullmatch(r"xl/worksheets/sheet\d+\.xml", n))
    if not sheets:
        raise RosterError("isn't a spreadsheet Inkline can read")
    first = "xl/worksheets/sheet1.xml" if "xl/worksheets/sheet1.xml" in sheets else sheets[0]
    rows = []
    for row in ET.fromstring(_zipped(z, first)).iter("{%s}row" % ns["m"]):
        cells = {}
        for c in row.iterfind("m:c", ns):
            col = _col_index(c.get("r", "")) if c.get("r") else len(cells)
            if col >= MAX_CELLS:
                continue
            kind, v = c.get("t"), c.find("m:v", ns)
            if kind == "s" and v is not None and (v.text or "").isdigit() and int(v.text) < len(shared):
                cells[col] = shared[int(v.text)]
            elif kind == "inlineStr":
                cells[col] = "".join(t.text or "" for t in c.iter("{%s}t" % ns["m"]))
            elif v is not None:
                cells[col] = v.text or ""
        if cells:
            rows.append([cells.get(i, "").strip() for i in range(max(cells) + 1)])
        if len(rows) >= MAX_ROWS:
            break
    return rows


def _ods_rows(z):
    t = "urn:oasis:names:tc:opendocument:xmlns:table:1.0"
    x = "urn:oasis:names:tc:opendocument:xmlns:text:1.0"
    root = ET.fromstring(_zipped(z, "content.xml"))
    table = next(root.iter("{%s}table" % t), None)
    rows = []
    for row in table.iter("{%s}table-row" % t) if table is not None else []:
        cells = []
        for c in row:
            if c.tag not in ("{%s}table-cell" % t, "{%s}covered-table-cell" % t):
                continue
            text = "\n".join("".join(p.itertext()) for p in c.iter("{%s}p" % x)).strip()
            reps = min(int(c.get("{%s}number-columns-repeated" % t, "1") or 1), MAX_CELLS)
            cells += [text] * reps
            if len(cells) >= MAX_CELLS:
                break
        cells = cells[:MAX_CELLS]
        while cells and not cells[-1]:
            cells.pop()
        if cells:
            reps = min(int(row.get("{%s}number-rows-repeated" % t, "1") or 1), MAX_ROWS)
            rows += [cells] * (1 if reps > 50 else reps)
        if len(rows) >= MAX_ROWS:
            break
    return rows


def read_bytes(data):
    """A class list file's rows of cells (strings). Raises RosterError."""
    if len(data) > MAX_BYTES:
        raise RosterError("is too big to be a class list")
    if data[:4] == b"PK\x03\x04":
        try:
            with zipfile.ZipFile(io.BytesIO(data)) as z:
                names = z.namelist()
                if any(n.startswith("xl/") for n in names):
                    rows = _xlsx_rows(z)
                elif "content.xml" in names:
                    rows = _ods_rows(z)
                else:
                    raise RosterError("isn't a spreadsheet Inkline can read")
        except (zipfile.BadZipFile, ET.ParseError, KeyError, ValueError):
            raise RosterError("is damaged, or isn't a spreadsheet Inkline can read") from None
    elif data[:8] == b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1":
        raise RosterError("is an old Excel file (.xls). Save it as .xlsx or CSV, then import that")
    else:
        if b"\x00" in data[:4096] and data[:2] not in (b"\xff\xfe", b"\xfe\xff"):
            raise RosterError("isn't a spreadsheet or text file Inkline can read")
        rows = _text_rows(_decode(data))
    rows = [r for r in rows if any(c.strip() for c in r)]
    if not rows:
        raise RosterError("has no names in it")
    return rows


def read(path):
    with open(path, "rb") as f:
        data = f.read(MAX_BYTES + 1)
    return read_bytes(data)


# --- which columns are names -------------------------------------------------------------------------------------
def _looks_like_name(cell):
    c = cell.strip()
    return bool(c) and len(c) <= 60 and not re.search(r"\d|@|https?:", c) and any(ch.isalpha() for ch in c)


def columns(rows):
    """(header row index or None, the names column, the surnames column or None, the column to take a name from where
    the names column is empty, or None: legal first names, under preferred ones): from the header's words, else the
    first column whose cells look like names."""
    for i, row in enumerate(rows[:5]):
        folded = [_fold(c) for c in row]
        pick = lambda words: next((j for j, f in enumerate(folded) if f in words), None)
        pref, first, last, full = pick(PREFERRED), pick(FIRST), pick(LAST), pick(FULL)
        if first is None and pref is None and last is not None and full is None:   # "Nom" on its own: whole names
            full, last = last, None
        if pref is not None:
            return i, pref, last, first
        if first is not None:
            return i, first, last, None
        if full is not None:
            return i, full, None, None
    width = max(len(r) for r in rows)
    body = rows[:200]
    scores = [sum(_looks_like_name(r[j]) for r in body if j < len(r)) for j in range(width)]
    best = max(range(width), key=lambda j: (scores[j], -j))
    return None, best, None, None


def column_names(rows, header):
    """What each column is called in the dialog: its header, or "Column 2 (Ava)" from its first cell."""
    from inkengine.i18n import tr
    width = max(len(r) for r in rows)
    out = []
    for j in range(width):
        head = rows[header][j].strip() if header is not None and j < len(rows[header]) else ""
        first = next((r[j].strip() for r in rows[(header + 1) if header is not None else 0:] if j < len(r)
                      and r[j].strip()), "")
        out.append(head or tr("Column {n} ({example})").format(n=j + 1, example=first[:20]) if first or head else
                   tr("Column {n}").format(n=j + 1))
    return out


# --- writing the names ---------------------------------------------------------------------------------------------
def clean(text):
    """A name as the Names field can hold it: no separators (they'd split it in two), spaces as one."""
    return " ".join(re.sub(rf"[{COMMAS}{SEMICOLONS}\n\r\t]", " ", text or "").split())[:MAX_NAME]


def _split(given, surname):
    """(first name, surname) for a child: from the two columns, or from a whole name ("Ava Smith", "Smith, Ava")."""
    given, surname = (given or "").strip(), (surname or "").strip()
    if surname:
        return given, surname
    if "," in given:
        last, _c, first = given.partition(",")
        return first.strip(), last.strip()
    parts = given.split()
    return (parts[0], " ".join(parts[1:])) if len(parts) > 1 else (given, "")


def _initial(surname):
    s = surname.strip()
    return (s[0].upper() + ".") if s else ""


def children(rows, header, name_col, surname_col=None, fallback_col=None):
    """[(first name, surname)] for each child row (the header and empty rows left out); fallback_col: where to take
    the name from when the names column is empty in a row."""
    cell = lambda r, j: r[j] if j is not None and j < len(r) else ""
    out = []
    for i, r in enumerate(rows):
        if i == header:
            continue
        given = cell(r, name_col).strip() or cell(r, fallback_col)
        surname = cell(r, surname_col)
        if not _looks_like_name(given):   # an empty row, a number, an email address
            continue
        first, last = _split(given, surname)
        if first:
            out.append((first, last))
    return out


def names(kids, style="first"):
    """Each child as the Names field writes them (STYLES)."""
    full = [clean(f"{f} {s}") if s else clean(f) for f, s in kids]
    if style == "full":
        return full
    with_initial = [clean(f"{f} {_initial(s)}") if s else clean(f) for f, s in kids]
    if style == "initial":
        return with_initial
    firsts = [clean(f) for f, _s in kids]
    out = []
    for i, f in enumerate(firsts):
        if firsts.count(f) == 1:
            out.append(f)
        elif with_initial.count(with_initial[i]) == 1:
            out.append(with_initial[i])
        else:
            out.append(full[i])
    return out


def names_text(names_list):
    """The Names field's text, at most a class set's copies."""
    return ", ".join(n for n in names_list[:MAX_COPIES] if n)
