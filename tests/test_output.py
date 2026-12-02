import xml.etree.ElementTree as ET

from PySide6.QtGui import QImage
from PySide6.QtPdf import QPdfDocument

from inkengine import output
from inkengine.page import PageSpec, Settings, answer_page, single_page
from inkengine.qt import ensure_app


def test_png_is_true_paper_size(tmp_path):
    ensure_app()
    s = Settings(paper="a4", dpi=150, title="Maze time", name_line=True)
    output.write_png(tmp_path / "m.png", s)
    img = QImage(str(tmp_path / "m.png"))
    assert (img.width(), img.height()) == (1241, 1754)        # 8.27 x 11.69 in at 150 dpi
    assert round(img.dotsPerMeterX() * 0.0254) == 150


def test_pdf_has_puzzle_and_answer_pages(tmp_path):
    ensure_app()
    s = Settings(maze_shape="heart", seed=5)
    puzzle = single_page(s)
    key = answer_page([PageSpec(gen="maze", seed=5, c=s.complexity, label="Maze 1")])
    output.write_pdf(tmp_path / "m.pdf", s, [puzzle, key])
    doc = QPdfDocument()
    doc.load(str(tmp_path / "m.pdf"))
    assert doc.pageCount() == 2
    size = doc.pagePointSize(0)
    assert (round(size.width()), round(size.height())) == (612, 792)   # Letter, in points


def test_landscape_pdf(tmp_path):
    ensure_app()
    output.write_pdf(tmp_path / "l.pdf", Settings(orient="landscape"))
    doc = QPdfDocument()
    doc.load(str(tmp_path / "l.pdf"))
    size = doc.pagePointSize(0)
    assert (round(size.width()), round(size.height())) == (792, 612)


def test_svg_is_vector_at_paper_size(tmp_path):
    s = Settings(maze_shape="star", frame=True, title="Star maze")
    output.write_svg(tmp_path / "m.svg", s)
    root = ET.parse(tmp_path / "m.svg").getroot()
    assert (root.get("width"), root.get("height"), root.get("viewBox")) == ("8.5in", "11in", "0 0 2550 3300")
    ns = "{http://www.w3.org/2000/svg}"
    assert len(list(root.iter(ns + "path"))) >= 1 and len(list(root.iter(ns + "rect"))) == 1
    assert next(root.iter(ns + "text")).text == "Star maze"


def test_svg_draws_every_wall_the_recording_does():
    """The SVG back end writes out each move the maze makes: same seed, same number of wall strokes."""
    from inkengine.canvas import RecordingCanvas
    from inkengine.page import draw_page, geometry
    s = Settings(seed=314)
    rec = RecordingCanvas()
    draw_page(rec, geometry(s), single_page(s), s)
    root = ET.fromstring(output.svg_text(s))
    moves = sum(p.get("d").count("M") for p in root.iter("{http://www.w3.org/2000/svg}path"))
    assert moves == sum(1 for o in rec.ops if o[0] == "M") > 500


def test_settings_read_2x_names():
    s = Settings.from_dict({"mazeShape": "fish", "nameLine": True, "complexity": 7, "style": "dither"})
    assert (s.maze_shape, s.name_line, s.complexity) == ("fish", True, 7)


def test_svg_clips_woven_tiles_to_the_design_box():
    """Edge tiles are cut off by a clip path round the design box, like the PNG and PDF."""
    s = Settings(gen="truchet", seed=3, frame=True)
    root = ET.fromstring(output.svg_text(s))
    ns = "{http://www.w3.org/2000/svg}"
    clip = next(root.iter(ns + "clipPath"))
    group = next(g for g in root.iter(ns + "g") if g.get("clip-path") == f"url(#{clip.get('id')})")
    assert len(list(group.iter(ns + "path"))) == 1          # all the arcs, inside the clip


def test_name_page_pdf_keeps_its_outline(tmp_path):
    """The white fill of bubble letters must not eat into the black outline in a PDF."""
    import shutil
    import subprocess
    import pytest
    if not shutil.which("pdftoppm"):
        pytest.skip("needs pdftoppm (poppler-utils)")
    ensure_app()
    s = Settings(gen="name", name_text="Maya", seed=1, dpi=150)
    output.write_pdf(tmp_path / "n.pdf", s)
    output.write_png(tmp_path / "n.png", s)
    subprocess.run(["pdftoppm", "-r", "150", "-png", "-singlefile", str(tmp_path / "n.pdf"), str(tmp_path / "p")], check=True)
    dark = lambda img: sum(img.pixelColor(x, y).lightness() < 128 for y in range(0, img.height(), 2) for x in range(0, img.width(), 2))
    png, pdf = dark(QImage(str(tmp_path / "n.png"))), dark(QImage(str(tmp_path / "p.png")))
    assert png > 1000 and abs(pdf - png) < 0.1 * png


def test_photo_and_test_page_outputs(tmp_path):
    """A photo in each output, and the test page, all at true paper size."""
    from PySide6.QtGui import QColor
    from PySide6.QtPdf import QPdfDocument
    from inkengine import photo
    ensure_app()
    img = QImage(300, 200, QImage.Format.Format_ARGB32)
    for x in range(300):
        for y in range(200):
            v = int(255 * x / 299)
            img.setPixelColor(x, y, QColor(v, v, v))
    pic = photo.Photo(img)
    for style in ("fs", "halftone", "engrave"):
        s = Settings(mode="convert", style=style, dpi=150, title="Gradient")
        output.write(tmp_path / f"{style}.png", s, single_page(s, pic))
        output.write(tmp_path / f"{style}.pdf", s, single_page(s, pic))
        root = ET.fromstring(output.svg_text(s, single_page(s, pic)))
        ns = "{http://www.w3.org/2000/svg}"
        drawn = list(root.iter(ns + ("image" if style == "fs" else "path")))
        assert drawn, style
        assert QImage(str(tmp_path / f"{style}.png")).width() == 1275
    output.write_test_page(tmp_path / "t.pdf", Settings(dpi=150, orient="landscape"), "3.0.0")
    doc = QPdfDocument()
    doc.load(str(tmp_path / "t.pdf"))
    size = doc.pagePointSize(0)
    assert doc.pageCount() == 1 and (round(size.width()), round(size.height())) == (612, 792)   # always portrait


def test_settings_read_2x_presets_with_text_values():
    s = Settings.from_dict({"mode": "make", "gen": "maze", "complexity": "4", "overlap": "0.25", "booklet": True,
                            "pageNums": "false", "mazeShape": "word", "testpage": False, "weight": "x"})
    assert (s.complexity, s.overlap, s.booklet, s.page_nums, s.maze_shape) == (4, 0.25, True, False, "word")
    assert s.weight == 4                     # unreadable values keep the default
    assert Settings.from_dict(s.to_dict()) == s


def test_a_grey_page_is_saved_as_a_greyscale_png_with_the_same_pixels_and_dpi(tmp_path):
    """Every page Inkline draws is grey: saved as 8-bit greyscale it's the same picture, faster and half the size.
    A picture with colour in it is saved in colour."""
    from PySide6.QtGui import QColor, QImage
    from inkengine.output import render_image, save_png
    s = Settings(gen="mandala", paper="letter", dpi=100, seed=7)
    img = render_image(s)
    path = tmp_path / "page.png"
    output.write_png(path, s)
    back = QImage(str(path))
    assert back.format() == QImage.Format.Format_Grayscale8 and back.dotsPerMeterX() == img.dotsPerMeterX()
    assert back.convertToFormat(QImage.Format.Format_RGB32) == img
    red = QImage(20, 20, QImage.Format.Format_RGB32)
    red.fill(QColor("#c00"))
    assert save_png(red, str(tmp_path / "red.png"))
    assert QImage(str(tmp_path / "red.png")).pixelColor(5, 5) == QColor("#c00")
