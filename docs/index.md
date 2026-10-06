---
title: LXOS32 Pi Edition
description: A mouse-only Linux for the Raspberry Pi Zero W, with a 2.13-inch e-paper panel as its main display.
---

# LXOS32 — Pi Edition

**Lightweight X11 Operating System** for the Raspberry Pi Zero W.

A small, mouse-only layer on top of Debian / Raspberry Pi OS that turns a
Raspberry Pi Zero W into a usable computer, with a **2.13-inch e-paper panel as
the primary display**. No keyboard, no monitor, no login prompt. Every setting is
changed by editing a text file on the SD card from another machine.

- **Current release:** 1.X Release 1 — built on the frozen 1.0 LeXis base
- **Image:** `LXOS32-PiZeroW-armhf-1.X-r1.img.xz` (1,330,642,980 B)
- **Target:** Raspberry Pi Zero W — ARMv6 / armhf, 512 MB RAM
- **Boot to usable:** **45 s**, against **90 s** for a conventional install
  (−45 s · ~50% · ~2×)

## The four digits on the panel

The e-paper display reports system health as a four-digit code, one digit per
subsystem, each from `0` to `3`:

| Digit | Checks |
|---|---|
| **P** | Panel — the e-paper display |
| **T** | Touch — the GT1151 touch controller |
| **N** | Network — connection state |
| **D** | Desktop — whether X is running |

`0` correct · `1` warning · `2` failure · `3` component absent

## Three modes

**EASY** — eight plain-language buttons, large type, English and Spanish.
**NORMAL** — the default desktop. **EXPERT** — full menu, terminal, raw tools.

## Try it in the browser

Two pages, and both say plainly what they are:

- **[Run the x86 build for real](https://dantelcore.github.io/lxos32-pi-edition/demo/emulator/)** —
  a real Linux kernel and the LXOS console layer booting inside **v86**, a 32-bit x86
  emulator in WebAssembly. The **250 × 122 e-paper panel** and the console, both live:
  the panel is composed by a program inside the guest and its pixels are shipped out of
  the emulated serial port, and taps on it become the same keys a finger would press.
  Real keystrokes, real menus, `/tmp/HEALTH.txt` written by the guest itself. It is the
  **x86 build of the console layer**, not the Raspberry Pi image: that one is ARMv6 and
  cannot run in a browser at any sensible speed.
- **[Walk through the interface](https://dantelcore.github.io/lxos32-pi-edition/demo/)** —
  a simulation, about 20 KB of HTML and JavaScript, no kernel: the EASY desktop, the NORMAL
  session, the EXPERT terminal and the P‑T‑N‑D panel, clickable.

## Download

- [Release 1.X Release 1](https://github.com/dantelcore/lxos32-pi-edition/releases/tag/v1.X-r1)
- [Repository and source](https://github.com/dantelcore/lxos32-pi-edition)
- [Documentation, English and Spanish](https://github.com/dantelcore/lxos32-pi-edition/tree/main/report)
- [Build kit — the patch set and payload](https://github.com/dantelcore/lxos32-pi-edition/tree/main/src)

Verify before flashing:

```
sha256sum -c LXOS32-PiZeroW-armhf-1.X-r1.img.xz.sha256
# 37788dceb78b2107832cf1ee57e6406f89d367d65515ebfbb5954f0bde9cd49e
```

## Known limitations

- **ARMv6 has no NEON**, so Firefox and Chromium are never default here.
  Browsing is NetSurf plus two small purpose-built tools, `lxos-read` and `lxos-yt`.
- 512 MB RAM (427 MiB usable), single-core 1 GHz. Everything heavy is out of scope.
- The e-paper panel is a status display, not a screen — it refreshes slowly.
- Open defects for the next release are listed in the repository, honestly:
  [`docs/backlog-1.x.md`](https://github.com/dantelcore/lxos32-pi-edition/blob/main/docs/backlog-1.x.md).

## Project

A personal project. Prior art in the same lineage: **nekOS** (*NEtwork Kit*), a
`.sh` file that lived in a browser-hosted cloud console, printed a cat, and waited
for the word `~/go`. LXOS is that payload made permanent.

MIT licensed. Source, documentation and release at
[github.com/dantelcore/lxos32-pi-edition](https://github.com/dantelcore/lxos32-pi-edition).

<script type="application/ld+json">
{
  "@context": "https://schema.org",
  "@type": "SoftwareApplication",
  "name": "LXOS32 Pi Edition",
  "alternateName": "Lightweight X11 Operating System",
  "operatingSystem": "Linux (Debian / Raspberry Pi OS), ARMv6 armhf",
  "applicationCategory": "OperatingSystem",
  "description": "A mouse-only Linux layer for the Raspberry Pi Zero W with a 2.13-inch e-paper panel as the primary status display. P-T-N-D health code, three modes, configuration via the SD card.",
  "url": "https://dantelcore.github.io/lxos32-pi-edition/",
  "downloadUrl": "https://github.com/dantelcore/lxos32-pi-edition/releases/tag/v1.X-r1",
  "softwareVersion": "1.X Release 1",
  "license": "https://github.com/dantelcore/lxos32-pi-edition/blob/main/LICENSE",
  "requirements": "Raspberry Pi Zero W (ARMv6), 4 GB microSD, Waveshare 2.13-inch Touch HAT V4",
  "isAccessibleForFree": true,
  "author": { "@type": "Person", "name": "dantelcore", "url": "https://github.com/dantelcore" }
}
</script>
