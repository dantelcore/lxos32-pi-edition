#!/usr/bin/env python3
"""lxos-wifi-icon.py - the Wi-Fi launcher icon, LXOS style (same base as
lxos-mode-icons.py). patch-53 ships the PNGs it makes.

    python3 lxos-wifi-icon.py OUTDIR
"""
import importlib.machinery
import os
import sys
import types

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
_l = importlib.machinery.SourceFileLoader("mi", os.path.join(HERE, "lxos-mode-icons.py"))
mi = types.ModuleType("mi")
_l.exec_module(mi)


def wifi(n):
    im, s = mi.base(n)
    d = ImageDraw.Draw(im)
    N = n * s
    w = max(2, int(N * 0.06))
    cx, cy = N / 2, N * 0.72
    for r in (0.44, 0.31, 0.18):
        R = N * r
        d.arc([cx - R, cy - R, cx + R, cy + R], start=225, end=315, fill=(255, 255, 255, 255), width=w)
    dot = N * 0.055
    d.ellipse([cx - dot, cy - dot, cx + dot, cy + dot], fill=(255, 255, 255, 255))
    return im.resize((n, n), Image.LANCZOS)


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "."
    os.makedirs(out, exist_ok=True)
    for n in (48, 64, 128, 256):
        wifi(n).save(os.path.join(out, "lxos-wifi-%d.png" % n), optimize=True)
    print("icons written to", out)


if __name__ == "__main__":
    main()
