#!/usr/bin/env python3
"""patch-53-wifi-gui.py - a Wi-Fi window: join a network with the mouse only.

Owner, 8 Dec 2026: "add a GUI for wifi setup".

  lxos-wifi-gui       the window: Wi-Fi on, networks in range as big rows,
                      a password page with its own on-screen keyboard
                      (nothing installed - the image has no on-screen
                      keyboard), plain answers, Forget for saved networks
  lxos-wifi-helper    its root half, run through sudo -n: status / on /
                      scan / join / forget, every input checked; the
                      password comes on standard input, never on a command
                      line; a wrong password leaves nothing saved
  sudoers             /etc/sudoers.d/lxos-wifi: lxos may run ONLY the helper
  launchers           NORMAL: dock + menu (Settings). EASY and EXPERT: a
                      "WI-FI" button in the top bar
Uses NetworkManager like lxos-wifi / lxos-wifi-import / lxos-wifi-boot.
Nothing is joined or saved by the patch: no Wi-Fi details ship in the image.
"Turn Wi-Fi on" sets the Wi-Fi country (Raspberry Pi OS keeps the radio
blocked without one) - PR by default.

Usage (one line each):
  on the card:   sudo python3 patch-53-wifi-gui.py /
  check only:    sudo python3 patch-53-wifi-gui.py / --dry-run
  undo:          sudo python3 patch-53-wifi-gui.py / --undo
Needs next to it: lxos-wifi-gui  lxos-wifi-helper  lxos-wifi-icons/
"""
import configparser
import os
import shutil
import subprocess
import sys
import tempfile

TAG = ".bak-p53"
MARK = "patch-53"
HERE = os.path.dirname(os.path.abspath(__file__))

GUI = ("usr/local/bin/lxos-wifi-gui", "lxos-wifi-gui", 0o755)
HELPER = ("usr/local/sbin/lxos-wifi-helper", "lxos-wifi-helper", 0o755)
SUDOERS = "etc/sudoers.d/lxos-wifi"
SUDOERS_BODY = ("# patch-53: the Wi-Fi window (lxos-wifi-gui) runs its root half without a\n"
                "# password. The helper checks every argument itself.\n"
                "lxos ALL=(root) NOPASSWD: /usr/local/sbin/lxos-wifi-helper\n")
ICON_SRC = os.path.join(HERE, "lxos-wifi-icons")
ICON_DIR = "usr/share/icons/lxos"
MENU = "usr/share/applications/lxos-wifi.desktop"
DOCK_TPL = "etc/lxos/cairo-dock/current_theme/launchers/09wifi.desktop"
DOCK_USER = "home/lxos/.config/lxos-dock/current_theme/launchers/09wifi.desktop"
EASY = "usr/local/bin/lxos-easy"
EASY_OLD = '    small("RESTART", restart).pack(side="right", padx=(8, 0))\n'
EASY_NEW = ('    # patch-53: join Wi-Fi from EASY and EXPERT too\n'
            '    small("WI-FI", lambda: subprocess.Popen(["/usr/local/bin/lxos-wifi-gui"])'
            ').pack(side="left", padx=(16, 0))\n' + EASY_OLD)

MENU_BODY = ("[Desktop Entry]\n"
             "# %s: join a Wi-Fi network with the mouse only\n"
             "Type=Application\n"
             "Name=Wi-Fi\n"
             "Comment=Join a wireless network\n"
             "Exec=/usr/local/bin/lxos-wifi-gui\n"
             "Icon=/usr/share/icons/lxos/lxos-wifi-128.png\n"
             "Terminal=false\n"
             "Categories=Settings;Network;\n" % MARK)
DOCK_BODY = ("#3.5.1\n"
             "# %s: the Wi-Fi window\n"
             "[Desktop Entry]\n"
             "Container=_MainDock_\n"
             "Name=Wi-Fi\n"
             "Icon=/usr/share/icons/lxos/lxos-wifi-128.png\n"
             "Exec=/usr/local/bin/lxos-wifi-gui\n"
             "prevent inhibate=false\n"
             "StartupWMClass=Tk\n"
             "Terminal=false\n"
             "ShowOnViewport=0\n"
             "Order=9\n"
             "Icon Type=0\n"
             "Type=Application\n"
             "Origin=\n" % MARK)


def fail(msg):
    print("ABORT: " + msg)
    print("Nothing was changed.")
    sys.exit(1)


def write_atomic(path, body, mode, binary=False):
    t = path + ".p53tmp"
    with open(t, "wb" if binary else "w") as f:
        f.write(body)
    os.chmod(t, mode)
    os.replace(t, path)


def new_files(base):
    out = [(GUI[0], open(os.path.join(HERE, GUI[1])).read(), GUI[2]),
           (HELPER[0], open(os.path.join(HERE, HELPER[1])).read(), HELPER[2]),
           (MENU, MENU_BODY, 0o644),
           (DOCK_TPL, DOCK_BODY, 0o644)]
    if os.path.isdir(os.path.join(base, os.path.dirname(DOCK_USER))):
        out.append((DOCK_USER, DOCK_BODY, 0o644))
    return out


def undo(base):
    p = os.path.join(base, EASY)
    if os.path.exists(p + TAG):
        shutil.copy2(p + TAG, p)
        os.remove(p + TAG)
        print("restored " + EASY)
    s = os.path.join(base, SUDOERS)
    if os.path.exists(s) and MARK in open(s).read():
        os.remove(s)
        print("removed  " + SUDOERS)
    for rel in (GUI[0], HELPER[0], MENU, DOCK_TPL, DOCK_USER):
        q = os.path.join(base, rel)
        if os.path.exists(q) and MARK in open(q, errors="replace").read():
            os.remove(q)
            print("removed  " + rel)
    for f in sorted(os.listdir(ICON_SRC)) if os.path.isdir(ICON_SRC) else []:
        q = os.path.join(base, ICON_DIR, f)
        if os.path.exists(q):
            os.remove(q)
            print("removed  %s/%s" % (ICON_DIR, f))
    print("undo done. (Wi-Fi networks joined meanwhile stay saved in NetworkManager.)")


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if len(args) != 1:
        fail("give the target: / for the card, or the payload folder")
    base = os.path.abspath(args[0])
    if "--undo" in sys.argv:
        return undo(base)

    # 1. preflight
    for rel, src, _m in (GUI, HELPER):
        sp = os.path.join(HERE, src)
        if not os.path.isfile(sp) or MARK not in open(sp).read():
            fail("%s (patch-53 version) must be next to this script" % src)
    icons = sorted(os.listdir(ICON_SRC)) if os.path.isdir(ICON_SRC) else []
    if "lxos-wifi-128.png" not in icons:
        fail("lxos-wifi-icons/lxos-wifi-128.png missing next to this script")
    for f in icons:
        q = os.path.join(base, ICON_DIR, f)
        if os.path.exists(q) and open(q, "rb").read() != open(os.path.join(ICON_SRC, f), "rb").read():
            fail("%s/%s exists and differs" % (ICON_DIR, f))
    files = new_files(base)
    for rel, body, _m in files:
        q = os.path.join(base, rel)
        if os.path.exists(q) and MARK not in open(q, errors="replace").read():
            fail("%s exists and is not patch-53's" % rel)
        if not os.path.isdir(os.path.dirname(q)):
            fail("%s: folder missing" % os.path.dirname(rel))
    s = os.path.join(base, SUDOERS)
    if os.path.exists(s) and MARK not in open(s).read():
        fail("%s exists and is not patch-53's" % SUDOERS)
    ez = open(os.path.join(base, EASY)).read()
    easy_new = None
    if MARK not in ez:
        if ez.count(EASY_OLD) != 1:
            fail("%s: the RESTART button line found %d times" % (EASY, ez.count(EASY_OLD)))
        if "import subprocess" not in ez:
            fail("%s does not import subprocess" % EASY)
        easy_new = ez.replace(EASY_OLD, EASY_NEW)

    # 2. behaviour checks before anything changes
    for name, body in (("lxos-wifi-gui", files[0][1]), ("lxos-wifi-helper", files[1][1]),
                       ("lxos-easy", easy_new or ez)):
        try:
            compile(body, name, "exec")
        except SyntaxError as e:
            fail("%s does not compile: %s" % (name, e))
    for rel, body, _m in files[2:]:
        cp = configparser.ConfigParser(interpolation=None, strict=True)
        cp.optionxform = str
        cp.read_string(body)
        if cp.get("Desktop Entry", "Exec") != "/usr/local/bin/lxos-wifi-gui":
            fail("%s: bad Exec" % rel)
    if shutil.which("visudo"):
        with tempfile.NamedTemporaryFile("w", delete=False) as f:
            f.write(SUDOERS_BODY)
        r = subprocess.run(["visudo", "-c", "-q", "-f", f.name], capture_output=True, text=True)
        os.remove(f.name)
        if r.returncode != 0:
            fail("the sudoers rule does not parse: %s" % (r.stderr or r.stdout).strip())
        print("   %-36s OK" % "sudoers rule parses (visudo -c)")
    if "--dry-run" in sys.argv:
        print("dry run OK: %d files, %d icons, sudoers, lxos-easy %s"
              % (len(files), len(icons), "edit" if easy_new else "unchanged"))
        return

    # 3. write: icons, programs, launchers, sudoers, then the EASY bar
    for f in icons:
        d = os.path.join(base, ICON_DIR, f)
        write_atomic(d, open(os.path.join(ICON_SRC, f), "rb").read(), 0o644, binary=True)
    print("wrote    %s/ (%d icons)" % (ICON_DIR, len(icons)))
    for rel, body, mode in files:
        q = os.path.join(base, rel)
        write_atomic(q, body, mode)
        st = os.stat(os.path.dirname(q))
        try:
            os.chown(q, st.st_uid if rel == DOCK_USER else 0, st.st_gid if rel == DOCK_USER else 0)
        except PermissionError:
            pass
        print("wrote    " + rel)
    write_atomic(s, SUDOERS_BODY, 0o440)
    try:
        os.chown(s, 0, 0)
    except PermissionError:
        pass
    print("wrote    " + SUDOERS)
    if easy_new:
        p = os.path.join(base, EASY)
        shutil.copy2(p, p + TAG)
        t = p + ".p53tmp"
        with open(t, "w") as f:
            f.write(easy_new)
        shutil.copymode(p, t)
        os.replace(t, p)
        print("patched  %s   (backup %s)" % (EASY, TAG))

    # 4. behaviour on the card: the owner can reach the helper, no password
    if base == "/" and os.geteuid() == 0:
        r = subprocess.run(["visudo", "-c", "-q"], capture_output=True, text=True)
        print("   %-36s %s" % ("whole sudoers still valid", "OK" if r.returncode == 0 else "FAIL"))
        if r.returncode != 0:
            os.remove(s)
            fail("sudoers broke - the new rule was removed again")
        r = subprocess.run(["runuser", "-u", "lxos", "--", "sudo", "-n", "/usr/local/sbin/lxos-wifi-helper",
                            "status"], capture_output=True, text=True, timeout=60)
        good = r.returncode == 0 and '"ok": true' in r.stdout
        print("   %-36s %s" % ("helper as lxos, no password", r.stdout.strip() if good else "FAIL " + r.stderr.strip()))
    print("patch-53 done.")


if __name__ == "__main__":
    main()
