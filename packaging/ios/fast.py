"""The optional Rust module inkline_fast for iPhone and iPad (build.py calls build()): cargo cross-compiles
rust/inkline_fast for aarch64-apple-ios (devices) or aarch64-apple-ios-sim (the Simulator on Apple silicon), linked
against the Python.framework slice in the Python.xcframework the app embeds (iOS has no flat namespace for an
extension to find Python's symbols in; BeeWare's numpy is linked the same way), and the library is put beside numpy
as inkline_fast.abi3.so. Xcode's build phase then makes it Frameworks/inkline_fast.framework, as iOS requires
(build.py's packages_script()). PyO3 is told the target's Python version only (the module is abi3).

    python3 packaging/ios/fast.py simulator|device PYTHON.xcframework 3.15 OUTDIR   (by hand; needs rustup's target)
"""

import glob
import os
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CRATE = os.path.join(ROOT, "rust", "inkline_fast")
RUST_TARGETS = {"simulator": "aarch64-apple-ios-sim", "device": "aarch64-apple-ios"}
MIN_IOS = "17.0"   # no higher than the app's deployment target (Qt's, 17 or 18)
# what a caller's settings would otherwise slip into cargo's build (its build scripts are built for this Mac)
UNSET = ("RUSTFLAGS", "CARGO_ENCODED_RUSTFLAGS", "CARGO_BUILD_TARGET", "CARGO_BUILD_RUSTFLAGS")


def framework_slice(xcframework, target):
    """The folder in Python.xcframework holding Python.framework for target: ios-arm64 for devices, the one named
    …-simulator (ios-arm64_x86_64-simulator) for the Simulator."""
    for d in sorted(glob.glob(os.path.join(xcframework, "ios-*"))):
        if os.path.isdir(os.path.join(d, "Python.framework")) and d.endswith("-simulator") == (target == "simulator"):
            return d
    raise RuntimeError(f"no {target} Python.framework in {xcframework}")


def cargo_env(base, target, slice_dir, python_version, target_dir):
    env = {k: v for k, v in base.items() if k not in UNSET}
    key = RUST_TARGETS[target].upper().replace("-", "_")
    env.update({
        f"CARGO_TARGET_{key}_RUSTFLAGS": f"-C link-arg=-F{slice_dir} -C link-arg=-framework -C link-arg=Python",
        "CARGO_TARGET_DIR": target_dir,
        "CARGO_PROFILE_RELEASE_STRIP": "symbols",
        "IPHONEOS_DEPLOYMENT_TARGET": MIN_IOS,
        "PYO3_CROSS_PYTHON_VERSION": python_version,   # abi3: the version is all PyO3 needs (no sysconfigdata)
        "PYO3_NO_PYTHON": "1",
    })
    return env


def cargo_command(target, cargo="cargo"):
    return [cargo, "build", "--release", "--locked", "--lib", "--manifest-path", os.path.join(CRATE, "Cargo.toml"),
            "--target", RUST_TARGETS[target]]


def build(target, xcframework, python_version, out, run=subprocess.run):
    """Build inkline_fast for target into out/inkline_fast.abi3.so. Raises on failure (build.py may go on without)."""
    if not shutil.which("cargo"):
        raise RuntimeError("no cargo (Rust) on PATH")
    slice_dir = framework_slice(xcframework, target)
    target_dir = os.path.join(ROOT, "build", "ios", target, "cargo")
    run(cargo_command(target), check=True, env=cargo_env(os.environ, target, slice_dir, python_version, target_dir))
    lib = os.path.join(target_dir, RUST_TARGETS[target], "release", "libinkline_fast.dylib")
    if not os.path.exists(lib):
        raise RuntimeError(f"cargo made no {lib}")
    dest = os.path.join(out, "inkline_fast.abi3.so")
    shutil.copyfile(lib, dest)
    run(["install_name_tool", "-id", "@rpath/inkline_fast.abi3.so", dest], check=True)
    return dest


if __name__ == "__main__":
    if len(sys.argv) != 5:
        raise SystemExit(__doc__)
    print(build(sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]))
