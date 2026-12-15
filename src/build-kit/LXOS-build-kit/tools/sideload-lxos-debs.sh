#!/usr/bin/env bash
# sideload-lxos-debs.sh - run this on the ARCH laptop, not on the Pi.
#
# The Pi's black screen is missing software, not a broken display: there is no
# icon theme (GTK then cannot size a single widget, which is the
# "Drawing a gadget with negative dimensions" error) and no core X fonts
# (xterm dies on -misc-fixed-...).  Those packages are missing because the build
# installs with --no-install-recommends and xfonts-base is only a *Recommends*
# of xserver-common.
#
# This script does not need the Pi to have an internet connection. It downloads
# the .deb files here, checks them against the archive's own SHA256, and pushes
# them over the USB gadget link. Then you paste ONE line on the Pi.
#
# Source of the packages: the Raspbian trixie archive - the same one the image
# was built from. That matters: Debian's own armhf packages are ARMv7 and fault
# on the Zero W's ARMv6 core, while Raspbian's are rebuilt for v6 (verified:
# Tag_CPU_arch: v6). Everything below is either arch "all" (pure data) or a v6
# build from that archive.
set -euo pipefail

MIRROR=${MIRROR:-http://raspbian.raspberrypi.com/raspbian}
SUITE=${SUITE:-trixie}
DEST=${DEST:-$HOME/lxos-sideload}
PI_ADDR=${PI_ADDR:-169.254.32.1}
PI_USER=${PI_USER:-lxos}
HOST_ADDR=${HOST_ADDR:-169.254.32.15}
PUSH=1
[[ ${1:-} == --no-push ]] && PUSH=0

# installed on the Pi in this order: the font tooling first, because
# xfonts-base's postinst calls update-fonts-dir/mkfontdir from xfonts-utils.
PKGS="xfonts-utils xfonts-base hicolor-icon-theme lxde-icon-theme lxde-common lxmenu-data"
ARCHES="xfonts-utils=xfonts-utils xfonts-base=xfonts-base hicolor-icon-theme=hicolor-icon-theme lxde-icon-theme=lxde-icon-theme lxde-common=lxde-common lxmenu-data=lxmenu-data"

say() { printf '\n\033[1m== %s\033[0m\n' "$*"; }
ok()  { printf '   \033[32mok\033[0m   %s\n' "$*"; }
warn(){ printf '   \033[33m!!\033[0m   %s\n' "$*"; }

command -v curl >/dev/null || { echo "curl is missing"; exit 1; }
command -v xz   >/dev/null || { echo "xz is missing"; exit 1; }
mkdir -p "$DEST/debs"
cd "$DEST"

say "1/4 package index from $MIRROR ($SUITE)"
IDX=dists/$SUITE/main/binary-armhf/Packages.xz
if [[ -s Packages.xz ]] && find Packages.xz -mmin -180 | grep -q .; then
  ok "using the index downloaded a few minutes ago"
else
  curl -fsSL -o Packages.xz "$MIRROR/$IDX"
  ok "$(du -h Packages.xz | cut -f1)"
fi

say "2/4 resolving the six packages"
: > list.txt
for p in $PKGS; do
  # no early exit here: quitting awk kills xz with SIGPIPE and pipefail then
  # aborts the whole loop. Read the index to the end, print the first match.
  xz -dc Packages.xz | awk -v RS= -v want="$p" '
    $2 == want && !done {
      fn=""; sha="";
      for (i = 1; i <= NF; i++) { if ($i == "Filename:") fn = $(i+1); if ($i == "SHA256:") sha = $(i+1) }
      if (fn != "") { print fn " " sha; done = 1 }
    }' >> list.txt
done
# every requested package must have resolved, or we stop before touching the Pi
for p in $PKGS; do
  if ! grep -q -- "/${p}_" list.txt; then echo "   cannot find $p in $SUITE/main"; exit 1; fi
done
ok "$(wc -l < list.txt) files found"

say "3/4 downloading and verifying"
while read -r fn sha; do
  out=debs/$(basename "$fn")
  if [[ -s $out ]] && [[ "$(sha256sum "$out" | cut -d' ' -f1)" == "$sha" ]]; then
    ok "$(basename "$out") already here"
    continue
  fi
  curl -fsSL -o "$out" "$MIRROR/$fn"
  have=$(sha256sum "$out" | cut -d' ' -f1)
  if [[ "$have" != "$sha" ]]; then
    echo "   CHECKSUM MISMATCH on $(basename "$out")"; echo "   expected $sha"; echo "   got      $have"; exit 1
  fi
  ok "$(basename "$out")  $(du -h "$out" | cut -f1)"
done < list.txt
TOTAL=$(du -sh debs | cut -f1)
say "   total $TOTAL in $DEST/debs"

if [[ $PUSH == 0 ]]; then
  say "done (no push requested)"
  echo "   debs are in $DEST/debs"
  exit 0
fi

say "4/4 reaching the Pi over the USB cable"
if ip -o -4 addr show | grep -q "inet $HOST_ADDR"; then
  ok "this laptop already has $HOST_ADDR"
else
  # the gadget NIC is the USB one: it has a real 'device' symlink and is not lo
  IFACE=$(for i in /sys/class/net/*; do n=$(basename "$i"); [[ $n == lo ]] && continue; [[ -e $i/device ]] && echo "$n"; done | grep -E '^(en|usb)' | head -1)
  if [[ -z ${IFACE:-} ]]; then
    warn "no USB network interface found - plug the Pi in and power it on, then re-run"
    exit 1
  fi
  sudo ip addr add "$HOST_ADDR/16" dev "$IFACE" || true
  ok "added $HOST_ADDR/16 to $IFACE"
fi
if ping -c1 -W3 "$PI_ADDR" >/dev/null 2>&1; then
  ok "the Pi answers at $PI_ADDR"
else
  warn "no answer from $PI_ADDR - continuing anyway, scp will tell us"
fi

ssh-keygen -R "$PI_ADDR" >/dev/null 2>&1 || true
say "copying $TOTAL to the Pi (password: lxos)"
ssh -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null "$PI_USER@$PI_ADDR" 'mkdir -p /tmp/lxos-debs'
scp -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null debs/*.deb "$PI_USER@$PI_ADDR:/tmp/lxos-debs/"
ok "copied"

cat <<'EOT'

────────────────────────────────────────────────────────────────────────
Now paste this ONE line on the Pi. It installs in dependency order and
restarts the desktop:

sudo sh -c 'cd /tmp/lxos-debs && dpkg -i xfonts-utils_*.deb && dpkg -i *.deb; dpkg --configure -a; systemctl restart lightdm; sleep 2; { test -e /usr/share/icons/hicolor/index.theme && test -e /usr/share/fonts/X11/misc/fonts.dir; } && echo LXOS-SIDELOAD-OK || echo LXOS-SIDELOAD-PARTIAL'

LXOS-SIDELOAD-OK       -> both an icon theme and core fonts are in place.
                          The TV should paint a desktop within ~20 seconds.
LXOS-SIDELOAD-PARTIAL  -> one of the two is still missing; paste the output
                          of that command and I'll take it from there.

TURN THE PI OFF PROPERLY (sudo poweroff) before you pull the card.
────────────────────────────────────────────────────────────────────────
EOT
