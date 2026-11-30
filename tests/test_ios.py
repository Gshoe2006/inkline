"""packaging/ios: Inkline for iPhone and iPad (Qt for Python's iOS support), the app's iOS paths (updates left to the
App Store, print through iOS's dialog, touch layout, folders), the icon, Info.plist, signing and the CI workflow."""
import importlib.util
import json
import os
import re
import plistlib
import struct
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _load(name, *parts):
    spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, *parts))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _read(*parts):
    with open(os.path.join(ROOT, *parts), encoding="utf-8") as f:
        return f.read()


def _png(path):
    with open(path, "rb") as f:
        head = f.read(26)
    assert head[:8] == b"\x89PNG\r\n\x1a\n", path
    w, h = struct.unpack(">II", head[16:24])
    return w, h, head[25]   # colour type: 2 is RGB (no alpha), 6 RGBA


BUILD = _load("ios_build", "packaging", "ios", "build.py")


# --- the app on iOS --------------------------------------------------------------------------------------------
def test_an_ios_copy_is_updated_by_the_app_store_and_never_checks(monkeypatch):
    from inkapp import update_ui, updater
    assert updater.install_kind(env={}, frozen=False, platform="ios") == "ios-appstore"
    assert "ios-appstore" in updater.INSTALL_KINDS and "ios-appstore" in update_ui.STORE_UPDATED
    assert updater.asset_name("ios-appstore", "1.2.3") is None

    class Window:
        remember = True
        said = []

        def _msg(self, text):
            self.said.append(text)
    monkeypatch.setattr(updater, "fetch_latest", lambda: (_ for _ in ()).throw(AssertionError("asked GitHub")))
    monkeypatch.setattr(update_ui.QObject, "__init__", lambda self, parent=None: None)
    u = update_ui.Updates.__new__(update_ui.Updates)
    u.window, u.version, u.kind = Window(), "6.6.0", "ios-appstore"
    u.check(asked=True)
    u.at_start()   # no "Check for updates?" question
    assert Window.said == ["The App Store keeps Inkline up to date."]
    from inkapp import update_schedule
    assert not update_schedule.supported("ios-appstore", "ios")   # no background check either


def test_touch_layout_is_always_on_on_ios():
    from inkapp import theme
    assert theme.touch_forced("ios", env={}) and theme.touch_wanted({"touch": False}, "ios", env={})
    assert not theme.touch_forced("darwin", env={})


def test_settings_and_files_live_in_the_apps_own_folders(monkeypatch, tmp_path):
    from inkapp import config, ios_print
    from inkapp.window import start_folder
    monkeypatch.delenv("INKLINE_CONFIG_DIR", raising=False)
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setattr(sys, "platform", "ios")
    assert config.config_dir() == os.path.join(str(tmp_path), "Library", "Application Support", "Inkline")
    assert start_folder("ios", str(tmp_path)) == os.path.join(str(tmp_path), "Documents")
    assert os.path.isdir(os.path.join(str(tmp_path), "Documents")) and ios_print.documents_folder(str(tmp_path))
    monkeypatch.setattr(sys, "platform", "linux")
    assert start_folder("linux", str(tmp_path)) == str(tmp_path)   # no ~/Pictures there


def test_print_hands_the_pdf_to_ioss_print_dialog():
    from inkapp import ios_print
    made = []

    class Obj:
        def __init__(self, name):
            self.name = name
            made.append(self)

    class Info(Obj):
        pass

    class Controller(Obj):
        def presentAnimated(self, animated, completionHandler=None):
            self.presented = (animated, completionHandler)

    controller = Controller("controller")

    class Classes:
        def __init__(self, name):
            self.name = name

        def printInfo(self):
            return Info("info")

        @property
        def sharedPrintController(self):
            return controller

        def fileURLWithPath(self, path):
            return ("url", path)

    ios_print.print_pdf("/x/Mazes.pdf", "Mazes", duplex=True, objc_class=Classes)
    info = controller.printInfo
    assert (info.jobName, info.outputType, info.duplex) == ("Mazes", ios_print.OUTPUT_GRAYSCALE, ios_print.DUPLEX_SHORT_EDGE)
    assert controller.printingItem == ("url", "/x/Mazes.pdf") and controller.presented == (True, None)
    ios_print.print_pdf("/x/c.pdf", "Cards", backs=True, objc_class=Classes)
    assert controller.printInfo.duplex == ios_print.DUPLEX_LONG_EDGE
    ios_print.print_pdf("/x/p.pdf", "Page", objc_class=Classes)
    assert controller.printInfo.duplex == ios_print.DUPLEX_NONE
    assert ios_print.available("ios") and not ios_print.available("darwin")
    p = ios_print.job_path("Maze: 3/4")
    assert p.endswith("Maze_ 3_4.pdf") and os.path.isdir(os.path.dirname(p))

    def broken(_name):
        raise RuntimeError("ObjCClass: no class named UIPrintInfo")
    with pytest.raises(OSError):
        ios_print.print_pdf("/x/a.pdf", "Mazes", objc_class=broken)


def test_print_on_ios_writes_a_pdf_then_opens_ioss_dialog(tmp_path, monkeypatch):
    from inkapp import android_print, ios_print
    from inkapp.window import Window
    monkeypatch.setenv("INKLINE_CONFIG_DIR", str(tmp_path))
    monkeypatch.setattr(android_print, "available", lambda platform=None: False)
    monkeypatch.setattr(ios_print, "available", lambda platform=None: True)
    monkeypatch.setattr(ios_print, "job_path", lambda name: str(tmp_path / "job.pdf"))
    opened = []
    monkeypatch.setattr(ios_print, "print_pdf", lambda path, name, duplex=False, backs=False: opened.append((path, duplex)))
    w = Window("6.0.0", remember=False)
    w.show()
    w.print_()
    from helpers import wait_until
    wait_until(lambda: opened, message="the PDF to be handed to iOS's print dialog")
    assert opened == [(str(tmp_path / "job.pdf"), False)]
    assert (tmp_path / "job.pdf").read_bytes()[:5] == b"%PDF-"
    assert "print dialog" in w.sidebar.status.text()


def test_without_qt_print_support_there_are_no_printer_margins(monkeypatch):
    """iOS has no QtPrintSupport: the preview shows no printer edges, and nothing else asks for printers."""
    from inkapp import jobs, settings
    from inkengine.page import Settings
    monkeypatch.setitem(sys.modules, "PySide6.QtPrintSupport", None)   # its import fails, as on iOS
    jobs.forget_printer_margins()
    assert jobs.printer_margins("", Settings(), "portrait") is None
    assert settings.printers() == []
    for src in ("inkapp/jobs.py", "inkapp/window.py"):   # the module-level imports have an iOS fallback
        text = _read(*src.split("/"))
        assert "except ImportError:   # iOS" in text and "QPrinter = None" in text


# --- the app icon ------------------------------------------------------------------------------------------------
def test_the_ios_icon_has_every_asset_catalog_size(tmp_path):
    make_icon = _load("make_icon", "packaging", "make_icon.py")
    pixels = sorted({make_icon.ios_pixels(pt, sc) for _i, pt, sc in make_icon.IOS_ICONS})
    assert pixels == [20, 29, 40, 58, 60, 76, 80, 87, 120, 152, 167, 180, 1024]
    idioms = {i for i, _pt, _sc in make_icon.IOS_ICONS}
    assert idioms == {"iphone", "ipad", "ios-marketing"}
    folder = make_icon.ios_icons(str(tmp_path / "Assets.xcassets"))
    contents = json.load(open(os.path.join(folder, "Contents.json"), encoding="utf-8"))
    assert len(contents["images"]) == len(make_icon.IOS_ICONS)
    for image in contents["images"]:
        w, h, colour = _png(os.path.join(folder, image["filename"]))
        pt, sc = float(image["size"].split("x")[0]), int(image["scale"][:-1])
        assert (w, h) == (round(pt * sc),) * 2 and colour == 2, image   # opaque: the App Store refuses alpha
    assert os.path.exists(tmp_path / "Assets.xcassets" / "Contents.json")
    assert 'viewBox="16 16 224 224"' in make_icon.IOS_SVG and "<rect" in make_icon.IOS_SVG   # full bleed, no tile shape


# --- Info.plist ------------------------------------------------------------------------------------------------
def test_info_plist_declares_inklines_files_version_and_folders():
    plist = _load("ios_plist", "packaging", "ios", "plist.py")
    base = {"CFBundleExecutable": "$(EXECUTABLE_NAME)", "CFBundleIdentifier": "com.example.Inkline",
            "NSCameraUsageDescription": "Inkline uses the camera.", "UILaunchScreen": {}}
    info = plist.info_plist(base, "6.6.0", 42)
    assert base["CFBundleIdentifier"] == "com.example.Inkline"   # not changed in place
    assert info["CFBundleIdentifier"] == "io.github.gshoe2006.inkline" and info["CFBundleExecutable"] == "$(EXECUTABLE_NAME)"
    assert (info["CFBundleShortVersionString"], info["CFBundleVersion"]) == ("6.6.0", "42")
    exts = [t["UTTypeTagSpecification"]["public.filename-extension"] for t in info["UTExportedTypeDeclarations"]]
    assert exts == [["inkline"], ["inklinetemplate"], ["inklinewords"]]   # the same file types as the Mac app
    assert [t["UTTypeIdentifier"] for t in info["UTExportedTypeDeclarations"]] == [
        "io.github.gshoe2006.Inkline.project", "io.github.gshoe2006.Inkline.template",
        "io.github.gshoe2006.Inkline.words"]   # the Mac app's types
    assert [d["CFBundleTypeName"] for d in info["CFBundleDocumentTypes"]] == ["Inkline project", "Inkline template",
                                                                              "Inkline word list"]
    assert info["UIFileSharingEnabled"] is True and info["LSSupportsOpeningDocumentsInPlace"] is True
    assert info["ITSAppUsesNonExemptEncryption"] is False
    assert info["CFBundleIcons"]["CFBundlePrimaryIcon"]["CFBundleIconName"] == "AppIcon"
    assert "UIInterfaceOrientationPortraitUpsideDown" in info["UISupportedInterfaceOrientations~ipad"]
    assert "doesn't use the camera" in info["NSCameraUsageDescription"]
    assert all("doesn't use" in info[k] for k in plist.PERMISSIONS)
    plistlib.dumps(info)   # writable as a plist


# --- the build ---------------------------------------------------------------------------------------------------
def test_wheel_names_say_the_target_and_python():
    sim = "PySide6-6.12.0-6.12.0-cp315-cp315-ios_arm64_simulator.whl"
    dev = "shiboken6-6.12.0-6.12.0-cp315-cp315-ios_arm64.whl"
    assert BUILD.wheel_target(sim) == "ios_arm64_simulator" and BUILD.wheel_target(dev) == "ios_arm64"
    assert BUILD.wheel_target("PySide6-6.12.0-6.12.0-cp311-cp311-android_x86_64.whl") is None
    assert BUILD.python_tag(sim) == ("3.15", "cp315") and BUILD.python_tag("x-cp310-abi3-ios_arm64.whl") is None
    assert {t: v[0] for t, v in BUILD.TARGETS.items()} == {"simulator": "ios_arm64_simulator", "device": "ios_arm64"}
    assert BUILD.outputs("6.6.0", "simulator") == "inkline-6.6.0-ios-simulator.zip"
    assert BUILD.outputs("6.6.0", "device") == "inkline-6.6.0-ios-unsigned.ipa"
    assert BUILD.outputs("6.6.0", "device", signed=True) == "inkline-6.6.0-ios.ipa"


def test_numpy_and_rubicon_come_built_for_the_target():
    cmd = BUILD.pip_command("simulator", ("3.15", "cp315"), "/out")
    assert cmd[cmd.index("--target") + 1] == "/out" and "--only-binary=:all:" in cmd and "--no-deps" in cmd
    assert cmd[cmd.index("--python-version") + 1] == "3.15" and cmd[cmd.index("--abi") + 1] == "cp315"
    assert "https://pypi.anaconda.org/beeware/simple" in cmd   # BeeWare's iOS numpy (PyPI has none)
    plats = [cmd[i + 1] for i, a in enumerate(cmd) if a == "--platform"]
    assert plats and all(p.endswith("_arm64_iphonesimulator") for p in plats)
    dev = BUILD.pip_command("device", ("3.15", "cp315"), "/out")
    assert all(dev[i + 1].endswith("_arm64_iphoneos") for i, a in enumerate(dev) if a == "--platform")
    assert any(r.startswith("numpy==") for r in cmd) and any(r.startswith("rubicon-objc==") for r in cmd)


def test_the_app_folder_has_inkline_its_data_and_a_main_py():
    app = BUILD.stage("simulator")
    try:
        for name in ("main.py", "inkline.py", "VERSION", "inkline_screens.py", "inkengine/locale/de.json",
                     "inkengine/reading/en.json", "inkapp/window.py", "inkapp/ios_print.py"):
            assert os.path.exists(os.path.join(app, name)), name
        assert not any("__pycache__" in d for d, _s, _f in os.walk(app))
        main = open(os.path.join(app, "main.py"), encoding="utf-8").read()
        assert "inkline.main()" in main and "INKLINE_LOG" in main and "INKLINE_SCREENS" in main
        compile(main, "main.py", "exec")
    finally:
        import shutil
        shutil.rmtree(os.path.join(ROOT, "build", "ios"), ignore_errors=True)
    assert BUILD.QT_MODULES == ["Core", "Gui", "Widgets"]   # no QtPrintSupport: Qt can't print on iOS


def test_the_build_phase_copies_data_frameworks_and_the_icon():
    script = BUILD.packages_script("/b/app", "/b/packages", "/b/Assets.xcassets", "../../Python.xcframework")
    assert 'rsync -a' in script and '/b/app/ "$CODESIGNING_FOLDER_PATH/"' in script
    assert '"/deployment/"' in script and '/b/packages/ "$CODESIGNING_FOLDER_PATH/packages/"' in script
    assert 'source "$PROJECT_DIR"/../../Python.xcframework/build/utils.sh' in script
    assert "process_dylibs ../../Python.xcframework packages" in script
    assert "xcrun actool /b/Assets.xcassets" in script and "--app-icon AppIcon" in script
    assert script.startswith("set -e\n")


def test_xcodebuild_unsigned_and_signed():
    plain = BUILD.xcodebuild_command("P.xcodeproj", "simulator", "/sym")
    assert plain[:2] == ["xcodebuild", "-project"] and "iphonesimulator" in plain and "CODE_SIGNING_ALLOWED=NO" in plain
    assert "EXPANDED_CODE_SIGN_IDENTITY=-" in plain and plain[-1] == "build" and "ARCHS=arm64" in plain
    sign = BUILD.signing({"IOS_TEAM_ID": "ABCDE12345", "IOS_PROFILE": "uuid-1", "IOS_KEYCHAIN": "/k.keychain-db"})
    assert sign == {"team": "ABCDE12345", "profile": "uuid-1", "identity": "Apple Distribution", "keychain": "/k.keychain-db"}
    signed = BUILD.xcodebuild_command("P.xcodeproj", "device", "/sym", sign)
    assert "iphoneos" in signed and "DEVELOPMENT_TEAM=ABCDE12345" in signed and "CODE_SIGN_STYLE=Manual" in signed
    assert "PROVISIONING_PROFILE_SPECIFIER=uuid-1" in signed and "OTHER_CODE_SIGN_FLAGS=--keychain /k.keychain-db" in signed
    assert "CODE_SIGNING_ALLOWED=NO" not in signed
    assert BUILD.signing({"IOS_TEAM_ID": "ABCDE12345"}) is None and BUILD.signing({}) is None
    assert BUILD.built_app("/sym", "device") == "/sym/Release-iphoneos/Inkline.app"


def test_inkline_fast_is_cross_compiled_against_the_apps_python():
    fast = _load("ios_fast", "packaging", "ios", "fast.py")
    assert fast.RUST_TARGETS == {"simulator": "aarch64-apple-ios-sim", "device": "aarch64-apple-ios"}
    env = fast.cargo_env({"RUSTFLAGS": "-C x", "PATH": "/bin"}, "simulator", "/X/ios-arm64_x86_64-simulator", "3.15", "/t")
    assert "RUSTFLAGS" not in env and env["PATH"] == "/bin" and env["PYO3_CROSS_PYTHON_VERSION"] == "3.15"
    assert env["CARGO_TARGET_AARCH64_APPLE_IOS_SIM_RUSTFLAGS"] == \
        "-C link-arg=-F/X/ios-arm64_x86_64-simulator -C link-arg=-framework -C link-arg=Python"
    assert fast.cargo_command("device")[-2:] == ["--target", "aarch64-apple-ios"] and "--locked" in fast.cargo_command("device")


def test_the_python_framework_slice_for_each_target(tmp_path):
    fast = _load("ios_fast", "packaging", "ios", "fast.py")
    for d in ("ios-arm64", "ios-arm64_x86_64-simulator"):
        (tmp_path / d / "Python.framework").mkdir(parents=True)
    assert fast.framework_slice(str(tmp_path), "device").endswith("ios-arm64")
    assert fast.framework_slice(str(tmp_path), "simulator").endswith("ios-arm64_x86_64-simulator")
    with pytest.raises(RuntimeError):
        fast.framework_slice(str(tmp_path / "none"), "device")


# --- signing -----------------------------------------------------------------------------------------------------
def test_signing_finds_the_distribution_identity_and_checks_the_profile():
    sign = _load("ios_sign", "packaging", "ios", "sign.py")
    listing = ('  1) 0123ABCD "Developer ID Application: Someone (ABCDE12345)"\n'
               '  2) 4567EF01 "Apple Distribution: Someone (ABCDE12345)"\n     2 valid identities found\n')
    assert sign.parse_identity(listing) == "Apple Distribution: Someone (ABCDE12345)"
    assert sign.parse_identity("0 valid identities found") is None
    profile = plistlib.dumps({"UUID": "u-1", "Name": "Inkline App Store", "TeamIdentifier": ["ABCDE12345"],
                              "Entitlements": {"application-identifier": "ABCDE12345.io.github.gshoe2006.inkline"}})
    info = sign.profile_info(profile)
    assert info == ("u-1", "Inkline App Store", "ABCDE12345", "ABCDE12345.io.github.gshoe2006.inkline")
    assert sign.check_profile(info, "ABCDE12345") is None
    assert "team" in sign.check_profile(info, "ZZZZZ99999")
    assert "not ABCDE12345.io.github.gshoe2006.inkline" in sign.check_profile(
        ("u", "n", "ABCDE12345", "ABCDE12345.com.example.Inkline"))
    cmd = sign.upload_command("x.ipa", "KEY1", "issuer-1")
    assert cmd[:3] == ["xcrun", "altool", "--upload-app"] and "KEY1" in cmd and "issuer-1" in cmd and "ios" in cmd


# --- the Simulator test and screenshots ----------------------------------------------------------------------------
def test_the_simulator_is_the_app_store_screenshot_size_on_the_newest_runtime():
    sim = _load("ios_sim", "packaging", "ios", "simulator_test.py")
    types = [{"name": "iPhone 16 Pro Max", "identifier": "t.16pm"}, {"name": "iPhone 17 Pro Max", "identifier": "t.17pm"},
             {"name": "iPad Pro 13-inch (M4)", "identifier": "t.ipad"}]
    runtimes = [{"identifier": "com.apple.CoreSimulator.SimRuntime.iOS-18-6", "version": "18.6", "isAvailable": True,
                 "platform": "iOS", "supportedDeviceTypes": [{"identifier": "t.16pm"}, {"identifier": "t.ipad"}]},
                {"identifier": "com.apple.CoreSimulator.SimRuntime.iOS-26-1", "version": "26.1", "isAvailable": True,
                 "platform": "iOS", "supportedDeviceTypes": [{"identifier": "t.17pm"}, {"identifier": "t.16pm"},
                                                              {"identifier": "t.ipad"}]},
                {"identifier": "com.apple.CoreSimulator.SimRuntime.iOS-27-0", "version": "27.0", "isAvailable": False,
                 "platform": "iOS", "supportedDeviceTypes": [{"identifier": "t.17pm"}]}]
    assert sim.choose("iphone", types, runtimes) == ("t.17pm", "com.apple.CoreSimulator.SimRuntime.iOS-26-1",
                                                     "iPhone 17 Pro Max")
    assert sim.choose("ipad", types, runtimes)[0] == "t.ipad"
    with pytest.raises(SystemExit):
        sim.choose("ipad", types[:2], runtimes)
    assert sim.BUNDLE_ID == "io.github.gshoe2006.inkline"


def test_screenshot_sizes_app_store_connect_takes(tmp_path):
    check = _load("ios_shots", "packaging", "ios", "check_screenshots.py")
    assert check.fits("iphone", (1320, 2868)) and check.fits("iphone", (2868, 1320)) and check.fits("ipad", (2064, 2752))
    assert not check.fits("iphone", (1080, 1920)) and not check.fits("ipad", (1320, 2868))
    from PySide6.QtGui import QImage
    QImage(1320, 2868, QImage.Format.Format_RGB32).save(str(tmp_path / "1-create.png"))
    assert check.check("iphone", str(tmp_path)) == []
    QImage(100, 200, QImage.Format.Format_RGB32).save(str(tmp_path / "2-preview.png"))
    assert len(check.check("iphone", str(tmp_path))) == 1


# --- CI and docs ---------------------------------------------------------------------------------------------------
def test_ci_builds_for_the_simulator_and_devices_and_tests_on_iphone_and_ipad():
    flow = _read(".github", "workflows", "ios.yml")
    # the two jobs and their runner, read from the file as written (CI has no YAML library)
    jobs = re.findall(r"^  ([a-z-]+):\n    runs-on: (\S+)", flow.split("\njobs:\n", 1)[1], re.M)
    assert dict(jobs) == {"simulator": "macos-15", "device": "macos-15"}
    assert "sh packaging/ios/fetch-wheels.sh simulator wheels" in flow and "fetch-wheels.sh device wheels" in flow
    assert "packaging/ios/build.py --target simulator" in flow and "packaging/ios/build.py --target device" in flow
    assert 'simulator_test.py iphone "$APP" ios-iphone --selftest' in flow and 'simulator_test.py ipad "$APP"' in flow
    assert "packaging/check_selftest.py ios-iphone/selftest" in flow
    assert "check_screenshots.py iphone" in flow and "check_screenshots.py ipad" in flow
    assert "aarch64-apple-ios-sim" in flow and "PySide6-Essentials==$PYSIDE" in flow
    for name in ("app-store-screenshots-iphone", "app-store-screenshots-ipad", "ios-ipa", "ios-simulator-app"):
        assert f"name: {name}" in flow
    docs = _read("docs", "ios.md")
    for s in ("APPLE_TEAM_ID", "IOS_CERT_P12", "IOS_CERT_PASSWORD", "IOS_PROVISIONING_PROFILE", "APPLE_API_KEY_P8",
              "APPLE_API_KEY_ID", "APPLE_API_ISSUER"):
        assert f"secrets.{s}" in flow and s in docs, s
    assert "inputs.testflight" in flow and "sign.py upload" in flow
    assert "io.github.gshoe2006.inkline" in docs and "TestFlight" in docs


def test_the_wheel_script_takes_qts_ios_wheels():
    script = _read("packaging", "ios", "fetch-wheels.sh")
    assert "download.qt.io/official_releases/QtForPython" in script and "VERSION=6.12.0" in script
    assert "TAG=ios_arm64_simulator" in script and "TAG=ios_arm64 " in script and "shasum -a 256" in script
