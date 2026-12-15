#!/usr/bin/env python3
"""Turn a cairo-dock default config dir into the LXOS dock theme. Test generator."""
import os
import re
import shutil
import sys

src, dst = sys.argv[1], sys.argv[2]
ICONS = "/usr/share/icons/lxos"

SET = {
    "current_theme/cairo-dock.conf": {
        "Position": {"screen border": "0", "alignment": "0.5", "y gap": "8", "x gap": "0"},
        "Accessibility": {"visibility": "1"},
        "TaskBar": {"show applications": "false"},
        "System": {"modules": "Animated icons"},
        "Background": {"style": "2",
                       "stripes color bright": "0.05;0.08;0.13;0.62;",
                       "stripes color dark": "0.05;0.08;0.13;0.62;",
                       "number of stripes": "0",
                       "corner radius": "18", "line width": "1",
                       "line color": "1;1;1;0.14;", "frame margin": "6",
                       "rounded bottom corner": "true", "extended": "false"},
        "Icons": {"launcher size": "56;56;", "zoom max": "1.6", "sinusoid width": "220"},
    },
    "current_theme/plug-ins/Animated-icons/Animated-icons.conf": {
        "Global": {"hover effects": "", "click launchers": "0",
                   "nb rounds launchers": "1", "opening animation": "true"},
    },
}

LAUNCHERS = [
    ("internet", "Internet", "/usr/local/bin/lxos-web", "firefox", "Netsurf-gtk"),
    ("mail", "Mail", "/usr/local/bin/lxos-mail", "thunderbird", "Claws-mail"),
    ("videos", "Videos", "/usr/local/bin/lxos-youtube", "youtube", "mpv"),
    ("news", "News", "/usr/local/bin/lxos-news", "news", "Netsurf-gtk"),
    ("files", "Files", "pcmanfm", "files", "Pcmanfm"),
    ("terminal", "Terminal",
     'urxvt -name lxos-terminal +sb -b 10 -bg "#0b1624" -fg "#e8f0fa" -fn "xft:DejaVu Sans Mono:size=12"',
     "terminal", "URxvt"),
]


def set_keys(path, sections):
    lines = open(path).read().split("\n")
    sec = None
    done = set()
    for i, l in enumerate(lines):
        m = re.match(r"^\[(.+)\]$", l)
        if m:
            sec = m.group(1)
            continue
        if sec in sections and "=" in l and not l.startswith("#"):
            k = l.split("=", 1)[0]
            if k in sections[sec] and (sec, k) not in done:
                lines[i] = "%s=%s" % (k, sections[sec][k])
                done.add((sec, k))
    missing = [(s, k) for s in sections for k in sections[s] if (s, k) not in done]
    if missing:
        sys.exit("missing keys in %s: %s" % (path, missing))
    open(path, "w").write("\n".join(lines))


if os.path.exists(dst):
    shutil.rmtree(dst)
shutil.copytree(src, dst)
for rel, sections in SET.items():
    set_keys(os.path.join(dst, rel), sections)
ld = os.path.join(dst, "current_theme/launchers")
for f in os.listdir(ld):
    os.remove(os.path.join(ld, f))
for n, (key, name, cmd, icon, cls) in enumerate(LAUNCHERS, 1):
    with open(os.path.join(ld, "%02d%s.desktop" % (n, key)), "w") as f:
        f.write("#3.5.1\n[Desktop Entry]\nContainer=_MainDock_\nName=%s\n"
                "Icon=%s/lxos-%s-128.png\nExec=%s\nprevent inhibate=false\n"
                "StartupWMClass=%s\nTerminal=false\nShowOnViewport=0\nOrder=%d\n"
                "Icon Type=0\nType=Application\nOrigin=\n" % (name, ICONS, icon, cmd, cls, n))
print("ok", dst)
