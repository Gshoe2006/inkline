"""The shared template gallery: templates other teachers have shared, read from GitHub Pages (opt-in, read-only).

The gallery lives in Inkline's repository (gallery/, made by packaging/gallery.py) and is published with the
translation review site at BASE. File → Starter templates… shows it under "Gallery (online)", only once the person
has said yes to looking (preferences.json "gallery": true; Edit → Settings turns it off again).

What goes over the network: plain HTTPS GET requests to BASE for index.json, the preview pictures and a template
when one is chosen, with the generic User-Agent "Inkline-gallery" and, for the index, the ETag / Last-Modified the
server gave last time. No cookies, no accounts, nothing about the person or their work; GitHub sees an IP address,
as for any web page.

Everything that comes back is untrusted:
- every answer is read up to a size cap (and refused past it), with a timeout; redirects only to the same host;
- the index is JSON of bounded nesting (checked before it's parsed), each entry checked field by field (an entry
  that isn't right is skipped, never shown); its files' paths are fixed by the entry's id, so it can't point
  anywhere but BASE;
- a preview is decoded only if it's a PNG whose header says it's at most MAX_PREVIEW_SIDE pixels a side;
- a template must be exactly the size and SHA-256 the index gives, then pass template.loads' strict checks.

Downloads are cached in the user's cache folder (cache_dir()), at most CACHE_LIMIT bytes: the index with its
ETag, the previews and templates by their SHA-256 (so they never need asking for again).
"""

import hashlib
import json
import os
import re
import threading
import time
import urllib.parse

from PySide6.QtCore import QObject, Signal

from inkengine.ages import AGES
from inkengine.i18n import LANGUAGES, tr

from . import template, workers

BASE = "https://gshoe2006.github.io/inkline/gallery/"
INDEX = "index.json"
USER_AGENT = "Inkline-gallery"
APP, KIND, FORMAT = "Inkline", "gallery", 1
TIMEOUT = 10                     # seconds, waiting on the server (and three times that for a whole download)
MAX_INDEX_BYTES = 512 * 1024     # 300 entries of ~600 bytes is about 180 KB
MAX_ENTRIES = 300
MAX_DEPTH = 6                    # {"templates": [{"tags": [...]}]} is 4 deep
MAX_PREVIEW_BYTES = 256 * 1024
MAX_PREVIEW_SIDE = 800           # px: packaging/gallery.py makes them PREVIEW_HEIGHT tall
MAX_AUTHOR = 40
MAX_TAGS, MAX_TAG = 8, 24
CACHE_LIMIT = 20 * 1024 * 1024
ID = re.compile(r"[a-z0-9](?:[a-z0-9-]{0,58}[a-z0-9])?\Z")
HEX64 = re.compile(r"[0-9a-f]{64}\Z")
AGE_KEYS = tuple(AGES)           # "any", "4-6", "7-9", "10+"
WHATS = ("booklet", "design")
# where a copy can't reach the internet (none since 7.0: the Flatpak asks for network access for this and the update
# check)
NO_NETWORK = ()


class GalleryError(Exception):
    """Something from the network that can't be used: the message (English, for tr) says what, to show."""


MESSAGES = {"offline": "Couldn't reach the gallery. Check the internet connection and try again.",
            "bad_list": "The gallery's list couldn't be read. Try again later.",
            "too_big": "The download was bigger than it should be, so Inkline stopped it.",
            "tampered": "The template didn't match the gallery's list (its SHA-256 differs), so Inkline didn't use it."}
OFFLINE, BAD_LIST, TOO_BIG, TAMPERED = (MESSAGES[k] for k in ("offline", "bad_list", "too_big", "tampered"))


# --- the opt-in --------------------------------------------------------------------------------------------------
def available(kind):
    """Whether this copy can reach the gallery at all (a Flatpak has no network)."""
    return kind not in NO_NETWORK


def choice(prefs):
    """True (look), False (said no), or None (not asked yet)."""
    v = prefs.get("gallery")
    return v if isinstance(v, bool) else None


# --- URLs: only BASE's own files ----------------------------------------------------------------------------------
def check_url(url):
    """url, if it's HTTPS (or plain HTTP to this computer, for tests); else GalleryError."""
    p = urllib.parse.urlsplit(url)
    loopback = p.hostname in ("127.0.0.1", "localhost", "::1")
    if not (p.scheme == "https" or p.scheme == "http" and loopback) or not p.hostname or p.username or p.password:
        raise GalleryError(OFFLINE)
    return url


def file_url(path, base=None):
    """The URL of one of the gallery's files (a path made by entry_paths, never one from the network)."""
    return check_url((base or BASE) + path)


def entry_paths(entry_id):
    """(template, preview) paths for an id: fixed by it, so an index can't point elsewhere."""
    return f"templates/{entry_id}.{template.EXT}", f"previews/{entry_id}.png"


# --- fetching ------------------------------------------------------------------------------------------------------
def _opener():
    import urllib.request
    from .updater import tls_context

    class SameHost(urllib.request.HTTPRedirectHandler):
        """Follow a redirect only to the same scheme and host (GitHub Pages adds a slash, at most)."""

        def redirect_request(self, req, fp, code, msg, headers, newurl):
            a, b = urllib.parse.urlsplit(req.full_url), urllib.parse.urlsplit(urllib.parse.urljoin(req.full_url, newurl))
            if (a.scheme, a.hostname, a.port) != (b.scheme, b.hostname, b.port):
                return None   # urllib then raises HTTPError for the 3xx
            return super().redirect_request(req, fp, code, msg, headers, newurl)

    # no cookie handler: urllib's default opener keeps none
    return urllib.request.build_opener(urllib.request.HTTPSHandler(context=tls_context()), SameHost)


def fetch(url, limit, timeout=TIMEOUT, headers=None):
    """GET url: (status, body, response headers). Raises GalleryError (offline, refused, or over limit bytes); a
    304 Not Modified comes back as (304, b"", headers)."""
    import http.client
    import urllib.error
    import urllib.request
    check_url(url)
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "*/*", **(headers or {})})
    try:
        with _opener().open(req, timeout=timeout) as r:
            length = r.headers.get("Content-Length")
            if length and length.isdigit() and int(length) > limit:
                raise GalleryError(TOO_BIG)
            body, end = b"", time.monotonic() + 3 * timeout   # a server that trickles bytes is stopped too
            while len(body) <= limit:
                chunk = r.read(min(64 * 1024, limit + 1 - len(body)))
                if not chunk:
                    break
                body += chunk
                if time.monotonic() > end:
                    raise GalleryError(OFFLINE)
            if len(body) > limit:
                raise GalleryError(TOO_BIG)
            return r.status, body, dict(r.headers)
    except urllib.error.HTTPError as e:
        if e.code == 304:
            return 304, b"", dict(e.headers or {})
        raise GalleryError(OFFLINE) from None
    except GalleryError:
        raise
    except (OSError, ValueError, http.client.HTTPException):
        raise GalleryError(OFFLINE) from None


# --- the index: untrusted JSON -----------------------------------------------------------------------------------
def depth(text):
    """How deeply text's JSON nests ([ and { outside strings), read without parsing it."""
    deepest = level = 0
    in_str = esc = False
    for c in text:
        if in_str:
            if esc:
                esc = False
            elif c == "\\":
                esc = True
            elif c == '"':
                in_str = False
        elif c == '"':
            in_str = True
        elif c in "[{":
            level += 1
            deepest = max(deepest, level)
        elif c in "]}":
            level -= 1
    return deepest


def _no_constant(name):
    raise ValueError(name)


def loads_limited(raw, limit, most_depth=MAX_DEPTH):
    """JSON from bytes, at most limit bytes and most_depth deep, without NaN or Infinity; else GalleryError."""
    if len(raw) > limit:
        raise GalleryError(TOO_BIG)
    try:
        text = raw.decode("utf-8")
        if depth(text) > most_depth:
            raise ValueError("too deep")
        return json.loads(text, parse_constant=_no_constant)
    except (ValueError, RecursionError, UnicodeDecodeError):
        raise GalleryError(BAD_LIST) from None


class Entry:
    """One shared template, as the index lists it (every field checked)."""

    def __init__(self, d):
        self.id = d["id"]
        self.name, self.description, self.author = d["name"], d["description"], d["author"]
        self.languages, self.age, self.tags = d["languages"], d["age"], d["tags"]
        self.what, self.pages = d["what"], d["pages"]
        self.sha256, self.size = d["sha256"], d["size"]
        self.preview_sha256, self.preview_size = d["preview_sha256"], d["preview_size"]
        self.file, self.preview = entry_paths(self.id)

    def text(self):
        """Everything search looks in."""
        return " ".join([self.name, self.description, self.author, *self.tags])


def _field(d, key, most, required=False):
    v = d.get(key, "")
    if not isinstance(v, str) or len(v) > most * 4:
        raise ValueError(key)
    v = template.clean_text(v, most)
    if required and not v:
        raise ValueError(key)
    return v


def _int(d, key, lo, hi):
    v = d.get(key)
    if isinstance(v, bool) or not isinstance(v, int) or not lo <= v <= hi:
        raise ValueError(key)
    return v


def _hex(d, key):
    v = d.get(key)
    if not isinstance(v, str) or not HEX64.match(v):
        raise ValueError(key)
    return v


def check_entry(d):
    """An index entry as {field: value}, each checked; ValueError naming the first field that's wrong."""
    if not isinstance(d, dict):
        raise ValueError("entry")
    entry_id = d.get("id")
    if not isinstance(entry_id, str) or not ID.match(entry_id):
        raise ValueError("id")
    langs = d.get("languages")
    if not isinstance(langs, list) or not 1 <= len(langs) <= len(LANGUAGES) \
            or any(not isinstance(c, str) or c not in LANGUAGES for c in langs) or len(set(langs)) != len(langs):
        raise ValueError("languages")
    tags = d.get("tags", [])
    if not isinstance(tags, list) or len(tags) > MAX_TAGS or any(not isinstance(t, str) or not 0 < len(t) <= MAX_TAG
                                                                  for t in tags):
        raise ValueError("tags")
    if d.get("age") not in AGE_KEYS:
        raise ValueError("age")
    if d.get("what") not in WHATS:
        raise ValueError("what")
    file, preview = entry_paths(entry_id)
    if d.get("file") != file or d.get("preview") != preview:   # the paths an id has: nothing else is fetched
        raise ValueError("file")
    return {"id": entry_id, "name": _field(d, "name", template.MAX_NAME, True),
            "description": _field(d, "description", template.MAX_DESCRIPTION),
            "author": _field(d, "author", MAX_AUTHOR), "languages": list(langs), "age": d["age"],
            "tags": [template.clean_text(t, MAX_TAG) for t in tags], "what": d["what"],
            "pages": _int(d, "pages", 1, template.MAX_PAGES + 1),
            "file": file, "sha256": _hex(d, "sha256"), "size": _int(d, "size", 1, template.MAX_BYTES),
            "preview": preview, "preview_sha256": _hex(d, "preview_sha256"),
            "preview_size": _int(d, "preview_size", 1, MAX_PREVIEW_BYTES)}


def parse_index(raw):
    """The entries in an index.json (bytes): a list of Entry, those that aren't right left out. GalleryError if the
    whole file isn't a gallery index."""
    data = loads_limited(raw, MAX_INDEX_BYTES)
    if not isinstance(data, dict) or data.get("app") != APP or data.get("kind") != KIND:
        raise GalleryError(BAD_LIST)
    fmt = data.get("format")
    if isinstance(fmt, bool) or not isinstance(fmt, int) or not 1 <= fmt <= FORMAT:
        raise GalleryError(BAD_LIST)
    items = data.get("templates")
    if not isinstance(items, list):
        raise GalleryError(BAD_LIST)
    out, seen = [], set()
    for d in items[:MAX_ENTRIES]:
        try:
            e = Entry(check_entry(d))
        except (ValueError, KeyError):
            continue   # one bad entry never hides the rest
        if e.id not in seen:
            seen.add(e.id)
            out.append(e)
    return out


def matches(entry, query="", language="", age=""):
    """Whether an entry is shown for the words searched (all of them, in its name, description, author or tags), a
    language code ("" for any) and an age ("" for any; an entry for any age suits every age)."""
    from .layout import _plain
    if language and language not in entry.languages:
        return False
    if age and entry.age not in ("any", age):
        return False
    text = _plain(entry.text())
    return all(w in text for w in _plain(query).split())


# --- the cache ------------------------------------------------------------------------------------------------------
def cache_dir():
    """$INKLINE_CACHE_DIR (tests), else the system's cache folder for Inkline, with gallery/ in it."""
    if os.environ.get("INKLINE_CACHE_DIR"):
        root = os.environ["INKLINE_CACHE_DIR"]
    elif os.name == "nt":
        root = os.path.join(os.environ.get("LOCALAPPDATA") or os.path.expanduser("~"), "Inkline", "Cache")
    elif os.uname().sysname == "Darwin":
        root = os.path.expanduser("~/Library/Caches/Inkline")
    else:
        root = os.path.join(os.environ.get("XDG_CACHE_HOME") or os.path.expanduser("~/.cache"), "inkline")
    return os.path.join(root, "gallery")


class Cache:
    """The index (with its ETag / Last-Modified) and files kept by SHA-256, at most limit bytes in all."""

    def __init__(self, folder=None, limit=CACHE_LIMIT):
        self.folder, self.limit = folder or cache_dir(), limit
        self._lock = threading.Lock()

    def _path(self, *parts):
        return os.path.join(self.folder, *parts)

    def _write(self, path, data):
        try:
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path + ".tmp", "wb") as f:
                f.write(data)
            os.replace(path + ".tmp", path)
        except OSError:
            pass   # a cache that can't be written is only slower

    def index(self):
        """(raw index, {etag, last_modified}) kept from last time, or (None, {})."""
        try:
            with open(self._path(INDEX), "rb") as f:
                raw = f.read(MAX_INDEX_BYTES + 1)
            with open(self._path("index-meta.json"), encoding="utf-8") as f:
                meta = json.load(f)
            return raw, ({k: v for k, v in meta.items() if k in ("etag", "last_modified") and isinstance(v, str)
                          and len(v) < 200} if isinstance(meta, dict) else {})
        except (OSError, ValueError):
            return None, {}

    def keep_index(self, raw, headers):
        self._write(self._path(INDEX), raw)
        meta = {"etag": headers.get("ETag") or headers.get("Etag") or "",
                "last_modified": headers.get("Last-Modified") or ""}
        self._write(self._path("index-meta.json"), json.dumps(meta).encode("utf-8"))

    def get(self, sha256, ext):
        """A kept file's bytes, if it's still the one with that SHA-256."""
        try:
            with open(self._path("files", f"{sha256}.{ext}"), "rb") as f:
                data = f.read(template.MAX_BYTES + 1)
        except OSError:
            return None
        return data if hashlib.sha256(data).hexdigest() == sha256 else None

    def put(self, sha256, ext, data):
        with self._lock:
            self._write(self._path("files", f"{sha256}.{ext}"), data)
            self.prune()

    def size(self):
        total = 0
        for root, _dirs, files in os.walk(self.folder):
            for f in files:
                try:
                    total += os.path.getsize(os.path.join(root, f))
                except OSError:
                    pass
        return total

    def prune(self):
        """The oldest kept files removed until the whole cache fits limit."""
        folder = self._path("files")
        try:
            files = sorted((os.path.getmtime(p), os.path.getsize(p), p)
                           for p in (os.path.join(folder, f) for f in os.listdir(folder)))
        except OSError:
            return
        total = self.size()
        for _t, size, p in files:
            if total <= self.limit:
                break
            try:
                os.remove(p)
                total -= size
            except OSError:
                pass


# --- the work: each a plain function, run on a worker thread by GalleryClient -------------------------------------
def load_index(cache, base=None, timeout=TIMEOUT):
    """(entries, offline): the index from the network (downloaded only if it changed since the cached copy), or,
    offline, the cached one. GalleryError when there's neither."""
    raw, meta = cache.index()
    headers = {}
    if raw is not None:
        if meta.get("etag"):
            headers["If-None-Match"] = meta["etag"]
        if meta.get("last_modified"):
            headers["If-Modified-Since"] = meta["last_modified"]
    try:
        status, body, got = fetch(file_url(INDEX, base), MAX_INDEX_BYTES, timeout, headers)
    except GalleryError:
        if raw is not None:
            try:
                return parse_index(raw), True
            except GalleryError:
                pass
        raise
    if status == 304 and raw is not None:   # unchanged since last time: the kept copy, which is up to date
        return parse_index(raw), False
    entries = parse_index(body)   # GalleryError if it isn't an index: the old copy stays
    cache.keep_index(body, got)
    return entries, False


def verified(data, size, sha256):
    """data, if it's exactly size bytes with that SHA-256; else GalleryError."""
    if len(data) != size:
        raise GalleryError(TOO_BIG if len(data) > size else TAMPERED)
    if hashlib.sha256(data).hexdigest() != sha256:
        raise GalleryError(TAMPERED)
    return data


def load_preview_bytes(entry, cache, base=None, timeout=TIMEOUT):
    data = cache.get(entry.preview_sha256, "png")
    if data is None:
        _s, body, _h = fetch(file_url(entry.preview, base), entry.preview_size, timeout)
        data = verified(body, entry.preview_size, entry.preview_sha256)
        cache.put(entry.preview_sha256, "png", data)
    return data


def decode_preview(data, most=MAX_PREVIEW_SIDE):
    """A preview's QImage, or None: only a PNG, and only if its header says it's at most most px a side (so a
    picture can't make Inkline allocate more than a few MB, whatever the bytes say)."""
    from PySide6.QtCore import QBuffer, QByteArray, QIODevice
    from PySide6.QtGui import QImageReader
    if len(data) > MAX_PREVIEW_BYTES or not data.startswith(b"\x89PNG\r\n\x1a\n"):
        return None
    buf = QBuffer()
    buf.setData(QByteArray(data))
    buf.open(QIODevice.OpenModeFlag.ReadOnly)
    reader = QImageReader(buf, b"png")
    reader.setDecideFormatFromContent(False)
    size = reader.size()
    if not size.isValid() or not (0 < size.width() <= most and 0 < size.height() <= most):
        return None
    img = reader.read()
    return None if img.isNull() else img


def load_template(entry, cache, base=None, timeout=TIMEOUT):
    """The chosen template: downloaded (or kept), exactly the size and SHA-256 the index says, then read as strictly
    as File → Import template reads a file. Raises GalleryError or template.TemplateError."""
    data = cache.get(entry.sha256, template.EXT)
    if data is None:
        _s, body, _h = fetch(file_url(entry.file, base), entry.size, timeout)
        data = verified(body, entry.size, entry.sha256)
    t = template.loads(data, entry.name)
    cache.put(entry.sha256, template.EXT, data)
    return t


# --- for the window: the work on worker threads, the results as signals ------------------------------------------
class GalleryClient(QObject):
    """Fetches the index, the previews and a chosen template on worker threads; the dialog connects to its signals
    (each message already in the language in use). cancel() (the dialog closed) drops whatever comes back after."""
    listed = Signal(object, bool)       # [Entry], whether it's the cached copy (offline)
    list_failed = Signal(str)           # why
    preview = Signal(str, object)       # entry id, QImage
    template = Signal(str, object)      # entry id, template.Template
    template_failed = Signal(str, str)  # entry id, why

    def __init__(self, parent=None, cache=None, base=None):
        super().__init__(parent)
        self.cache, self.base = cache or Cache(), base
        self._cancelled = threading.Event()

    def cancel(self):
        self._cancelled.set()

    def _emit(self, signal, *args):
        if not self._cancelled.is_set():
            try:
                signal.emit(*args)
            except RuntimeError:   # the dialog (and this object) went away meanwhile
                pass

    def _run(self, work):
        workers.thread(work)   # (its target let go on the UI thread: it holds this client, a QObject)

    def list(self):
        def work():
            try:
                entries, cached = load_index(self.cache, self.base)
            except GalleryError as e:
                self._emit(self.list_failed, tr(str(e)))
                return
            except Exception:   # anything else odd about what came back: never a crash
                self._emit(self.list_failed, tr(BAD_LIST))
                return
            self._emit(self.listed, entries, cached)
        self._run(work)

    def previews(self, entries):
        """Each entry's preview, one after another (a slow connection fills the cards in order)."""
        def work():
            for e in entries:
                if self._cancelled.is_set():
                    return
                try:
                    img = decode_preview(load_preview_bytes(e, self.cache, self.base))
                except Exception:
                    img = None
                if img is not None:
                    self._emit(self.preview, e.id, img)
        self._run(work)

    def download(self, entry):
        def work():
            try:
                t = load_template(entry, self.cache, self.base)
            except GalleryError as e:
                self._emit(self.template_failed, entry.id, tr(str(e)))
                return
            except template.TemplateError as e:
                self._emit(self.template_failed, entry.id,
                           tr("Couldn't import {name}: it {why}.").format(name=entry.name, why=e.text()))
                return
            except Exception:
                self._emit(self.template_failed, entry.id, tr(BAD_LIST))
                return
            self._emit(self.template, entry.id, t)
        self._run(work)
