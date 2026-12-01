type:: project-overview
project:: rc-collector
tags:: #overview
updated:: 2026-12-01 (S529, Claude — collector script committed + pushed `96838ec`, repo identity switched to Slofi) · 2026-11-29 (S526, Claude — Argus: public-repo password found, hangs on `advert` over the air, owner info lost across a restart) · 2026-11-03 (S480 — uncommitted firmware work flagged) · 2026-10-14 (S451 — ## Progress section added) · 2026-07-11

# RC — Remote Collector — Overview Card

> Quick-reference card — crucial info for Filip + Haskill. Full context, history & changelog → `rc-collector/rc-collector.md`.

## Overview

| Field | Value |
|-------|-------|
| **Status** | active, live-tested — Argus/T114 flashed with RC firmware `aa75a692` (2026-05-28), RP2040 collector running |
| **Type** | firmware + hardware — MeshCore RPTR fork (passive RF intel) feeding OM |
| **Category** | RADIO & MESH/MeshCore · HARDWARE/Boards |
| **Firmware repo** | github.com/Slofi/overmesh-RC (fork of meshcore-dev/MeshCore) |
| **Hardware** | nRF52840 + HT-RA62 — T114 v1 primary (Faketec fallback)<br>collector: RP2040-PiZero (off-grid) / Pico 2W (urban, WiFi POST) |
| **Build** | PlatformIO |
| **Depends on** | OverMesh (`passive_obs` system) |
| **Updated** | 2026-05-28 |

## Progress
*As of 2026-12-01 (S529, Claude, CD) · Manager: Claude* · S529: the RP2040 collector script (May fixes) committed + pushed `96838ec`; both repos now commit as Slofi; firmware unchanged (Argus = `aa75a692`, on GitHub). · *Earlier, as of 2026-11-29 (S526, Claude, from the Tanmatsu RPTR tests)*
- [ ] **Argus misbehaves over the air (S526, Claude, 2026-11-29, NOT proven at its serial):** `advert` / `advert.zerohop` hung it 3× (power cycle needed); a `set owner.info` answered "OK" was lost across a restart; its CLI wants `password <old> <new>`. Retired as a Tanmatsu test repeater (Filip). Its admin password is in the PUBLIC repo and still unchanged.
*Earlier, as of 2026-11-03 (S480, Claude)*
- [x] RC firmware patch: identity-bearing OBS|ADV/ANON/PEER + coverage OBS|RX over serial
- [x] RP2040-PiZero collector script (ring buffer, OMCOLLECT relay) written and deployed
- [x] Hardware unit assembled (T114 + RP2040, solar/LiPo, UART wiring) and balcony-deployed
- [x] End-to-end live test passed — remote OMCOLLECT imported `rc_adv` rows into OM passive_obs (2026-05-15)
- [x] Message store-and-forward tested — 20-message ring buffer on the T114, fetched via OM (2026-05-15)
- [ ] Framed T114↔RP2040 relay protocol with sequence/checksum/ACK — the remaining robustness work
- [ ] Fix the RC "Obs count" button — it queries the local OM DB, which is misleading
**Next:** ⚠️ **S526 (2026-11-29, Claude): Argus goes silent on the CLI `advert` / `advert.zerohop` over the air (twice, 15:35 + 15:45, needed a power cycle), and a `set owner.info` answered "OK" was lost across that restart → read Argus's serial while sending `advert` (details: `pocket-mesh.md` § S526 "RPTR 2a test on Argus"); its password is still the old one (the fork wants `password <old> <new>`).** Also: the Argus admin password is in the PUBLIC repo `Slofi/rc-collector` (`rc-collector.md`, pushed `a219cc5`) → change Argus's password (Filip types it), then keep it only in the password manager; details at the top of `rc-collector.md`.** Then: **S480: uncommitted `collector/main.py` work since 05-27 (not on GitHub, public repo) → look at it with Filip BEFORE any push; untrack the note first** · then build the framed relay protocol (checksum/sequence/ACK) — the notes' remaining robustness work

## Quick Commands

_None documented yet — add as they come up._

## Troubleshooting / Recovery

- **T114 won't enter bootloader:** 1200-baud touch often fails to switch from app mode — may need manual DFU; flash via `/dev/ttyACM2`.
- **Remote CLI stops replying after RPTR Manage login:** known failure mode — login sessions can require a T114 restart.
- **Verify link:** OM `status`/`ping` proves RF reachability; `get name` / `OMCOUNT` / `OMCOLLECT` over serial confirm the collector.

Fork of MeshCore RPTR firmware to add identity-bearing passive observations over serial, enabling an attached RP2040/PiZero collector board to build per-node RF intel from a remote vantage point and deliver it to OverMesh over the mesh.

**Linked project:** [OverMesh](/home/slofi/Projects/overmesh/notes.md) — RC observations feed into OM's `passive_obs` system. See "Passive Mesh Intelligence" and "Remote Collector" sections.

- **Status:** Active and live-tested. Argus/T114 is flashed with hardened RC firmware `aa75a692` (2026-05-28); RP2040 collector is running; remote `get name`, `OMCOUNT`, and `OMCOLLECT` have been verified from OM/TestBox, and CD-side testing confirmed RPTR Manage login plus `RC OBS count` response. Remaining robustness work is a framed T114/RP2040 relay protocol with checksum/sequence/ACK.
- **Firmware repo:** https://github.com/Slofi/overmesh-RC (public, forked from meshcore-dev/MeshCore)
- **Hardware target:** nRF52840 + HT-RA62, primary: T114 v1 (spare, MC-compatible); fallback: Faketec board
- **Collector:** RP2040-PiZero (off-grid) / Pi Pico 2W (urban, WiFi POST to OM API)
- **Build system:** PlatformIO

---

