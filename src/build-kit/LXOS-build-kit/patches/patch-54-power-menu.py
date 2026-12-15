#!/usr/bin/env python3
"""patch-54-power-menu.py - a power button in the NORMAL top bar.

Owner, 8 Dec 2026: "add an power menu in normal taskbar".

A red power button at the right end of the top bar (after the clock) opens
lxos-power: "Turn off" / "Restart" / "Cancel", big buttons, the same
commands as EASY's TURN OFF / RESTART. Also in the menu (System).

lxpanel reads the user's copy (~/.config/lxpanel/LXDE/panels/panel) when
there is one, the system copy otherwise: the button is added to both. Icons
are given by full path: lookup by name draws blank squares on this desktop.

Usage (one line each):
  on the card:   sudo python3 patch-54-power-menu.py /
  check only:    sudo python3 patch-54-power-menu.py / --dry-run
  undo:          sudo python3 patch-54-power-menu.py / --undo
Needs next to it: lxos-power  lxos-power-icons/
"""
import configparser
import os
import shutil
import subprocess
import sys
import time

TAG = ".bak-p54"
MARK = "patch-54"
HERE = os.path.dirname(os.path.abspath(__file__))
PROG = "usr/local/bin/lxos-power"
ICON_SRC = os.path.join(HERE, "lxos-power-icons")
ICON_DIR = "usr/share/icons/lxos"
DESKTOP = "usr/share/applications/lxos-power.desktop"
PANELS = ["etc/xdg/lxpanel/LXDE/panels/panel", "home/lxos/.config/lxpanel/LXDE/panels/panel"]

DESKTOP_BODY = ("[Desktop Entry]\n"
                "# %s: Turn off / Restart\n"
                "Type=Application\n"
                "Name=Turn off\n"
                "Comment=Turn off or restart the computer\n"
                "Exec=/usr/local/bin/lxos-power\n"
                "Icon=/usr/share/icons/lxos/lxos-power-48.png\n"
                "Terminal=false\n"
                "Categories=System;\n" % MARK)
PLUGIN = ("Plugin {\n"
          "  type=launchbar\n"
          "  # %s: power button at the right end - Turn off / Restart\n"
          "  Config {\n"
          "    Button {\n"
          "      id=/usr/share/applications/lxos-power.desktop\n"
          "    }\n"
          "  }\n"
          "}\n" % MARK)


def fail(msg):
    print("ABORT: " + msg)
    print("Nothing was changed.")
    sys.exit(1)


def balanced(text):
    depth = 0
    for line in text.splitlines():
        s = line.split("#", 1)[0]
        depth += s.count("{") - s.count("}")
        if depth < 0:
            return False
    return depth == 0


def write_atomic(path, data, mode, like=None, binary=False):
    t = path + ".p54tmp"
    with open(t, "wb" if binary else "w") as f:
        f.write(data)
    if like:
        shutil.copymode(like, t)
        st = os.stat(like)
        try:
            os.chown(t, st.st_uid, st.st_gid)
        except PermissionError:
            pass
    else:
        os.chmod(t, mode)
    os.replace(t, path)


def as_lxos(cmd):
    return ["runuser", "-u", "lxos", "--", "env", "DISPLAY=:0", "HOME=/home/lxos",
            "XAUTHORITY=/home/lxos/.Xauthority"] + cmd


def lxpanel_running():
    return subprocess.run(["pgrep", "-x", "lxpanel"], capture_output=True).returncode == 0


def undo(base):
    for rel in PANELS:
        p = os.path.join(base, rel)
        if os.path.exists(p + TAG):
            shutil.copy2(p + TAG, p)
            os.remove(p + TAG)
            print("restored " + rel)
    for rel in (PROG, DESKTOP):
        p = os.path.join(base, rel)
        if os.path.exists(p) and MARK in open(p).read():
            os.remove(p)
            print("removed  " + rel)
    for f in sorted(os.listdir(ICON_SRC)) if os.path.isdir(ICON_SRC) else []:
        p = os.path.join(base, ICON_DIR, f)
        if os.path.exists(p):
            os.remove(p)
            print("removed  %s/%s" % (ICON_DIR, f))
    if base == "/" and lxpanel_running():
        subprocess.run(as_lxos(["lxpanelctl", "restart"]))
    print("undo done.")


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if len(args) != 1:
        fail("give the target: / for the card, or the payload folder")
    base = os.path.abspath(args[0])
    if "--undo" in sys.argv:
        return undo(base)

    # 1. preflight
    src = os.path.join(HERE, "lxos-power")
    if not os.path.isfile(src) or MARK not in open(src).read():
        fail("lxos-power (patch-54 version) must be next to this script")
    prog = open(src).read()
    icons = sorted(os.listdir(ICON_SRC)) if os.path.isdir(ICON_SRC) else []
    if "lxos-power-48.png" not in icons:
        fail("lxos-power-icons/lxos-power-48.png missing next to this script")
    for f in icons:
        q = os.path.join(base, ICON_DIR, f)
        if os.path.exists(q) and open(q, "rb").read() != open(os.path.join(ICON_SRC, f), "rb").read():
            fail("%s/%s exists and differs" % (ICON_DIR, f))
    for rel in (PROG, DESKTOP):
        q = os.path.join(base, rel)
        if os.path.exists(q) and MARK not in open(q).read():
            fail("%s exists and is not patch-54's" % rel)
    edits = {}
    for rel in PANELS:
        p = os.path.join(base, rel)
        if not os.path.exists(p):
            if rel == PANELS[0]:
                fail("%s missing" % rel)
            continue                              # no user copy: lxpanel uses the system one
        text = open(p).read()
        if MARK in text:
            print("already patched: " + rel)
            continue
        if not balanced(text) or "type=dclock" not in text:
            fail("%s is not the panel file this was written for" % rel)
        new = text.rstrip("\n") + "\n" + PLUGIN
        if not balanced(new):
            fail("%s: the new panel file is not balanced" % rel)
        edits[rel] = new

    # 2. behaviour checks
    try:
        compile(prog, "lxos-power", "exec")
    except SyntaxError as e:
        fail("lxos-power does not compile: %s" % e)
    cp = configparser.ConfigParser(interpolation=None)
    cp.optionxform = str
    cp.read_string(DESKTOP_BODY)
    if cp.get("Desktop Entry", "Exec") != "/usr/local/bin/lxos-power":
        fail("bad Exec")
    if "--dry-run" in sys.argv:
        print("dry run OK: program, %d icons, menu entry, %d panel file(s)" % (len(icons), len(edits)))
        return

    # 3. write: icons, program, menu entry, then the panels
    for f in icons:
        write_atomic(os.path.join(base, ICON_DIR, f), open(os.path.join(ICON_SRC, f), "rb").read(),
                     0o644, binary=True)
    print("wrote    %s/ (%d icons)" % (ICON_DIR, len(icons)))
    write_atomic(os.path.join(base, PROG), prog, 0o755)
    print("wrote    " + PROG)
    write_atomic(os.path.join(base, DESKTOP), DESKTOP_BODY, 0o644)
    print("wrote    " + DESKTOP)
    for rel, new in edits.items():
        p = os.path.join(base, rel)
        shutil.copy2(p, p + TAG)
        write_atomic(p, new, None, like=p + TAG)
        print("patched  %s   (backup %s)" % (rel, TAG))

    # 4. behaviour on the card: the bar reloads and stays up
    if base == "/" and os.geteuid() == 0 and lxpanel_running():
        subprocess.run(as_lxos(["lxpanelctl", "restart"]), capture_output=True)
        time.sleep(6)
        ok = lxpanel_running()
        print("   %-30s %s" % ("top bar reloaded", "OK" if ok else "lxpanel NOT running - run --undo"))
    elif base == "/":
        print("   the button shows the next time NORMAL is on screen")
    print("patch-54 done.")


if __name__ == "__main__":
    main()
