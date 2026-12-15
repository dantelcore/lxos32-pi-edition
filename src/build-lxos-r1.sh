#!/usr/bin/env bash
#
# build-lxos-r1.sh - build LXOS 1.X Release 1 from the 1.0 base image.
#
#   1.0  = LXOS32-PiZeroW-armhf-2026.11-beta1.0.img.xz   (frozen, never edited)
#   1.X Release 1 = 1.0 + patches 35..54 + the extra packages + the wallpaper,
#                   icons and logo from lxos-extras
#
# The base image is never modified. It is copied, the copy is patched, the copy
# is compressed. If anything fails the copy is thrown away and 1.0 is untouched.
#
# Layout it expects (all three in one folder):
#
#   LXOS32-PiZeroW-armhf-2026.11-beta1.0.img.xz   the frozen 1.0 base
#   LXOS-build-kit/                                from Drive
#   lxos-extras/                                   run lxos-extras-unpack.sh to get it
#   build-lxos-r1.sh                               this file
#
# Run on the Arch laptop, as root, from that folder:
#
#   sudo ./build-lxos-r1.sh LXOS32-PiZeroW-armhf-2026.11-beta1.0.img.xz
#
# Options:
#   --dry-run     mount and check, apply nothing, change nothing
#   --keep        keep the .img (uncompressed) next to the .img.xz when done
#   --no-extras   skip lxos-extras (wallpaper, icons, logo, verifier)
#   --jobs N      xz threads (default: number of cores)
#
set -euo pipefail

BASE_SHA256=689df310243295e413a4808a5cd74c251058d4058cb2e54b9b2df3b50c65ea1c
BASE_SIZE=1174966696
OUT_NAME=LXOS32-PiZeroW-armhf-1.X-r1.img.xz

HERE=$(cd "$(dirname "$0")" && pwd)
WORK=$(mktemp -d /tmp/lxos-build.XXXXXX)
ROOT=$WORK/root
DRY=0
KEEP=0
EXTRAS=1
JOBS=$(nproc 2>/dev/null || echo 2)

say()  { printf '\n\033[1m%s\033[0m\n' "$*"; }
ok()   { printf '  \033[32mok\033[0m   %s\n' "$*"; }
warn() { printf '  \033[33mwarn\033[0m %s\n' "$*"; }
die()  { printf '\n  \033[31mFAIL\033[0m %s\n\n' "$*" >&2; exit 1; }

cleanup() {
  set +e
  for d in dev/pts dev proc sys; do mountpoint -q "$ROOT/$d" 2>/dev/null && umount -R "$ROOT/$d"; done
  mountpoint -q "$ROOT" 2>/dev/null && umount -R "$ROOT"
  [ -n "${LOOP:-}" ] && losetup -d "$LOOP" 2>/dev/null
  # never leave a half-patched image behind - only the finished .img survives
  [ "$KEEP" = 1 ] || rm -f "$WORK"/*.img
}
trap cleanup EXIT

# ---------------------------------------------------------------- arguments
IMG=""
for a in "$@"; do
  case $a in
    --dry-run)  DRY=1 ;;
    --keep)     KEEP=1 ;;
    --no-extras) EXTRAS=0 ;;
    --jobs)     shift; JOBS=$a ;;
    --jobs=*)   JOBS=${a#*=} ;;
    -h|--help)  sed -n '3,30p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
    -*)         die "unknown option: $a" ;;
    *)          IMG=$a ;;
  esac
done

[ "$(id -u)" = 0 ] || die "run with sudo - mounting and chroot need root"
[ -n "$IMG" ] || die "give the base image, e.g. ./build-lxos-r1.sh LXOS32-PiZeroW-armhf-2026.11-beta1.0.img.xz"
[ -f "$IMG" ] || die "no such file: $IMG"

KIT=$HERE/LXOS-build-kit
[ -d "$KIT/patches" ] || die "no LXOS-build-kit/patches next to this script"
EXTRAS_DIR=$HERE/lxos-extras

# ------------------------------------------------------------ 1. the base
say "1. the base image"
got=$(sha256sum "$IMG" | awk '{print $1}')
if [ "$got" != "$BASE_SHA256" ]; then
  die "$IMG
     sha256 is $got
     want     $BASE_SHA256
     This is NOT the frozen 1.0. Do not build on it."
fi
ok "sha256 matches the frozen 1.0"

size=$(stat -c %s "$IMG")
[ "$size" = "$BASE_SIZE" ] && ok "size $size B" || warn "size is $size B, expected $BASE_SIZE B"

# ----------------------------------------------------------- 2. kit checks
say "2. the kit"
( cd "$KIT" && sha256sum -c SHA256SUMS >/dev/null 2>&1 ) || die "SHA256SUMS in the kit do not verify"
ok "SHA256SUMS verifies inside the kit"

n=0
for p in "$KIT"/patches/patch-*.py; do
  n=$((n + 1))
  python3 -c "import py_compile,sys; py_compile.compile('$p', doraise=True)" 2>/dev/null \
    || die "$(basename "$p") does not compile"
done
ok "$n patches, all compile"

if [ "$EXTRAS" = 1 ]; then
  [ -f "$EXTRAS_DIR/install-extras.sh" ] || die "lxos-extras/ is not unpacked next to this script"
  ok "extras present (wallpaper, 60 icons, logo, verifier)"
fi

# ------------------------------------------------------- 3. unpack + mount
say "3. unpack a working copy (the base stays untouched)"
xz -t "$IMG" 2>/dev/null || die "$IMG is not a valid .xz archive"
cp --reflink=auto "$IMG" "$WORK/base.img.xz" 2>/dev/null || cp "$IMG" "$WORK/base.img.xz"
xz -dc "$WORK/base.img.xz" > "$WORK/base.img"
rm -f "$WORK/base.img.xz"
ok "unpacked: $(du -h "$WORK/base.img" | cut -f1)"

LOOP=$(losetup --find --show --partscan "$WORK/base.img")
ok "loop device $LOOP"
sleep 1

ROOTPART=""
for part in "${LOOP}p1" "${LOOP}p2" "$LOOP"p*; do
  [ -e "$part" ] || continue
  if blkid "$part" 2>/dev/null | grep -qiE 'TYPE="(ext4|ext3)"'; then ROOTPART=$part; break; fi
done
[ -n "$ROOTPART" ] || die "no ext4 root partition found on $LOOP - is this a Raspberry Pi image?"
ok "root partition $ROOTPART"

mkdir -p "$ROOT"
mount "$ROOTPART" "$ROOT"
[ -f "$ROOT/etc/os-release" ] || die "$ROOTPART does not look like a root filesystem"
ok "mounted at $ROOT"

BOOT=""
for cand in "$ROOT/boot/firmware" "$ROOT/boot"; do
  [ -f "$cand/config.txt" ] && { BOOT=$cand; break; }
done
[ -n "$BOOT" ] || die "no config.txt - cannot find the boot partition"
ok "boot partition at ${BOOT#"$ROOT"}"
[ "$BOOT" = "$ROOT/boot" ] && warn "boot is NOT a separate FAT partition on this image"

if [ "$DRY" = 1 ]; then
  say "dry run - stopping before any change"
  ok "the image mounts, the kit verifies, the patches compile"
  exit 0
fi

# ------------------------------------------------- 4. the hand edits (7.1/7.2)
say "4. the two edits that only ever existed on the card"

# 7.1 USB gadget. The stock dtoverlay=dwc2 sits under a [cm5] filter, so a
# grep finds it and the Pi never loads it. Parse the sections instead.
if python3 - "$BOOT/config.txt" <<'PY'
import re, sys
p = sys.argv[1]
lines = open(p).read().splitlines()
sec, active, found = "[all]", True, False
for ln in lines:
    t = ln.strip()
    m = re.match(r'^\[([^\]]+)\]$', t)
    if m:
        sec = m.group(1).lower()
        active = sec in ("all", "pi0", "pi0w", "pi_zero", "pi_zero_w", "")
        continue
    if t == "dtoverlay=dwc2" and active:
        found = True
sys.exit(0 if found else 1)
PY
then
  ok "dwc2 overlay already applies outside every board filter"
else
  printf '\n# LXOS 1.X r1 - USB gadget (patch 33 / card edit 7.1)\n[all]\ndtoverlay=dwc2\n' >> "$BOOT/config.txt"
  ok "appended [all] dtoverlay=dwc2 (bare, no dr_mode)"
fi

CMDLINE=""
for cand in "$BOOT/cmdline.txt" "$BOOT/../cmdline.txt"; do
  [ -f "$cand" ] && { CMDLINE=$cand; break; }
done
[ -n "$CMDLINE" ] || die "no cmdline.txt"
if grep -q 'modules-load=.*g_ether' "$CMDLINE"; then
  ok "cmdline.txt already loads dwc2,g_ether"
else
  sed -i '1s/$/ modules-load=dwc2,g_ether/' "$CMDLINE"
  ok "cmdline.txt: modules-load=dwc2,g_ether"
fi

# 7.2 the panel daemon calls a function that is not there
EINK=$ROOT/usr/local/bin/lxos-eink
if [ -f "$EINK" ]; then
  if grep -q 'draw_ui || true' "$EINK"; then
    sed -i 's/draw_ui || true/draw_via_module menu || true/' "$EINK"
    python3 -c "compile(open('$EINK').read(),'lxos-eink','exec')" || die "lxos-eink will not parse after the edit"
    ok "lxos-eink: draw_ui -> draw_via_module menu"
  else
    ok "lxos-eink does not call the missing draw_ui"
  fi
else
  warn "no /usr/local/bin/lxos-eink in this image - skipping card edit 7.2"
fi

# -------------------------------------------------------------- 5. patches
say "5. patches 35..54, in order, inside the chroot"

for d in dev dev/pts proc sys; do mount --bind /$d "$ROOT/$d" 2>/dev/null || mount -t proc proc "$ROOT/proc" 2>/dev/null || true; done
cp /etc/resolv.conf "$ROOT/etc/resolv.conf" 2>/dev/null || true

run_in_image() {
  chroot "$ROOT" /usr/bin/env -i PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin \
    HOME=/root LANG=C "$@"
}

# bring the kit inside the image so its paths are the image's paths
rm -rf "$ROOT/tmp/lxos-kit"
cp -a "$KIT/patches" "$ROOT/tmp/lxos-kit"
rm -rf "$ROOT/tmp/lxos-kit/__pycache__"

APPLIED=()
for p in $(ls "$ROOT"/tmp/lxos-kit/patch-*.py | sort -V); do
  name=$(basename "$p" .py)
  num=${name#patch-}; num=${num%%-*}

  # 49 reads this Pi's serial number - it cannot go into an image.
  if [ "$num" = 49 ]; then
    warn "skip $name - card only (per-Pi serial), needs a first-boot script"
    continue
  fi

  printf '  %-28s ' "$name"
  if out=$(run_in_image python3 "/tmp/lxos-kit/$(basename "$p")" / 2>&1); then
    if printf '%s' "$out" | grep -qi 'ABORT'; then
      printf '\033[31mABORT\033[0m\n'; printf '%s\n' "$out" | sed 's/^/      /'
      die "$name refused to apply. Nothing after it has run."
    fi
    printf '\033[32mapplied\033[0m\n'
    APPLIED+=("$name")
  else
    printf '\033[31mFAILED\033[0m\n'; printf '%s\n' "$out" | tail -20 | sed 's/^/      /'
    die "$name failed. The image is not built."
  fi
done
ok "${#APPLIED[@]} patches applied, patch 49 skipped on purpose"

# ------------------------------------------------------------- 6. packages
say "6. packages (ARMv6-safe set)"
PKGS="netsurf-gtk claws-mail mpv yt-dlp openbox rxvt-unicode hsetroot tint2
cairo-dock-core cairo-dock-animated-icons-plug-in xcompmgr libgles2 x11vnc"
if run_in_image sh -c 'command -v apt-get >/dev/null'; then
  if run_in_image sh -c "DEBIAN_FRONTEND=noninteractive apt-get update -qq" 2>&1 | tail -3; then
    # shellcheck disable=SC2086
    if run_in_image sh -c "DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends $PKGS" >"$WORK/apt.log" 2>&1; then
      ok "installed"
    else
      tail -25 "$WORK/apt.log" | sed 's/^/      /'
      die "apt failed - see above. A quiet apt failure is how an image ends up with no browser."
    fi
  else
    die "apt update failed inside the image - check the network in the chroot"
  fi
else
  warn "no apt in this image - install the packages by hand before flashing"
fi

# prove it, do not assume it (CLAUDE.md 5: apt inside a chroot fails silently)
say "6b. proof the packages are really there"
MISSING=""
for p in netsurf-gtk claws-mail mpv yt-dlp x11vnc; do
  if run_in_image dpkg-query -W -f='${Status}' "$p" 2>/dev/null | grep -q 'install ok installed'; then
    printf '  \033[32mok\033[0m   %s\n' "$p"
  else
    printf '  \033[31mMISSING\033[0m %s\n' "$p"; MISSING="$MISSING $p"
  fi
done
[ -z "$MISSING" ] || die "packages missing:$MISSING"

# --------------------------------------------------------------- 7. extras
if [ "$EXTRAS" = 1 ]; then
  say "7. extras - wallpaper, icons, logo, version stamp, verifier"
  rm -rf "$ROOT/tmp/lxos-extras"
  cp -a "$EXTRAS_DIR" "$ROOT/tmp/lxos-extras"
  chmod +x "$ROOT/tmp/lxos-extras/install-extras.sh"
  if run_in_image sh -c 'cd /tmp/lxos-extras && ./install-extras.sh' >"$WORK/extras.log" 2>&1; then
    tail -4 "$WORK/extras.log" | sed 's/^/      /'
    ok "extras installed"
  else
    tail -20 "$WORK/extras.log" | sed 's/^/      /'
    die "install-extras.sh failed inside the image"
  fi
  run_in_image cat /etc/lxos/VERSION 2>/dev/null | sed 's/^/      /'
fi

# ------------------------------------------------ 8. release hygiene checks
say "8. what must NOT be in the image"

n=$(ls -A "$ROOT/etc/NetworkManager/system-connections" 2>/dev/null | wc -l)
[ "$n" = 0 ] && ok "no Wi-Fi credentials" || {
  ls -A "$ROOT/etc/NetworkManager/system-connections" | sed 's/^/      /'
  die "$n saved network(s) in the image - every card would auto-join them"
}

if [ -s "$ROOT/etc/machine-id" ]; then
  : > "$ROOT/etc/machine-id"; ok "machine-id emptied (first boot makes it)"
else ok "machine-id already empty"; fi

for f in "$ROOT"/etc/ssh/ssh_host_*; do [ -e "$f" ] && rm -f "$f"; done
ok "no SSH host keys"

grep -qi 'ichigo\|pwnagotchi' "$ROOT"/etc/NetworkManager/system-connections/* 2>/dev/null \
  && die "a saved network mentions ichigo/Pwnagotchi" || ok "no ichigo / Pwnagotchi anywhere"

MODE_FILE=$BOOT/MODE
[ -f "$MODE_FILE" ] || printf 'easy\n' > "$MODE_FILE"
ok "boot mode file: $(cat "$MODE_FILE")"

# ---------------------------------------------------------------- 9. finish
say "9. close the image"
rm -rf "$ROOT/tmp/lxos-kit" "$ROOT/tmp/lxos-extras"
for d in dev/pts dev proc sys; do mountpoint -q "$ROOT/$d" && umount "$ROOT/$d"; done
sync
umount "$ROOT"
losetup -d "$LOOP"; LOOP=""

say "10. compress"
OUT=$HERE/$OUT_NAME
xz -T"$JOBS" -6 -c "$WORK/base.img" > "$OUT"
chmod 0644 "$OUT"

printf '\n'
ls -l "$OUT"
sha256sum "$OUT" | tee "$OUT.sha256"
printf '\n  done. the base image was never modified.\n'
printf '  flash it:  xzcat %s | sudo dd of=/dev/sdX bs=4M status=progress conv=fsync\n\n' "$(basename "$OUT")"
