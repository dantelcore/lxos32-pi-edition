#!/usr/bin/env python3
"""patch-47-cairo-dock.py - the NORMAL dock magnifies and bounces (macOS-like).

Owner's request, 5 Dec 2026: "add the bounce effect + magnification".
tint2 (patch-46) can do neither. cairo-dock can:
  - icons grow under the pointer (zoom max 1.6, wave width 220 px)
  - a launcher bounces when clicked, and keeps bouncing until its window opens
  - same six buttons, same LXOS icons by full path, same programs

Measured on the card before choosing it:
  - minimal install, 5 packages ~10 MB: cairo-dock-core +
    cairo-dock-animated-icons-plug-in (the "cairo-dock" meta-package wants 161,
    Nautilus and PulseAudio included - NOT used)
  - without a compositor its 1024x121 window is drawn BLACK (its fake
    transparency never engages here). xcompmgr -n fixes that: 2.5 MB RAM,
    GPU-accelerated (glamor on VC4). Idle CPU: xcompmgr 0 %, cairo-dock 0 %,
    Xorg 0 %. GPU memory, whole desktop + dock + NetSurf: ~42 MB of 256 MB.
  - reserves its 78 px (strut): maximized windows stop above it.

Started by /usr/local/bin/lxos-dock from the openbox autostart (NORMAL only).
If cairo-dock or xcompmgr is missing, or cairo-dock dies within 20 s, the
tint2 dock of patch-46 starts instead - never no dock.

Needs, next to this script:
  lxos-cairo-dock/     the theme: cairo-dock's own first-run defaults, edited
                       by lxos-cairo-dock-mkcd.py (kept for the record)
Packages (card): cairo-dock-core cairo-dock-animated-icons-plug-in xcompmgr

Run after patch-46. Undo before it.

Usage (one line each):
  on the card:   sudo python3 patch-47-cairo-dock.py /
  on the tree:   sudo python3 patch-47-cairo-dock.py ~/lxos32-payload/payload
  check only:    sudo python3 patch-47-cairo-dock.py / --dry-run
  undo:          sudo python3 patch-47-cairo-dock.py / --undo
"""
import os
import shutil
import subprocess
import sys
import time

TAG = ".bak-p47"
MARK = "patch-47"
HERE = os.path.dirname(os.path.abspath(__file__))
THEME_SRC = os.path.join(HERE, "lxos-cairo-dock")
THEME = "etc/lxos/cairo-dock"
WRAPPER = "usr/local/bin/lxos-dock"
AUTOSTART = "etc/xdg/openbox/autostart"
AUTO_OLD = "exec tint2 -c /etc/lxos/tint2-dock.rc >/dev/null 2>&1) &\n"
AUTO_NEW = ("exec /usr/local/bin/lxos-dock >/dev/null 2>&1) &\n"
            "# patch-47: lxos-dock = cairo-dock (magnify + bounce) over xcompmgr;\n"
            "# it falls back to the tint2 dock above if either is missing.\n")

WRAPPER_BODY = r'''#!/bin/sh
# lxos-dock - the NORMAL-mode dock. patch-47.
# cairo-dock: icons magnify under the pointer and bounce until the app opens.
# Its see-through background needs a compositor: xcompmgr (2.5 MB, GPU
# accelerated). If either is missing, or cairo-dock dies within 20 s, the
# tint2 dock (patch-46) starts instead - never no dock.
# Back to the LXOS default dock:  rm -rf ~/.config/lxos-dock  and log in again.
CFG="$HOME/.config/lxos-dock"
TPL=/etc/lxos/cairo-dock
if command -v cairo-dock >/dev/null 2>&1 && command -v xcompmgr >/dev/null 2>&1 && [ -d "$TPL" ]; then
  if [ ! -d "$CFG" ]; then
    mkdir -p "$HOME/.config" && cp -r "$TPL" "$CFG"
  fi
  if ! pgrep -u "$(id -u)" -x xcompmgr >/dev/null 2>&1; then
    xcompmgr -n >/dev/null 2>&1 &
    sleep 1
  fi
  cairo-dock -c -d "$CFG" >/dev/null 2>&1 &
  pid=$!
  sleep 20
  if kill -0 "$pid" 2>/dev/null; then
    exit 0
  fi
fi
exec tint2 -c /etc/lxos/tint2-dock.rc
'''


def fail(msg):
    print("ABORT: " + msg)
    print("Nothing was changed.")
    sys.exit(1)


def theme_files():
    out = []
    for d, _dirs, files in os.walk(THEME_SRC):
        for f in files:
            out.append(os.path.relpath(os.path.join(d, f), THEME_SRC))
    return sorted(out)


def procs(name):
    r = subprocess.run(["ps", "-C", name, "-o", "pid="], capture_output=True, text=True)
    return [int(x) for x in r.stdout.split()]


def stop_docks():
    for n in ("cairo-dock", "tint2", "xcompmgr"):
        for pid in procs(n):
            try:
                os.kill(pid, 15)
            except OSError:
                pass


def as_user(cmd):
    return ["runuser", "-u", "lxos", "--", "env", "DISPLAY=:0", "HOME=/home/lxos",
            "XAUTHORITY=/home/lxos/.Xauthority"] + cmd


def undo(base):
    p = os.path.join(base, AUTOSTART)
    if os.path.exists(p + TAG):
        shutil.copy2(p + TAG, p)
        os.remove(p + TAG)
        print("restored " + AUTOSTART)
    w = os.path.join(base, WRAPPER)
    if os.path.exists(w) and MARK in open(w).read():
        os.remove(w)
        print("removed  " + WRAPPER)
    t = os.path.join(base, THEME)
    if os.path.isdir(t):
        shutil.rmtree(t)
        print("removed  " + THEME + "/")
    if base == "/":
        stop_docks()
        if subprocess.run(["pgrep", "-x", "lxpanel"], capture_output=True).returncode == 0:
            subprocess.Popen(as_user(["setsid", "tint2", "-c", "/etc/lxos/tint2-dock.rc"]),
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            print("   tint2 dock started again")
        print("   note: ~/.config/lxos-dock (the user's copy) is left; harmless")
    print("undo done.")


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if len(args) != 1:
        fail("give the target: / for the card, or the payload folder")
    base = os.path.abspath(args[0])
    if "--undo" in sys.argv:
        return undo(base)

    # 1. preflight
    files = theme_files() if os.path.isdir(THEME_SRC) else []
    if "current_theme/cairo-dock.conf" not in files:
        fail("lxos-cairo-dock/ (the theme) must be next to this script")
    conf = open(os.path.join(THEME_SRC, "current_theme/cairo-dock.conf")).read()
    for need in ("modules=Animated icons\n", "show applications=false\n", "visibility=1\n",
                 "zoom max=1.6\n"):
        if need not in conf:
            fail("theme is not the LXOS one: %r missing" % need.strip())
    launchers = [f for f in files if f.startswith("current_theme/launchers/")]
    for f in launchers:
        body = open(os.path.join(THEME_SRC, f)).read()
        icon = [l[5:] for l in body.splitlines() if l.startswith("Icon=")][0]
        if not os.path.isfile(os.path.join(base, icon.lstrip("/"))):
            fail("%s: icon %s missing on the target" % (f, icon))
    if len(launchers) != 6:
        fail("expected 6 launchers in the theme, found %d" % len(launchers))
    if base == "/":
        for tool in ("cairo-dock", "xcompmgr", "tint2"):
            if not shutil.which(tool):
                fail("%s is not installed" % tool)
    p = os.path.join(base, AUTOSTART)
    text = open(p).read()
    new_auto = None
    if MARK in text:
        print("already patched: " + AUTOSTART)
    else:
        if text.count(AUTO_OLD) != 1:
            fail("%s: the patch-46 dock line found %d times - run patch-46 first"
                 % (AUTOSTART, text.count(AUTO_OLD)))
        new_auto = text.replace(AUTO_OLD, AUTO_NEW)
    w = os.path.join(base, WRAPPER)
    if os.path.exists(w) and open(w).read() != WRAPPER_BODY:
        fail("%s exists and is not patch-47's" % WRAPPER)

    if "--dry-run" in sys.argv:
        print("dry run OK: theme %d files, wrapper, autostart %s"
              % (len(files), "edit" if new_auto else "unchanged"))
        return

    # 2. check the shell pieces before anything real changes
    for body, name in ((WRAPPER_BODY, "wrapper"), (new_auto, "autostart")):
        if body is None:
            continue
        t = os.path.join(base, "tmp-p47-check")
        open(t, "w").write(body)
        r = subprocess.run(["sh", "-n", t], capture_output=True, text=True)
        os.remove(t)
        if r.returncode != 0:
            fail("%s does not parse: %s" % (name, r.stderr.strip()))

    # 3. theme and wrapper first, the autostart last
    t = os.path.join(base, THEME)
    if os.path.isdir(t):
        shutil.rmtree(t)
    for f in files:
        d = os.path.join(t, f)
        os.makedirs(os.path.dirname(d), exist_ok=True)
        shutil.copyfile(os.path.join(THEME_SRC, f), d)
        os.chmod(d, 0o644)
    for d, dirs, _f in os.walk(t):
        for x in dirs:
            os.chmod(os.path.join(d, x), 0o755)
    os.chmod(t, 0o755)
    print("wrote    %s/ (%d files)" % (THEME, len(files)))
    with open(w + ".p47tmp", "w") as f:
        f.write(WRAPPER_BODY)
    os.chmod(w + ".p47tmp", 0o755)
    os.replace(w + ".p47tmp", w)
    print("wrote    " + WRAPPER)
    if new_auto:
        shutil.copy2(p, p + TAG)
        with open(p + ".p47tmp", "w") as f:
            f.write(new_auto)
        shutil.copymode(p, p + ".p47tmp")
        os.replace(p + ".p47tmp", p)
        print("patched  " + AUTOSTART)

    # 4. behaviour: NORMAL on screen -> start it exactly as the session does
    if base == "/" and os.geteuid() == 0:
        if subprocess.run(["pgrep", "-x", "lxpanel"], capture_output=True).returncode == 0:
            stop_docks()
            time.sleep(1)
            subprocess.Popen(as_user(["setsid", "/usr/local/bin/lxos-dock"]),
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            time.sleep(26)
            ok = procs("cairo-dock") and procs("xcompmgr")
            print("   %-30s %s" % ("cairo-dock + xcompmgr", "OK" if ok else
                                    ("fell back to tint2" if procs("tint2") else "NO DOCK - run --undo")))
        else:
            print("   %-30s %s" % ("dock", "starts next time NORMAL is on screen"))
    print("patch-47 done.")


if __name__ == "__main__":
    main()
