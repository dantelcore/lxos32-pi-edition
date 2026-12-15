# Changelog

Version scheme: `1.0 LeXis` is the frozen base. `1.X Release N` is built on top
of it. Development-line `0.x` releases are betas and keep their old names.

## [1.X Release 1] — 2026

First release built on the frozen 1.0 LeXis base.

### Added
- P-T-N-D health code on the 2.13" e-paper panel (Panel, Touch, Network, Desktop).
- `state.json` as the single source of truth for both subsystems.
- Card-as-control-surface: `SESSION`, `MODES.txt`, `VNC`, `lxos-wifi.txt`.
- EASY / NORMAL / EXPERT modes, NORMAL default; EN/ES.
- `lxos-read` and `lxos-yt` for ARMv6, where no NEON-capable browser engine exists.
- Self-healing configuration — every config file safe to truncate.

### Measured
- Boot to usable: 45 s vs 90 s conventional (−45 s, ~50%, ~2×).

### Known issues
- EASY-mode buttons do nothing as the `lxos` user (no privilege path yet).
- Three competing mode files, none authoritative.
- Full list in `docs/backlog-1.x.md`. These are open in this release.

## [1.0 LeXis] — frozen base

Base image. Immutable by rule: no rebuilds, no re-tags, no silent changes.

## [0.8 SiLeX] — beta

Development-line beta. Evidence labelled `0.8` stays labelled `0.8`.

## [0.7 deLuXe]

Earlier development stage.
