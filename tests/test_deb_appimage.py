"""The Debian/Ubuntu package and the AppImage: built the same way as the other packages, and released with them."""

import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _read(*p):
    with open(os.path.join(ROOT, *p), encoding="utf-8") as f:
        return f.read()


def test_the_deb_carries_the_same_pyside6_as_the_flatpak():
    flatpak = _read("packaging", "flatpak", "io.github.gshoe2006.Inkline.yml")
    deb = _read("packaging", "debian", "build-deb.sh")
    for wheel in ("pyside6_essentials-6.12.0", "shiboken6-6.12.0"):
        url, sha = re.search(rf"url: (\S*{wheel}\S*)\s+sha256: (\w+)", flatpak).groups()
        assert f"{url} {sha}" in deb                    # same file, same checksum: update both together


def test_the_deb_installs_like_the_other_packages():
    deb = _read("packaging", "debian", "build-deb.sh")
    for path in ("usr/share/applications/inkline.desktop", "usr/share/mime/packages/inkline.xml",
                 "usr/share/icons/hicolor/scalable/apps/inkline.svg", "CHANGELOG.md", "usr/bin/inkline"):
        assert path in deb
    assert 'PYTHONPATH="/usr/lib/inkline/vendor' in deb and "python3-numpy" in deb
    assert "DEBIAN/prerm" in deb                         # removes Python's caches, so uninstalling leaves nothing


def test_the_appimage_runs_on_its_own_python_and_declares_its_file_type():
    ai = _read("packaging", "appimage", "build-appimage.sh")
    assert 'exec "$HERE/usr/python/bin/python3" "$HERE/usr/share/inkline/inkline.py" "$@"' in ai
    assert "unset PYTHONPATH PYTHONHOME" in ai and "PYTHONNOUSERSITE=1" in ai
    assert "usr/share/mime/packages/io.github.gshoe2006.Inkline.xml" in ai and "Exec=inkline %f" in ai
    assert "--no-bin" in ai                              # uv leaves the builder's ~/.local/bin alone
    for script in (("debian", "build-deb.sh"), ("appimage", "build-appimage.sh")):
        assert os.access(os.path.join(ROOT, "packaging", *script), os.X_OK)


def test_every_release_has_all_sixteen_packages():
    wf = _read(".github", "workflows", "release.yml")
    assert "sh packaging/debian/build-deb.sh ${{ matrix.arch }}" in wf and "sh packaging/appimage/build-appimage.sh" in wf
    assert "sh packaging/rpm/build-rpm.sh ${{ matrix.arch }}" in wf and "{ arch: aarch64, runner: ubuntu-24.04-arm }" in wf and "snapcore/action-build@v1" in wf
    assert "python packaging/windows/build.py" in wf and '"$PY" packaging/macos/build.py --arch ${{ matrix.arch }}' in wf
    needs = ("needs: [check, selftest, run-and-arch, flatpak, deb, appimage, rpm, rpm-opensuse, snap, windows, "
             "windows-check, macos, macos-check, macos-status]")
    assert wf.count(needs) == 2                                              # the release, and a test build's summary
    for name in ("run-and-arch", "flatpak", "deb-${{ matrix.arch }}", "appimage-${{ matrix.arch }}", "rpm-${{ matrix.arch }}",
                 "snap-${{ matrix.arch }}", "windows", "macos-${{ matrix.arch }}"):
        assert f"name: pkg-{name}\n" in wf, name                           # each kept for the release (pkg-*)
    for arch, runner in (("arm64", "ubuntu-24.04-arm"), ("aarch64", "ubuntu-24.04-arm"), ("intel", "macos-15-intel"),
                         ("universal", "macos-15")):
        assert f"{{ arch: {arch}, runner: {runner} }}" in wf, (arch, runner)
    assert "{ arch: arm64, runner: macos-15 }" not in wf   # one Apple silicon job (the universal app), not two
    assert "pattern: pkg-*" in wf and "WANT=13" in wf and 'test "$SNAPS" = 2' in wf   # 13 + 2 snaps
    assert 'check_selftest.py "selftest/macos-$d" --install-kind macos' in wf and "intel universal rosetta" in wf
    assert "check_selftest.py windows-selftest/portable --install-kind windows-portable" in wf
    assert "check_selftest.py rpm-selftest --install-kind rpm" in wf and "container: opensuse/tumbleweed" in wf
    assert '--install-kind snap' in wf


def test_the_windows_installer_registers_the_app_and_its_file_type():
    import importlib.util
    iss = _read("packaging", "windows", "inkline.iss")
    assert "OutputBaseFilename=inkline-{#VERSION}-windows-setup" in iss and "ChangesAssociations=yes" in iss
    assert 'Subkey: "Software\\Classes\\.inkline"' in iss and '""{app}\\Inkline.exe"" ""%1""' in iss
    assert "PrivilegesRequired=lowest" in iss                                # no administrator needed
    spec = importlib.util.spec_from_file_location("win_build", os.path.join(ROOT, "packaging", "windows", "build.py"))
    build = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(build)
    import struct
    import tempfile
    out = os.path.join(tempfile.mkdtemp(), "i.ico")
    build.make_ico(out)
    with open(out, "rb") as f:
        reserved, kind, count = struct.unpack("<HHH", f.read(6))
    assert (reserved, kind) == (0, 1) and count >= 5                         # a real icon with several sizes


def test_a_snap_store_outage_doesnt_hold_up_the_release():
    """The snap store, which building a snap needs, was unreachable from GitHub's runners for hours (7.0.0, 7.1.0):
    the release then goes out with the other 14 packages, and snap-release.yml adds the snaps later."""
    wf = _read(".github", "workflows", "release.yml")
    snap = wf[wf.index("\n  snap:\n"):wf.index("\n  windows:\n")]
    assert "continue-on-error: true" in snap and "fail-fast: false" in snap   # the run passes; one arch doesn't cancel the other
    release = wf[wf.index("\n  release:\n"):wf.index("\n  test-build-done:\n")]
    for job in ("selftest", "run-and-arch", "flatpak", "deb", "appimage", "rpm", "rpm-opensuse", "windows", "windows-check",
                "macos-status"):
        assert f"needs.{job}.result == 'success'" in release, job          # everything else must still pass
    # the Macs: built and checked, or GitHub had no machine for them (test_stores.py)
    assert "(needs.macos-status.outputs.macs == 'built' && needs.macos-check.result == 'success')" in release
    assert "!cancelled()" in release and "needs.snap.result == 'failure'" in release
    assert "grep -vc '\\.snap$')\" = \"$WANT\"" in release and "Add the snaps to a release" in release
    later = _read(".github", "workflows", "snap-release.yml")
    assert "workflow_dispatch" in later and "snapcore/action-build@v1" in later and "--install-kind snap" in later
    assert 'gh release upload "$V" "$NAME" --clobber' in later and "ref: ${{ steps.release.outputs.version }}" in later
    assert 'NAME="inkline_${V}_${{ matrix.arch }}.snap"' in later        # the name the release would have given it
    assert '-ef "$NAME" ] || cp' in later   # snapcraft already gives it that name: copying it onto itself failed


def test_the_release_can_go_out_without_the_flatpak_only_when_asked():
    """Flathub served its Rust extension broken for hours (7.4.0): a run started by hand with skip_flatpak publishes
    without the .flatpak and says so in the notes. Never automatic: a Flatpak that fails still stops the release."""
    wf = _read(".github", "workflows", "release.yml")
    assert "skip_flatpak:" in wf[:wf.index("\njobs:\n")]
    flatpak = wf[wf.index("\n  flatpak:\n"):wf.index("\n  deb:\n")]
    assert "inputs.skip_flatpak != true" in flatpak
    release = wf[wf.index("\n  release:\n"):wf.index("\n  test-build-done:\n")]
    assert "(inputs.skip_flatpak == true && needs.flatpak.result == 'skipped')" in release
    assert "needs.flatpak.result == 'failure'" not in release
    assert "WANT=$((WANT - 1))" in release and "No Flatpak in this release." in release
    assert "Add the Flatpak to a release" in release
    later = _read(".github", "workflows", "flatpak-release.yml")
    assert "workflow_dispatch" in later and "sh packaging/flatpak/build.sh --bundle" in later
    assert "fast_module_status()" in later                                 # the same check of the Rust module
    assert 'gh release upload "$V" "dist/inkline-$V.flatpak" --clobber' in later
    assert "ref: ${{ steps.release.outputs.version }}" in later


def _apt_script(tmp_path, fails):
    """packaging/apt_install.sh run with a sudo that runs its command, an apt-get whose install fails the first
    `fails` times, and a sleep that doesn't wait. Returns (exit code, log lines, sources left)."""
    import subprocess
    bins = tmp_path / "bin"
    bins.mkdir(parents=True)
    (bins / "sudo").write_text('#!/bin/sh\nexec env "$@"\n')   # (sudo takes VAR=value first, as env does)
    (bins / "apt-get").write_text('#!/bin/sh\necho "apt-get $*" >> "$LOG"\ncase "$1" in update) exit 0;; esac\n'
                                  'n=$(grep -c "apt-get install" "$LOG"); [ "$n" -gt "$FAILS" ] || exit 100\n')
    (bins / "sleep").write_text('#!/bin/sh\necho "slept $1" >> "$LOG"\n')
    for f in ("sudo", "apt-get", "sleep"):
        (bins / f).chmod(0o755)
    src = tmp_path / "sources"   # the runner's apt sources: Microsoft's is taken out, Ubuntu's kept
    src.mkdir()
    (src / "microsoft-prod.list").write_text("deb https://packages.microsoft.com/ubuntu/24.04/prod noble main\n")
    (src / "ubuntu.sources").write_text("URIs: http://azure.archive.ubuntu.com/ubuntu/\n")
    log = tmp_path / "log"
    log.write_text("")
    env = dict(os.environ, PATH=f"{bins}:{os.environ['PATH']}", LOG=str(log), FAILS=str(fails), APT_SOURCES=str(src))
    r = subprocess.run(["sh", os.path.join(ROOT, "packaging", "apt_install.sh"), "--no-install-recommends", "poppler-utils"],
                       env=env, capture_output=True, text=True)
    return r.returncode, log.read_text().splitlines(), sorted(p.name for p in src.iterdir())


def test_apt_installs_try_again_when_apt_fails(tmp_path):
    """One runner's apt-get update printed nothing and then no package could be found (7.4.0's first release run):
    every workflow installs through packaging/apt_install.sh, which updates and installs again, up to 3 times."""
    code, log, left = _apt_script(tmp_path / "a", fails=2)
    assert code == 0 and left == ["ubuntu.sources"]
    assert log.count("apt-get update") == 3 and log.count("apt-get install -y --no-install-recommends poppler-utils") == 3
    assert [l for l in log if l.startswith("slept")] == ["slept 30", "slept 60"]
    code, log, _left = _apt_script(tmp_path / "b", fails=5)
    assert code == 1 and log.count("apt-get update") == 3 and "slept 90" not in log   # gives up after the third


def test_every_workflow_installs_with_the_apt_script():
    import glob
    for path in glob.glob(os.path.join(ROOT, ".github", "workflows", "*.yml")):
        flow = open(path, encoding="utf-8").read()
        assert "apt-get" not in flow, path   # (a bare apt-get would fail on the first hiccup)
        if "apt_install.sh" in flow and "ref: ${{ steps.release.outputs.version }}" in flow:   # an older tag lacks it
            assert "sh main-tools/packaging/apt_install.sh" in flow and "path: main-tools" in flow, path


def test_the_opensuse_check_tries_again_when_opensuse_doesnt_answer(tmp_path):
    """openSUSE's download server at times doesn't answer (7.2.1's first try failed so): the job's zypper steps refresh
    and try again, up to ZYPPER_TRIES times. After half of them the repositories come from openSUSE's own server
    instead of its CDN, whose mirrors can lack a new snapshot's files (8.2.0). When every try fails, the check is
    skipped with a warning (reachable=false) rather than holding up the release. The step's own script, run with a
    zypper that fails a given number of times and a sleep that doesn't wait."""
    import re
    import subprocess
    import textwrap
    wf = _read(".github", "workflows", "release.yml")   # (read as text: CI has no YAML module)
    job = wf[wf.index("\n  rpm-opensuse:\n"):wf.index("\n  snap:\n")]
    tries = int(re.search(r"ZYPPER_TRIES: (\d+)", job).group(1))
    step = job[job.index("- name: Install tools"):]
    body = step[step.index("run: |\n") + len("run: |\n"):]
    lines = []
    for line in body.splitlines():
        if line.strip() and not line.startswith(" " * 10):   # the block ends where its indent does
            break
        lines.append(line)
    script = textwrap.dedent("\n".join(lines))
    bins = tmp_path / "bin"
    bins.mkdir()
    (bins / "zypper").write_text('#!/bin/sh\necho "$@" >> "$LOG"\ncase "$*" in *refresh*) exit 0;; esac\n'
                                 'n=$(grep -c install "$LOG"); [ "$n" -gt "$FAILS" ] || exit 104\n')
    (bins / "sleep").write_text("#!/bin/sh\necho slept $1 >> \"$LOG\"\n")
    for f in ("zypper", "sleep"):
        (bins / f).chmod(0o755)
    repos = tmp_path / "repos.d"   # the container's repository files: moved to openSUSE's CDN first (7.3.0)
    repos.mkdir()
    (repos / "repo-oss.repo").write_text("[repo-oss]\nbaseurl=http://download.opensuse.org/tumbleweed/repo/oss/\n")
    switch = tries // 2   # failed tries on the CDN before openSUSE's own server
    cdn = "[repo-oss]\nbaseurl=https://cdn.opensuse.org/tumbleweed/repo/oss/\n"
    own = "[repo-oss]\nbaseurl=https://downloadcontent.opensuse.org/tumbleweed/repo/oss/\n"
    for fails, reachable, repo in ((switch - 1, True, cdn), (switch, True, own), (tries, False, own)):
        (repos / "repo-oss.repo").write_text("[repo-oss]\nbaseurl=http://download.opensuse.org/tumbleweed/repo/oss/\n")
        log = tmp_path / f"log{fails}"
        out = tmp_path / f"out{fails}"
        env = {"PATH": f"{bins}:/usr/bin:/bin", "LOG": str(log), "FAILS": str(fails), "ZYPPER_TRIES": str(tries),
               "ZYPP_REPOS": str(repos), "GITHUB_OUTPUT": str(out)}
        r = subprocess.run(["bash", "-e", "-c", script], env=env, capture_output=True, text=True)
        assert r.returncode == 0, r.stdout + r.stderr   # (the release isn't held up either way)
        assert out.read_text() == f"reachable={'true' if reachable else 'false'}\n"
        assert log.read_text().count("install") == (fails + 1 if reachable else tries)
        assert (repos / "repo-oss.repo").read_text() == repo
        assert ("own server" in r.stdout) == (repo == own)
        assert ("wasn't checked" in r.stdout) == (not reachable)
        assert log.read_text().count("slept") == min(fails, tries - 1)
    job_text = job[:job.index("    steps:")]
    assert "checked: ${{ steps.tools.outputs.reachable != 'false' }}" in job_text
    later = step[step.index("- uses: actions/checkout@v7"):]
    assert later.count("if: steps.tools.outputs.reachable != 'false'") == 3   # checkout, download, install and test
    assert "needs.rpm-opensuse.outputs.checked" in wf[wf.index("\n  release:\n"):]


def test_the_self_test_runs_the_tests_on_every_core():
    """One after another the tests took 30 to 45 minutes on GitHub, and a slow runner went past the job's limit
    (December 2026): they run on all the runner's cores, with pytest-xdist installed for it."""
    flow = _read(".github", "workflows", "selftest.yml")
    step = flow[flow.index("- name: Test the 3.0 engine"):flow.index("- name: Run the self-test")]
    assert "pip install --disable-pip-version-check pytest pytest-xdist" in step
    assert "python -m pytest -q -n auto tests" in step
