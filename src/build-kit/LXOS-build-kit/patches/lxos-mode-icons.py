#!/usr/bin/env python3
"""lxos-mode-icons.py - draw the EASY and EXPERT launcher icons in the LXOS style
(dark rounded square with a vertical grey gradient, white line art), like
/usr/share/icons/lxos/lxos-news-128.png. Kept for the record; patch-52 ships
the PNGs it makes.

    python3 lxos-mode-icons.py OUTDIR
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

TOP, BOTTOM = (96, 96, 108), (60, 60, 70)


def base(n):
    s = 4                                   # draw big, shrink: smooth edges
    N = n * s
    grad = Image.new("RGBA", (N, N))
    d = ImageDraw.Draw(grad)
    for y in range(N):
        t = y / (N - 1)
        c = tuple(int(TOP[i] + (BOTTOM[i] - TOP[i]) * t) for i in range(3)) + (255,)
        d.line([(0, y), (N, y)], fill=c)
    mask = Image.new("L", (N, N), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, N - 1, N - 1], radius=int(N * 0.22), fill=255)
    out = Image.new("RGBA", (N, N), (0, 0, 0, 0))
    out.paste(grad, (0, 0), mask)
    return out, s


def easy(n):
    im, s = base(n)
    d = ImageDraw.Draw(im)
    N = n * s
    w = max(2, int(N * 0.045))
    g, m = int(N * 0.06), int(N * 0.24)     # gap between tiles, margin
    t = (N - 2 * m - g) // 2
    for r in range(2):
        for c in range(2):
            x, y = m + c * (t + g), m + r * (t + g)
            d.rounded_rectangle([x, y, x + t, y + t], radius=int(t * 0.18),
                                outline=(255, 255, 255, 255), width=w)
    return im.resize((n, n), Image.LANCZOS)


def expert(n):
    im, s = base(n)
    d = ImageDraw.Draw(im)
    N = n * s
    w = max(2, int(N * 0.05))
    # ">" chevron
    x0, y0, x1, y1 = N * 0.24, N * 0.32, N * 0.46, N * 0.50
    d.line([(x0, y0), (x1, y1), (x0, N - y0)], fill=(255, 255, 255, 255), width=w, joint="curve")
    # "_" cursor
    d.line([(N * 0.52, N * 0.68), (N * 0.78, N * 0.68)], fill=(255, 255, 255, 255), width=w)
    return im.resize((n, n), Image.LANCZOS)


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "."
    os.makedirs(out, exist_ok=True)
    for name, fn in (("mode-easy", easy), ("mode-expert", expert)):
        for n in (48, 64, 128, 256):
            fn(n).save(os.path.join(out, "lxos-%s-%d.png" % (name, n)), optimize=True)
    print("icons written to", out)


if __name__ == "__main__":
    main()
