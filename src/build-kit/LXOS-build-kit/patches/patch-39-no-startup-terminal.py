#!/usr/bin/env python3
"""patch-39-no-startup-terminal.py - NORMAL mode starts clean: no terminal,
no on-screen keyboard popping up at every login (asked for on 5 Dec 2026).

Both were started from /etc/xdg/openbox/autostart. They also have entries in
/etc/xdg/autostart/ (lxos-terminal, lxos-keyboard) which do not run today
(openbox-xdg-autostart needs python3-xdg, not installed) but WOULD start them
again if that is ever fixed - so those get Hidden=true too.

The programs stay installed. To get the keyboard back for one session, run
xvkbd; to bring them back at login, run --undo.

Usage (one line each):
  on the card:   sudo python3 patch-39-no-startup-terminal.py /
  on the tree:   sudo python3 patch-39-no-startup-terminal.py ~/lxos32-payload/payload
  check only:    sudo python3 patch-39-no-startup-terminal.py / --dry-run
  undo:          sudo python3 patch-39-no-startup-terminal.py / --undo
"""
import configparser
import os
import shutil
import subprocess
import sys

TAG = ".bak-p39"
MARK = "patch-39"

EDITS = {
    "etc/xdg/openbox/autostart": [
        ("# on-screen keyboard, ready to be raised whenever something needs typing\n"
         "(sleep 4; xvkbd -geometry 640x220+40+520 -windowmode 0 >/dev/null 2>&1 &) &\n",
         "# patch-39: no on-screen keyboard at login (it covered the desktop).\n"
         "# (sleep 4; xvkbd -geometry 640x220+40+520 -windowmode 0 >/dev/null 2>&1 &) &\n"),
        ("# a terminal open at the start, so there is always something clickable\n"
         "xterm -geometry 100x28+40+40 -fa Monospace -fs 11 &\n",
         "# patch-39: no terminal at login. The panel and desktop are clickable.\n"
         "# xterm -geometry 100x28+40+40 -fa Monospace -fs 11 &\n"),
    ],
    "etc/xdg/autostart/lxos-terminal.desktop": [
        ("X-GNOME-Autostart-enabled=true\n",
         "X-GNOME-Autostart-enabled=false\n# patch-39: not at login\nHidden=true\n"),
    ],
    "etc/xdg/autostart/lxos-keyboard.desktop": [
        ("X-GNOME-Autostart-enabled=true\n",
         "X-GNOME-Autostart-enabled=false\n# patch-39: not at login\nHidden=true\n"),
    ],
}


def fail(msg):
    print("ABORT: " + msg)
    print("Nothing was changed.")
    sys.exit(1)


def check_behaviour(path, rel):
    if rel.endswith(".desktop"):
        cp = configparser.ConfigParser(interpolation=None, strict=True)
        cp.optionxform = str
        cp.read(path)
        e = cp["Desktop Entry"]
        if e.get("Hidden") != "true" or not e.get("Exec"):
            raise ValueError("entry not hidden, or Exec lost")
    else:
        subprocess.run(["sh", "-n", path], check=True)
        live = [l for l in open(path) if l.strip() and not l.lstrip().startswith("#")]
        if any("xterm" in l or "xvkbd" in l for l in live):
            raise ValueError("xterm/xvkbd still started")
        if not any("lxpanel" in l for l in live) or not any("pcmanfm" in l for l in live):
            raise ValueError("panel or desktop lost")


def undo(base):
    n = 0
    for rel in EDITS:
        p = os.path.join(base, rel)
        if os.path.exists(p + TAG):
            shutil.copy2(p + TAG, p)
            os.remove(p + TAG)
            print("restored " + rel)
            n += 1
    print("undo: %d file(s)" % n)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    dry = "--dry-run" in sys.argv
    if len(args) != 1:
        fail("give the target: / for the card, or the payload folder")
    base = os.path.abspath(args[0])
    if "--undo" in sys.argv:
        return undo(base)

    plan = []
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
                fail("%s: expected text found %d times (needs exactly 1)" % (rel, c))
            text = text.replace(old, new)
        plan.append((rel, text))

    if dry:
        print("dry run OK: %d file(s) would change" % len(plan))
        return

    tmps = []
    for rel, text in plan:
        p = os.path.join(base, rel)
        t = p + ".p39tmp"
        with open(t, "w") as f:
            f.write(text)
        shutil.copymode(p, t)
        tmps.append((rel, p, t))
        try:
            check_behaviour(t, rel)
        except Exception as exc:                    # noqa: BLE001
            for _r, _p, tt in tmps:
                if os.path.exists(tt):
                    os.remove(tt)
            fail("%s does not pass its check after the edit: %s" % (rel, exc))
    for rel, p, t in tmps:
        shutil.copy2(p, p + TAG)
        os.replace(t, p)
        print("patched  " + rel)
    print("Takes effect at the next login (reboot, or a mode switch).")
    print("patch-39 done.")


if __name__ == "__main__":
    main()
