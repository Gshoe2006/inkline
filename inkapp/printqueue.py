"""File → Add to print queue / Print queue…: sheets gathered while they're made, then printed or saved together.

Each entry keeps the work as a project keeps it (project.to_json: the settings, a booklet's pages, its photos) and
what Print would have made of it (the Paper section's pages, the copies, names and answer switches: jobs.job's
arguments), so changing the design afterwards doesn't change what's queued. The queue is kept in the settings folder
(print-queue.json) until it's printed or emptied, so it survives closing Inkline.

Queue.run draws every entry's pages. Printed, each entry is its own print job (its own paper, orientation and
double-sided printing), all through one print dialog; saved, they make one PDF whose pages each keep their own paper
and orientation.
"""

import re
from dataclasses import dataclass, replace

from inkengine.i18n import tr

from . import config, project
from .state import State

FILE = "print-queue.json"
MAX_ENTRIES = 30
JOB_KEYS = ("only", "copies", "vary", "answers", "names", "answer_book", "levels")


@dataclass
class Entry:
    work: dict    # the work, as a project file keeps it
    job: dict     # jobs.job's arguments: only, copies, vary, answers, names, answer_book, levels
    name: str     # what it's called in the queue (the file name Save PDF would offer)

    def state(self, cream=True):
        """The work, as a State; a printer gets white paper (cream=False), as Print does."""
        p = project.from_json(self.work)
        s = p.settings if cream else replace(p.settings, cream=False)
        return State(s, p.photos, p.sel, p.book_sel)

    def make(self, cream=True):
        """(the jobs.Job it prints, its settings). Raises ValueError (pages that no longer make sense) or
        project.ProjectError (a damaged entry)."""
        from . import jobs
        st = self.state(cream)
        return jobs.job(st, **self.job), st.settings

    def to_json(self):
        return {"name": self.name, "job": self.job, "work": self.work}


def job_args(only="", copies=1, vary=False, answers=False, names=(), answer_book=False, levels=()):
    """jobs.job's arguments, as an entry keeps them (JSON)."""
    return {"only": str(only), "copies": int(copies), "vary": bool(vary), "answers": bool(answers),
            "names": [str(n) for n in names], "answer_book": bool(answer_book), "levels": [str(x) for x in levels]}


def sheet_name(state, project_title=""):
    """What a sheet is called in the queue: its project's name, else its title, else what it is ("Sudoku", "Booklet",
    the photo's name). In the language in use when it's added."""
    from inkengine.page import pattern_name
    s = state.settings
    if project_title or s.title.strip():
        return project_title or s.title.strip()
    if s.mode != "make":
        nm = state.photo.name if state.photo else ""
        return re.sub(r"\.[^.]+$", "", re.split(r"[\\/]", nm)[-1]) or tr("Photo")
    if s.booklet:
        return tr("Booklet")
    return tr(pattern_name(s.gen, s))


def entry(state, args, name, version="dev"):
    """A queue entry for the work open now and what Print would make of it."""
    return Entry(project.to_json(state, version), job_args(**args), str(name))


def from_json(data):
    """The entries kept in print-queue.json, each checked; a damaged one is left out (with how many were)."""
    out, skipped = [], 0
    for e in (data.get("entries") if isinstance(data, dict) else None) or []:
        try:
            job = e["job"]
            if not isinstance(job, dict) or set(job) - set(JOB_KEYS):
                raise ValueError
            got = Entry(e["work"], job_args(**job), str(e.get("name") or "…"))
            project.from_json(got.work)   # it opens
        except Exception:   # anything odd in the file: that entry is damaged
            skipped += 1
            continue
        out.append(got)
    return out[:MAX_ENTRIES], skipped


def load():
    return from_json(config.read(FILE))


def save(entries):
    """None, or a message saying what went wrong."""
    return config.write(FILE, {"entries": [e.to_json() for e in entries]}, "Print queue")


class Queue:
    """The queue's entries as one run of pages, for jobs.run (it has count, unit and name as a Job has)."""
    unit = "page"
    duplex = backs = False

    def __init__(self, entries, cream=True):
        self.parts = [e.make(cream) for e in entries]   # (job, settings)
        self.count = sum(j.count for j, _s in self.parts)
        self.name = "inkline-print-queue"
        self.label = "queue"
        self.geometry = max((j.geometry for j, _s in self.parts), key=lambda g: g.dpi)

    def amount(self):
        n = len(self.parts)
        return (tr("1 sheet from the print queue ({pages} pages)") if n == 1 else
                tr("{n} sheets from the print queue ({pages} pages)")).format(n=n, pages=self.count)

    def run(self, device, progress=None, cancelled=lambda: False):
        from . import jobs
        if jobs.QPrinter is not None and isinstance(device, jobs.QPrinter):
            return jobs.print_parts(self.parts, device, progress, cancelled)
        return jobs.draw_parts(self.parts, device, progress, cancelled)
