"""Print on iPhone and iPad: Qt has no printing on iOS (no QPrinter, no QPrintDialog), so Inkline writes the job as a
PDF (as Save PDF does, and as Android's print does) and hands it to iOS's own print dialog, UIPrintInteractionController,
which chooses an AirPrint printer (or saves or shares the PDF). UIKit is reached through rubicon-objc (pure Python
over the Objective-C runtime, as BeeWare's apps use; packaging/ios/build.py bundles it), on Qt's main thread, which
on iOS is UIKit's.

Where the Files app shows Inkline's Documents folder (Info.plist's UIFileSharingEnabled and
LSSupportsOpeningDocumentsInPlace, packaging/ios/plist.py), saved PDFs, PNGs, SVGs and projects go too
(documents_folder()).
"""

import os
import sys
import tempfile

# UIPrintInfo's enums (UIKit/UIPrintInfo.h)
OUTPUT_GRAYSCALE = 2          # UIPrintInfoOutputGrayscale
DUPLEX_NONE, DUPLEX_LONG_EDGE, DUPLEX_SHORT_EDGE = 0, 1, 2   # UIPrintInfoDuplex…


def available(platform=None):
    return (platform or sys.platform) == "ios"


def documents_folder(home=None):
    """The app's Documents folder: what the Files app shows as On My iPhone (iPad) → Inkline."""
    folder = os.path.join(home or os.path.expanduser("~"), "Documents")
    os.makedirs(folder, exist_ok=True)
    return folder


def job_path(name):
    """Where the PDF for the print dialog is written: a folder of the app's own, emptied at each print."""
    folder = os.path.join(tempfile.gettempdir(), "inkline-print")
    os.makedirs(folder, exist_ok=True)
    for old in os.listdir(folder):
        try:
            os.remove(os.path.join(folder, old))
        except OSError:
            pass
    safe = "".join(c if c.isalnum() or c in " -_." else "_" for c in name).strip() or "Inkline"
    return os.path.join(folder, safe + ".pdf")


def _objc():
    """rubicon-objc's ObjCClass, with UIKit loaded (it is in every iOS app; loading it again is harmless)."""
    from rubicon.objc import ObjCClass
    from rubicon.objc.runtime import load_library
    load_library("UIKit")
    return ObjCClass


def print_pdf(path, name, duplex=False, backs=False, objc_class=None):
    """Open iOS's print dialog for the PDF at path (the job named name), in greyscale, double-sided as a
    fold-and-staple book (duplex: flip on the short edge) or cards with backs (backs: the long edge) need.
    Raises OSError when it can't be reached."""
    print(f"inkline: opening iOS's print dialog for {path}")
    try:
        ObjCClass = objc_class or _objc()
        info = ObjCClass("UIPrintInfo").printInfo()
        info.jobName = name
        info.outputType = OUTPUT_GRAYSCALE
        info.duplex = DUPLEX_SHORT_EDGE if duplex else DUPLEX_LONG_EDGE if backs else DUPLEX_NONE
        controller = ObjCClass("UIPrintInteractionController").sharedPrintController
        controller.printInfo = info
        controller.printingItem = ObjCClass("NSURL").fileURLWithPath(path)
        # iPhone: a sheet from the bottom; iPad: a sheet too (iOS 14 and later present it without an anchor view)
        controller.presentAnimated(True, completionHandler=None)
    except Exception as e:   # noqa: BLE001 - rubicon raises its own errors (no class, no selector)
        print(f"inkline: iOS's print dialog didn't open: {e!r}")
        raise OSError(str(e)) from e
