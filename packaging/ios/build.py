"""Builds Inkline for iPhone and iPad (the desktop window, in its touch layout), on a Mac with Xcode:

    python3 packaging/ios/build.py --target simulator --wheel-pyside W --wheel-shiboken W
        an Inkline.app for the iOS Simulator (Apple silicon Macs): build/ios/simulator/…/Inkline.app, zipped as
        dist/inkline-<version>-ios-simulator.zip
    python3 packaging/ios/build.py --target device --wheel-pyside W --wheel-shiboken W
        an Inkline.app for iPhones and iPads, packed as dist/inkline-<version>-ios-unsigned.ipa (signed ad hoc: a
        device won't install it until it's signed for one, see docs/ios.md), or, with IOS_TEAM_ID and
        IOS_PROFILE set (and the certificate in a keychain), signed for the App Store as dist/inkline-<version>-ios.ipa
        [--build N]  the build number (CFBundleVersion), which App Store Connect wants higher at every upload
        [--xcframework PATH]  Python.xcframework (else the deploy tool's own download, python.org's)
        [--fast try|yes|no]   the optional Rust module inkline_fast (default try: built if it builds)

The wheels are Qt's PySide6 and shiboken6 6.12 builds for iOS (fetch-wheels.sh gets them from download.qt.io), one
for the simulator (…-ios_arm64_simulator.whl) and one for devices (…-ios_arm64.whl). Needs Xcode (26 or newer, as
Qt 6.12 for iOS does), PySide6 6.12 for this Mac (for its deploy tool, pyside6-ios-deploy: pip install
PySide6-Essentials==6.12.0 tqdm certifi), rsync, and for inkline_fast Rust with rustup's aarch64-apple-ios(-sim)
target.

How it's put together (Qt for Python's iOS support is new in 6.12, and its deploy tool doesn't yet copy anything but
.py files, nor any package that isn't PySide6):
1. stage(): an app folder like the Android build's: inkline.py, inkengine and inkapp with their data files
   (translations, fonts, help, templates), VERSION, and main.py (MAIN below), the deploy tool's required entry point.
2. packages(): numpy (BeeWare's iOS builds, from pypi.anaconda.org/beeware: PyPI has none for iOS yet) and
   rubicon-objc (pure Python, for the print dialog: inkapp/ios_print.py) for the target, into a folder of their own;
   inkline_fast (fast.py) joins them when it builds.
3. project(): pyside6-ios-deploy writes an Xcode project that statically links Qt, PySide6 and Python. Its last build
   phase is replaced (packages_script()): it copies the whole app folder and the packages into the app, turns each
   compiled module (numpy's, inkline_fast's) into the framework iOS loads (Python's own utils.sh, process_dylibs),
   and compiles the app icon (actool, from packaging/make_icon.py --ios). Info.plist gets Inkline's additions
   (plist.py).
4. xcodebuild builds it; the .app is zipped (simulator) or packed as an .ipa (device).

main.py runs inkline.main() with the arguments it's started with (the Simulator's `simctl launch … --selftest DIR`
runs the self-test). Environment variables (passed by `simctl launch` as SIMCTL_CHILD_…): INKLINE_LOG=FILE puts
Inkline's messages in FILE; INKLINE_SCREENS=DIR shows the App Store screenshots' pages in turn (screens.py, shared
with Android's build); INKLINE_PRINT_TEST=1 presses Print once the window is up; INKLINE_EXPECT_FAST=1 makes the
self-test fail unless inkline_fast works.
"""

import argparse
import configparser
import glob
import os
import pathlib
import plistlib
import re
import shlex
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
DIST = os.path.join(ROOT, "dist")
sys.path.insert(0, HERE)
import plist  # noqa: E402  (packaging/ios/plist.py)

NAME = "Inkline"
BUNDLE_ID = plist.BUNDLE_ID
QT_MODULES = ["Core", "Gui", "Widgets"]   # what Inkline imports; QtPrintSupport has no printing on iOS (ios_print)
# target: (the wheels' platform tag, Xcode's SDK, pip's platform tags for numpy's iOS wheels)
TARGETS = {"simulator": ("ios_arm64_simulator", "iphonesimulator",
                         ["ios_13_0_arm64_iphonesimulator", "ios_17_0_arm64_iphonesimulator"]),
           "device": ("ios_arm64", "iphoneos", ["ios_13_0_arm64_iphoneos", "ios_17_0_arm64_iphoneos"])}
BEEWARE_INDEX = "https://pypi.anaconda.org/beeware/simple"
NUMPY = "numpy==2.5.2.post1"        # BeeWare's newest iOS build (cp313, cp314 and cp315)
RUBICON = "rubicon-objc==0.6.0"
SCREENS = os.path.join(ROOT, "packaging", "android", "screens.py")   # staged as inkline_screens.py

MAIN = '''"""Inkline on iPhone and iPad (written by packaging/ios/build.py)."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
LOG = os.environ.get("INKLINE_LOG")   # CI: Inkline's messages into a file the Simulator's host can read
if LOG:
    os.makedirs(os.path.dirname(LOG) or ".", exist_ok=True)
    sys.stdout = sys.stderr = open(LOG, "w", encoding="utf-8", buffering=1)
if os.environ.get("INKLINE_SCREENS"):   # CI: each page in turn, for the App Store screenshots
    import inkline_screens
    inkline_screens.install(os.environ["INKLINE_SCREENS"])
import inkline  # noqa: E402

try:
    inkline.main()
finally:
    if LOG:
        sys.stdout.flush()
'''


def version():
    with open(os.path.join(ROOT, "VERSION"), encoding="utf-8") as f:
        return f.read().strip()


def outputs(version, target, signed=False):
    """What build.py leaves in dist/ for a target."""
    if target == "simulator":
        return f"inkline-{version}-ios-simulator.zip"
    return f"inkline-{version}-ios.ipa" if signed else f"inkline-{version}-ios-unsigned.ipa"


def wheel_target(wheel):
    """The iOS platform tag at the end of a PySide6/shiboken6 wheel's name ("ios_arm64_simulator"), or None."""
    m = re.search(r"(ios_(?:arm64|x86_64)(?:_simulator)?)\.whl$", os.path.basename(wheel))
    return m.group(1) if m else None


def python_tag(wheel):
    """The Python a wheel is built for, as pip's --python-version and --abi want it: ("3.15", "cp315"). Qt's iOS
    wheels are built for one Python (the Python.xcframework the deploy tool fetches); an abi3 wheel says nothing,
    and None is returned."""
    m = re.search(r"-cp3(\d+)-cp3\1-", os.path.basename(wheel))
    return (f"3.{m.group(1)}", f"cp3{m.group(1)}") if m else None


def signing(env=None):
    """{"team", "profile", "identity", "keychain"} for an App Store build, or None (unsigned) when IOS_TEAM_ID or
    IOS_PROFILE isn't set."""
    env = os.environ if env is None else env
    team, profile = env.get("IOS_TEAM_ID", "").strip(), env.get("IOS_PROFILE", "").strip()
    if not team or not profile:
        return None
    return {"team": team, "profile": profile, "identity": env.get("IOS_SIGN_IDENTITY", "").strip() or "Apple Distribution",
            "keychain": env.get("IOS_KEYCHAIN", "").strip() or None}


def stage(target):
    """The app folder the deploy tool reads and packages_script() copies: Inkline's code and files, with main.py."""
    app = os.path.join(ROOT, "build", "ios", target, "app")
    shutil.rmtree(app, ignore_errors=True)
    os.makedirs(app)
    for name in ("inkengine", "inkapp"):
        shutil.copytree(os.path.join(ROOT, name), os.path.join(app, name),
                        ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    for name in ("inkline.py", "inkline.svg", "VERSION", "LICENSE", "CHANGELOG.md"):
        shutil.copy2(os.path.join(ROOT, name), app)
    with open(os.path.join(app, "main.py"), "w", encoding="utf-8") as f:
        f.write(MAIN)
    shutil.copy2(SCREENS, os.path.join(app, "inkline_screens.py"))
    return app


def pip_command(target, py, out, requirements=(NUMPY, RUBICON)):
    """pip installing the packages Inkline needs, built for target and Python py ("3.15", "cp315"), into out."""
    cmd = [sys.executable, "-m", "pip", "install", "--disable-pip-version-check", "--no-deps", "--only-binary=:all:",
           "--target", out, "--python-version", py[0], "--implementation", "cp", "--abi", py[1],
           "--extra-index-url", BEEWARE_INDEX,
           # BeeWare's index (pypi.anaconda.org) can be slow to answer: wait longer and try more often than pip's
           # 15 s and 5 tries, which a CI run once ran out of before numpy downloaded
           "--timeout", "60", "--retries", "10"]
    for tag in TARGETS[target][2]:
        cmd += ["--platform", tag]
    return cmd + list(requirements)


def packages(target, py):
    out = os.path.join(ROOT, "build", "ios", target, "packages")
    shutil.rmtree(out, ignore_errors=True)
    os.makedirs(out)
    subprocess.run(pip_command(target, py, out), check=True)
    # each package's .dist-info stays: rubicon-objc reads its own version from it when imported (without it the
    # print dialog failed with PackageNotFoundError('rubicon-objc') on the simulator); only the scripts go
    for junk in glob.glob(os.path.join(out, "bin")):
        shutil.rmtree(junk, ignore_errors=True)
    return out


def assets(target):
    """The asset catalog with the app icon (packaging/make_icon.py --ios)."""
    out = os.path.join(ROOT, "build", "ios", target, "Assets.xcassets")
    shutil.rmtree(out, ignore_errors=True)
    subprocess.run([sys.executable, os.path.join(ROOT, "packaging", "make_icon.py"), "--ios", out], check=True)
    return out


def packages_script(app, pkgs, catalog, xcframework_rel):
    """The Xcode build phase that replaces the deploy tool's "Copy Python Packages" (which copies only .py files):
    the app folder (code and data files) into the app, the packages into its packages/ folder (on sys.path),
    their compiled modules made into frameworks, and the icon compiled."""
    q = shlex.quote
    return "\n".join([
        "set -e",
        f'rsync -a --exclude "__pycache__/" --exclude "*.pyc" --exclude "/deployment/" --exclude "/pysidedeploy.spec" '
        f'{q(app)}/ "$CODESIGNING_FOLDER_PATH/"',
        'mkdir -p "$CODESIGNING_FOLDER_PATH/packages"',
        f'rsync -a --exclude "__pycache__/" --exclude "*.pyc" {q(pkgs)}/ "$CODESIGNING_FOLDER_PATH/packages/"',
        # Python's iOS helper: each .so becomes Frameworks/<module>.framework, a .fwork file left in its place
        f'source "$PROJECT_DIR"/{q(xcframework_rel)}/build/utils.sh',
        f"process_dylibs {q(xcframework_rel)} packages",
        'mkdir -p "$DERIVED_FILE_DIR"',   # actool writes its partial Info.plist there; a script phase doesn't make it
        f'xcrun actool {q(catalog)} --compile "$CODESIGNING_FOLDER_PATH" --platform "$PLATFORM_NAME" '
        '--minimum-deployment-target "$IPHONEOS_DEPLOYMENT_TARGET" --app-icon AppIcon '
        '--target-device iphone --target-device ipad '
        '--output-partial-info-plist "$DERIVED_FILE_DIR/assetcatalog_generated_info.plist" '
        "--output-format human-readable-text --notices --warnings",
    ]) + "\n"


def write_spec(app, wheel_pyside, wheel_shiboken, xcframework, v, team="", tool_dir=None):
    """pysidedeploy.spec for the deploy tool: its default.spec with Inkline's settings."""
    default = os.path.join(tool_dir, "deploy_lib", "default.spec")
    cfg = configparser.ConfigParser(comment_prefixes="#", allow_no_value=True)
    cfg.read(default, encoding="utf-8")
    cfg["app"]["title"] = NAME
    cfg["app"]["project_dir"] = app
    cfg["app"]["input_file"] = os.path.join(app, "main.py")
    cfg["qt"]["modules"] = ",".join(QT_MODULES)
    ios = cfg["ios"]
    ios["wheel_pyside"], ios["wheel_shiboken"] = os.path.abspath(wheel_pyside), os.path.abspath(wheel_shiboken)
    ios["xcframework_path"] = os.path.abspath(xcframework) if xcframework else ""
    ios["bundle_id"], ios["team_id"], ios["version"] = BUNDLE_ID, team, v
    ios["signing_style"] = "Manual"
    spec = os.path.join(app, "pysidedeploy.spec")
    with open(spec, "w", encoding="utf-8") as f:
        cfg.write(f)
    return spec


def tool_dir():
    """PySide6's scripts folder, where pyside6-ios-deploy (ios_deploy.py and deploy_lib/ios) lives."""
    import PySide6
    d = os.path.join(os.path.dirname(PySide6.__file__), "scripts")
    if not os.path.exists(os.path.join(d, "ios_deploy.py")):
        raise SystemExit(f"build.py: no pyside6-ios-deploy in {d} (PySide6 6.12 or newer for macOS has it)")
    return d


def project(app, target, wheel_pyside, wheel_shiboken, xcframework, pkgs, catalog, v, build, team=""):
    """The Xcode project pyside6-ios-deploy writes, with packages_script() in place of its last phase and
    Info.plist completed. Returns (the .xcodeproj, the Python.xcframework it uses)."""
    scripts = tool_dir()
    sys.path.insert(0, scripts)
    from deploy_lib.ios import IOSConfig, pbxproj  # noqa: E402  (PySide6's own deploy tool)
    import ios_deploy  # noqa: E402
    used = {}
    # The tool blanks [qt] modules while reading the spec (6.12.0's Config.__init__ sets modules = []), then finds
    # them from the imports, which would bring in QtPrintSupport (Inkline imports it where Qt can print). The modules
    # Inkline needs on iOS, whatever the imports say:
    IOSConfig._find_pysidemodules = lambda self: list(QT_MODULES)

    def ours(cfg):
        used["xcframework"] = str(cfg.xcframework_path)
        return packages_script(app, pkgs, catalog, os.path.relpath(cfg.xcframework_path, cfg.output_dir))
    if not hasattr(pbxproj, "_packages_script"):
        raise SystemExit("build.py: this pyside6-ios-deploy has no _packages_script phase to replace; see docs/ios.md")
    pbxproj._packages_script = ours
    spec = write_spec(app, wheel_pyside, wheel_shiboken, xcframework, v, team, scripts)
    ios_deploy.main(main_file=None, name=NAME, wheel_pyside=None, wheel_shiboken=None, xcframework_path=None,
                    bundle_id=None, team_id=team or None, app_version=v, config_file=pathlib.Path(spec))
    found = glob.glob(os.path.join(app, "deployment", wheel_target(wheel_pyside), f"{NAME}.xcodeproj"))
    if not found or not os.path.exists(os.path.join(found[0], "project.pbxproj")) or "xcframework" not in used:
        raise SystemExit("build.py: pyside6-ios-deploy made no Xcode project (see its output above)")
    info = os.path.join(os.path.dirname(found[0]), "Info.plist")
    with open(info, "rb") as f:
        base = plistlib.load(f)
    with open(info, "wb") as f:
        plistlib.dump(plist.info_plist(base, v, build), f)
    return found[0], used["xcframework"]


def xcodebuild_command(proj, target, symroot, sign=None):
    """xcodebuild for the app: unsigned (Python's helper signs the frameworks it makes ad hoc), or signed for the
    App Store with sign (signing())."""
    cmd = ["xcodebuild", "-project", proj, "-target", NAME, "-configuration", "Release", "-sdk", TARGETS[target][1],
           "ARCHS=arm64", "ONLY_ACTIVE_ARCH=NO", f"SYMROOT={symroot}"]
    if sign:
        cmd += ["CODE_SIGN_STYLE=Manual", f"DEVELOPMENT_TEAM={sign['team']}", f"CODE_SIGN_IDENTITY={sign['identity']}",
                f"PROVISIONING_PROFILE_SPECIFIER={sign['profile']}"]
        if sign["keychain"]:
            cmd.append(f"OTHER_CODE_SIGN_FLAGS=--keychain {sign['keychain']}")
    else:
        cmd += ["CODE_SIGNING_ALLOWED=NO", "EXPANDED_CODE_SIGN_IDENTITY=-", "DEVELOPMENT_TEAM="]
    return cmd + ["build"]


def built_app(symroot, target):
    return os.path.join(symroot, f"Release-{TARGETS[target][1]}", f"{NAME}.app")


def pack(app_path, target, v, signed):
    os.makedirs(DIST, exist_ok=True)
    out = os.path.join(DIST, outputs(v, target, signed))
    if os.path.exists(out):
        os.remove(out)
    if target == "simulator":
        subprocess.run(["ditto", "-c", "-k", "--keepParent", app_path, out], check=True)
        return out
    payload = os.path.join(os.path.dirname(app_path), "ipa", "Payload")
    shutil.rmtree(os.path.dirname(payload), ignore_errors=True)
    os.makedirs(payload)
    subprocess.run(["ditto", app_path, os.path.join(payload, f"{NAME}.app")], check=True)
    subprocess.run(["ditto", "-c", "-k", "--keepParent", payload, out], check=True)
    return out


def main(argv):
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--target", choices=sorted(TARGETS), required=True)
    p.add_argument("--wheel-pyside", required=True)
    p.add_argument("--wheel-shiboken", required=True)
    p.add_argument("--xcframework")
    p.add_argument("--build", default="1", help="the build number (CFBundleVersion)")
    p.add_argument("--fast", choices=("try", "yes", "no"), default="try")
    a = p.parse_args(argv)
    if sys.platform != "darwin":
        raise SystemExit("build.py: build the iOS app on a Mac with Xcode")
    tag = TARGETS[a.target][0]
    for w in (a.wheel_pyside, a.wheel_shiboken):
        if wheel_target(w) != tag:
            raise SystemExit(f"build.py: {os.path.basename(w)} isn't a {tag} wheel (--target {a.target})")
    py = python_tag(a.wheel_pyside) or ("3.15", "cp315")   # the deploy tool's Python.xcframework is 3.15
    sign = signing() if a.target == "device" else None
    v = version()
    app = stage(a.target)
    pkgs = packages(a.target, py)
    catalog = assets(a.target)
    proj, xcframework = project(app, a.target, a.wheel_pyside, a.wheel_shiboken, a.xcframework, pkgs, catalog, v,
                                a.build, sign["team"] if sign else "")
    status = os.path.join(ROOT, "build", "ios", a.target, "inkline-fast.txt")
    if a.fast == "no":
        said = "no: not asked for (--fast no)"
    else:
        import fast  # packaging/ios/fast.py
        try:
            fast.build(a.target, xcframework, py[0], pkgs)
            said = "yes"
        except (OSError, subprocess.CalledProcessError, RuntimeError) as e:
            if a.fast == "yes":
                raise
            said = f"no: it didn't build ({e})"
            print(f"build.py: inkline_fast left out: {e}")
    with open(status, "w", encoding="utf-8") as f:
        f.write(said + "\n")
    symroot = os.path.join(ROOT, "build", "ios", a.target, "xcbuild")
    subprocess.run(xcodebuild_command(proj, a.target, symroot, sign), check=True)
    app_path = built_app(symroot, a.target)
    if not os.path.isdir(app_path):
        raise SystemExit(f"build.py: xcodebuild made no {app_path}")
    out = pack(app_path, a.target, v, bool(sign))
    print("built", app_path)
    print("built", out)


if __name__ == "__main__":
    main(sys.argv[1:])
