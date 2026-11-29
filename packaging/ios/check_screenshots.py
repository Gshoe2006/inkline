#!/usr/bin/env python3
"""Checks screenshots are a size App Store Connect takes for a display size (portrait or landscape):

    python3 packaging/ios/check_screenshots.py iphone|ipad DIR

iphone is the 6.9" display's slot (the iPhone one App Store Connect requires), ipad the 13" display's (required
for an app that runs on iPad). Exits 1, naming each picture that doesn't fit.
"""

import os
import struct
import sys

# App Store Connect's accepted sizes (portrait; landscape is the same turned)
SIZES = {"iphone": [(1320, 2868), (1290, 2796), (1260, 2736)],
         "ipad": [(2064, 2752), (2048, 2732)]}


def png_size(path):
    with open(path, "rb") as f:
        head = f.read(24)
    if head[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("not a PNG file")
    return struct.unpack(">II", head[16:24])


def fits(kind, size):
    w, h = size
    return (min(w, h), max(w, h)) in SIZES[kind]


def check(kind, folder):
    """The problems, one line each ([] when every screenshot fits)."""
    pngs = sorted(f for f in os.listdir(folder) if f.lower().endswith(".png"))
    if not pngs:
        return [f"{folder}: no screenshots"]
    problems = []
    for name in pngs:
        try:
            size = png_size(os.path.join(folder, name))
        except (OSError, ValueError) as e:
            problems.append(f"{name}: {e}")
            continue
        if not fits(kind, size):
            problems.append(f"{name}: {size[0]}×{size[1]} isn't a {kind} size App Store Connect takes "
                            f"({', '.join(f'{a}×{b}' for a, b in SIZES[kind])}, or turned)")
    return problems


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] not in SIZES:
        raise SystemExit(__doc__)
    found = check(sys.argv[1], sys.argv[2])
    for p in found:
        print(p)
    if not found:
        print(f"check_screenshots: every {sys.argv[1]} screenshot fits")
    sys.exit(1 if found else 0)
