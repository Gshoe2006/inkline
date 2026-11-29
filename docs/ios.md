# Inkline for iPad and iPhone

Inkline's iOS build is the same desktop window as everywhere else, in its touch layout, packaged with Qt for
Python's iOS support. This page says what that rests on, what works and what isn't proven yet, how CI builds and
tests it, and what the owner has to do in Apple's portals before it can go to TestFlight and the App Store.

**Status, honestly:** the build pipeline (`packaging/ios/`, `.github/workflows/ios.yml`) is written and the parts
that can run off a Mac are tested (`tests/test_ios.py`; the Xcode project generation was also run against PySide6
6.12.0's real `pyside6-ios-deploy` code with stand-in wheels). Nothing has yet been built with Xcode or run on a
simulator or device: that needs a Mac, so the first run of the **iOS** workflow is the first real test. Expect it to
need fixes; the likely spots are listed under [Risks](#risks-and-what-to-look-at-first).

## Is it feasible? (research, November 2026)

| Route | Verdict |
| --- | --- |
| **Qt for Python's own iOS support** | **Yes: used.** PySide6 6.12 is the first release with iOS support: Qt publishes iOS wheels of PySide6 and shiboken6 (`…-ios_arm64.whl` for devices, `…-ios_arm64_simulator.whl` and `…-ios_x86_64_simulator.whl` for the Simulator) on download.qt.io, not PyPI, and PySide6 for macOS ships `pyside6-ios-deploy`, which writes an Xcode project that links Qt, PySide6 and Python statically (Qt has to be static on iOS) and embeds python.org's `Python.xcframework` (3.15; it was BeeWare's Python-Apple-support before). It makes a project, not an .ipa. |
| BeeWare Briefcase + a PySide6 built for iOS | Not needed now that Qt ships wheels; Briefcase doesn't know Qt. |
| kivy-ios with a Qt recipe | No Qt recipe exists; Qt's own tool does the job. |
| Not feasible | Was true until 6.12. |

Sources: Qt's blog posts *Qt for Python Release: 6.12 is here!* and *Python Mobile App Development: Bringing PySide6
on iOS* (qt.io/blog); the Qt for Python deployment docs (doc.qt.io/qtforpython-6/deployment/); the tool's own code
in the PySide6-Essentials 6.12.0 macOS wheel on PyPI (`PySide6/scripts/ios_deploy.py`,
`scripts/deploy_lib/ios/*.py`: read for this work); the community guide github.com/EchterAlsFake/PySide6-to-iOS
(Simulator builds verified with 6.12.0); CPython's `Apple/testbed/Python.xcframework/build/utils.sh`; BeeWare's numpy
builds on anaconda.org/beeware/numpy.

What the research found, and what this build does about it:

- **numpy**: no iOS wheels on PyPI (numpy 2.5.5 has none; numpy's own iOS build work is still a pull request).
  BeeWare publishes them: `numpy-2.5.2.post1` for cp313, cp314 and cp315, `iphoneos` and `iphonesimulator`, at
  `pypi.anaconda.org/beeware/simple`. `build.py` installs that one with pip's `--platform`/`--abi` options.
- **Third-party packages**: `pyside6-ios-deploy` 6.12.0 copies only the project's `.py` files and PySide6 (Qt's
  notes say third-party package support is coming in 6.12.1). `build.py` replaces its last build phase with one
  that copies Inkline's data files (translations, fonts, help, templates) and the packages, and turns each compiled
  module into the `Frameworks/<name>.framework` iOS requires, with Python's own `process_dylibs` helper.
- **The tool ignores `[qt] modules`** in its spec (6.12.0 blanks it while reading and scans the imports instead),
  which would pull in QtPrintSupport; `build.py` fixes the list to QtCore, QtGui, QtWidgets.
- **inkline_fast (Rust)**: cargo cross-compiles it for `aarch64-apple-ios` / `aarch64-apple-ios-sim`, linked
  against the embedded `Python.framework` (`packaging/ios/fast.py`). It's optional: if it doesn't build, the app
  ships without it (the Python code gives the same pages), and the workflow says which.
- **Printing**: Qt has no printing on iOS (the Qt Print Support docs list iOS as unsupported: no `QPrinter`, no
  `QPrintDialog`). Inkline writes the job as a PDF, as on Android, and opens iOS's own print dialog
  (`UIPrintInteractionController`, AirPrint printers, greyscale, double-sided for books and cards) through
  rubicon-objc, the pure-Python Objective-C bridge BeeWare uses (`inkapp/ios_print.py`). No native code to compile.
- **Files**: `QFileDialog` on iOS opens files through the system document picker (Open project, Open image, Import
  template). Saving has no native picker in Qt on iOS: the save dialog is Qt's own, inside the app's folders, so
  Inkline starts it in the app's **Documents** folder, which Info.plist shows in the Files app as *On My iPad →
  Inkline* (`UIFileSharingEnabled`, `LSSupportsOpeningDocumentsInPlace`). From there people share, move or AirDrop
  their PDFs.
- **Simulator**: supported by Qt's `ios_arm64_simulator` wheels (Apple silicon Macs). The tool reads the target from
  the wheel's name.
- **No subprocess on iOS**: Inkline uses none outside the updater, which never runs on iOS.

## What the app does differently on iOS

| | |
| --- | --- |
| Updates | install kind `ios-appstore` (`inkapp/updater.py`): never checks GitHub and never offers a download; Help → Check for updates says "The App Store keeps Inkline up to date." (as `android-play` does for Google Play; Apple's rules forbid pointing elsewhere for updates). |
| Layout | the touch layout is always on (`theme.touch_forced`), the window fills the screen and keeps inside the safe area (notch, Dynamic Island, home bar: Qt's `WA_ContentsMarginsRespectsSafeArea`). |
| Print | a PDF, then iOS's print dialog (above). |
| Settings | `~/Library/Application Support/Inkline` in the app's container (backed up with the device). |
| Open and Save | start in Documents (above). Files opened from the Files app ("Open in Inkline") arrive as Qt's file-open event, as on macOS. |
| Fonts | Helvetica first for Latin text, as on macOS. |

## How it's built

```sh
# on a Mac with Xcode 26 (Apple silicon for the Simulator build)
python3 -m pip install PySide6-Essentials==6.12.0 shiboken6==6.12.0 tqdm certifi
rustup target add aarch64-apple-ios-sim aarch64-apple-ios        # optional, for inkline_fast
sh packaging/ios/fetch-wheels.sh simulator wheels                # prints WHEEL_PYSIDE6=… WHEEL_SHIBOKEN6=…
python3 packaging/ios/build.py --target simulator --wheel-pyside wheels/<pyside6 wheel> --wheel-shiboken wheels/<shiboken6 wheel>
xcrun simctl install booted build/ios/simulator/xcbuild/Release-iphonesimulator/Inkline.app
xcrun simctl launch booted io.github.gshoe2006.inkline
```

`--target device` builds for iPhones and iPads (`dist/inkline-<version>-ios-unsigned.ipa`, or signed, below). The
Xcode project is left in `build/ios/<target>/app/deployment/ios_arm64…/Inkline.xcodeproj`, to open in Xcode
(set your team under Signing & Capabilities to run it on your own device).

| File | What it does |
| --- | --- |
| `packaging/ios/build.py` | stages the app, installs numpy and rubicon-objc for iOS, runs `pyside6-ios-deploy`, completes Info.plist, builds with `xcodebuild`, packs the .zip / .ipa |
| `packaging/ios/plist.py` | Info.plist: bundle ID `io.github.gshoe2006.inkline`, version and build number, `.inkline` and `.inklinetemplate` document types (the Mac app's type identifiers), Files app folder, icon, orientations, permission texts |
| `packaging/make_icon.py --ios DIR` | the app icon's asset catalog: every iPhone, iPad and App Store size, opaque, full bleed |
| `packaging/ios/fast.py` | inkline_fast for iOS |
| `packaging/ios/fetch-wheels.sh` | Qt's iOS wheels from download.qt.io, checked against Qt's SHA-256 files |
| `packaging/ios/simulator_test.py` | CI on the Simulator: window, self-test, Print, App Store screenshots |
| `packaging/ios/check_screenshots.py` | the screenshots are sizes App Store Connect takes |
| `packaging/ios/sign.py` | the signing keychain, the provisioning profile, the upload to App Store Connect |

## CI: `.github/workflows/ios.yml`

Runs on pull requests that change `packaging/ios/`, `inkapp/ios_print.py`, `packaging/make_icon.py` or the
workflow, and from Actions → **iOS** → Run workflow. On `macos-15` (Apple silicon), with the newest Xcode 26:

- **simulator**: builds the Simulator app, checks its Info.plist and contents, then on an iPhone 6.9" simulator
  (iPhone 17 Pro Max, or the newest available of that size) takes a screenshot of the window, runs the self-test
  (`--selftest`, its files checked by `packaging/check_selftest.py` as on desktop; with inkline_fast built, it must
  work), presses Print (iOS's print dialog must open), and takes the App Store screenshots; on an iPad 13" simulator
  (iPad Pro 13-inch) the window, Print and screenshots. Downloads: **ios-simulator-app**, **ios-simulator-test**
  (logs, self-test files), **app-store-screenshots-iphone** (1320×2868) and **app-store-screenshots-ipad**
  (2064×2752).
- **device**: builds for devices; uploads **ios-ipa**. With the signing secrets it's signed for the App Store and
  checked (`codesign`, the embedded profile); with "Upload to TestFlight" ticked on a manual run it's sent to App
  Store Connect.

Without any secrets, everything except signing and the upload runs.

## What the owner must do (Apple's side)

1. **Apple Developer Program** (developer.apple.com/programs, US$99 a year), as an individual or an organization
   (an organization needs a D-U-N-S number and shows its name as the seller). Note the **Team ID** (Membership
   details): it's `APPLE_TEAM_ID` (already set if the Mac app is notarized with it).
2. **App ID**: Certificates, Identifiers & Profiles → Identifiers → + → App IDs → App: description "Inkline", Bundle
   ID **explicit** `io.github.gshoe2006.inkline`. No capabilities are needed.
3. **Distribution certificate**: on a Mac, Keychain Access → Certificate Assistant → Request a Certificate From a
   Certificate Authority (saved to disk). Certificates → + → **Apple Distribution** → upload the request → download
   and double-click the .cer. In Keychain Access, under My Certificates, export "Apple Distribution: …" with its key
   as a .p12 with a strong password. (An Apple Distribution certificate also signs Mac App Store apps; it is not the
   Developer ID one the Mac disk image uses.)
4. **Provisioning profile**: Profiles → + → Distribution → **App Store Connect** → App ID `io.github.gshoe2006.inkline`
   → the certificate above → name it "Inkline App Store" → download the `.mobileprovision`. It expires with the
   certificate (a year); renew both then and update the secrets.
5. **App Store Connect API key** (if the Mac notarization doesn't already have one): App Store Connect → Users and
   Access → Integrations → App Store Connect API → + → role **App Manager** → download the `.p8` (once only), note
   the Key ID and the Issuer ID.
6. **GitHub secrets** (Settings → Secrets and variables → Actions):

   | Secret | Value |
   | --- | --- |
   | `APPLE_TEAM_ID` | the Team ID (step 1) |
   | `IOS_CERT_P12` | `base64 -i distribution.p12` |
   | `IOS_CERT_PASSWORD` | the .p12's password |
   | `IOS_PROVISIONING_PROFILE` | `base64 -i Inkline_App_Store.mobileprovision` |
   | `APPLE_API_KEY_P8` | the .p8 file's text (or `base64 -i AuthKey_XXXX.p8`) |
   | `APPLE_API_KEY_ID` | the Key ID |
   | `APPLE_API_ISSUER` | the Issuer ID |

   Never commit any of these; the workflow reads them only as secrets, writes the certificate to a temporary
   keychain and removes it at the end.
7. **The App Store Connect record**: Apps → + → New App: platform iOS, name "Inkline" (if taken, e.g. "Inkline –
   Printable Pages"), primary language, bundle ID `io.github.gshoe2006.inkline`, SKU `inkline`. Then fill in:
   category (Education; secondary Productivity), the privacy policy URL (the same text as
   `packaging/android/play/privacy.md` applies: Inkline collects nothing), App Privacy → "Data Not Collected", age
   rating questionnaire (all "None": 4+), price (free), description and keywords (start from
   `packaging/android/play/listing.md`), support URL (the GitHub page), and the screenshots from the
   **app-store-screenshots-iphone** and **-ipad** downloads (6.9" iPhone and 13" iPad slots).
8. **TestFlight**: Actions → **iOS** → Run workflow → tick "Upload to TestFlight". After Apple processes the build
   (minutes to an hour) it appears under TestFlight; answer the export compliance question once (Inkline uses only
   the system's HTTPS: no non-exempt encryption, which Info.plist already says), add yourself as an internal
   tester, and install it with the TestFlight app. External testers need a short Beta App Review.
9. **Release**: pick the TestFlight build in the version's page, Add for Review, Submit. Each later upload needs a
   higher build number; the workflow uses the run number.

## Risks, and what to look at first

These are the places the first real runs are most likely to fail; each is a small fix once seen:

- **Wheel names on download.qt.io**: `fetch-wheels.sh` looks for `6.12.0…-ios_arm64_simulator.whl` /
  `…-ios_arm64.whl`; on a miss it lists the iOS wheels it found. The Python they're built for must match the
  `Python.xcframework` the tool downloads (3.15), and numpy is installed for the Python in the wheel's name.
- **Python's `process_dylibs`** is called from our build phase with the same arguments `install_python` gives it;
  if Python's helper script changes, the compiled modules (numpy, inkline_fast) won't load: the self-test log says
  "No module named numpy…" or a dlopen error.
- **actool** compiles the icon from our build phase; if it fails, the build log says why.
- **inkline_fast**: PyO3's support for iOS targets; if it doesn't build, the run says so and the app goes without it.
- **The print dialog** through rubicon-objc (`UIPrintInteractionController.sharedPrintController`,
  `presentAnimated:completionHandler:`): if it doesn't open, `print.log` in **ios-simulator-test** has the error,
  and the app tells the person to save a PDF instead.
- **Safe areas and the first window state** are only seen on the screenshots: check that nothing sits under the
  Dynamic Island or the home bar.
- **Signing**: `xcodebuild` with a manual profile; Python's helper re-signs each framework with the same identity.
  `codesign --verify` in the workflow checks the result. An upload Apple rejects says why in the log (`altool`).

What isn't done: a native "Save to…" document picker (Qt's iOS file dialog can't save outside the app; saving goes
to Documents, which the Files app shows), and the release workflow doesn't build iOS: it's run by hand for
TestFlight, as App Store releases go through Apple's review anyway.
