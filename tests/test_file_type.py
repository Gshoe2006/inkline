"""Project and template files in the desktop: the .inkline and .inklinetemplate types, their icons, and the menu entry
that opens them, in every package."""

import importlib.util
import os
import xml.etree.ElementTree as ET

from inkapp import project

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TYPE = "application/x-inkline-project"
ICON = "icons/hicolor/scalable/mimetypes/application-x-inkline-project.svg"
NS = "{http://www.freedesktop.org/standards/shared-mime-info}"


def _read(*parts):
    with open(os.path.join(ROOT, *parts), encoding="utf-8") as f:
        return f.read()


def test_the_type_matches_project_files():
    root = ET.fromstring(_read("inkline-mime.xml"))
    t = root.find(f"{NS}mime-type")
    assert t.get("type") == TYPE
    assert t.find(f"{NS}glob").get("pattern") == f"*.{project.EXT}"
    assert t.find(f"{NS}comment").text == "Inkline project"
    assert "<!-- icon -->" in _read("inkline-mime.xml")   # where the Flatpak puts its renamed icon


def test_the_menu_entry_opens_them():
    desktop = _read("inkline.desktop").splitlines()
    assert "Exec=inkline %f" in desktop
    assert any(line.startswith("MimeType=") and TYPE in line.split("=", 1)[1].split(";") for line in desktop)


def test_the_icon_is_a_picture():
    root = ET.fromstring(_read(ICON))
    assert root.tag.endswith("svg") and root.get("viewBox") == "0 0 256 256"


def test_every_package_installs_the_type_and_its_icon():
    stub = _read("packaging", "installer-stub.sh")
    assert 'cp "$TMP/inkline-mime.xml" "$MIME/packages/inkline.xml"' in stub and "update-mime-database" in stub
    assert 'rm -f "$MIME/packages/inkline.xml"' in stub                       # and uninstalls them
    assert 's|^Exec=inkline|Exec=$BIN/inkline|' in stub                      # keeps the %f
    assert "inkline-mime.xml" in _read("packaging", "build.sh")
    pkgbuild = _read("packaging", "arch", "PKGBUILD")
    assert "'inkline-mime.xml'" in pkgbuild and "/usr/share/mime/packages/inkline.xml" in pkgbuild
    assert "mimetypes/application-x-inkline-project.svg" in pkgbuild
    manifest = _read("packaging", "flatpak", "io.github.gshoe2006.Inkline.yml")
    assert "/app/share/mime/packages/${FLATPAK_ID}.xml" in manifest
    assert "mimetypes/${FLATPAK_ID}.application-x-inkline-project.svg" in manifest
    assert f"<mediatype>{TYPE}</mediatype>" in _read("packaging", "flatpak", "io.github.gshoe2006.Inkline.metainfo.xml")


def test_a_project_named_at_start_is_opened():
    spec = importlib.util.spec_from_file_location("inkline_main", os.path.join(ROOT, "inkline.py"))
    main = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(main)
    assert main.startup_project(["/home/me/Maya's book.inkline"]) == "/home/me/Maya's book.inkline"
    assert main.startup_project(["photo.png", "B.INKLINE"]) == "B.INKLINE"
    assert main.startup_project([]) is None and main.startup_project(["--selftest", "x"]) is None


# --- templates (.inklinetemplate): registered everywhere projects are --------------------------------------------
TEMPLATE_TYPE = "application/x-inkline-template"
TEMPLATE_ICON = "icons/hicolor/scalable/mimetypes/application-x-inkline-template.svg"


def test_the_template_type_matches_template_files():
    from inkapp import template
    root = ET.fromstring(_read("inkline-mime.xml"))
    types = {t.get("type"): t for t in root.findall(f"{NS}mime-type")}
    t = types[TEMPLATE_TYPE]
    assert t.find(f"{NS}glob").get("pattern") == f"*.{template.EXT}"
    assert t.find(f"{NS}comment").text == "Inkline template"
    assert t.find(f"{NS}sub-class-of").get("type") == "application/json"
    assert "<!-- template icon -->" in _read("inkline-mime.xml")
    assert any(line.startswith(f"MimeType={TYPE};{TEMPLATE_TYPE};") for line in _read("inkline.desktop").splitlines())


def test_the_template_icon_is_a_picture_of_its_own():
    root = ET.fromstring(_read(TEMPLATE_ICON))
    assert root.tag.endswith("svg") and root.get("viewBox") == "0 0 256 256"
    assert _read(TEMPLATE_ICON) != _read(ICON)
    spec = importlib.util.spec_from_file_location("make_icon", os.path.join(ROOT, "packaging", "make_icon.py"))
    make_icon = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(make_icon)
    assert make_icon.TEMPLATE == _read(TEMPLATE_ICON) and make_icon.PROJECT == _read(ICON)   # the generator's


def test_every_package_installs_the_template_type_and_icon():
    name = "application-x-inkline-template.svg"
    stub = _read("packaging", "installer-stub.sh")
    assert f'cp "$TMP/icons/hicolor/scalable/mimetypes/{name}"' in stub and f'"$ICONS/scalable/mimetypes/{name}"' in stub
    assert f"mimetypes/{name}" in _read("packaging", "arch", "PKGBUILD")
    assert f"mimetypes/{name}" in _read("packaging", "stores", "make_manifests.py")
    for script in (("packaging", "debian", "build-deb.sh"), ("packaging", "rpm", "build-rpm.sh")):
        assert f'"$SRC/icons/hicolor/scalable/mimetypes/{name}"' in _read(*script)
    assert f"/usr/share/icons/hicolor/scalable/mimetypes/{name}" in _read("packaging", "rpm", "inkline.spec")
    manifest = _read("packaging", "flatpak", "io.github.gshoe2006.Inkline.yml")
    assert '<!-- template icon -->|<icon name=\\"${FLATPAK_ID}.application-x-inkline-template\\"/>' in manifest
    assert f"mimetypes/${{FLATPAK_ID}}.{name}" in manifest
    assert f"<mediatype>{TEMPLATE_TYPE}</mediatype>" in _read("packaging", "flatpak",
                                                              "io.github.gshoe2006.Inkline.metainfo.xml")
    assert "  - inklinetemplate" in _read("packaging", "stores", "make_manifests.py")   # winget's FileExtensions


def test_windows_opens_both_kinds_of_file():
    iss = _read("packaging", "windows", "inkline.iss")
    for ext, prog in (("inkline", "Inkline.Project"), ("inklinetemplate", "Inkline.Template")):
        assert f'Subkey: "Software\\Classes\\.{ext}"; ValueType: string; ValueName: ""; ValueData: "{prog}"' in iss
        assert f'Subkey: "Software\\Classes\\{prog}\\shell\\open\\command"' in iss


def test_macos_declares_and_opens_every_kind_of_file():
    spec = importlib.util.spec_from_file_location("macos_build", os.path.join(ROOT, "packaging", "macos", "build.py"))
    build = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(build)
    info = build.document_types({"CFBundleName": "Inkline"})
    assert info["CFBundleName"] == "Inkline"
    exts = {d["UTTypeIdentifier"]: d["UTTypeTagSpecification"]["public.filename-extension"]
            for d in info["UTExportedTypeDeclarations"]}
    assert exts == {"io.github.gshoe2006.Inkline.project": ["inkline"],
                    "io.github.gshoe2006.Inkline.template": ["inklinetemplate"],
                    "io.github.gshoe2006.Inkline.words": ["inklinewords"]}
    assert sorted(t for d in info["CFBundleDocumentTypes"] for t in d["LSItemContentTypes"]) == sorted(exts)


def test_a_template_named_at_start_is_opened():
    spec = importlib.util.spec_from_file_location("inkline_main", os.path.join(ROOT, "inkline.py"))
    main = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(main)
    assert main.startup_project(["/home/me/Week 3.inklinetemplate"]) == "/home/me/Week 3.inklinetemplate"
    assert main.startup_project(["photo.png", "W.INKLINETEMPLATE"]) == "W.INKLINETEMPLATE"


# --- word lists (.inklinewords): registered everywhere templates are ----------------------------------------------
WORDS_TYPE = "application/x-inkline-words"
WORDS_ICON = "icons/hicolor/scalable/mimetypes/application-x-inkline-words.svg"
FLATPAK = "io." + "github" + ".gshoe2006.Inkline"


def test_the_word_list_type_matches_word_list_files():
    from inkapp import wordlists
    root = ET.fromstring(_read("inkline-mime.xml"))
    t = {t.get("type"): t for t in root.findall(f"{NS}mime-type")}[WORDS_TYPE]
    assert t.find(f"{NS}glob").get("pattern") == f"*.{wordlists.EXT}"
    assert t.find(f"{NS}comment").text == "Inkline word list"
    assert t.find(f"{NS}sub-class-of").get("type") == "application/json"
    assert "<!-- words icon -->" in _read("inkline-mime.xml")
    assert f"MimeType={TYPE};{TEMPLATE_TYPE};{WORDS_TYPE};" in _read("inkline.desktop").splitlines()


def test_the_word_list_icon_is_a_picture_of_its_own():
    root = ET.fromstring(_read(WORDS_ICON))
    assert root.tag.endswith("svg") and root.get("viewBox") == "0 0 256 256"
    assert _read(WORDS_ICON) not in (_read(ICON), _read(TEMPLATE_ICON))
    spec = importlib.util.spec_from_file_location("make_icon", os.path.join(ROOT, "packaging", "make_icon.py"))
    make_icon = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(make_icon)
    assert make_icon.WORDS == _read(WORDS_ICON)   # the generator's


def test_every_package_installs_the_word_list_type_and_icon():
    name = "application-x-inkline-words.svg"
    stub = _read("packaging", "installer-stub.sh")
    assert f'cp "$TMP/icons/hicolor/scalable/mimetypes/{name}"' in stub and f'"$ICONS/scalable/mimetypes/{name}"' in stub
    assert f"mimetypes/{name}" in _read("packaging", "arch", "PKGBUILD")
    assert f"mimetypes/{name}" in _read("packaging", "stores", "make_manifests.py")
    for script in (("packaging", "debian", "build-deb.sh"), ("packaging", "rpm", "build-rpm.sh")):
        assert f'"$SRC/icons/hicolor/scalable/mimetypes/{name}"' in _read(*script)
    assert f"/usr/share/icons/hicolor/scalable/mimetypes/{name}" in _read("packaging", "rpm", "inkline.spec")
    manifest = _read("packaging", "flatpak", f"{FLATPAK}.yml")
    assert '<!-- words icon -->|<icon name=\\"${FLATPAK_ID}.application-x-inkline-words\\"/>' in manifest
    assert f"mimetypes/${{FLATPAK_ID}}.{name}" in manifest
    assert f"<mediatype>{WORDS_TYPE}</mediatype>" in _read("packaging", "flatpak", f"{FLATPAK}.metainfo.xml")
    assert "  - inklinewords" in _read("packaging", "stores", "make_manifests.py")   # winget's FileExtensions
    assert "inkline.desktop" in _read("snap", "snapcraft.yaml")   # the Snap takes the types from its MimeType line


def test_windows_opens_word_lists():
    iss = _read("packaging", "windows", "inkline.iss")
    assert 'Subkey: "Software\\Classes\\.inklinewords"; ValueType: string; ValueName: ""; ValueData: "Inkline.Words"' in iss
    assert 'Subkey: "Software\\Classes\\Inkline.Words\\shell\\open\\command"' in iss


def test_a_word_list_named_at_start_is_opened():
    spec = importlib.util.spec_from_file_location("inkline_main", os.path.join(ROOT, "inkline.py"))
    main = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(main)
    assert main.startup_project(["/home/me/Week 3.inklinewords"]) == "/home/me/Week 3.inklinewords"
    assert main.startup_project(["photo.png", "W.INKLINEWORDS"]) == "W.INKLINEWORDS"
