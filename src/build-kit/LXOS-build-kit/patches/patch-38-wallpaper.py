#!/usr/bin/env python3
"""patch-38-wallpaper.py - the LXOS wallpaper on the NORMAL (LXDE) desktop.

Backlog #7: there was no image in the payload and pcmanfm was set to plain
black (wallpaper_mode=color). EASY mode never runs pcmanfm, so it keeps its
own blue tile screen - this only changes NORMAL.

Needs, next to this script:
  lxos-wallpaper.png             1024x768, cropped from the left so the logo stays
  lxos-wallpaper-1920x1080.png   the original (optional; copied if present)

Usage (one line each):
  on the card:   sudo python3 patch-38-wallpaper.py /
  on the tree:   sudo python3 patch-38-wallpaper.py ~/lxos32-payload/payload
  check only:    sudo python3 patch-38-wallpaper.py / --dry-run
  undo:          sudo python3 patch-38-wallpaper.py / --undo
"""
import os
import shutil
import subprocess
import sys

TAG = ".bak-p38"
MARK = "patch-38"
HERE = os.path.dirname(os.path.abspath(__file__))
IMG_DIR = "usr/share/backgrounds/lxos"
IMAGES = [("lxos-wallpaper.png", True), ("lxos-wallpaper-1920x1080.png", False)]
WALL = "/usr/share/backgrounds/lxos/lxos-wallpaper.png"
CONF = "home/lxos/.config/pcmanfm/default/desktop-items-0.conf"
OLD = "wallpaper_mode=color\n"
NEW = ("# patch-38: LXOS wallpaper, NORMAL mode only (EASY never runs pcmanfm)\n"
       "wallpaper_mode=crop\n"
       "wallpaper=" + WALL + "\n")


def fail(msg):
    print("ABORT: " + msg)
    print("Nothing was changed.")
    sys.exit(1)


def is_png(path):
    return open(path, "rb").read(8) == b"\x89PNG\r\n\x1a\n"


def undo(base):
    n = 0
    p = os.path.join(base, CONF)
    if os.path.exists(p + TAG):
        st = os.stat(p)          # the live file's owner (the backup is root's)
        shutil.copy2(p + TAG, p)
        if os.geteuid() == 0:
            os.chown(p, st.st_uid, st.st_gid)
        os.remove(p + TAG)
        print("restored " + CONF)
        n += 1
    for name, _req in IMAGES:
        q = os.path.join(base, IMG_DIR, name)
        if os.path.exists(q):
            os.remove(q)
            print("removed  " + os.path.join(IMG_DIR, name))
            n += 1
    d = os.path.join(base, IMG_DIR)
    if os.path.isdir(d) and not os.listdir(d):
        os.rmdir(d)
    print("undo: %d item(s)" % n)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    dry = "--dry-run" in sys.argv
    if len(args) != 1:
        fail("give the target: / for the card, or the payload folder")
    base = os.path.abspath(args[0])
    if "--undo" in sys.argv:
        return undo(base)

    # 1. preflight
    imgs = []
    for name, required in IMAGES:
        src = os.path.join(HERE, name)
        if not os.path.isfile(src):
            if required:
                fail("%s must be next to this script" % name)
            continue
        if not is_png(src):
            fail("%s is not a PNG" % name)
        imgs.append((src, os.path.join(base, IMG_DIR, name)))
    p = os.path.join(base, CONF)
    if not os.path.isfile(p):
        fail("missing %s" % p)
    text = open(p).read()
    edit = None
    if MARK in text:
        print("already patched: " + CONF)
    else:
        if text.count(OLD) != 1:
            fail("%s: '%s' found %d times (needs exactly 1)" % (CONF, OLD.strip(), text.count(OLD)))
        if "\nwallpaper=" in text:
            fail("%s already names a wallpaper - will not override it" % CONF)
        edit = text.replace(OLD, NEW)

    if dry:
        print("dry run OK: %d image(s), config %s" % (len(imgs), "edit" if edit else "unchanged"))
        return

    # 2. images first (the config must never point at a file that is not there)
    for src, dst in imgs:
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copyfile(src, dst + ".p38tmp")
        os.chmod(dst + ".p38tmp", 0o644)
        if not is_png(dst + ".p38tmp"):
            os.remove(dst + ".p38tmp")
            fail("copy of %s is not a PNG" % src)
        os.replace(dst + ".p38tmp", dst)
        if os.geteuid() == 0:
            os.chown(dst, 0, 0)
        print("wrote    " + os.path.relpath(dst, base))

    # 3. config: same owner as before (it lives in the user's home)
    if edit:
        st = os.stat(p)
        shutil.copy2(p, p + TAG)
        with open(p + ".p38tmp", "w") as f:
            f.write(edit)
        shutil.copymode(p, p + ".p38tmp")
        if os.geteuid() == 0:
            os.chown(p + ".p38tmp", st.st_uid, st.st_gid)
        os.replace(p + ".p38tmp", p)
        print("patched  %s   (backup: %s%s)" % (CONF, os.path.basename(p), TAG))

    # 4. live card: show it now, and prove the file pcmanfm will read is right
    if base == "/":
        ok_conf = "wallpaper=" + WALL in open(p).read() and os.path.isfile(WALL)
        print("   %-34s %s" % ("config names an existing image", "OK" if ok_conf else "FAILED"))
        st = os.stat(p)
        print("   %-34s %s" % ("config still owned by lxos",
                               "OK" if st.st_uid == os.stat(os.path.dirname(p)).st_uid else "FAILED"))
        # Only if the desktop is running, and with the session's runtime dir:
        # without XDG_RUNTIME_DIR pcmanfm cannot find the running copy and starts
        # a second one that never exits.
        running = subprocess.run(["pgrep", "-u", str(st.st_uid), "-f", "pcmanfm --desktop"],
                                 capture_output=True).returncode == 0
        if running:
            r = subprocess.run(["runuser", "-u", "lxos", "--", "env", "DISPLAY=:0",
                                "XAUTHORITY=/home/lxos/.Xauthority",
                                "XDG_RUNTIME_DIR=/run/user/%d" % st.st_uid,
                                "timeout", "15", "pcmanfm", "--reconfigure"],
                               capture_output=True, text=True)
            print("   %-34s %s" % ("pcmanfm reloaded", "OK" if r.returncode == 0 else "FAILED (%d)" % r.returncode))
        else:
            print("   %-34s %s" % ("pcmanfm reloaded", "not running (EASY mode) - shows when NORMAL starts"))
    print("patch-38 done.")


if __name__ == "__main__":
    main()
