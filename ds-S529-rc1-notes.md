# S529 / RC-1 — port the Overmesh-RC repeater fork from MeshCore 1.15 to repeater-v1.18.0

Date: 2026-12-01. Branch: `rc-on-1.18` in `/home/slofi/src/rc-fw`, based on tag
`repeater-v1.18.0` = 81dbae59. Fork head ported from: `aa75a692` (what Argus runs,
22 commits on top of merge-base 910b1bee = room-server-v1.15.0-10-g910b1bee).

Nothing was pushed, flashed or opened on a serial port.

## Per-commit decisions

| # | fork commit | subject | decision on 1.18 | new commit |
|---|-------------|---------|------------------|------------|
| 1 | fd58e5f2 | OBS\|ADV + OBS\|RX serial output, RC heartbeat | **ADAPTED** | 25b30657 |
| 2 | a1fde994 | OMCOLLECT DM relay via RP2040 | **ADAPTED** | 038a32c1 |
| 3 | 8ed43a65 | Serial1 output for RP2040 | **DROPPED / folded into #5** | (in d0e769bf) |
| 4 | 8ec8c207 | Overmesh-RC README | **ADAPTED** | 27cee836 |
| 5 | c6561981 | Fix T114 collector UART bridge (RC_SERIAL) | **KEPT (+#3 folded)** | d0e769bf |
| 6 | c316de3f | Channel management for RPTR | **KEPT** | d1db4214 |
| 7 | 0f4aa535 | CI fix (`_b64_decode`, `get channels` placement) | **KEPT** | 26698779 |
| 8 | f589efd5 | platform-safe open modes in _loadChannels/_saveChannels | **KEPT** | 864d9a3e |
| 9 | ee0678a3 | guard RC UART code with HELTEC_T114 | **DROPPED (already the form used)** | — |
| 10 | 96759318 | `set channel` space separator | **DROPPED (superseded by #11)** | — |
| 11 | 8f34cb51 | `set channel` name may contain spaces | **KEPT** | 557f952e |
| 12 | 9026b9da | MSGSTORE store-and-forward | **ADAPTED** | 02e52b41 |
| 13 | f49135d7 | channel persistence + hash length on load | **KEPT** | 9bc9b5ec |
| 14 | da2c2e29 | require old password for DM password change | **ADAPTED** | eb7a7ce9 |
| 15 | bdd19478 | harden repeater prefs persistence | **ADAPTED (rewritten on JSON)** | f2da89d0 |
| 16 | b91b2788 | freshen manual advert timestamps (bump RTC) | **DROPPED (superseded by #19)** | — |
| 17 | a5bac934 | separate login/cmd timestamp tracking | **KEPT** | 111cdd8f |
| 18 | 3486eda6 | backup RESPONSE after PATH for flood logins | **ADAPTED** | 37f75764 |
| 19 | 3b54cfda | advert timestamp without moving RTC + stale repeated logins | **KEPT** | 38dc72f0 |
| 20 | 705e0ac2 | node name + GPS in OBS\|ADV | **KEPT** | 5128f3cb |
| 21 | 0b7734c0 | OMCOUNT | **KEPT** | e9e3a5ed |
| 22 | aa75a692 | harden relay handling (flood CLI replies + line reader) | **KEPT** | 75f72851 |

Extra commit: ff057d38 — `FIRMWARE_VERSION` default becomes `v1.18.0-rc1`.

### Why each ADAPTED / DROPPED

1. **fd58e5f2 — ADAPTED.** Same OBS| lines and heartbeat. 1.18 rewrote the USB CLI
   reader in `examples/simple_repeater/main.cpp` (buffer clamping + "buffer full =
   completed line"); the fork's overflow-discard reader arrives with #22 instead.
   Heartbeat kept inside `#if defined(HELTEC_T114)` as in the fork's final state.
2. **a1fde994 — ADAPTED.** RELAY| handler and OmcollectCtx unchanged; the relay DM
   used `sendFlood(pkt, CLI_REPLY_DELAY_MILLIS, 0)` (unscoped) — on 1.18 unscoped
   floods are dropped when `flood.max.unscoped == 0`
   (`examples/simple_repeater/MyMesh.cpp:434-443` `allowPacketForward`) and the reply
   helpers are scope-aware (`MyMesh::sendFloodReply`, MyMesh.cpp:413-432), so it is
   now `sendFloodScoped(default_scope, pkt, delay, path_hash_mode+1)`.
3. **8ed43a65 — DROPPED as a standalone commit.** It set `Serial1` to pins 9/10; #5
   immediately replaced every `Serial1` with `RC_SERIAL` (= `Serial2`, pins 9/10 on
   HELTEC_T114). An intermediate commit with the wrong UART object would never be
   flashed; its content is in d0e769bf.
4. **8ec8c207 — ADAPTED.** RC README kept (it documents the fork, upstream README is
   generic). Build command updated to `Heltec_t114_without_display_repeater_bridge_rs232`
   and the 1.18 base is named.
5. **c6561981 — KEPT.** `RC_SERIAL`/`rc_command`/`readCommandLine()` + the relay read
   loop in `main.cpp`. Note: on this env `RC_SERIAL` is `Serial2` — the *same* UART the
   `WITH_RS232_BRIDGE=Serial2` bridge uses (pins 9/10, `variants/heltec_t114/platformio.ini:62-76`),
   exactly as on the 1.15 fork, so collector output and bridge frames still interleave.
6. **c316de3f — KEPT.** 1.18's repeater still derives `mesh::Mesh`, not `BaseChatMesh`
   (`examples/simple_repeater/MyMesh.h:83`), and has no channel table: `MAX_GROUP_CHANNELS`
   only exists for companion/room-server. So this is a real feature, not a duplicate.
   Bonus: 1.18 does call `searchChannelsByHash()` / `onGroupDataRecv()` from the core
   (`src/Mesh.cpp:237`, `src/Mesh.h:153-161`), so the override now actually receives
   decrypted group traffic (it was mostly dormant in 1.15).
9. **ee0678a3 — DROPPED.** The `#ifdef HELTEC_T114` guards it adds are how the code was
   written directly in d0e769bf (macro block, `setPins/begin`, heartbeat, UART read loop).
10. **96759318 — DROPPED.** It only changed `parseTextParts(..., ' ')`; #11 replaces that
    code with a `strchr`/`strrchr` split, so keeping it would be dead code.
12. **9026b9da — ADAPTED.** Same ring buffer, `/msg_store`, MsgFetchCtx pacing. Flood
    DMs switched to `sendFloodScoped(default_scope, ...)` for the same reason as #2.
14. **da2c2e29 — ADAPTED.** Two-arg `password <old> <new>` for DM sessions kept; the
    reply echo now uses 1.18's bounded `StrHelper::strncpy(&reply[14], ...)` form
    (CommonCLI.cpp:267-272 in 1.18) instead of `sprintf("%s")` on a `char[16]` password
    that is not guaranteed NUL-terminated.
15. **bdd19478 — ADAPTED, rewritten.** The 1.15 hardening protected the raw 291-byte
    binary `/com_prefs` (`tmp` + `.bak` + size check). 1.18 stores prefs as JSON in
    `/prefs.json` through `ConfigSerializer` (CommonCLI.cpp:30-47 load, 143-158 save
    upstream), so the same guarantees are re-implemented on the new format:
    `/prefs.json.tmp` → verify `saveSerial()` return + size → rotate `.bak` → rename;
    on load: primary → `.bak` → legacy `/com_prefs` → `/com_prefs.bak` → `/node_prefs`
    (one-time migration to JSON). See R3 below.
16. **b91b2788 — DROPPED.** It "freshened" manual adverts by pushing the node RTC
    forward (`setCurrentTime(sender_timestamp+1)`). #19 replaces that with
    `createAdvertAt()`/`sendSelfAdvertisementAt()`, which uses a separate emitted
    timestamp and does not move the clock — the reason 16 existed (new name in the
    advert) is preserved and the clock side effect is gone.
18. **3486eda6 — ADAPTED.** 1.18 routes the anon/login reply through
    `mesh::chooseReplyRoute()` (MyMesh.cpp:600-620) and returns early on
    `REPLY_ROUTE_PATH_RETURN`; the backup RESPONSE is emitted inside that branch,
    staggered +500 ms, before the `return`.
17. **a5bac934 — KEPT.** `ClientInfo::last_login_ts` is a transient field, not part of
    `s_contacts` (`src/helpers/ClientACL.cpp:32-38,66-72`), so no ACL format break.
    The `putClient() == NULL` guard is still needed in 1.18.
19. **3b54cfda — KEPT.** 1.18 still builds adverts from the RTC only
    (`src/Mesh.cpp:405` in 1.18 calls `createAdvertAt(id, _rtc->getCurrentTime(), ...)`)
    and still rejects a repeated login with a stale timestamp
    (`handleLoginReq`), so both fixes remain necessary.
20/21/22 — KEPT unchanged apart from #22's context: 1.18's `onPeerDataRecv` CLI reply
    block is the same shape, and `readCommandLine()` simply replaces 1.18's inline
    reader.

## Upstream-vs-fork duplication checks (nothing kept twice)

- **Channels:** 1.18 has no channel storage for the repeater (only
  `BaseChatMesh`, used by companion/room-server). Fork table kept; core hook is
  `Mesh::searchChannelsByHash`/`onGroupDataRecv` (src/Mesh.cpp:237, Mesh.h:153).
- **Store-and-forward:** nothing named store/msgstore/queue for channel text in 1.18
  (`rg -i msgstore|store.*forward src examples/simple_repeater` → only this fork).
  Companion `OFFLINE_QUEUE_SIZE` is a different mechanism, not present in the repeater.
- **Prefs persistence:** one writer only (`CommonCLI::savePrefs`), now JSON + tmp/bak.
- **Login timestamps:** 1.18 has `last_timestamp` only; the fork adds `last_login_ts`
  used *only* by `handleLoginReq`; command replay guard untouched.
- **Advert timestamp:** one path — `createAdvertAt()`; `createAdvert()` now delegates
  to it, so no second advert builder.

## R2 — build

    /home/slofi/.platformio/penv/bin/pio run -e Heltec_t114_without_display_repeater_bridge_rs232
    -> SUCCESS, exit 0 (first run 285 s incl. nRF52 toolchain download, incremental 18 s)

Artifacts (`.pio/build/Heltec_t114_without_display_repeater_bridge_rs232/`):

| file | size |
|------|------|
| `firmware.zip` (nrfutil DFU package: manifest.json + firmware.dat + firmware.bin) | 376,359 B |
| `firmware.hex` | 1,056,414 B (binary payload 375,556 B) |
| `firmware.elf` | 578,056 B |

Flash use 375,556 B (text 373,800 + data 1,756) / 815,104 (46.1 %), RAM 43,004 B / 235,520 (18.3 %).

Version: `ver` replies `"<FIRMWARE_VERSION> (Build: <FIRMWARE_BUILD_DATE>)"`
(CommonCLI.cpp:372-373), with both macros defaulting in
`examples/simple_repeater/MyMesh.h:109-117`. The fork did **not** carry a version
marker on 1.15 (`v1.15.0`), so one was added here:
`FIRMWARE_VERSION = "v1.18.0-rc1"`, `FIRMWARE_BUILD_DATE = "01 Dec 2026"`.
So the image reports `v1.18.0-rc1 (Build: 01 Dec 2026)`; still overridable with
`-D FIRMWARE_VERSION=...` as before. Verified in the built image:
`strings firmware.bin` → `v1.18.0-rc1`, `01 Dec 2026`, `OBS|ADV|`, `RC alive | uptime=%lus`,
`OMCOLLECT`, `MSGSTORE_END`.

## R3 — flash-resident settings across the 1.15 → 1.18 flash

**Prefs format changed upstream: binary `/com_prefs` → JSON `/prefs.json`.**

(Line numbers below are on branch `rc-on-1.18`; ones marked "upstream 1.18" refer to tag
`repeater-v1.18.0` before this port added lines.)

- 1.15 (`910b1bee`) wrote a 291-byte raw struct to `/com_prefs`
  (base CommonCLI::savePrefs; the fork added tmp+bak: `/com_prefs.tmp` → rename,
  `/com_prefs.bak`, size check 291).
- 1.18 (`81dbae59`) loads `/prefs.json` via `NodePrefs::loadSerial` /
  `ConfigSerializer` (CommonCLI.cpp:30-47) and only falls back to the legacy binary
  reader `/com_prefs` (`loadPrefsInt`, CommonCLI.cpp:41-46 / 49-141).

**Migration is therefore automatic but only one-way, and only if `/prefs.json` is
absent.** `loadPrefsInt` reads exactly the same byte order as 1.15
(`airtime_factor@0 … owner_info@170, rx_boosted_gain@290`, CommonCLI.cpp:96-150) and
then reads 4 extra bytes 291-294 (`flood_max_unscoped`, `flood_max_advert`,
`radio_fem_rxgain`, `cad_enabled`, CommonCLI.cpp:151-154) that do not exist in a 1.15
file — they keep their in-RAM defaults (64 / 8 / 0 / 0), which is correct. After the
legacy load 1.18 immediately calls `savePrefs()` → JSON. `/com_prefs` is deliberately
**not** deleted (upstream has the `fs->remove` commented out), so it stays as a
fallback copy.

Port-specific hardening on top (commit f2da89d0): `loadPrefsFile()` (CommonCLI.cpp:50-71)
tries `/prefs.json`, then `/prefs.json.bak`, then `/com_prefs`, then `/com_prefs.bak`,
then `/node_prefs`; `savePrefs()` (CommonCLI.cpp:190-223) writes `.tmp`, validates it
(parse into a throwaway `NodePrefs` + size ≥ 2), rotates `.bak`, renames into place.
So a power loss mid-write can no longer wipe the settings, which matters because Argus
is solar/battery powered.

What survives the 1.15 → 1.18 flash of this image:

| item | file | verdict |
|------|------|---------|
| identity / keys | `/_main.id` via `IdentityStore(InternalFS, "")` (main.cpp:90, 103) | **survives** — same file name and same 64-byte `writeTo` format, `IdentityStore` unchanged; Argus keeps the same pubkey |
| name, admin/guest password, lat/lon, owner info, advert intervals, radio (freq/bw/sf/cr/tx), rx/tx delays, path hash mode, loop detect, flood max*, bridge* , powersaving, gps*, adc multiplier, rx boosted gain | `/com_prefs` → `/prefs.json` | **migrated** via the legacy reader above. Caveat: `discovery_mod_timestamp` is *not* in 1.18's `NodePrefs::structure()` (CommonCLI.h:209-226) so it resets to 0 — only effect: the node answers `discover` requests that carry a `since` filter less eagerly until the next `region save` sets it (CommonCLI.cpp:1026) |
| ACL / OM login entries | `/s_contacts` | **survives** — ClientACL serialises explicit fields (ClientACL.cpp:32-38, 66-72); the added transient `last_login_ts` is not persisted, so no format break |
| channel table | `/rptr_channels` (8 × 68 B) | **survives** — untouched fork format, name unchanged; hashes are recomputed on load (MyMesh.cpp:_loadChannels) |
| MSGSTORE ring | `/msg_store` | **survives** — untouched fork format |
| regions / scopes | `/regions2` | **survives** — same file name and layout on both versions (RegionMap.cpp:73,120) |
| filesystem itself | InternalFS (CustomLFS + Adafruit LittleFS) | **not re-formatted**; `InternalFS.begin()` only mounts. CustomLFS is pinned `#0.2.3` and keeps `library.json: "version": "0.2.1", "version is frozen at 0.2.1 to maintain compatibility"`, i.e. on-flash layout unchanged even though the Adafruit core moved from 1.10700.0 to the meshcore fork |

Nothing is reset or erased by the flash itself; the only lossy field is
`discovery_mod_timestamp`.

## R4 — the remote `advert` CLI path on 1.18

Path (1.18 + this port), remote over the air:

1. `Mesh::onGroupDataRecv`? No — TXT_MSG → `MyMesh::onPeerDataRecv`
   (examples/simple_repeater/MyMesh.cpp). Gate: `sender_timestamp >= client->last_timestamp`
   (MyMesh.cpp:786), then `handleCommand(sender_timestamp, command, reply)`
   (MyMesh.cpp:848).
2. `MyMesh::handleCommand` (MyMesh.cpp:1330) → falls through to
   `_cli.handleCommand` (MyMesh.cpp:1442).
3. `CommonCLI::handleCommand` first offers the command to
   `_prefs->getRadioPrefs()->handleCommand()` (CommonCLI.cpp:246) and
   `_board->handleCommand()` (CommonCLI.cpp:251) — both only match their own keys, so
   `advert` passes through (default board hook returns false, MeshCore.h:88).
4. `advert.zerohop` / `advert` → `sendSelfAdvertisementAt(1500, …)`
   (CommonCLI.cpp:264-279) → `MyMesh::sendSelfAdvertisementAt` (MyMesh.cpp:1165) →
   `createSelfAdvert(ts)` → `Mesh::createAdvertAt` (src/Mesh.cpp:408), which
   **signs** the advert (`id.sign(...)`, src/Mesh.cpp:437 → `ed25519_sign`,
   src/Identity.cpp:151-153) and queues it: flood via `sendFloodScoped(default_scope)`
   or zerohop via `sendZeroHop`.
5. The CLI reply is built in `onPeerDataRecv` after `handleCommand` and queued with
   `CLI_REPLY_DELAY_MILLIS` = 600 ms (MyMesh.cpp:83, 861-866), via
   `sendFloodReply` when `packet->isRouteFlood()` or no out_path (MyMesh.cpp:862), else `sendDirect`.

What differs from 1.15 in this path:

- Reply routing is scope aware: 1.18 replies with `sendFloodReply`
  (MyMesh.cpp:458-477, `mesh::chooseReplyScope`) instead of a plain `sendFlood`;
  1.15 base already had `sendFloodReply`, so this is not new.
- 1.18 accepts `TXT_TYPE_CLI_COMMAND` in addition to PLAIN/CLI_DATA
  (MyMesh.cpp:783-785, fork reply route at 862) — OM is unaffected.
- 1.18 adds the CLI prefix strip (`"xx|"`, MyMesh.cpp:1349-1353) and the
  `advert.zerohop` trailing-character guard (CommonCLI.cpp:256) — no effect on OM.
- The advert itself: 1.15 built it from the RTC inside `createAdvert`; the fork's
  `createAdvertAt()` passes a dedicated timestamp and does not move the clock
  (CommonCLI.cpp:258-268). 1.18 still needed this fix (it is kept in 38dc72f0).
- The two queued TX (reply @600 ms, advert @1500 ms) are **not** a freeze mechanism:
  `Dispatcher::checkSend` (src/Dispatcher.cpp) is byte-for-byte the same as 1.15 and
  serialises by priority with `StaticPoolPacketManager(32)`; a queued packet just
  waits. Same for the fork's +500 ms backup RESPONSE — it exists only on the login
  path (MyMesh.cpp:664-668) and adds one datagram.

The one 1.15 → 1.18 difference *around* this path that can explain the freeze is
crypto stack, not queueing:

- 1.15 verified **every received** advert with software Ed25519. 1.18's own comment
  says that path needs ~3 KB of stack "which can overflow the Adafruit core's 4 KB
  loop task stack from the advert receive path" (src/Identity.cpp:24-28). The core's
  loop task is `LOOP_STACK_SZ (256*4)` words = 4 KB
  (`framework-arduinoadafruitnrf52/cores/nRF5/main.cpp`).
- 1.18 turns on `USE_CC310_HW_CRYPTO=1` for **all** nRF52 builds
  (platformio.ini:95), so `Identity::verify` uses the CryptoCell CC310 with a static
  workspace and ~600-700 B stack. Confirmed in this image: `CRYS_ECEDW_Verify` is
  linked, `ed25519_verify` is not; `ed25519_sign` still is (our own advert signing is
  unchanged software).
- Why this matches the symptom: a **remote** `advert` is a *flood* advert, so every
  neighbour rebroadcasts it and Argus receives a burst of adverts (including its own)
  right after the command; each one is verified deep inside the RX dispatch
  (`Dispatcher::loop → checkRecv → Mesh::onRecvPacket → onAdvertRecv`). A **local**
  `advert.zerohop` is zero-hop and produces no such burst — which is exactly the
  asymmetry observed. A stack overflow there kills the loop task, so the USB CLI and
  the 5 s heartbeat die together and only a power cycle recovers.

So: nothing in `advert` command handling changed in a freeze-relevant way, but 1.18
does change the crypto underneath the *advert receive* burst that the command causes.
That is a hypothesis, not proof — a remote flood advert in a quiet mesh produces only
a few verifications.


## What only Argus on the air can prove

Everything above is static reading + one build. These can only be settled by flashing
Argus and watching it:

1. **Whether the hang is gone.** The freeze must be re-run exactly as reproduced
   (remote `advert` from OM at 14:00:01, then wait >30 s) and the 5 s
   `RC alive | uptime=` heartbeat must keep coming on USB. The stack/crypto theory in
   R4 is the best available explanation, but a remote flood advert in a quiet mesh only
   causes a handful of verifications, so it may not be the whole story.
2. **Whether the node kept its identity and settings** across the 1.15 → 1.18 flash:
   same pubkey on the air, OM still logs in with the stored password, same name/lat/lon/
   radio, `get channels` still lists the configured channels, `get messages` still
   answers `MSGSTORE_START|n` with the stored backlog, and `ver` reports
   `v1.18.0-rc1 (Build: 01 Dec 2026)`.
3. **Whether the collector link still works on the shared Serial2**: OBS|ADV/OBS|RX
   lines arriving at the RP2040 (and OM importing `rc_adv` rows), plus
   `OMCOLLECT` / `OMCOUNT` round-trips. Both the RS232 bridge and RC_SERIAL write to
   `Serial2` at `bridge_baud` (bridge.begin() re-begins the port, bridge prefs default
   115200) — a non-115200 saved `bridge_baud` would break the collector link, exactly
   as it would have on 1.15.
4. **Whether the login fixes still behave.** a5bac934/3486eda6/3b54cfda were written
   against the 1.15 login flow; 1.18 restructured the reply routing
   (`mesh::chooseReplyRoute`), so "Login 1 timeout" and "repeated login after a command"
   need a real OM login sequence to confirm.
5. **If it still freezes**: the next step is a debug build
   (`-D MESH_DEBUG=1`, and ideally a HardFault handler that prints PC/LR plus a
   `uxTaskGetStackHighWaterMark` print in the heartbeat) to see whether it is a stack
   overflow in `ed25519_sign`/`createAdvert` inside the RX dispatch — the send side is
   still software Ed25519 in 1.18 (only verify moved to CC310, see `nm` on the image).

## How this branch was checked

- 20 commits on `rc-on-1.18`; `git status` clean; nothing pushed.
- `pio run -e Heltec_t114_without_display_repeater_bridge_rs232` → exit 0.
- `arm-none-eabi-nm firmware.elf` → `CRYS_ECEDW_Verify` present, `ed25519_verify`
  absent, `ed25519_sign` present (CC310 verify on, software sign as upstream).
- `strings firmware.bin` → `v1.18.0-rc1`, `01 Dec 2026`, `OBS|ADV|`, `RC alive`,
  `OMCOLLECT`, `MSGSTORE_*`.
