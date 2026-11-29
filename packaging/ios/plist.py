"""Inkline's Info.plist on iPhone and iPad: what pyside6-ios-deploy writes (Info.plist beside the Xcode project it
generates), with what Inkline needs added (info_plist()):

- its version (CFBundleShortVersionString X.Y.Z from VERSION) and build number (CFBundleVersion, which App Store
  Connect wants higher for every upload of the same version: the CI run number in CI);
- the file types it opens, as the Mac app declares them (packaging/macos/build.py's document_types(): .inkline
  projects and .inklinetemplate templates, with the same type identifiers, so a file made on a Mac and one made on
  an iPad are the same type in iCloud Drive);
- its Documents folder shown in the Files app (On My iPhone → Inkline: UIFileSharingEnabled,
  LSSupportsOpeningDocumentsInPlace), where Save puts PDFs, pictures and projects;
- the app icon (the asset catalog packaging/make_icon.py --ios draws, compiled by actool in build.py);
- every orientation on iPad (iPad multitasking needs them all), portrait and landscape on iPhone;
- no non-exempt encryption (only HTTPS, through the system), so App Store Connect doesn't ask at each upload;
- honest words for the permission prompts Qt's iOS build could show: PySide6 links all six of Qt's Darwin
  permission plugins (camera, microphone, Bluetooth, contacts, calendar, location) into every app, so Apple
  requires a reason for each, but Inkline never asks for any of them.
"""

import importlib.util
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
BUNDLE_ID = "io.github.gshoe2006.inkline"
NAME = "Inkline"
NOT_USED = "Inkline doesn't use {what}. Qt, which Inkline is built with, includes code that could ask for it."
PERMISSIONS = {"NSCameraUsageDescription": "the camera", "NSMicrophoneUsageDescription": "the microphone",
               "NSBluetoothAlwaysUsageDescription": "Bluetooth", "NSContactsUsageDescription": "your contacts",
               "NSCalendarsUsageDescription": "your calendars",
               "NSCalendarsFullAccessUsageDescription": "your calendars",
               "NSLocationWhenInUseUsageDescription": "your location"}
# the icon names actool writes into the app (its partial Info.plist says the same)
ICONS = {"CFBundleIcons": {"CFBundlePrimaryIcon": {"CFBundleIconFiles": ["AppIcon60x60"],
                                                   "CFBundleIconName": "AppIcon"}},
         "CFBundleIcons~ipad": {"CFBundlePrimaryIcon": {"CFBundleIconFiles": ["AppIcon60x60", "AppIcon76x76"],
                                                        "CFBundleIconName": "AppIcon"}}}
ORIENTATIONS = ["UIInterfaceOrientationPortrait", "UIInterfaceOrientationLandscapeLeft",
                "UIInterfaceOrientationLandscapeRight"]


def _macos_build():
    spec = importlib.util.spec_from_file_location("macos_build", os.path.join(ROOT, "packaging", "macos", "build.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def info_plist(base, version, build="1"):
    """base (the deploy tool's Info.plist, as a dict) with Inkline's additions; base itself is left as it was."""
    out = _macos_build().document_types(base)
    out.update({
        "CFBundleDisplayName": NAME,
        "CFBundleName": NAME,
        "CFBundleIdentifier": BUNDLE_ID,
        "CFBundleShortVersionString": version,
        "CFBundleVersion": str(build),
        "UIFileSharingEnabled": True,
        "LSSupportsOpeningDocumentsInPlace": True,
        "ITSAppUsesNonExemptEncryption": False,
        "UISupportedInterfaceOrientations": list(ORIENTATIONS),
        "UISupportedInterfaceOrientations~ipad": ORIENTATIONS + ["UIInterfaceOrientationPortraitUpsideDown"],
        "UIStatusBarHidden": False,
        "UILaunchScreen": base.get("UILaunchScreen") or {},
        **ICONS,
    })
    for key, what in PERMISSIONS.items():
        out[key] = NOT_USED.format(what=what)
    return out
