#!/usr/bin/env python3
"""patch-41-panel-icons.py - the LXDE top bar shows real icons.

Two blank squares on the bar (seen after patch-40 made it readable):
  1. Menu button: image=/usr/share/lxos/lx-menu.png, a file that was never
     shipped. -> the LX32 mark (lxos-mark-512.png), 64x64 copy as lx-menu.png
  2. Launch button: firefox-esr.desktop - Firefox dies at once on this CPU
     (ARMv6, no NEON) - followed by an empty Button {}.
     -> Internet button: the EASY globe icon, runs lxos-web (NetSurf); the
        empty button removed. Icons by full path: lookup by name drew blanks.

Needs, next to this script:
  lx-menu.png          64x64, made from lxos-mark-512.png
  lxos-mark-512.png    the original mark (copied too, for later use)

Run after patch-40 (same file).

Usage (one line each):
  on the card:   sudo python3 patch-41-panel-icons.py /
  on the tree:   sudo python3 patch-41-panel-icons.py ~/lxos32-payload/payload
  check only:    sudo python3 patch-41-panel-icons.py / --dry-run
  undo:          sudo python3 patch-41-panel-icons.py / --undo
"""
import os
import shutil
import subprocess
import sys

TAG = ".bak-p41"
MARK = "patch-41"
HERE = os.path.dirname(os.path.abspath(__file__))
PANEL = "etc/xdg/lxpanel/LXDE/panels/panel"
IMG_DIR = "usr/share/lxos"
IMAGES = ["lx-menu.png", "lxos-mark-512.png"]
OLD = ("  type=launchbar\n"
       "  Config {\n"
       "    Button {\n"
       "      id=/usr/share/applications/firefox-esr.desktop\n"
       "    }\n"
       "    Button {\n"
       "    }\n"
       "  }\n")
NEW = ("  type=launchbar\n"
       "  # patch-41: the web browser, not Firefox (Firefox cannot run on ARMv6).\n"
       "  # lxos-internet.desktop gives its Icon= as a full path: icon lookup by\n"
       "  # NAME draws blank squares on this desktop (firefox-esr and netsurf both\n"
       "  # did), and this lxpanel ignores image= on a button. Same globe and same\n"
       "  # program as the EASY INTERNET tile. The empty second button is removed.\n"
       "  Config {\n"
       "    Button {\n"
       "      id=/usr/share/applications/lxos-internet.desktop\n"
       "    }\n"
       "  }\n")
DESKTOP = "usr/share/applications/lxos-internet.desktop"
DESKTOP_BODY = ("[Desktop Entry]\n"
                "# patch-41: the Internet button on the NORMAL top bar\n"
                "Type=Application\n"
                "Name=Internet\n"
                "Comment=Browse the web (NetSurf)\n"
                "Exec=/usr/local/bin/lxos-web\n"
                "Icon=/usr/share/icons/lxos/lxos-firefox-48.png\n"
                "Terminal=false\n"
                "Categories=Network;WebBrowser;\n")


def fail(msg):
    print("ABORT: " + msg)
    print("Nothing was changed.")
    sys.exit(1)


def is_png(path):
    return open(path, "rb").read(8) == b"\x89PNG\r\n\x1a\n"


def undo(base):
    p = os.path.join(base, PANEL)
    if os.path.exists(p + TAG):
        shutil.copy2(p + TAG, p)
        os.remove(p + TAG)
        print("restored " + PANEL)
    q = os.path.join(base, DESKTOP)
    if os.path.exists(q):
        os.remove(q)
        print("removed  " + DESKTOP)
    for name in IMAGES:
        q = os.path.join(base, IMG_DIR, name)
        if os.path.exists(q):
            os.remove(q)
            print("removed  " + os.path.join(IMG_DIR, name))
    d = os.path.join(base, IMG_DIR)
    if os.path.isdir(d) and not os.listdir(d):
        os.rmdir(d)
    print("undo done.")


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if len(args) != 1:
        fail("give the target: / for the card, or the payload folder")
    base = os.path.abspath(args[0])
    if "--undo" in sys.argv:
        return undo(base)

    # 1. preflight
    for name in IMAGES:
        src = os.path.join(HERE, name)
        if not os.path.isfile(src) or not is_png(src):
            fail("%s must be next to this script, as a PNG" % name)
    p = os.path.join(base, PANEL)
    if not os.path.isfile(p):
        fail("missing %s" % p)
    text = open(p).read()
    if "image=/usr/share/lxos/lx-menu.png" not in text:
        fail("%s: the menu no longer points at /usr/share/lxos/lx-menu.png" % PANEL)
    new = None
    if MARK in text:
        print("already patched: " + PANEL)
    else:
        if text.count(OLD) != 1:
            fail("%s: launch bar block found %d times (needs exactly 1)" % (PANEL, text.count(OLD)))
        new = text.replace(OLD, NEW)
        if new.count("{") != new.count("}"):
            fail("braces do not balance after the edit")
        if new.count("Plugin {") != text.count("Plugin {"):
            fail("plugin count changed")
    for need in ("usr/local/bin/lxos-web", "usr/share/icons/lxos/lxos-firefox-48.png"):
        if not os.path.exists(os.path.join(base, need)):
            fail("%s is missing - the Internet button would be dead (run patch-36 first)" % need)

    if "--dry-run" in sys.argv:
        print("dry run OK: %d image(s), panel %s" % (len(IMAGES), "edit" if new else "unchanged"))
        return

    # 2. images first, so the panel never points at a missing file
    for name in IMAGES:
        dst = os.path.join(base, IMG_DIR, name)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copyfile(os.path.join(HERE, name), dst + ".p41tmp")
        os.chmod(dst + ".p41tmp", 0o644)
        os.replace(dst + ".p41tmp", dst)
        if os.geteuid() == 0:
            os.chown(dst, 0, 0)
        print("wrote    " + os.path.join(IMG_DIR, name))
    q = os.path.join(base, DESKTOP)
    if os.path.exists(q) and open(q).read() != DESKTOP_BODY:
        fail("%s exists and is not patch-41's" % DESKTOP)
    os.makedirs(os.path.dirname(q), exist_ok=True)
    with open(q + ".p41tmp", "w") as f:
        f.write(DESKTOP_BODY)
    os.chmod(q + ".p41tmp", 0o644)
    os.replace(q + ".p41tmp", q)
    print("wrote    " + DESKTOP)
    if new:
        shutil.copy2(p, p + TAG)
        with open(p + ".p41tmp", "w") as f:
            f.write(new)
        shutil.copymode(p, p + ".p41tmp")
        os.replace(p + ".p41tmp", p)
        print("patched  %s   (backup: panel%s)" % (PANEL, TAG))

    if base == "/" and subprocess.run(["pgrep", "-x", "lxpanel"], capture_output=True).returncode == 0:
        r = subprocess.run(["runuser", "-u", "lxos", "--", "env", "DISPLAY=:0",
                            "XAUTHORITY=/home/lxos/.Xauthority", "timeout", "15",
                            "lxpanelctl", "restart"], capture_output=True, text=True)
        print("   %-30s %s" % ("panel restarted", "OK" if r.returncode == 0 else "FAILED (%d)" % r.returncode))
    print("patch-41 done.")


if __name__ == "__main__":
    main()
