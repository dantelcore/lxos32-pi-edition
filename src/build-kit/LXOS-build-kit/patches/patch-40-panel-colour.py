#!/usr/bin/env python3
"""patch-40-panel-colour.py - the LXDE top bar is readable.

The LXOS panel (/etc/xdg/lxpanel/LXDE/panels/panel) asks for a dark bar
(tintcolor=#161c28) with light text (fontcolor=#e8f0fa), but has
transparent=0 and background=0. lxpanel only uses tintcolor when
transparent=1, so it drew the light GTK theme colour instead: light text on a
light bar, unreadable. It went unnoticed while a second, stock bottom bar
(panel.dpkg-dist, removed by patch-37) carried the menu and clock.

transparent=1 with alpha=255 is a solid bar in tintcolor - not see-through.

Usage (one line each):
  on the card:   sudo python3 patch-40-panel-colour.py /
  on the tree:   sudo python3 patch-40-panel-colour.py ~/lxos32-payload/payload
  check only:    sudo python3 patch-40-panel-colour.py / --dry-run
  undo:          sudo python3 patch-40-panel-colour.py / --undo
"""
import os
import re
import shutil
import subprocess
import sys

TAG = ".bak-p40"
MARK = "patch-40"
REL = "etc/xdg/lxpanel/LXDE/panels/panel"
OLD = "  transparent=0\n  tintcolor=#161c28\n  alpha=255\n"
NEW = ("  # patch-40: transparent=1 is what makes lxpanel use tintcolor; with\n"
       "  # alpha=255 the bar is solid dark, so the light text can be read.\n"
       "  transparent=1\n  tintcolor=#161c28\n  alpha=255\n")


def fail(msg):
    print("ABORT: " + msg)
    print("Nothing was changed.")
    sys.exit(1)


def global_block(text):
    m = re.search(r"^Global\s*\{(.*?)^\}", text, re.S | re.M)
    if not m:
        raise ValueError("no Global block")
    kv = {}
    for line in m.group(1).splitlines():
        line = line.strip()
        if "=" in line and not line.startswith("#"):
            k, v = line.split("=", 1)
            kv[k.strip()] = v.strip()
    return kv


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if len(args) != 1:
        fail("give the target: / for the card, or the payload folder")
    base = os.path.abspath(args[0])
    p = os.path.join(base, REL)

    if "--undo" in sys.argv:
        if os.path.exists(p + TAG):
            shutil.copy2(p + TAG, p)
            os.remove(p + TAG)
            print("restored " + REL)
        print("undo done.")
        return

    if not os.path.isfile(p):
        fail("missing %s" % p)
    text = open(p).read()
    if MARK in text:
        print("already patched: " + REL)
        return
    if text.count(OLD) != 1:
        fail("%s: expected settings found %d times (needs exactly 1)" % (REL, text.count(OLD)))
    new = text.replace(OLD, NEW)

    # behaviour: the Global block must now ask for a solid dark bar, and every
    # plugin block must still be there
    g = global_block(new)
    if not (g.get("transparent") == "1" and g.get("alpha") == "255"
            and g.get("tintcolor") == "#161c28" and g.get("edge") == "top"):
        fail("Global block is not what this patch expects after the edit: %s" % g)
    if new.count("Plugin {") != text.count("Plugin {"):
        fail("plugin count changed")

    if "--dry-run" in sys.argv:
        print("dry run OK: 1 file would change")
        return

    shutil.copy2(p, p + TAG)
    with open(p + ".p40tmp", "w") as f:
        f.write(new)
    shutil.copymode(p, p + ".p40tmp")
    os.replace(p + ".p40tmp", p)
    print("patched  %s   (backup: panel%s)" % (REL, TAG))

    if base == "/" and subprocess.run(["pgrep", "-x", "lxpanel"], capture_output=True).returncode == 0:
        r = subprocess.run(["runuser", "-u", "lxos", "--", "env", "DISPLAY=:0",
                            "XAUTHORITY=/home/lxos/.Xauthority", "timeout", "15",
                            "lxpanelctl", "restart"], capture_output=True, text=True)
        print("   %-30s %s" % ("panel restarted", "OK" if r.returncode == 0 else "FAILED (%d)" % r.returncode))
    print("patch-40 done.")


if __name__ == "__main__":
    main()
