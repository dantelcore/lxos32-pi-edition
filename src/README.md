# Source — the 1.X Release 1 build kit

This is the code that builds the release. The image itself is a binary artifact;
this is what produces it.

```
build-lxos-r1.sh          top-level build: base 1.0 LeXis + patches + payload
build-kit/LXOS-build-kit/
  patches/                the patch set applied over the frozen base (Python + shell)
  payload/                files copied into the image (lxos-menu, lxos-mode, ...)
  extras/                 small optional bundles
  tools/                  standalone tools (persistence, bench, ...)
  docs/                   build notes
```

## How the build works

1. Start from the **frozen 1.0 LeXis base** — it is never modified.
2. Apply the patch set in `patches/` (numbered `patch-NN-*.py` / shell helpers).
3. Copy the payload and extras into the image.
4. Verify: no machine-id, no SSH host keys, no Wi-Fi credentials, every `Exec=`
   resolves.
5. Compress to `LXOS32-PiZeroW-armhf-1.X-r1.img.xz` and publish the SHA-256.

**Patch 49 is deliberately skipped** — see the note in `patches/`.

## What is not here

Files over 400 KB were left out to keep the repository clone small — wallpapers
and large embedded-base64 helper scripts. The wallpapers live in
[`assets/branding/`](../assets/branding/). Everything else in the kit is present,
including the small `.tar.gz` payload archives under `extras/`.

## Not published

The kit also contained an internal working-notes file (agent/build instructions)
that named a school, a person, and real Wi-Fi network names. It is deliberately
not in this repository. Real SSIDs and credentials never belong in a git tree,
even in an example.

## Reading order

- `build-lxos-r1.sh` — the actual sequence
- `patches/LXOS-PATCHES-35-54.md` — what each patch changes and why
- `../docs/backlog-1.x.md` — what is still broken in this release
