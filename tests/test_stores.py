"""packaging/stores/make_manifests.py: what each app store needs for a release (docs/publishing.md)."""
import importlib.util
import io
import json
import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
spec = importlib.util.spec_from_file_location("make_manifests", os.path.join(ROOT, "packaging", "stores", "make_manifests.py"))
mm = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mm)

V = "6.1.0"
DIGESTS = {f"inkline-{V}-windows-setup.exe": "ab" * 32, f"inkline-{V}-macos.dmg": "cd" * 32}


def test_every_store_gets_its_files(tmp_path):
    files = mm.write_all(str(tmp_path), V, "f" * 40, DIGESTS, "ef" * 32)
    assert files == ["aur/.SRCINFO", "aur/PKGBUILD", "aur/inkline.install", "flathub/io.github.gshoe2006.Inkline.yml", "homebrew/inkline.rb",
                     "winget/Gshoe2006.Inkline.installer.yaml", "winget/Gshoe2006.Inkline.locale.en-US.yaml",
                     "winget/Gshoe2006.Inkline.yaml"]
    read = lambda rel: (tmp_path / rel).read_text(encoding="utf-8")
    inst = read("winget/Gshoe2006.Inkline.installer.yaml")
    assert f"InstallerSha256: {'AB' * 32}" in inst and f"/releases/download/{V}/inkline-{V}-windows-setup.exe" in inst
    assert "InstallerType: inno" in inst and "Scope: user" in inst
    assert "License: GPL-3.0-or-later" in read("winget/Gshoe2006.Inkline.locale.en-US.yaml")
    cask = read("homebrew/inkline.rb")
    assert f'version "{V}"' in cask and f'sha256 "{"cd" * 32}"' in cask and "-macos.dmg" in cask
    assert 'depends_on macos: ">= :sonoma"' in cask and 'app "Inkline.app"' in cask
    pkg = read("aur/PKGBUILD")
    assert f"pkgver={V}" in pkg and f"sha256sums=('{'ef' * 32}')" in pkg and "depends=('python' 'pyside6' 'python-numpy')" in pkg
    assert f"sha256sums = {'ef' * 32}" in read("aur/.SRCINFO") and f"pkgver = {V}" in read("aur/.SRCINFO")
    fh = read("flathub/io.github.gshoe2006.Inkline.yml")
    assert f"tag: {V}\n" in fh and f"commit: {'f' * 40}" in fh and "tag: 3.4.2" not in fh


def test_the_checksums_come_from_the_release():
    seen = []

    def opener(req, timeout=30):
        seen.append(req.full_url)
        if "api.github.com" in req.full_url:
            body = json.dumps({"assets": [{"name": n, "digest": f"sha256:{d}"} for n, d in DIGESTS.items()] +
                              [{"name": "x.txt", "digest": None}]}).encode()
        else:
            body = b"tarball bytes"
        return io.BytesIO(body)
    assert mm.release_digests(V, opener=opener) == DIGESTS
    import hashlib
    assert mm.tarball_digest(V, opener=opener) == hashlib.sha256(b"tarball bytes").hexdigest()
    assert seen == [f"https://api.github.com/repos/Gshoe2006/inkline/releases/tags/{V}", mm.tarball_url(V)]


def test_the_release_lookup_signs_in_with_the_workflows_token(monkeypatch):
    """Unsigned calls share GitHub's limit across the runners: 7.4.0's lookup was refused (HTTP 403)."""
    headers = []

    def opener(req, timeout=30):
        headers.append(req.get_header("Authorization"))
        return io.BytesIO(b'{"assets": []}')
    monkeypatch.setenv("GH_TOKEN", "t0ken")
    mm.release_digests(V, opener=opener)
    monkeypatch.delenv("GH_TOKEN")
    mm.release_digests(V, opener=opener)
    assert headers == ["Bearer t0ken", None]
    flow = open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".github", "workflows",
                             "stores.yml"), encoding="utf-8").read()
    assert "GH_TOKEN: ${{ github.token }}" in flow


def test_a_release_without_a_digest_is_refused(tmp_path):
    with pytest.raises(SystemExit):
        mm.write_all(str(tmp_path), V, "f" * 40, {}, "ef" * 32)


def test_ci_writes_them_after_each_release():
    flow = open(os.path.join(ROOT, ".github", "workflows", "stores.yml"), encoding="utf-8").read()
    assert "workflows: [Release]" in flow and "make_manifests.py" in flow and "name: store-manifests" in flow
    guide = open(os.path.join(ROOT, "docs", "publishing.md"), encoding="utf-8").read()
    for store in ("Flathub", "winget", "Homebrew", "AUR", "Google Play"):
        assert f"## {store}" in guide


def _flatpak_manifest():
    with open(mm.FLATPAK_MANIFEST, encoding="utf-8") as f:
        return f.read()


def test_the_winget_manifests_are_valid_yaml_with_both_scopes():
    yaml = pytest.importorskip("yaml")
    files = {k: yaml.safe_load(v) for k, v in mm.winget(V, "ab" * 32).items()}
    loc = files["Gshoe2006.Inkline.locale.en-US.yaml"]
    assert loc["Description"] == mm.DESCRIPTION and loc["ShortDescription"] == mm.SUMMARY   # ": " needs quoting
    assert len(loc["ShortDescription"]) <= 256 and loc["License"] == "GPL-3.0-or-later"
    inst = files["Gshoe2006.Inkline.installer.yaml"]
    for f in files.values():
        assert f["PackageIdentifier"] == "Gshoe2006.Inkline" and f["PackageVersion"] == V
        assert f["ManifestVersion"] == mm.WINGET_SCHEMA
    assert inst["InstallerType"] == "inno" and inst["UpgradeBehavior"] == "install"
    assert [(i["Scope"], i["InstallerSwitches"]["Custom"]) for i in inst["Installers"]] == \
        [("user", "/CURRENTUSER"), ("machine", "/ALLUSERS")]
    assert {i["InstallerSha256"] for i in inst["Installers"]} == {"AB" * 32}
    # winget finds an Inkline installed without it by Inno Setup's uninstall key, made from the installer's AppId
    iss = open(os.path.join(ROOT, "packaging", "windows", "inkline.iss"), encoding="utf-8").read()
    app_id = iss.split("AppId={", 1)[1].split("\n", 1)[0]
    assert inst["ProductCode"] == f"{app_id}_is1" == "{6F1B7F0A-3C2E-4E9B-9C55-1D2B7A4E8C31}_is1"
    assert "PrivilegesRequiredOverridesAllowed=commandline dialog" in iss   # /ALLUSERS and /CURRENTUSER work


def test_the_cask_passes_brews_rules():
    cask = mm.homebrew(V, "cd" * 32)
    desc = cask.split('desc "', 1)[1].split('"', 1)[0]
    assert len(desc) <= 80 and not desc.endswith(".") and not desc.lower().startswith(("inkline", "a ", "an "))
    assert 'depends_on macos: ">= :sonoma"' in cask
    assert 'uninstall launchctl: "io.github.gshoe2006.Inkline.update"' in cask
    assert '"~/.config/inkline",' in cask and "Saved Application State/io.github.gshoe2006.Inkline.savedState" in cask
    assert "caveats <<~EOS" in cask and "Open Anyway" in cask and "  EOS\nend\n" in cask   # unsigned: how to open it
    signed = mm.homebrew(V, "cd" * 32, notarized=True)
    assert "caveats" not in signed and signed.endswith("  ]\nend\n")


def test_the_flathub_manifest_is_the_flatpak_one_pinned_to_the_release():
    yaml = pytest.importorskip("yaml")
    out = mm.flathub(V, "f" * 40)
    fh, local = yaml.safe_load(out), yaml.safe_load(_flatpak_manifest())
    assert "type: dir" not in out and out.startswith("# Inkline for Flathub")
    assert fh["modules"][-1]["sources"][0] == {"type": "git", "url": "https://github.com/Gshoe2006/inkline.git",
                                                "tag": V, "commit": "f" * 40}
    # after Inkline's own source, the Rust crates for inkline_fast, as in the local manifest
    assert fh["modules"][-1]["sources"][1:] == local["modules"][-1]["sources"][1:]
    assert all(x["type"] in ("archive", "inline") for x in fh["modules"][-1]["sources"][1:])
    for key in ("id", "runtime", "runtime-version", "sdk", "command", "finish-args"):
        assert fh[key] == local[key], key
    # network for the opt-in update check and gallery (7.0); still no access to the whole home folder
    assert "--share=network" in fh["finish-args"] and "--filesystem=host" not in fh["finish-args"]
    assert len(fh["modules"]) == len(local["modules"])
    for a, b in zip(fh["modules"], local["modules"]):
        assert a["build-commands"] == b["build-commands"]                # never drifts from what the release tests
    assert fh["modules"][0]["sources"] == local["modules"][0]["sources"]
    with pytest.raises(SystemExit):
        mm.flathub("6.1", "f" * 40)
    with pytest.raises(SystemExit):
        mm.flathub(V, "main")
    with pytest.raises(SystemExit):
        mm.flathub(V, "f" * 40, manifest="id: x\nmodules: []\n")


def test_flathub_gets_wheels_for_both_its_processors_and_builds_offline():
    yaml = pytest.importorskip("yaml")
    deps = yaml.safe_load(_flatpak_manifest())["modules"][0]
    assert all("--no-index" in c for c in deps["build-commands"] if "pip" in c)
    by_arch = {}
    for s in deps["sources"]:
        assert s["type"] == "file" and len(s["sha256"]) == 64 and s["url"].startswith("https://files.pythonhosted.org/")
        (arch,) = s["only-arches"]
        assert arch in s["url"]
        by_arch.setdefault(arch, set()).add(os.path.basename(s["url"]).split("-")[0])
    assert by_arch == {a: {"pyside6_essentials", "shiboken6", "numpy"} for a in ("x86_64", "aarch64")}


def test_the_metainfo_has_what_flathub_checks():
    meta = open(os.path.join(ROOT, "packaging", "flatpak", "io.github.gshoe2006.Inkline.metainfo.xml"),
                encoding="utf-8").read()
    summary = meta.split("<summary>", 1)[1].split("</summary>", 1)[0]
    assert len(summary) <= 35 and not summary.endswith(".")
    for need in ('<developer id="io.github.gshoe2006">',
                 '<launchable type="desktop-id">io.github.gshoe2006.Inkline.desktop</launchable>',
                 '<content_rating type="oars-1.1"', '<color type="primary" scheme_preference="light">',
                 '<color type="primary" scheme_preference="dark">', '<screenshot type="default">', "<caption>",
                 "<image>https://", "<metadata_license>CC0-1.0</metadata_license>", '<url type="homepage">'):
        assert need in meta, need


def test_the_flathub_manifest_can_be_written_without_the_network(tmp_path):
    mm.main([V, "--commit", "e" * 40, "--flathub-only", "--out", str(tmp_path)])
    assert sorted(os.listdir(tmp_path)) == ["flathub"]
    assert f"commit: {'e' * 40}" in (tmp_path / mm.FLATHUB_FILE).read_text(encoding="utf-8")


def test_the_tap_is_updated_only_with_a_token():
    flow = open(os.path.join(ROOT, ".github", "workflows", "stores.yml"), encoding="utf-8").read()
    assert "HAVE_TAP_TOKEN: ${{ secrets.TAP_TOKEN != '' }}" in flow and "No TAP_TOKEN secret" in flow
    assert flow.count("if: env.HAVE_TAP_TOKEN == 'true'") == 3 and "token: ${{ secrets.TAP_TOKEN }}" in flow
    assert "Gshoe2006/homebrew-inkline" in flow and "Casks/inkline.rb" in flow and "--macos-notarized" in flow


def test_each_store_has_its_steps():
    guide = open(os.path.join(ROOT, "docs", "publishing.md"), encoding="utf-8").read()
    read = lambda store: open(os.path.join(ROOT, "packaging", "stores", store, "README.md"), encoding="utf-8").read()
    for store in ("flathub", "winget", "homebrew", "aur"):
        assert f"packaging/stores/{store}/README.md" in guide and read(store), store
    assert "new-pr" in read("flathub") and "manifests/g/Gshoe2006/Inkline/" in read("winget")
    assert "git clone ssh://aur@aur.archlinux.org/inkline.git" in read("aur") and ".SRCINFO" in read("aur")
    assert "TAP_TOKEN" in read("homebrew")


def test_linux_packages_refresh_the_menus_icon():
    """After installing, upgrading or removing, the menu and taskbar show the icon installed now (KDE kept the old
    one): each package touches the icon theme folder, whose time KDE's icon cache checks, and rebuilds GTK's."""
    deb = open(os.path.join(ROOT, "packaging", "debian", "build-deb.sh"), encoding="utf-8").read()
    assert 'cp "$R/DEBIAN/postinst" "$R/DEBIAN/postrm"' in deb and "touch /usr/share/icons/hicolor" in deb
    spec = open(os.path.join(ROOT, "packaging", "rpm", "inkline.spec"), encoding="utf-8").read()
    for section in ("%post\n", "%postun\n"):
        assert section in spec and "touch /usr/share/icons/hicolor" in spec.split(section, 1)[1].split("%files")[0]
    arch = open(os.path.join(ROOT, "packaging", "arch", "PKGBUILD"), encoding="utf-8").read()
    install = open(os.path.join(ROOT, "packaging", "arch", "inkline.install"), encoding="utf-8").read()
    assert "install=inkline.install" in arch and all(f"{f}()" in install for f in ("post_install", "post_upgrade",
                                                                                  "post_remove"))
    assert 'cp "$HERE/arch/inkline.install"' in open(os.path.join(ROOT, "packaging", "build.sh"), encoding="utf-8").read()
    aur = mm.aur("7.0.1", "0" * 64)
    assert "install=inkline.install" in aur["PKGBUILD"] and aur["inkline.install"] == install
    assert "install = inkline.install" in aur[".SRCINFO"]
    assert "'*.gz'" in aur["PKGBUILD"] and "'COPYING-*.txt'" in aur["PKGBUILD"]   # the stroke data and its licences
    stub = open(os.path.join(ROOT, "packaging", "installer-stub.sh"), encoding="utf-8").read()
    assert 'touch "$ICONS"' in stub and "icon-cache.kcache" in stub


def test_a_release_without_the_mac_disk_images_gets_every_manifest_but_the_cask(tmp_path):
    """GitHub at times has no Mac for the Mac builds, and the release goes out without their disk images (7.2.1):
    winget, the AUR and Flathub are written as ever, and the Homebrew tap keeps its last cask."""
    no_mac = {k: v for k, v in DIGESTS.items() if not k.endswith(".dmg")}
    files = mm.write_all(str(tmp_path), V, "f" * 40, no_mac, "ef" * 32)
    assert "homebrew/inkline.rb" not in files and any(f.startswith("winget/") for f in files)
    assert any(f.startswith("aur/") for f in files) and mm.FLATHUB_FILE in files
    flow = open(os.path.join(ROOT, ".github", "workflows", "stores.yml"), encoding="utf-8").read()
    assert "if [ ! -f ../store-manifests/homebrew/inkline.rb ]" in flow


def test_the_release_goes_out_without_the_macs_only_when_they_got_no_machine():
    """The release job: a Mac job cancelled with its check skipped (no machine) lets the release go out, without
    any Mac disk image and saying so; a Mac build that fails, or cancelling the whole run, still stops it."""
    flow = open(os.path.join(ROOT, ".github", "workflows", "release.yml"), encoding="utf-8").read()
    job = flow[flow.index("\n  release:\n"):flow.index("\n  test-build-done:")]
    assert "if: >-\n      !cancelled() &&" in job and "if: >-\n      always()" not in job
    # needs.macos.result calls a Mac job that got no machine a failure, so it can't decide (8.3.3 to 8.3.6 all waited)
    assert "needs.macos.result" not in job
    assert "needs.macos-status.result == 'success' &&" in job
    assert "(needs.macos-status.outputs.macs == 'built' && needs.macos-check.result == 'success') ||" in job
    assert "needs.macos-status.outputs.macs == 'no-machine') &&" in job
    assert "MACS: ${{ needs.macos-status.outputs.macs }}" in job and 'if [ "$MACS" != built ]' in job
    assert 'rm -f dist/*.dmg' in job and "WANT=11" in job and "No Mac disk images in this release" in job
    # the run counts as failed then, so Android release and Store manifests are started from here
    assert "actions: write" in job and "if: needs.macos-status.outputs.macs != 'built'" in job
    assert "gh workflow run android-release.yml" in job and "gh workflow run stores.yml" in job
    status = flow[flow.index("\n  macos-status:\n"):flow.index("\n  release:\n")]
    assert "!cancelled()" in status and "packaging/mac_status.py" in status and "$GITHUB_RUN_ATTEMPT" in status
    for name in ("android-release.yml", "stores.yml"):
        assert "workflow_dispatch:" in open(os.path.join(ROOT, ".github", "workflows", name), encoding="utf-8").read()


def test_mac_status_tells_no_machine_from_a_broken_build():
    sys.path.insert(0, os.path.join(ROOT, "packaging"))
    import mac_status
    ok = {"name": "macos (intel, macos-15-intel)", "conclusion": "success", "runner_id": 7, "steps": [{"conclusion": "success"}]}
    # what GitHub's jobs API returned for 8.3.6's universal build, first attempt
    none = {"name": "macos (universal, macos-15)", "conclusion": "cancelled", "runner_id": 0, "steps": []}
    broke = {"name": "macos (universal, macos-15)", "conclusion": "failure", "runner_id": 9, "steps": [{"conclusion": "failure"}]}
    stopped = {"name": "macos (universal, macos-15)", "conclusion": "cancelled", "runner_id": 9, "steps": [{"conclusion": "success"}]}
    assert mac_status.status([ok, dict(ok, name="macos (universal, macos-15)")]) == "built"
    assert mac_status.status([ok, none]) == "no-machine"
    assert mac_status.status([none, dict(none, name="macos (intel, macos-15-intel)")]) == "no-machine"
    assert mac_status.status([ok, broke]) == "failed"
    assert mac_status.status([none, broke]) == "failed"
    assert mac_status.status([ok, stopped]) == "failed"
    assert mac_status.status([]) == "failed"
