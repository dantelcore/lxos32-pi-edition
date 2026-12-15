#!/usr/bin/env python3
"""patch-44-browser.py - every browser and mail path leads to NetSurf / Claws.

Checked on the card, 5 Dec 2026:
  firefox-esr --headless   -> Illegal instruction (rc 132)
  thunderbird --headless   -> Illegal instruction (rc 132)   <- Thunderbird too
yet both were still the system defaults:
  xdg-mime https/html      -> firefox-esr.desktop     (any link anywhere)
  x-www-browser            -> /usr/bin/firefox-esr
  lxos-apps run firefox    -> firefox                 (menu "Firefox")
  lxos-apps run youtube    -> firefox youtube.com
  lxos-apps run mail       -> thunderbird             (menu "Mail")
  lxos-mail.desktop        -> Exec=thunderbird        (menu "Mail", 2nd one)
  lxos-store               -> offers Firefox, Thunderbird, Chromium: all die here
  menu                     -> package entries "Firefox ESR", "Thunderbird"

Fix (nothing is uninstalled - that is the owner's call):
  1. lxos-apps: firefox -> lxos-web (NetSurf), youtube -> lxos-youtube,
     mail -> lxos-mail (Claws). Same ids, so every .desktop keeps working.
  2. lxos-store: Firefox / Thunderbird / Chromium replaced by NetSurf and
     Claws Mail - the store must not sell an app that cannot start.
  3. menu: one "Internet" and one "Mail" entry, real icons (full paths).
     Package entries for Firefox ESR and Thunderbird hidden by an override in
     /usr/local/share/applications (the package files are not touched).
  4. defaults: new lxos-browser.desktop (hidden, takes a URL) is the handler
     for http/https/html in /etc/xdg/mimeapps.list; mailto -> Claws.
     x-www-browser -> lxos-web (update-alternatives, card only).

Usage (one line each):
  on the card:   sudo python3 patch-44-browser.py /
  on the tree:   sudo python3 patch-44-browser.py ~/lxos32-payload/payload
  check only:    sudo python3 patch-44-browser.py / --dry-run
  undo:          sudo python3 patch-44-browser.py / --undo
"""
import configparser
import os
import shutil
import subprocess
import sys

TAG = ".bak-p44"
MARK = "patch-44"
ICONS = "/usr/share/icons/lxos"
WEB = "/usr/local/bin/lxos-web"

EDITS = {
    "usr/local/bin/lxos-apps": [
        ('  "firefox|Firefox (web)|firefox||lxos-firefox"\n',
         '  # patch-44: Firefox and Thunderbird die on this CPU (ARMv6, no NEON).\n'
         '  # Same ids, so the .desktop files keep working.\n'
         '  "firefox|Internet|lxos-web||lxos-firefox"\n'),
        ('  "youtube|YouTube|firefox https://www.youtube.com||lxos-youtube"\n',
         '  "youtube|YouTube|lxos-youtube||lxos-youtube"\n'),
        ('  "mail|Mail|thunderbird|thunderbird|lxos-thunderbird"\n',
         '  "mail|Mail|lxos-mail|claws-mail|lxos-thunderbird"\n'),
    ],
    "usr/local/bin/lxos-store": [
        ('  "firefox|Firefox ESR|firefox-esr|browsers|"\n'
         '  "thunderbird|Thunderbird mail|thunderbird|browsers|"\n'
         '  "chromium|Chromium|chromium|browsers|heavy on 512 MB"\n',
         '  # patch-44: Firefox, Thunderbird and Chromium need ARMv7 (NEON) and die\n'
         '  # at once on a Pi Zero W. Do not offer what cannot start.\n'
         '  "netsurf|NetSurf (web)|netsurf-gtk|browsers|"\n'
         '  "claws|Claws Mail|claws-mail|browsers|"\n'),
    ],
    "usr/share/applications/lxos-mail.desktop": [
        ("Exec=thunderbird\nIcon=internet-mail\n",
         "# patch-44: Thunderbird cannot run here; lxos-mail starts Claws Mail\n"
         "Exec=/usr/local/bin/lxos-mail\nIcon=%s/lxos-thunderbird-48.png\n" % ICONS),
    ],
    "usr/share/applications/lxos-firefox.desktop": [
        ("Name=Firefox\nComment=Web browser (Firefox ESR)\n",
         "# patch-44: runs NetSurf now (lxos-apps). Hidden: the menu already has\n"
         "# \"Internet\" (lxos-internet.desktop); two would confuse.\n"
         "Name=Internet\nComment=Browse the web (NetSurf)\nNoDisplay=true\n"),
    ],
    "usr/share/applications/lxos-thunderbird.desktop": [
        ("Comment=Thunderbird e-mail\n",
         "# patch-44: runs Claws Mail now (lxos-apps). Hidden: lxos-mail.desktop\n"
         "# is the one Mail entry.\n"
         "Comment=E-mail (Claws Mail)\nNoDisplay=true\n"),
    ],
}

NEW_FILES = {
    "usr/share/applications/lxos-browser.desktop": (
        "[Desktop Entry]\n"
        "# patch-44: the web-link handler (hidden; the menu shows \"Internet\").\n"
        "Type=Application\n"
        "Name=Internet\n"
        "Comment=Open a web page (NetSurf)\n"
        "Exec=%s %%u\n"
        "Icon=%s/lxos-firefox-48.png\n"
        "Terminal=false\n"
        "NoDisplay=true\n"
        "MimeType=text/html;application/xhtml+xml;x-scheme-handler/http;x-scheme-handler/https;\n"
        % (WEB, ICONS)),
    "etc/xdg/mimeapps.list": (
        "# patch-44: system defaults. Firefox/Thunderbird cannot run on ARMv6.\n"
        "[Default Applications]\n"
        "text/html=lxos-browser.desktop\n"
        "application/xhtml+xml=lxos-browser.desktop\n"
        "x-scheme-handler/http=lxos-browser.desktop\n"
        "x-scheme-handler/https=lxos-browser.desktop\n"
        "x-scheme-handler/mailto=claws-mail.desktop\n"),
    # higher priority than /usr/share: hides the package entries from the menu
    "usr/local/share/applications/firefox-esr.desktop": (
        "[Desktop Entry]\n# patch-44: Firefox dies on ARMv6 (no NEON). Hidden from the menu.\n"
        "Type=Application\nName=Firefox ESR\nExec=false\nHidden=true\n"),
    "usr/local/share/applications/thunderbird.desktop": (
        "[Desktop Entry]\n# patch-44: Thunderbird dies on ARMv6 (no NEON). Hidden from the menu.\n"
        "Type=Application\nName=Thunderbird\nExec=false\nHidden=true\n"),
}


def fail(msg):
    print("ABORT: " + msg)
    print("Nothing was changed.")
    sys.exit(1)


def check(path, rel):
    if rel.endswith(".desktop") or rel.endswith(".list"):
        cp = configparser.ConfigParser(interpolation=None, strict=True)
        cp.optionxform = str
        cp.read(path)
        sec = "Default Applications" if rel.endswith(".list") else "Desktop Entry"
        if sec not in cp:
            raise ValueError("no [%s]" % sec)
        if rel.endswith(".desktop") and "Exec" not in cp[sec]:
            raise ValueError("no Exec=")
    else:
        subprocess.run(["bash", "-n", path], check=True, capture_output=True)


def alternatives(base, add):
    if base != "/" or os.geteuid() != 0 or not shutil.which("update-alternatives"):
        return
    if add:
        r = subprocess.run(["update-alternatives", "--install", "/usr/bin/x-www-browser",
                            "x-www-browser", WEB, "300"], capture_output=True, text=True)
    else:
        r = subprocess.run(["update-alternatives", "--remove", "x-www-browser", WEB],
                           capture_output=True, text=True)
    print("   %-30s %s" % ("x-www-browser " + ("-> lxos-web" if add else "restored"),
                            "OK" if r.returncode == 0 else "FAILED: " + r.stderr.strip()))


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
        if os.path.exists(p) and MARK in open(p).read():
            os.remove(p)
            print("removed  " + rel)
            n += 1
    for d in ["usr/local/share/applications"] + (["usr/local/share"] if base != "/" else []):
        q = os.path.join(base, d)
        if os.path.isdir(q) and not os.listdir(q):
            os.rmdir(q)
    alternatives(base, add=False)
    print("undo: %d file(s)" % n)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if len(args) != 1:
        fail("give the target: / for the card, or the payload folder")
    base = os.path.abspath(args[0])
    if "--undo" in sys.argv:
        return undo(base)

    # 1. preflight: every anchor exactly once; the replacements must exist
    for need in ("usr/local/bin/lxos-web", "usr/local/bin/lxos-mail",
                 "usr/local/bin/lxos-youtube", "usr/share/icons/lxos/lxos-firefox-48.png",
                 "usr/share/icons/lxos/lxos-thunderbird-48.png"):
        if not os.path.exists(os.path.join(base, need)):
            fail("%s is missing (run patch-36 first)" % need)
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
    for rel, body in NEW_FILES.items():
        p = os.path.join(base, rel)
        if os.path.exists(p):
            if open(p).read() == body:
                print("already there:   " + rel)
                continue
            fail("%s exists and is not patch-44's - look at it first" % rel)
        plan.append((rel, body, 0o644))

    if "--dry-run" in sys.argv:
        print("dry run OK: %d file(s)" % len(plan))
        for rel, _t, mode in plan:
            print("   %s %s" % ("edit" if mode is None else "new ", rel))
        return

    # 2. temp copies, each proven to parse before anything real changes
    tmps = []
    for rel, text, mode in plan:
        p = os.path.join(base, rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        t = p + ".p44tmp"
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

    # 3. swap in
    for rel, p, t, mode in tmps:
        if mode is None:
            shutil.copy2(p, p + TAG)
        os.replace(t, p)
        if mode is not None and os.geteuid() == 0:
            os.chown(p, 0, 0)
        print("%-8s %s" % ("patched" if mode is None else "wrote", rel))
    alternatives(base, add=True)

    # 4. behaviour on the card: ask the system what it would now open
    if base == "/":
        def q(cmd):
            return subprocess.run(["runuser", "-u", "lxos", "--"] + cmd,
                                  capture_output=True, text=True).stdout.strip()
        for mime, want in (("x-scheme-handler/https", "lxos-browser.desktop"),
                           ("text/html", "lxos-browser.desktop"),
                           ("x-scheme-handler/mailto", "claws-mail.desktop")):
            got = q(["xdg-mime", "query", "default", mime])
            print("   %-30s %s" % (mime, "OK" if got == want else "CHECK: " + got))
        got = os.path.realpath("/usr/bin/x-www-browser")
        print("   %-30s %s" % ("x-www-browser", "OK" if got == WEB else "CHECK: " + got))
        listing = q(["/usr/local/bin/lxos-apps", "list"])
        bad = [l for l in listing.splitlines() if "Firefox" in l or "thunderbird" in l]
        print("   %-30s %s" % ("lxos-apps list", "OK" if listing and not bad else "CHECK: %s" % bad))
    print("patch-44 done.")


if __name__ == "__main__":
    main()
