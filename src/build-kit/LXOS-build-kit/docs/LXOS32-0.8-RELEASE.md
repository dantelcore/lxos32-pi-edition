# LXOS32 0.8 — SiLeX  (rebuilt, good)

Raspberry Pi Zero W · armhf · 2026.11 · RPi OS Lite trixie + LXOS layer

**Download:** https://drive.google.com/file/d/16PVHzkzmEbRJ6D4JQd4YqbSFmVzpvtTA/view
**Size:** 1 248 458 780 bytes (1.16 GiB compressed, 5.1 GiB raw)

```
sha256  41845f5e340b5ec089ab77c920562e462cffa5a3c8d0b1add7945f3a78c7c71b
md5     f08d99aa6d5692a2f8975aa4f11b6ee7   (matches Drive's own copy)
```

The previous upload is in the Drive trash. It had the icon/font fix but not the
three faults below, so it would still have booted to a black screen. Use this one.

## Flash

```
xz -dc LXOS32-PiZeroW-armhf-2026.11-beta0.8.img.xz | sudo dd of=/dev/sda bs=4M status=progress conv=fsync
```

Check the device with `lsblk` first. Or put the `.img.xz` straight on a FAT32
card and use Raspberry Pi Imager.

## Four faults, all found on real hardware

| # | Fault | Effect |
|---|---|---|
| 1 | `--no-install-recommends` never pulled `xfonts-base`; no icon theme | GTK could not size a single widget: `scale >= 1` assertion, `negative dimensions`, no fonts for xterm |
| 2 | `autologin-session=LXOS` — the session key is `lxos` (from `lxos.desktop`) | LightDM could not honour autologin in **any** build ever shipped. Fell back to the black greeter |
| 3 | every `/etc/xdg/autostart/lxos-*.desktop` said `OnlyShowIn=LXDE;` | openbox-xdg-autostart skipped them all; the terminal and on-screen keyboard never ran |
| 4 | nothing launched `lxpanel`, `pcmanfm` or `tint2`; `tint2` was not even installed | openbox paints nothing itself — so a perfectly healthy window manager showed a black screen |

Faults 2, 3 and 4 were stacked: fixing one revealed the next. Any one of them
alone produced the same black screen, which is why this took so long to corner.

## Confirmed inside this image (mounted and inspected, not assumed)

- `autologin-session=lxos`, `user-session=lxos`
- `/etc/xdg/autostart/`: `lxos-panel`, `lxos-wallpaper`, `lxos-dock`, `lxos-terminal`,
  `lxos-pointer`, `lxos-keyboard` — none carry `OnlyShowIn` (the two that do belong to XFCE)
- `tint2` — `install ok installed`
- `hicolor-icon-theme`, `lxde-icon-theme`, `lxde-common`, `xfonts-base` — installed,
  with `index.theme` and `fonts/X11/misc/fonts.dir` on disk
- 194 payload files, `default.target → graphical.target`

`verify-lxos32.sh` against the finished image: **337 passed, 0 warnings, 0 failed.**

## Also new

- **`fastfetch` and `neofetch`**, bundled offline in `/usr/local/lib/lxos-extras/`,
  installed on first boot by `lxos-extras.service` (oneshot, `RemainAfterExit`, no-op
  on later boots). Bundled rather than apt-installed because Debian trixie's
  `fastfetch` is ARMv7 (`Tag_CPU_arch: v7`) and would die with an illegal instruction
  on a Zero W, and `neofetch` is not in trixie at all. Raspbian's v6/VFPv2 builds ship.
  `libyyjson0` rides along — `fastfetch` links it even though its `Depends:` says libc6.
- EXPERT console opens with `fastfetch` before `tmux`.

## Still honest

**Not booted by me.** Verified by inspection only — the packages are installed and the
config lines are right, but "correct on disk" and "paints a desktop on your TV" are
different claims. First boot is the test.

Mouse-only design unchanged: it boots straight to the desktop with no prompt, the
on-screen keyboard stays available, and nothing requires typing. A real keyboard is a
convenience, not a requirement.

Known cosmetic leftovers: `nopasswdlogin` lists `lxos` twice (harmless, from a
non-idempotent sed); hostname is `lxos32-pi` rather than `LexiPi`.
