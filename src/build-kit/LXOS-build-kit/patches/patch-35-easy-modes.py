#!/usr/bin/env python3
"""patch-35-easy-modes.py - EASY mode: tiles fill the screen, mode buttons work.

Fixes (backlog section 8):
  #1  mode buttons dead      -> sudoers drop-in + sudo -n, failure is SHOWN, not swallowed
  #4  EASY does not close    -> on success the EASY window exits itself
  (new) tiles in a small box  -> "-fullscreen" is only a request to a window
                                manager and the EASY session runs with none;
                                measured 758x288 on a 1024x768 screen
  #2  partly                 -> the e-ink EASY/NORMAL/EXPERT taps now also run
                                lxos-set-mode, so the screen follows the panel;
                                the boot-partition MODE file now wins over /etc

Usage (one line each):
  on the card:      sudo python3 patch-35-easy-modes.py /
  on the tree:      sudo python3 patch-35-easy-modes.py ~/lxos32-payload/payload
  check only:       sudo python3 patch-35-easy-modes.py / --dry-run

Safe to run twice. Nothing is written unless EVERY edit finds its target first.
Every changed file gets a .bak-p35 copy next to it. Undo: --undo
"""
import os
import shutil
import subprocess
import sys

TAG = ".bak-p35"
MARK = "patch-35"

EDITS = {
    "usr/local/bin/lxos-easy": [
        (  # fullscreen without a window manager
            '''    root.attributes("-fullscreen", True)
    root.configure(cursor="left_ptr")
    root.bind("<Escape>", lambda e: None)   # ESC must not drop out of EASY

    W = root.winfo_screenwidth()
    H = root.winfo_screenheight()
''',
            '''    root.configure(cursor="left_ptr")
    root.bind("<Escape>", lambda e: None)   # ESC must not drop out of EASY

    W = root.winfo_screenwidth()
    H = root.winfo_screenheight()
    # patch-35: "-fullscreen" is only a REQUEST to a window manager, and the
    # EASY session has none, so the tiles came up as a small box in the corner.
    # Size the window ourselves; still ask, in case a window manager is running.
    root.geometry("%dx%d+0+0" % (W, H))
    root.attributes("-fullscreen", True)
    global _ROOT
    _ROOT = root
''',
        ),
        (  # mode buttons: root via sudoers, visible failure, close on success
            '''def switch_mode(mode):
    subprocess.Popen(["/usr/local/sbin/lxos-set-mode", mode], start_new_session=True)''',
            '''_ROOT = None


def switch_mode(mode):
    # patch-35: lxos-set-mode writes /etc and /boot and restarts lightdm, which
    # all need root. Run as lxos it failed silently. sudo -n uses
    # /etc/sudoers.d/lxos-set-mode and never asks for a password.
    try:
        r = subprocess.run(["sudo", "-n", "/usr/local/sbin/lxos-set-mode", mode],
                           capture_output=True, text=True, timeout=30)
        ok, why = r.returncode == 0, (r.stderr or r.stdout or "").strip()
    except Exception as exc:                        # noqa: BLE001
        ok, why = False, str(exc)
    if not ok:
        from tkinter import messagebox
        messagebox.showerror("Could not switch",
                             "The mode did not change.\\n\\n%s" % (why or "unknown error"))
        return
    # lightdm restarts the session; close anyway so EASY can never linger
    if _ROOT is not None:
        _ROOT.destroy()''',
        ),
    ],
    "usr/local/bin/lxos-session-x": [
        (  # boot partition wins, so a PC can always get a card out of EASY
            '''MODE=$(tr -d '\\r\\n' < /etc/lxos/mode 2>/dev/null || true)
[ -z "$MODE" ] && MODE=$(tr -d '\\r\\n' < "$BOOT/MODE" 2>/dev/null || true)''',
            '''# patch-35: the boot partition wins - it is the copy anyone can edit from a PC
MODE=$(tr -d '\\r\\n' < "$BOOT/MODE" 2>/dev/null || true)
[ -z "$MODE" ] && MODE=$(tr -d '\\r\\n' < /etc/lxos/mode 2>/dev/null || true)''',
        ),
    ],
    "usr/local/lib/lxos/eink_ui.py": [
        (  # panel taps switch the screen too
            '''        _run("/usr/local/bin/lxos-mode %s >/dev/null 2>&1" % payload)
        return True''',
            '''        _run("/usr/local/bin/lxos-mode %s >/dev/null 2>&1" % payload)
        # patch-35: lxos-mode only changes the console menu; the X session
        # reads the file lxos-set-mode writes. Root here, so no sudo needed.
        _run("/usr/local/sbin/lxos-set-mode %s >/dev/null 2>&1" % payload, timeout=30)
        return True''',
        ),
    ],
}

NEW_FILES = {
    "etc/sudoers.d/lxos-set-mode": (0o440, (
        "# patch-35: EASY / NORMAL / EXPERT buttons switch mode, no password.\n"
        "lxos ALL=(root) NOPASSWD: /usr/local/sbin/lxos-set-mode easy, "
        "/usr/local/sbin/lxos-set-mode normal, /usr/local/sbin/lxos-set-mode expert\n")),
}


def fail(msg):
    print("ABORT: " + msg)
    print("Nothing was changed.")
    sys.exit(1)


def check_behaviour(path):
    """Prove the file still works, not just that a string is in it."""
    if path.endswith(".py") or open(path, "rb").read(64).startswith(b"#!/usr/bin/env python3"):
        compile(open(path).read(), path, "exec")
    elif open(path, "rb").read(16).startswith(b"#!/bin/sh"):
        subprocess.run(["sh", "-n", path], check=True)
    elif "sudoers" in path:
        visudo = shutil.which("visudo") or "/usr/sbin/visudo"
        if os.path.exists(visudo):
            subprocess.run([visudo, "-cf", path], check=True, stdout=subprocess.DEVNULL)


def undo(base):
    n = 0
    for rel in EDITS:
        p = os.path.join(base, rel)
        if os.path.exists(p + TAG):
            shutil.copy2(p + TAG, p)
            os.remove(p + TAG)
            print("restored " + rel)
            n += 1
    for rel in NEW_FILES:
        p = os.path.join(base, rel)
        if os.path.exists(p):
            os.remove(p)
            print("removed  " + rel)
            n += 1
            d = os.path.dirname(p)
            if base != "/" and not os.listdir(d):
                os.rmdir(d)
    print("undo: %d file(s)" % n)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    dry = "--dry-run" in sys.argv
    if len(args) != 1:
        fail("give the target: / for the card, or the payload folder")
    base = os.path.abspath(args[0])
    if "--undo" in sys.argv:
        return undo(base)

    # 1. preflight: every target must be found BEFORE anything is written
    plan = {}
    for rel, edits in EDITS.items():
        p = os.path.join(base, rel)
        if not os.path.isfile(p):
            fail("missing %s" % p)
        text = open(p).read()
        if MARK in text:
            print("already patched: " + rel)
            continue
        for old, _new in edits:
            c = text.count(old)
            if c != 1:
                fail("%s: expected text found %d times (needs exactly 1). "
                     "This copy differs from the one patch-35 was written for." % (rel, c))
            text = text.replace(old, _new)
        plan[rel] = text

    if dry:
        print("dry run OK: %d file(s) would change, %d new" % (len(plan), len(NEW_FILES)))
        return

    # 2. write EVERY result to a temp file and prove it works before touching
    #    a single real file
    tmps = []
    for rel, text in plan.items():
        p = os.path.join(base, rel)
        tmps.append((rel, p, p + ".p35tmp", text, None))
    for rel, (mode, body) in NEW_FILES.items():
        p = os.path.join(base, rel)
        if os.path.exists(p) and open(p).read() == body:
            continue
        tmps.append((rel, p, p + ".p35tmp", body, mode))
    for rel, p, tmp, text, mode in tmps:
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(tmp, "w") as f:
            f.write(text)
        if mode is None:
            shutil.copymode(p, tmp)
        else:
            os.chmod(tmp, mode)
        try:
            check_behaviour(tmp)
        except Exception as exc:                    # noqa: BLE001
            for _r, _p, t, _x, _m in tmps:
                if os.path.exists(t):
                    os.remove(t)
            fail("%s does not pass its check after the edit: %s" % (rel, exc))

    # 3. all checks passed: back up and swap in
    for rel, p, tmp, _text, mode in tmps:
        if mode is None:
            shutil.copy2(p, p + TAG)
        os.replace(tmp, p)
        if mode is not None and os.geteuid() == 0:
            os.chown(p, 0, 0)
        print("%-8s %s" % ("patched" if mode is None else "wrote", rel)
              + ("   (backup: %s%s)" % (os.path.basename(p), TAG) if mode is None else "  (mode %o)" % mode))

    print("patch-35 done.")


if __name__ == "__main__":
    main()
