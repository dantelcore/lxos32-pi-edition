# LXOS32 patches 35–54

Fixes and features for **LXOS32 on the Raspberry Pi Zero W**, made on 5–8 December 2026.
All 20 are installed on the working card, and each one was checked there.

Every patch works the same way:

- **Preflight:** it checks that each thing it edits is found exactly once, and stops with `ABORT … Nothing was changed.` if not.
- **Backups:** each edited file gets a `.bak-pNN` copy next to it. New files carry a `patch-NN` mark.
- **Behaviour check:** the result is tested before anything real changes. Scripts must parse and programs must compile, and live tests run on the card.
- **Re-running is safe:** a second run reports `already patched`.
- **`--dry-run`** checks everything and changes nothing.
- **`--undo`** puts the files back. Each patch was tested on a copy first: apply, run again, undo, and compare byte for byte.

## How to run

Copy the whole folder to the Pi, keeping the support files next to the patches. Then run, one line each:

```
sudo python3 patch-NN-name.py / --dry-run
sudo python3 patch-NN-name.py /
```

- **Order:** run them in number order. To undo, go in reverse order.
- **The target:** `/` is the running card. Most patches also accept a payload folder (a build tree) instead.
- **Card-only patches:** **49** (`/` only) and **48** (partly) use things that exist only on the running Pi. Patch 49 uses this Pi's serial number. Patch 48 uses `update-alternatives` and the services.

## At a glance

| # | Name | What it does | Needs next to it |
|---|---|---|---|
| 35 | easy-modes | EASY fills the screen; the mode buttons work | – |
| 36 | easy-tiles | Every EASY tile opens a program this CPU can run | – |
| 37 | system-fixes | Seven bugs from the working card: apt RAM, logs, second bar, … | – |
| 38 | wallpaper | LXOS wallpaper on the NORMAL desktop | `lxos-wallpaper.png`, `lxos-wallpaper-1920x1080.png` |
| 39 | no-startup-terminal | NORMAL starts clean: no terminal or keyboard popping up | – |
| 40 | panel-colour | Top bar readable: dark bar, light text | – |
| 41 | panel-icons | Real icons in the top bar | `lx-menu.png`, `lxos-mark-512.png` |
| 42 | mode-loop | A mode tap on the e-ink panel no longer freezes the Pi | – |
| 43 | expert-mode | EXPERT mode: the EASY bar plus a see-through command prompt | `lxos-wallpaper-dim.png` |
| 44 | browser | Every browser and mail path leads to NetSurf / Claws Mail | – |
| 45 | eink-taps | E-ink mode buttons are easier to hit; no ghost taps | – |
| 46 | dock | A dock at the bottom of NORMAL (tint2) | – |
| 47 | cairo-dock | The dock magnifies and bounces (cairo-dock); tint2 is the fallback | `lxos-cairo-dock/` |
| 48 | performance | Idle CPU 85 → 98 % free; boot 3 m 22 s → 2 m 24 s | – |
| 49 | usb-mac | The USB network keeps the same address every boot | – (card only) |
| 50 | mode-switch | Mode switches keep VNC connected, with an animation | `lxos-session-x.p50`, `lxos-switch-anim` |
| 51 | eink-busy | Fixes the e-ink "static" (mosaic) that patch 48 caused | – |
| 52 | switch-fixes | Mode-switch fixes, plus EASY / EXPERT buttons in NORMAL | `lxos-mode-icons/` |
| 53 | wifi-gui | A Wi-Fi window with an on-screen keyboard | `lxos-wifi-gui`, `lxos-wifi-helper`, `lxos-wifi-icons/` |
| 54 | power-menu | A power button in the NORMAL top bar | `lxos-power`, `lxos-power-icons/` |

The `*-icon(s).py` and `lxos-cairo-dock-mkcd.py` scripts made the icons and the dock theme. They're included for the record; the patches use the files they made.

---

## Details

### 35 — easy-modes
- **Mode buttons did nothing.** `lxos-set-mode` needs root, and EASY ran it as the normal user with every error hidden. There's now a sudoers rule just for it (`sudo -n`), and a failure is shown on screen.
- **EASY didn't close after a switch.** Now it does.
- **The tiles sat in a small box** (758×288 on a 1024×768 screen). EASY now really fills the screen.
- **The panel and the screen agree on the mode:** the e-ink EASY / NORMAL / EXPERT taps also switch the screen, and the mode file on the boot partition takes priority.

### 36 — easy-tiles
- **All four tiles opened Firefox or Thunderbird,** which crash at once on this CPU ("Illegal instruction": ARMv6 has no NEON). Now:
  - **INTERNET:** NetSurf
  - **MAIL:** Claws Mail
  - **NEWS:** NetSurf on elnuevodia.com
  - **YOUTUBE:** `lxos-yt`, or else the videos in `~/Videos`
- **NEWS and YOUTUBE had no icons.** Fixed.
- **Apps opened from a tile had no window frame,** so they couldn't be closed. EASY now runs a plain window manager, and apps open maximized with a close button.

### 37 — system-fixes
Seven bugs, each seen on the card:
1. **apt filled the RAM disk.** Its cache now lives on the card.
2. **A wrong module name** caused an error on every boot.
3. **Logs never survived a reboot.** Another config file overrode the setting; it's fixed now.
4. **The desktop couldn't write its own log.** Fixed.
5. **A false "desktop did not start" message.** It now waits up to 90 s, and recognises EASY.
6. **Wi-Fi scanning used random addresses,** which makes this Pi's Wi-Fi chip miss networks. Turned off for scanning only; the privacy setting per connection stays.
7. **Two top bars.** The stray bottom bar is gone.

### 38 — wallpaper
- **Puts the LXOS wallpaper on the NORMAL desktop.** It's cropped so the logo stays in view.

### 39 — no-startup-terminal
- **NORMAL no longer opens a terminal and an on-screen keyboard at every login.** The programs stay installed.

### 40 — panel-colour
- **The top bar was light text on a light bar.** It's now a solid dark bar with light text.

### 41 — panel-icons
- **The menu button and the browser launcher showed blank squares.** They now point at the LXOS icons by full path.

### 42 — mode-loop
- **A NORMAL or EXPERT tap on the e-ink panel froze the Pi for 15 minutes.** Two scripts kept calling each other in an endless loop. Each one now passes a "this is already the sync" flag and doesn't call back.

### 43 — expert-mode
- **EXPERT mode now exists.** It's the EASY top bar with a full-screen command prompt over a dimmed wallpaper, which looks see-through without needing a compositor.
- **If the prompt is closed,** it comes back after 1.5 s.

### 44 — browser
- **Firefox and Thunderbird can't run on this CPU,** but they were still the defaults everywhere.
- **Now every path leads to NetSurf or Claws Mail:** links, menus, the store and `x-www-browser`.
- **Nothing is uninstalled.**

### 45 — eink-taps
- **Mode buttons on the panel are easier to hit:** the tap area is a little bigger and reaches the bottom edge.
- **Tapping the mode that's already on does nothing.**
- **A "ghost" repeat of the last tap is ignored** (the same point again within 20 s).

### 46 — dock
- **A rounded, see-through dock at the bottom of NORMAL** (tint2) with six apps:
  - Internet
  - Mail
  - Videos
  - News
  - Files
  - Terminal

### 47 — cairo-dock
- **Swaps in cairo-dock:** icons grow under the pointer, and a launcher bounces until its app opens.
- **It needs a small compositor (`xcompmgr`)** to draw its see-through background.
- **If either one fails,** the tint2 dock from 46 starts instead.
- **Packages it needs:** `cairo-dock-core`, `cairo-dock-animated-icons-plug-in`, `xcompmgr`.

### 48 — performance
From a measured audit:
- **E-ink idle CPU:** 15 % → 0.5 %, by changing its pin driver.
- **cloud-init:** turned off. It cost about 66 s on every boot.
- **The console font** was rebuilt on every boot after a mode change (77 s). Now it's only rebuilt when the font really changes.
- **ModemManager:** off. There's no modem.
- ⚠ **This driver change broke the e-ink busy pin.** Patch **51** fixes that.

### 49 — usb-mac *(card only)*
- **The USB gadget picked random network addresses on every boot,** so the laptop couldn't recognise the Pi.
- **It now has fixed addresses made from this Pi's serial number:**
  - Pi side: `02:4c:58:…`
  - laptop side: `06:4c:58:…` (`4c:58` = "LX")
- **They're added to `cmdline.txt`.**
- **The laptop's `lxos-usb` profile now matches the address,** so it works on any USB port.
- **A reflash loses this.**

### 50 — mode-switch
- **Switching modes used to restart the whole display,** which dropped VNC. On 5 Dec, it froze the Pi.
- **Now the display stays up and only the mode inside it is swapped:**
  - `lxos-session-x` is now a small supervisor that runs the mode as a child.
  - Every process of a mode carries a tag. A switch closes everything with the old tag and starts the new mode.
- **A full-screen "Switching to NORMAL" card with a spinning ring** shows until the new mode is up.
- **If VNC does drop,** it restarts itself after 5 s.
- **The log is written to the card every 30 s** instead of every 5 minutes.

### 51 — eink-busy
- **Fixes the black-and-white static on the e-ink panel.**
- **The cause:** with patch 48's pin driver, the panel's busy pin couldn't be set up. It was silently replaced by a dummy that always said "not busy", so each picture was sent while the panel was still redrawing.
- **The fix:** fall back to plain pin reading before giving up. CPU use stays low.

### 52 — switch-fixes
- **A double press no longer loads a mode twice.**
- **Programs from the old mode are always closed,** including ones that start late, like the dock.
- **The e-ink panel follows a mode switch made from the desktop** at once.
- **The panel's Wi-Fi line** no longer shows a shell error.
- **New EASY mode and EXPERT mode buttons in NORMAL** (dock and menu) switch modes without the panel.

### 53 — wifi-gui
- **A Wi-Fi window you can use with the mouse only:**
  - "Turn Wi-Fi on"
  - networks as big rows, strongest first
  - a password page with its own on-screen keyboard
  - plain answers ("Connected to …", "Wrong password …")
  - "Forget" for saved networks
- **The root-only work is done by `lxos-wifi-helper`,** which the window runs through a narrow sudoers rule.
- **The password never appears on a command line,** and a wrong password leaves nothing saved.
- **"Turn Wi-Fi on" sets the Wi-Fi country to PR,** because Raspberry Pi OS keeps the radio off until a country is set.
- **Where to find it:** NORMAL dock and menu, and a WI-FI button in the EASY / EXPERT top bar.
- **No Wi-Fi details ship in the image.**
- **Tested on the Pi (8 Dec):** joining a real network worked.

### 54 — power-menu
- **A red power button at the right end of the NORMAL top bar** opens Turn off / Restart / Cancel with big buttons.
- **It uses the same commands as EASY's buttons.**
- **It's also in the menu, under System.**
- **Tested on the Pi (8 Dec):** Turn off shut the Pi down cleanly.

---

## Known gaps
- **The fallback tint2 dock** (only used if cairo-dock fails) doesn't have the EASY / EXPERT / Wi-Fi buttons.
- **The "Switching to …" card takes 3–6 s to appear.** That's Python starting up on this CPU.
- **None of 35–54 is in an image yet.** A reflash of the card loses them; they need adding to `bootstrap.sh` for the next build.
