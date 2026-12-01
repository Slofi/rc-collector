updated:: 2026-11-03 (S480 — uncommitted firmware found, Open to-dos) · 2026-05-28

# RC — Remote Collector

> ⚠️ **SECURITY (found by Claude, 2026-11-29, S526):** the T114/Argus admin password (then in the line "Current T114 admin password", now replaced) is in the PUBLIC GitHub repo `Slofi/rc-collector` (pushed in `a219cc5`, on `origin/main`; anonymous `git ls-remote` answers = public). Recommended to Filip: (1) change Argus's admin password (he types it), (2) keep it in the password manager, only a pointer here, (3) the old copy in the public history is harmless after (1); rewrite/private = his call. Nothing changed yet.
> ✅ **(1) DONE 2026-12-01 ~19:5x (S530):** Filip set a new admin password over USB with a one-time helper (typed by him with hidden input, never shown to Claude or logged; script deleted after). Argus confirmed it. The password lives in Filip's password manager only; the copy in the public repo history is now dead. Still to do: update the saved Argus login on the Tanmatsu and in OM, and one login with the new password as proof.

> **📇 Quick-reference card → [[rc-collector-overview]]** (`rc-collector-overview.md`)
> Crucial info / Quick Commands / Troubleshooting-Recovery live in the card (for Filip + Haskill).
> This file = full context, decisions & changelog (for Claude).

## Current Session Notes

### 2026-12-01 (S530, Claude, CD) — Argus on MeshCore 1.18: advert freeze fixed, collector chain proven live, RS232 bridge off, admin password changed
- Review of DeepSeek RC-1 (`rc-on-1.18`, 20 commits): logic sound, two findings, both fixed by Claude and committed as Slofi in `~/src/rc-fw` (CD only, not pushed): **`72532065`** prefs: the new strict JSON load fell back to the never-deleted `/com_prefs` whenever `/prefs.json` failed to parse, which would silently restore the pre-1.18 settings (old password included) on every boot; now the legacy file is read only when no JSON prefs file exists. **`9858c4b4`** stack: `-fstack-usage` build (scratch dir) showed `MyMesh::loop` = 648 B, because the fork's MsgFetch buffers sat in the frame that calls `mesh::Mesh::loop()`. Summed static frames of the REMOTE command path (main loop 184 → MyMesh::loop 648 → Dispatcher 32 → checkRecv 296 → Mesh::onRecvPacket 496 → onPeerDataRecv 256 → handleCommand 224 → CommonCLI 120 → advert 72+56+96 → software `ed25519_sign` 520 + its deepest callee chain 1,176) = **~4,190 B on the 4,096 B loop task stack**; the LOCAL USB path = ~2,450 B. That fits both the remote-only freeze and S526's remote `advert.zerohop` freeze, which DeepSeek's receive-verify theory did not explain; signing is still software on 1.18, so the port alone would likely still have frozen. After the fix `MyMesh::loop` = 80 B, the remote path ~3,620 B (about stock 1.18's margin). Static numbers, not a measurement on the device.
- Minor: DeepSeek's note says the channel hook was "mostly dormant in 1.15"; 1.15's `Mesh.cpp:224-231` already called `searchChannelsByHash`/`onGroupDataRecv`, so behaviour is unchanged.
- Rebuilt 17:06: `firmware.zip` 376,791 B, flash 46.1 %, reports `v1.18.0-rc1`. Argus on USB = `/dev/ttyACM0` now (serial `697705043C5A613A`, heartbeat seen, uptime 225 s at 17:0x). The second T114 (`4925104047D17CA4`, ttyACM1) = **CD's own OverMesh MeshCore node `CD-MC`** (Filip, 17:5x). Claude had read its port for 7 s at 17:0x before knowing that (read only, nothing sent); OM connected to it on `/dev/ttyACM1` at 17:01:50 and logged no serial error or reconnect since. Note: OM's `config.json` says `ttyACM0` for CD-MC but OM connected on ACM1, so it does not rely on that number; with Argus also on USB, never flash or probe by tty number, use `/dev/serial/by-id/…697705043C5A613A` (Argus).
- **Flash test add-on:** after the flash, change one setting, `reboot`, confirm it stayed (proves the JSON round-trip that `72532065` depends on).
- **RP2040 checked (17:52-18:0x, Filip connected it alone over USB, the other USB-C port; the first port gave `error -32`, unable to enumerate):** MicroPython v1.24.1; files `main.py` (6,443 B) + `sdcard.py` (unused), no `boot.py`. Read via raw REPL (Ctrl-C, then soft reset; "RC collector ready" again after). **`main.py` is byte-identical to the repo `collector/main.py` = `96838ec`** (sha256 `36622089…`), so open to-do 7 is done. **Flow vs OM (`~/overmesh` `f2f71db`) and the 1.18 firmware, on paper: consistent.** OM sends `OMCOLLECT`/`OMCOUNT` as a CLI DM → the firmware catches both in `onPeerDataRecv` before `handleCommand` and prints them to the RP UART → the RP answers `RELAY|OMCOLLECT_START|RC1|n`, `RELAY|OBS|…`, `RELAY|OMCOUNT_RESULT|RC1|n`, `RELAY|OMCOLLECT_END` (markers twice) → `readCommandLine` ends lines on `\r`, the `RELAY|` branch turns each into a DM (≤160 chars; an OBS|ADV line is ≤ ~150) → OM's `_handle_rc_collector_line` parses exactly those markers (plus its tolerances for dropped characters). 1.18's new CLI prefix strip (`command[2]=='|'`, MyMesh.cpp:1367) cannot hit `RELAY|`. **Only real change on 1.18:** relay DMs without a known path go out as `sendFloodScoped(default_scope)` instead of a plain flood; with no default region that is a plain flood again (`scope.isNull()`, MyMesh.cpp:1119). Argus shows its home region as `*` (wildcard). Not proven until a live Collect. **CD side (18:1x):** CD runs OM `f2f71db` (2026.12.01.4) with no local changes, started 17:01:48. OM has no tests for the relay parser and CD has no pytest, so OM's own `_rc_is_collect_start/_end` + `_rc_parse_count_result` were run (extracted with `ast`) against the exact RP/firmware lines: start, end, count (`RC1`,`17`), OBS|ADV with and without name/GPS, OBS|RX: all classified right. Longest possible OBS|ADV = 149 chars (limit 160). OBS|RX rows are ignored by OM by design (only identity types are stored). Known weakness unchanged: UART drops single characters (to-do 8). **LIVE Obs count PASSED 18:06 (RP back in Argus, 1.18):** OM sent `OMCOUNT` 18:06:31 → 3 DMs back over path `ead8` (one hop, so a direct route; the scoped-flood case was not exercised): `MCOUN_RSULT|RC1|1` (garbled), `OMCOUNT_RESULT|RC1|1` (clean, OM stored "1 obs"), `ORELAYOMCOLLECT_END` (both END copies merged with characters lost). Same UART drop class as before 1.18 (to-do 8). Side effect: the firmware clears its relay context only on an exact `OMCOLLECT_END`, so after this the context stays active until the next OMCOLLECT/OMCOUNT overwrites it (harmless; existing behaviour). **LIVE Collect 18:50 (path=None, i.e. the SCOPED-FLOOD case, received fine):** start announced 24 obs; OM got 2 starts (`OCOLLECT_STARTRC1|24` unrecognised, `OMCOLLECT_START|RC|24` recognised with collector id `RC`), 15 OBS lines (all OBS|RX, so nothing stored by design; almost every line missing characters, 2 rejected as malformed, numbers like `-1190`), end `OMCLLECT_END` NOT recognised → OM never logged "Collection complete". 9 of 24 lost (merged lines). **ROOT CAUSE of to-do 8 found (Claude, 18:5x), predates 1.18:** Argus has `bridge.enabled on`, and the RS232 bridge uses the SAME `Serial2` as the collector link (`WITH_RS232_BRIDGE=Serial2`, pins 9/10). `RS232Bridge::loop()` (start of `MyMesh::loop`) drains every available byte (`while (_serial->available()) read()`) hunting for its binary magic, while `main.cpp`'s `readCommandLine(RC_SERIAL)` reads the rest: two readers on one UART split the RP's lines = scattered missing characters + lost `\r` (merged lines). The bridge also writes a binary frame of every sent packet to the RP (`bridge_pkt_src` 0 = logTx). No note says why the bridge was enabled; nothing else uses it. **Proposed fix (no code):** `set bridge.enabled off` then `reboot` (the off handler calls `Serial2.end()`, killing the RC link until the reboot; at boot `RC_SERIAL.begin(115200)` runs and the bridge is not started). Undo: `set bridge.enabled on` + `reboot`. Waiting for Filip's word. **19:1x: Filip sent `set bridge.enabled off` (OK) + `reboot` from the Tanmatsu → Argus stopped answering (OM logins OK 19:13, timeouts 19:20 + 19:21).** Cause (Claude's miss, found 19:2x): `setBridgeState(false)` → `RS232Bridge::end()` → `Serial2.end()` (IRQ off, UART stopped); every heard packet then writes `OBS|RX` to `RC_SERIAL` = the same Serial2, and Adafruit `Uart::write` (`cores/nRF5/Uart.cpp:232-253`) waits `xSemaphoreTake(_end_tx_sem, portMAX_DELAY)` for an ENDTX interrupt that can no longer come → the loop task blocks forever on the 2nd write, before the `reboot` runs. Claude had checked "end() closes the RC port" but not what a write to a closed port does. Prefs were saved before the freeze (`savePrefs` after `setBridgeState`), so a POWER CYCLE boots with the bridge off and the RC port open. **Firmware to-do (new, small):** on T114 RC builds, `setBridgeState(false)` must re-open `RC_SERIAL` (or not call `bridge.end()`); same trap on `restartBridge()` / `bridge.baud` changes. **After Filip's manual restart (~19:25) logins worked again (the first tries after it still timed out; not explained, possibly still booting), and the retest with the BRIDGE OFF PASSED (19:26):** Obs count: both copies clean `OMCOUNT_RESULT|RC1|3`, END clean, OM "Collection complete". Collect: START announced 5, **5 of 5 OBS lines arrived intact**, END clean, OM "Collection complete from … (RC1)". All replies came as floods (`path_len=255`) = the scoped-flood case, received. One glitch left: the first START copy arrived as `ORELAY|OMCOLLECT_START|RC1|5` (a `RELAY|O` fragment left in the T114's line buffer; the second copy was clean). Before (bridge on, 18:50): 15 of 24 lines, almost all missing characters. All 5 were OBS|RX, so OM stored 0 (by design); an OBS|ADV row through the whole chain is still untested (needs an advert heard by Argus before a Collect). **OBS|ADV end to end PASSED 19:32 (Filip's own test design):** he deleted the Tanmatsu from CD's OM, switched CD-MC off, sent a local advert from the Tanmatsu (so only Argus could hear it), switched CD-MC on and pressed Collect → START ×2 clean (6 obs), `OBS|ADV|42A160702470…` relayed, OM: **"New contact from RC: TNMT (SI) (42a160702470)"** (no position: the advert carried none) and "Collection complete … (RC1): 1 obs, 1 new nodes, best RSSI -51.0". The same glitch once more: one line arrived as `ORELAY|OBS|ADV|…` (a `RELAY|O` fragment in front; OM skipped it, the clean copy counted). Both times the fragment sat on the first line after a repeated marker pair: a lead for to-do 8, which a framed protocol would catch anyway. **Bridge-off freeze FIXED (Filip: "go for 1. & 3."), `de0957b5`:** `setBridgeState(false)` re-opens Serial2 at 115200 on the bridge pins after `bridge.end()` (T114 + bridge pins only). Correction to the 19:2x cause: `Uart::end()` DELETES `_end_tx_sem` (Uart.cpp:180), so the next write takes a NULL semaphore (`xSemaphoreTake`, Uart.cpp:243) rather than waiting for an ENDTX; same outcome, the loop task stops. `begin()` creates a fresh one (Uart.cpp:148), so re-opening is safe and does not leak. Built 19:36 (+48 B = compiled in), committed as Slofi. **FLASHED 19:44 + PUSHED 19:49** (Filip: "Do it now pls, I dont like loose ends"; Argus was on `ttyACM1` this time, flashed by serial number). After the flash the 19 settings matched the first snapshot except `ver` and `bridge.enabled off`. Test 19:46: `set bridge.enabled on` → OK, `off` → OK, then Argus heard 2 packets (19:47:53 OBS|RX, 19:48:51 OBS|ADV `TNMT (SI)` -20 dBm), both written to the RP UART, heartbeat with no gap = the fix works. GitHub `rc-on-1.18` = `de0957b5`; the synced folder is level with it. (Original plan text: **not pushed, not flashed**) (Argus's T114 is inside the case; flash over USB as before, then test: `set bridge.enabled on`, `set bridge.enabled off`, heartbeat must continue, leave it off). Not covered: `restartBridge()` (on `bridge.baud` change) re-opens Serial2 at the BRIDGE baud, fine only while that is 115200. **Synced `firmware/` switched 19:3x:** was `main` `aa75a692` (clean), now branch `rc-on-1.18` at `de0957b5`, upstream `slofi/rc-on-1.18` (ahead 1 = the unpushed fix); 654 files changed vs 1.15, Syncthing idle after. ⚠️ `.git` is not synced: other hosts keep their own `.git` (TestBox's at the 1.15 head), so `git status` there shows the 1.18 files as changes until `git fetch slofi && git checkout rc-on-1.18` is run on that host (do not commit there before that).
- **Custom-mods check (Filip asked before the flash):** synced checkout clean (no uncommitted work, stash or unreachable commits); GitHub `overmesh-RC` main = `bbf24a98` = `aa75a692` + an STM32WL build fix and its own revert (net zero diff); the fork touched no build files; every function name the fork added exists in the port, the only 2 missing strings are the deliberately replaced `/com_prefs.tmp` and `password now: %s`.
- **Rollback image:** CD cannot build 1.15 as-is (its platform wants an old gcc with no aarch64 package); built `aa75a692` in a scratch worktree with gcc 14.2.1 + `#include <ctime>` in an unused soil-sensor file → `firmware-releases/argus-ROLLBACK-v1.15-aa75a692-gcc14-2026-12-01.zip` (sha256 `651f607c…`). Undo (do NOT run unless 1.18 misbehaves): `adafruit-nrfutil` DFU of that zip, or `pio … --target upload` from a worktree at `aa75a692` with the same two scratch edits. `/com_prefs` is untouched, so 1.15 finds its old settings.
- **FLASHED 17:30 (Filip: "yes, go for it")**, `9858c4b4`, `pio … --target upload --upload-port /dev/ttyACM0` → "Device programmed". `ver` = `v1.18.0-rc1 (Build: 01 Dec 2026)`. 19 `get` values before/after identical except `ver` (pubkey `CE2192C9…`, radio 869.618/62.5/8/8, tx 22, 3 channels, MSGSTORE 20, 4 regions); snapshots kept ON CD ONLY in `~/argus-local/` (Filip, S530: they hold Argus's exact position, so not in the synced or public folders; `argus-settings-before-1.18-…`, `…-after-flash-9858c4b4-…`, `…-after-flash-de0957b5-…`). Local `advert.zerohop` 17:30:58: OK, heartbeat continued. Persistence: `set tx 21` → reboot → 21; `set tx 22` → reboot (uptime 6 s) → 22. **Remote advert retest PASSED (17:41-17:42):** Filip logged in from the Tanmatsu and sent RPTR › Advert local (~17:41:31-48, 9 packets heard at -29 dBm, the S529 freeze case) and then Advert flood (heard 17:42:25). **Both adverts went out: Filip saw both in OM on CD.** The Tanmatsu also showed the `OK - …` CLI reply for both (Filip, 17:4x), so the reply path works on 1.18 too. Recording ended 17:51:27 only because Argus was unplugged (19.5 min, uptime 1186 s, never froze). **PUSHED 17:5x (Filip: "push it")**: `Slofi/overmesh-RC` branch `rc-on-1.18` = `9858c4b4` (verified with `git ls-remote`); `main` untouched (`bbf24a98`, the 1.15 line). Authors: 15 keep their original `Filip` identity (already on GitHub), 7 `Slofi`. **Not done yet:** the synced `Projects/rc-collector/firmware` checkout still sits on `aa75a692` (1.15); switching it to `rc-on-1.18` changes synced files on every host, Filip's call. Heartbeat never missed (no gap > 6 s, 17:32:02 → 17:42:47+, uptime 666 s). In S529 the same local command froze Argus within 2 s. Caveat: no echoes of the flood advert were heard back (only the one command packet), so the "receive burst" case was not exercised; the command path the stack fix targets was. Log: scratchpad `argus-remote-test.log` (not durable).

### 2026-12-01 (S529, Claude, CD) — Argus advert hang REPRODUCED and narrowed; port to MeshCore 1.18 started

- Argus opened up, T114 on CD's USB (`/dev/ttyACM1`, serial `697705043C5A613A`); capture script in Claude's scratchpad (log + a command pipe). `ver` = **v1.15.0 (Build: 19 Apr 2026)**; upstream is at **repeater-v1.18.0** (`81dbae59`), 904 commits later.
- **Hang reproduced 14:00:01:** Filip sent RPTR › Advert local from the Tanmatsu; Argus logged the incoming packet (`OBS|RX … -35 dBm`), its 5-s `RC alive` heartbeat stopped (last 13:59:58), a local USB `get name` at 14:00:44 got no echo = the whole loop frozen. Power cycle needed.
- **Local `advert.zerohop` over USB 14:04:53: "OK - zerohop advert sent", Argus kept running.** So the advert itself is fine; the hang is in the OVER-THE-AIR command path (the CLI reply to the Tanmatsu + the advert queued 1.5 s later; the fork's "backup RESPONSE after PATH" `3486eda` is a lead, not proven). Ruled out by reading: the RC_SERIAL definitions (both Serial2 on T114), the OMCOLLECT/OMCOUNT relay (no wait), the advert-timestamp commit `3b54cfd` (only the timestamp choice).
- Login on v125: the first status request after the login was NOT heard by Argus (no OBS|RX 13:57:40-47); `r` later worked. Filip: he pressed `r` much later than 2.5 s, so a post-login timing gap is not the whole story.
- **Filip: "Go for A, CD is mobile and this is a useful tool to have... install it, and than update T114 too"** → **PlatformIO Core 6.2.0 installed on CD** (`~/.platformio/penv`, 32 MB; the nRF52 toolchain downloads on the first build). **DeepSeek RC-1 started 14:09** in a NON-synced clone `~/src/rc-fw` (branch `rc-on-1.18` from `repeater-v1.18.0`, the fork's 22 commits kept/adapted/dropped one by one; task `ds-S529-taskRC1.txt` in this folder). Then Claude reviews, builds, flashes Argus, repeats the remote-advert test with the capture.
- **14:21: Filip: "We will have to stop after that, no updating T114 now.."** PlatformIO + the whole nRF52 toolchain were already in (`~/.platformio` 1.6 GB over his phone hotspot; Claude had estimated "several hundred MB"): arm-none-eabi-gcc 14.2.1 native aarch64, nordicnrf52 11.1.0, MeshCore's Adafruit nRF52 framework, adafruit-nrfutil 1.503.0. **CD can now build nRF52 firmware (Argus, the L2) on its own.** DeepSeek's first build of the port: `~/src/rc-fw/.pio/build/Heltec_t114_without_display_repeater_bridge_rs232/firmware.zip` (376,359 B, 14:21:25).

### ▶ RC: NEXT SESSION STARTS HERE (written by Claude, 2026-12-01 20:2x, S530, CD)
*Replaces the S529 handover: every step of it was done in S530 (details in the S530 entry above).*
**Where it stands (all checked live 2026-12-01):** Argus/T114 runs **`v1.18.0-rc1` = `de0957b5`** (branch `rc-on-1.18` on `Slofi/overmesh-RC`, pushed; `main` = the old 1.15 line). Same identity (`CE2192C9…`) and settings as before; **`bridge.enabled off`** (saved); **admin password changed** by Filip (password manager only). RP2040 runs `collector/main.py` = `96838ec`. Proven: remote `advert` + `advert.zerohop` no longer freeze it, Obs count + Collect arrive clean, an advert heard only by Argus became a new OM contact. The synced `firmware/` checkout is on `rc-on-1.18` (level with GitHub). Rollback image: `firmware-releases/argus-ROLLBACK-v1.15-aa75a692-gcc14-2026-12-01.zip`.
**Next (nothing urgent):**
1. Filip: one login from the Tanmatsu with the NEW password (proof the change stuck); update the saved Argus login in the Tanmatsu and in OM.
2. To-do 6: recheck on 1.18 `owner.info` across a restart, and the first request after a login; plus S530's "first logins right after a power cycle failed, later worked" (not explained).
3. To-do 8: framed relay (checksum/sequence). Lead for the one remaining glitch: a `RELAY|O` fragment in front of the first line after a repeated marker pair (`ORELAY|…`), once per collection.
4. TestBox: its `.git` is not synced and still at 1.15; before any git work there: `cd ~/Projects/rc-collector/firmware && git fetch slofi && git checkout rc-on-1.18`.
**Settings snapshots (Argus's full `get` output, incl. its exact position): CD only, `~/argus-local/`, never into `Projects/` or the public repo (Filip, S530).** The first one sat in synced `firmware-releases/` 17:28-20:22, so older copies remain in Syncthing's 30-day version history on the other hosts (private, not public). **Commands (CD):** build `cd ~/src/rc-fw && ~/.platformio/penv/bin/pio run -e Heltec_t114_without_display_repeater_bridge_rs232` · flash by SERIAL, never by tty number (Argus and CD's OM node `…7CA4` swap ttyACM0/1): `--target upload --upload-port $(readlink -f /dev/serial/by-id/usb-Heltec_HT-n5262_697705043C5A613A-if00)` · USB CLI: 115200, end lines with `\r`, pyserial in `~/overmesh/venv`.
**Must NOT be done:** switch the bridge on (it shares the RP's UART and splits its lines; switching it off at runtime is safe since `de0957b5`); flash or probe a T114 by tty number; open a serial port that another program (OM, a capture) holds; `git fetch` the synced firmware folder just to check something (use `~/src/rc-fw`); write Argus's password into any note.

### 2026-12-01 (S529, Claude, CD) — repo tidied: collector script committed, identity switched to Slofi

- `collector/main.py` held the 2026-05-27/28 fixes (MicroPython-safe `decode_line()`, CRLF-framed `relay_line()` with repeated markers) that run on the RP2040 but were never committed. **Committed + pushed as `96838ec`** with this note and the overview card. The RP2040 was not connected: the deployed copy was NOT re-read (the "it runs this" claim rests on the May notes above).
- **Git identity (Filip: "Switch to Slofi.."):** this repo and `firmware/` had a LOCAL identity `Filip <protonmail>` (all commits since May); removed, both now use the global `Slofi`. The new commit was re-authored with `--reset-author` (tree unchanged); older commits stay as they are.
- **Firmware (`overmesh-RC`):** nothing to do. Argus runs `aa75a692`; GitHub `main` is `bbf24a9` = `aa75a692` + `fd4c650` (STM32WL build fix) + its revert, net no change. Checked over SSH in a scratch repo (no fetch into this synced folder); CD's local tracking ref is just older.

### 2026-05-27 — Argus RPTR manage/login diagnosis

- TestBox OM had a stale Argus contact `ce2192c987bc...` named `Heltec_T114 Repeater`; removed it from OM, then reconnected Argus and forced a manual `advert`.
- Argus relearned correctly as `Argus mobile RPTR`, key `ce2192c987bcbb9ed1700bf0f14dc70b1ad681c655338ef9e19791b1bbc531d0`, position `46.042632, 14.501452`.
- Serial CLI after reconnect confirmed:
  - `get public.key` -> same `ce2192...` key
  - `get name` -> `Argus mobile RPTR`
  - `get radio` -> `869.6179809,62.5,8,8`
  - `get repeat` -> `on`
  - `get advert.interval` -> `240`
  - `get flood.advert.interval` -> `13`
  - `get tx` -> `22`
- OM status/ping proves RF reachability. After one test, OM observed Argus RF activity with SNR about `8.25`; Argus is not a wrong-key or wrong-radio problem.
- `clock sync` fixed stale remote reply timestamps; after that, a remote `get name` command replied once with current timestamp.
- Repeated RPTR Manage login attempts still timed out, and after those attempts remote CLI replies stopped arriving again, matching the existing "login sessions can require T114 restart" failure mode.
- Local firmware patch started in `firmware/examples/simple_repeater/MyMesh.cpp`: if a remote CLI command arrives by flood route, reply by flood instead of a possibly stale cached direct path.
- Build passed:
  - `pio run -e Heltec_t114_without_display_repeater_bridge_rs232`
  - Output ZIP: `firmware/.pio/build/Heltec_t114_without_display_repeater_bridge_rs232/firmware.zip`
- Flash pending:
  - `pio run -e Heltec_t114_without_display_repeater_bridge_rs232 --target upload --upload-port /dev/ttyACM2` timed out entering bootloader.
  - 1200-baud touch did not switch the T114 from normal `Heltec_HT-n5262` app mode to bootloader.
  - Next step: manually double-tap/reset T114 into bootloader, then upload the built firmware and retest OM RPTR Manage login/read/commands.

**After manual bootloader reset:**
- Flash succeeded on `/dev/ttyACM2`; PlatformIO reported `Device programmed`.
- First post-flash RF tests were good:
  - OM status request got a real response from Argus (`bat=3854 mV`, RSSI about `-49`, SNR about `11.75`).
  - RPTR Manage login-only with password `root` succeeded as admin.
  - Remote `get name` replied `> Argus mobile RPTR`.
  - Remote `clock sync` replied `OK - clock set`.
- Then overlapping admin operations (`read` and `advert`/commands in parallel during testing) caused remote CLI/status responses to stop again. RF RX logs still show Argus packets, but no `STATUS_RESPONSE` or CLI DM replies arrive.
- Live `OMCOUNT` was sent but no `OMCOUNT_RESULT` event arrived. This may be the same remote-admin response wedge, not necessarily an RP2040 count bug.
- OM local collector stats endpoint was fixed in `/home/slofi/overmesh/db.py`: `collector_id = NULL` rows now report as `unknown` instead of crashing JSON sorting. Current TestBox stats: `RC1: 52`, `unknown: 105`.
- Next fixes:
  - Add OM-side per-radio/per-contact serialization for remote admin/read/RC commands so UI/tests cannot overlap login/read/advert/OMCOUNT operations.
  - After physical Argus reset, retest one command at a time: login-only -> `clock sync` -> `get name` -> `OMCOUNT` -> poll `rc_collect_events`.

**Retest after reset + OM serialization:**
- RF status works with a real response from Argus: `bat=3890 mV`, RSSI about `-59`, SNR about `9.0`.
- Login-only still times out, but remote admin CLI works because MHQ/TestBox is already in Argus ACL:
  - `get name` -> `> Argus mobile RPTR`
  - `clock sync` -> `OK - clock set`
- `OMCOUNT` reaches the T114. USB debug showed:
  - `OMCOUNT`
  - but no `RC UART -> ...`, no `OMCOUNT_RESULT`, and `rc_collect_events` stayed empty.
- Current narrowed issue for Obs count / RC commands: T114 RF/admin path is delivering the command, but the T114<->RP2040 hardware UART collector path is not returning a RELAY response. Check RP2040 power/script/wiring next. TestBox `lsusb` currently does not show a RP2040 USB device; that may be normal if the collector is only wired by UART and power, but it means we cannot inspect the RP2040 over USB from TestBox right now.
- Repeat clean test after Argus restart confirmed the same:
  - T114 USB debug while sending a single `OMCOUNT` showed `OMCOUNT`.
  - No `RC UART -> ...`, no `RELAY|OMCOUNT_RESULT`, no `rc_collect_events` entry.
  - Conclusion: OM RF path and T114 command dispatch are good; live Obs count is blocked at RP2040 collector availability/UART/script.
- RP2040 connected over USB as MicroPython `/dev/ttyACM3`; root cause found:
  - `main.py` crashed on `raw.decode('utf-8', 'ignore')` with `UnicodeError` under MicroPython, so the collector loop was dead and could not answer `OMCOUNT`.
  - Patched `collector/main.py` with MicroPython-safe `decode_line()`.
  - Uploaded patched `main.py` to RP2040 and reset it; collector now starts cleanly.
- Live `OMCOUNT` now works end-to-end:
  - T114 receives `OMCOUNT`.
  - RP2040 prints `OMCOUNT request | count=1` and sends relay result/end lines with pacing/retry.
  - OM receives/parses `OMCOUNT_RESULT|RC1|1`.
  - `rc_collect_events` returns one count-only event: `collector_id=RC1`, `obs_count=1`.
- UART relay still occasionally drops one character (`OMCOUNT_RESLT`, `OMOLLECT_END` seen). OM parser now tolerates the observed `OMCOUNT_RESLT` typo and deduplicates repeated count results. RP2040 sends count/end twice to improve odds over the noisy UART path.
- Follow-up test after OM parser hardening:
  - A fresh `OMCOUNT` after OM restart returned cleanly: `OMCOUNT_RESULT|RC1|0`; OM recorded a count-only event with `collector_id=RC1`, `obs_count=0`.
  - Earlier full `OMCOLLECT` with one buffered entry reached the RP2040 and cleared the buffer, but relay markers were corrupted (`OMCOLLET_START`, `OMCOLLECT_EN` observed) and were not fully recorded before the parser gate was hardened.
  - OM now tolerates the observed malformed start/count/end markers in both the DM forwarding gate and the collector parser.
  - Remaining robustness issue: the T114<->RP2040 text relay is still byte-loss sensitive. Next firmware/protocol improvement should be framed messages with sequence/checksum/ACK or a resend window, rather than relying on fuzzy parsing of corrupted protocol words.
- Fix pass:
  - T114 firmware `main.cpp` line reader was hardened locally: it now accepts CR/LF cleanly and discards overlong/partial lines instead of turning a full buffer into a fake truncated command.
  - Firmware build passed for `Heltec_t114_without_display_repeater_bridge_rs232`; flashing still requires putting Argus/T114 into bootloader.
  - RP2040 `collector/main.py` now sends all relay lines as CRLF-framed records through one helper and repeats critical start/count/end markers with pacing.
  - Updated script was uploaded to the connected RP2040 on `/dev/ttyACM3` and reset.
  - Live retest after OM restart:
    - `OMCOUNT` returned `OMCOUNT_RESULT|RC1|1`.
    - `OMCOLLECT` with the current empty buffer completed and OM recorded a completed `RC1` collection with `obs_count=0`.
- 2026-05-28 follow-up:
  - T114/Argus was reconnected as `/dev/ttyACM2`; RP2040 was `/dev/ttyACM3`.
  - Hardened T114 firmware flashed successfully with PlatformIO target `Heltec_t114_without_display_repeater_bridge_rs232`; upload entered DFU automatically and reported `Device programmed`.
  - Post-flash local USB CLI confirmed `get name` -> `Argus mobile RPTR`; local `advert` returned `OK - Advert sent` and refreshed the RF route.
  - RP2040 briefly ended up in raw REPL during diagnostics; exited raw REPL, soft-reset it, and verified boot banner `RC collector ready | buf_size=200 id=RC1`.
  - Remote `get name` works after flash.
  - Remote `OMCOUNT` works end-to-end again. Live replies still show occasional single-character marker corruption (`OMCOUNT_REULT|RC1|1`), but OM now parses count replies structurally and recorded `collector_id=RC1`, `obs_count=1`.
  - Remote `OMCOLLECT` completed and OM recorded a completed `RC1` collection. The completed summary showed `obs_count=0` after a count of 1 because the buffered item appeared to be coverage-only `OBS|RX`, which OM intentionally ignores for identity passive intel.
  - After the final OM restart, `get name` replied cleanly and a fresh `OMCOUNT` returned `OMCOUNT_RESULT|RC1|0`; OM recorded the count-only `RC1` event.
  - CD-side field test confirmed the RPTR Manage login works from the Cyberdeck, and `RC OBS count` returns a response there too.

---

## Open to-dos
*Rewritten 2026-12-01 20:2x (S530, Claude, CD); the handover is "▶ RC: NEXT SESSION STARTS HERE" above.*
- [x] ~~Uncommitted firmware work since 2026-05-27~~: `collector/main.py` committed + pushed as `96838ec` (S529).
- [x] ~~1. Review the MeshCore 1.18 port~~ (S530): sound; 2 fixes added (`72532065` prefs fallback, `9858c4b4` stack).
- [x] ~~2. Flash Argus + retest the advert freeze~~ (S530, 17:30): settings kept, remote local + flood advert no longer freeze it.
- [x] ~~3. Debug build if it still freezes~~: not needed.
- [x] ~~4. Push `rc-on-1.18` + switch the synced checkout~~ (S530): pushed (`de0957b5`), synced folder switched.
- [x] ~~5. Change Argus's admin password~~ (S530, ~19:5x, Filip typed it). Open: one login with the new password as proof; update the saved login on the Tanmatsu and in OM.
- [ ] **6. Recheck on 1.18** the S526/S529 oddities: `owner.info` answered OK but lost across a restart; the first status request after a login not heard (`r` later works); S530: the first logins right after a power cycle failed, later worked.
- [x] ~~7. Read the RP2040's deployed `main.py`~~ (S530): byte-identical to `96838ec`.
- [ ] **8. Framed T114↔RP2040 relay** (sequence, checksum, ACK). The main cause of the dropped characters was the RS232 bridge reading the same UART (S530, bridge now off); left: one `ORELAY|` fragment per collection.
- [x] ~~9. OM's "Obs count" button~~ (S530, OM `2026.12.01.5`): the button asked the RP all along; the count beside the name now reads "OM heard it N×".
- [x] ~~10. Bridge-off freeze~~ (S530, `de0957b5`, flashed + proven live).

## What it does

A remote RPTR node (elevated, solar-powered) hears MC mesh traffic from a different RF vantage point. One unit delivers two parallel data streams:

**1. Passive Intel (RC)** — identity-bearing observations where the sender is known:
- **Adverts** — full pubkey + SNR/RSSI at `onAdvertRecv()`, after signature validation
- **Anon requests** — sender pubkey available after decrypt
- **Known peer packets** — mapped via ACL client pubkey in `onPeerDataRecv()`/`onPeerPathRecv()`
- **Relayed encrypted traffic** — not possible (only short src/dest hashes at `logRx()` time)

**2. Coverage Mapping** — all heard traffic regardless of identity:
- Every received packet logged with signal quality (RSSI/SNR) and short hash
- Builds a picture of which nodes reach this vantage point and at what signal strength
- Complements RC intel: RC tells you WHO, coverage tells you WHERE the mesh reaches

The attached RP2040/PiZero reads both streams from serial, buffers them, and delivers via `OMCOLLECT` DMs. OM imports identity-bearing rows into `passive_obs` tagged with `collector_id` and collector position. Anonymous `OBS|RX` short-hash rows are currently ignored by OM passive intel; they belong in a future separate coverage table if we decide to visualize coverage-only activity.

**Deployment variants:**
- **Off-grid** (hilltop solar): T114 v1 RPTR + RP2040-PiZero, mesh DM delivery
- **Urban**: T114 v1 RPTR + Pi Pico 2W, direct WiFi POST to OM API

---

## Technical Reference

### Firmware patch points

**Primary patch point:** `onAdvertRecv(packet, id, ...)` in `examples/simple_repeater/MyMesh.cpp`
- `id.pub_key` — full sender pubkey (after signature validation)
- `packet->getSNR()` — signal quality
- Emits `OBS|ADV|<pubkey>|<rssi>|<snr>|<ts>` to USB Serial and the collector UART.

**Secondary patch points:**
- `onAnonDataRecv()` — anon request sender pubkey available post-decrypt
- `onPeerDataRecv()` / `onPeerPathRecv()` — known peer packets via ACL client mapping

**Coverage-only patch point:** `logRx()` — called too early for generic identity, but useful for coverage. Emits `OBS|RX|<hash4>|<rssi>|<snr>|<ts>`, which OM currently ignores for passive intel.

### Serial protocol

```
OBS|<type>|<pubkey_or_hash>|<rssi>|<snr>|<ts_unix>
```

| Type | Source | Identity | Notes |
|------|--------|----------|-------|
| `ADV` | `onAdvertRecv()` | full pubkey | primary RC intel |
| `ANON` | `onAnonDataRecv()` | full pubkey post-decrypt | |
| `PEER` | `onPeerDataRecv/PathRecv()` | full pubkey via ACL | |
| `RX` | `logRx()` | short hash only | coverage mapping |

Examples:
```
OBS|ADV|ee1916ba6f75...|−72|8.25|1778157541
OBS|RX|3a7f|−85|4.50|1778157602
```

RP2040 to T114 relay protocol:

```
RELAY|OMCOLLECT_START|RC1|<count>\r
RELAY|OBS|ADV|<pubkey>|<rssi>|<snr>|<ts>\r
RELAY|OMCOLLECT_END\r
```

The T114 strips `RELAY|`, encrypts the remaining line as a DM to the OM requester, and clears the collection context on `OMCOLLECT_END`.

### RP2040 collector

- MicroPython script on RP2040-PiZero
- Reads serial lines, parses `OBS|...` entries
- Ring buffer in RAM (or flash if persistent storage needed)
- Responds to `OMCOLLECT` DM from OM: sends buffered observations as `RELAY|...` lines to the T114
- Uses 3-second pacing between relay lines so the T114 forwards one mesh DM at a time
- OM imports identity-bearing rows into `passive_obs` with `collector_id` and collector lat/lon

### Stock RPTR `neighbors` (no firmware patch needed)

`neighbors` command returns up to 8 recent advert neighbors as `pubkey-prefix:secs_ago:snr`. OM can query this remotely over mesh — useful as a lightweight first step before full collector is built. Implement as "Remote Neighbors Pull" in OM.

### Build environment

- PlatformIO (VS Code extension)
- Firmware: cloned to `rc-collector/firmware/` — fork of `meshcore-dev/MeshCore`
- **GitHub:** https://github.com/Slofi/overmesh-RC (public) — pushed 2026-05-15
- Earlier RC patch commits:
  - `fd58e5f2` — OBS|ADV + OBS|RX serial output
  - `a1fde994` — OMCOLLECT DM delivery (OmcollectCtx + RELAY handler)
  - `8ed43a65` — Serial1 hardware UART output (GPIO 9/10), superseded locally on 2026-05-15 by explicit `RC_SERIAL`/`Serial2` handling for Heltec T114
- Radio config: 869.618 MHz, BW 62.5 kHz, SF8, **CR8** (matches rest of SLO MC mesh — changed from default CR5 via RPTR Manage)
- Node name, live position, advert intervals, and admin password are configured via OM RPTR Manage / Remote Collectors UI.
- Build target: `Heltec_t114_without_display_repeater_bridge_rs232`
- Flash (since S530, from CD, by serial number): `~/.platformio/penv/bin/pio run -e Heltec_t114_without_display_repeater_bridge_rs232 --target upload --upload-port $(readlink -f /dev/serial/by-id/usb-Heltec_HT-n5262_697705043C5A613A-if00)` (in `~/src/rc-fw`, branch `rc-on-1.18`). Before S530: `--upload-port /dev/ttyACM2` from TestBox.
- T114 v1 confirmed working — OBS|ADV tested with real MC node advert (RSSI -58, SNR 11.0)
- Since 2026-12-01 (S530) Argus runs `v1.18.0-rc1` (`de0957b5`), built on CD in `~/src/rc-fw`. Until then: flashed from `/home/slofi/Projects/rc-collector/firmware` (1.15 line, last `aa75a692`).
- Live test on TestBox: OM login succeeded with admin password, `OMCOLLECT` returned `OMCOLLECT_START|RC1|118`, paced `OBS|ADV|...` lines arrived, and OM imported `rc_adv` rows into `passive_obs`.
- 1.15-line commits on `git@github.com:Slofi/overmesh-RC.git` `main` (history; the current code is branch `rc-on-1.18`):
  - `3b54cfda Fix advert timestamp + accept valid repeated logins with stale timestamp`
  - `3486eda6 Fix Login 1 timeout: backup RESPONSE after PATH for flood logins`
  - `a5bac934 Fix login failure after first command: separate login/cmd timestamp tracking`
  - `bdd19478 Harden repeater prefs persistence`
  - `b91b2788 Freshen manual advert timestamps`
- Current flashed T114 USB ID: `Heltec_HT-n5262_697705043C5A613A`.
- T114 admin password: CHANGED 2026-12-01 (S530) by Filip, kept in his password manager only. The old value is in this repo's public history and no longer works.
- Firmware release backup: `firmware-releases/T114_repeater_bridge_rs232_3b54cfda.zip`.
- Node configured: name `Argus mobile RPTR`, position ~46.04/14.45, radio 869.618/62.5/SF8/CR8.
- Known issue: login requires T114 restart after sessions involving name/position changes. OM now auto-reboots after Set name / Set position via RPTR Manage (`cf6b2cf`). Manual Restart button also added (orange, with confirm dialog — `a84a6cb`).

### Hardware UART wiring (T114 → RP2040-PiZero)

T114 v1 and v2 are the same physical board. Hardware UART pads confirmed from RS232 bridge variant:

| T114 pad | Direction | RP2040-PiZero |
|----------|-----------|----------------|
| GPIO 10 (TX) | → | GP1 (UART0 RX) |
| GPIO 9 (RX) | ← | GP0 (UART0 TX) |
| GND | — | GND |

Both 3.3V — direct connection, no level shifter needed.

---

## Future Ideas (2026-05-15)

Ideas captured after end-to-end validation. RC is always-on, solar-powered — OM isn't. Value is **extended RF visibility from elevation + off-site persistence**.

### Already automated (Session 297)
- Collect summary bell alert after OMCOLLECT_END (obs count, new nodes, best RSSI)
- Scheduled auto-collect timer (per OM session, configurable interval)
- New node alerts — unknown pubkeys flagged on delivery
- Contact enrichment — RC RSSI/SNR written to known contact records in OM
- Heatmap auto-refresh after collect; collector position used as fallback for nodes without GPS

### Ideas worth building

**RF range / path loss calculator**
- RC position known, node position known (if set), RSSI known
- Calculate actual path loss per observed node, compare to free-space model
- Flags obstructed links, confirms expected range

**Topology diff**
- "What does RC hear that home OM never sees?" → mesh blind spots
- Actionable: where to place next repeater to fill gaps

**Node activity timeline**
- Per-node graph of when it was heard over past N days
- Reveals usage patterns, offline nodes, intermittent ones
- Useful for network health monitoring

**Multi-RC triangulation** ⭐
- Two RC units at different positions, same node heard by both
- Cross RSSI gradients → rough position estimate for nodes without GPS
- Passive location estimation without the node knowing — killer feature for RC2
- Requires: second RC unit, known collector positions, RSSI-to-distance model

**Message store-and-forward** ⭐
- RC T114 buffers channel messages it can decrypt while OM is offline
- Delivered on demand via new `OMMSGS` command (same RELAY pattern as OMCOLLECT)
- Scope: channel messages only (T114 has the channel key, can decrypt)
- NOT arbitrary DMs between other nodes (encrypted, T114 can't read those)
- Use case: "OM was offline for 2 days, what did people say on the channel?"
- Firmware: new hook in `onRecvTextMsg()` equivalent → write `MSG|CHAN|<from>|<ch>|<text>|<ts>` to RP2040 serial
- RP2040: second ring buffer for messages, `OMMSGS` command triggers relay
- OM: parse `MSG|...` lines, store in a new `rc_messages` table, display in OM

## Changelog

### 2026-05-21 — OBS|ADV extended with name + GPS; OM creates contacts from RC data

**Firmware (`705e0ac2` → `Slofi/overmesh-RC`):**
- `onAdvertRecv()` now parses `AdvertDataParser` for node name + lat/lon
- New OBS|ADV format: `OBS|ADV|<pubkey>|<rssi>|<snr>|<ts>|<name>|<lat>|<lon>`
- lat/lon fields empty when advert carries no GPS; name empty when none
- Firmware release backup: `firmware-releases/T114_repeater_bridge_rs232_705e0ac2.zip`
- Argus T114 reflashed and back on balcony

**OM (`cdb8c48` → `Slofi/overmesh`):**
- `_handle_rc_collector_line()` parses extended OBS|ADV fields (name, lat, lon)
- Unknown nodes → synthetic contact created in live contacts + pushed to SSE map
- Known contacts enriched with adv_lat/lon if not previously set
- path_hash_mode connect-time failure: no longer corrupts saved config; 3×10s retry added

**Collector (RP2040 main.py):**
- SD card storage attempted — 32GB card formatted FAT32, all 12 SPI pin combos failed ("no SD card")
- Board: RP2040-PiZero, no visible markings, SD slot exists but pins unknown
- Reverted to RAM ring buffer; sdcard.py left on board (harmless)
- Need board schematic or smaller card to retry

**Pending:**
- RC "Obs count" button queries local OM DB (misleading) — fix pending
- OMCOLLECT end-to-end verification pending (Argus was freshly booted when tested)

### 2026-05-16 — OM contact/map refresh from RPTR Manage

- OM commit pushed: `6bd8e5e Refresh RPTR contact state from Manage` → `Slofi/overmesh main`.
- Successful RPTR Manage `get/set name`, `get/set lat`, and `get/set lon` replies now update OM's MC contact archive and push an `mc_node` event.
- This lets OM replace stale contact display (`Heltec_T114 Repeater`) with the RPTR-reported name (`Argus mobile RPTR`) and show a map marker from stored RPTR coordinates without waiting for a received advert.
- OM no longer auto-sends flood `advert` after RPTR Manage Name/Position/Share-location changes. Manual Local/Flood advert buttons remain, but live testing showed `advert` can still make the next login time out.
- Final live check on 2026-05-16: OM was restarted with this fix active, but the T114 was again timing out on login with `root`; restart T114 before the next Manage read/write test.

### 2026-05-16 — OM RPTR Manage prompt/clock polish

- OM commit pushed: `56f7938 Fix RPTR Manage prompt handling` → `Slofi/overmesh main`.
- OM now strips firmware `>` prompts from remote setting values before displaying/sending them, preventing accidental names such as `> Argus mobile RPTR`.
- `ERR: clock cannot go backwards` is treated as benign for `clock sync`; it means the RPTR clock is already ahead.
- Superseded by `6bd8e5e`: OM updates contact/map state from Manage replies and no longer auto-sends a flood advert after setting changes.
- MC Activity remote advert request rows now use `cmd` wording, making them distinct from actual received advert rows.
- Live note: during the Codex check, RPTR login with `root` timed out, so the name could not be pushed live from OM at that moment.

### 2026-05-16 — Login bugs fixed, T114 reflashed (Session 297 cont. #4)

**Login fix #1 — post-command login failure (`a5bac934`):**
- Root cause: `send_login` uses the local MC radio's internal clock (small, ~seconds since boot); `send_cmd` uses Python `time.time()` (Unix timestamp, ~1.7B). Both updated the shared `ClientInfo.last_timestamp` field used for replay protection. After any command, `last_timestamp` was set to ~1.7B, so all subsequent logins from the MC radio (small timestamp) failed the replay check.
- Fix: added `last_login_ts` field to `ClientInfo` in `ClientACL.h`. `handleLoginReq` now uses `last_login_ts` for login replay tracking instead of sharing `last_timestamp` with commands. Both fields are transient (reset to 0 on reboot).

**Login fix #2 — Login 1 cold-boot timeout (`3486eda6`):**
- Root cause: for a flood login request, T114 sends only ONE packet back — a `PAYLOAD_TYPE_PATH` packet with the login response embedded. If that single packet is lost or collides in transit, Python's 12-second timeout fires even though T114 successfully processed the login (evidence: Command 1 always worked after Login 1 timeout, because T114 had the client in ACL and used the command's PATH response to establish `out_path`).
- Fix: in `onAnonDataRecv`, after sending the PATH packet, also send a staggered (+500ms) plain `PAYLOAD_TYPE_RESPONSE` flood datagram as a backup. If both arrive, receiver's `hasSeen` dedup drops the duplicate cleanly. If PATH is lost, RESPONSE still delivers the login result.
- Live test (2026-05-16): Login 1 PASS at 1.27s, Login 2 PASS at 1.27s — no timeouts.

**Firmware release backup:** `firmware-releases/T114_repeater_bridge_rs232_3486eda6.zip`

### 2026-05-15 — Manual advert timestamps freshened; OM clock sync added

**Root cause/fix:**
- MeshCore advert receivers reject replayed/stale adverts when the signed advert timestamp is not newer than the stored `last_advert_timestamp`.
- A stale RPTR RTC can therefore make a manual `advert` look sent but invisible in OM Map/Sense.
- Firmware now advances the RPTR RTC from the remote command sender timestamp before manual `advert` and `advert.zerohop`.
- Firmware commit pushed: `b91b2788 Freshen manual advert timestamps` → `Slofi/overmesh-RC main`.

**OM-side support:**
- OM commit pushed: `17eaa6d Sync remote collector clock before adverts` → `Slofi/overmesh main`.
- RPTR Manage now has `Sync clock` plus an `Auto-sync` checkbox.
- OM allowlist includes `clock sync`.
- OM automatically sends `clock sync` before remote `advert` / `advert.zerohop`.

**Verification/state:**
- T114 firmware build succeeded for `Heltec_t114_without_display_repeater_bridge_rs232`.
- After physical T114 restart, DFU upload to `/dev/ttyACM2` succeeded and reported `Device programmed`.
- Post-flash admin login with password `root` succeeded through the RPTR Manage API path.
- Live TestBox sent pre-clock-sync and `advert`; the remote command returned `MSG_SENT`, but no new inbound advert was observed from `ce2192c987bc`. Contact `last_advert` remained stale, so the remaining advert visibility issue needs RF-side retest/diagnosis.

### 2026-05-15 — Password persistence fixed; T114 flashed and ready for balcony

**Root cause/fix:**
- Failure mode: nRF52 prefs save deleted `/com_prefs` before writing the replacement. If a reset or write failure happened during any remote setting save, the next boot could fall back to defaults, including admin password `password`.
- Firmware now writes `/com_prefs.tmp`, verifies the full 291-byte prefs file, rotates the previous primary to `/com_prefs.bak`, and restores from backup on boot if primary prefs are missing/truncated.
- Firmware commit pushed: `bdd19478 Harden repeater prefs persistence` → `Slofi/overmesh-RC main`.

**OM-side guardrail:**
- OM now marks remote CLI replies such as `Error: wrong password` as failed commands.
- RC password changes are saved in browser storage only when firmware explicitly replies `password now...`.
- OM commits pushed:
  - `2395006 Fix remote collector password command handling`
  - `2792815 Complete remote collector UI endpoints`

**Flash/password state:**
- T114 flashed successfully on `/dev/ttyACM2`.
- USB ID: `Heltec_HT-n5262_697705043C5A613A`.
- Build target: `Heltec_t114_without_display_repeater_bridge_rs232`.
- Upload result: `Device programmed.`
- Serial admin password set explicitly:
  - Command: `password root`
  - Reply: `password now: root`
- Unit is ready to return to balcony deployment.

### 2026-05-15 — Password security fix, OM RC UI polish (Session 297 cont. #3)

**Password security fix (firmware + OM):**
- `password` command via DM now requires `password <old> <new>` — any authenticated DM client must know current password to change it
- Serial (physical access) keeps single-arg form: `password <new>` — no old password required
- Firmware committed `da2c2e29` → `Slofi/overmesh-RC main`
- OM `changeCollectorPwd` updated to send `password <old> <new>`; blocks if no saved password — `296182e` → `Slofi/overmesh main`

**OM RC collector UI:**
- "Fetch messages" button moved from RPTR Manage to each RC collector row — `fetchCollectorMessages(ck, btn)` uses collector login pattern + SSE burst
- Collector card redesigned: clear sections (Actions / Position / Password) with uppercase labels, current values inline
- Pushed: `ca34ebf` → `Slofi/overmesh main`

**Message store-and-forward (implemented + tested):**
- 20-message ring buffer on T114 flash (`/msg_store`) — stores decrypted channel messages in `onGroupDataRecv()`
- `get messages` command triggers async DM burst delivery (MSGSTORE_START → MSG lines → MSGSTORE_END)
- nRF52 append bug fixed for msg_store and channels files (`_fs->remove()` before write)
- Channel hash mismatch fixed: `_loadChannels` now detects 128-bit vs 256-bit keys correctly
- `set channel` parser fixed: handles spaces in channel names (first/last space split)
- Live test: 3 messages stored and retrieved successfully via OM

### 2026-05-15 — RC delivery hardened, OM polish, RPTR Manage additions (Session 297 cont. #2)

**RC delivery fixes:**
- Debug prints removed from `collector/main.py` `deliver_relay()` — file re-uploaded to RP2040
- Flood routing deduplication: `seen` set added to `_rc_collector_state` in `mesh_mc.py`; each OBS line checked before `save_passive_obs` — flood routing delivers each DM twice, second copy now silently dropped

**OM — Obs count per RC:**
- `count_passive_obs_by_collector()` in `db.py` returns `{collector_id: count}` via `GROUP BY`
- `/api/mc/<rid>/passive_obs/collector_stats` route added
- **Obs count** button per collector row: shows toast + logs to bell panel; toggle in Settings → Notifications

**RPTR Manage additions:**
- **Share location** row: `gps advert none` / `gps advert prefs` — controls whether stored lat/lon is included in adverts; prefills on Read settings; `gps advert` added to allowlist in `mesh_mc.py`
- Path hash prefill bug fixed: `_mcRemoteNormalizePathHash()` was doing `.includes()` string match — `"> 1"` matched `'1'` and returned `'0'`. Fixed to extract digit directly from firmware response
- **Silent mode** button (red): `set repeat off` + silence all adverts + `gps advert none` in one click
- **Resume** button: restores `repeat on`, advert intervals 120/13, `gps advert prefs`

### 2026-05-15 — RC end-to-end live test passed; firmware bridge bug fixed (Session 297 follow-up)

**Live result:**
- T114 connected as `/dev/ttyACM2` (`Heltec_HT-n5262_697705043C5A613A`) and flashed successfully with `Heltec_t114_without_display_repeater`.
- USB serial after flash showed `RC alive`, confirming the patched firmware was running.
- OM login to `Heltec_T114 Repeater` (`ce2192c987bc...`) with test password succeeded as admin.
- `OMCOLLECT` returned `OMCOLLECT_START|RC1|118`; this was the first confirmed proof that the T114 received the RP2040 relay response and forwarded it back to OM.
- OM imported real collector observations as `rc_adv` rows with `collector_id='RC1'`, RSSI/SNR, and full pubkeys.
- User then sent position commands from OM and received `OK`, confirming remote admin replies remained functional after the RC fix.

**Firmware bug found:**
- The original RC firmware wrote `OMCOLLECT` to the RP2040 over hardware UART, and it already had a `RELAY|...` handler in `MyMesh::handleCommand()`.
- However, `examples/simple_repeater/main.cpp` only read command lines from USB `Serial`.
- The RP2040 replied on the T114 hardware UART, but the T114 never read those bytes, so the existing `RELAY|...` handler was unreachable during real operation.
- On Heltec T114 specifically, pins 9/10 are defined as `Serial2` in the variant, while the old RC patch used `Serial1.setPins(9, 10)`. This was fragile and could also conflict with GPS/Serial1 handling.
- Symptom before fix: OM could login and send `OMCOLLECT` (`MSG_SENT`) but saw no `OMCOLLECT_START`, no `OBS`, and no `rc_adv` imports.

**Firmware fix:**
- Added explicit RC UART selection:
  - Heltec T114: `RC_SERIAL = Serial2`, `RX=9`, `TX=10`
  - Other targets: fallback `RC_SERIAL = Serial1`, `RX=9`, `TX=10`
- Replaced collector protocol writes (`OBS|ADV`, `OBS|RX`, `OMCOLLECT`) to use `RC_SERIAL` consistently.
- Added a second line buffer in `main.cpp` that reads from `RC_SERIAL` and passes completed `RELAY|...` lines to `the_mesh.handleCommand(0, ...)`.
- Kept USB `Serial` CLI behavior unchanged for debugging.
- Left the existing `RELAY|...` forwarding logic in `MyMesh.cpp` as the relay-to-DM path.

**RP2040 pacing fix:**
- `collector/main.py` now uses `RELAY_INTERVAL_MS = 3000`.
- `deliver_relay()` waits 3 seconds between each `RELAY|...` line, so the T114 receives and forwards one mesh DM at a time instead of being fed the whole buffer burst immediately.
- This protects the T114 packet queue and keeps RC collection from flooding the mesh.

**OM-side fixes made during the sweep:**
- Collector button sends uppercase `OMCOLLECT` to match firmware's case-sensitive command check.
- `_collectorLogin()` now uses a lightweight `login_only` read path, so Collect no longer waits for a full remote repeater read before sending the command.
- Remote admin allowlist includes `OMCOLLECT` and `password `.
- RC import now stores only identity-bearing `ADV`/`ANON`/`PEER` observations into `passive_obs`; anonymous `RX` short-hash coverage rows are ignored by passive intel.
- Collector timestamps are preserved when plausible Unix timestamps are provided.
- Valid `0.0` coordinates are no longer converted to `None` accidentally.

**Git/GitHub state after closeout:**
- Firmware fix pushed to `Slofi/overmesh-RC` as `c6561981 Fix T114 remote collector UART bridge`.
- OM-side Remote Collector fix pushed to `Slofi/overmesh` as `cf7f141 Fix remote collector import and command flow`.
- Parent RC notes/script repo is separate from the nested firmware fork:
  - Local repo: `/home/slofi/Projects/rc-collector`
  - Branch: `main`
  - Remote: `git@github.com:Slofi/rc-collector.git`
  - Pushed to GitHub on 2026-05-15; branch tracks `origin/main`.
  - Local safety bundle: `/home/slofi/Projects/rc-collector-parent-2026-05-15.bundle`
- OM `secret.key` remains local/untracked and must never be pushed.

### 2026-05-15 — Hardware assembled, OM UI complete, firmware pushed to GitHub (Session 297)

**Hardware unit assembled:**
- T114 v1 + RP2040-PiZero in 100×68×50mm plastic enclosure
- SMA bulkhead through enclosure bottom — antenna points up, box lies flat on lid
- Magnetic solar connector on long side of enclosure
- T114 powered by LiPo via VBAT + solar panel via Solar connector
- RP2040-PiZero powered from T114 3.3V rail (pin 1 on 40-pin header)
- UART wired: T114 GPIO 10 (TX) → RP2040 GP1 (RX); GPIO 9 (RX) → RP2040 GP0 (TX); GND shared
- `main.py` copied to RP2040 flash — runs autonomously on power-up, no USB needed
- T114 display physically removable (unused by `without_display` firmware target)

**OM Remote Collector UI (Session 297):**
- `omcollect` and `password ` added to `_validate_remote_admin_command` allowlist/prefixes in `mesh_mc.py`
- `collectFromNode` replaced with `sendCollectorCommand(pubkeyPre, command, btn)` — uses correct `/api/mc/<rid>/remote/<node>/command` endpoint (RPTR nodes can't be DM'd directly); logs in with stored password before every command if one is saved
- Each collector row now has: Collect + Neighbors buttons, custom command input + Send button
- Collector position row: lat/lon inputs + **Pick on map** (map picker, `'rc-collector'` pick mode) + **Set pos** (sends `set lat`/`set lon` to T114 and saves locally)
- Password row: password input + **Save password** (stores to localStorage per node, used for auto-login before commands) + **Change password** (logs in with old password, sends `password <new>` to T114, updates stored password)
- Node search in Add Collector: type name or pubkey prefix, live dropdown from known MC contacts, click to auto-fill fields
- Signal heatmap: Leaflet.heat layer in Map → Overlays → Data layers; weather-radar style RSSI coverage overlay; toggle persists across refreshes; ↻ refresh button

**Firmware pushed to GitHub:**
- https://github.com/Slofi/overmesh-RC — public repo, 3 RC commits on top of MeshCore main
- Referenced in OM in-app manual under "Remote Collector (RC)" section

### 2026-05-14 — OM collector DM parser implemented (Session 296)
- `db.py`: added `collector_id TEXT`, `collector_lat REAL`, `collector_lon REAL` to `passive_obs` table
- Migration via try/except ALTER TABLE — works on existing DBs without data loss
- `save_passive_obs` updated to accept and store the three new collector params
- `mesh_mc.py`: `_rc_collector_state` dict tracks in-flight sessions per (config_id, sender_prefix)
- `_get_collector_latlon()` resolves collector position from live contacts (adv_lat/adv_lon)
- `_handle_rc_collector_line()` parses incoming relay lines:
  - `OMCOLLECT_START|RC1|N` → log session start, store collector_id
  - `OBS|ADV|<pubkey>|<rssi>|<snr>|<ts>` → save to `passive_obs` with `obs_type='rc_adv'`
  - `OBS|RX|<hash4>|<rssi>|<snr>|<ts>` → save with `obs_type='rc_rx'`
  - `OMCOLLECT_END` → clear session state, log completion
- `on_dm` hook: fires handler in background thread when DM text starts with `OMCOLLECT_START|` or `OBS|` or equals `OMCOLLECT_END`
- All passive_obs tests pass (5/5); 2 pre-existing unrelated MT failures unchanged
- OM committed `8ff4913`
- **Next:** wire T114 GPIO 10/9 → RP2040 GP1/GP0 + GND, then end-to-end test

### 2026-05-14 — Serial1 hardware UART output added (Session 296)
- `main.cpp` setup: `Serial1.setPins(9, 10); Serial1.begin(115200);` — GPIO 9 (RX), GPIO 10 (TX)
- All RC-specific output (OBS|ADV, OBS|RX, OMCOLLECT trigger) now mirrored to Serial1
- USB Serial preserved for debugging; RP2040 reads from Serial1 hardware UART
- GPIO 9/10 confirmed from RS232 bridge variant in firmware repo; T114 v1 = v2 physically
- Firmware committed `8ed43a65`, built clean, flashed to T114 — confirmed heartbeat on USB serial
- Superseded on 2026-05-15: Heltec T114 now uses explicit `RC_SERIAL = Serial2` on GPIO 9/10 and reads RP2040 `RELAY|...` replies from that UART.
- **Next:** wire T114 GPIO 10 (TX) → RP2040 GP1, GPIO 9 (RX) → RP2040 GP0, GND → GND

### 2026-05-14 — OMCOLLECT DM delivery implemented (Session 296)
- T114 firmware patched: `OmcollectCtx` struct stores requester identity/secret/path when OMCOLLECT DM arrives
- `onPeerDataRecv` intercepts "OMCOLLECT" command, writes `OMCOLLECT\n` to serial instead of replying directly
- `handleCommand` handles `RELAY|<line>` from RP2040: creates encrypted TXT_MSG DM per line, floods or sends direct to original requester; clears context on `RELAY|OMCOLLECT_END`
- `collector/main.py` updated: `deliver_relay(uart)` sends `RELAY|OMCOLLECT_START|RC1|N\r` + one `RELAY|OBS|...\r` per entry + `RELAY|OMCOLLECT_END\r`, 250ms between sends for rate limiting
- Dual-direction serial protocol fully documented in file header
- Firmware committed `a1fde994`, collector committed `970d98f`
- **Next:** rebuild firmware (`pio run ... --target upload`) → reflash T114 → wire T114 hardware UART to RP2040-PiZero GP0/GP1

### 2026-05-14 — Collector script written (Session 296)
- `collector/main.py` written for RP2040-PiZero (MicroPython)
- UART0 on GP0/GP1 @ 115200 baud connected to T114 hardware UART
- Parses OBS|ADV (full pubkey) and OBS|RX (4-byte hash) lines
- Ring buffer: 200 entries, drops oldest when full, tracks stats (adv/rx/dropped/parse_err)
- 60s periodic stats print for diagnostics

### 2026-05-14 — Firmware patch complete, serial output confirmed (Session 296)
- PlatformIO + VS Code installed on TestBox
- MeshCore cloned to `firmware/`, built clean for `Heltec_t114_without_display_repeater`
- RC patch written and tested: OBS|ADV fires on advert reception (full pubkey + RSSI/SNR), OBS|RX fires on all non-advert packets (4-byte packet hash + RSSI/SNR)
- Startup message + 5s heartbeat added for serial diagnostics
- T114 v1 flashed, serial confirmed working, OBS|ADV output verified with live MC node
- Committed as `fd58e5f2` in local firmware repo
- **Next:** rebuild firmware and reflash T114 with full OMCOLLECT delivery patch

### 2026-05-14 — Scope expanded + hardware confirmed (Session 296)
- T114 v1 confirmed as primary hardware target (spare, MC-compatible, nRF52840 + HT-RA62)
- RP2040-PiZero confirmed as off-grid collector; Pi Pico 2W as urban WiFi variant
- Coverage mapping added as parallel data stream alongside RC intel — same hardware, same firmware, same serial protocol, additional OBS|RX entry type
- Serial protocol updated: ADV/ANON/PEER (identity-bearing) + RX (coverage, short hash only)
- OM to import into two tables: `passive_obs` (intel) + `coverage_obs` (coverage)
- Status changed to Active — SW development starting

### 2026-05-07 — Project created (Session 289)
- Spawned from OverMesh passive collection investigation
- Firmware limitation confirmed: USB companion firmware does not push 0x88 LOG_DATA events; RPTR firmware is the right target
- Patch scope defined: adverts + anon requests + known peers patchable; relayed encrypted traffic not generically possible (no pubkey at `logRx()`)
- Codex researched RPTR source, confirmed `onAdvertRecv()` as primary patch point
- Near-term path: implement `Remote Neighbors Pull` in OM first (no firmware needed), then build firmware patch, then RP2040 collector
