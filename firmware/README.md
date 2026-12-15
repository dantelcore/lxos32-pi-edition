# Firmware

The image is **not** stored in this repository. It is 1,330,642,980 bytes and
lives as a GitHub Release asset:

**→ [LXOS32-PiZeroW-armhf-1.X-r1.img.xz](https://github.com/dantelcore/lxos32-pi-edition/releases/download/v1.X-r1/LXOS32-PiZeroW-armhf-1.X-r1.img.xz)**

| | |
|---|---|
| Target | Raspberry Pi Zero W — ARMv6 / armhf |
| Compressed | 1,330,642,980 B |
| SHA-256 | `37788dceb78b2107832cf1ee57e6406f89d367d65515ebfbb5954f0bde9cd49e` |
| Base | 1.0 LeXis (frozen) |
| Login | `lxos` / `lxos` |

Verify:

```bash
sha256sum -c LXOS32-PiZeroW-armhf-1.X-r1.img.xz.sha256
```

Write:

```bash
xz -dc LXOS32-PiZeroW-armhf-1.X-r1.img.xz | sudo dd of=/dev/sdX bs=4M status=progress conv=fsync
```

`-dc` keeps the compressed original intact, so mount the folder afterwards if
you want the boot partition back — do not pipe the folder itself into `dd`.

Never flash the card the Pi is currently booting from. No Wi-Fi credentials,
SSH host keys or machine-id are baked into this image.
