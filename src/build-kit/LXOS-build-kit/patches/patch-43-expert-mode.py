#!/usr/bin/env python3
"""patch-43-expert-mode.py - EXPERT mode exists.

Backlog #3: lxos-session-x only knew `easy`; EXPERT fell through to LXDE, so
the EXPERT button (screen and e-ink panel) did nothing visible.

Design (owner, 5 Dec 2026): like EASY, but a command prompt instead of the
tiles, semi-transparent over the wallpaper.

  - same window as EASY: the same top bar, mode buttons EASY / NORMAL,
    TURN OFF / RESTART. Run as `lxos-easy --expert`.
  - below it: urxvt, a light terminal. "Semi-transparent" WITHOUT a compositor
    (too heavy for a Pi Zero): urxvt paints a darkened copy of the wallpaper,
    aligned to the screen (style=root-tiled), so the pane looks see-through and
    lines up with the wallpaper around it. Real -tr transparency drew solid
    grey on this card; this costs nothing at run time.
  - the prompt comes back if it is closed (`exit`): never an empty screen.
  - plain openbox with its own config: margins keep maximized windows below
    the bar; the terminal has no title bar; anything started from the prompt
    opens maximized with a close button. One desktop.
  - wallpaper on the root window (hsetroot), seen around the pane.

Packages it uses: rxvt-unicode, hsetroot, openbox (falls back to xterm and a
plain colour if the first two are missing).

Needs, next to this script:
  lxos-wallpaper-dim.png   the 1024x768 wallpaper darkened 55% (from patch-38's)

Run after patch-35/36/38/42. Undo before them.

Usage (one line each):
  on the card:   sudo python3 patch-43-expert-mode.py /
  on the tree:   sudo python3 patch-43-expert-mode.py ~/lxos32-payload/payload
  check only:    sudo python3 patch-43-expert-mode.py / --dry-run
  undo:          sudo python3 patch-43-expert-mode.py / --undo
"""
import os
import shutil
import subprocess
import sys

TAG = ".bak-p43"
MARK = "patch-43"
HERE = os.path.dirname(os.path.abspath(__file__))
BAR_H = 56          # height of the top bar; openbox keeps windows below it

EDITS = {
    "usr/local/bin/lxos-easy": [
        (   # 1. which mode buttons each mode shows
            'MODES = [("NORMAL", "normal"), ("EXPERT", "expert")]\n',
            'MODES = [("NORMAL", "normal"), ("EXPERT", "expert")]\n'
            '# patch-43: EXPERT = this same window, a command prompt instead of the tiles\n'
            'EXPERT = "--expert" in sys.argv\n'
            'EXPERT_MODES = [("EASY", "easy"), ("NORMAL", "normal")]\n'
            'BAR_H = %d\n'
            'DIM_WALL = "/usr/share/backgrounds/lxos/lxos-wallpaper-dim.png"\n' % BAR_H,
        ),
        (   # 2. EXPERT: the window is only the bar; openbox keeps the rest free
            '    root.geometry("%dx%d+0+0" % (W, H))\n'
            '    root.attributes("-fullscreen", True)\n',
            '    if EXPERT:\n'
            '        # patch-43: just the bar, unmanaged, across the top. The prompt\n'
            '        # is a normal window that openbox maximizes BELOW it (margins).\n'
            '        root.overrideredirect(True)\n'
            '        root.geometry("%dx%d+0+0" % (W, BAR_H))\n'
            '    else:\n'
            '        root.geometry("%dx%d+0+0" % (W, H))\n'
            '        root.attributes("-fullscreen", True)\n',
        ),
        (   # 3. mode buttons
            '    for label, mode in MODES:\n',
            '    for label, mode in (EXPERT_MODES if EXPERT else MODES):   # patch-43\n',
        ),
        (   # 4. EXPERT: prompt instead of tiles
            '    # ---- the tiles: all remaining space ----\n',
            '    if EXPERT:                                   # patch-43\n'
            '        keep_prompt(root)\n'
            '        root.mainloop()\n'
            '        return\n'
            '\n'
            '    # ---- the tiles: all remaining space ----\n',
        ),
        (   # 5. the prompt itself
            '_ROOT = None\n\n\ndef switch_mode(mode):\n',
            '_ROOT = None\n\n\n'
            'def prompt_command():\n'
            '    """patch-43: the EXPERT terminal. urxvt paints the darkened wallpaper,\n'
            '    aligned to the screen, so the pane looks semi-transparent without a\n'
            '    compositor. xterm on a dark colour if urxvt is missing."""\n'
            '    font = "xft:DejaVu Sans Mono:size=13"\n'
            '    if shutil.which("urxvt"):\n'
            '        cmd = ["urxvt", "-name", "lxos-expert", "-title", "LXOS expert",\n'
            '               "+sb", "-b", "14", "-fg", "#e8f0fa", "-cr", "#8fb4d9",\n'
            '               "-fn", font, "-sl", "2000",\n'
'               # start BIGGER than the space: openbox shrinks it and the\n'
'               # prompt stays on the top line (growing left it 7 lines down)\n'
'               "-geometry", "120x40"]\n'
            '        if os.path.exists(DIM_WALL):\n'
            '            cmd += ["-pixmap", DIM_WALL + ";style=root-tiled"]\n'
            '        else:\n'
            '            cmd += ["-bg", "#0b1624"]\n'
            '        return cmd\n'
            '    return ["xterm", "-name", "lxos-expert", "-title", "LXOS expert",\n'
            '            "-bg", "#0b1624", "-fg", "#e8f0fa", "-fa", "DejaVu Sans Mono",\n'
            '            "-fs", "13", "-b", "14"]\n'
            '\n'
            '\n'
            'def keep_prompt(root):\n'
            '    """patch-43: there is always a prompt. If it is closed (exit), a new\n'
            '    one opens - EXPERT must never become an empty screen."""\n'
            '    state = {"p": None}\n'
            '\n'
            '    def tick():\n'
            '        p = state["p"]\n'
            '        if p is None or p.poll() is not None:\n'
            '            try:\n'
            '                state["p"] = subprocess.Popen(prompt_command(), cwd=os.path.expanduser("~"),\n'
            '                                              start_new_session=True)\n'
            '            except Exception:                   # noqa: BLE001\n'
            '                state["p"] = None\n'
            '        root.after(1500, tick)\n'
            '\n'
            '    tick()\n'
            '\n'
            '\n'
            'def switch_mode(mode):\n',
        ),
    ],
    "usr/local/bin/lxos-session-x": [(
        '    exec lxos-easy\n'
        '    ;;\n'
        'esac\n',
        '    exec lxos-easy\n'
        '    ;;\n'
        '  expert)\n'
        '    # patch-43: EXPERT = the EASY window with a command prompt instead of\n'
        '    # the tiles. Wallpaper on the root window (seen around the prompt);\n'
        '    # openbox with margins keeps windows below the top bar.\n'
        '    echo "$(date -Is) EXPERT mode: prompt over the wallpaper" >>"$LOG" 2>/dev/null\n'
        '    if command -v hsetroot >/dev/null 2>&1 && [ -f /usr/share/backgrounds/lxos/lxos-wallpaper.png ]; then\n'
        '      hsetroot -fill /usr/share/backgrounds/lxos/lxos-wallpaper.png >/dev/null 2>&1\n'
        '    else\n'
        '      xsetroot -solid "#16324f" >/dev/null 2>&1\n'
        '    fi\n'
        '    if command -v openbox >/dev/null 2>&1 && [ -f /etc/lxos/openbox-expert.xml ]; then\n'
        '      openbox --config-file /etc/lxos/openbox-expert.xml >/dev/null 2>&1 &\n'
        '      sleep 1\n'
        '    fi\n'
        '    exec lxos-easy --expert\n'
        '    ;;\n'
        'esac\n',
    )],
}

OPENBOX_SRC = "etc/xdg/openbox/rc.xml"
OPENBOX_DST = "etc/lxos/openbox-expert.xml"
OPENBOX_EDITS = [
    ("<margins>\n  <top>0</top>\n  <bottom>0</bottom>\n  <left>0</left>\n  <right>0</right>\n</margins>",
     "<margins>\n  <!-- patch-43: EXPERT. Below the %dpx top bar, a wallpaper border around -->\n"
     "  <top>%d</top>\n  <bottom>16</bottom>\n  <left>16</left>\n  <right>16</right>\n</margins>"
     % (BAR_H, BAR_H + 8)),
    ("<applications>",
     "<applications>\n"
     "<!-- patch-43: EXPERT. Everything maximized (inside the margins); the prompt\n"
     "     has no title bar, other programs keep their close button. -->\n"
     "<application class=\"*\" type=\"normal\"><maximized>yes</maximized>"
     "<decor>yes</decor></application>\n"
     "<application name=\"lxos-expert\"><maximized>yes</maximized><decor>no</decor>"
     "<focus>yes</focus></application>"),
    ("  <number>4</number>", "  <number>1</number>"),
]

IMAGES = {"lxos-wallpaper-dim.png": "usr/share/backgrounds/lxos/lxos-wallpaper-dim.png"}


def fail(msg):
    print("ABORT: " + msg)
    print("Nothing was changed.")
    sys.exit(1)


def is_png(path):
    return open(path, "rb").read(8) == b"\x89PNG\r\n\x1a\n"


def check(path, rel):
    if rel.endswith(".xml"):
        import xml.etree.ElementTree as ET
        ET.parse(path)
        return
    head = open(path, "rb").read(32)
    if head.startswith(b"#!/usr/bin/env python3"):
        compile(open(path).read(), path, "exec")
    else:
        subprocess.run(["sh", "-n", path], check=True)


def undo(base):
    n = 0
    for rel in EDITS:
        p = os.path.join(base, rel)
        if os.path.exists(p + TAG):
            shutil.copy2(p + TAG, p)
            os.remove(p + TAG)
            print("restored " + rel)
            n += 1
    for rel in [OPENBOX_DST] + list(IMAGES.values()):
        p = os.path.join(base, rel)
        if os.path.exists(p):
            os.remove(p)
            print("removed  " + rel)
            n += 1
    if base != "/":
        for d in ["usr/share/backgrounds/lxos", "usr/share/backgrounds", "usr/share", "etc/lxos"]:
            q = os.path.join(base, d)
            if os.path.isdir(q) and not os.listdir(q):
                os.rmdir(q)
    print("undo: %d item(s)" % n)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if len(args) != 1:
        fail("give the target: / for the card, or the payload folder")
    base = os.path.abspath(args[0])
    if "--undo" in sys.argv:
        return undo(base)

    # 1. preflight
    for name in IMAGES:
        src = os.path.join(HERE, name)
        if not os.path.isfile(src) or not is_png(src):
            fail("%s must be next to this script, as a PNG" % name)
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
                fail("%s: expected text found %d times (needs exactly 1). Apply "
                     "patch-35/36 first." % (rel, c))
            text = text.replace(old, new)
        plan.append((rel, text, None))
    dst = os.path.join(base, OPENBOX_DST)
    if not os.path.exists(dst):
        src = os.path.join(base, OPENBOX_SRC)
        if not os.path.isfile(src):
            fail("missing %s" % src)
        xml = open(src).read()
        for old, new in OPENBOX_EDITS:
            if xml.count(old) != 1:
                fail("%s: %r found %d times (needs exactly 1)" % (OPENBOX_SRC, old[:30], xml.count(old)))
            xml = xml.replace(old, new)
        plan.append((OPENBOX_DST, xml, 0o644))

    if "--dry-run" in sys.argv:
        print("dry run OK: %d file(s), %d image(s)" % (len(plan), len(IMAGES)))
        for rel, _t, mode in plan:
            print("   %s %s" % ("edit" if mode is None else "new ", rel))
        return

    # 2. temp copies, each proven to parse before anything real changes
    tmps = []
    for rel, text, mode in plan:
        p = os.path.join(base, rel)
        t = p + ".p43tmp"
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(t, "w") as f:
            f.write(text)
        if mode is None:
            shutil.copymode(p, t)
        else:
            os.chmod(t, mode)
        tmps.append((rel, p, t, mode))
        try:
            check(t, rel)
        except Exception as exc:                    # noqa: BLE001
            for _r, _p, tt, _m in tmps:
                if os.path.exists(tt):
                    os.remove(tt)
            fail("%s does not pass its check after the edit: %s" % (rel, exc))

    # 3. image first (the prompt must never point at a missing file), then swap
    for name, rel in IMAGES.items():
        d = os.path.join(base, rel)
        os.makedirs(os.path.dirname(d), exist_ok=True)
        shutil.copyfile(os.path.join(HERE, name), d + ".p43tmp")
        os.chmod(d + ".p43tmp", 0o644)
        os.replace(d + ".p43tmp", d)
        if os.geteuid() == 0:
            os.chown(d, 0, 0)
        print("wrote    " + rel)
    for rel, p, t, mode in tmps:
        if mode is None:
            shutil.copy2(p, p + TAG)
        os.replace(t, p)
        if mode is not None and os.geteuid() == 0:
            os.chown(p, 0, 0)
        print("%-8s %s" % ("patched" if mode is None else "wrote", rel))

    # 4. behaviour on the card: EASY must still be what it was
    if base == "/":
        out = subprocess.run(["/usr/local/bin/lxos-easy", "--check"],
                             capture_output=True, text=True).stdout
        print("   %-30s %s" % ("EASY tiles unchanged", "OK" if out.count("\n") == 4 else "CHECK:\n" + out))
        for tool in ("urxvt", "hsetroot", "openbox"):
            print("   %-30s %s" % (tool + " installed", "OK" if shutil.which(tool) else
                                   "MISSING - EXPERT falls back"))
    print("patch-43 done. Try it: sudo lxos-set-mode expert")


if __name__ == "__main__":
    main()
