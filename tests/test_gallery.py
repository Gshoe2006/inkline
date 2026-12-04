"""The shared template gallery: packaging/gallery.py's checks and index, inkapp/gallery.py's reading of what comes over
the network (as untrusted), and File → Starter templates… → Gallery (online) against a local HTTP server."""

import hashlib
import http.server
import importlib.util
import json
import os
import shutil
import threading

import pytest
from PySide6.QtCore import QBuffer, QIODevice
from PySide6.QtGui import QColor, QImage

from inkapp import gallery, template
from inkengine import i18n
from helpers import settle, wait_until

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GALLERY = os.path.join(ROOT, "gallery")


def _script():
    spec = importlib.util.spec_from_file_location("gallery_script", os.path.join(ROOT, "packaging", "gallery.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


@pytest.fixture(scope="module")
def script():
    return _script()


def _png(w=74, h=96):
    img = QImage(w, h, QImage.Format.Format_RGB32)
    img.fill(QColor("white"))
    buf = QBuffer()
    buf.open(QIODevice.OpenModeFlag.WriteOnly)
    img.save(buf, "PNG")
    return bytes(buf.data())


def _sha(data):
    return hashlib.sha256(data).hexdigest()


# --- the gallery in the repository --------------------------------------------------------------------------------
def test_the_gallery_is_checked_and_its_index_up_to_date(script):
    assert script.stale() == []   # python3 packaging/gallery.py build writes it again
    data = json.load(open(os.path.join(GALLERY, "index.json"), encoding="utf-8"))
    ids = [e["id"] for e in data["templates"]]
    from inkapp import starters
    assert ids[:len(starters.ORDER)] == starters.ORDER   # the ten starters first, then the shared ones
    assert {"halloween-booklet", "times-tables-week", "semaine-orthographe"} <= set(ids)
    entries = gallery.parse_index(open(os.path.join(GALLERY, "index.json"), "rb").read())
    assert [e.id for e in entries] == ids   # Inkline takes every entry
    for e in data["templates"]:
        raw = open(os.path.join(GALLERY, e["file"]), "rb").read()
        assert (len(raw), _sha(raw)) == (e["size"], e["sha256"])
        png = open(os.path.join(GALLERY, e["preview"]), "rb").read()
        assert (len(png), _sha(png)) == (e["preview_size"], e["preview_sha256"])
        assert gallery.decode_preview(png) is not None
        template.loads(raw)
    french = next(e for e in data["templates"] if e["id"] == "semaine-orthographe")
    assert french["languages"] == ["fr"]


def test_the_index_has_only_the_fields_inkline_reads(script):
    data = json.load(open(os.path.join(GALLERY, "index.json"), encoding="utf-8"))
    assert set(data) == {"app", "kind", "format", "templates"} and data["format"] == gallery.FORMAT
    for e in data["templates"]:
        assert set(e) == {"id", "name", "description", "author", "languages", "age", "tags", "what", "pages", "file",
                          "sha256", "size", "preview", "preview_sha256", "preview_size"}
        assert gallery.check_entry(e)["file"] == f"templates/{e['id']}.inklinetemplate"


def _gallery_copy(tmp_path, ids=("spelling-week", "semaine-orthographe")):
    folder = tmp_path / "gallery"
    (folder / "templates").mkdir(parents=True)
    for i in ids:
        for ext in (template.EXT, "json"):
            shutil.copy(os.path.join(GALLERY, "templates", f"{i}.{ext}"), folder / "templates" / f"{i}.{ext}")
    return folder


def test_build_draws_previews_and_writes_an_index(tmp_path, script):
    folder = _gallery_copy(tmp_path)
    data = script.build(str(folder))
    assert [e["id"] for e in data["templates"]] == ["spelling-week", "semaine-orthographe"]
    assert script.stale(str(folder)) == []
    img = QImage(str(folder / "previews" / "spelling-week.png"))
    assert img.height() == script.PREVIEW_HEIGHT and img.width() < img.height()   # Letter, portrait
    # a template changed since: the index is stale until it's built again
    p = folder / "templates" / "semaine-orthographe.inklinetemplate"
    d = json.loads(p.read_text(encoding="utf-8"))
    d["description"] = "Autre chose"
    p.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
    assert any("index.json" in r for r in script.stale(str(folder)))
    out = tmp_path / "site"
    with pytest.raises(script.Refused):
        script.publish(str(out), str(folder))
    script.build(str(folder))
    script.publish(str(out), str(folder))
    assert (out / "index.json").exists() and (out / "templates" / "spelling-week.inklinetemplate").exists()
    assert (out / "previews" / "semaine-orthographe.png").exists() and "Autre chose" in (out / "index.html").read_text()


def _raw(settings_extra=None, **top):
    d = json.load(open(os.path.join(GALLERY, "templates", "spelling-week.inklinetemplate"), encoding="utf-8"))
    d["settings"].update(settings_extra or {})
    d.update(top)
    return json.dumps(d, ensure_ascii=False).encode("utf-8")


@pytest.mark.parametrize("raw, why", [
    (_raw(name="Contact me at jo.smith@example.com"), "personal data (an email address)"),
    (_raw(description="See www.example.com for more"), "personal data (a web address)"),
    (_raw(description="Ring 07700 900123"), "personal data (a phone number)"),
    (_raw(description="Follow @teacherjo"), "personal data (an @handle)"),
    (_raw({"name_text": "Ava"}), "name_text"),
    (_raw({"maze_word": "Ben"}), "maze_word"),
    (_raw({"paper": "a4"}), "paper"),
    (_raw({"photos": ["/home/me/kid.jpg"]}), "settings this Inkline doesn't know"),
    (_raw(class_set=["Ava", "Ben"]), "fields a template doesn't"),
    (_raw({"complexity": 99}), "can't use"),
    (b"{not json", "damaged"),
    (b"x" * (template.MAX_BYTES + 1), "too big"),
])
def test_templates_with_personal_data_or_anything_odd_are_refused(script, raw, why):
    with pytest.raises(script.Refused) as e:
        script.check_template(raw, "a-template")
    assert why in str(e.value)


def test_a_page_with_a_typed_name_is_refused(script):
    d = json.loads(_raw())
    d["settings"]["page_list"][0]["name_text"] = "Ava"
    with pytest.raises(script.Refused, match="name_text"):
        script.check_template(json.dumps(d).encode(), "a-template")


def test_a_good_template_passes(script):
    t = script.check_template(_raw(), "spelling-week")
    assert t.name == "Spelling week" and t.what == "booklet"
    assert script.personal_data("Times tables 2, 5, 10 and 3, 4") == ""
    assert script.personal_data("Year 2, 2026-2027") == ""


@pytest.mark.parametrize("meta, why", [
    ({"languages": ["fr"], "age": "7-9", "email": "a@b.c"}, "fields the gallery doesn't take"),
    ({"languages": ["fr"], "age": "7-9", "author": "jo@example.com"}, "personal data"),
    ({"languages": ["fr"], "age": "7-9", "author": "x" * 41}, "display name"),
    ({"languages": ["xx"], "age": "7-9"}, "languages"),
    ({"languages": [], "age": "7-9"}, "languages"),
    ({"languages": ["fr"], "age": "12"}, "age"),
    ({"languages": ["fr"], "age": "7-9", "tags": ["UPPER"]}, "tags"),
    ({"languages": ["fr"], "age": "7-9", "tags": ["t"] * 9}, "tags"),
])
def test_bad_metadata_is_refused(script, meta, why):
    with pytest.raises(script.Refused, match=why):
        script.check_meta(meta, "an-id")


def test_add_takes_in_a_shared_template(tmp_path, script):
    folder = _gallery_copy(tmp_path, ids=("spelling-week",))
    src = tmp_path / "mine.inklinetemplate"
    src.write_bytes(_raw(name="Our week", description="Words for Year 2"))
    script.add(str(src), "our-week", "7-9", ["en"], ["spelling"], "Ms Jo", str(folder))
    data = json.loads((folder / "index.json").read_text(encoding="utf-8"))
    e = next(e for e in data["templates"] if e["id"] == "our-week")
    assert (e["author"], e["languages"], e["tags"], e["name"]) == ("Ms Jo", ["en"], ["spelling"], "Our week")
    with pytest.raises(script.Refused, match="already"):
        script.add(str(src), "our-week", "7-9", ["en"], folder=str(folder))
    src.write_bytes(_raw(description="mail me: a@b.org"))
    with pytest.raises(script.Refused, match="personal data"):
        script.add(str(src), "another", "7-9", ["en"], folder=str(folder))
    assert not (folder / "templates" / "another.inklinetemplate").exists()


# --- reading the index: untrusted ---------------------------------------------------------------------------------
def _entry(**kw):
    png = _png()
    raw = _raw()
    e = {"id": "one", "name": "One", "description": "A template", "author": "", "languages": ["en"], "age": "7-9",
         "tags": ["maths"], "what": "booklet", "pages": 5, "file": "templates/one.inklinetemplate",
         "sha256": _sha(raw), "size": len(raw), "preview": "previews/one.png", "preview_sha256": _sha(png),
         "preview_size": len(png)}
    e.update(kw)
    return e


def _index(*entries, **top):
    return json.dumps({"app": "Inkline", "kind": "gallery", "format": 1, "templates": list(entries), **top}).encode()


@pytest.mark.parametrize("bad", [
    {"id": "../etc"}, {"id": "UP"}, {"file": "https://evil.example/x.inklinetemplate"}, {"file": "templates/two.inklinetemplate"},
    {"preview": "previews/../../x.png"}, {"languages": ["xx"]}, {"languages": "en"}, {"age": "old"},
    {"sha256": "abc"}, {"size": template.MAX_BYTES + 1}, {"size": True}, {"preview_size": gallery.MAX_PREVIEW_BYTES + 1},
    {"name": ""}, {"name": 5}, {"tags": ["x" * 25]}, {"what": "virus"}, {"pages": 0},
])
def test_a_bad_entry_is_left_out_and_the_rest_shown(bad):
    entries = gallery.parse_index(_index(_entry(**bad), _entry(id="two", file="templates/two.inklinetemplate",
                                                               preview="previews/two.png")))
    assert [e.id for e in entries] == ["two"]


def test_names_from_the_network_are_cleaned():
    e = gallery.parse_index(_index(_entry(name="Bad‮\nname", description="x\x00y")))[0]
    assert e.name == "Bad name" and e.description == "x y"


@pytest.mark.parametrize("raw", [
    b"[" * 50 + b"]" * 50, b'{"app": "Inkline", "kind": "gallery", "format": 1, "templates": [[[[[[[[[]]]]]]]]]}',
    b"\xff\xfe", b"null", b'{"app": "Inkline", "kind": "gallery", "format": 2, "templates": []}',
    b'{"app": "Inkline", "kind": "gallery", "format": 1, "templates": NaN}', b"[" * 100000,
    b" " * (gallery.MAX_INDEX_BYTES + 1),
])
def test_a_bad_index_is_refused_without_a_crash(raw):
    with pytest.raises(gallery.GalleryError):
        gallery.parse_index(raw)


def test_depth_ignores_brackets_in_strings():
    assert gallery.depth('{"a": "[[[{{{", "b": [1, {"c": "\\"]]"}]}') == 3


def test_only_https_or_this_computer():
    assert gallery.check_url("https://gshoe2006.github.io/inkline/gallery/index.json")
    assert gallery.check_url("http://127.0.0.1:8000/gallery/index.json")
    for bad in ("http://example.com/x", "ftp://example.com/x", "file:///etc/passwd", "https://user:pw@example.com/x"):
        with pytest.raises(gallery.GalleryError):
            gallery.check_url(bad)
    assert gallery.BASE == "https://gshoe2006.github.io/inkline/gallery/" and gallery.USER_AGENT == "Inkline-gallery"


def test_previews_are_decoded_only_when_small_pngs():
    assert gallery.decode_preview(_png()) is not None
    assert gallery.decode_preview(_png(900, 100)) is None   # bigger than any preview: not decoded
    assert gallery.decode_preview(b"GIF89a....") is None
    assert gallery.decode_preview(b"\x89PNG\r\n\x1a\n" + b"\x00" * 100) is None   # damaged
    # a PNG whose header claims a huge picture: refused from the header, before anything is allocated
    huge = bytearray(_png())
    huge[16:24] = (60000).to_bytes(4, "big") + (60000).to_bytes(4, "big")
    assert gallery.decode_preview(bytes(huge)) is None


def test_matches_search_language_and_age():
    e = gallery.Entry(gallery.check_entry(_entry(name="Halloween puzzles", tags=["autumn"], languages=["en", "fr"],
                                                 age="7-9", author="Ms Jo")))
    assert gallery.matches(e, "hallo") and gallery.matches(e, "AUTUMN") and gallery.matches(e, "jo")
    assert gallery.matches(e, "puzzles halloween") and not gallery.matches(e, "sudoku")
    assert gallery.matches(e, "", "fr") and not gallery.matches(e, "", "de")
    assert gallery.matches(e, "", "", "7-9") and not gallery.matches(e, "", "", "4-6")
    anyage = gallery.Entry(gallery.check_entry(_entry(age="any")))
    assert gallery.matches(anyage, "", "", "4-6")


def test_the_cache_keeps_files_by_sha_and_stays_under_its_limit(tmp_path):
    c = gallery.Cache(str(tmp_path / "c"), limit=10_000)
    for n in range(10):
        data = bytes([n]) * 3000
        c.put(_sha(data), "png", data)
    assert c.size() <= 10_000
    last = bytes([9]) * 3000
    assert c.get(_sha(last), "png") == last
    assert c.get(_sha(bytes([0]) * 3000), "png") is None   # the oldest went
    # a kept file changed on disk isn't used
    p = tmp_path / "c" / "files" / f"{_sha(last)}.png"
    p.write_bytes(b"other")
    assert c.get(_sha(last), "png") is None


def test_cache_dir_is_the_users_cache(monkeypatch, tmp_path):
    monkeypatch.delenv("INKLINE_CACHE_DIR", raising=False)
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path))
    if os.name != "nt" and os.uname().sysname != "Darwin":
        assert gallery.cache_dir() == os.path.join(str(tmp_path), "inkline", "gallery")


# --- a local server standing in for GitHub Pages --------------------------------------------------------------------
class Server:
    """Serves a folder over HTTP on 127.0.0.1 with ETags; records each request's path and headers."""

    def __init__(self, folder):
        self.folder, self.requests, self.override = str(folder), [], {}
        outer = self

        class Handler(http.server.BaseHTTPRequestHandler):
            def log_message(self, *_a):
                pass

            def do_GET(self):
                outer.requests.append((self.path, dict(self.headers)))
                rel = self.path.split("?", 1)[0].lstrip("/")
                if rel in outer.override:
                    status, body = outer.override[rel]
                else:
                    try:
                        with open(os.path.join(outer.folder, rel), "rb") as f:
                            status, body = 200, f.read()
                    except OSError:
                        status, body = 404, b"no"
                etag = '"%s"' % _sha(body)[:16]
                if status == 200 and self.headers.get("If-None-Match") == etag:
                    self.send_response(304)
                    self.send_header("ETag", etag)
                    self.end_headers()
                    return
                self.send_response(status)
                self.send_header("Content-Length", str(len(body)))
                self.send_header("ETag", etag)
                self.end_headers()
                self.wfile.write(body)

        self.httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.base = f"http://127.0.0.1:{self.httpd.server_address[1]}/gallery/"
        threading.Thread(target=self.httpd.serve_forever, daemon=True).start()

    def paths(self):
        return [p for p, _h in self.requests]

    def stop(self):
        self.httpd.shutdown()
        self.httpd.server_close()


@pytest.fixture
def site(tmp_path, monkeypatch, script):
    """The real gallery published into a folder and served from 127.0.0.1, with Inkline pointed at it."""
    out = tmp_path / "site"
    script.publish(str(out / "gallery"))
    server = Server(out)
    monkeypatch.setattr(gallery, "BASE", server.base)
    monkeypatch.setenv("INKLINE_CACHE_DIR", str(tmp_path / "cache"))
    monkeypatch.setenv("NO_PROXY", "127.0.0.1,localhost")
    monkeypatch.setenv("no_proxy", "127.0.0.1,localhost")
    server.out = out / "gallery"
    yield server
    server.stop()


def test_load_index_asks_with_the_etag_and_works_offline_from_the_cache(site):
    cache = gallery.Cache()
    entries, cached = gallery.load_index(cache)
    assert not cached and len(entries) == 14
    path, headers = site.requests[-1]
    assert path == "/gallery/index.json" and headers["User-Agent"] == "Inkline-gallery"
    assert not any(h.lower() in ("cookie", "authorization", "referer", "from") for h in headers)
    n = len(site.requests)
    entries, offline = gallery.load_index(cache)   # unchanged: a 304, the cached copy used (and not "offline")
    assert not offline and len(entries) == 14 and site.requests[-1][1].get("If-None-Match")
    assert len(site.requests) == n + 1
    site.stop()
    entries, cached = gallery.load_index(cache)   # offline: the cached copy
    assert cached and len(entries) == 14
    with pytest.raises(gallery.GalleryError):
        gallery.load_index(gallery.Cache(cache.folder + "-empty"))


def test_a_template_must_match_its_size_and_sha(site):
    cache = gallery.Cache()
    entries, _ = gallery.load_index(cache)
    e = entries[0]
    raw = (site.out / e.file).read_bytes()
    site.override[f"gallery/{e.file}"] = (200, raw.replace(b"Spelling week", b"Spelling weak"))   # same size, other bytes
    with pytest.raises(gallery.GalleryError, match="SHA-256"):
        gallery.load_template(e, cache)
    site.override[f"gallery/{e.file}"] = (200, raw + b" " * 10)   # bigger than the list says
    with pytest.raises(gallery.GalleryError, match="bigger"):
        gallery.load_template(e, cache)
    del site.override[f"gallery/{e.file}"]
    t = gallery.load_template(e, cache)
    assert t.name == "Spelling week"
    n = len(site.requests)
    assert gallery.load_template(e, cache).name == "Spelling week" and len(site.requests) == n   # kept: not asked again


def test_an_oversized_index_is_stopped(site):
    site.override["gallery/index.json"] = (200, b" " * (gallery.MAX_INDEX_BYTES + 10))
    with pytest.raises(gallery.GalleryError, match="bigger"):
        gallery.load_index(gallery.Cache())


# --- the dialog ------------------------------------------------------------------------------------------------------
@pytest.fixture
def win(tmp_path, monkeypatch):
    monkeypatch.setenv("INKLINE_CONFIG_DIR", str(tmp_path / "config"))
    from inkapp.window import Window
    w = Window("6.6.0", remember=False)
    w.resize(1280, 820)
    w.show()
    settle(w)
    w.msgs = []
    w.status.connect(w.msgs.append)
    yield w
    w.history.setClean()


def _dialog(win):
    from inkapp.template_dialog import StartersDialog
    d = StartersDialog(win, win.state.settings, win.use_starter, host=win)
    d.resize(640, 900)
    d.show()
    return d


def _cards_shown(d):
    return [c.entry.id for c in d.gallery.cards if c.isVisibleTo(d)]


def test_nothing_is_downloaded_until_the_person_says_yes(win, site):
    d = _dialog(win)
    g = d.gallery
    assert g.state == "ask" and g.ask.isVisibleTo(d)
    texts = " ".join(w.text() for w in g.ask.findChildren(type(g.status)))
    assert "Look at templates other teachers have shared?" in texts and "Nothing is sent about you." in texts
    assert site.requests == []
    g.no.click()
    assert g.state == "off" and win.gallery_choice() is False and site.requests == []
    d.reject()
    d = _dialog(win)   # asked once: next time it's off, with the way back
    assert d.gallery.state == "off" and site.requests == []
    d.gallery.turn_on.click()
    assert win.gallery_choice() is True
    wait_until(lambda: d.gallery.state == "list")
    assert site.paths()[0] == "/gallery/index.json"


def test_the_list_previews_search_filters_and_choosing_applies_one_undo_step(win, site, monkeypatch):
    win.set_gallery_choice(True)
    d = _dialog(win)
    g = d.gallery
    wait_until(lambda: g.state == "list")
    from inkapp import starters
    assert len(g.cards) == 3 and g.filters.isVisibleTo(d)   # the starters are above already: not shown twice
    assert not {c.entry.id for c in g.cards} & set(starters.ORDER)
    wait_until(lambda: all(c.picture.pixmap() is not None and not c.picture.pixmap().isNull() for c in g.cards))
    assert all(p.startswith("/gallery/") for p in site.paths())
    assert "semaine-orthographe" not in _cards_shown(d)   # English: the French one is filtered out
    g.language.set_value("")
    assert "semaine-orthographe" in _cards_shown(d)
    d.search.setText("halloween")
    assert _cards_shown(d) == ["halloween-booklet"]
    assert not any(c.isVisibleTo(d) for c in d.cards)   # no starter matches either
    g.age.set_value("4-6")
    assert _cards_shown(d) == [] and g.empty.isVisibleTo(d)
    g.age.set_value("")
    card = g._card("halloween-booklet")
    assert "Ages 7–9" in card.details.text() and "Every language" in card.details.text()
    asked = []
    monkeypatch.setattr(win, "_confirm_template", lambda t: (asked.append(t.name), (True, False))[1])
    before = win.history.count()
    card.click()
    wait_until(lambda: not d.isVisible())
    assert asked == ["Halloween puzzle booklet"]
    s = win.state.settings
    assert s.booklet and [p["gen"] for p in s.page_list][:2] == ["words", "crossword"]
    settle(win)
    assert win.history.count() == before + 1   # one undo step
    win.history.undo()
    settle(win)
    assert not win.state.settings.page_list or win.state.settings.page_list[0].get("gen") != "words"


def test_a_tampered_template_is_refused_and_nothing_changes(win, site, monkeypatch):
    win.set_gallery_choice(True)
    d = _dialog(win)
    g = d.gallery
    wait_until(lambda: g.state == "list")
    e = g._card("times-tables-week").entry
    raw = (site.out / e.file).read_bytes()
    site.override[f"gallery/{e.file}"] = (200, raw.replace(b"Times tables week", b"Times tables weak"))
    monkeypatch.setattr(win, "_confirm_template", lambda t: pytest.fail("a tampered template was offered"))
    before = win.state.settings.to_dict()
    g._card("times-tables-week").click()
    wait_until(lambda: g._busy is None)
    assert "SHA-256" in g.status.text() and g.status.isVisibleTo(d) and d.isVisible()
    assert win.state.settings.to_dict() == before
    assert all(c.isEnabled() for c in g.cards)


def test_an_invalid_template_with_the_right_sha_is_still_refused(win, site, monkeypatch):
    bad = _raw({"complexity": 99})
    data = json.loads((site.out / "index.json").read_text(encoding="utf-8"))
    entry = next(e for e in data["templates"] if e["id"] == "halloween-booklet")
    entry.update(sha256=_sha(bad), size=len(bad))
    site.override["gallery/index.json"] = (200, json.dumps(data).encode())
    site.override["gallery/templates/halloween-booklet.inklinetemplate"] = (200, bad)
    win.set_gallery_choice(True)
    d = _dialog(win)
    g = d.gallery
    wait_until(lambda: g.state == "list")
    monkeypatch.setattr(win, "_confirm_template", lambda t: pytest.fail("an invalid template was offered"))
    g._card("halloween-booklet").click()
    wait_until(lambda: g._busy is None)
    assert "Couldn't import Halloween puzzle booklet" in g.status.text()


def test_offline_says_so_and_try_again_works(win, site, tmp_path, monkeypatch):
    site.override["gallery/index.json"] = (500, b"down")
    win.set_gallery_choice(True)
    d = _dialog(win)
    g = d.gallery
    wait_until(lambda: g.state == "failed")
    assert "Check the internet connection" in g.status.text() and g.retry.isVisibleTo(d)
    del site.override["gallery/index.json"]
    g.retry.click()
    wait_until(lambda: g.state == "list")
    assert len(g.cards) == 3 and not g.status.isVisibleTo(d)
    d.reject()
    d = _dialog(win)   # unchanged since: a 304, and nothing said about being offline
    wait_until(lambda: d.gallery.state == "list")
    last = [h for p, h in site.requests if p.endswith("/index.json")][-1]
    assert last.get("If-None-Match") and not d.gallery.status.isVisibleTo(d)
    d.reject()
    site.stop()   # offline now: the list kept from before, said to be so
    d = _dialog(win)
    wait_until(lambda: d.gallery.state == "list")
    assert "offline" in d.gallery.status.text()


def test_garbage_from_the_server_is_a_message_not_a_crash(win, site):
    site.override["gallery/index.json"] = (200, b'{"app": "Inkline", "kind": "gallery", "format": 1, "templates": ' +
                                           b"[" * 5000 + b"]" * 5000 + b"}")
    win.set_gallery_choice(True)
    d = _dialog(win)
    wait_until(lambda: d.gallery.state == "failed")
    assert "couldn't be read" in d.gallery.status.text()


def test_the_flatpak_has_the_gallery_and_asks_first(win, site, monkeypatch):
    monkeypatch.setattr(win.updates, "kind", "flatpak")
    d = _dialog(win)
    assert d.gallery.state != "unavailable" and not d.gallery.unavailable.isVisibleTo(d)
    assert site.requests == []   # nothing downloaded before the person says yes


def test_settings_turns_the_gallery_on_and_off_and_the_answer_is_kept(tmp_path, monkeypatch):
    monkeypatch.setenv("INKLINE_CONFIG_DIR", str(tmp_path / "config"))
    from inkapp import config
    from inkapp.settings import SettingsDialog
    from inkapp.window import Window
    w = Window("6.6.0", remember=True)
    assert w.gallery_choice() is None   # off by default: not asked yet
    s = SettingsDialog(w)
    assert not s.gallery.isChecked() and s.gallery.isEnabled()
    s.gallery.setChecked(True)
    assert w.gallery_choice() is True and config.read("preferences.json")["gallery"] is True
    s.gallery.setChecked(False)
    assert w.gallery_choice() is False and config.read("preferences.json")["gallery"] is False
    s.close()
    w.history.setClean()


def test_settings_says_nothing_can_be_kept_as_its_other_choices_do(win):
    from inkapp.settings import SettingsDialog
    assert not SettingsDialog(win).gallery.isEnabled()


def test_the_new_strings_are_translated():
    for code in i18n.LANGUAGES:
        if code == "en":
            continue
        cat = json.load(open(os.path.join(ROOT, "inkengine", "locale", f"{code}.json"), encoding="utf-8"))
        for text in ("Gallery (online)", "Show shared templates", gallery.OFFLINE, gallery.TAMPERED,
                     "Look at templates other teachers have shared? Inkline will download the list from GitHub. "
                     "Nothing is sent about you."):
            assert cat.get(text), (code, text)


# --- publishing, and the platforms --------------------------------------------------------------------------------
def test_the_pages_workflow_checks_and_publishes_the_gallery_beside_the_review_site():
    yaml = pytest.importorskip("yaml")
    flow = yaml.safe_load(open(os.path.join(ROOT, ".github", "workflows", "translations-site.yml"), encoding="utf-8"))
    assert {"gallery/**", "packaging/gallery.py"} <= set(flow[True]["push"]["paths"])
    runs = [s.get("run", "") for s in flow["jobs"]["build"]["steps"]]
    sheet = next(r for r in runs if "translation_sheet.py site" in r)
    publish = next(r for r in runs if "gallery.py publish" in r)
    assert publish.split()[-1] == f"{sheet.split()[-1]}/gallery"   # https://gshoe2006.github.io/inkline/gallery/
    assert runs.index(publish) > runs.index(sheet)
    assert gallery.BASE == "https://gshoe2006.github.io/inkline/gallery/"


def test_the_share_form_and_the_docs():
    form = open(os.path.join(ROOT, ".github", "ISSUE_TEMPLATE", "share-template.yml"), encoding="utf-8").read()
    doc = open(os.path.join(ROOT, "docs", "gallery.md"), encoding="utf-8").read()
    assert "Don't put your email" in form and "python3" not in form
    assert "packaging/gallery.py add" in doc and "Inkline-gallery" in doc
    readme = open(os.path.join(ROOT, "README.md"), encoding="utf-8").read()
    assert "Nothing about you or your work is sent" in readme and "docs/gallery.md" in readme


def test_the_android_app_declares_internet_and_nothing_more():
    spec = importlib.util.spec_from_file_location("android_deploy", os.path.join(ROOT, "packaging", "android", "deploy.py"))
    deploy = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(deploy)
    assert deploy.with_internet("") == "android.permission.INTERNET"
    assert deploy.with_internet("android.permission.INTERNET") == "android.permission.INTERNET"
    assert deploy.with_internet("android.permission.VIBRATE") == "android.permission.VIBRATE, android.permission.INTERNET"


def test_the_flatpak_and_the_snap_have_the_network():
    manifest = open(os.path.join(ROOT, "packaging", "flatpak", "io.github.gshoe2006.Inkline.yml"), encoding="utf-8").read()
    assert "--share=network" in manifest and gallery.available("flatpak")
    snap = open(os.path.join(ROOT, "snap", "snapcraft.yaml"), encoding="utf-8").read()
    assert "network" in snap and gallery.available("snap")


def test_words_from_the_network_are_shown_as_plain_text(win, site):
    data = json.loads((site.out / "index.json").read_text(encoding="utf-8"))
    entry = next(e for e in data["templates"] if e["id"] == "halloween-booklet")
    entry.update(name="<b>Bold</b><img src=x>", description="<a href='https://evil.example'>click</a>",
                 author="<i>me</i>")
    site.override["gallery/index.json"] = (200, json.dumps(data).encode())
    win.set_gallery_choice(True)
    d = _dialog(win)
    wait_until(lambda: d.gallery.state == "list")
    from PySide6.QtCore import Qt
    card = d.gallery._card("halloween-booklet")
    assert card.name.text() == "<b>Bold</b><img src=x>"
    for label in (card.name, card.description, card.details):
        assert label.textFormat() == Qt.TextFormat.PlainText
