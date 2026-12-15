# LXOS32 build kit: instructions for the image-building agent

**Goal:** build an SD-card image for LXOS32 on the **Raspberry Pi Zero W** (armhf, ARMv6, no NEON) that matches the owner's working card as of **8 December 2026**.

Read `docs/CLAUDE.md` first. Its hard rules apply to you too.

## What is in this kit

| Folder | What |
|---|---|
| `patches/` | patches **35–54** and every file they expect **next to them**. Keep the folder flat. |
| `patches/LXOS-PATCHES-35-54.md` | what each patch does, and why |
| `extras/` | older LXOS archives: `lxos32-hotfix-v3`, `lxos-extras-1.x`, `lxos-panel-audition` |
| `tools/` | laptop-side helpers: `lxos-vnc-connect`, `sideload-lxos-debs.sh`. `lxos-persistence` is for **LXOS64**, not this image. |
| `docs/` | `CLAUDE.md` (project rules and history), `LXOS-ABOUT.md`, `LXOS32-0.8-RELEASE.md` |
| `SHA256SUMS` | a checksum for every file in the kit |

## Base image (not in the kit; the owner has it)

`LXOS32-PiZeroW-armhf-2026.11-beta1.0.img.xz`

- size: 1,174,966,696 B
- sha256: `689df310243295e413a4808a5cd74c251058d4058cb2e54b9b2df3b50c65ea1c`

**Verify the checksum before you start.**

## What the base image lacks, besides patches 35–54

Patches **04–34** and the original build scripts (`build-pi32.sh`, `bootstrap.sh`, `verify-lxos32.sh`) are **not** in this kit. They were lost with an old workspace. Patches up to 32 are already inside the beta1.0 image.

**Still missing on top of beta1.0, so do these yourself:**

1. **USB gadget (patch 33 / card edit 7.1). Critical: without it the Pi has no USB network.**
   - In `config.txt` on the boot partition, the stock `dtoverlay=dwc2` sits under `[cm5]`, so it never applies on a Zero W.
   - Append at the end:
     ```
     [all]
     dtoverlay=dwc2
     ```
   - **Use it bare, with no `dr_mode`.** `dr_mode=host` kills the gadget.
   - `cmdline.txt` must contain `modules-load=dwc2,g_ether`.
   - **Check it by behaviour:** parse the sections and prove the line is outside every board filter. A `grep` for the string isn't a check (see `docs/CLAUDE.md` §11).
2. **Panel daemon (card edit 7.2).**
   - In `/usr/local/bin/lxos-eink`, change the one remaining call `draw_ui || true` to `draw_via_module menu || true`.
   - `extras/lxos32-hotfix-v3.tar.gz` holds a fixed `lxos-eink`. Compare before you use it.
3. **Already covered by patches in this kit:**
   - Persistent journal (card edit 7.3): patch **37**.
   - EASY tile icons (patch 34): patch **36**.
4. **Optional:** `lxos-usbdiag.service` (card edit 7.4) writes `USB-DIAG.txt` to the boot partition. It isn't in the kit, so skip it or write your own.

## Packages to install (ARMv6 / Raspbian armhf repos)

```
netsurf-gtk claws-mail mpv yt-dlp openbox rxvt-unicode hsetroot tint2
cairo-dock-core cairo-dock-animated-icons-plug-in xcompmgr libgles2 x11vnc
```

- **Do not install the `cairo-dock` meta-package.** It pulls in 161 packages.
- **Then prove they're there:** `dpkg-query -W <each>`. A failed apt inside a chroot can leave an image with no browser and no error (`docs/CLAUDE.md` §5).
- **Firefox and Chromium crash at once on ARMv6** ("Illegal instruction"). Never make either of them a default.

## Applying the patches

Mount the image's root filesystem (say `/mnt/lxos`), then run, one line each, **from outside the image**:

```
sudo python3 patches/patch-NN-name.py /mnt/lxos --dry-run
sudo python3 patches/patch-NN-name.py /mnt/lxos
```

- **Order:** 35 → 54, by number.
- **Each patch prints its checks.** Stop on any `ABORT`. It means nothing was changed, and the message says why.
- **Pass the folder, not `/`.** With `/` as the target, the patches also restart services and run live tests on the running system, which is wrong inside a chroot.
- **Skip patch 49 for an image.** It only accepts `/`, because it makes the USB network addresses from the **serial number of the Pi it runs on**. An image would need a first-boot script that does the same on each Pi.
- **Patch 48 partly needs a running system.** It uses `update-alternatives` and the services, so check what it reports in folder mode.
- **Running a patch twice is safe.** `--undo` restores its backups.

## Rules that must hold in the finished image

- **No Wi-Fi credentials:** nothing in `/etc/NetworkManager/system-connections`. Only the mechanism ships (the patch 53 window, and `lxos-wifi.txt` on the boot partition).
- **Never auto-join `ichigo` or `Pwnagotchi`.**
- **No SSH host keys and no machine-id baked in.** Let first boot make them.
- **Boot mode:** the mode file on the boot partition is `MODE`, holding `easy`, `normal` or `expert`. Use `easy` for elderly users.
- **Name the artifact by `ls -l`, then record its sha256.**

## Known gaps (from the working card)

- **The fallback tint2 dock** lacks the EASY / EXPERT / Wi-Fi buttons.
- **The mode-switch card** takes 3–6 s to appear.
- **The panel's IP line** may show the automatic backup address `169.254.32.1` instead of `10.0.0.2`.
