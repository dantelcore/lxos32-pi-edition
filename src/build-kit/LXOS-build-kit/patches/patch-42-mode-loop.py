#!/usr/bin/env python3
"""patch-42-mode-loop.py - a mode tap on the e-ink panel no longer freezes the Pi.

Found 5 Dec 2026 after the card froze for 15 minutes (journal of the frozen
boot: 46 x "systemctl daemon-reload" from lxos-eink.service, one every ~14 s):

  lxos-mode advanced   calls  lxos-eink mode normal
  lxos-eink mode normal calls lxos-mode advanced      -> and round again, forever
  (expert does the same: lxos-mode expert <-> lxos-eink mode expert)

Each NORMAL round also ran `systemctl daemon-reload`, ~13 s on this CPU, so
systemd was busy non-stop: logins, SSH and VNC all timed out. Any NORMAL or
EXPERT tap on the panel, or `sudo lxos-mode advanced` at the console, did it.

Fix:
  1. LXOS_MODE_SYNC=1 marks a call that is already the sync. Each script passes
     it on and does NOT call back when it sees it: one hop, never a loop.
  2. lxos-mode normal reloads systemd only when it really removed the autologin
     drop-in (the only unit file it touches); otherwise there is nothing to reload.

Usage (one line each):
  on the card:   sudo python3 patch-42-mode-loop.py /
  on the tree:   sudo python3 patch-42-mode-loop.py ~/lxos32-payload/payload
  check only:    sudo python3 patch-42-mode-loop.py / --dry-run
  undo:          sudo python3 patch-42-mode-loop.py / --undo
"""
import os
import shutil
import subprocess
import sys
import time

TAG = ".bak-p42"
MARK = "patch-42"

EDITS = {
    "usr/local/bin/lxos-eink": [(
        "          # keep the console session in step with the panel (lxos-mode owns that)\n"
        "          case $m in\n"
        "            easy)   /usr/local/bin/lxos-mode simple   >/dev/null 2>&1 || true ;;\n"
        "            normal) /usr/local/bin/lxos-mode advanced >/dev/null 2>&1 || true ;;\n"
        "            expert) /usr/local/bin/lxos-mode expert   >/dev/null 2>&1 || true ;;\n"
        "          esac\n",
        "          # keep the console session in step with the panel (lxos-mode owns that)\n"
        "          # patch-42: not when lxos-mode called us - it called back, forever.\n"
        "          if [[ -z ${LXOS_MODE_SYNC:-} ]]; then\n"
        "            case $m in\n"
        "              easy)   LXOS_MODE_SYNC=1 /usr/local/bin/lxos-mode simple   >/dev/null 2>&1 || true ;;\n"
        "              normal) LXOS_MODE_SYNC=1 /usr/local/bin/lxos-mode advanced >/dev/null 2>&1 || true ;;\n"
        "              expert) LXOS_MODE_SYNC=1 /usr/local/bin/lxos-mode expert   >/dev/null 2>&1 || true ;;\n"
        "            esac\n"
        "          fi\n",
    )],
    "usr/local/bin/lxos-mode": [
        ("    /usr/local/bin/lxos-eink mode easy >/dev/null 2>&1 || true\n",
         "    # patch-42: one hop only - lxos-eink must not call back\n"
         "    [[ -n ${LXOS_MODE_SYNC:-} ]] || LXOS_MODE_SYNC=1 /usr/local/bin/lxos-eink mode easy >/dev/null 2>&1 || true\n"),
        ("    /usr/local/bin/lxos-eink mode expert >/dev/null 2>&1 || true\n",
         "    # patch-42: one hop only - lxos-eink must not call back\n"
         "    [[ -n ${LXOS_MODE_SYNC:-} ]] || LXOS_MODE_SYNC=1 /usr/local/bin/lxos-eink mode expert >/dev/null 2>&1 || true\n"),
        ("    rm -f /etc/systemd/system/getty@tty1.service.d/autologin.conf 2>/dev/null || true\n"
         "    printf 'session=headless\\n' > /etc/lxos/session.conf 2>/dev/null || true\n"
         "    command -v systemctl >/dev/null 2>&1 && systemctl daemon-reload 2>/dev/null || true\n",
         "    # patch-42: daemon-reload takes ~13 s on this CPU and froze the Pi when\n"
         "    # it ran in a loop. Only reload when a unit file really went away.\n"
         "    if [[ -e /etc/systemd/system/getty@tty1.service.d/autologin.conf ]]; then\n"
         "      rm -f /etc/systemd/system/getty@tty1.service.d/autologin.conf 2>/dev/null || true\n"
         "      command -v systemctl >/dev/null 2>&1 && systemctl daemon-reload 2>/dev/null || true\n"
         "    fi\n"
         "    printf 'session=headless\\n' > /etc/lxos/session.conf 2>/dev/null || true\n"),
        ("    /usr/local/bin/lxos-eink mode normal >/dev/null 2>&1 || true\n",
         "    # patch-42: one hop only - lxos-eink must not call back\n"
         "    [[ -n ${LXOS_MODE_SYNC:-} ]] || LXOS_MODE_SYNC=1 /usr/local/bin/lxos-eink mode normal >/dev/null 2>&1 || true\n"),
    ],
}


def fail(msg):
    print("ABORT: " + msg)
    print("Nothing was changed.")
    sys.exit(1)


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


def reloads_so_far():
    out = subprocess.run("journalctl -b --no-pager -o cat | grep -c 'Reloading finished'",
                         shell=True, capture_output=True, text=True).stdout.strip()
    return int(out or 0)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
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

    if "--dry-run" in sys.argv:
        print("dry run OK: %d file(s) would change" % len(plan))
        return

    tmps = []
    for rel, text in plan:
        p = os.path.join(base, rel)
        t = p + ".p42tmp"
        with open(t, "w") as f:
            f.write(text)
        shutil.copymode(p, t)
        tmps.append((rel, p, t))
        r = subprocess.run(["bash", "-n", t], capture_output=True, text=True)
        if r.returncode != 0:
            for _r, _p, tt in tmps:
                if os.path.exists(tt):
                    os.remove(tt)
            fail("%s does not parse after the edit: %s" % (rel, r.stderr.strip()))
    for rel, p, t in tmps:
        shutil.copy2(p, p + TAG)
        os.replace(t, p)
        print("patched  " + rel)

    # behaviour, on the live card: every mode command must END, quickly, and
    # without a daemon-reload storm. Before this patch `lxos-mode advanced`
    # never returned.
    if base == "/" and os.geteuid() == 0:
        panel_before = open("/var/lib/lxos-eink/mode").read().strip() \
            if os.path.exists("/var/lib/lxos-eink/mode") else "normal"
        console_before = open("/etc/lxos-mode").read().strip() \
            if os.path.exists("/etc/lxos-mode") else "advanced"
        r0 = reloads_so_far()
        ok_all = True
        for cmd in (["/usr/local/bin/lxos-mode", "advanced"],
                    ["/usr/local/bin/lxos-eink", "mode", "normal"],
                    ["/usr/local/bin/lxos-mode", "expert"],
                    ["/usr/local/bin/lxos-eink", "mode", "expert"]):
            t0 = time.time()
            try:
                subprocess.run(cmd, capture_output=True, timeout=60)
                dt = time.time() - t0
                ok = dt < 45
            except subprocess.TimeoutExpired:
                dt, ok = 60, False
                subprocess.run(["pkill", "-f", "lxos-mode|lxos-eink mode"])
            ok_all &= ok
            print("   %-34s %s (%.0f s)" % (" ".join(c.split("/")[-1] for c in cmd),
                                           "returned" if ok else "DID NOT RETURN", dt))
        r1 = reloads_so_far()
        print("   %-34s %s (%d)" % ("systemd reloads caused", "OK" if r1 - r0 == 0 else "CHECK", r1 - r0))
        # put both mode files back where they were
        restore = {"simple": "simple", "advanced": "advanced"}.get(console_before, "advanced")
        subprocess.run(["/usr/local/bin/lxos-mode", restore], capture_output=True, timeout=60)
        subprocess.run(["/usr/local/bin/lxos-eink", "mode", panel_before], capture_output=True, timeout=60)
        print("   restored: console=%s panel=%s" % (restore, panel_before))
        if not ok_all:
            print("WARNING: a mode command did not return - run --undo and report")
    print("patch-42 done.")


if __name__ == "__main__":
    main()
