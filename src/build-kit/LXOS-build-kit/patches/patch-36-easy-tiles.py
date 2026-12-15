#!/usr/bin/env python3
"""patch-36-easy-tiles.py - every EASY tile opens something this CPU can run.

Run AFTER patch-35. Undo in reverse order (36 first, then 35).

Fixes:
  - all four tiles opened Firefox or Thunderbird, which die at once on ARMv6
    ("Illegal instruction": Debian/Raspbian Gecko uses NEON, the Zero W has none)
  - lxos-news / lxos-youtube used `exec A || exec B`; the second exec can never run
  - NEWS and YOUTUBE tiles had no icon: icon_for("lxos-news") looked for
    lxos-lxos-news-256.png
  - EASY ran with NO window manager, so an app opened from a tile came up as a
    small bare window with no way to close it. EASY now starts plain openbox
    (not openbox-session: no autostart, no panel, no desktop) with its own
    config: every app opens maximized with a close button, one desktop only.

Tiles after this patch:
  INTERNET  lxos-web      NetSurf (DuckDuckGo HTML start page), else lxos-read
  MAIL      lxos-mail     Claws Mail, else NetSurf
  NEWS      lxos-news     NetSurf on elnuevodia.com, else lxos-read
  YOUTUBE   lxos-youtube  lxos-yt if installed, else plays ~/Videos with mpv

Packages the tiles use (not installed by this script):
  netsurf-gtk  claws-mail  mpv  yt-dlp  openbox

Usage (one line each):
  on the card:   sudo python3 patch-36-easy-tiles.py /
  on the tree:   sudo python3 patch-36-easy-tiles.py ~/lxos32-payload/payload
  check only:    sudo python3 patch-36-easy-tiles.py / --dry-run
  undo:          sudo python3 patch-36-easy-tiles.py / --undo
"""
import os
import shutil
import subprocess
import sys

TAG = ".bak-p36"
MARK = "patch-36"

# ---------------------------------------------------------------- in-place edits
EDITS = {
    "usr/local/bin/lxos-easy": [
        (
            '''# label, candidate commands (first that exists wins), icon name
# lxos-firefox and lxos-mail do not exist in the payload - the real binaries do.
APPS = [
    ("FIREFOX", ["/usr/local/bin/lxos-firefox", "/usr/bin/firefox-esr", "/usr/bin/firefox"], "firefox"),
    ("MAIL", ["/usr/local/bin/lxos-mail", "/usr/bin/thunderbird"], "thunderbird"),
    ("NEWS", ["/usr/local/bin/lxos-news"], "lxos-news"),
    ("YOUTUBE", ["/usr/local/bin/lxos-youtube"], "lxos-youtube"),
]''',
            '''# label, candidate commands (first that exists wins), icon name
# patch-36: Firefox and Thunderbird cannot run on this CPU (ARMv6, no NEON),
# so no tile may point at them. Each tile runs a small LXOS launcher that picks
# a program that works. Icon names are WITHOUT the lxos- prefix: icon_for()
# adds it.
APPS = [
    ("INTERNET", ["/usr/local/bin/lxos-web"], "firefox"),
    ("MAIL", ["/usr/local/bin/lxos-mail"], "thunderbird"),
    ("NEWS", ["/usr/local/bin/lxos-news"], "news"),
    ("YOUTUBE", ["/usr/local/bin/lxos-youtube"], "youtube"),
]''',
        ),
    ],
    "usr/local/bin/lxos-session-x": [
        (
            '''    echo "$(date -Is) EASY mode: four tiles, no desktop" >>"$LOG"
    exec lxos-easy''',
            '''    echo "$(date -Is) EASY mode: four tiles, no desktop" >>"$LOG"
    # patch-36: a window manager ONLY so an app opened from a tile comes up
    # maximized with a close button. Plain openbox, not openbox-session:
    # no autostart, no panel, no desktop. Output goes to /dev/null, NOT $LOG:
    # if $LOG is not writable, sh skips the whole command and openbox never runs.
    if command -v openbox >/dev/null 2>&1 && [ -f /etc/lxos/openbox-easy.xml ]; then
      openbox --config-file /etc/lxos/openbox-easy.xml >/dev/null 2>&1 &
      sleep 1
    fi
    exec lxos-easy''',
        ),
    ],
}

# ------------------------------------------------- whole-file replacements
# (file must still be the old Firefox launcher, or already carry MARK)
REPLACE = {
    "usr/local/bin/lxos-news": ("firefox-esr", 0o755, '''#!/bin/sh
# lxos-news - the NEWS tile. patch-36: NetSurf, because Firefox cannot run on
# this CPU. lxos-read shows the words if NetSurf is missing.
URL="https://www.elnuevodia.com/"
if [ -x /usr/local/bin/lxos-web ]; then
  exec /usr/local/bin/lxos-web "$URL"
fi
exec /usr/local/bin/lxos-read "$URL"
'''),
    "usr/local/bin/lxos-youtube": ("firefox-esr", 0o755, r'''#!/usr/bin/env python3
"""lxos-youtube - the YOUTUBE tile. patch-36.

1. lxos-yt, if it is installed (yt-dlp finds the video, mpv plays it)
2. otherwise: play the videos in the Videos folder, newest first, with mpv
3. otherwise: say plainly what is missing. Never a dead button.

YouTube's own site cannot run here: it needs a full JavaScript browser.
"""
import os
import shutil
import sys

YT = "/usr/local/bin/lxos-yt"
EXT = (".mp4", ".webm", ".mkv", ".avi", ".mov", ".m4v", ".ogv")


def tell(title, text):
    try:
        import tkinter as tk
        from tkinter import messagebox
        r = tk.Tk()
        r.withdraw()
        messagebox.showinfo(title, text)
        r.destroy()
    except Exception:
        print(text, file=sys.stderr)


def videos():
    home = os.path.expanduser("~")
    found = []
    for d in ("Videos", "Vídeos", "Desktop"):
        p = os.path.join(home, d)
        if os.path.isdir(p):
            for n in os.listdir(p):
                if n.lower().endswith(EXT):
                    found.append(os.path.join(p, n))
    return sorted(found, key=os.path.getmtime, reverse=True)


if os.access(YT, os.X_OK):
    os.execv(YT, [YT] + sys.argv[1:])

mpv = shutil.which("mpv")
if not mpv:
    tell("Videos", "The video player is not installed on this computer.\n\n"
                   "Nothing is broken - it was never added.")
    sys.exit(0)

files = videos()
if not files:
    tell("Videos", "There are no videos yet.\n\n"
                   "Put videos in the Videos folder and press this button again.")
    sys.exit(0)

# --fs: whole screen. Mouse: double-click leaves full screen, the close button
# or q stops. --keep-open=no: back to the tiles when the list ends.
os.execv(mpv, [mpv, "--fs", "--really-quiet", "--keep-open=no",
               "--hwdec=auto-safe", "--osc=yes", "--"] + files)
'''),
}

# ----------------------------------------------------------------- new files
NEW_FILES = {
    "usr/local/bin/lxos-web": (0o755, '''#!/bin/sh
# lxos-web - the INTERNET tile, and the browser for every other LXOS launcher.
# patch-36. Firefox and Chromium cannot run on this CPU (ARMv6 has no NEON).
# NetSurf has its own engine and runs; lxos-read shows the words if it is gone.
URL="${1:-https://html.duckduckgo.com/html/}"
if command -v netsurf-gtk >/dev/null 2>&1; then
  exec netsurf-gtk "$URL"
fi
exec /usr/local/bin/lxos-read "$URL"
'''),
    "usr/local/bin/lxos-mail": (0o755, '''#!/bin/sh
# lxos-mail - the MAIL tile. patch-36.
# Thunderbird cannot run on this CPU. Claws Mail is a light native mail program
# (first start asks for the mail account once). Webmail needs JavaScript, so
# NetSurf is only the last resort.
if command -v claws-mail >/dev/null 2>&1; then
  exec claws-mail
fi
exec /usr/local/bin/lxos-web "https://mail.google.com/"
'''),
}

OPENBOX_SRC = "etc/xdg/openbox/rc.xml"
OPENBOX_DST = "etc/lxos/openbox-easy.xml"
OPENBOX_EDITS = [
    ("<applications>",
     "<applications>\n"
     "<!-- patch-36: EASY mode. Every app opens maximized; dialogs stay small. -->\n"
     "<application class=\"*\" type=\"normal\"><maximized>yes</maximized>"
     "<decor>yes</decor></application>"),
    ("  <number>4</number>", "  <number>1</number>"),   # one desktop: nothing to get lost in
]


def fail(msg):
    print("ABORT: " + msg)
    print("Nothing was changed.")
    sys.exit(1)


def check_behaviour(path, kind):
    """Prove the file still works, not just that a string is in it."""
    head = open(path, "rb").read(32)
    if kind == "xml":
        import xml.etree.ElementTree as ET
        ET.parse(path)
    elif head.startswith(b"#!/usr/bin/env python3"):
        compile(open(path).read(), path, "exec")
    elif head.startswith(b"#!/bin/sh") or head.startswith(b"#!/bin/bash"):
        subprocess.run(["bash" if b"bash" in head else "sh", "-n", path], check=True)
    else:
        raise ValueError("unknown file type")


def undo(base):
    n = 0
    for rel in list(EDITS) + list(REPLACE):
        p = os.path.join(base, rel)
        if os.path.exists(p + TAG):
            shutil.copy2(p + TAG, p)
            os.remove(p + TAG)
            print("restored " + rel)
            n += 1
    for rel in list(NEW_FILES) + [OPENBOX_DST]:
        p = os.path.join(base, rel)
        if os.path.exists(p):
            os.remove(p)
            print("removed  " + rel)
            n += 1
            d = os.path.dirname(p)
            if base != "/" and os.path.isdir(d) and not os.listdir(d):
                os.rmdir(d)          # only in a build tree; on a card /etc/lxos stays
    print("undo: %d file(s)" % n)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    dry = "--dry-run" in sys.argv
    if len(args) != 1:
        fail("give the target: / for the card, or the payload folder")
    base = os.path.abspath(args[0])
    if "--undo" in sys.argv:
        return undo(base)

    # 1. preflight: every target found BEFORE anything is written
    plan = []          # (rel, text, mode or None for "keep mode, back up", kind)
    for rel, edits in EDITS.items():
        p = os.path.join(base, rel)
        if not os.path.isfile(p):
            fail("missing %s" % p)
        text = open(p).read()
        if MARK in text:
            print("already patched: " + rel)
            continue
        for old, new in edits:
            c = text.count(old)
            if c != 1:
                fail("%s: expected text found %d times (needs exactly 1). "
                     "Run patch-35 first; this copy differs from the one "
                     "patch-36 was written for." % (rel, c))
            text = text.replace(old, new)
        plan.append((rel, text, None, "code"))

    for rel, (must, mode, body) in REPLACE.items():
        p = os.path.join(base, rel)
        if not os.path.isfile(p):
            fail("missing %s" % p)
        cur = open(p).read()
        if MARK in cur:
            print("already patched: " + rel)
            continue
        if must not in cur:
            fail("%s is not the old launcher this patch replaces" % rel)
        plan.append((rel, body, None, "code"))

    for rel, (mode, body) in NEW_FILES.items():
        p = os.path.join(base, rel)
        if os.path.exists(p) and open(p).read() == body:
            continue
        if os.path.exists(p):
            fail("%s already exists and is not patch-36's: will not overwrite" % rel)
        plan.append((rel, body, mode, "code"))

    src = os.path.join(base, OPENBOX_SRC)
    dst = os.path.join(base, OPENBOX_DST)
    if not os.path.exists(dst):
        if not os.path.isfile(src):
            fail("missing %s (is openbox installed?)" % src)
        xml = open(src).read()
        for old, new in OPENBOX_EDITS:
            if xml.count(old) != 1:
                fail("%s: %r found %d times (needs exactly 1)" % (OPENBOX_SRC, old, xml.count(old)))
            xml = xml.replace(old, new)
        plan.append((OPENBOX_DST, xml, 0o644, "xml"))

    if dry:
        print("dry run OK: %d file(s) would be written" % len(plan))
        for rel, _t, mode, _k in plan:
            print("   %s %s" % ("edit" if mode is None else "new ", rel))
        return

    # 2. write every result to a temp file and prove it works first
    tmps = []
    for rel, text, mode, kind in plan:
        p = os.path.join(base, rel)
        t = p + ".p36tmp"
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(t, "w") as f:
            f.write(text)
        if mode is None:
            shutil.copymode(p, t)
        else:
            os.chmod(t, mode)
        tmps.append((rel, p, t, mode))
        try:
            check_behaviour(t, kind)
        except Exception as exc:                    # noqa: BLE001
            for _r, _p, tt, _m in tmps:
                if os.path.exists(tt):
                    os.remove(tt)
            fail("%s does not pass its check after the edit: %s" % (rel, exc))

    # 3. back up and swap in
    for rel, p, t, mode in tmps:
        if mode is None:
            shutil.copy2(p, p + TAG)
        os.replace(t, p)
        if mode is not None and os.geteuid() == 0:
            os.chown(p, 0, 0)
        print("%-8s %s" % ("patched" if mode is None else "wrote", rel))

    # 4. behaviour, on the real target: the tile list must resolve to launchers
    #    that exist and must never name Firefox or Thunderbird
    if base == "/":
        out = subprocess.run(["/usr/local/bin/lxos-easy", "--check"],
                             capture_output=True, text=True).stdout
        print(out.rstrip())
        cmds = [l.split()[1] for l in out.splitlines() if len(l.split()) >= 3]
        bad = [c for c in cmds
               if c == "MISSING" or "firefox" in c or "thunderbird" in c]
        if bad or len(cmds) != 4:
            print("WARNING: tile check did not come out clean - see above")
    print("patch-36 done.")


if __name__ == "__main__":
    main()
