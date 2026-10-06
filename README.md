<div align="center">

<img src="assets/branding/lxos-mark-256.png" width="120" alt="LXOS mark">

# LXOS32 — Pi Edition

**Lightweight X11 Operating System** · pronounced *"el-ex-oh-es"*

[![Release](https://img.shields.io/badge/release-1.X%20Release%201-d7261e)](https://github.com/dantelcore/lxos32-pi-edition/releases/tag/v1.X-r1)
[![License: MIT](https://img.shields.io/badge/license-MIT-111111)](LICENSE)
[![Platform](https://img.shields.io/badge/platform-Raspberry%20Pi%20Zero%20W-56544d)](#)
[![Base](https://img.shields.io/badge/base-1.0%20LeXis%20%28frozen%29-56544d)](#version-naming)

A mouse-only Debian/Raspberry Pi OS layer that turns a **Raspberry Pi Zero W** into a
usable computer, with a **2.13″ e-paper panel as the primary display**.

Current release: **1.X Release 1** · base image: **1.0 LeXis** (frozen)

**Site:** [dantelcore.github.io/lxos32-pi-edition](https://dantelcore.github.io/lxos32-pi-edition/)
**Run it:** [x86 build, real emulation](https://dantelcore.github.io/lxos32-pi-edition/demo/emulator/) ·
[interface simulation](https://dantelcore.github.io/lxos32-pi-edition/demo/)

</div>

---

## What this is

LXOS is not a distribution built from scratch. It is a **layer on top of a normal
Debian / Raspberry Pi OS install** that removes everything a normal desktop assumes
you have:

| Assumption | What LXOS does instead |
|---|---|
| A keyboard | Autologin, on-screen keyboard only where typing is unavoidable, a four-button panel menu instead of a settings app |
| A monitor | The 2.13″ e-paper HAT is the **main output** — system health in four digits, no words |
| A desktop session you start | The desktop starts itself, and the mode is chosen by a file on the SD card |
| A terminal to configure things | Pull the card, edit a text file on another computer, put it back |
| A clean shutdown | Every config file is safe to truncate; nothing needs a reinstall after the plug is pulled |
| 512 MB RAM, ARMv6 | LXDE over XFCE, NetSurf, and small purpose-built tools — no Electron, no modern browser engine |

The founding target was even older: the question the whole system answers is
**"can it run on a 2002 ThinkPad?"** — which is why the name is *Lightweight* and *X11*.

Full background: [`docs/about-lxos.md`](docs/about-lxos.md) ·
[`docs/name-and-devices.md`](docs/name-and-devices.md)

---

## The four digits on the panel (P-T-N-D)

The e-paper panel reports health as four digits, one per subsystem, each `0`–`3`:

| Digit | Checks |
|---|---|
| **P** — Panel | The e-paper display itself |
| **T** — Touch | The GT1151 touch controller |
| **N** — Network | Network connection state |
| **D** — Desktop | Whether the X server is running |

`0` correct · `1` warning · `2` failure · `3` component absent

## The three modes

| Mode | What it is |
|---|---|
| **EASY** | Eight plain-language buttons, large type, EN/ES. Nothing to learn. |
| **NORMAL** | The default. Standard desktop, window manager, panel. |
| **EXPERT** | Full menu, terminal, the raw tools. |

## Config lives on the boot partition

No app. Edit these files on the FAT boot partition from any other computer:

| File | Does |
|---|---|
| `SESSION` | What tty1 runs (`plain` / `vnc` / `xfce` / `easy` / `eink`) |
| `MODES.txt` | Mode selection and notes |
| `VNC` | Virtual display on/off |
| `lxos-wifi.txt` | Wi-Fi credentials |
| `HEALTH.txt`, `HEALTH.png` | Last health report written by the system |
| `DESKTOP-REPORT.txt`, `Xorg.0.log` | Desktop diagnostics |

---

## Download

The image is a **Release asset**, not a file in the repo (it is 1.24 GB compressed):

**→ [Release v1.X-r1](https://github.com/dantelcore/lxos32-pi-edition/releases/tag/v1.X-r1)** —
[`LXOS32-PiZeroW-armhf-1.X-r1.img.xz`](https://github.com/dantelcore/lxos32-pi-edition/releases/download/v1.X-r1/LXOS32-PiZeroW-armhf-1.X-r1.img.xz)
· 1,330,642,980 B

Verify before you write it to a card:

```bash
sha256sum -c firmware/LXOS32-PiZeroW-armhf-1.X-r1.img.xz.sha256
# expected: 37788dceb78b2107832cf1ee57e6406f89d367d65515ebfbb5954f0bde9cd49e
```

Write it to the card:

```bash
xz -dc LXOS32-PiZeroW-armhf-1.X-r1.img.xz | sudo dd of=/dev/sdX bs=4M status=progress conv=fsync
```

Or open the `.xz` directly in **Raspberry Pi Imager** (it accepts compressed images).
**Never flash the card you are currently booted from.**

First login: `lxos` / `lxos` — change it on first boot.

## Version naming

| Name | Meaning |
|---|---|
| **0.x** | Development line. `0.8 SiLeX` is a **beta** — old evidence labelled `0.8` stays labelled `0.8`. |
| **1.0 LeXis** | The **frozen base image**. Immutable. |
| **1.X Release 1** | Built on top of 1.0. This is what runs. |
| **1.X Release 2** | Next. |

There is no `1.1` and no `beta1.1` in this project. The image name is always
`LXOS32-PiZeroW-armhf-1.X-r1.img.xz`.

---

## Measured result

The project's comparison is **boot time, on the Pi**:

| | Conventional desktop install | LXOS32 1.X Release 1 |
|---|---|---|
| Boot to usable | **90 s** | **45 s** |

That is **−45 s**, roughly **50% faster**, about **2×**. Hypothesis supported.

Not included, deliberately:

- **Geekbench** — there is no ARMv6 build, so it is not part of this project's data.
- **Any MacBook / macOS / Windows numbers** — a different machine, a different test.

Full method, tables and limitations: [`report/`](report/) ·
[`research/01_MEASUREMENT_RUNBOOK.docx`](research/01_MEASUREMENT_RUNBOOK.docx) ·
[`data/03_Data_Collection_MASTER.xlsx`](data/03_Data_Collection_MASTER.xlsx)

## Known limitations

- **ARMv6 has no NEON.** Firefox and Chromium are therefore never default here.
  Browsing is handled by **NetSurf** plus two small purpose-built tools,
  `lxos-read` and `lxos-yt`.
- The Pi Zero W has **512 MB RAM** (427 MiB usable) and a single-core 1 GHz CPU.
  Everything heavy is out of scope by design.
- The e-paper panel refreshes slowly and inverts on partial update — it is a
  status display, not a screen.
- Open defects for the next release are tracked honestly in
  [`docs/backlog-1.x.md`](docs/backlog-1.x.md). A patch existing is not the same
  as a bug being fixed.

---

## Repository contents

```
src/           Build kit — patch set and payload for this release
report/        Written documentation — EN + ES, PDF and editable DOCX
presentation/  Slide deck (PDF) + the 60-second talk script
research/      Measurement runbook, background research
references/    Sources
data/          Data collection workbook
media/         Photo shot list, filming guide
docs/          Project background, naming and devices, 1.x backlog, release notes
assets/        Logo and wallpapers
firmware/      Image checksum + how to get the image
```

## Credits

Design, build, measurement and documentation: **dantelcore**.

A personal project. Prior art in the same lineage: **nekOS** (*NEtwork Kit*) — a `.sh` file that lived in a
browser-hosted cloud console, printed a cat, and waited for the word `~/go`.
LXOS is that payload made permanent.

## Source

`src/` holds the build kit: the patch set and payload that turn the frozen
1.0 LeXis base into this release. Python and shell, no build system to install.

```
src/build-lxos-r1.sh          the build sequence
src/build-kit/.../patches/    the numbered patch set
src/build-kit/.../payload/    files copied into the image
```

Start at [`src/README.md`](src/README.md).

## Verify the download

```bash
sha256sum -c firmware/LXOS32-PiZeroW-armhf-1.X-r1.img.xz.sha256
```

## License

[MIT](LICENSE) © 2026 dantelcore
