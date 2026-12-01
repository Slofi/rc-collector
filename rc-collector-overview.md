type:: project-overview
project:: rc-collector
tags:: #overview
updated:: 2026-12-01 20:2x (S530, Claude — card brought to the live state: 1.18 flashed, bridge off, password changed, Quick Commands + Troubleshooting added) · 2026-12-01 (S530, Claude — port reviewed, stack overflow found + fixed) · 2026-12-01 (S529, Claude — advert hang reproduced: remote advert only; PlatformIO on CD; port to 1.18 started) · 2026-12-01 (S529, Claude — collector script committed + pushed `96838ec`, repo identity switched to Slofi) · 2026-11-29 (S526, Claude — Argus: public-repo password found, hangs on `advert` over the air, owner info lost across a restart) · 2026-11-03 (S480 — uncommitted firmware work flagged) · 2026-10-14 (S451 — ## Progress section added) · 2026-07-11

# RC — Remote Collector — Overview Card

> Quick-reference card — crucial info for Filip + Haskill. Full context, history & changelog → `rc-collector/rc-collector.md`.

## Overview

| Field | Value |
|-------|-------|
| **Status** | active, live-tested 2026-12-01 — Argus/T114 runs `v1.18.0-rc1` (`de0957b5`, MeshCore 1.18 port); `bridge.enabled off` (the RS232 bridge shared the RP2040's UART); RP2040 runs `collector/main.py` `96838ec`; Obs count + Collect + OBS\|ADV to OM pass. Rollback: `firmware-releases/argus-ROLLBACK-v1.15-aa75a692-gcc14-2026-12-01.zip` |
| **Type** | firmware + hardware — MeshCore RPTR fork (passive RF intel) feeding OM |
| **Category** | RADIO & MESH/MeshCore · HARDWARE/Boards |
| **Firmware repo** | github.com/Slofi/overmesh-RC (fork of meshcore-dev/MeshCore), branch `rc-on-1.18` (`main` = the old 1.15 line `bbf24a98`)<br>build: `pio run -e Heltec_t114_without_display_repeater_bridge_rs232` (CD builds it) |
| **Hardware** | nRF52840 + HT-RA62 — T114 v1 primary (Faketec fallback)<br>collector: RP2040-PiZero (off-grid) / Pico 2W (urban, WiFi POST) |
| **Build** | PlatformIO |
| **Depends on** | OverMesh (`passive_obs` system) |
| **Updated** | 2026-12-01 (S530, Claude) |

## Progress
*As of 2026-12-01 20:2x (S530, Claude, CD) · Manager: Claude* · S530: Argus on MeshCore 1.18 (`v1.18.0-rc1`, `de0957b5`, pushed): advert freeze fixed (a stack overflow on the remote command path), settings + identity kept, RS232 bridge switched off (it split the RP's UART lines), bridge-off freeze fixed, admin password changed by Filip; Obs count, Collect and an Argus-only advert into OM proven live; RP2040 code = repo `96838ec`; synced `firmware/` on `rc-on-1.18`. · S529: the RP2040 collector script (May fixes) committed + pushed `96838ec`; both repos now commit as Slofi; firmware unchanged (Argus = `aa75a692`, on GitHub). · *Earlier, as of 2026-11-29 (S526, Claude, from the Tanmatsu RPTR tests)*
- [x] ~~**Argus misbehaves over the air (S526)**~~ S530: the `advert` freeze is fixed on 1.18 and the password is changed; still to recheck: `owner.info` lost across a restart (to-do 6).
*Earlier, as of 2026-11-03 (S480, Claude)*
- [x] RC firmware patch: identity-bearing OBS|ADV/ANON/PEER + coverage OBS|RX over serial
- [x] RP2040-PiZero collector script (ring buffer, OMCOLLECT relay) written and deployed
- [x] Hardware unit assembled (T114 + RP2040, solar/LiPo, UART wiring) and balcony-deployed
- [x] End-to-end live test passed — remote OMCOLLECT imported `rc_adv` rows into OM passive_obs (2026-05-15)
- [x] Message store-and-forward tested — 20-message ring buffer on the T114, fetched via OM (2026-05-15)
- [ ] Framed T114↔RP2040 relay protocol with sequence/checksum/ACK — the remaining robustness work
- [x] ~~Fix the RC "Obs count" button~~ done S530 (OM `2026.12.01.5`): the button asks the RP; the count beside the name now reads "OM heard it N×"
**Next:** (S530, 2026-12-01 20:2x, Claude) nothing urgent. Filip: one Tanmatsu login with the NEW password + update the saved Argus login in the Tanmatsu and OM. Then: recheck `owner.info` across a restart and the first-login-after-restart oddity (to-do 6); framed relay with a checksum (to-do 8). TestBox: switch its `firmware/` git to `rc-on-1.18` before any git work there. Handover: `rc-collector.md` "▶ RC: NEXT SESSION STARTS HERE".

## Quick Commands

| What | Command / where |
|---|---|
| Build (CD) | `cd ~/src/rc-fw && ~/.platformio/penv/bin/pio run -e Heltec_t114_without_display_repeater_bridge_rs232` |
| Flash Argus (CD, by serial number) | same + `--target upload --upload-port $(readlink -f /dev/serial/by-id/usb-Heltec_HT-n5262_697705043C5A613A-if00)` |
| Roll back to 1.15 | flash `firmware-releases/argus-ROLLBACK-v1.15-aa75a692-gcc14-2026-12-01.zip` (adafruit-nrfutil DFU); only if 1.18 misbehaves |
| Check Argus over USB | 115200 baud, lines end with `\r`: `ver`, `get name`, `get bridge.enabled` (must be `off`), `get channels`, `get messages` · settings snapshots: CD only, `~/argus-local/` (hold its exact position, never synced or pushed) |
| Collector test | OM → Remote Collectors → Argus: **RC OBS count**, then **Collect** |
| RP2040 code | MicroPython 1.24.1, `main.py` = repo `collector/main.py`; use the RP2040-PiZero's own USB-C port (the other one does not enumerate) |

## Troubleshooting / Recovery

- **T114 won't enter bootloader:** 1200-baud touch often fails to switch from app mode — may need manual DFU. Flash by serial number (`/dev/serial/by-id/…697705043C5A613A`), never by tty number: Argus and CD's OM node swap ttyACM0/1.
- **Argus stops answering (no logins, no replies):** power-cycle it. Known causes, both fixed in `de0957b5`: the remote `advert` stack overflow, and switching the RS232 bridge off at runtime. Leave the bridge OFF: it shares the RP2040's UART.
- **Collector lines arrive with missing characters:** check `get bridge.enabled` = `off` (on = two readers on one UART).
- **RP2040 shows `error -32` / does not enumerate on USB:** use its other USB-C port.
- **Remote CLI stops replying after RPTR Manage login:** known failure mode — login sessions can require a T114 restart.
- **Verify link:** OM `status`/`ping` proves RF reachability; `get name` / `OMCOUNT` / `OMCOLLECT` over serial confirm the collector.

Fork of MeshCore RPTR firmware to add identity-bearing passive observations over serial, enabling an attached RP2040/PiZero collector board to build per-node RF intel from a remote vantage point and deliver it to OverMesh over the mesh.

**Linked project:** [OverMesh](/home/slofi/Projects/overmesh/notes.md) — RC observations feed into OM's `passive_obs` system. See "Passive Mesh Intelligence" and "Remote Collector" sections.

- **Status:** see the Overview table above (current state lives there only). *Was here until S530: "flashed with hardened RC firmware `aa75a692` (2026-05-28)" — superseded by `de0957b5` (MeshCore 1.18) on 2026-12-01.*
- **Firmware repo:** https://github.com/Slofi/overmesh-RC (public, forked from meshcore-dev/MeshCore)
- **Hardware target:** nRF52840 + HT-RA62, primary: T114 v1 (spare, MC-compatible); fallback: Faketec board
- **Collector:** RP2040-PiZero (off-grid) / Pi Pico 2W (urban, WiFi POST to OM API)
- **Build system:** PlatformIO

---

