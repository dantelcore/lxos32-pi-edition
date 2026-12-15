# LXOS — what it is and why it exists

**LXOS = Lightweight X11 Operating System**, named against one question: **can it run on a
2002 ThinkPad?** That machine is the founding target, and every letter answers it —
"Lightweight" because 256 MB of RAM does not forgive, "X11" because a 2002 GPU has no
Wayland stack.

A second reading, **deLXe Operating System**, takes the **L** and **X** out of **deLuXe**.
The 0.7 codename plays on that, but it is a later reading of an older acronym, not its
origin.

**Pronounced "El Ex Ou Es"** — the four letters, spoken out: el-ex-oh-es. Not "lex-oss".

> A small, mouse-only Linux that turns a Raspberry Pi Zero W into a useable computer
> with a 2.13″ e-paper screen as its main status display.
> Plus **LXOS Go**, which puts the same layer on any Debian-based system.

---

## 0. Where it came from

Before LXOS there was **nekOS** — "NEtwork Kit", and because of cats. A `.sh` file
run inside a browser-hosted cloud console, with two jobs:

1. **Survive.** The console wiped `/usr/` on every restart, so the script copied
   itself into `/bin/` and rebuilt whatever it needed. Nothing to reinstall.
2. **Say hello.** It printed a cat and waited for one word: `~/go`. That word
   installed a virtual display and a desktop and handed back a screen in a tab.

`nekOS` was the bootloader; `~/go` was the payload. LXOS is that payload made
permanent — no browser, no web server, no proxy, just a desktop on the glass and
four buttons instead of a word nobody would ever type.

---

## 1. The one-paragraph version

LXOS is a layer that sits on top of a normal Debian/Raspberry Pi OS install and turns
it into a machine that can be used with **a mouse and nothing else**. There is no
keyboard, no monitor, and no login prompt. The desktop boots by itself, the four-button
e-paper panel shows what the system is doing, and every setting is changed by **editing
a text file on the SD card** from another computer. A separate tool, **LXOS Go**, applies
the same layer to any Debian-based OS that is already installed.

---

## 2. Why it exists

Not one of these is a stylistic choice. Each is a constraint the machine had to survive.

| Constraint | What it forced |
|---|---|
| **No keyboard** | Nothing may require typing. Autologin, an on-screen keyboard for when typing is unavoidable, and a four-button panel menu instead of a settings app. |
| **No monitor** | The **e-ink panel is the primary output**, not a decoration. It has to state system health in four digits, with no words and no assumptions. |
| **Mouse only** | Big targets, no right-click-only paths, no dialogs that need Tab or Enter. |
| **Power can be cut at any moment** | Every config file must be safe to truncate. Nothing may require a reinstall after an unclean shutdown. |
| **The card may be pulled and edited on another machine** | The FAT boot partition is a first-class control surface: `SESSION`, `MODES.txt`, `VNC`, Wi-Fi credentials. |
| **One board, 512 MB RAM, ARMv6** | No Electron, no modern browser engine assumptions, no heavy session. LXDE over XFCE, and even that is tight. |
| **Owner is not a Linux admin** | Self-healing files, fused settings, and a rule against shipping a rebuild for a guessed cause. |

**Who it is actually for:** people who know nothing about computers — old people,
mostly. Not Linux users. Someone who was handed a Pi in a case and wants to read the news
and watch YouTube, not administrate a machine. That is why there is no login prompt, no
terminal in the normal path, and no setting that requires a decision.

**NORMAL vs EXPERT, in those terms:**

| | **NORMAL** | **EXPERT** |
|---|---|---|
| For | The person the machine is for | Whoever is helping them |
| Looks like | A plain familiar desktop: panel on top, dock at the bottom, big targets | No LXOS UI: tiling window manager, terminal open, `lxos@LexiPi` |
| Can break things | No — nothing in it needs a decision | Yes, which is why it is not the default |

### Convenience is a pillar, not a nicety

The second principle, right after "it must not be possible to get lost":

**The thing a person wants should be one click away, and never behind a menu.**

That is why EASY puts four tiles on the screen instead of an app list, why the mode and
power buttons sit in a corner rather than in a settings dialog, and why the same rule
runs through everything else:

- No setting is buried three levels deep. Anything the owner might change is a **file on
  the boot partition**, editable from a phone.
- Nothing asks for a password to do something ordinary. Autologin, and no sudo prompts
  anywhere in the normal path.
- No confirmation dialog that has no consequence, and none that needs a keyboard.
- **The machine does the remembering** — mode, session, Wi-Fi — so nobody has to.

Convenience is also a constraint on the build, not a promise about features: every
addition has to shorten the common path or it does not belong. That is why the on-screen
keyboard is one command away but not on screen by default.

**The honesty rule:** the system states plainly what it cannot do, in the same place it
states what it can. It does not silently fail, and it does not pretend a broken
subsystem is fine.

---

## 3. Two separate subsystems

This distinction matters more than any other in the design:

```
        ┌─────────────────────┐        ┌──────────────────────┐
        │   E-INK SUBSYSTEM   │        │  DESKTOP SUBSYSTEM   │
        │  2.13" 122x250      │        │  X + window manager  │
        │  1-bit, always on   │        │  HDMI or VNC         │
        └─────────────────────┘        └──────────────────────┘
                    │                              │
                    └──────── shared state ────────┘
                        /etc/lxos/state.json
```

They are **not** mirrors of each other. The panel shows status and menus; the desktop
is a normal desktop. Nothing in LXOS spans both,
sharing a single state file.

---

## 4. The three modes

Chosen with the buttons on the e-paper HAT, remembered across reboots. Default: **NORMAL**.

| Mode | What it is |
|---|---|
| **EASY** | **The four giant tiles are the main screen itself** — one per app, oversized logos, filling the display from boot. Not a launcher you open: there is no desktop behind them, no menu, no panel. No pet, no settings. **This is the mode you hand to someone who has never used a computer** — one click to the thing they wanted, and nowhere to get lost. |
| **NORMAL** | A stock desktop environment (LXDE). Panel on the **top edge**, macOS-style dock at the bottom. Nothing to decide, nothing to break. |
| **EXPERT** | **The EASY window, with the four tiles replaced by a command prompt.** Same top bar, same two power buttons, terminal filling the rest of the screen. Not a desktop — the thing above still applies: there is nothing behind it to get lost in. |

---

## 5. The pet — Lexis Nekopi (removed)

The cat was designed, named, and drawn by the owner. **It is not in the product.**

It was cut deliberately: EASY mode is one screen with four tiles, and a mascot
competing with those four tiles is the one thing a person who has never used a
computer will click by accident. Everything the pet did on the panel is now done
by the health code, which says more and asks for nothing.

The cat survives in two places and no others:
- **`~/gocredits`** — a relic the user chooses to run. It prints the original
  nekOS cat and the credits, once, and exits. Nothing is on the desktop, nothing
  is on the panel, nothing appears in EASY.
- The story in §0.

**Do not reintroduce it into the launcher, the panel, or the session.** This has
already been argued and settled.

---

## 6. The health code

Four digits on the panel, in this order:

```
   P   T   N   D
   │   │   │   └── Desktop   (X server present)
   │   │   └────── Network
   │   └────────── Touch     (GT1151 controller)
   └────────────── Panel     (e-ink itself)
```

Values: **0** ok · **1** warn · **2** fail · **3** absent.

`0000` means everything is healthy, and at `0000` the code **hides itself** — you only
see digits when something wants attention. The same information is written to
`HEALTH.txt` and `HEALTH.png` on the boot partition every boot and refreshed by a timer,
so a card can explain itself with no screen and no network at all.

---

## 7. The boot partition is the control surface

The FAT partition is readable and writable from Windows, macOS, Linux — including from
a phone. Everything the owner needs to change lives there:

| File | Does |
|---|---|
| `SESSION` | `lxde` or `xfce` — which desktop to start |
| `MODES.txt` | change the panel mode without touching the machine |
| `VNC` | serve the desktop over VNC, localhost only |
| `lxos-wifi.txt` | Wi-Fi credentials |
| `HEALTH.txt` / `HEALTH.png` | what the system thinks is wrong |
| `DESKTOP-REPORT.txt`, `Xorg.0.log` | diagnostics after a failure |

---

## 8. The five builds

Four release lines, two per architecture.

| # | Build | Arch | Devices | Desktop |
|---|---|---|---|---|
| 1 | **LXOS32 — Pi Zero W** | armhf / ARMv6 | Pi Zero W; also boots Zero 2 W, Pi 2, Pi 3 | LXDE (XFCE one word away) |
| 2 | **LXOS32 — x86** | i386 | any 32-bit x86 PC, and 64-bit PCs that boot 32-bit | XFCE |
| 3 | **LXOS64 — Pi** | arm64 | Raspberry Pi 4 and 5 | not yet decided — see below |
| 4 | **LXOS64 — KDE** | amd64 | any 64-bit x86 PC, BIOS or UEFI | KDE Plasma 6 on X11 |
| 5 | **LXOS64 — Cinnamon** | amd64 | any 64-bit x86 PC, BIOS or UEFI | Cinnamon |

**"32" and "64" mean CPU word size, not board** — so the Pi appears in both families.

- **#1 is the reference build** and the hardest target: 512 MB RAM, single-core ARMv6,
  no keyboard, no monitor, e-paper as the primary output.
- **#2** is for old PCs that still work and get handed to a grandparent. Deliberately
  thin: `--apt-recommends=false`, no Tor or Tails packages.
- **#3** is the full-fat one: `kde-full`, Calamares installer, ~3 GB, 2 128 packages,
  158 applications in the menu, console setup offered before the desktop.
- **#4** is the same amd64 base with Cinnamon, for people who find Plasma's menus too much.
- **#3 (LXOS64 Pi) is intended but not yet produced.** The ARM64 images in the release
  folder are the older NekOS line — headless, different name, different product. No
  desktop choice has been made for LXOS64 Pi, so none is written here.

## 9. LXOS Go

**LXOS Go transforms any Debian-based OS into an LXOS instance.**

This is deliberately separate from the Pi image:

| | LXOS (image) | **LXOS Go** |
|---|---|---|
| What it is | A complete flashable OS for the Pi Zero W | A layer applied to an **existing** Debian-based install |
| Target | Raspberry Pi Zero W, armhf | Any Debian/Ubuntu derivative: amd64, i386, arm64, armhf |
| Install | Flash the `.img` | Run the installer on a machine that is already working |
| Keeps | Stays under the LXOS tree | Keeps the user's existing system, desktop, and files |

The point of Go is that the *behaviour* — mouse-only operation, the four-digit health
code, boot-partition switches, the mode system — is not tied to the Pi. Anything
running Debian can become an LXOS machine without flashing anything.

Already demonstrated in other targets: an AMD64 build with the full KDE suite, and a
32-bit x86 build on XFCE/bookworm.

---

## 10. Release lineage and names

Codenames follow one rule: **capital `L`, then capital `X`.** Betas keep `betaN.N` in
their filenames; the codename goes in the release notes (and, from 0.8, on the panel
header).

| Version | Codename | Note |
|---|---|---|
| 0.7 | **deLuXe** | Deliberately not shown on the panel header |
| 0.8 | **SiLeX** | First version that puts its codename on the panel |
| 0.9 | **LuXor** | planned |
| 1.0 | **LeXis** | planned |

Benchmarks are named the same way: LynX, CaLyX, PoLLuX, ParaLLaX, BoLaX.

---

## 11. What 0.8 (SiLeX) contains

- **Desktop that actually appears.** Six autostart entries (panel, wallpaper, dock,
  terminal, pointer, keyboard), autologin, icon theme, core fonts, `tint2` dock.
- **Display that does not depend on HDMI.** `x11vnc` at boot, localhost only, plus a
  forced kernel video mode for machines that refuse EDID handshakes.
- **E-ink panel** with the health code and the three modes: EASY / NORMAL / EXPERT.
- **neofetch and fastfetch**, bundled as ARMv6 builds and installed offline on first boot.
- **USB gadget networking** — SSH over the charging cable, no router and no Wi-Fi needed.
- **MAC randomisation** on every interface by default.
- Firefox, Thunderbird, a news shortcut, and YouTube, preinstalled.
- Verified: **346 automated checks, 0 failures**, run against the finished image.

---

## 12. Hardware realities, stated honestly

- **No browser can run on this board.** Firefox, Chromium, Midori and every
  derivative die with `Illegal instruction` on ARMv6: Debian's `armhf` packages
  use NEON, and this CPU has no NEON. Confirmed upstream (Debian #982794,
  Raspbian #1956152, raspberrypi/trixie-feedback #22 — closed as unfixable). The
  web stack is **NetSurf + `lxos-read` + `lxos-yt`** instead. A Pi Zero 2 W is
  ARMv7 and would fix it, but the board is not the one being used.
- **The Zero W has one USB data port.** It is used as a **gadget** (USB Ethernet for SSH),
  so a keyboard plugged into it does nothing. Host mode is a one-line change but costs
  the SSH path.
- **A USB 2.0 capture card cannot be the only display.** 480 Mbit/s, no EDID: it locks
  during firmware boot and loses the signal at the KMS handover. VNC is the real answer.
- **1920×1080 is heavy** for a VideoCore IV. 720p is one `xrandr` away.
- **The Waveshare panel** has a V4 sticker but the V3 driver is what draws. V3 ships as
  the default, with automatic fallback.
- **Geekbench does not exist for ARMv6.** There is no port; it will not be included.

### Minimum requirements

| Build | CPU | RAM | Storage |
|---|---|---|---|
| **LXOS32 — Pi Zero W** | ARMv6 single core | **512 MB** (427 MiB usable, measured) | 8 GB min, **32 GB recommended** |
| **LXOS32 — x86** | 32-bit x86 | ~512 MB | 8 GB |
| **LXOS64 — Pi** | Pi 4 / Pi 5 | ≥2 GB | 16 GB |
| **LXOS64 — KDE** | dual-core 64-bit x86 | ≥2 GB (4 GB comfortable) | 25 GB |
| **LXOS64 — Cinnamon** | dual-core 64-bit x86 | ≥2 GB | 20 GB |
| **LXOS Go** | the host's | the host's | ~500 MB added |
| **LXOS Mobile** (idea only) | any Android 11+ phone | device-dependent | one APK |

The Zero W row is measured (427 MiB usable). The others are floor guidance, not
measurements taken here — KDE is the row most likely to bite.

### Compatibility at a glance

| Device / system | Supported | How |
|---|---|---|
| Raspberry Pi Zero W | ✅ the target — **but no browser** (ARMv6, see §12) | LXOS32-PiZeroW |
| Raspberry Pi Zero 2 W / Pi 2 / Pi 3 | ✅ boots (v7 kernel kept) | LXOS32-PiZeroW |
| Raspberry Pi 4 / 5 | ✅ intended — **LXOS64 Pi not yet produced** | LXOS64-Pi |
| 32-bit x86 PC | ✅ | LXOS32 x86 |
| 64-bit x86 PC, BIOS or UEFI | ✅ | LXOS64 KDE / Cinnamon |
| Any existing Debian-based install | ✅ | **LXOS Go** layer |

---

## 13. Glossary

- **HAT** — Hardware Attached on Top; the e-paper board stacked on the Pi.
- **GT1151** — the touch controller on the Waveshare panel (I²C, address 0x14).
- **Gadget mode** — the Pi pretending to be a USB Ethernet adapter over its power cable.
- **EDID** — the data a display sends describing itself. No EDID means the Pi cannot
  negotiate a mode, which is why forcing one on the kernel command line matters.
- **KMS** — Kernel Mode Setting; the modern display driver path that takes over from
  the firmware and does its own detection.
