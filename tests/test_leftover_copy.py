"""An Inkline installed for one person with the .run installer (~/.local) comes before one installed for everyone, so
that person's menu and taskbar kept showing the old version's icon. The deb, rpm and Arch packages point it out after
installing, and a system-wide .run install removes the installing person's own copy."""

import os
import subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def read(*parts):
    with open(os.path.join(ROOT, *parts), encoding="utf-8") as f:
        return f.read()


def note_function():
    snip = read("packaging", "leftover-note.sh")
    return snip[snip.index("inkline_leftover_note() {"):]


def user_copy(home):
    """The files a 6.x .run install for one person leaves in their home."""
    local = os.path.join(home, ".local")
    files = ["share/inkline/inkline.py", "share/applications/inkline.desktop", "share/icons/hicolor/scalable/apps/inkline.svg",
             "share/icons/hicolor/48x48/apps/inkline.png", "share/mime/packages/inkline.xml",
             "share/icons/hicolor/scalable/mimetypes/application-x-inkline-project.svg"]
    for f in files:
        path = os.path.join(local, f)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        open(path, "w").close()
    with open(os.path.join(local, "share", "inkline", "uninstall.sh"), "w") as f:
        f.write("#!/bin/sh\n")
    os.makedirs(os.path.join(local, "bin"), exist_ok=True)
    with open(os.path.join(local, "bin", "inkline"), "w") as f:
        f.write(f'#!/bin/sh\nexec python3 "{local}/share/inkline/inkline.py" "$@"\n')
    return local


def test_every_package_has_the_same_note():
    body = note_function()
    assert body in read("packaging", "arch", "inkline.install")
    assert body in read("packaging", "rpm", "inkline.spec")
    assert "leftover-note.sh" in read("packaging", "debian", "build-deb.sh")
    arch = read("packaging", "arch", "inkline.install")
    assert "post_install() { _refresh_icons; inkline_leftover_note; }" in arch
    assert "post_upgrade() { _refresh_icons; inkline_leftover_note; }" in arch
    assert "post_remove() { _refresh_icons; }" in arch   # not after removing


def test_note_names_each_home_with_a_leftover_and_how_to_remove_it(tmp_path):
    old, clean, bare = tmp_path / "ann", tmp_path / "bob", tmp_path / "cat"
    user_copy(str(old))
    clean.mkdir()
    (bare / ".local/share/applications").mkdir(parents=True)
    (bare / ".local/share/applications/inkline.desktop").write_text("")
    out = subprocess.run(["sh", "-c", f"set -e\n{note_function()}inkline_leftover_note"], capture_output=True, text=True,
                         env={**os.environ, "INKLINE_HOMES": f"{old} {clean} {bare}"}, check=True).stdout
    assert f"{old}/.local" in out and f"sh {old}/.local/share/inkline/uninstall.sh" in out
    assert str(clean) not in out
    assert f"{bare}/.local" in out and "rm -f ~/.local/share/applications/inkline.desktop" in out   # no uninstall.sh


def test_note_is_quiet_with_no_leftovers(tmp_path):
    out = subprocess.run(["sh", "-c", f"set -e\n{note_function()}inkline_leftover_note"], capture_output=True, text=True,
                         env={**os.environ, "INKLINE_HOMES": str(tmp_path)}, check=True)
    assert out.stdout == "" and out.returncode == 0


def run_removal(home, uid="1000"):
    stub = read("packaging", "installer-stub.sh")
    func = stub[stub.index("remove_user_copy() {"):stub.index('[ "$MODE" = system ] && remove_user_copy')]
    fake = f'getent() {{ echo "ann:x:1000:1000::{home}:/bin/sh"; }}\n'   # (the test's own home for uid 1000)
    env = {k: v for k, v in os.environ.items() if k != "SUDO_USER"}
    return subprocess.run(["sh", "-c", f"set -eu\n{fake}{func}remove_user_copy"], capture_output=True, text=True,
                          env={**env, "PKEXEC_UID": uid}, check=True).stdout


def test_system_install_removes_the_installers_own_copy(tmp_path):
    local = user_copy(str(tmp_path))
    (tmp_path / ".config/inkline").mkdir(parents=True)
    (tmp_path / ".config/inkline/settings.json").write_text("{}")
    (tmp_path / ".cache").mkdir()
    (tmp_path / ".cache/icon-cache.kcache").write_text("")
    out = run_removal(tmp_path)
    assert "Removed the Inkline installed for you alone" in out
    left = [os.path.relpath(os.path.join(d, f), local) for d, _, fs in os.walk(local) for f in fs]
    assert left == []
    assert (tmp_path / ".config/inkline/settings.json").exists()   # settings stay
    assert not (tmp_path / ".cache/icon-cache.kcache").exists()


def test_system_install_leaves_other_programs_alone(tmp_path):
    (tmp_path / ".local/bin").mkdir(parents=True)
    (tmp_path / ".local/bin/inkline").write_text("#!/bin/sh\necho someone else's inkline\n")
    assert run_removal(tmp_path) == ""   # nothing of Inkline's: nothing said
    assert (tmp_path / ".local/bin/inkline").exists()


def test_root_and_unknown_users_are_skipped(tmp_path):
    user_copy(str(tmp_path))
    assert run_removal(tmp_path, uid="0") == ""
    assert (tmp_path / ".local/share/inkline/inkline.py").exists()
