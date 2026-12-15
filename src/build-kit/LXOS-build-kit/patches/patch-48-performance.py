#!/usr/bin/env python3
"""patch-48-performance.py - idle CPU and boot time, from the 5 Dec 2026 audit.

Measured on the card (Pi Zero W, single core), before the patch:

 1. e-ink daemon at IDLE: 15 % CPU, all day (eink_ui.py --touch, 150 ticks/10 s).
    Cause: gpiozero picks the lgpio backend, whose pin threads poll in a loop.
    The touch driver loaded and doing NOTHING: 13.5 %. Same driver, same
    0.15 s touch loop, backend RPi.GPIO: 0.5 % (chip still answers "1158").
    -> GPIOZERO_PIN_FACTORY=rpigpio for the three e-ink services (drop-ins).
       No code change; RPi.GPIO (python3-rpi.gpio 0.7.1a4) is installed.

 2. cloud-init: ~66 s on EVERY boot, in the critical chain to the desktop
    (cloud-init-main 40 s + local 20 s + network 5 s). Its seed files on the
    boot partition are the stock templates (comments only); first-boot setup
    finished long ago. LXOS Wi-Fi does not use it (lxos-wifi.txt via
    lxos-wifi-boot; nothing on the card reads network-config/user-data).
    -> /etc/cloud/cloud-init.disabled (cloud-init's own off switch).

 3. console-setup: 77-85 s on every boot after a mode change (1 s before).
    lxos-mode rewrote /etc/default/console-setup on EVERY mode change, even
    to the same font, and applied it with plain `setupcon`, which does not
    save the cache - so the next boot rebuilt font + keymap from scratch.
    -> only rewrite when the font really changes; `setupcon --save` so the
       cache is ready at once (in the background: a mode switch never waits).

 4. ModemManager: running (10 MB) on a board that has no modem; the only data
    port is the USB gadget. -> disabled (not removed).

Usage (one line each):
  on the card:   sudo python3 patch-48-performance.py /
  on the tree:   sudo python3 patch-48-performance.py ~/lxos32-payload/payload
  check only:    sudo python3 patch-48-performance.py / --dry-run
  undo:          sudo python3 patch-48-performance.py / --undo
Takes effect fully after a reboot; item 1 is applied at once (daemon restart).
"""
import os
import shutil
import subprocess
import sys
import time

TAG = ".bak-p48"
MARK = "patch-48"
UNITS = ["lxos-eink", "lxos-eink-early", "lxos-eink-selftest"]
DROPIN = ("[Service]\n"
          "# patch-48: gpiozero's default (lgpio) backend polls the pins in threads:\n"
          "# 13.5 % CPU with the panel idle. RPi.GPIO waits on interrupts: 0.5 %.\n"
          "Environment=GPIOZERO_PIN_FACTORY=rpigpio\n")
CLOUD_OFF = "etc/cloud/cloud-init.disabled"
CLOUD_BODY = ("# patch-48: cloud-init cost ~66 s on every boot and had nothing to do\n"
              "# (stock seed files, first boot long done). Delete this file to re-enable.\n")
MODE = "usr/local/bin/lxos-mode"
MODE_OLD = (
    "  if [[ $size == big ]]; then\n"
    "    sed -i 's/^FONTFACE=.*/FONTFACE=\"Terminus\"/; s/^FONTSIZE=.*/FONTSIZE=\"16x32\"/' \"$CS\" 2>/dev/null || true\n"
    "  else\n"
    "    sed -i 's/^FONTFACE=.*/FONTFACE=\"\"/; s/^FONTSIZE=.*/FONTSIZE=\"\"/' \"$CS\" 2>/dev/null || true\n"
    "  fi\n"
    "  command -v setupcon >/dev/null 2>&1 && setupcon 2>/dev/null || true\n")
MODE_NEW = (
    "  # patch-48: rewrite only on a REAL change, and save the cache at once.\n"
    "  # Rewriting it on every mode change made the next boot rebuild font and\n"
    "  # keymap: console-setup 77 s instead of 1 s.\n"
    "  local face=\"\" fsize=\"\"\n"
    "  if [[ $size == big ]]; then face=Terminus; fsize=16x32; fi\n"
    "  if grep -qx \"FONTFACE=\\\"$face\\\"\" \"$CS\" && grep -qx \"FONTSIZE=\\\"$fsize\\\"\" \"$CS\"; then\n"
    "    return 0\n"
    "  fi\n"
    "  sed -i \"s/^FONTFACE=.*/FONTFACE=\\\"$face\\\"/; s/^FONTSIZE=.*/FONTSIZE=\\\"$fsize\\\"/\" \"$CS\" 2>/dev/null || true\n"
    "  if command -v setupcon >/dev/null 2>&1; then\n"
    "    ( nice -n 10 setupcon --save >/dev/null 2>&1 & ) || true\n"
    "  fi\n")
MM_LINK = "etc/systemd/system/multi-user.target.wants/ModemManager.service"
MM_LINK2 = "etc/systemd/system/dbus-org.freedesktop.ModemManager1.service"


def fail(msg):
    print("ABORT: " + msg)
    print("Nothing was changed.")
    sys.exit(1)


def sh(cmd, timeout=120):
    return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)


def dropin(base, unit):
    return os.path.join(base, "etc/systemd/system/%s.service.d/50-lxos-gpio.conf" % unit)


def eink_cpu(seconds=10):
    pid = sh(["pgrep", "-f", "eink_ui.py --touch"]).stdout.split()
    if not pid:
        return None
    p = "/proc/%s/stat" % pid[0]

    def ticks():
        f = open(p).read().rsplit(")", 1)[1].split()
        return int(f[11]) + int(f[12])
    t1 = ticks()
    time.sleep(seconds)
    return (ticks() - t1) / os.sysconf("SC_CLK_TCK") / seconds * 100


def undo(base):
    live = base == "/" and os.geteuid() == 0
    for u in UNITS:
        d = dropin(base, u)
        if os.path.exists(d) and MARK in open(d).read():
            os.remove(d)
            print("removed  " + os.path.relpath(d, base))
            try:
                os.rmdir(os.path.dirname(d))
            except OSError:
                pass
    c = os.path.join(base, CLOUD_OFF)
    if os.path.exists(c) and MARK in open(c).read():
        os.remove(c)
        print("removed  " + CLOUD_OFF)
    m = os.path.join(base, MODE)
    if os.path.exists(m + TAG):
        shutil.copy2(m + TAG, m)
        os.remove(m + TAG)
        print("restored " + MODE)
    if os.path.exists(os.path.join(base, MM_LINK + TAG)):
        os.remove(os.path.join(base, MM_LINK + TAG))
        if live:
            sh(["systemctl", "enable", "--now", "ModemManager"])
        else:
            os.symlink("/usr/lib/systemd/system/ModemManager.service", os.path.join(base, MM_LINK))
            if not os.path.lexists(os.path.join(base, MM_LINK2)):
                os.symlink("/usr/lib/systemd/system/ModemManager.service", os.path.join(base, MM_LINK2))
        print("re-enabled ModemManager")
    if live:
        sh(["systemctl", "daemon-reload"])
        sh(["systemctl", "restart", "lxos-eink"])
    print("undo done.")


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if len(args) != 1:
        fail("give the target: / for the card, or the payload folder")
    base = os.path.abspath(args[0])
    live = base == "/" and os.geteuid() == 0
    if "--undo" in sys.argv:
        return undo(base)

    # 1. preflight
    for u in UNITS:
        if not os.path.isfile(os.path.join(base, "etc/systemd/system/%s.service" % u)):
            fail("%s.service missing" % u)
        d = dropin(base, u)
        if os.path.exists(d) and open(d).read() != DROPIN:
            fail("%s exists and is not patch-48's" % d)
    if not os.path.isdir(os.path.join(base, "usr/lib/python3/dist-packages/RPi/GPIO")):
        fail("python3-rpi.gpio is not installed - the e-ink panel would lose its pins")
    m = os.path.join(base, MODE)
    text = open(m).read()
    new_mode = None
    if MARK in text:
        print("already patched: " + MODE)
    else:
        if text.count(MODE_OLD) != 1:
            fail("%s: set_font found %d times (needs exactly 1)" % (MODE, text.count(MODE_OLD)))
        new_mode = text.replace(MODE_OLD, MODE_NEW)
    for seed in ("network-config", "user-data"):
        q = os.path.join(base, "boot/firmware", seed)
        if os.path.exists(q):
            real = [l for l in open(q, errors="replace") if l.strip() and not l.lstrip().startswith("#")]
            if real:
                fail("%s has real settings (%d lines) - cloud-init is in use, not disabling"
                     % (q, len(real)))
    if "--dry-run" in sys.argv:
        print("dry run OK: 3 drop-ins, cloud-init off, lxos-mode %s, ModemManager off"
              % ("edit" if new_mode else "unchanged"))
        return

    # 2. lxos-mode: prove it parses and behaves before swapping it in
    if new_mode:
        t = m + ".p48tmp"
        open(t, "w").write(new_mode)
        shutil.copymode(m, t)
        r = sh(["bash", "-n", t])
        if r.returncode != 0:
            os.remove(t)
            fail("lxos-mode does not parse: " + r.stderr.strip())
        # run set_font on a scratch copy of the config, twice: the 2nd must be a no-op
        import tempfile
        tmpd = tempfile.mkdtemp()
        cs = os.path.join(tmpd, "console-setup")
        open(cs, "w").write('CODESET="guess"\nFONTFACE=""\nFONTSIZE=""\n')
        fn = new_mode.split("set_font() {", 1)[1].split("\n}\n", 1)[0]
        probe = ("CS=%s\nsetupcon(){ :; }\nset_font() {%s\n}\n"
                 "set_font big; a=$(stat -c %%Y.%%s \"$CS\"; cat \"$CS\")\n"
                 "touch -d @1 \"$CS\"; b=$(stat -c %%Y \"$CS\")\n"
                 "set_font big; c=$(stat -c %%Y \"$CS\")\n"
                 "grep -qx 'FONTFACE=\"Terminus\"' \"$CS\" && grep -qx 'FONTSIZE=\"16x32\"' \"$CS\" && [ \"$b\" = \"$c\" ] || exit 9\n"
                 "set_font normal; grep -qx 'FONTFACE=\"\"' \"$CS\" && grep -qx 'FONTSIZE=\"\"' \"$CS\" || exit 8\n"
                 % (cs, fn))
        r = sh(["bash", "-c", probe])
        shutil.rmtree(tmpd)
        if r.returncode != 0:
            os.remove(t)
            fail("set_font does not behave (code %d): big/same/normal test failed" % r.returncode)
        shutil.copy2(m, m + TAG)
        os.replace(t, m)
        print("patched  %s   (font test: change, no-op on same, back: OK)" % MODE)

    # 3. drop-ins and the cloud-init switch
    for u in UNITS:
        d = dropin(base, u)
        os.makedirs(os.path.dirname(d), exist_ok=True)
        open(d + ".p48tmp", "w").write(DROPIN)
        os.chmod(d + ".p48tmp", 0o644)
        os.replace(d + ".p48tmp", d)
        print("wrote    " + os.path.relpath(d, base))
    c = os.path.join(base, CLOUD_OFF)
    os.makedirs(os.path.dirname(c), exist_ok=True)
    if not os.path.exists(c):
        open(c, "w").write(CLOUD_BODY)
        print("wrote    " + CLOUD_OFF)

    # 4. ModemManager off (marker file records that WE turned it off)
    mm = os.path.join(base, MM_LINK)
    if os.path.lexists(mm):
        open(mm + TAG, "w").write("patch-48 disabled ModemManager\n")
        if live:
            sh(["systemctl", "disable", "--now", "ModemManager"])
        else:
            os.remove(mm)
            if os.path.lexists(os.path.join(base, MM_LINK2)):
                os.remove(os.path.join(base, MM_LINK2))
        print("disabled ModemManager")

    # 5. behaviour on the card: the daemon must come back, draw, and be cheap
    if live:
        before = eink_cpu(10)
        sh(["systemctl", "daemon-reload"])
        sh(["systemctl", "restart", "lxos-eink"], timeout=180)
        time.sleep(25)
        env = sh(["systemctl", "show", "-p", "Environment", "lxos-eink"]).stdout.strip()
        active = sh(["systemctl", "is-active", "lxos-eink"]).stdout.strip()
        log = open("/var/lib/lxos-eink/touch.log").read().splitlines()[-4:]
        drawn = any("first frame drawn" in l or "touch loop started" in l for l in log)
        after = eink_cpu(10)
        print("   %-30s %s" % ("backend", "OK" if "rpigpio" in env else "CHECK: " + env))
        print("   %-30s %s" % ("e-ink daemon", "OK" if active == "active" and drawn else
                                "CHECK (%s) - run --undo" % active))
        if before is not None and after is not None:
            print("   %-30s %.1f %% -> %.1f %%" % ("e-ink idle CPU", before, after))
        print("   reboot to see the boot-time savings (cloud-init, console-setup)")
    print("patch-48 done.")


if __name__ == "__main__":
    main()
