# LXOS32 Pi Edition — 1.X Release 1

**Released:** 2026
**Base image:** 1.0 LeXis (frozen, immutable)
**Asset:** `LXOS32-PiZeroW-armhf-1.X-r1.img.xz`
**Size:** 1,330,642,980 B
**SHA-256:** `37788dceb78b2107832cf1ee57e6406f89d367d65515ebfbb5954f0bde9cd49e`

```
Target      Raspberry Pi Zero W (ARMv6 / armhf)
Card        ≥ 4 GB microSD
Panel       Waveshare 2.13" Touch HAT V4 (SPI + GT1151, I²C 0x14)
Login       lxos / lxos   — change on first boot
```

## What 1.X Release 1 is

1.0 LeXis is the frozen base: it does not move, ever. 1.X Release 1 is built
**on top of** that base and is the version that actually runs. Anything you
measure, demo or photograph from this point is 1.X Release 1 — not `1.1`, and
not `beta1.1`. Those names do not exist in this project.

## In this release

- **Three modes** — EASY, NORMAL, EXPERT, selected from the SD card
  (`MODES.txt`) or from the panel menu. NORMAL is the default.
- **P-T-N-D health code** on the 2.13″ e-paper panel: Panel, Touch, Network,
  Desktop, each `0`–`3`.
- **`state.json`** as the single source of truth the two subsystems read
  (e-ink panel and desktop).
- **Card-as-control-surface** — `SESSION`, `MODES.txt`, `VNC`, `lxos-wifi.txt`
  on the FAT boot partition; no app needed to reconfigure the machine.
- **`lxos-read` and `lxos-yt`** — small purpose-built readers, because ARMv6
  has no NEON and a full browser engine is not an option.
- **`lxos-easy`** — the mouse-only, keyboard-free front end, EN/ES.
- **Self-healing config** — every file is safe to truncate; an unclean shutdown
  costs at most one setting.

## Measured

| | Conventional install | LXOS32 1.X Release 1 |
|---|---|---|
| Boot to usable | 90 s | 45 s |

−45 s · ~50% · ~2×. Method in `research/01_MEASUREMENT_RUNBOOK.docx`,
raw data in `data/03_Data_Collection_MASTER.xlsx`.

## Verification — read this honestly

Build-time verification ran 23 checks: **20 pass, 3 fail**.

The three failures are **not** fixed by this release. They are open defects,
tracked in [`docs/backlog-1.x.md`](../docs/backlog-1.x.md) and scheduled for
1.X Release 2. A patch existing elsewhere in the tree is not the same thing as
a bug being closed in this image.

Also true of this release: the e-ink panel is a status display, not a screen;
NetSurf is the browser; Firefox and Chromium are never default on ARMv6.

## Flash it

```bash
sha256sum -c LXOS32-PiZeroW-armhf-1.X-r1.img.xz.sha256
xz -dc LXOS32-PiZeroW-armhf-1.X-r1.img.xz \
  | sudo dd of=/dev/sdX bs=4M status=progress conv=fsync
```

Raspberry Pi Imager accepts the `.xz` directly. **Do not flash the card you are
running from.** No Wi-Fi credentials, SSH host keys or machine-id are baked in.

## Next

**1.X Release 2** — the fixes in the backlog, starting with the EASY-mode
privilege path (the mode buttons currently do nothing as the `lxos` user) and
the three competing mode files.
