# SCOPE Decomposition — Milestone M1 (`sub_orch_m1_r5`)

Adopted from `/home/antigravity/royerplus/ModTest/.agents/teamwork/sub_orch_m1_r4/SCOPE.md` with exact resume state from `sub_orch_m1_r4/sub_orch_m1a/iter2/worker_2/handoff.md`.

## Execution Graph
**`M1A → [Parent Commit+Push Pause] → (M1B ∥ M1C) → [Parent Commits+Pushes] → M1D`**

## Global Non-Owned Paths (FORBIDDEN across ALL M1 stages)
- `tests/e2e/**`
- `TEST_INFRA.md`
- `TEST_READY.md`
- `packages/spd-core/**`
- `packages/bedrock-adapter/**`
- `packs/resource_pack/ui/**`
- `.git/**` (NO `git commit` or `git push`)

---

## Stage 1: **M1A — Workspace Foundation, Licensing, Upstream SPD Fetch, i18n Compiler & `packages/shared`**
- **Sub-Orchestrator**: `sub_orch_m1a` (State: `/home/antigravity/royerplus/ModTest/.agents/teamwork/sub_orch_m1_r5/sub_orch_m1a`)
- **Features Covered**: F01 (workspace base), F02 (complete), F06 (complete), `packages/shared` contracts
- **Exclusive File Ownership**:
  - `.gitignore`
  - `package.json`
  - `package-lock.json`
  - `tsconfig.base.json`
  - `LICENSE` (exact GNU GPLv3 text matching upstream SPD `LICENSE.txt`, SHA-256 `d0495053051967ebe76fb1facd287d79d1ed800da1be75cf501a556bc39a0472`)
  - `CREDITS.md` (complete upstream SPD `AboutScene.java` credits + ALL 5 CC-BY and 12 CC0 Freesound attributions)
  - `tools/asset-pipeline/fetch_spd_assets.py` (idempotent sparse `--no-cone` fetch of `00-Evan/shattered-pixel-dungeon` commit `0fbf411d7e785c4cd99e2459d5361e2c534d65f6` into gitignored `.cache/spd-upstream`; checks `sprites/ItemSpriteSheet.java`)
  - `tools/asset-pipeline/build_i18n.py` (parses real upstream `.cache/spd-upstream/core/src/main/assets/messages/<bundle>/<bundle>{,_es,_pt,_fr}.properties` across all 9 bundles + custom `mod.*` keys into `packages/shared/src/generated/locales.json` and `locales.ts`)
  - `packages/shared/**` (`package.json`, `tsconfig.json`, `src/{index,contracts,ids,hud-protocol,i18n,spatial}.ts`, `src/generated/locales.{ts,json}`, `tests/**/*.test.ts`)
- **Resume State**:
  - Iter 1 completed (Auditor `CLEAN`, Reviewer 1 `APPROVE`, Reviewer 2 `APPROVE`, Challenger 2 `APPROVE`, Challenger 1 `FAIL` on 4 defects).
  - Iter 2 Worker (`sub_orch_m1_r4/sub_orch_m1a/iter2/worker_2/handoff.md`) ALREADY COMPLETE on disk (53/53 unit tests pass, 0 `tsc --noEmit` errors, all 4 Challenger 1 defects + 6 Challenger 2 hardening notes + 2 Reviewer 2 notes fixed).
  - **Action**: SKIP Steps a & b; immediately launch M1A Iter 2 5-agent Parallel Verification Wave (`reviewer_1`, `reviewer_2`, `challenger_1`, `challenger_2`, `auditor_1`). Loop normally only if any verifier fails.

---

## Stage 2A (Parallel with 2B): **M1B — 2.5D Sculpted Extruder (`extrude_25d.py`) & 3D Architectural Blocks (`build_blocks_3d.py`)**
- **Sub-Orchestrator**: `sub_orch_m1b` (State: `/home/antigravity/royerplus/ModTest/.agents/teamwork/sub_orch_m1_r5/sub_orch_m1b`)
- **Features Covered**: F03 (complete), F04 (complete)
- **Dependencies**: M1A PASSED & Parent confirmed M1A git commit+push
- **Exclusive File Ownership**:
  - `tools/asset-pipeline/extrude_25d.py`
  - `tools/asset-pipeline/build_blocks_3d.py`
  - `packs/behavior_pack/blocks/**`
  - `packs/behavior_pack/entities/**`
  - `packs/resource_pack/models/**`
  - `packs/resource_pack/entity/**`
  - `packs/resource_pack/render_controllers/**`
  - `packs/resource_pack/animation_controllers/**`
  - `packs/resource_pack/animations/**`
  - `packs/resource_pack/textures/entity/**`
  - `packs/resource_pack/textures/blocks/**`
  - `packs/resource_pack/textures/terrain_texture.json`
  - `packs/resource_pack/textures/flipbook_textures.json`
  - `packs/resource_pack/blocks.json`
- **Required Deliverables & Invariants**:
  - 3-layer Manhattan-distance greedy-meshed 2.5D extrusion (`1.21.0` per-face UV, 78% beveled edge shading, contact shadow disc, `arrays.geometries` frame switching, `part_visibility` driven by `query.property('spd:in_fov')`, looping `idle`/`run`/`attack`/`die`/`sleep`/`zap`/`pump` animation controllers).
  - Full Phase 1 entity roster matching `packages/shared/src/ids.ts`: ALL 6 Hero Classes, ALL 14 Sewers Mobs/Minibosses + Goo + Sad Ghost + Rat King, `spd:item_drop`, props (`spd:chest`, `spd:tomb`, `spd:crystal_chest`), UI panels/buttons/icons/reticle (`ignore_lighting: true`), and hinged 3D door (`spd:door_entity`), plus player stair/chasm animations (`animation.spd.player_stair_walk`, `animation.spd.player_stair_climb`, `animation.spd.player_chasm_fall`).
  - Bedrock `1.26.60` 3D architectural blocks matching `packages/shared/src/ids.ts`: array `minecraft:collision_box: [{min,max}]` (or `false`), `"minecraft:tags": [...]`, float `ambient_occlusion: 0.0..10.0`, integer `light_emission: 0..15`, all cubes strictly within `30×30×30px` overlapping `[0..16]` base cube by ≥1px, `spd:void_black`, `spd:ceiling_void`, 3-state `spd:vis` (`0/1/2` → `light_emission` `0/3/10`) `spd:sewer_floor`, animated `water0.png` flipbook, 3D crossed `spd:sewer_high_grass`, and 4-step 3D descending (`spd:stairs_down`) & ascending (`spd:stairs_up`) staircases.

---

## Stage 2B (Parallel with 2A): **M1C — Audio Pipeline (`convert_audio.py`), UI Textures, Particles, Fogs, Lighting & Camera Preset (`build_ui_textures.py`)**
- **Sub-Orchestrator**: `sub_orch_m1c` (State: `/home/antigravity/royerplus/ModTest/.agents/teamwork/sub_orch_m1_r5/sub_orch_m1c`)
- **Features Covered**: F05 (complete), UI/Atmosphere/Camera/Particle RP & BP assets
- **Dependencies**: M1A PASSED & Parent confirmed M1A git commit+push
- **Exclusive File Ownership**:
  - `tools/asset-pipeline/convert_audio.py`
  - `tools/asset-pipeline/build_ui_textures.py`
  - `packs/resource_pack/sounds/**`
  - `packs/resource_pack/sounds.json`
  - `packs/behavior_pack/sounds/**`
  - `packs/resource_pack/textures/ui/spd/**`
  - `packs/resource_pack/textures/particle/spd/**`
  - `packs/resource_pack/particles/**`
  - `packs/resource_pack/fogs/**`
  - `packs/resource_pack/lighting/**`
  - `packs/behavior_pack/cameras/**`
- **Required Deliverables & Invariants**:
  - All 67 upstream SPD `.mp3` SFX converted to `.ogg` Vorbis via `node_modules/ffmpeg-static/ffmpeg` (`libvorbis`, mono for 3D spatial / stereo for UI; PyAV `.wav` fallback ONLY if `libvorbis` unavailable); synthesized crisp distinct `spd.ui.open`, `spd.ui.close`, `spd.ui.hover`; upstream `.ogg` music copied (`theme_1`, `theme_2`, `theme_finale`, `sewers_1`, `sewers_2`, `sewers_3`, `sewers_tense`, `sewers_boss`) with `stream: true` and `allow_concurrent_streaming: false`; `RP/sounds/sound_definitions.json` (`1.26.60`), `BP/sounds/sound_definitions.json` (`1.26.60` with `duration_info`), `RP/sounds.json` muting conflicting vanilla sounds + `"spd_silent"` block sound group.
  - Real upstream SPD UI/splash/class/text_icons slices into `packs/resource_pack/textures/ui/spd/**` and `packs/resource_pack/textures/particle/spd/**`.
  - Damage particles (`spd:damage_digit`, `spd:damage_icon`, `MolangVariableMap`, `particles_alpha`, `lookat_xyz`).
  - All 5 fogs (`spd:fog_title_void`, `spd:fog_sewers_normal`, `spd:fog_sewers_dark`, `spd:fog_torch`, `spd:fog_blind`) with BOTH `distance` (`render_distance_type: "fixed"`) AND `volumetric` sections, plus `RP/lighting/global.json`.
  - `BP/cameras/presets/spd_cinematic.json` with namespace-qualified identifier `"spd:cinematic"`, `inherit_from: "minecraft:free"`, `player_effects: true`, `listener: "player"`, `extend_player_rendering: true`.

---

## Stage 3: **M1D — Pipeline Orchestrator (`build_all.ts`), Strict `1.26.60` Pack Validator (`validate-pack.ts`), Release Bundler (`package-addon.ts`) & Final M1 Integration Gate**
- **Executed directly by**: `sub_orch_m1_r5` (Iteration Loop: 3 Explorers → 1 Worker → 2 Reviewers + 2 Challengers + 1 Forensic Auditor)
- **Features Covered**: F01 (manifests), F07 (complete), full M1 (F01–F07) integration gate
- **Dependencies**: M1A, M1B, M1C all PASSED Gate & committed by Parent
- **Owned Paths**: All M1 owned paths (`.gitignore`, `package.json`, `package-lock.json`, `tsconfig.base.json`, `LICENSE`, `CREDITS.md`, `packages/shared/**`, `tools/**`, `packs/behavior_pack/**` [minimal placeholder `scripts/main.js` ONLY if M4 hasn't compiled it yet], `packs/resource_pack/**` [EXCLUDING `packs/resource_pack/ui/**`], `dist/**` [gitignored]).
- **Required Deliverables & Verification**:
  - `tools/asset-pipeline/build_all.ts`
  - `tools/validate-pack.ts` (strict `1.26.60` JSON schema validation against `reference/bedrock-samples/metadata/json_schemas/` + full cross-reference & `30×30×30px` bounds checks)
  - `tools/package-addon.ts` (`dist/SPD_BP.mcpack`, `dist/SPD_RP.mcpack`, `dist/ShatteredPixelDungeon_Bedrock.mcaddon`)
  - `packs/behavior_pack/manifest.json` & `packs/resource_pack/manifest.json` (`min_engine_version: [1,26,60]`, `@minecraft/server@2.11.0`, `@minecraft/server-ui@2.3.0`, `@minecraft/server-graphics@1.0.0`, zero experimental toggles, pack icons, `.lang` files)
  - Full M1 Verification Wave proving real execution of `npm run assets`, `npm run test:unit`, `npm run validate`, and `npm run pack` + Forensic Auditor intermediate milestone audit naming ALL M1 owned paths.
