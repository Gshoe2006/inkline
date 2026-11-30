#!/usr/bin/env python3
"""Inkline on the iOS Simulator (CI's check, and the App Store screenshots), on a Mac with Xcode:

    python3 packaging/ios/simulator_test.py iphone|ipad Inkline.app OUTDIR [--selftest] [--expect-fast]

Makes a simulator of the kind (DEVICES: the iPhone and iPad sizes App Store Connect asks screenshots for, iPhone
6.9" and iPad 13"), on the newest iOS runtime that has it, boots it with a tidy status bar (9:41, full battery),
installs the app, and then:
1. starts Inkline: a screenshot of its window after a minute (window.png);
2. with --selftest, runs the self-test there (`simctl launch … --selftest DIR`, build.py's main.py passing the
   arguments on) and copies its files to OUTDIR/selftest, for packaging/check_selftest.py; with --expect-fast it
   must find inkline_fast working;
3. presses Print (INKLINE_PRINT_TEST=1): iOS's print dialog should open (print-dialog.png);
4. shows the screenshot pages in turn (INKLINE_SCREENS: packaging/android/screens.py, the same pages as Google
   Play's) and takes each, into OUTDIR/screenshots.
Each run's messages are in OUTDIR/*.log. Exits 1 when a step fails. The simulator is deleted at the end.
The Simulator shares the Mac's file system, so the app's folders are read and written directly
(`simctl get_app_container`).
"""

import json
import os
import shutil
import subprocess
import sys
import time

BUNDLE_ID = "io.github.gshoe2006.inkline"
# (device type names, newest first; App Store Connect's screenshot size for it)
DEVICES = {"iphone": ["iPhone 17 Pro Max", "iPhone 16 Pro Max", "iPhone 16 Plus", "iPhone 15 Pro Max"],
           "ipad": ["iPad Pro 13-inch (M5)", "iPad Pro 13-inch (M4)", "iPad Air 13-inch (M3)", "iPad Air 13-inch (M2)",
                    "iPad Pro (12.9-inch) (6th generation)"]}
SCREENS = 5   # screens.py's steps; the last opens the print dialog


def simctl(*args, check=True, capture=True, env=None):
    p = subprocess.run(["xcrun", "simctl", *args], check=check, capture_output=capture, text=True, env=env)
    return p.stdout if capture else ""


def _version(text):
    return tuple(int(x) for x in text.split(".") if x.isdigit())


def choose(kind, devicetypes, runtimes):
    """(device type identifier, runtime identifier, name) for kind: the first of DEVICES[kind] that an available
    iOS runtime supports, on the newest such runtime. devicetypes and runtimes are `simctl list -j`'s lists."""
    ios = sorted((r for r in runtimes if r.get("isAvailable") and r.get("platform", "iOS") == "iOS"
                  and r.get("identifier", "").startswith("com.apple.CoreSimulator.SimRuntime.iOS")),
                 key=lambda r: _version(r.get("version", "0")), reverse=True)
    types = {t["name"]: t["identifier"] for t in devicetypes}
    for name in DEVICES[kind]:
        if name not in types:
            continue
        for r in ios:
            supported = r.get("supportedDeviceTypes")
            if supported is None or any(s.get("identifier") == types[name] for s in supported):
                return types[name], r["identifier"], name
    raise SystemExit(f"simulator_test: no simulator for {kind}: none of {DEVICES[kind]} on an available iOS runtime")


def make(kind):
    data = json.loads(simctl("list", "-j", "devicetypes", "runtimes"))
    dtype, runtime, name = choose(kind, data["devicetypes"], data["runtimes"])
    udid = simctl("create", f"Inkline {kind}", dtype, runtime).strip()
    print(f"simulator_test: {name} on {runtime.rsplit('.', 1)[-1]} ({udid})")
    simctl("boot", udid)
    simctl("bootstatus", udid, "-b", capture=False)
    simctl("status_bar", udid, "override", "--time", "9:41", "--dataNetwork", "wifi", "--wifiBars", "3",
           "--batteryState", "charged", "--batteryLevel", "100", check=False)
    return udid


def launch(udid, *args, env=None):
    """Start Inkline (stopping it first), with SIMCTL_CHILD_ variables: the app's own environment."""
    simctl("terminate", udid, BUNDLE_ID, check=False)
    child = dict(os.environ)
    for k, v in (env or {}).items():
        child[f"SIMCTL_CHILD_{k}"] = v
    simctl("launch", udid, BUNDLE_ID, *args, env=child)


def screenshot(udid, path):
    simctl("io", udid, "screenshot", "--type=png", path, check=False)


def wait_for(test, seconds, step=5):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        if test():
            return True
        time.sleep(step)
    return test()


def read(path):
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except OSError:
        return ""


def keep(src, dest):
    if os.path.exists(src):
        shutil.copyfile(src, dest)


def run(kind, app, out, selftest=False, expect_fast=False):
    os.makedirs(out, exist_ok=True)
    udid = make(kind)
    ok = True
    try:
        simctl("install", udid, app)
        docs = os.path.join(simctl("get_app_container", udid, BUNDLE_ID, "data").strip(), "Documents", "ci")
        os.makedirs(docs, exist_ok=True)

        print("simulator_test: starting Inkline")
        log = os.path.join(docs, "window.log")
        launch(udid, env={"INKLINE_LOG": log})
        time.sleep(60)
        screenshot(udid, os.path.join(out, "window.png"))
        keep(log, os.path.join(out, "window.log"))
        if "Traceback" in read(log):
            print(read(log)[-4000:])
            ok = False

        if selftest:
            print("simulator_test: running the self-test")
            st = os.path.join(docs, "selftest")
            shutil.rmtree(st, ignore_errors=True)
            os.makedirs(st)
            st_log = os.path.join(st, "selftest.log")
            env = {"INKLINE_LOG": st_log, **({"INKLINE_EXPECT_FAST": "1"} if expect_fast else {})}
            launch(udid, "--selftest", st, env=env)
            finished = wait_for(lambda: "selftest: done" in read(st_log) or "selftest: FAILED" in read(st_log), 600, 10)
            shutil.rmtree(os.path.join(out, "selftest"), ignore_errors=True)
            shutil.copytree(st, os.path.join(out, "selftest"))
            print(read(st_log)[-6000:])
            if not finished or "selftest: done" not in read(st_log):
                print("simulator_test: the self-test didn't finish" if not finished else "simulator_test: the self-test failed")
                ok = False

        print("simulator_test: pressing Print: iOS's print dialog should open")
        log = os.path.join(docs, "print.log")
        launch(udid, env={"INKLINE_LOG": log, "INKLINE_PRINT_TEST": "1"})
        opened = wait_for(lambda: "opening iOS's print dialog" in read(log), 180)
        time.sleep(8)
        screenshot(udid, os.path.join(out, "print-dialog.png"))
        keep(log, os.path.join(out, "print.log"))
        if not opened or "print dialog didn't open" in read(log):
            print("simulator_test: iOS's print dialog didn't open:\n" + read(log)[-3000:])
            ok = False

        print("simulator_test: App Store screenshots")
        shots = os.path.join(out, "screenshots")
        os.makedirs(shots, exist_ok=True)
        sc = os.path.join(docs, "screens")
        shutil.rmtree(sc, ignore_errors=True)
        log = os.path.join(docs, "screens.log")
        launch(udid, env={"INKLINE_LOG": log, "INKLINE_SCREENS": sc})
        last, taken = "", 0
        end = time.monotonic() + 600
        while time.monotonic() < end and taken < SCREENS:
            time.sleep(2)
            now = read(os.path.join(sc, "now")).strip()
            if not now or now == last:
                continue
            if now == "done":
                break
            if now.endswith("print-dialog"):
                time.sleep(8)   # iOS's sheet slides up
            screenshot(udid, os.path.join(shots, f"{now}.png"))
            print(f"simulator_test: screenshot {now}")
            taken += 1
            with open(os.path.join(sc, "ack.tmp"), "w", encoding="utf-8") as f:
                f.write(now + "\n")
            os.replace(os.path.join(sc, "ack.tmp"), os.path.join(sc, "ack"))
            last = now
        keep(log, os.path.join(out, "screens.log"))
        if taken < SCREENS:
            print(f"simulator_test: only {taken} of {SCREENS} screenshots:\n" + read(log)[-3000:])
            ok = False
    finally:
        simctl("terminate", udid, BUNDLE_ID, check=False)
        simctl("shutdown", udid, check=False)
        simctl("delete", udid, check=False)
    return ok


def main(argv):
    args = [a for a in argv if not a.startswith("--")]
    if len(args) != 3 or args[0] not in DEVICES:
        raise SystemExit(__doc__)
    ok = run(args[0], args[1], args[2], selftest="--selftest" in argv, expect_fast="--expect-fast" in argv)
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main(sys.argv[1:])
