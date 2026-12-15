#!/usr/bin/env python3
"""patch-50-mode-switch.py - switching modes keeps VNC connected, with an animation.

Owner's request, 6 Dec 2026: "dont make the vnc crash while switching modes
instead add an animation". HDMI is dropped (adapter lost): VNC is the screen.

Before: lxos-set-mode ran "systemctl restart lightdm". That kills the X
server, so x11vnc died with it (lxos-vnc.service: status 3) and the viewer
dropped. Worse: on 5 Dec the Pi froze on exactly that step (NORMAL with
cairo-dock + xcompmgr -> EXPERT): the journal ends at the switch and the next
X server never wrote its log.

After: X is never restarted for a mode switch.
  lxos-session-x      now a small supervisor that lives for the whole login.
                      It runs the mode as a child and, on SIGUSR1, shows the
                      card, closes every process of the old mode (marked by
                      LXOS_MODE_GEN in their environment) and starts the new
                      one in the same X server.
  lxos-session-mode   the OLD lxos-session-x, unchanged except one comment
                      line: picks EASY / NORMAL / EXPERT.
  lxos-switch-anim    "Switching to NORMAL" + a spinning ring, full screen,
                      until the new mode's window is up (1.5 s .. 25 s).
  lxos-set-mode       signals the supervisor; restarts lightdm only if there
                      is none (old session, or something went wrong).
  lxos-easy           after a switch it no longer closes itself at once (that
                      left a bare screen until the card came up); the
                      supervisor closes it, or it closes after 15 s.
  lxos-vnc.service    drop-in: if x11vnc dies anyway (logout, reboot of X)
                      it is started again 5 s later.
  journald            drop-in: SyncIntervalSec=30s, so a freeze loses at most
                      30 s of log instead of 5 minutes (5 Dec lost ~3 min).

Usage (one line each):
  on the card:   sudo python3 patch-50-mode-switch.py /
  on the tree:   sudo python3 patch-50-mode-switch.py ~/lxos32-payload/payload
  check only:    sudo python3 patch-50-mode-switch.py / --dry-run
  undo:          sudo python3 patch-50-mode-switch.py / --undo
Needs next to it: lxos-session-x.p50  lxos-switch-anim
"""
import os
import shutil
import subprocess
import sys
import tempfile

TAG = ".bak-p50"
MARK = "patch-50"
HERE = os.path.dirname(os.path.abspath(__file__))

SESSION_X = "usr/local/bin/lxos-session-x"
SESSION_MODE = "usr/local/bin/lxos-session-mode"
ANIM = "usr/local/bin/lxos-switch-anim"
SET_MODE = "usr/local/sbin/lxos-set-mode"
EASY = "usr/local/bin/lxos-easy"
VNC_DROP = "etc/systemd/system/lxos-vnc.service.d/50-lxos-restart.conf"
JOURNAL_DROP = "etc/systemd/journald.conf.d/50-lxos-sync.conf"

OLD_SX_HEAD = "#!/bin/sh\n# lxos-session-x - start the desktop session named in /boot/firmware/SESSION.\n"
NEW_SM_HEAD = ("#!/bin/sh\n# lxos-session-mode - start the desktop session named in /boot/firmware/SESSION.\n"
               "# patch-50: this was lxos-session-x. lxos-session-x now runs it once per mode\n"
               "# and replaces it on a mode switch without restarting X (VNC stays up).\n")

SET_OLD = ("sync\n"
           "systemctl restart lightdm >/dev/null 2>&1 || true\n"
           "exit 0\n")
SET_NEW = ("sync\n"
           "# patch-50: switch inside the running X session - VNC stays connected and\n"
           "# the screen shows \"Switching to ...\". lxos-session-x left its pid here.\n"
           "U=$(id -u lxos 2>/dev/null || true)\n"
           "for PF in \"/run/user/$U/lxos-session.pid\" /tmp/lxos-session.pid; do\n"
           "  [ -n \"$U\" ] && [ -r \"$PF\" ] || continue\n"
           "  P=$(tr -dc 0-9 < \"$PF\")\n"
           "  [ -n \"$P\" ] || continue\n"
           "  if tr '\\0' ' ' 2>/dev/null < \"/proc/$P/cmdline\" | grep -q lxos-session-x &&\n"
           "     [ \"$(stat -c %u \"/proc/$P\" 2>/dev/null)\" = \"$U\" ] &&\n"
           "     kill -USR1 \"$P\" 2>/dev/null; then\n"
           "    exit 0\n"
           "  fi\n"
           "done\n"
           "# no live LXOS session to tell: the old way\n"
           "systemctl restart lightdm >/dev/null 2>&1 || true\n"
           "exit 0\n")

EASY_OLD = ("    # lightdm restarts the session; close anyway so EASY can never linger\n"
            "    if _ROOT is not None:\n"
            "        _ROOT.destroy()\n")
EASY_NEW = ("    # patch-50: lxos-session-x closes this window once the \"Switching to\"\n"
            "    # card covers the screen. Closing at once left a bare screen; the 15 s\n"
            "    # is only a backstop so EASY can never linger.\n"
            "    if _ROOT is not None:\n"
            "        _ROOT.after(15000, _ROOT.destroy)\n")

VNC_BODY = ("# patch-50: x11vnc exits when its X server goes (logout, X restart).\n"
            "# Start it again so the laptop only has to reconnect.\n"
            "[Service]\nRestart=on-failure\nRestartSec=5\n")
JOURNAL_BODY = ("# patch-50: write the journal to the card every 30 s (default 5 min), so a\n"
                "# freeze or power cut loses at most 30 s of log.\n"
                "[Journal]\nSyncIntervalSec=30s\n")


def fail(msg):
    print("ABORT: " + msg)
    print("Nothing was changed.")
    sys.exit(1)


def rd(base, rel):
    with open(os.path.join(base, rel)) as f:
        return f.read()


def write(base, rel, body, mode=0o644, backup=True):
    p = os.path.join(base, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    if backup and os.path.exists(p) and not os.path.exists(p + TAG):
        shutil.copy2(p, p + TAG)
    t = p + ".p50tmp"
    with open(t, "w") as f:
        f.write(body)
    if os.path.exists(p):
        shutil.copymode(p, t)
    os.chmod(t, mode)
    os.replace(t, p)
    print("wrote    " + rel)


def check_sh(body, name):
    with tempfile.NamedTemporaryFile("w", suffix=".sh", delete=False) as f:
        f.write(body)
    try:
        r = subprocess.run(["sh", "-n", f.name], capture_output=True, text=True)
    finally:
        os.remove(f.name)
    if r.returncode != 0:
        fail("%s does not parse: %s" % (name, r.stderr.strip()))


def check_py(body, name):
    try:
        compile(body, name, "exec")
    except SyntaxError as e:
        fail("%s does not compile: %s" % (name, e))


def check_set_mode(body):
    """Behaviour: the new lxos-set-mode signals a live supervisor and does NOT
    restart lightdm; with no supervisor it falls back to restarting lightdm."""
    d = tempfile.mkdtemp(prefix="p50-")
    try:
        bin_ = os.path.join(d, "bin")
        os.makedirs(bin_)
        log = os.path.join(d, "calls")
        # fake systemctl records the call; fake id says lxos is us
        with open(os.path.join(bin_, "systemctl"), "w") as f:
            f.write("#!/bin/sh\necho \"systemctl $*\" >> %s\n" % log)
        with open(os.path.join(bin_, "id"), "w") as f:
            f.write("#!/bin/sh\necho %d\n" % os.getuid())
        for n in ("systemctl", "id"):
            os.chmod(os.path.join(bin_, n), 0o755)
        boot = os.path.join(d, "boot")
        os.makedirs(boot)
        script = body.replace("BOOT=/boot/firmware; [ -d \"$BOOT\" ] || BOOT=/boot",
                              "BOOT=%s" % boot)
        script = script.replace("/etc/lxos/mode", os.path.join(d, "mode"))
        script = script.replace("mkdir -p /etc/lxos", "mkdir -p %s" % d)
        script = script.replace("\"/run/user/$U/lxos-session.pid\" /tmp/lxos-session.pid",
                                os.path.join(d, "pid"))
        sp = os.path.join(d, "lxos-set-mode")
        with open(sp, "w") as f:
            f.write(script)
        env = dict(os.environ, PATH=bin_ + ":" + os.environ["PATH"])
        # a fake supervisor whose cmdline says lxos-session-x
        sup_path = os.path.join(d, "lxos-session-x")
        flag = os.path.join(d, "got-usr1")
        with open(sup_path, "w") as f:
            f.write("#!/bin/sh\ntrap 'touch %s; exit 0' USR1\nwhile :; do sleep 0.1; done\n" % flag)
        os.chmod(sup_path, 0o755)
        sup = subprocess.Popen([sup_path])
        import time
        time.sleep(0.3)
        with open(os.path.join(d, "pid"), "w") as f:
            f.write("%d\n" % sup.pid)
        subprocess.run(["sh", sp, "normal"], env=env, timeout=20)
        sup.wait(timeout=5)
        a = os.path.exists(flag) and not os.path.exists(log)
        # no supervisor -> old way
        subprocess.run(["sh", sp, "easy"], env=env, timeout=20)
        b = os.path.exists(log) and "restart lightdm" in open(log).read()
        c = open(os.path.join(boot, "MODE")).read() == "easy\n"
        return a, b, c
    finally:
        shutil.rmtree(d)


def undo(base):
    for rel in (SESSION_X, SET_MODE, EASY):
        p = os.path.join(base, rel)
        if os.path.exists(p + TAG):
            shutil.copy2(p + TAG, p)
            os.remove(p + TAG)
            print("restored " + rel)
    for rel in (SESSION_MODE, ANIM, VNC_DROP, JOURNAL_DROP):
        p = os.path.join(base, rel)
        if os.path.exists(p) and MARK in open(p).read():
            os.remove(p)
            print("removed  " + rel)
            try:
                os.rmdir(os.path.dirname(p))      # only if empty
            except OSError:
                pass
    if base == "/":
        subprocess.run(["systemctl", "daemon-reload"])
        print("   the running session keeps the new switcher until the next login")
    print("undo done.")


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if len(args) != 1:
        fail("give the target: / for the card, or the payload folder")
    base = os.path.abspath(args[0])
    if "--undo" in sys.argv:
        return undo(base)

    # 1. preflight - every anchor exactly once, sources present
    try:
        sx_new = open(os.path.join(HERE, "lxos-session-x.p50")).read()
        anim = open(os.path.join(HERE, "lxos-switch-anim")).read()
    except OSError as e:
        fail("next to this script: %s" % e)
    if MARK not in sx_new or MARK not in anim:
        fail("lxos-session-x.p50 / lxos-switch-anim are not the patch-50 ones")
    sx = rd(base, SESSION_X)
    sm = rd(base, SET_MODE)
    ez = rd(base, EASY)
    done = MARK in sx
    if done:
        print("already patched: " + SESSION_X)
    else:
        if not sx.startswith(OLD_SX_HEAD) or sx.count("exec lxos-easy --expert") != 1:
            fail("%s is not the expected one (patch-43 EXPERT version)" % SESSION_X)
    if MARK not in sm and sm.count(SET_OLD) != 1:
        fail("%s: the lightdm restart block found %d times" % (SET_MODE, sm.count(SET_OLD)))
    if MARK not in ez and ez.count(EASY_OLD) != 1:
        fail("%s: the close-after-switch block found %d times" % (EASY, ez.count(EASY_OLD)))
    if base == "/":
        for tool in ("xwininfo", "python3", "systemctl"):
            if not shutil.which(tool):
                fail("%s is not installed" % tool)

    sm_body = NEW_SM_HEAD + sx[len(OLD_SX_HEAD):] if not done else None
    set_new = sm.replace(SET_OLD, SET_NEW) if MARK not in sm else None
    easy_new = ez.replace(EASY_OLD, EASY_NEW) if MARK not in ez else None

    # 2. behaviour checks before anything real changes
    check_sh(sx_new, "lxos-session-x")
    if sm_body:
        check_sh(sm_body, "lxos-session-mode")
    check_sh(set_new or sm, "lxos-set-mode")
    check_py(anim, "lxos-switch-anim")
    check_py(easy_new or ez, "lxos-easy")
    a, b, c = check_set_mode(set_new or sm)
    print("   %-44s %s" % ("set-mode: live session -> USR1, no restart", "OK" if a else "FAIL"))
    print("   %-44s %s" % ("set-mode: no session -> restart lightdm", "OK" if b else "FAIL"))
    print("   %-44s %s" % ("set-mode: writes the mode", "OK" if c else "FAIL"))
    if not (a and b and c):
        fail("lxos-set-mode behaviour test failed")

    if "--dry-run" in sys.argv:
        print("dry run OK")
        return

    # 3. new files first, the switch-over (session-x, set-mode) last
    write(base, ANIM, anim, 0o755, backup=False)
    if sm_body:
        write(base, SESSION_MODE, sm_body, 0o755, backup=False)
    write(base, VNC_DROP, VNC_BODY, 0o644, backup=False)
    write(base, JOURNAL_DROP, JOURNAL_BODY, 0o644, backup=False)
    if easy_new:
        write(base, EASY, easy_new, 0o755)
    if not done:
        write(base, SESSION_X, sx_new, 0o755)
    if set_new:
        write(base, SET_MODE, set_new, 0o755)

    if base == "/":
        subprocess.run(["systemctl", "daemon-reload"])
        subprocess.run(["systemctl", "restart", "systemd-journald"])
        print("   systemd reloaded; journald now syncs every 30 s")
        print("   the CURRENT login still has the old session: the next mode switch")
        print("   restarts X once (VNC reconnects by itself 5 s later); after that,")
        print("   every switch stays inside X.")
    print("patch-50 done.")


if __name__ == "__main__":
    main()
