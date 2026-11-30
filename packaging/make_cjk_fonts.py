#!/usr/bin/env python3
"""Subsets the Chinese and Korean fonts Inkline ships (inkengine/fonts), from Google Fonts' static instances.

    python3 packaging/make_cjk_fonts.py SOURCE_DIR          write the subsets into inkengine/fonts
    python3 packaging/make_cjk_fonts.py SOURCE_DIR --sizes  only say how big each would be

SOURCE_DIR holds the full fonts, as Google Fonts (or the @expo-google-fonts npm packages) ship them:
NotoSansSC-Regular.ttf, NotoSansSC-Bold.ttf, NotoSansKR-Regular.ttf, NotoSansKR-Bold.ttf and LXGWWenKai-Regular.ttf
(any of the names below; each is looked for anywhere under SOURCE_DIR). All are under the SIL Open Font License 1.1.

What goes in (docs/cjk-notes.md says why):

- Noto Sans SC: the 3,755 hanzi of GB 2312 level 1 (the commonest characters, which hold the 3,500 of the 常用字表
  all but a few), Chinese punctuation and full-width forms, and every hanzi Inkline's Chinese pages, window and
  guide use. A character whose outline in Noto Sans SC is exactly the one in the Noto Sans JP Inkline already ships
  (the same Source Han design: about 700 of them) is left out: Qt draws it from Noto Sans JP, which comes next in
  Chinese's list of fonts, and it looks the same.
- Noto Sans KR: the 2,350 hangul syllables of KS X 1001 (the set Korean text has used for decades: every syllable
  of everyday words), the jamo (ㄱ ㄴ ㄷ ... ㅏ ㅑ), and any other syllable Inkline's Korean uses. No hanja (Korean
  pages don't print them) and no Latin letters (Inkline's Latin fonts come first).
- LXGW WenKai (霞鹜文楷, a pen-written kai style made from Klee One): the hanzi of the Chinese handwriting sheets,
  for writing practice in 田字格, as Klee One is for Japanese. Its Reserved Font Names (LXGW, 霞鹜...) can't name a
  modified copy, so the subset is called Inkline Kai (InklineKai-Regular.ttf).

Outlines are unchanged; hinting is dropped (as for Noto Sans JP), all OpenType features are kept.
"""

import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONTS = os.path.join(ROOT, "inkengine", "fonts")
SOURCES = {"sc": ("NotoSansSC-Regular.ttf", "NotoSansSC_400Regular.ttf"),
           "sc-bold": ("NotoSansSC-Bold.ttf", "NotoSansSC_700Bold.ttf"),
           "kr": ("NotoSansKR-Regular.ttf", "NotoSansKR_400Regular.ttf"),
           "kr-bold": ("NotoSansKR-Bold.ttf", "NotoSansKR_700Bold.ttf"),
           "wenkai": ("LXGWWenKai-Regular.ttf", "lxgw-wenkai-regular.ttf")}
OUT = {"sc": "NotoSansSC-Regular.ttf", "sc-bold": "NotoSansSC-Bold.ttf", "kr": "NotoSansKR-Regular.ttf",
       "kr-bold": "NotoSansKR-Bold.ttf", "wenkai": "InklineKai-Regular.ttf"}
# LXGW WenKai reserves the name "LXGW" (and 霞鹜...): a subset is a Modified Version under the OFL, so it's renamed
RENAME = {"wenkai": "Inkline Kai"}
SAME_AS = {"sc": "NotoSansJP-Regular.ttf", "sc-bold": "NotoSansJP-Bold.ttf"}   # characters drawn from these instead

HAN = re.compile("[㐀-䶿一-鿿豈-﫿]")
HANGUL = re.compile("[가-힣ㄱ-ㆎ]")
# Chinese punctuation and the full-width forms Chinese text uses (Noto Sans SC's shapes: ，。 sit low and left)
ZH_PUNCT = ("，。、；：？！“”‘’（）《》〈〉【】〔〕「」『』—…·～　￥" + "".join(chr(c) for c in range(0xFF01, 0xFF5F))
            + "".join(chr(c) for c in range(0x3000, 0x3020)))


def gb2312_level1():
    out = []
    for hi in range(0xB0, 0xD8):
        for lo in range(0xA1, 0xFF):
            try:
                out.append(bytes([hi, lo]).decode("gb2312"))
            except UnicodeDecodeError:
                pass
    return out


def ksx1001_hangul():
    out = []
    for hi in range(0xB0, 0xC9):
        for lo in range(0xA1, 0xFF):
            try:
                out.append(bytes([hi, lo]).decode("euc_kr"))
            except UnicodeDecodeError:
                pass
    return out


def _texts(lang):
    """Everything Inkline writes in a language: its catalog, reading passages, guide pages, and the word lists and
    sentences written in the pattern files."""
    paths = [os.path.join(ROOT, "inkengine", "locale", f"{lang}.json"),
             os.path.join(ROOT, "inkengine", "reading", f"{lang}.json")]
    help_dir = os.path.join(ROOT, "inkapp", "help", lang)
    if os.path.isdir(help_dir):
        paths += [os.path.join(help_dir, f) for f in os.listdir(help_dir) if f.endswith(".md")]
    out = []
    for p in paths:
        if os.path.isfile(p):
            with open(p, encoding="utf-8") as f:
                out.append(f.read())
    # the word lists and sentences written in the language: every module-level table's entry for it
    import importlib
    import pkgutil
    sys.path.insert(0, ROOT)
    from inkengine import i18n, patterns
    names = ["inkengine.pictures", "inkengine.i18n"] + [f"inkengine.patterns.{m.name}"
                                                         for m in pkgutil.iter_modules(patterns.__path__)]
    for name in names:
        for value in vars(importlib.import_module(name)).values():
            if isinstance(value, dict) and lang in value and not isinstance(value[lang], re.Pattern):
                out.append(repr(value[lang]))
    out.append(i18n.LANGUAGES.get(lang, ""))
    return "".join(out)


def handwriting_hanzi():
    """The hanzi the Chinese handwriting sheets write (inkengine/patterns/trace.py)."""
    sys.path.insert(0, ROOT)
    from inkengine.patterns import trace
    return set(HAN.findall("".join(trace.HANZI) + "".join(trace.DEFAULT_WORDS["zh"])))


def chars_for(key):
    if key.startswith("sc"):
        text = _texts("zh")
        return set(gb2312_level1()) | set(ZH_PUNCT) | set(HAN.findall(text))
    if key.startswith("kr"):
        return set(ksx1001_hangul()) | {chr(c) for c in range(0x3131, 0x318F)} | set(HANGUL.findall(_texts("ko")))
    return handwriting_hanzi() | set("，。、")


def _find(src, names):
    for base, _dirs, files in os.walk(src):
        for n in names:
            if n in files:
                return os.path.join(base, n)
    raise SystemExit(f"none of {names} under {src}")


def _outline(font, ch):
    from fontTools.pens.recordingPen import RecordingPen
    cmap = font.getBestCmap()
    if ord(ch) not in cmap:
        return None
    pen = RecordingPen()
    font.getGlyphSet()[cmap[ord(ch)]].draw(pen)
    return pen.value, font["hmtx"][cmap[ord(ch)]][0]


def subset(src, key, out=None):
    """The subset font for key, written to out (or only measured): (characters, bytes)."""
    import io
    from fontTools import subset as fts
    from fontTools.ttLib import TTFont
    path = _find(src, SOURCES[key])
    chars = chars_for(key)
    if key in SAME_AS:   # Noto Sans JP has these exactly: leave them to it
        full, jp = TTFont(path), TTFont(os.path.join(FONTS, SAME_AS[key]))
        same = {ch for ch in chars if HAN.match(ch) and _outline(jp, ch) is not None
                and _outline(jp, ch) == _outline(full, ch)}
        chars -= same
    opts = fts.Options()
    opts.layout_features = ["*"]
    opts.name_IDs = ["*"]
    opts.notdef_outline = True
    opts.hinting = False
    opts.drop_tables += ["DSIG"]
    font = TTFont(path)
    s = fts.Subsetter(opts)
    s.populate(text="".join(sorted(chars)))
    s.subset(font)
    if key in RENAME:   # every name but the copyright, licence and designer's
        new = RENAME[key]
        for rec in font["name"].names:
            if rec.nameID in (1, 4, 16, 18, 21):
                rec.string = new
            elif rec.nameID in (3, 6, 20):
                rec.string = new.replace(" ", "") + "-Regular"
            elif rec.nameID in (17, 2, 22):
                rec.string = "Regular"
    buf = io.BytesIO()
    font.save(buf)
    if out:
        with open(out, "wb") as f:
            f.write(buf.getvalue())
    return len(chars), len(buf.getvalue())


def main(argv):
    if not argv:
        raise SystemExit(__doc__)
    src, only_sizes = argv[0], "--sizes" in argv
    total = 0
    for key, name in OUT.items():
        n, size = subset(src, key, None if only_sizes else os.path.join(FONTS, name))
        total += size
        print(f"{name}: {n} characters, {size / 1e6:.2f} MB")
    print(f"total {total / 1e6:.2f} MB")


if __name__ == "__main__":
    main(sys.argv[1:])
