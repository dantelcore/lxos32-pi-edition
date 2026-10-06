# x86 console build — the sources behind the browser demo

Everything that runs inside the emulated machine on
[dantelcore.github.io/…/demo/emulator/](https://dantelcore.github.io/lxos32-pi-edition/demo/emulator/).
Two programs and one inittab, injected into a small ext2 ramdisk that a stock
Linux 2.6.34 kernel boots under v86.

This is **not** the Raspberry Pi image. It is the console layer rebuilt for x86 so
that something of LXOS can actually run in a browser.

| File | What it is |
|---|---|
| `lxos-console` | The console layer: EASY / NORMAL / EXPERT menus, the P-T-N-D code, health report. POSIX `sh`, runs as `/dev/console`. |
| `lxos-panel.c` | The panel program. Composes the 250 × 122 e-paper frame, streams it out of COM1, and takes pictures in on COM2. |
| `font.h`, `digits.h` | 8×16 text glyphs and 9×16 bold digits, generated from DejaVu Sans Mono / Bold. |
| `inittab` | `::respawn` for both programs, shell on tty2. |
| `neofetch`, `fastfetch` | The mark and the machine's vitals, in POSIX sh. The Pi image bundles the real neofetch and fastfetch as ARMv6 builds; this guest has no bash, so these are small equivalents reading `/proc` and `/tmp/lxos-state`. |

## The panel protocol

No e-paper controller exists under emulation, so `lxos-panel` is the panel's other
half. It draws the frame — same 250 × 122 geometry, same digits, same fonts as the
HAT — packs it to 1 bit per pixel (3813 bytes), base64-encodes it, and writes:

```
ESC ] L X F ; <base64> BEL
```

Any text console sharing that serial line ignores the sequence as a normal OSC
string; the demo page decodes it and paints the bits onto a canvas. A frame is sent
only when the picture changes, which is roughly what an e-paper refresh costs.

The state it draws comes from `/tmp/lxos-state`, which `lxos-console` rewrites after
every keypress (`MODE P T N D WORD`) — so the panel and the console can never
disagree.

## The input side — pictures on the panel

The panel also *receives*, on a second serial port (COM2, `/dev/ttyS1`), which is how
the page pushes an image into the machine:

```
'F' + 3813 bytes    show this frame (1 bit per pixel, same packing as above)
'R'                  back to the status display
```

The page scales a dropped image to 250 × 122, dithers it to one bit, and writes those
bytes into COM2 — v86 exposes four UARTs, so this needs nothing from the guest but a
`read()`. The guest then echoes the frame back out of COM1 through the same OSC path,
which is why what appears on the page is a round trip: the browser renders the frame
the guest is holding, not the one it sent. While a frame is arriving the program polls
every 4 ms instead of every 300 ms, because the UART FIFO is small and a dropped byte
would shift every pixel after it.

## Rebuilding

The guest images are committed next to the page, so this is only needed if you
change the sources.

```sh
# 1. the two binaries — 32-bit static, the guest has no glibc to dyn-link against
gcc -m32 -static -Os -s -o lxos-panel lxos-panel.c

# 2. into a ramdisk (needs e2fsprogs; the base image is v86's copy/images linux.iso)
export PATH=$PATH:/usr/sbin:/sbin
debugfs -w -R "rm /lxos/lxos-console" rootfs.bin
debugfs -w -R "write lxos-console /lxos/lxos-console"
debugfs -w -R "sif /lxos/lxos-console mode 0100755"
debugfs -w -R "write lxos-panel /lxos/lxos-panel"
debugfs -w -R "sif /lxos/lxos-panel mode 0100755"
debugfs -w -R "rm /etc/inittab"
debugfs -w -R "write inittab /etc/inittab"
e2fsck -fn rootfs.bin
```

## What the shell has

`sh`, and BusyBox's applets: `ls ps free df top vi less watch grep sed awk sha256sum wget` and the rest —
plus `neofetch` and `fastfetch`. There is **no `screen`**: GNU screen 4.9.1 builds and starts, but its
termcap lookup fails against a 6 MB ramdisk with no terminfo database, and a multiplexer on a single
80×24 serial console buys nothing anyway. Rebuilding ncurses with `--with-fallbacks=vt100,linux` would fix
it, at about 2 MB of the guest image.

## Three things that cost an afternoon, recorded so they cost nothing next time:

- The ramdisk must be **larger than 4 MB** and the kernel line must say
  `ramdisk_size=<kilobytes>`, otherwise the kernel refuses to mount it.
- `250 × 122 / 8` is **3812.5** — truncating it silently loses four bits and every
  frame fails its length check. Round up.
- A 5 KB frame is bigger than the tty buffer: `write()` must loop until it has
  written every byte, or a frame arrives cut in half.
