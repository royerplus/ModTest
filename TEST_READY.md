# TEST_READY — Shattered Pixel Dungeon Bedrock 1.26.60.5 (Phase 1: Sewers Complete)

> **Release Date:** 2026-12-03  
> **Upstream Source:** `00-Evan/shattered-pixel-dungeon` `v4.0.3` (GPLv3 verbatim — **ZERO content cut**)  
> **Target Runtime:** Minecraft Bedrock Edition `1.26.60.5+` (`@minecraft/server@2.11.0`, `@minecraft/server-ui@2.3.0`, **ZERO experimental toggles**, **ZERO `@minecraft/server-graphics`**)  
> **Empirical Server Verification:** Bedrock Dedicated Server `1.26.65.1` (`PASS`, `0` errors, `Quit=True`)  
> **Status:** **PHASE 1 (`F01`–`F25`) 100 % COMPLETE & VERIFIED — READY FOR USER PLAYTEST BEFORE PHASE 2 (PRISON)**

---

## 1. Automated Verification Scorecard

| Suite / Gate | Command | Result | Details |
|---|---|---|---|
| **TypeScript Strict Check** | `tsc --noEmit -p tsconfig.base.json` | **PASS (0 errors)** | Covers `packages/shared`, `packages/spd-core`, `packages/bedrock-adapter`, `tools/`, and all 18 `tests/e2e/tier*` suites. |
| **Unit & 500-Seed Fuzz Suite** | `node tools/run-scripts.mjs test:unit` | **105 / 105 PASS** | 20 suites (`0` fail, `0` skipped), including 500-seed / 2,500-floor Sewers BFS reachability fuzz and early-execution `World::getDimension` regression check. |
| **Opaque-Box E2E Suite (Tiers 1–4)** | `node tools/run-scripts.mjs test:e2e` | **267 / 267 PASS** | 18 suites (`0` fail, `0` skipped, ~4.3 s): `115` Tier 1 + `115` Tier 2 + `25` Tier 3 + `12` Tier 4 (`S01`–`S12`). |
| **Combined Automated Tests** | `test:unit` + `test:e2e` | **372 / 372 PASS** | 100 % deterministic, zero skipped/todo tests. |
| **Strict Pack Validator** | `node tools/run-scripts.mjs validate` | **PASS (0 errors)** | `19` BP blocks, `14` block geos, `33` BP/RP entities/geos/RCs, `102` `.ogg` audio files (`31` music + `67` SFX + `3` UI + silent), `8` particles, `5` fogs, `43` UI/splash PNGs, `3` custom JSON UI files, `main.js` (`3,199,030` bytes). |
| **Deterministic `.mcaddon` Bundler** | `node tools/run-scripts.mjs pack` (×2) | **PASS (Byte-Identical)** | Double-pass SHA-256 identical: `DC33C732959BD06DDAB94A0EE791F8E4A6EF83663AAC8A16C7133FD6B597CA36` (`27.57 MiB` = `28,908,679` bytes; `SPD_BP.mcpack` `0.80 MiB` / 63 files, `SPD_RP.mcpack` `26.77 MiB` / 457 files). |
| **Real BDS `1.26.65.1` Smoke Test** | `python tools/bds_smoke_test.py` | **PASS (0 errors)** | `mode: GAME_RUNTIME_M4`, `19/19` blocks placed, `33/33` entities spawned, `102` server sound defs (`31` music), `TextPrimitive=True`, `sessionRoundTripOk=True` (all 6 classes), 4 locales (`es`/`en`/`pt`/`fr`), `Quit=True`, `0` lingering `bedrock_server.exe` processes. |

---

## 2. E2E Feature Coverage Matrix (`F01`–`F25`, `TEST_INFRA.md` §3.2 & §5)

| Tier | Files | Tests | Feature / Scenario Coverage |
|---|---:|---:|---|
| **Tier 1 — Feature Acceptance** | 5 | **115** | Exactly **5 tests per feature** across all 23 features `F01`–`F23` (`NONE` under 5). |
| **Tier 2 — Boundary & Negative** | 5 | **115** | Exactly **5 tests per feature** across all 23 features `F01`–`F23` (`NONE` under 5). |
| **Tier 3 — Cross-Feature Pairwise** | 5 | **25** | 25 pairwise interactions (`F20×F06`, `F20×F14`, `F20×F17`, `F22×F06`, `F21×F17`, `F19×F10`, `F09×F15`, `F12×F15`, `F13×F12`, `F11×F12`, `F09×F16`, `F11×F04`, `F11×F21`, `F11×F22`, `F10×F14`, `F04×F14`, `F18×F14`, `F21×F18`, `F10×F18`, `F13×F22`, `F13×F17`, `F13×F21`, `F01×F07`, `F08×F23`). |
| **Tier 4 — Full Playthrough Scenarios** | 3 | **12** | `S01`–`S06` (all 6 playable Hero classes: Warrior, Mage, Rogue, Huntress, Duelist, Cleric), `S07` (Full Sewers Depths 1–5 + Sad Ghost + Goo Boss + live locale swap), `S08` (Chasm `0.2s` guard + 64-tick fall + WeakFloor→PitRoom + Feather Fall), `S09` (Depth 5 Secret Rat King Room), `S10` (Narrow-Corridor World-Space UI + Disconnect/Rejoin Recovery), `S11` (`.mcaddon` Release Archive & GPLv3/Audio Audit), `S12` (Full Cross-Pack Asset Walk). |
| **Total E2E** | **18** | **267** | **100 % PASS (`0` failures, `0` skips)** |

---

## 3. Tier 5 Adversarial Defects Discovered & Fixed in Product Code

Running real BDS `1.26.65.1` execution and strict opaque-box E2E tests surfaced **2 genuine product defects**, both fixed at the root cause and permanently guarded by regression tests:

1. **BDS `1.26.65.1` Early-Execution Crash (`World::getDimension`)**:
   - *Symptom:* Calling `world.getDimension('overworld')` inside `GameRuntimeController` construction during module load triggered `ReferenceError: Native function [World::getDimension] cannot be used in early execution`.
   - *Fix:* Converted all 7 `packages/bedrock-adapter` controllers to lazy `private get dimension()` getters and deferred `suppressWorldLocatorBar` to `system.runTimeout(..., 1)`. Verified `0` errors on real BDS `1.26.65.1` + permanent unit regression test (`runtime-integration.test.ts`).
2. **Localized UI Key Alignment (`mod.*` vs `mod.ui.*`)**:
   - *Symptom:* Tier 1/3/4 E2E caught `lobby-menus.ts`, `dungeon-windows.ts`, and `game-runtime-controller.ts` looking up non-existent `mod.ui.*` i18n keys instead of the localized 4-language `mod.*` keys compiled by `build_i18n.py` (`mod.title.language`, `mod.lang.title`, `mod.lang.back`, `mod.hero_select.*`, `mod.window.*`, `mod.hud.*`, `mod.about.*`, `mod.chasm.title`).
   - *Fix:* Aligned all 3 runtime modules to the canonical localized `mod.*` keys across `es`, `en`, `pt`, and `fr`, rebuilt `packs/behavior_pack/scripts/main.js`, re-packed `dist/ShatteredPixelDungeon_Bedrock.mcaddon`, and re-verified on real BDS `1.26.65.1`.

---

## 4. Zero-Cut Original Content Inventory

- **Audio (`102` Ogg Vorbis I files, `18.31 MiB`):** ALL **31** original SPD music tracks (`theme_1..2`, `sewers_1..3`, `sewers_boss`, `prison_1..3`, `prison_boss`, `caves_1..3`, `caves_boss`, `caves_boss_finale`, `city_1..3`, `city_boss`, `city_boss_finale`, `halls_1..3`, `halls_boss`, `halls_boss_finale`, `surface`, `theme_finale`, etc.) + ALL **67** original SPD SFX + `spd.ui.open`, `spd.ui.close`, `spd.ui.hover`, `spd.silent`.
- **Hero Classes (`6 / 6`):** Warrior (`WornShortsword` + `BrokenSeal`), Mage (`MagesStaff`), Rogue (`Dagger` + `CloakOfShadows`), Huntress (`Gloves` + `SpiritBow` + `FURROWED_GRASS`), Duelist (`Rapier` Lunge), Cleric (`Cudgel` + `HolyTome` Tier-1 spells).
- **Sewers Chapter (`Depths 1–5`):** All 14 Sewers enemies + Sad Ghost NPC quest + Secret Rat King room + Goo Boss (`100 HP`, water healing, 2-turn telegraphed Pump-Up AoE, locked stairs grate), guaranteed chapter drops (`2` PoS, `3` SoU, `1` Arcane Stylus, Alchemy Lab on 3–4, Sad Ghost on 2–4).
- **Localization (`4` languages, `5,088` keys each):** Spanish (`es`, default), English (`en`), Portuguese (`pt`), French (`fr`) with live hot-swap in Lobby & Dungeon.
- **UI & Visuals:** Pitch-black Void Lobby (`spd:void_black`), 2D fixed world-space windows (`WndBag` 5-col dual-atlas `icons.png`+`items.png`, `spd.ui.open`, `0.2s` chasm guard), custom `RP/ui` HUD hiding vanilla hearts/hotbar/locator bar while preserving the user's real Minecraft skin via `hud_player_renderer`, 3D Ping-Pong A/B arenas (`2×2×4` tiles), 3D cinematics (stairs & chasm).

---

## 5. Playable Build Artifact

- **Installable Add-On:** `dist/ShatteredPixelDungeon_Bedrock.mcaddon` (`27.57 MiB`, SHA-256 `DC33C732959BD06DDAB94A0EE791F8E4A6EF83663AAC8A16C7133FD6B597CA36`)
- **Individual Packs:** `dist/SPD_BP.mcpack` (`0.80 MiB`) + `dist/SPD_RP.mcpack` (`26.77 MiB`)
- **Experimental Toggles Required:** **NONE (`0`)**
