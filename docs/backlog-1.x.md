# LXOS 1.x — open backlog

Collected while testing on the card, 2 December 2026.
**Nothing here is to be built before the 6th.** The card in the Pi works; every
item below changes a file that is currently working.

---

## Blocking the demo (do these first, smallest possible change)

### 1. No privilege path for the EASY tiles — mode buttons silently do nothing

`lxos-easy` runs as user `lxos` with no elevation. Pressing NORMAL or EXPERT calls:

```
subprocess.Popen(["/usr/local/sbin/lxos-set-mode", mode], start_new_session=True)
```

That script writes `/etc/lxos/mode` and `/boot/firmware/MODE`, then restarts
`lightdm`. Every write is followed by `2>/dev/null || true`, and **there is no
sudoers entry and no polkit rule anywhere in the payload**. So as `lxos` all
three actions fail, silently, and the button appears dead.

It appears to work when run as root, which is why it looked fine from SSH.

Fix (1.x): one sudoers drop-in, `lxos ALL=(root) NOPASSWD: /usr/local/sbin/lxos-set-mode`,
plus a polkit rule for the lightdm restart. Never a password prompt on a
mouse-only machine.

### 2. Three mode files, none authoritative

| File | Written by | Read by |
|---|---|---|
| `/etc/lxos/mode` | `lxos-set-mode`, `lxos-eink mode` | `lxos-session-x` **and nothing else** |
| `/boot/firmware/MODE` | `lxos-set-mode` only | `lxos-session-x` (fallback) |
| `/etc/lxos-mode` | `lxos-mode` | `lxos-mode`, `lxos-session` — **never `lxos-session-x`** |

So `sudo lxos-mode expert` and `sudo lxos-set-mode expert` write **different
files**, and the X session only obeys the first one. If they disagree, the
console and the desktop obey different masters. This is the root of "no user
modes" feeling inconsistent.

Fix (1.x): one file, `/etc/lxos/mode`, and make `lxos-mode` a thin wrapper over
`lxos-set-mode`. Delete the other two names.

### 3. EXPERT does not exist in the session

**Design (owner, 2 Dec):** EXPERT is the same window as EASY — same top bar,
same colours, same two power buttons — with the four tiles replaced by a
command prompt filling the rest of the screen. It is *not* a desktop.

**What the code does:** `lxos-session-x` special-cases only `easy`:

```
case "${MODE:-normal}" in
  easy) exec lxos-easy ;;
esac
```

Everything else falls through to `start_lxde`. So EXPERT currently gives you
the full LXDE desktop with two panels — the same thing as NORMAL. The only
thing that changes is the e-ink panel. `lxos-mode expert` writes
`session=console`, a setting `lxos-session-x` never reads.

**How to build it:** copy `lxos-easy` to `lxos-expert`. Keep everything above
the tile grid — `BG`, `TILE`, the `small()` button helper, the mode strip, the
TURN OFF / RESTART buttons, the fullscreen undecorated root, the
`Escape` binding. Replace only the `grid` frame with a terminal.

Three ways to put a terminal in a Tk window, in order of preference:

1. **`xterm -into <id>`** — one Tk window, bar on top, xterm embedded in the
   frame below. Get the id with `winfo_id()` after the frame is realised with
   `update_idletasks()`. Cleanest: one window, no WM fighting, no decoration.
   `xterm -into` needs the frame's own window, so pass `frame.winfo_id()`.
2. **Two windows** — a Tk bar at `+0+0` and an `xterm -b 0 -geometry
   WxH+0+BARH` below it. Works on any WM, but openbox may still decorate.
3. **A `Text` widget driving a pty yourself.** Last resort. Real terminal
   escape handling is a rabbit hole and `nano` will not work in it.

The bar's left buttons in EXPERT should be **EASY** and **NORMAL** — you are
already in EXPERT, so offering EXPERT again is a dead button. The right side
stays TURN OFF / RESTART, in that order, exactly as in EASY.

**Same privilege problem as EASY:** every button calls `lxos-set-mode`, which
needs root. Fix once, in one place, and both tiles and bar buttons start
working.

**Not to be built before the 6th.** It is a new file plus a new case in
`lxos-session-x`, and the session script is the one thing currently working.

### 4. EASY does not close when a mode button is pressed

`switch_mode()` starts `lxos-set-mode` and returns. The Tk window stays on top
of whatever the new session draws. The intended way out of EASY is `pkill`.
`lxos-set-mode` restarts lightdm, which should kill the window — it does not,
because the window is a child of the old session in a way lightdm does not
reap.

Fix (1.x): `switch_mode()` should destroy the Tk root after a short delay.

### 5. Mode does not survive a reboot

`/etc/lxos/mode` does not exist on a fresh card, and `/etc/lxos/session.conf`
says `headless`. So a cold boot lands wherever the daemon defaults. One line at
build time fixes it.

---

### 5b. Cloud Shell `~/go` is broken (owner, 2 Dec)

The original payload no longer starts. Symptom known, cause unknown, not
investigated. **Explicitly deferred.** Recorded here so it is not forgotten:
the historical script is currently non-functional, which matters if anyone ever
asks to see where LXOS came from.

---

### 11. EASY: "nothing works" — the tiles may have no apps to launch

`launch()` is honest, but the diagnosis stops at the tile:

```
if not cmd or not os.path.exists(cmd):
    messagebox.showinfo("Not installed", ...)
```

Two known holes:
- `lxos-firefox` and `lxos-mail` **do not exist in the payload**. The candidate
  lists fall through to `/usr/bin/firefox-esr` and `/usr/bin/thunderbird`, which
  only exist if apt succeeded.
- **The build swallows apt failure.** `apt-get install ... || echo 'APT-EXIT-'$? > /tmp/lxos-apt-failed`
  writes a note into the chroot's `/tmp` and then the build carries on. A card
  with no browser looks identical to a working one.

First thing to check on any suspect card:
```
dpkg-query -W -f='${Package} ${Status}\n' firefox-esr thunderbird 2>&1; command -v firefox-esr thunderbird
```

If they are missing, that is the whole bug, and it is a build bug, not a UI bug.

### 12. NEWS should open El Nuevo Día

Design change (owner, 2 Dec): NEWS is a link to **https://www.elnuevodia.com/**
— the local paper people actually read. Not Hacker News.

`/usr/local/bin/lxos-news` is one line, trivially changed:
```
exec firefox-esr "https://www.elnuevodia.com/" >/dev/null 2>&1 || exec firefox-esr
```
Also update the start page (`/usr/share/lxos/start.html`) and the YouTube tile
if the same localisation is wanted there.

### 13. Built-in ad blocker: uBlock Origin

Design decision (owner, 2 Dec): every LXOS ships with uBO, not an opt-in.

Reality on the Zero W:
- uBO **is** AMO-signed, so it loads from a profile drop-in:
  `/etc/skel/.mozilla/firefox/<profile>/extensions/uBlock0@raymondhill.net.xpi`
  plus `extensions.autoDisableScopes = 0` in `user.js`.
- Build must fetch the XPI at build time and pin the version + checksum.
- **Cost:** uBO wants ~40–60 MB on a good day. On 512 MB with one content
  process, it will be felt. Test before promising it.
- **Cheaper alternative that blocks more on this hardware:** a hosts-based
  blocker (StevenBlack list) in the image. No memory cost, no per-tab work.
  Best answer is probably both: hosts file in the image, uBO for the rest.

Needs a decision, not a build, before the 6th.

## HARDWARE LIMIT — Firefox cannot run on this board

`DISPLAY=:0 firefox-esr about:blank` →
`[1]+  Illegal instruction     firefox-esr about:blank`

Not a crash from memory pressure, not a display problem, not a tile problem.
The instruction itself does not exist on this CPU.

**Cause.** The Pi Zero W has an ARM1176 (ARMv6, `BCM2835`). Debian's and
Raspbian's `armhf` build targets ARMv7 and uses NEON vector instructions.
ARMv6 has no NEON at all. `libxul.so` executes `vmov.i32 q8` in its first
moments and the CPU raises SIGILL.

Upstream record:
- Debian #982794 — firefox-esr SIGILL on non-NEON armhf; skia's runtime NEON
  detection was removed, so Firefox enables NEON where it must not.
- Raspbian #1956152 — "Firefox packages are not ARMv6-compatible"; the ESR
  packages are built for ARMv7.
- **raspberrypi/trixie-feedback #22 (Oct 2025)** — "Pi Zero W shows Trixie as
  recommended, but both browsers are no longer compatible". Chromium *and*
  Firefox refuse to load on a Zero W under Trixie. Closed as an upstream issue,
  not planned: Raspberry Pi's position is that nothing can be done.

Our image is `2025-12-04-raspios-trixie-armhf-lite`. This is the exact
combination that issue describes.

**Consequences, in order of importance:**

1. **Four of the four EASY tiles are dead.** FIREFOX and MAIL launch browsers;
   NEWS and YOUTUBE launch Firefox with a URL. Every one of them ends in SIGILL.
2. **Thunderbird is almost certainly the same** (same toolchain, same NEON
   requirement). Test before assuming: `DISPLAY=:0 thunderbird` from SSH.
3. **uBlock Origin is moot** on this card. There is no browser to extend.
4. **The written report overstates this.** It says LXOS can browse the web,
   read mail and show a status panel. On a Zero W it cannot browse. Decide
   whether to soften that claim or change the hardware claim.

**Options, honestly ranked:**

| Option | Works? | Cost |
|---|---|---|
| Netsurf | Likely yes, pure C, no NEON | Own layout engine; El Nuevo Día and YouTube will render badly or not at all. No modern JS. |
| Dillo | Likely yes, very small | No CSS3, no JS. Worse than Netsurf for real sites. |
| Epiphany / WebKitGTK | Probably not — WebKit also uses NEON | Untested; check with `apt-cache policy epiphany-browser` |
| Chromium | **No.** Buster-legacy only | Would mean dropping Trixie entirely |
| Pi Zero 2 W | **Yes**, ARMv7 quad-core | Different board. Everything else in LXOS would work unchanged. |
| Keep VNC, browse on the laptop | Works today | Not the product. Honest fallback for the demo. |

**The cleanest technical answer for 1.x:** build LXOS32 for the **Pi Zero 2 W**
(ARMv7) as well. Same image content, same scripts; the browser starts working
because the CPU has NEON. The Zero W (ARMv6) remains the "no browser, panel and
desktop only" tier.

**Also: there is no internet on this card right now.** Wi-Fi is rfkill-blocked
and the USB gadget has no NAT to the laptop. So even a browser that ran would
open a blank page. Both must be true before NEWS or YOUTUBE mean anything.

---

## Cosmetic (after the demo, no rush)

### 6. Two lxpanel bars
One `lxpanel` process, two panels: `1024x32+0+0` top, `1024x26+0+742` bottom.
LXDE loads **every** file in `panels/`. The build ships one; a second config
exists somewhere. Find it before deleting anything.

### 7. No wallpaper
There is **no wallpaper image in the payload at all**, and nothing sets one.
The desktop is a flat colour because none was ever built. The starfield in the
design was never shipped.

### 8. NEWS and YOUTUBE tiles have no icon
`icon_for()` searches `/usr/share/pixmaps`, hicolor and nuoveXT2 — **never
`/usr/share/icons/lxos/`**, where all four of our icons live. FIREFOX and MAIL
matched stock pixmaps icons by luck; NEWS and YOUTUBE are ours, so they fell
back to text.

Fixed in the working tree as `patch-34-easy-icons.py`:
```
sudo sed -i 's|    for base, ext in (("/usr/share/pixmaps"|    for n in (256, 128, 64, 48):\n        q = "/usr/share/icons/lxos/lxos-%s-%d.png" % (name, n)\n        if os.path.exists(q):\n            return q\n    for base, ext in (("/usr/share/pixmaps"|' /usr/local/bin/lxos-easy
```

### 9. Panel redraws every 10 s when the UI exits
`lxos-eink` runs `while :; do python3 eink_ui.py --touch; ... sleep 10; done`.
Any exit from the UI triggers a full-panel refresh, which reads as a
self-check flash. Harmless but looks broken on stage. The exit status is in
`BOOT-REPORT.txt`; the cause is not yet known.

---

## Feature, not bug

### 10. `~/gocredits`
Lives in the working tree. Prints the original nekOS cat and the credits. Not
part of the OS by design — a relic you choose to run, so it cannot violate
"no pet in EASY".

---

## Idea, not a plan: LXOS Mobile on LineageOS 18

Raised 2 Dec, explicitly "thought processing", explicitly not now.

**The conceptual problem first.** EASY mode already *is* a phone interface: one
window, four big tiles, no keyboard, no password, no menu, no desktop. That is
what a phone home screen is. So "LXOS on a phone" is close to circular - the
phone already won that argument, and LXOS's actual value is bringing that
ergonomics *to a PC*, where nobody offers it.

**The engineering problem.** Debian gives one image per architecture. Android
gives one image per *exact device*: device tree, vendor blobs, kernel, then a
build measured in hours and a real risk of a brick. Everything LXOS is good at -
self-healing, one image, being switchable by editing one word on a FAT partition
- assumes a filesystem you control. Android takes that away.

**If it is ever done, the small version wins.** Do not build a ROM. Build a
**Device Owner kiosk app** (Android Enterprise / DPC). That is the documented,
supported way to have one app own the screen, survive reboots, disable the
keyboard, and pin the device to four buttons - the exact functional set of EASY
mode, without touching a kernel. It is a weekend, not a semester.

**Naming fits if it ever happens.** The rule is `LXOS[cpu architecture]`. A
modern Android phone is arm64, so `LXOS64` is already correct and no new name
is needed. The launcher is what changes, not the label.

### The concrete path, if it is ever built

**Nothing here needs a custom ROM.** A launcher is an APK. A kiosk is an APK
plus one `adb` command. Both install on a locked-bootloader phone.

Test devices the owner has:
- **Huawei P20 Lite** - bootloader locked (Huawei stopped issuing unlock codes in
  2018). Fine for an APK; useless for a ROM. Does not matter for this plan.
- **Echo Show 5, 1st gen (2019)** - already running LineageOS 18 (Android 11).
  MediaTek MT8163, ~1 GB RAM, 960x480 screen. Unofficial builds often have
  broken audio or camera; **test the microphone before designing around voice.**

**Three pieces, in order of difficulty:**

1. **The launcher** - one Activity, a 2x2 grid of big buttons, same palette as
   `lxos-easy` (`#16324f` / white tiles). Reuses the design that already exists.
2. **The terminal** - do not write one. Termux's `terminal-emulator` and
   `terminal-view` are Apache-2.0 libraries built for exactly this. Android
   blocks `Runtime.exec` for normal apps, so a shell needs a real pty library;
   Termux's is the one that works.
3. **Kiosk without root** - `adb shell dpm set-device-owner <pkg>/.AdminReceiver`
   once, then `setLockTaskPackages()` + `startLockTask()`. This is the supported
   way to get EASY-mode behaviour: one app owns the screen, survives reboot, no
   keyboard, no Escape.

**The assistant, honestly:**
- Gemini API is reachable from an APK (audio in, text or speech out) via the
  REST API or Firebase AI Logic, then Android's built-in TTS speaks the answer.
- **The API key must not ship inside the APK.** For a school demo keep it in a
  local config file and rotate it afterwards. An embedded key is a public key.
- Needs internet at all times, which is the philosophical clash: LXOS is a local,
  self-contained system. Cloud assistant is the opposite. Fine as a demo, worth
  saying out loud as a trade.
- The Echo Show is the poetic part: an Amazon assistant device, running your
  assistant. That is a good story.
