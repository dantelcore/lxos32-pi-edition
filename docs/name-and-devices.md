# LXOS — name, purpose, devices, and minimum requirements

## The name

### What the letters stand for

**LXOS = Lightweight X11 Operating System**

| | |
|---|---|
| **L** | Lightweight |
| **X** | X11 |
| **O** | Operating |
| **S** | System |

And the second reading, which is where the release names come from:

**deLXe Operating System** — taking the **L** and the **X** out of **deLuXe** — is a
second reading, and it is what the 0.7 codename plays on. **It is not the origin.** The
acronym came first, from the founding hardware:

> **The whole system is built around one question: can it run on a 2002 ThinkPad?**

Every letter is a decision that question forced. **Lightweight**, because 256 MB of RAM
does not forgive. **X11**, because a machine of that age has no Wayland stack and its GPU
is a fixed-function blob from an era before shaders. **Operating**, because it is what
the system does.

**deLuXe is a later reading of an older acronym, not the source of it.** 0.7 carries that
codename because it reads back into the name — not because the name came from it.

*(Footnote for the record: a 2002 ThinkPad was IBM-branded — Lenovo bought IBM's PC
division in 2005. Same machines, different badge.)*

**Pronounced "El Ex Ou Es"** — the four letters, spoken out: el-ex-oh-es. Not "lex-oss".
Say it that way in a video, on a call, or to someone who asks what you're running.

The system itself is built around **Lexis Nekopi**, the cat that lives on the e-paper
panel.

### Naming rule

**`LXOS` + `[cpu architecture]`**

The number is the **CPU word size**, not the device:

| Name | Means |
|---|---|
| **LXOS32** | any 32-bit target — ARMv6/armhf **and** i386 |
| **LXOS64** | any 64-bit target — amd64 **and** ARM64 |

So the Pi appears twice, once in each family, and "LXOS64 Pi" is a real thing rather
than a contradiction. A build is described by both parts: *LXOS64 on Pi 4*, *LXOS32 on
i386*, *LXOS32 on Zero W*.

Codename rule: **capital `L`, then capital `X`.** Betas keep `betaN.N` in filenames; the
codename appears in the release notes and, from 0.8, on the panel header.

| Version | Codename | Note |
|---|---|---|
| 0.7 | **deLuXe** | reads back into the acronym (de**LX**e **O**perative **S**ystem) — a take on the name, not its origin |
| 0.8 | **SiLeX** | ← current |
| 0.9 | **LuXor** | planned |
| 1.0 | **LeXis** | planned |

Benchmarks follow the same pattern: LynX, CaLyX, PoLLuX, ParaLLaX, BoLaX.

---

## Founding hardware — a 2002 ThinkPad

This is the constraint the whole project was measured against **before** the Pi existed.

| | 2002-era ThinkPad | Raspberry Pi Zero W |
|---|---|---|
| CPU | Pentium III-M / 4-M, **32-bit x86, no PAE** | ARMv6, single core |
| RAM | **256 MB – 1 GB** | 512 MB (427 MiB usable) |
| Graphics | fixed-function, no shader-capable driver | VideoCore IV, KMS |
| Display stack | **X11 only** — no viable Wayland | KMS + X11 |

Everything that looks like an opinion in LXOS is a consequence of that row of numbers:

- **LXOS32 x86 exists at all** because that is the founding machine, and it is i386
  rather than i686-PAE on purpose.
- **X11, not Wayland.** Wayland on a 2002 GPU is not a trade-off, it is a non-starter.
- **Nothing Electron-based, anywhere.** Which is why EASY mode is Tk and the launcher is a
  shell script.
- **`--apt-recommends=false`** on the x86 build: recommends would roughly double it.
- The Pi Zero W is *harder* than the ThinkPad in memory (427 MiB usable) and *easier* in
  graphics, which is why it became the reference build.

If a feature cannot run on a 2002 ThinkPad, it does not go in the default path. That is
what "Lightweight" is doing in the name — it is a spec, not an adjective.

## What it is for

**A computer for someone who knows nothing about computers.**

That is the design brief, and it is why almost every decision in LXOS looks odd until you
know it. The person this is for is not a Linux user and does not want to become one:

- They should never see a login prompt, a terminal, or a settings screen full of acronyms.
- They should never have to type anything to get started.
- If it breaks, **it should say so on a small screen** — not in a log file.
- If a setting must change, someone else should be able to change it by **editing a text
  file on the SD card** from another computer, and hand it back.

Old people, mostly. Non-technical family members. Someone who was given a Pi in a case and
wants to read the news and watch YouTube, not administrate a machine.

### The modes, in those terms

| Mode | For | What it looks like |
|---|---|---|
| **EASY** | Someone who has never used a computer | **The four giant tiles ARE the main screen** — one per app, oversized logos, filling the display the moment it boots. There is no desktop behind them, no menu to open, no panel to learn. No pet, no settings. One click to the thing you wanted. |
| **NORMAL** | Daily use, default | A plain familiar desktop. Panel at the top, dock at the bottom, big targets. Nothing in it needs a decision. |
| **EXPERT** | Whoever is helping them | No LXOS UI at all: tiling window manager, terminal already open, prompt `lxos@LexiPi`. |
| **PET** | Anyone | The pet's own page on the glass. |

**EASY is the point of the whole project.** It is the mode you hand to a 78-year-old. It
does not open a launcher — it *is* the screen: four tiles the size of a hand, each opening
one thing, filling the display from the moment the machine comes on. Nothing to find,
nothing to open, nothing to close. No way to get lost, because there is nowhere to go.

NORMAL is the default because it is the one that must not fail. EXPERT exists so the
person fixing the machine does not have to fight the friendly front-end — and so the
friendly front-end never has to grow a "just in case" menu item.

---

## The five builds

| # | Build | Arch | Devices | Desktop |
|---|---|---|---|---|
| 1 | **LXOS32 — Pi Zero W** | armhf / ARMv6 | Pi Zero W; also boots Zero 2 W, Pi 2, Pi 3 | LXDE (XFCE one word away) |
| 2 | **LXOS32 — x86** | i386 | any 32-bit x86 PC, and 64-bit PCs that boot 32-bit | XFCE |
| 3 | **LXOS64 — Pi** | arm64 | **Raspberry Pi 4 and 5** | see note |
| 4 | **LXOS64 — KDE** | amd64 | any 64-bit x86 PC, BIOS or UEFI | KDE Plasma 6 on X11 |
| 5 | **LXOS64 — Cinnamon** | amd64 | any 64-bit x86 PC, BIOS or UEFI | Cinnamon |

**#1 is the reference build** and the hardest target: 512 MB RAM, single-core ARMv6,
no keyboard, no monitor, e-paper as the primary output. Everything in LXOS was designed
against its limits first.

**#2** is for old PCs that still work and get handed to a grandparent. Deliberately thin:
`--apt-recommends=false`, no Tor or Tails packages.

**#3** is the 64-bit Pi — same idea, more capable board, and the only ARM64 line.

**#4** is the full-fat one: `kde-full`, Calamares installer, ~3 GB ISO, 2 128 packages,
158 applications in the menu, console setup offered before the desktop.

**#5** is the same amd64 base with Cinnamon, for people who find Plasma's menus too much.

### Note on LXOS64 Pi

The ARM64 images currently in the release folder are the **older NekOS line**
(`NekOS-Xfneko-ARM64-UEFI-Headless-512M.iso`, `NekOS-Xfneko-Pi4-Headless-512M.img.xz`) —
a different name and a different product. **LXOS64 Pi as an LXOS-branded, mode-aware
build has not been produced yet.** What exists today is headless ARM64. I am not going to
write down a desktop choice for it that nobody has made; say which desktop you want and
it goes in the same table as the others.

---

## Minimum requirements

| Build | CPU | RAM | Storage | Notes |
|---|---|---|---|---|
| **LXOS32 — Pi Zero W** | ARMv6 single core (BCM2835) | **512 MB** (427 MiB usable, measured) | 8 GB card minimum; **32 GB recommended** | The reference target. Below this, nothing in the family will run. |
| **LXOS32 — x86** | 32-bit x86, **no PAE needed** (2002-era CPU) | **256 MB** minimum | 8 GB | XFCE. Also runs on 64-bit machines. |
| **LXOS64 — Pi** | Pi 4 / Pi 5 | **≥2 GB** | 16 GB card | ARM64. Pi 4 with 1 GB is below the comfortable line. |
| **LXOS64 — KDE** | dual-core 64-bit x86 | **≥2 GB** (4 GB comfortable) | 25 GB | KDE Plasma 6 is the heaviest desktop in the family; it is the reason this row is fat. |
| **LXOS64 — Cinnamon** | dual-core 64-bit x86 | **≥2 GB** | 20 GB | |
| **LXOS Go** | matches the host system | matches the host system | ~500 MB added | It is a layer, so the host's requirements plus a little. |

**What is measured vs estimated:** the Pi Zero W figures are measured on real hardware
(427 MiB usable RAM, 4.4 GB written card). The x86 and ARM64 rows are guidance based on
what each desktop needs, not measurements taken here — treat them as floors, and expect
the KDE row to be the one that actually bites.

---

## Compatibility, at a glance

| Device / system | Supported | Build |
|---|---|---|
| Raspberry Pi Zero W | ✅ the target | LXOS32-PiZeroW |
| Raspberry Pi Zero 2 W / Pi 2 / Pi 3 | ✅ boots (v7 kernel kept) | LXOS32-PiZeroW |
| Raspberry Pi 4 / 5 | ✅ intended — **build not yet produced** | LXOS64-Pi |
| 32-bit x86 PC | ✅ | LXOS32 x86 |
| 64-bit x86 PC (BIOS or UEFI) | ✅ | LXOS64 KDE / Cinnamon |
| Any existing Debian-based install | ✅ via the layer | **LXOS Go** |

**Not supported, and will not be:**

- **ARMv6 has no Geekbench.** No port exists. Not included, anywhere.
- **The Zero W's single USB data port cannot be a keyboard port and an SSH port at once.**
  It ships as a gadget (SSH over the cable). One line to change, and it costs the SSH.
- **A USB 2.0 capture card cannot be the only display** on the Zero W. 480 Mbit/s, no
  EDID. VNC is the real answer on that board.

---

## LXOS Go

**Turns any Debian-based OS into an LXOS instance.**

| | LXOS (images) | **LXOS Go** |
|---|---|---|
| What it is | Complete flashable OS | Layer on top of an existing install |
| Install | Flash the card or ISO | Run the installer on the machine |
| Keeps your system | Replaces it | **Keeps it** |
| Targets | The five builds above | Any Debian/Ubuntu derivative |

---

## Where the files are

| | |
|---|---|
| Pi Zero W image (0.8 SiLeX) | https://drive.google.com/file/d/1w3audv516UFSxP3IiVDlNTea3hNvDFWc/view |
| Full project description | `LXOS-ABOUT.md` |
| 0.8 release notes | `LXOS32-0.8-RELEASE.md` |
| Verify a Pi image after flashing | `verify-lxos32.sh` — 346 checks |

**Login on every build:** `lxos` / `lxos`. Change it with `passwd`.
