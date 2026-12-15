#!/usr/bin/env python3
"""patch-52-switch-fixes.py - mode switching, second round, + EASY/EXPERT launchers.

Owner, 8 Dec 2026: "remember adding a easy and expert apps in normal to swich
without eink". And what the first live test of patch-50 showed:

1. One press loaded NORMAL twice ("switch expert -> normal", then
   "switch normal -> normal"). A request for the mode that is already on is
   now ignored while that mode is running.
2. A second cairo-dock was left behind: it was forked by the old mode just
   after the last scan. kill_gen now scans again and again (TERM 3 s, then
   KILL) until nothing of the old mode is left.
3. The panel kept showing the old mode after a switch from the desktop:
   lxos-set-mode now also writes /var/lib/lxos-eink/mode, and the panel
   redraws as soon as that file changes (it only looked every 60 s).
4. The panel's Wi-Fi line read "/bin/sh: 1: iwgetid: not found" (iwgetid is
   not installed): the name now comes from NetworkManager.
5. NEW: "EASY mode" and "EXPERT mode" launchers in the NORMAL dock and in
   the menu (System). They run the same sudo -n lxos-set-mode as the EASY
   window's buttons, so they need no password.

Usage (one line each):
  on the card:   sudo python3 patch-52-switch-fixes.py /
  check only:    sudo python3 patch-52-switch-fixes.py / --dry-run
  undo:          sudo python3 patch-52-switch-fixes.py / --undo
Needs next to it: lxos-mode-icons/ (made by lxos-mode-icons.py)
Run after patch-50.
"""
import configparser
import os
import shutil
import subprocess
import sys
import tempfile

TAG = ".bak-p52"
MARK = "patch-52"
HERE = os.path.dirname(os.path.abspath(__file__))
ICON_SRC = os.path.join(HERE, "lxos-mode-icons")

SESSION_X = "usr/local/bin/lxos-session-x"
SET_MODE = "usr/local/sbin/lxos-set-mode"
EINK_UI = "usr/local/lib/lxos/eink_ui.py"
ICON_DIR = "usr/share/icons/lxos"
MENU = "usr/share/applications"
DOCK_TPL = "etc/lxos/cairo-dock/current_theme/launchers"
DOCK_USER = "home/lxos/.config/lxos-dock/current_theme/launchers"

EDITS = {
    SESSION_X: [
        ('''kill_gen() {
  p=$(gen_pids "$1")
  [ -z "$p" ] && return 0
  kill -TERM $p 2>/dev/null
  i=0
  while [ $i -lt 30 ]; do            # up to 3 s to close politely
    p=$(gen_pids "$1")
    [ -z "$p" ] && return 0
    sleep 0.1
    i=$((i + 1))
  done
  log "gen $1: still running after 3 s, SIGKILL: $(echo $p)"
  kill -KILL $p 2>/dev/null
  return 0
}
''', '''kill_gen() {
  # patch-52: scan again on every pass and signal whatever is there NOW - a
  # process forked between two scans (a dock starting late) escaped once.
  [ -n "$1" ] || return 0
  i=0
  while [ $i -lt 45 ]; do            # TERM for 3 s, then KILL, 4.5 s at most
    p=$(gen_pids "$1")
    [ -z "$p" ] && return 0
    if [ $i -lt 30 ]; then
      kill -TERM $p 2>/dev/null
    else
      [ $i -eq 30 ] && log "gen $1: still running after 3 s, SIGKILL: $(echo $p)"
      kill -KILL $p 2>/dev/null
    fi
    sleep 0.1
    i=$((i + 1))
  done
  log "gen $1: could not end: $(echo $(gen_pids "$1"))"
  return 0
}
'''),
        ('''    SWITCH=0
    NEW=$(mode_now)
    log "switch $CUR -> $NEW"
''', '''    SWITCH=0
    NEW=$(mode_now)
    # patch-52: a second press for the mode that is already on (a double
    # click, a tap while the card was still up) is not a new switch
    if [ "$NEW" = "$CUR" ] && kill -0 "$CHILD" 2>/dev/null; then
      log "already $CUR - request ignored"
      continue
    fi
    log "switch $CUR -> $NEW"
'''),
    ],
    SET_MODE: [
        ('''sync
# patch-50: switch inside the running X session''', '''# patch-52: tell the e-ink panel too, so it shows the new mode at once
if [ -d /var/lib/lxos-eink ]; then
  printf '%s\\n' "$MODE" > /var/lib/lxos-eink/mode 2>/dev/null || true
fi
sync
# patch-50: switch inside the running X session'''),
    ],
    EINK_UI: [
        ('''        if time.time() - last_refresh > 60:
            last_refresh = time.time()
''', '''        # patch-52: a mode switched from the desktop shows at once
        if time.time() - last_refresh > 60 or current_mode() != shown_mode:
            last_refresh = time.time()
'''),
        ('''def status_lines():
''', '''def _wifi_name():
    """patch-52: iwgetid is not installed - the panel printed its shell
    error as the network name. Ask NetworkManager for the active Wi-Fi
    connection instead; "" when there is none."""
    out = _run("nmcli -t -f NAME,TYPE connection show --active 2>/dev/null", timeout=6)
    for line in out.splitlines():
        name, _sep, kind = line.rpartition(":")
        if kind == "802-11-wireless" and name:
            return name.replace("\\\\:", ":")
    return ""


def status_lines():
'''),
        ('_run("iwgetid -r")', '_wifi_name()', 2),
    ],
}

LAUNCHERS = [("easy", "EASY mode", "Four big tiles: Internet, Mail, News, Videos", 7),
             ("expert", "EXPERT mode", "A command prompt over the wallpaper", 8)]


def menu_entry(mode, name, comment, _order):
    return ("[Desktop Entry]\n"
            "# %s: switch mode from the NORMAL desktop, no e-ink needed\n"
            "Type=Application\n"
            "Name=%s\n"
            "Comment=%s\n"
            "Exec=sudo -n /usr/local/sbin/lxos-set-mode %s\n"
            "Icon=/usr/share/icons/lxos/lxos-mode-%s-128.png\n"
            "Terminal=false\n"
            "Categories=System;\n" % (MARK, name, comment, mode, mode))


def dock_entry(mode, name, _comment, order):
    return ("#3.5.1\n"
            "# %s: switch to %s from the dock\n"
            "[Desktop Entry]\n"
            "Container=_MainDock_\n"
            "Name=%s\n"
            "Icon=/usr/share/icons/lxos/lxos-mode-%s-128.png\n"
            "Exec=sudo -n /usr/local/sbin/lxos-set-mode %s\n"
            "prevent inhibate=false\n"
            "StartupWMClass=\n"
            "Terminal=false\n"
            "ShowOnViewport=0\n"
            "Order=%d\n"
            "Icon Type=0\n"
            "Type=Application\n"
            "Origin=\n" % (MARK, name.split()[0], name, mode, mode, order))


def new_files(base):
    """(relative path, body or source file, mode, owner-from-dir?)"""
    out = []
    for mode, name, comment, order in LAUNCHERS:
        out.append(("%s/lxos-mode-%s.desktop" % (MENU, mode), menu_entry(mode, name, comment, order)))
        out.append(("%s/%02d%s.desktop" % (DOCK_TPL, order, mode), dock_entry(mode, name, comment, order)))
        if os.path.isdir(os.path.join(base, DOCK_USER)):
            out.append(("%s/%02d%s.desktop" % (DOCK_USER, order, mode), dock_entry(mode, name, comment, order)))
    return out


def fail(msg):
    print("ABORT: " + msg)
    print("Nothing was changed.")
    sys.exit(1)


def apply_edits(text, edits, rel):
    for e in edits:
        old, new = e[0], e[1]
        want = e[2] if len(e) > 2 else 1
        n = text.count(old)
        if n != want:
            fail("%s: anchor found %d times, expected %d:\n%s" % (rel, n, want, old[:80]))
        text = text.replace(old, new)
    return text


def check_sh(body, name):
    with tempfile.NamedTemporaryFile("w", suffix=".sh", delete=False) as f:
        f.write(body)
    r = subprocess.run(["sh", "-n", f.name], capture_output=True, text=True)
    os.remove(f.name)
    if r.returncode != 0:
        fail("%s does not parse: %s" % (name, r.stderr.strip()))


def write_atomic(path, body, like=None, mode=None):
    t = path + ".p52tmp"
    with open(t, "w") as f:
        f.write(body)
    if like and os.path.exists(like):
        shutil.copymode(like, t)
        st = os.stat(like)
        try:
            os.chown(t, st.st_uid, st.st_gid)
        except PermissionError:
            pass
    if mode is not None:
        os.chmod(t, mode)
    os.replace(t, path)


def owner_of_dir(path):
    st = os.stat(os.path.dirname(path))
    return st.st_uid, st.st_gid


def undo(base):
    for rel in EDITS:
        p = os.path.join(base, rel)
        if os.path.exists(p + TAG):
            shutil.copy2(p + TAG, p)
            os.remove(p + TAG)
            print("restored " + rel)
    for rel, body in new_files(base):
        p = os.path.join(base, rel)
        if os.path.exists(p) and MARK in open(p).read():
            os.remove(p)
            print("removed  " + rel)
    for f in sorted(os.listdir(ICON_SRC)) if os.path.isdir(ICON_SRC) else []:
        p = os.path.join(base, ICON_DIR, f)
        if os.path.exists(p):
            os.remove(p)
            print("removed  %s/%s" % (ICON_DIR, f))
    if base == "/":
        subprocess.run(["systemctl", "restart", "lxos-eink"])
    print("undo done.")


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if len(args) != 1:
        fail("give the target: / for the card, or the payload folder")
    base = os.path.abspath(args[0])
    if "--undo" in sys.argv:
        return undo(base)

    # 1. preflight
    icons = sorted(os.listdir(ICON_SRC)) if os.path.isdir(ICON_SRC) else []
    for mode, *_ in LAUNCHERS:
        if "lxos-mode-%s-128.png" % mode not in icons:
            fail("lxos-mode-icons/lxos-mode-%s-128.png missing next to this script" % mode)
    for f in icons:
        p = os.path.join(base, ICON_DIR, f)
        if os.path.exists(p) and open(p, "rb").read() != open(os.path.join(ICON_SRC, f), "rb").read():
            fail("%s/%s already exists and differs - not overwriting" % (ICON_DIR, f))
    if not os.path.isdir(os.path.join(base, ICON_DIR)):
        fail("%s missing on the target" % ICON_DIR)
    new = {}
    for rel, edits in EDITS.items():
        text = open(os.path.join(base, rel)).read()
        if MARK in text:
            print("already patched: " + rel)
            continue
        if rel == SESSION_X and "patch-50" not in text:
            fail("%s is not the patch-50 supervisor - run patch-50 first" % rel)
        new[rel] = apply_edits(text, edits, rel)
    files = new_files(base)
    for rel, body in files:
        p = os.path.join(base, rel)
        if os.path.exists(p) and MARK not in open(p).read():
            fail("%s exists and is not patch-52's" % rel)
        if not os.path.isdir(os.path.dirname(p)):
            fail("%s: folder missing" % os.path.dirname(rel))
        cp = configparser.ConfigParser(interpolation=None, strict=True)
        cp.optionxform = str
        cp.read_string(body)
        if not cp.get("Desktop Entry", "Exec").startswith("sudo -n /usr/local/sbin/lxos-set-mode "):
            fail("%s: bad Exec" % rel)

    # 2. behaviour checks
    if SESSION_X in new:
        check_sh(new[SESSION_X], "lxos-session-x")
    if SET_MODE in new:
        check_sh(new[SET_MODE], "lxos-set-mode")
    if EINK_UI in new:
        try:
            compile(new[EINK_UI], EINK_UI, "exec")
        except SyntaxError as e:
            fail("eink_ui.py does not compile: %s" % e)
    if base == "/" and EINK_UI in new:
        # the Wi-Fi name, the way the panel will now get it
        ns = {}
        src = new[EINK_UI]
        start = src.index("def _run(")
        end = src.index("def status_lines():")
        exec(compile("import subprocess\n" + src[start:end], "probe", "exec"), ns)
        name = ns["_wifi_name"]()
        bad = "not found" in name or "/bin/sh" in name
        print("   %-30s %r %s" % ("panel Wi-Fi name", name, "FAIL" if bad else "OK"))
        if bad:
            fail("Wi-Fi name still looks like an error")
    if "--dry-run" in sys.argv:
        print("dry run OK: %d files edited, %d new launchers, %d icons"
              % (len(new), len(files), len(icons)))
        return

    # 3. icons and launchers first, then the edits
    for f in icons:
        d = os.path.join(base, ICON_DIR, f)
        shutil.copyfile(os.path.join(ICON_SRC, f), d)
        os.chmod(d, 0o644)
    print("wrote    %s/ (%d icons)" % (ICON_DIR, len(icons)))
    for rel, body in files:
        p = os.path.join(base, rel)
        write_atomic(p, body, mode=0o644)
        uid, gid = owner_of_dir(p)
        try:
            os.chown(p, uid, gid)
        except PermissionError:
            pass
        print("wrote    " + rel)
    for rel, body in new.items():
        p = os.path.join(base, rel)
        shutil.copy2(p, p + TAG)
        write_atomic(p, body, like=p + TAG)
        print("patched  %s   (backup %s)" % (rel, TAG))

    if base == "/":
        subprocess.run(["systemctl", "restart", "lxos-eink"])
        print("   lxos-eink restarted (new Wi-Fi name, mode follows the desktop)")
        print("   the supervisor edits apply from the next login; the dock shows")
        print("   the new launchers the next time NORMAL starts")
    print("patch-52 done.")


if __name__ == "__main__":
    main()
