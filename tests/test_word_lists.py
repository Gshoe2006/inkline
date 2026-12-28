"""My word lists: named lists of words (each with a clue if it has one), saved in the settings folder, put into any
pattern that takes words from its Word lists menu, managed in Edit → My word lists…, and shared as .inklinewords
files, which are read as untrusted input."""

import json
import os

import pytest
from PySide6.QtWidgets import QFileDialog, QInputDialog

from inkapp import config, wordlists
from inkapp.wordlists import WordList, WordListError

WORDS = [("because", ""), ("cat", "Says miaow"), ("ice cream", "Cold and sweet")]


# --- the lists themselves --------------------------------------------------------------------------------------
def test_the_store_round_trips_and_leaves_out_what_is_out_of_place():
    lists = {"Week 3": WORDS, "Plain": [("sun", ""), ("hat", "")]}
    data = wordlists.store_json(lists)
    assert data["version"] == 1 and data["lists"]["Week 3"][0] == {"word": "because"}
    assert data["lists"]["Week 3"][1] == {"word": "cat", "clue": "Says miaow"}
    assert wordlists.read_store(json.loads(json.dumps(data))) == lists
    hostile = {"lists": {"ok": ["dog", {"word": "owl", "clue": 7}, {"nope": 1}, 3, None],
                         "": ["x"], "empty": [], "notalist": "cat, dog", 5: ["five"],
                         "‮evil\x00name" + "x" * 99: [{"word": "a\x07b\n c;d:e,f", "clue": "x;y‮"}]}}
    out = wordlists.read_store(hostile)
    assert out["ok"] == [("dog", ""), ("owl", "")]
    name = next(n for n in out if n.startswith("evil"))
    assert len(name) <= wordlists.MAX_NAME and "\x00" not in name and "‮" not in name
    assert out[name] == [("a b c d e f", "x,y")]   # control characters and separators gone, the clue's ; too
    assert set(out) == {"ok", name}
    assert wordlists.read_store([]) == {} and wordlists.read_store({"lists": "x"}) == {}


def test_limits_are_kept():
    many = [(f"w{i}", "c" * 500) for i in range(500)] + [("W1", "")]
    words = wordlists.clean_words(many)
    assert len(words) == wordlists.MAX_WORDS and all(len(c) == wordlists.MAX_CLUE for _w, c in words)
    assert wordlists.clean_words([("Cat", ""), ("cat", "again"), ("", "x"), ("   ", "")]) == [("Cat", "")]
    lists = wordlists.read_store({"lists": {f"L{i}": ["x"] for i in range(400)}})
    assert len(lists) == wordlists.MAX_LISTS


def test_a_word_list_file_round_trips(tmp_path):
    path = str(tmp_path / "Week 3.inklinewords")
    wordlists.save(path, WordList("Week 3", WORDS), "7.0.0")
    data = json.load(open(path, encoding="utf-8"))
    assert data["app"] == "Inkline" and data["kind"] == "words" and data["format"] == 1 and data["version"] == "7.0.0"
    wl = wordlists.load(path)
    assert (wl.name, wl.words, wl.has_clues) == ("Week 3", WORDS, True)
    assert not os.path.exists(path + ".tmp")


@pytest.mark.parametrize("content, why", [
    (b"not json", "isn't an Inkline word list, or it's damaged"),
    (b"\xff\xfe\x00", "isn't an Inkline word list, or it's damaged"),
    (b"[" * 100000, "isn't an Inkline word list, or it's damaged"),
    (b'{"app": "Inkline", "kind": "words", "format": 1, "words": [NaN]}', "isn't an Inkline word list, or it's damaged"),
    (b'{"app": "Other", "kind": "words", "format": 1, "words": ["a"]}', "isn't an Inkline word list"),
    (b'{"app": "Inkline", "kind": "template", "format": 1, "settings": {}}', "isn't an Inkline word list"),
    (b'{"app": "Inkline", "format": 1, "settings": {}}', "isn't an Inkline word list"),   # a project
    (b'{"app": "Inkline", "kind": "words", "format": 9, "words": ["a"]}', "was made by a newer Inkline"),
    (b'{"app": "Inkline", "kind": "words", "format": true, "words": ["a"]}', "isn't an Inkline word list, or it's damaged"),
    (b'{"app": "Inkline", "kind": "words", "format": 1, "words": "cat, dog"}', "isn't an Inkline word list, or it's damaged"),
    (b'{"app": "Inkline", "kind": "words", "format": 1, "name": 5, "words": ["a"]}', "isn't an Inkline word list, or it's damaged"),
    (b'{"app": "Inkline", "kind": "words", "format": 1, "words": [";", {"word": ""}]}', "has no words in it"),
    (b" " * (wordlists.MAX_BYTES + 1), "is too big to be a word list"),
])
def test_a_hostile_file_is_refused_with_a_reason(tmp_path, content, why):
    path = tmp_path / "x.inklinewords"
    path.write_bytes(content)
    with pytest.raises(WordListError) as e:
        wordlists.load(str(path))
    assert e.value.text().startswith(why)


def test_a_file_without_a_name_takes_the_files():
    wl = wordlists.loads(b'{"app": "Inkline", "kind": "words", "format": 1, "words": ["dog"]}', "Spelling")
    assert (wl.name, wl.words) == ("Spelling", [("dog", "")])


def test_nothing_is_ever_sent_anywhere():
    for module in ("wordlists.py", "wordlists_dialog.py"):
        src = open(os.path.join(os.path.dirname(wordlists.__file__), module), encoding="utf-8").read()
        assert not any(w in src for w in ("urllib", "socket", "http", "QNetwork", "requests"))


# --- between a list and each field -------------------------------------------------------------------------------
def test_each_field_gets_the_words_as_its_pattern_reads_them():
    assert wordlists.text_for(WORDS, "ws_words") == ("because, cat, ice cream", 0)
    assert wordlists.text_for(WORDS, "cross_words") == ("because; cat: Says miaow; ice cream: Cold and sweet", 0)
    assert wordlists.text_for(WORDS, "blanks_text") == ("because; cat; ice cream", 0)
    assert wordlists.text_for(WORDS, "ws_words", 12) == ("because, cat", 1)   # whole words only, to fit
    assert set(wordlists.FIELDS) == {"ws_words", "pack_words", "bingo_words", "trace_text", "blanks_text", "cross_words",
                                     "vocab_words", "memory_words"}
    assert wordlists.text_for(WORDS, "vocab_words") == wordlists.text_for(WORDS, "cross_words")


def test_a_fields_words_become_a_list():
    assert wordlists.words_from_text("mum dad, grandma;pizza", "ws_words") == [("mum", ""), ("dad", ""), ("grandma", ""),
                                                                             ("pizza", "")]
    assert wordlists.words_from_text("ice cream, red car", "trace_text") == [("ice cream", ""), ("red car", "")]
    assert wordlists.words_from_text("cat: Says miaow; sun\n owl : Hoots", "cross_words") == \
        [("cat", "Says miaow"), ("sun", ""), ("owl", "Hoots")]
    # the manager's box: one on each line, a line of commas being several words, a clue after a colon
    assert wordlists.words_from_text("because\ncat, dog\nowl: Hoots, at night") == \
        [("because", ""), ("cat", ""), ("dog", ""), ("owl", "Hoots, at night")]


def test_a_list_typed_with_full_width_or_arabic_separators():
    assert wordlists.words_from_text("猫：喵喵叫；狗：汪汪叫") == [("猫", "喵喵叫"), ("狗", "汪汪叫")]
    assert wordlists.words_from_text("猫：喵喵叫；狗：汪汪叫", "cross_words") == [("猫", "喵喵叫"), ("狗", "汪汪叫")]
    # a comma (of any width) or a later colon in a clue stays in it; a line of commas without a colon is several words
    assert wordlists.words_from_text("小明，小红、小华\n猫：喵喵叫，爱抓老鼠：真的") == \
        [("小明", ""), ("小红", ""), ("小华", ""), ("猫", "喵喵叫，爱抓老鼠：真的")]
    assert wordlists.words_from_text("小明，小红、小华；小丽", "ws_words") == [("小明", ""), ("小红", ""), ("小华", ""),
                                                                      ("小丽", "")]
    assert wordlists.words_from_text("قطة، كلب؛ شمس", "trace_text") == [("قطة", ""), ("كلب", ""), ("شمس", "")]
    assert wordlists.words_from_text("قطة: حيوان، أليف؛ شمس: نجم", "vocab_words") == [("قطة", "حيوان، أليف"),
                                                                                     ("شمس", "نجم")]
    # a word or clue kept in a list has no separator of any width a field would split it at
    assert wordlists.clean_word("猫，狗：鸟") == "猫 狗 鸟" and wordlists.clean_clue("喵；叫؛x;y") == "喵，叫،x,y"


# --- in the window -----------------------------------------------------------------------------------------------
@pytest.fixture
def win(tmp_path, monkeypatch):
    monkeypatch.setenv("INKLINE_CONFIG_DIR", str(tmp_path))
    from inkapp.window import Window
    w = Window("7.0.0", remember=False)
    w.show()
    w.set_word_lists({"Week 3": WORDS})
    yield w
    w.close()
    w.deleteLater()


def _pattern(win, **kw):
    win.state.update(**kw)
    win.sidebar.load()


# (settings to show the field, the field's setting, what its own pattern reads from it)
def _reads(key, s):
    from inkengine.patterns import blanks, crossword, memory, trace
    from inkengine import pack
    return {"ws_words": lambda: s.ws_words.split(", "),
            "pack_words": lambda: pack.spelling_list(s.pack_words),
            "bingo_words": lambda: [w.strip() for w in s.bingo_words.split(",")],
            "trace_text": lambda: trace.words_from(s.trace_text),
            "blanks_text": lambda: blanks.parse(s.blanks_text),
            "cross_words": lambda: crossword.parse_entries(s.cross_words),
            "memory_words": lambda: memory.own_pairs(s.memory_words)}[key]()


@pytest.mark.parametrize("key, shown", [
    ("ws_words", {"gen": "words", "ws_theme": "custom"}),
    ("ws_words", {"gen": "spelltest", "ws_theme": "custom"}),
    ("pack_words", {"gen": "maze", "booklet": True, "pack_theme": "spelling"}),
    ("bingo_words", {"gen": "bingo", "bingo_kind": "words", "bingo_theme": "custom"}),
    ("trace_text", {"gen": "trace", "trace_source": "words"}),
    ("blanks_text", {"gen": "blanks", "blanks_source": "custom"}),
    ("cross_words", {"gen": "crossword", "cross_theme": "custom"}),
    ("memory_words", {"gen": "memory", "memory_kind": "custom"}),
])
def test_a_saved_list_goes_into_each_pattern_that_takes_words(win, key, shown):
    _pattern(win, **shown)
    sb = win.sidebar
    button = sb.word_list_buttons[key]
    assert button.text().startswith("Word lists") and button.menu() is not None
    menu = button.menu()
    sb._fill_word_lists_menu(menu, key)
    assert [a.text() for a in menu.actions() if a.text()] == ["Week 3", "Save these words as a list…", "My word lists…"]
    next(a for a in menu.actions() if a.text() == "Week 3").trigger()
    s = win.state.settings
    text = getattr(s, key)
    assert text and "because" in text and "ice cream" in text
    read = _reads(key, s)
    if key == "cross_words":
        assert read == [("BECAUSE", "?"), ("CAT", "Says miaow"), ("ICECREAM", "Cold and sweet")]
    elif key == "memory_words":
        assert read == [("because", "because"), ("cat", "Says miaow"), ("ice cream", "Cold and sweet")]
    elif key == "blanks_text":
        sentences, plain = read
        assert "because" in " ".join(sentences + plain)
    else:
        assert "because" in read
    assert win.history.canUndo()   # an undo step, as typing is


def test_a_list_too_long_for_a_field_puts_in_what_fits_and_says_so(win):
    _pattern(win, gen="words", ws_theme="custom")
    win.set_word_lists({"Long": [(f"word{i:03d}", "") for i in range(150)]})
    win.insert_word_list("ws_words", "Long")
    text = win.state.settings.ws_words
    assert len(text) <= win.sidebar.ws_words.maxLength() and text.split(", ")[-1].startswith("word")
    assert win.sidebar.status.text().endswith("words didn't fit in the field.")


def test_the_words_typed_are_saved_as_a_list(win, monkeypatch):
    _pattern(win, gen="crossword", cross_theme="custom")
    sb = win.sidebar
    sb.cross_words.setText("owl: Hoots; bat: Flies at night")
    monkeypatch.setattr(QInputDialog, "getText", lambda *a, **k: ("  Night   animals ", True))
    sb.word_list_save.emit("cross_words")
    assert win.word_lists["Night animals"] == [("owl", "Hoots"), ("bat", "Flies at night")]
    assert config.read("word-lists.json")["lists"]["Night animals"][1] == {"word": "bat", "clue": "Flies at night"}
    sb.cross_words.setText("")
    assert win.save_word_list("cross_words") is False   # nothing typed: nothing asked


def test_the_lists_are_read_again_at_start(win, tmp_path):
    from inkapp.window import Window
    w2 = Window("7.0.0", remember=False)
    assert w2.word_lists == {"Week 3": WORDS} and w2.sidebar.word_lists == {"Week 3": WORDS}
    w2.close()


def test_the_manager_renames_edits_deletes_and_makes_new_lists(win):
    from inkapp.wordlists_dialog import WordListsDialog
    d = WordListsDialog(win, "Week 3")
    assert d.name.text() == "Week 3" and d.words.toPlainText() == "because\ncat: Says miaow\nice cream: Cold and sweet"
    assert d.count.text() == "3 words, 2 with a clue."
    d.words.setPlainText("because\nfriend")
    d.flush()
    assert win.word_lists["Week 3"] == [("because", ""), ("friend", "")]
    d.name.setText("Week 4")
    d.name.editingFinished.emit()
    assert list(win.word_lists) == ["Week 4"]
    made = d.new_list()
    assert made == "New list" and set(win.word_lists) == {"Week 4", "New list"}
    d.name.setText("Week 4")   # already a list's name: kept as it was
    d.name.editingFinished.emit()
    assert d.name.text() == "New list" and set(win.word_lists) == {"Week 4", "New list"}
    d.delete_list()
    assert set(win.word_lists) == {"Week 4"} and d.name.text() == "Week 4"
    d.delete_list()
    assert win.word_lists == {} and not d.name.isEnabled() and d.empty.isVisibleTo(d)
    assert config.read("word-lists.json") == {"version": 1, "lists": {}}
    d.close()


def test_with_no_lists_the_note_sits_at_the_top_of_its_column(win):
    """The empty state is at the top, as the other empty states are, not floating halfway down the column."""
    from helpers import settle_layouts
    from inkapp.wordlists_dialog import WordListsDialog
    for name in list(win.word_lists):
        win.word_lists.pop(name)
    d = WordListsDialog(win)
    d.resize(720, 560)
    d.show()
    settle_layouts()
    assert d.empty.isVisible() and not d.lists.isVisible()
    top = d.empty.mapTo(d, d.empty.rect().topLeft()).y()
    name_top = d.name.mapTo(d, d.name.rect().topLeft()).y()
    assert top <= name_top, (top, name_top)          # level with the right column's first row, not below it
    gap = d.new_btn.mapTo(d, d.new_btn.rect().topLeft()).y() - (top + d.empty.height())
    assert gap > 100                                  # the room is under the note, above the buttons
    d.close()


def test_export_then_import_shares_a_list(win, tmp_path, monkeypatch):
    path = str(tmp_path / "shared.inklinewords")
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *a, **k: (str(tmp_path / "shared"), ""), raising=False)
    assert win.export_word_list("Week 3")
    assert wordlists.load(path).words == WORDS
    monkeypatch.setattr(QFileDialog, "getOpenFileName", lambda *a, **k: (path, ""), raising=False)
    assert win.import_word_list() == "Week 3 (2)"   # the name taken: a new one beside it
    assert win.word_lists["Week 3 (2)"] == WORDS
    # opened from the file manager or dropped on the window: into My word lists too
    assert win.open_file(path) == "Week 3 (3)"
    bad = tmp_path / "bad.inklinewords"
    bad.write_text("{}", encoding="utf-8")
    assert win.import_word_list(str(bad)) is None
    assert win.sidebar.status.text() == "Couldn't import bad.inklinewords: it isn't an Inkline word list."


def test_the_edit_menu_opens_my_word_lists(win, monkeypatch):
    from PySide6.QtWidgets import QDialog
    seen = []
    monkeypatch.setattr(QDialog, "exec", lambda d: seen.append(d.windowTitle()) or 0)
    edit = next(a.menu() for a in win.menuBar().actions() if a.text() == "&Edit")
    next(a for a in edit.actions() if a.text() == "My &word lists…").trigger()
    assert seen == ["My word lists"]
