#!/usr/bin/env python3
"""patch-45-eink-taps.py - e-ink mode buttons: easier to hit, no ghost taps.

Seen on the card, 5 Dec 2026 (/var/lib/lxos-eink/touch.log):
  1. taps landing LOW: image y 117-120, the boxes end at y 116 (screen 122).
     2 of 6 real taps missed. The 2 px gaps between buttons were misses too.
  2. GHOST taps: every mode tap was logged twice, 9-11 s apart, at the SAME
     raw point (20:43:11/22, 21:05:34/44, 21:09:34/43). The switch blocks the
     loop ~10 s; when it resumes, the GT1151 hands back the old touch. The
     1.2 s debounce had long expired, so the old touch switched the screen
     AGAIN: a second lightdm restart, VNC dropped twice.

Fix, all in /usr/local/lib/lxos/eink_ui.py:
  1. hit area of a mode button: 3 px higher, down to the screen's bottom
     edge, and 1 px wider each side (closes the gaps). The drawing is unchanged.
  2. same point again within 20 s = the old touch, ignored (a finger never
     lands on the exact same raw pixel twice); after an action the controller
     is drained for 1 s and the debounce starts from the END of the action.
  3. a tap on the mode the panel AND the screen are already in does nothing.

Usage (one line each):
  on the card:   sudo python3 patch-45-eink-taps.py /
  on the tree:   sudo python3 patch-45-eink-taps.py ~/lxos32-payload/payload
  check only:    sudo python3 patch-45-eink-taps.py / --dry-run
  undo:          sudo python3 patch-45-eink-taps.py / --undo
"""
import os
import shutil
import subprocess
import sys

TAG = ".bak-p45"
MARK = "patch-45"
REL = "usr/local/lib/lxos/eink_ui.py"

EDITS = [
    (   # 1. bigger hit area
        "    for key, x0, y0, x1, y1 in draw.strip_boxes():\n"
        "        if x0 <= ix <= x1 and y0 <= iy <= y1:\n"
        "            return key\n",
        "    for key, x0, y0, x1, y1 in draw.strip_boxes():\n"
        "        # patch-45: taps land LOW (y 117-120 seen, boxes end at 116). The\n"
        "        # area you can tap: 3 px higher, down to the bottom edge, and 1 px\n"
        "        # wider each side so the gaps between buttons are not misses.\n"
        "        y1 = H - 1 if y1 >= H - 10 else y1\n"
        "        if x0 - 1 <= ix <= x1 + 1 and y0 - 3 <= iy <= y1:\n"
        "            return key\n",
    ),
    (   # 3. same mode = nothing to do
        '    if kind == "mode":\n'
        "        set_mode(payload)\n",
        '    if kind == "mode":\n'
        "        # patch-45: already in this mode (panel AND screen): do nothing.\n"
        "        # Re-running it restarted the whole screen for no reason.\n"
        '        if payload == current_mode() and _read("/boot/firmware/MODE") == payload:\n'
        '            log("mode %s: already there, nothing to do" % payload)\n'
        "            return False\n"
        "        set_mode(payload)\n",
    ),
    (   # 2a. state for the ghost filter
        "    last = 0.0\n"
        "    last_refresh = time.time()\n",
        "    last = 0.0\n"
        "    last_p = None          # patch-45: raw point of the last real tap\n"
        "    ghost_seen = None\n"
        "    last_refresh = time.time()\n",
    ),
    (   # 2b. ignore the old touch handed back after a long action
        "        if p and now - last > 1.2:                # debounce: one tap per 1.2 s\n"
        "            last = now\n",
        "        # patch-45: the SAME raw point again within 20 s is the controller\n"
        "        # handing back the old touch after a long action, not a new tap.\n"
        "        if p and p == last_p and now - last < 20:\n"
        "            if ghost_seen != p:\n"
        '                log("TAP ignored: same point again (old touch) raw=(%d,%d)" % p)\n'
        "                ghost_seen = p\n"
        "            p = None\n"
        "        if p and now - last > 1.2:                # debounce: one tap per 1.2 s\n"
        "            last = now\n"
        "            last_p = p\n",
    ),
    (   # 2c. drain after an action; debounce from the end of it
        "            if acted:\n"
        "                time.sleep(1.5)\n"
        "                show(panel, build_page(draw, current_mode())[0])\n",
        "            if acted:\n"
        "                time.sleep(1.5)\n"
        "                show(panel, build_page(draw, current_mode())[0])\n"
        "                # patch-45: empty the controller, start the debounce now\n"
        "                t_drain = time.time() + 1.0\n"
        "                while time.time() < t_drain:\n"
        "                    raw_point(*touch)\n"
        "                    time.sleep(0.1)\n"
        "                last = time.time()\n",
    ),
]


def fail(msg):
    print("ABORT: " + msg)
    print("Nothing was changed.")
    sys.exit(1)


def restart_daemon(base):
    if base == "/" and os.geteuid() == 0:
        r = subprocess.run(["systemctl", "restart", "lxos-eink.service"],
                           capture_output=True, text=True, timeout=120)
        print("   %-30s %s" % ("lxos-eink restarted", "OK" if r.returncode == 0 else
                                "FAILED: " + r.stderr.strip()))


def undo(base):
    p = os.path.join(base, REL)
    if os.path.exists(p + TAG):
        shutil.copy2(p + TAG, p)
        os.remove(p + TAG)
        print("restored " + REL)
        restart_daemon(base)
    print("undo done.")


def behaviour(path):
    """Import the patched file and ask it what each tap hits."""
    code = (
        "import sys, importlib.util\n"
        "sys.argv=['x']\n"
        "s=importlib.util.spec_from_file_location('u', %r)\n"
        "u=importlib.util.module_from_spec(s); s.loader.exec_module(u)\n"
        "if u.draw is None: print('SKIP'); sys.exit(0)\n"
        "cases=[((47,105),'easy'),((47,120),'easy'),((108,120),'normal'),((128,116),'normal'),"
        "((212,111),'expert'),((83,100),'easy'),((84,100),'normal'),((47,60),None),((120,5),None)]\n"
        "bad=[(pt,want,u.strip_at(*pt)) for pt,want in cases if u.strip_at(*pt)!=want]\n"
        "print('OK' if not bad else 'BAD %%s' %% bad)\n" % path)
    env = dict(os.environ, PYTHONPATH=os.path.dirname(path), PYTHONDONTWRITEBYTECODE="1")
    r = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, env=env,
                       cwd=os.path.dirname(path))
    return (r.stdout.strip().splitlines() or ["no output: " + r.stderr.strip()[-200:]])[-1]


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if len(args) != 1:
        fail("give the target: / for the card, or the payload folder")
    base = os.path.abspath(args[0])
    if "--undo" in sys.argv:
        return undo(base)

    p = os.path.join(base, REL)
    if not os.path.isfile(p):
        fail("missing %s" % p)
    text = open(p).read()
    if MARK in text:
        print("already patched: " + REL)
        return
    for old, new in EDITS:
        c = text.count(old)
        if c != 1:
            fail("%s: expected text found %d times (needs exactly 1): %r" % (REL, c, old[:50]))
        text = text.replace(old, new)
    for need in ("def _read(", "def current_mode(", "\nW, H = ", "def raw_point("):
        if need not in text:
            fail("%s: %r not found - this is not the eink_ui.py patch-45 was written for" % (REL, need))

    if "--dry-run" in sys.argv:
        print("dry run OK: %s would change (%d edits)" % (REL, len(EDITS)))
        return

    t = p + ".p45tmp"
    with open(t, "w") as f:
        f.write(text)
    shutil.copymode(p, t)
    try:
        compile(text, t, "exec")
    except SyntaxError as exc:
        os.remove(t)
        fail("does not compile after the edit: %s" % exc)
    shutil.copy2(p, p + TAG)
    os.replace(t, p)
    print("patched  %s   (backup: eink_ui.py%s)" % (REL, TAG))

    res = behaviour(p)
    print("   %-30s %s" % ("tap hit-test (9 points)", res))
    if res.startswith("BAD"):
        print("WARNING: run --undo and report")
    restart_daemon(base)
    print("patch-45 done.")


if __name__ == "__main__":
    main()
