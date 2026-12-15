#!/usr/bin/env python3
"""lxos-power-icon.py - the power-button icon, LXOS style (same base as
lxos-mode-icons.py), in a red tint so it stands apart. patch-54 ships the PNGs.

    python3 lxos-power-icon.py OUTDIR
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


def power(n):
    mi.TOP, mi.BOTTOM = (190, 70, 70), (140, 40, 44)
    im, s = mi.base(n)
    d = ImageDraw.Draw(im)
    N = n * s
    w = max(2, int(N * 0.075))
    cx, cy, R = N / 2, N * 0.54, N * 0.27
    d.arc([cx - R, cy - R, cx + R, cy + R], start=-50, end=230, fill=(255, 255, 255, 255), width=w)
    d.line([(cx, N * 0.20), (cx, N * 0.52)], fill=(255, 255, 255, 255), width=w)
    r = w / 2
    for y in (N * 0.20, N * 0.52):                 # round the line ends
        d.ellipse([cx - r, y - r, cx + r, y + r], fill=(255, 255, 255, 255))
    return im.resize((n, n), Image.LANCZOS)


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "."
    os.makedirs(out, exist_ok=True)
    for n in (32, 48, 64, 128, 256):
        power(n).save(os.path.join(out, "lxos-power-%d.png" % n), optimize=True)
    print("icons written to", out)


if __name__ == "__main__":
    main()
