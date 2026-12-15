#!/usr/bin/env python3
"""patch-37-system-fixes.py - seven bugs found on the working card, 5 Dec 2026.

Every one was seen on the real card, not guessed:

 1. apt fills RAM. /var/cache is a 96 MB tmpfs; apt keeps two ~43 MB index
    files and every download there. One `apt install` died with "No space left
    on device" while the SD card had 25 GB free.
    -> the whole apt cache (index + downloads) goes to /var/lib/lxos/apt-cache
 2. modules-load.d/lxos-eink.conf names spi_bcm2832 - no such module.
    systemd-modules-load logged "Failed to find module" on every boot.
 3. Logs never survived a reboot. journald.conf says Storage=persistent (the
    card-only edit), but drop-ins beat the main file, and they apply in NAME
    order: 10-lxos-volatile.conf and Raspberry Pi OS's own
    /usr/lib/.../40-rpi-volatile-storage.conf both say volatile. journalctl
    listed one boot only. -> 99-lxos-persistent.conf, which comes last
 4. The session could not write its own log. lxos-session-x runs as user lxos
    and appends to /var/lib/lxos-desktop.log (root, 0644): every line failed.
    -> tmpfiles.d makes it root:lxos 0664 on every boot
 5. "LXOS: the desktop did not start" appeared although the desktop DID start.
    lxos-desktop-safe looked for the session once, right after X answered;
    the session starts later (boot takes ~4 min). EASY mode was never
    recognised at all. -> wait up to 90 s, and know lxos-easy
 6. NetworkManager: 10-lxos-autoconnect says wifi.scan-rand-mac-address=no,
    50-lxos-mac-random says yes, and 50 wins. -> no, because brcmfmac (the Pi
    Zero W's Wi-Fi) is known to miss networks with scan randomisation. The
    per-connection random MAC (the privacy part) is kept.
 7. Two lxpanel bars. /etc/xdg/lxpanel/LXDE/panels/ holds `panel` (top) AND
    `panel.dpkg-dist` (bottom, left by a package upgrade); lxpanel loads every
    file in that folder. -> the .dpkg-dist is moved to /etc/lxos/disabled/

Usage (one line each):
  on the card:   sudo python3 patch-37-system-fixes.py /
  on the tree:   sudo python3 patch-37-system-fixes.py ~/lxos32-payload/payload
  check only:    sudo python3 patch-37-system-fixes.py / --dry-run
  undo:          sudo python3 patch-37-system-fixes.py / --undo
"""
import glob
import os
import shutil
import subprocess
import sys

TAG = ".bak-p37"
MARK = "patch-37"

EDITS = {
    "etc/modules-load.d/lxos-eink.conf": [(
        "spi_bcm2835\nspi_bcm2832\n",
        "spi_bcm2835\n# patch-37: spi_bcm2832 removed - no such module, it failed every boot\n",
    )],
    "etc/NetworkManager/conf.d/50-lxos-mac-random.conf": [(
        "#   - the SSID is randomised too while scanning, so nearby APs cannot track you\n"
        "wifi.scan-rand-mac-address=yes\n",
        "# patch-37: scan randomisation OFF. It contradicted 10-lxos-autoconnect.conf\n"
        "# (this file won), and brcmfmac - the Zero W's Wi-Fi - is known to miss\n"
        "# networks with it on. The connection MAC below is still random.\n"
        "wifi.scan-rand-mac-address=no\n",
    )],
    "usr/local/sbin/lxos-desktop-safe": [(
        "if ! pgrep -f 'xfce4-session|openbox' >/dev/null 2>&1; then\n",
        "# patch-37: the session starts AFTER X answers - on this CPU often a minute\n"
        "# later. Looking once raced it and showed a false alarm. EASY mode runs\n"
        "# lxos-easy, which the old pattern never matched.\n"
        "SESS='xfce4-session|openbox|lxos-easy'\n"
        "i=0\n"
        "while [ $i -lt 45 ] && ! pgrep -f \"$SESS\" >/dev/null 2>&1; do sleep 2; i=$((i + 1)); done\n"
        "if pgrep -f \"$SESS\" >/dev/null 2>&1; then note \"session found after $((i * 2))s\"; fi\n"
        "if ! pgrep -f \"$SESS\" >/dev/null 2>&1; then\n",
    )],
}

NEW_FILES = {
    "etc/systemd/journald.conf.d/99-lxos-persistent.conf": (0o644,
        "# patch-37: logs survive a power-off, so the line that names a boot\n"
        "# failure is still there afterwards. journald applies drop-ins in NAME\n"
        "# order across /etc and /usr/lib: Raspberry Pi OS ships\n"
        "# /usr/lib/systemd/journald.conf.d/40-rpi-volatile-storage.conf, which beat\n"
        "# both journald.conf and 10-lxos-volatile.conf. 99 comes last.\n"
        "[Journal]\nStorage=persistent\nSystemMaxUse=32M\n"),
    "etc/apt/apt.conf.d/90lxos-apt-cache-on-disk": (0o644,
        "// patch-37: /var/cache is a 96 MB tmpfs - RAM, on a 427 MB machine.\n"
        "// apt's two index caches (~43 MB each) and its downloads filled it and\n"
        "// installs failed with 'No space left on device'. Turning the index cache\n"
        "// off made every apt command take over a minute on this CPU, so the whole\n"
        "// apt cache lives on the SD card instead.\n"
        "Dir::Cache \"/var/lib/lxos/apt-cache/\";\n"),
    "etc/tmpfiles.d/lxos-desktop-log.conf": (0o644,
        "# patch-37: lxos-session-x runs as user lxos and must be able to append\n"
        "# to the shared session log (root writes to it too).\n"
        "f /var/lib/lxos-desktop.log 0664 root lxos -\n"
        "z /var/lib/lxos-desktop.log 0664 root lxos -\n"),
}

NEW_DIRS = ["var/lib/lxos/apt-cache/archives/partial"]

MOVES = {   # from -> to (undo moves it back)
    "etc/xdg/lxpanel/LXDE/panels/panel.dpkg-dist":
        "etc/lxos/disabled/lxpanel-LXDE-panel.dpkg-dist",
}


def fail(msg):
    print("ABORT: " + msg)
    print("Nothing was changed.")
    sys.exit(1)


def check_behaviour(path, rel):
    head = open(path, "rb").read(32)
    if head.startswith(b"#!/bin/sh") or head.startswith(b"#!/bin/bash"):
        subprocess.run(["sh", "-n", path], check=True)
    elif rel.endswith(".conf") and ("journald" in rel or "NetworkManager" in rel):
        import configparser
        cp = configparser.ConfigParser(strict=True, interpolation=None)
        cp.read(path)
        if not cp.sections():
            raise ValueError("no [section] left")
        if "journald" in rel and cp.get("Journal", "Storage") != "persistent":
            raise ValueError("Storage is not persistent")
        if "NetworkManager" in rel and cp.get("device", "wifi.scan-rand-mac-address") != "no":
            raise ValueError("scan randomisation still on")
    elif "modules-load" in rel:
        mods = [l.strip() for l in open(path) if l.strip() and not l.startswith("#")]
        if "spi_bcm2832" in mods or "spi_bcm2835" not in mods:
            raise ValueError("module list wrong: %s" % mods)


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
    for src, dst in MOVES.items():
        s, d = os.path.join(base, src), os.path.join(base, dst)
        if os.path.exists(d) and not os.path.exists(s):
            shutil.move(d, s)
            print("moved back " + src)
            n += 1
    if base != "/":
        for d in ["var/lib/lxos/apt-cache/archives/partial", "var/lib/lxos/apt-cache/archives",
                  "var/lib/lxos/apt-cache",
                  "var/lib/lxos", "var/lib", "var", "etc/lxos/disabled", "etc/lxos",
                  "etc/tmpfiles.d", "etc/apt/apt.conf.d", "etc/apt"]:
            # only ever removed when EMPTY, i.e. when patch-37 created them
            p = os.path.join(base, d)
            if os.path.isdir(p) and not os.listdir(p):
                os.rmdir(p)
    print("undo: %d item(s). On a card /var/lib/lxos/apt-cache is left in place." % n)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    dry = "--dry-run" in sys.argv
    if len(args) != 1:
        fail("give the target: / for the card, or the payload folder")
    base = os.path.abspath(args[0])
    if "--undo" in sys.argv:
        return undo(base)

    # 1. preflight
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
        plan.append((rel, text, None))
    for rel, (mode, body) in NEW_FILES.items():
        p = os.path.join(base, rel)
        if os.path.exists(p):
            if open(p).read() == body:
                continue
            fail("%s exists and is not patch-37's: will not overwrite" % rel)
        plan.append((rel, body, mode))
    moves = []
    for src, dst in MOVES.items():
        s, d = os.path.join(base, src), os.path.join(base, dst)
        if os.path.exists(s):
            if os.path.exists(d):
                fail("%s and %s both exist" % (src, dst))
            moves.append((src, dst))
        elif not os.path.exists(d):
            print("nothing to move (not present): " + src)

    if dry:
        print("dry run OK: %d file(s), %d move(s)" % (len(plan), len(moves)))
        for rel, _t, mode in plan:
            print("   %s %s" % ("edit" if mode is None else "new ", rel))
        for s, d in moves:
            print("   move %s -> %s" % (s, d))
        return

    # 2. temp copies, checked before anything real changes
    tmps = []
    for rel, text, mode in plan:
        p = os.path.join(base, rel)
        t = p + ".p37tmp"
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(t, "w") as f:
            f.write(text)
        if mode is None:
            shutil.copymode(p, t)
        else:
            os.chmod(t, mode)
        tmps.append((rel, p, t, mode))
        try:
            check_behaviour(t, rel)
        except Exception as exc:                    # noqa: BLE001
            for _r, _p, tt, _m in tmps:
                if os.path.exists(tt):
                    os.remove(tt)
            fail("%s does not pass its check after the edit: %s" % (rel, exc))

    # 3. swap in
    for rel, p, t, mode in tmps:
        if mode is None:
            shutil.copy2(p, p + TAG)
        os.replace(t, p)
        if mode is not None and os.geteuid() == 0:
            os.chown(p, 0, 0)
        print("%-8s %s" % ("patched" if mode is None else "wrote", rel))
    for d in NEW_DIRS:
        os.makedirs(os.path.join(base, d), exist_ok=True)
    for s, d in moves:
        os.makedirs(os.path.dirname(os.path.join(base, d)), exist_ok=True)
        shutil.move(os.path.join(base, s), os.path.join(base, d))
        print("moved    %s -> %s" % (s, d))

    # 4. on the live card: make it take effect now, and prove it
    if base == "/" and os.geteuid() == 0:
        def sh(cmd):
            return subprocess.run(cmd, shell=True, capture_output=True, text=True)
        for f in glob.glob("/var/cache/apt/*.bin"):
            os.remove(f)
        sh("systemd-tmpfiles --create /etc/tmpfiles.d/lxos-desktop-log.conf")
        sh("systemctl restart systemd-journald && journalctl --flush")
        sh("systemctl restart systemd-modules-load")
        res = [
            ("apt: no cache in RAM",
             sh("apt-cache policy bash >/dev/null && ls /var/cache/apt/*.bin 2>/dev/null | wc -l").stdout.strip() == "0"),
            ("apt: cache on disk",
             os.path.exists("/var/lib/lxos/apt-cache/pkgcache.bin")),
            ("modules-load: no failure",
             sh("systemctl is-failed systemd-modules-load").stdout.strip() != "failed"
             and "spi_bcm2832" not in sh("journalctl -u systemd-modules-load -n 5 --since=-1min -o cat").stdout),
            ("journal: on disk",
             bool(glob.glob("/var/log/journal/*/system.journal"))
             and "Storage=persistent" in sh("systemd-analyze cat-config systemd/journald.conf"
                                             " | grep -E '^Storage=' | tail -1").stdout),
            ("session log: lxos can write",
             sh("su -s /bin/sh lxos -c 'test -w /var/lib/lxos-desktop.log'").returncode == 0),
            ("desktop-safe: parses", sh("sh -n /usr/local/sbin/lxos-desktop-safe").returncode == 0),
            ("lxpanel: one LXDE panel",
             os.listdir("/etc/xdg/lxpanel/LXDE/panels") == ["panel"]),
        ]
        for name, ok in res:
            print("   %-30s %s" % (name, "OK" if ok else "FAILED"))
        print("NetworkManager and lxpanel changes apply at the next reboot.")
    print("patch-37 done.")


if __name__ == "__main__":
    main()
