"""Updates: Inkline asks GitHub for its latest release, says when there's a newer one, and on request downloads
the package for how this copy was installed, checks it against the release's SHA-256 digest, and installs it.

How each copy updates (install_kind):
- windows   (the installer's app; Python frozen by PyInstaller): run the new setup .exe, which closes Inkline.
- windows-portable (the .zip, run from its folder): a running program can't replace its own files, so the new
  .zip is downloaded and its folder opened, to unzip in place of this one.
- macos     (Inkline.app): the universal disk image (Apple silicon and Intel), its app swapped in for this one.
- appimage  ($APPIMAGE): put the new AppImage in place of this one and start it.
- run-user  (the .run installer, for one person): run the new .run, then start Inkline again.
- run-system, deb, rpm, arch (installed for everyone): the same with an administrator password, through pkexec; without
  pkexec, the file is downloaded and its folder opened, with the command to install it.
- android (the APK): say there's an update, and open the release page for the new APK (an app can't install one
  without a permission Inkline doesn't ask for)
- android-play (installed from Google Play): Play updates it, and Play's rules don't let an app send people elsewhere
  for updates, so Inkline doesn't check at all
- ios-appstore (iPhone and iPad: the App Store, or TestFlight): the same as android-play. An iOS app can't install
  anything itself, and the App Store's rules don't let it point people elsewhere for updates: no checks
- flatpak, snap, source: say there's an update, and open the release page (Flatpak and Snap update the app
  themselves).

The .deb and the AppImage come for x86-64 and for ARM64 (Raspberry Pi 4 and 5, ARM laptops); each updates to the
one for the processor it runs on.

The packages say how they were installed in an "install-kind" file next to inkline.py. Nothing is sent but the
request itself (GitHub sees an IP address, as for any web page); the check is made at most once a day, and only
if the person said yes to checking when Inkline first asked.
"""

import hashlib
import json
import os
import platform as _platform
import re
import shutil
import subprocess
import sys
import tempfile
import time

REPO = "Gshoe2006/inkline"
API = f"https://api.github.com/repos/{REPO}/releases/latest"
PAGE = f"https://github.com/{REPO}/releases/latest"
DAY = 24 * 3600
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INSTALL_KINDS = ("windows", "windows-portable", "macos", "appimage", "run-user", "run-system", "deb", "rpm", "arch",
                 "flatpak", "snap", "android", "android-play", "ios-appstore", "source")
NEEDS_ADMIN = ("run-system", "deb", "rpm", "arch")


def android_installer():
    """The package that installed this Android app ("com.android.vending" for Google Play), or "" (an APK opened
    from a download, or Android can't say)."""
    try:
        from jnius import autoclass
        try:
            activity = autoclass("org.kivy.android.PythonActivity").mActivity
        except Exception:
            activity = autoclass("org.qtproject.qt.android.QtNative").activity()
        pm, name = activity.getPackageManager(), activity.getPackageName()
        if autoclass("android.os.Build$VERSION").SDK_INT >= 30:
            return pm.getInstallSourceInfo(name).getInstallingPackageName() or ""
        return pm.getInstallerPackageName(name) or ""
    except Exception:   # no pyjnius (a test, the desktop), or Android refused: treat it as a downloaded APK
        return ""


PLAY_STORE = "com.android.vending"


def install_kind(env=None, frozen=None, root=ROOT, platform=None, installer=None):
    """How this copy of Inkline was installed (one of INSTALL_KINDS)."""
    env = os.environ if env is None else env
    frozen = getattr(sys, "frozen", False) if frozen is None else frozen
    platform = platform or sys.platform
    if platform == "android":
        installer = android_installer() if installer is None else installer
        return "android-play" if installer == PLAY_STORE else "android"
    if platform == "ios":   # (Python 3.13+ on iOS; there is no other way onto an iPhone or iPad)
        return "ios-appstore"
    if frozen and os.name == "nt" or frozen == "windows":   # the portable .zip has a "portable" file beside Inkline.exe
        exe_dir = os.path.dirname(os.path.abspath(sys.executable))
        return "windows-portable" if os.path.exists(os.path.join(exe_dir, "portable")) else "windows"
    if frozen == "windows-portable":
        return "windows-portable"
    if frozen and platform == "darwin" or frozen == "macos":   # Inkline.app, built by packaging/macos/build.py
        return "macos"
    if env.get("APPIMAGE"):
        return "appimage"
    if env.get("FLATPAK_ID") or os.path.exists("/.flatpak-info") and root.startswith("/app/"):
        return "flatpak"
    if env.get("SNAP_NAME") == "inkline" or env.get("SNAP") and root.startswith(env["SNAP"]):
        return "snap"
    try:
        with open(os.path.join(root, "install-kind"), encoding="utf-8") as f:
            kind = f.read().strip()
        if kind in INSTALL_KINDS:
            return kind
    except OSError:
        pass
    return "source"


def parse_version(text):
    """(5, 4, 0) from "5.4.0" or "v5.4.0"; () for anything else."""
    m = re.match(r"v?(\d+)\.(\d+)\.(\d+)$", (text or "").strip())
    return tuple(int(x) for x in m.groups()) if m else ()


def newer(latest, current):
    a, b = parse_version(latest), parse_version(current)
    return bool(a and b and a > b)


def machine(name=None):
    """"arm64" on an ARM64 processor, else "x86_64" (what the Linux packages are built for)."""
    name = (name if name is not None else _platform.machine()).lower()
    return "arm64" if name in ("aarch64", "arm64", "armv8l", "armv8b") else "x86_64"


def asset_name(kind, version, arch=None):
    """The release file for a kind of install, or None for those that don't update themselves. arch is "x86_64" or
    "arm64" (this processor's, by default): the .deb and AppImage come for both."""
    arm = (arch or machine()) == "arm64"
    return {"windows": f"inkline-{version}-windows-setup.exe",
            "windows-portable": f"inkline-{version}-windows-portable.zip",
            "macos": f"inkline-{version}-macos.dmg",   # universal: Apple silicon and Intel
            "appimage": f"inkline-{version}-{'aarch64' if arm else 'x86_64'}.AppImage",
            "run-user": f"inkline-{version}.run", "run-system": f"inkline-{version}.run",
            "deb": f"inkline_{version}-1_{'arm64' if arm else 'amd64'}.deb",
            "rpm": f"inkline-{version}-1.{'aarch64' if arm else 'x86_64'}.rpm",
            "arch": f"inkline-{version}-1-any.pkg.tar.zst"}.get(kind)


# where Linux distributions keep their certificate authorities: a Python with its own OpenSSL (the AppImage's) looks
# only in /etc/ssl, so on Fedora or openSUSE it would trust nothing
CA_BUNDLES = ("/etc/ssl/certs/ca-certificates.crt", "/etc/pki/tls/certs/ca-bundle.crt",
              "/etc/pki/ca-trust/extracted/pem/tls-ca-bundle.pem", "/etc/ssl/ca-bundle.pem", "/etc/ssl/cert.pem")


def tls_context(bundles=CA_BUNDLES):
    """A verifying HTTPS context; if the default one knows no certificate authorities, the system's bundle."""
    import ssl   # here, not at the top: ssl and urllib cost start-up time, and most starts never go online
    ctx = ssl.create_default_context()
    if os.name != "nt" and not ctx.cert_store_stats().get("x509_ca"):
        for path in bundles:
            if os.path.exists(path):
                try:
                    ctx.load_verify_locations(cafile=path)
                    break
                except (OSError, ssl.SSLError):
                    continue
    return ctx


def _open(req, timeout):
    import urllib.request
    return urllib.request.urlopen(req, timeout=timeout, context=tls_context())


def fetch_latest(timeout=10, opener=None):
    """The latest release, from GitHub's API: {version, notes, page, assets: {name: (url, sha256, size)}}.
    Raises OSError (or ValueError for an answer that isn't a release)."""
    import urllib.request
    req = urllib.request.Request(API, headers={"Accept": "application/vnd.github+json",
                                               "User-Agent": "Inkline-update-check"})
    with (opener or _open)(req, timeout=timeout) as r:
        data = json.loads(r.read().decode("utf-8"))
    version = str(data.get("tag_name", "")).lstrip("v")
    if not parse_version(version):
        raise ValueError("not a release")
    assets = {}
    for a in data.get("assets", []):
        digest = str(a.get("digest") or "")
        assets[a.get("name")] = (a.get("browser_download_url"), digest.split(":", 1)[1] if digest.startswith("sha256:")
                                 else "", int(a.get("size") or 0))
    return {"version": version, "notes": data.get("body") or "", "page": data.get("html_url") or PAGE,
            "assets": assets}


def due(prefs, now=None):
    """Whether to check now: the person agreed, and the last check was a day ago or more."""
    now = time.time() if now is None else now
    return prefs.get("update_check") is True and now - float(prefs.get("update_checked", 0) or 0) >= DAY


def worth_offering(release, current, prefs):
    """Whether to tell the person about a release: newer than this copy, and not a version they chose to skip."""
    return bool(release) and newer(release["version"], current) and prefs.get("update_skip") != release["version"]


def download(url, sha256, dest_dir=None, progress=None, cancelled=None, opener=None, timeout=30):
    """The file at url, saved in dest_dir (a new temporary folder by default), checked against its SHA-256.
    progress(done, total) is called as it comes; cancelled() returning True stops it (None is returned).
    Raises OSError if it can't be fetched or doesn't match."""
    own = dest_dir is None
    dest_dir = dest_dir or tempfile.mkdtemp(prefix=DOWNLOAD_PREFIX)
    try:
        path = _download(url, sha256, dest_dir, progress, cancelled, opener, timeout)
    except BaseException:
        if own:   # a failed download leaves nothing behind
            shutil.rmtree(dest_dir, ignore_errors=True)
        raise
    if path is None and own:   # cancelled
        shutil.rmtree(dest_dir, ignore_errors=True)
    return path


DOWNLOAD_PREFIX = "inkline-update-"   # each download's temporary folder: tempfile's folder/inkline-update-XXXX
KEEP_MANUAL = 7 * DAY   # a download the person installs themselves (a .deb, the portable .zip) is kept this long


def clean_download(path):
    """Remove a downloaded update's temporary folder, once it's installed (or failed to)."""
    folder = os.path.dirname(path or "")
    if os.path.basename(folder).startswith(DOWNLOAD_PREFIX):
        shutil.rmtree(folder, ignore_errors=True)


def clean_stale_downloads(kind, now=None, tmp=None):
    """At start: remove the temporary folders earlier downloads left (the Windows installer can't delete its own
    folder while it runs; a closed Inkline can't tidy up). Those the person installs themselves (install_steps says
    "manual") are kept for KEEP_MANUAL first. Returns the folders removed."""
    now = time.time() if now is None else now
    tmp = tmp or tempfile.gettempdir()
    keep = KEEP_MANUAL if install_steps(kind, "")[1] == "manual" else 0
    gone = []
    try:
        names = os.listdir(tmp)
    except OSError:
        return gone
    for name in names:
        folder = os.path.join(tmp, name)
        if not name.startswith(DOWNLOAD_PREFIX) or not os.path.isdir(folder) or os.path.islink(folder):
            continue
        try:
            age = now - os.path.getmtime(folder)
        except OSError:
            continue
        if age >= keep:
            shutil.rmtree(folder, ignore_errors=True)
            gone.append(folder)
    return gone


def _download(url, sha256, dest_dir, progress, cancelled, opener, timeout):
    path = os.path.join(dest_dir, os.path.basename(url.split("?", 1)[0]))
    import urllib.request
    req = urllib.request.Request(url, headers={"User-Agent": "Inkline-update-check"})
    h = hashlib.sha256()
    with (opener or _open)(req, timeout=timeout) as r, open(path, "wb") as f:
        total = int(r.headers.get("Content-Length") or 0) if hasattr(r, "headers") else 0
        done = 0
        while True:
            if cancelled and cancelled():
                f.close()
                os.remove(path)
                return None
            chunk = r.read(256 * 1024)
            if not chunk:
                break
            f.write(chunk)
            h.update(chunk)
            done += len(chunk)
            if progress:
                progress(done, total)
    if not sha256:
        os.remove(path)
        raise OSError("the release didn't say what the download should contain (no SHA-256)")
    if h.hexdigest() != sha256.lower():
        os.remove(path)
        raise OSError("the download didn't match the release (its SHA-256 differs); nothing was installed")
    return path


def install_steps(kind, path, env=None):
    """What installing the downloaded file takes: (command to run or None, what to do after: "quit", "restart" or
    "replace"). For an AppImage the file is moved into place instead of run."""
    env = os.environ if env is None else env
    if kind == "windows":
        return [path, "/SILENT", "/SUPPRESSMSGBOXES", "/NORESTART"], "quit"
    if kind == "windows-portable":
        return None, "manual"
    if kind == "appimage":
        return None, "replace"
    if kind == "macos":   # the new Inkline.app from the disk image, in place of this one
        return ["sh", "-c", MAC_SWAP, "inkline-update", path, app_bundle(env)], "restart"
    if kind == "run-user":
        return ["sh", path], "restart"
    admin = shutil.which("pkexec", path=env.get("PATH"))
    if not admin:
        return None, "manual"
    if kind == "run-system":
        return [admin, "sh", path, "--system"], "restart"
    if kind == "deb":
        apt = shutil.which("apt", path=env.get("PATH")) or "apt"
        return [admin, apt, "install", "-y", path], "restart"
    if kind == "rpm":   # Fedora's dnf, else openSUSE's zypper (the package isn't signed: it's checked by its SHA-256)
        dnf = shutil.which("dnf", path=env.get("PATH"))
        if dnf:
            return [admin, dnf, "install", "-y", path], "restart"
        zypper = shutil.which("zypper", path=env.get("PATH"))
        if zypper:
            return [admin, zypper, "--non-interactive", "install", "--allow-unsigned-rpm", path], "restart"
        return None, "manual"
    if kind == "arch":
        pacman = shutil.which("pacman", path=env.get("PATH")) or "pacman"
        return [admin, pacman, "-U", "--noconfirm", path], "restart"
    return None, "manual"


# mount the disk image, copy its app beside this one, swap them, unmount (the running copy keeps going until it quits)
MAC_SWAP = ('set -e; dmg="$1"; app="$2"; mnt=$(mktemp -d); hdiutil attach -nobrowse -quiet -mountpoint "$mnt" "$dmg"; '
            'trap \'hdiutil detach -quiet "$mnt" || true\' EXIT; rm -rf "$app.new"; ditto "$mnt/Inkline.app" "$app.new"; '
            'rm -rf "$app.old"; mv "$app" "$app.old"; mv "$app.new" "$app"; rm -rf "$app.old"')


def app_bundle(env=None, executable=None):
    """The Inkline.app this copy runs from (…/Inkline.app/Contents/MacOS/Inkline), or /Applications/Inkline.app."""
    exe = executable or sys.executable
    parts = os.path.abspath(exe).split(os.sep)
    for i in range(len(parts) - 1, 0, -1):
        if parts[i].endswith(".app"):
            return os.sep.join(parts[:i + 1]) or os.sep
    return "/Applications/Inkline.app"


def manual_command(kind, path):
    """The command to type, where Inkline can't install for the person."""
    return {"deb": f"sudo apt install {path}", "arch": f"sudo pacman -U {path}",
            "rpm": f"sudo dnf install {path}   (openSUSE: sudo zypper install --allow-unsigned-rpm {path})",
            "run-system": f"sudo sh {path} --system"}.get(kind, "")


def replace_appimage(new_path, env=None):
    """Put the downloaded AppImage where this one is ($APPIMAGE), executable; returns that path."""
    env = os.environ if env is None else env
    target = env["APPIMAGE"]
    os.chmod(new_path, 0o755)
    staged = target + ".new"
    shutil.copyfile(new_path, staged)
    os.chmod(staged, 0o755)
    os.replace(staged, target)   # the running copy stays mapped until it exits
    return target


def relaunch_command(kind, env=None):
    """How to start the updated Inkline."""
    env = os.environ if env is None else env
    if kind == "appimage":
        return [env["APPIMAGE"]]
    if kind == "macos":
        return ["open", "-n", app_bundle(env)]
    if kind == "run-user":
        return [os.path.expanduser("~/.local/bin/inkline")]
    if kind == "run-system":
        return ["/usr/local/bin/inkline"]
    return ["inkline"]


def run(cmd):
    """Run an install step and wait for it: (ok, its output)."""
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
    except (OSError, subprocess.SubprocessError) as e:
        return False, str(e)
    return p.returncode == 0, (p.stdout + p.stderr).strip()[-2000:]
