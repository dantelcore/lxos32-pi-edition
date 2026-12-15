#!/usr/bin/env python3
"""patch-46-dock.py - a macOS-like dock in NORMAL mode (LXDE).

Owner's request, 5 Dec 2026: "we need a dock macos like" (tint2 approved).

  - tint2, centred at the bottom, floating 10 px above the edge, rounded,
    dark and see-through (pseudo-transparency: no compositor on a Pi Zero),
    fixed width to fit its six icons.
  - six big icons (52 px): Internet, Mail, Videos, News, Files, Terminal.
    The LXOS icon set (rounded squares) by FULL PATH: lookup by name draws
    blank squares on this desktop. Each opens the same program as its EASY tile.
  - icon brightens when the pointer is on it, darkens when pressed; tooltip
    with the name.
  - windows are kept clear of it (strut), so nothing hides behind the dock.
  - started from /etc/xdg/openbox/autostart: that is the file the LXDE session
    really runs (/etc/xdg/autostart needs python3-xdg, missing). EASY and
    EXPERT start plain openbox without autostart, so the dock is NORMAL-only.
  - its own config, /etc/lxos/tint2-dock.rc: the old stock tint2rc (Firefox
    launchers) is not used and not touched.

Usage (one line each):
  on the card:   sudo python3 patch-46-dock.py /
  on the tree:   sudo python3 patch-46-dock.py ~/lxos32-payload/payload
  check only:    sudo python3 patch-46-dock.py / --dry-run
  undo:          sudo python3 patch-46-dock.py / --undo
"""
import configparser
import os
import shutil
import subprocess
import sys

TAG = ".bak-p46"
MARK = "patch-46"
ICONS = "/usr/share/icons/lxos"
DOCK_DIR = "usr/share/lxos/dock"
RC = "etc/lxos/tint2-dock.rc"
AUTOSTART = "etc/xdg/openbox/autostart"
WALL = "/usr/share/backgrounds/lxos/lxos-wallpaper.png"

# file, Name, Exec, icon, program that must exist
ITEMS = [
    ("internet", "Internet", "/usr/local/bin/lxos-web", "firefox", "usr/local/bin/lxos-web"),
    ("mail", "Mail", "/usr/local/bin/lxos-mail", "thunderbird", "usr/local/bin/lxos-mail"),
    ("videos", "Videos", "/usr/local/bin/lxos-youtube", "youtube", "usr/local/bin/lxos-youtube"),
    ("news", "News", "/usr/local/bin/lxos-news", "news", "usr/local/bin/lxos-news"),
    ("files", "Files", "pcmanfm", "files", "usr/bin/pcmanfm"),
    ("terminal", "Terminal",
     'urxvt -name lxos-terminal +sb -b 10 -bg "#0b1624" -fg "#e8f0fa" -fn "xft:DejaVu Sans Mono:size=12"',
     "terminal", "usr/bin/urxvt"),
]


def desktop(name, cmd, icon):
    return ("[Desktop Entry]\n"
            "# patch-46: a dock button (not in the menu)\n"
            "Type=Application\n"
            "Name=%s\n"
            "Exec=%s\n"
            "Icon=%s/lxos-%s-128.png\n"
            "Terminal=false\n"
            "NoDisplay=true\n" % (name, cmd, ICONS, icon))


RC_BODY = """# patch-46: the LXOS dock (NORMAL mode). tint2 17.
# Started by /etc/xdg/openbox/autostart. Not ~/.config/tint2/tint2rc.

# 1: the dock itself - rounded, dark, see-through, thin light edge
rounded = 18
border_width = 1
border_sides = TBLR
border_color = #ffffff 22
background_color = #0d1420 62
background_color_hover = #0d1420 62
border_color_hover = #ffffff 22
background_color_pressed = #0d1420 62
border_color_pressed = #ffffff 22

# 2: each icon - invisible, a soft glow under the pointer
rounded = 14
border_width = 0
border_sides = TBLR
border_color = #000000 0
background_color = #ffffff 0
background_color_hover = #ffffff 16
border_color_hover = #000000 0
background_color_pressed = #ffffff 30
border_color_pressed = #000000 0

# 3: tooltip
rounded = 8
border_width = 0
border_sides = TBLR
border_color = #000000 0
background_color = #0d1420 92
background_color_hover = #0d1420 92
border_color_hover = #000000 0
background_color_pressed = #0d1420 92
border_color_pressed = #000000 0

#-------------------------------------
# Panel
panel_items = L
# fixed width, NOT panel_shrink: a shrunk panel copies the wallpaper from where
# it was before it shrank, so a second logo showed through 300 px off.
# 424 = 6 icons x 56 + 5 gaps x 12 + 2 x 14 padding.
panel_size = 424 78
panel_margin = 0 10
panel_padding = 14 9 12
panel_background_id = 1
wm_menu = 0
panel_dock = 0
panel_pivot_struts = 0
panel_position = bottom center horizontal
panel_layer = top
panel_monitor = all
panel_shrink = 0
autohide = 0
strut_policy = follow_size
panel_window_name = lxos-dock
disable_transparency = 0
mouse_effects = 1
font_shadow = 0
mouse_hover_icon_asb = 100 0 14
mouse_pressed_icon_asb = 100 0 -12
scale_relative_to_dpi = 0
scale_relative_to_screen_height = 0

#-------------------------------------
# Launcher
launcher_padding = 0 0 12
launcher_background_id = 0
launcher_icon_background_id = 2
launcher_icon_size = 56
launcher_icon_asb = 100 0 0
launcher_icon_theme_override = 0
startup_notifications = 0
launcher_tooltip = 1
@ITEMS@
#-------------------------------------
# Tooltip
tooltip_show_timeout = 0.3
tooltip_hide_timeout = 0.1
tooltip_padding = 10 6
tooltip_background_id = 3
tooltip_font_color = #ffffff 100
tooltip_font = DejaVu Sans Bold 12
""".replace("@ITEMS@", "".join("launcher_item_app = /%s/%s.desktop\n" % (DOCK_DIR, it[0]) for it in ITEMS))

AUTO_OLD = "unclutter -idle 2 -root &\n"
AUTO_NEW = ("unclutter -idle 2 -root &\n"
            "# patch-46: the dock. NORMAL only: EASY and EXPERT do not run this file.\n"
            "# hsetroot puts the wallpaper on the root window, which tint2 needs to\n"
            "# look see-through without a compositor. It waits for the desktop.\n"
            "(sleep 4; command -v hsetroot >/dev/null 2>&1 && [ -f %s ] && "
            "hsetroot -fill %s >/dev/null 2>&1; "
            "exec tint2 -c /%s >/dev/null 2>&1) &\n" % (WALL, WALL, RC))


def fail(msg):
    print("ABORT: " + msg)
    print("Nothing was changed.")
    sys.exit(1)


def as_user(cmd):
    return ["runuser", "-u", "lxos", "--", "env", "DISPLAY=:0",
            "XAUTHORITY=/home/lxos/.Xauthority"] + cmd


def dock_pids():
    out = subprocess.run(["ps", "-C", "tint2", "-o", "pid=,args="], capture_output=True,
                         text=True).stdout
    return [int(l.split()[0]) for l in out.splitlines() if "tint2-dock.rc" in l]


def stop_dock():
    for pid in dock_pids():
        try:
            os.kill(pid, 15)
        except OSError:
            pass


def undo(base):
    n = 0
    p = os.path.join(base, AUTOSTART)
    if os.path.exists(p + TAG):
        shutil.copy2(p + TAG, p)
        os.remove(p + TAG)
        print("restored " + AUTOSTART)
        n += 1
    for rel in [RC] + ["%s/%s.desktop" % (DOCK_DIR, it[0]) for it in ITEMS]:
        q = os.path.join(base, rel)
        if os.path.exists(q) and MARK in open(q).read():
            os.remove(q)
            print("removed  " + rel)
            n += 1
    for d in [DOCK_DIR] + (["usr/share/lxos", "etc/lxos"] if base != "/" else []):
        q = os.path.join(base, d)
        if os.path.isdir(q) and not os.listdir(q):
            os.rmdir(q)
    if base == "/":
        stop_dock()
    print("undo: %d file(s)" % n)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if len(args) != 1:
        fail("give the target: / for the card, or the payload folder")
    base = os.path.abspath(args[0])
    if "--undo" in sys.argv:
        return undo(base)

    # 1. preflight
    for it in ITEMS:
        icon = os.path.join(base, ICONS.lstrip("/"), "lxos-%s-128.png" % it[3])
        if not os.path.isfile(icon):
            fail("icon missing: %s" % icon)
        if base == "/" and not os.path.exists("/" + it[4]):
            fail("%s is missing - the %s button would be dead" % (it[4], it[1]))
    if base == "/" and not shutil.which("tint2"):
        fail("tint2 is not installed")
    plan = []
    p = os.path.join(base, AUTOSTART)
    if not os.path.isfile(p):
        fail("missing %s" % p)
    text = open(p).read()
    if MARK in text:
        print("already patched: " + AUTOSTART)
    else:
        if text.count(AUTO_OLD) != 1:
            fail("%s: the unclutter line found %d times (needs exactly 1)"
                 % (AUTOSTART, text.count(AUTO_OLD)))
        if "tint2" in text:
            fail("%s already starts tint2 - look at it first" % AUTOSTART)
        plan.append((AUTOSTART, text.replace(AUTO_OLD, AUTO_NEW), None))
    new_files = {RC: RC_BODY}
    for it in ITEMS:
        new_files["%s/%s.desktop" % (DOCK_DIR, it[0])] = desktop(it[1], it[2], it[3])
    for rel, body in new_files.items():
        q = os.path.join(base, rel)
        if os.path.exists(q):
            if open(q).read() == body:
                continue
            fail("%s exists and is not patch-46's - look at it first" % rel)
        plan.append((rel, body, 0o644))

    if "--dry-run" in sys.argv:
        print("dry run OK: %d file(s)" % len(plan))
        for rel, _t, mode in plan:
            print("   %s %s" % ("edit" if mode is None else "new ", rel))
        return

    # 2. temp copies, each checked before anything real changes
    tmps = []
    for rel, body, mode in plan:
        q = os.path.join(base, rel)
        os.makedirs(os.path.dirname(q), exist_ok=True)
        t = q + ".p46tmp"
        with open(t, "w") as f:
            f.write(body)
        if mode is None:
            shutil.copymode(q, t)
        else:
            os.chmod(t, mode)
        tmps.append((rel, q, t, mode))
        try:
            if rel.endswith(".desktop"):
                cp = configparser.ConfigParser(interpolation=None, strict=True)
                cp.optionxform = str
                cp.read(t)
                e = cp["Desktop Entry"]
                if not e.get("Exec") or not os.path.isfile(os.path.join(base, e["Icon"].lstrip("/"))):
                    raise ValueError("Exec or Icon broken")
            elif rel == AUTOSTART:
                subprocess.run(["sh", "-n", t], check=True, capture_output=True)
            elif rel == RC:
                items = [l.split("=", 1)[1].strip() for l in body.splitlines()
                         if l.startswith("launcher_item_app")]
                if len(items) != len(ITEMS):
                    raise ValueError("launcher count")
        except Exception as exc:                    # noqa: BLE001
            for _r, _q, tt, _m in tmps:
                if os.path.exists(tt):
                    os.remove(tt)
            fail("%s does not pass its check: %s" % (rel, exc))

    # 3. new files first, so the autostart never points at a missing config
    for rel, q, t, mode in sorted(tmps, key=lambda x: x[3] is None):
        if mode is None:
            shutil.copy2(q, q + TAG)
        os.replace(t, q)
        if mode is not None and os.geteuid() == 0:
            os.chown(q, 0, 0)
        print("%-8s %s" % ("patched" if mode is None else "wrote", rel))

    # 4. behaviour: if NORMAL is on screen now, start the dock and see it stay up
    if base == "/" and os.geteuid() == 0:
        normal_now = subprocess.run(["pgrep", "-x", "lxpanel"], capture_output=True).returncode == 0
        if normal_now:
            import time
            stop_dock()
            subprocess.run(as_user(["sh", "-c", "hsetroot -fill %s >/dev/null 2>&1" % WALL]))
            subprocess.Popen(as_user(["setsid", "tint2", "-c", "/" + RC]),
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            time.sleep(8)
            print("   %-30s %s" % ("dock running", "OK" if dock_pids() else "NO - see: tint2 -c /" + RC))
        else:
            print("   %-30s %s" % ("dock", "starts next time NORMAL is on screen"))
    print("patch-46 done.")


if __name__ == "__main__":
    main()
