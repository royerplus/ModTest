# Project: Shattered Pixel Dungeon — First-Person Bedrock Edition (`1.26.60.5`)

> **Target Platform**: Minecraft Bedrock Edition **`1.26.60.5`** (`min_engine_version: [1, 26, 60]`)
> **Stable Script API Modules (Zero Experimental Toggles)**: `@minecraft/server@2.11.0`, `@minecraft/server-ui@2.3.0`, `@minecraft/server-graphics@1.0.0`
> **Upstream Reference & License**: `00-Evan/shattered-pixel-dungeon` `v4.0.3` (`0fbf411d7e785c4cd99e2459d5361e2c534d65f6`) — **GNU GPLv3** with full `AboutScene` & Freesound CC-BY/CC0 attribution retention (Option A approved by user).
> **Approved Scope (Phase 1 Vertical Slice Complete)**: Full deterministic SPD core engine + ALL 6 Hero Classes (Warrior, Mage, Rogue, Huntress, Duelist, Cleric) + Pitch-Black Left-Click Title/Language/HeroSelect World-Space UI + Custom SPD JSON UI HUD (user live skin portrait, zero vanilla hearts/hotbar/locator bar) + Fixed World-Space 2D Modal Windows with Open SFX + 8-Directional Turn-Based 1st-Person Movement (incl. diagonals) + Double-Click Enemy Combat & 1st-Person Perspective Floating Damage Popups + 2.5D Sculpted Extruded Looping Sprites + 3-State FOV Lighting/Fog + 3D Staircases & Smooth 3rd-Person Player-Skin Cinematics (Stairs Down/Up + Chasm Fall) + Full Sewers Chapter (Depths 1–5, all 14 Sewers enemies/minibosses, Sad Ghost quest, Rat King secret room, Goo Boss) + Real SPD Audio (67 SFX + Menu/Sewers Music + vanilla sound muting) + 4-Tier E2E Suite & Tier 5 Adversarial Hardening + `.mcaddon` release bundle.

---

## Architecture

### High-Level System Topology
```text
┌────────────────────────────────────────────────────────────────────────────┐
│                   packages/shared (Pure Contract Types)                    │
│  Asset IDs, Terrain/Entity/Item/Window/HUD/Audio/Event/Locale Schemas      │
└───────────────────────────────┬───────────────────────┬────────────────────┘
                                │                       │
            ┌───────────────────▼───────────┐   ┌───────▼───────────────────────────┐
            │    packages/spd-core (Pure)   │   │    tools/asset-pipeline (Py/TS)   │
            │  ZERO @minecraft/* imports!   │   │  Fetch SPD v4.0.3 (.cache/)       │
            │  • Seeded PRNG                │   │  • 3-Layer Greedy 2.5D Extruder   │
            │  • RegularLevel/Sewers/Goo    │   │  • arrays.geometries RC + AC      │
            │  • ShadowCaster 8-octant FOV  │   │  • 3D Staircases/Doors/Blocks     │
            │  • Actor Float-Time Scheduler │   │  • MP3→OGG/WAV + Vanilla Mute     │
            │  • 6 Hero Classes & Spells    │   │  • i18n *.properties → JSON       │
            │  • 14 Sewers Mobs + Goo Boss  │   │  • validate-pack.ts (1.26.60)     │
            │  • Combat, Items, Hunger, ID  │   │  • package-addon.ts (.mcaddon)    │
            │  • Typed DomainEvent Stream   │   └───────┬───────────────────────────┘
            └───────────────────┬───────────┘           │ generates packs/
                                │                       ▼
            ┌───────────────────▼───────────────────────────────────────────────────┐
            │           packages/bedrock-adapter (@minecraft/server 2.11.0)         │
            │  • World/ArenaManager (Pitch-Black Lobby + Ping-Pong Arenas A & B)    │
            │  • BlockMapper (2×2×4 scale, spd:vis 0/1/2 floor light, 3D stairs)    │
            │  • EntitySyncManager (2.5D mobs, contact shadows, hinged doors, FOV)  │
            │  • FloatingDamagePopups (MolangVariableMap GPU particles+TextPrim)    │
            │  • FogAndVisionController (fogSettings fixed+volumetric+graphics)     │
            │  • AudioDirector (SoundInstance Map + fade + UI open/click/close)     │
            │  • CinematicDirector (CatmullRomSpline + spd_cinematic + 8-ray boom)  │
            │  • InputController (8-dir WASD/stick turn steps + double-click mobs)  │
            │  • WorldSpaceUIController (ray-plane + playerSwingStart + TextPrim)   │
            │  • CustomHUDProtocol (7-bit ASCII header → RP/ui/hud_screen.json)     │
            └───────────────────────────────────────────────────────────────────────┘
```

### Spatial & Coordinate Specification (`2×2×4` Blocks per SPD Tile)
- **Horizontal Scale**: 1 SPD tile `(tx, ty)` maps to `2×2` blocks:
  - Block span: `x ∈ [Ox + 2*tx, Ox + 2*tx + 1]`, `z ∈ [Oz + 2*ty, Oz + 2*ty + 1]`
  - Entity & player tile center: `(Ox + 2*tx + 1.0, Oy, Oz + 2*ty + 1.0)`
- **Vertical Envelope (`Oy = 100` walking floor)**:
  - `Y = 85`: Void floor cap beneath chasm shafts (`spd:void_black`).
  - `Y = 86..98`: 13-block deep walled chasm abyss shaft beneath `CHASM` tiles.
  - `Y = 99`: Floor block layer (3-state `spd:vis` floor tiles, recessed water, recessed traps, 3D descending stairwell steps `Y = 97..99`).
  - `Y = 100..103`: 4-block interior headroom (eye `Y = 101.62`, 3D hinged doors `2.0m × 2.5m`, ascending stairs `Y = 100..103.5`).
  - `Y = 104`: Solid light-blocking ceiling vault (`spd:ceiling_void`).
- **World Regions (Sealed Overworld Void/Midnight)**:
  - **Pitch-Black Title / Lobby Chamber**: Centered at `(0, 100, 0)`, enclosed in pure matte unlit black `spd:void_black` blocks (`light_emission: 0`, pitch-black fog `spd:fog_title_void`), player locked at `(0.5, 100.0, 0.5)` facing North (`yaw = 180°`), world-space 2D SPD Title Screen fixed directly ahead at `Z = -3.0` (`ignore_lighting: true`).
  - **Ping-Pong Arena A**: Origin `(256, 100, 256)`, `64`-chunk max ticking area (`≤ 100` limit).
  - **Ping-Pong Arena B**: Origin `(512, 100, 256)`, `64`-chunk max ticking area (`≤ 100` limit).

---

## Code Layout

```text
/home/antigravity/royerplus/ModTest/
├── .gitignore
├── LICENSE                           # GNU General Public License v3.0
├── CREDITS.md                        # Upstream SPD AboutScene + Freesound CC-BY/CC0 attributions
├── PROJECT.md                        # This living scope & architecture document
├── TEST_INFRA.md                     # E2E Testing Track architecture & coverage goals
├── TEST_READY.md                     # Published by E2E Track upon completion
├── package.json                      # Monorepo workspace + scripts (assets, build, test, validate, pack)
├── tsconfig.base.json                # Strict TS5 config (ES2022, bundler)
├── docs/MAPA_BEDROCK.md              # Existing reference map
├── reference/bedrock-samples/        # Existing read-only Mojang 1.26.60.5 submodule
├── packages/
│   ├── shared/                       # Shared types, IDs, protocol & contract schemas (M1)
│   │   ├── package.json
│   │   ├── tsconfig.json
│   │   └── src/
│   │       ├── index.ts
│   │       ├── contracts.ts          # Engine↔Adapter interfaces, DomainEvents, WorldState snapshots
│   │       ├── ids.ts                # Canonical block, entity, item, sound, fog, particle, UI IDs
│   │       ├── hud-protocol.ts       # Pure 7-bit ASCII fixed-byte HUD encoder/decoder
│   │       ├── i18n.ts               # Multi-language localization types & resolver (es, en, + extra)
│   │       └── spatial.ts            # 2×2×4 coordinate math, 8-dir sector quantization, ray-plane math
│   ├── spd-core/                     # Pure deterministic SPD game engine — ZERO @minecraft/* imports (M2)
│   │   ├── package.json
│   │   ├── tsconfig.json
│   │   ├── src/
│   │   │   ├── index.ts
│   │   │   ├── rng/                  # Seeded PRNG (SplitMix64/Mulberry32)
│   │   │   ├── dungeon/              # Dungeon state, Depths 1–5, serialization, progression drops
│   │   │   ├── level/                # 40 Terrain IDs+flags, Level, SewerLevel, SewerBossLevel, Loop/FigureEight builders, Standard/Special/Secret rooms, Rat King, Traps, Chasm
│   │   │   ├── mechanics/            # ShadowCaster 8-octant FOV, PathFinder A*, Ballistica, Doors, HighGrass
│   │   │   ├── actors/               # Float-time Actor queue, Char, Hero (ALL 6 classes + starter gear/abilities/Cleric spells), 14 Sewers Mobs + Sad Ghost + Goo Boss, 6-state AI, Buffs, Hunger
│   │   │   ├── combat/               # Char.hit/attack, Surprise attack, DR, Slime damage cap, Goo pump-up, FloatingText events
│   │   │   ├── items/                # T1–T2 Weapons/Armor, Missiles, Wands, Rings, Artifacts (Cloak, HolyTome, BrokenSeal), Waterskin, Potions, Scrolls, Seeds, Food, Keys, Gold, Bags, Random ID pools
│   │   │   └── engine/               # SpdGameSession facade (command API + typed DomainEvent emitter)
│   │   └── tests/                    # Unit + 500-seed levelgen fuzz + combat/FOV/serialization tests
│   └── bedrock-adapter/              # @minecraft/server 2.11.0 runtime bridge (M3 + M4)
│       ├── package.json
│       ├── tsconfig.json
│       ├── src/
│       │   ├── world/                # (M3) ArenaManager (Void Lobby + Ping-Pong A/B), BlockMapper (2×2×4, spd:vis 0/1/2), DoorSync
│       │   ├── entities/             # (M3) EntitySyncManager (2.5D mobs/items/props, FOV visibility override), FloatingDamagePopups
│       │   ├── camera/               # (M3) CinematicDirector (8-ray safe boom, CatmullRomSpline, Stairs Down/Up, Chasm Fall)
│       │   ├── atmosphere/           # (M3) FogAndVisionController (fogSettings fixed+volumetric, server-graphics)
│       │   ├── audio/                # (M3) AudioDirector (SoundInstance Map + fade + UI open/click/close)
│       │   ├── input/                # (M4) InputController (8-dir diagonal WASD/stick, double-click enemies, right-click inspect, Shift/Space/1-6)
│       │   ├── ui/                   # (M4) WorldSpaceUIController (ray-plane + playerSwingStart + TextPrimitive + Touch fallback), TitleScreen, HeroSelect (6 classes), LanguageSelector, WndOptions (Chasm 0.2s guard), WndInfoMob/Cell, WndBag, WndUseItem, WndHero, WndSadGhost, WndGame, CustomHUDProtocol
│       │   ├── session/              # (M4) GameRuntimeController (bridges SpdGameSession ↔ all Bedrock controllers, rejoin recovery)
│       │   ├── mock/                 # (M3/M4) Deterministic @minecraft/server 2.11.0 test doubles for headless testing
│       │   └── main.ts               # (M4) Entry point bundled via esbuild → packs/behavior_pack/scripts/main.js
│       └── tests/                    # Subsystem & integration tests against Bedrock mocks
├── tools/
│   ├── asset-pipeline/               # (M1) Python 3.12 (Pillow) + TS deterministic pack generator
│   │   ├── fetch_spd_assets.py       # Fetches pinned SPD v4.0.3 into .cache/spd-upstream (idempotent)
│   │   ├── extrude_25d.py            # 3-layer greedy-meshed 2.5D PNG → Bedrock 1.21.0 .geo.json + RC + AC
│   │   ├── build_blocks_3d.py        # Region tilesets, 3-state spd:vis floors, 3D recessed stairs, void_black, doors, high grass
│   │   ├── convert_audio.py          # 67 .mp3 SFX → .ogg/.wav (mono 3D / stereo UI) + UI open/close SFX + menu/sewers .ogg music + vanilla mute
│   │   ├── build_i18n.py             # Extracts official SPD *_es/_en/_pt/_fr.properties → generated TypeScript/JSON bundles
│   │   ├── build_ui_textures.py      # Slices chrome.png, banners, title layers, class splashes, HUD bars, text_icons particle atlas
│   │   └── build_all.ts              # Orchestrates full asset + BP/RP manifest generation
│   ├── validate-pack.ts              # (M1) Strict Bedrock 1.26.60 JSON schema & cross-reference validator
│   └── package-addon.ts              # (M1) Bundles dist/SPD_BP.mcpack, dist/SPD_RP.mcpack, dist/ShatteredPixelDungeon_Bedrock.mcaddon
├── packs/
│   ├── behavior_pack/                # Generated + compiled Bedrock 1.26.60 BP (manifest, blocks, entities, cameras, sounds, scripts/main.js)
│   └── resource_pack/                # Generated Bedrock 1.26.60 RP (manifest, models, textures, render_controllers, animations, particles, fogs, lighting, sounds, ui/)
├── tests/
│   └── e2e/                          # (E2E Track) Opaque-box Tiers 1–4 + Tier 5 adversarial E2E test suite
└── dist/                             # (gitignored) Built .mcpack / .mcaddon artifacts
```

---

## Feature Inventory

Every feature discovered in Phase 0 Survey (Bedrock `1.26.60.5`, SPD `v4.0.3`, Spatial/Pipeline) AND every requirement from `ORIGINAL_REQUEST.md` (Initial + Follow-up) is assigned to a milestone (ZERO unassigned):

| # | Feature | Description | Milestone | Source |
|---|---|---|---|---|
| F01 | Bedrock `1.26.60.5` Stable Pack & Manifests | BP/RP `manifest.json` (`min_engine_version: [1,26,60]`, `@minecraft/server@2.11.0`, `@minecraft/server-ui@2.3.0`, `@minecraft/server-graphics@1.0.0`, zero experimental toggles) + strict `1.26.60` schema compliance (`collision_box` arrays, `minecraft:tags`, float `ambient_occlusion`) | M1 | survey_1 |
| F02 | GPLv3 License, Upstream Fetch & Credits Attribution | Automated idempotent fetch of pinned SPD `v4.0.3` (`0fbf411d`), GPLv3 `LICENSE`, `CREDITS.md`, and in-game `About` data retaining all `AboutScene` + Freesound CC-BY/CC0 attributions | M1 | survey_2, follow-up |
| F03 | 3-Layer Greedy-Meshed 2.5D Extrusion & `arrays.geometries` | Python/Pillow pipeline extruding SPD sprite frames into sculpted 3-layer 2.5D `.geo.json` (`1.21.0` per-face UV, 78% beveled edge shading, greedy meshing ~75–82% cube reduction) + 60 FPS client `arrays.geometries` frame switching + contact shadow disc + looping idle/run/attack/hurt/die animation controllers | M1 | survey_1, survey_3, user |
| F04 | 3D Architectural Blocks & Recessed Staircases (`2×2×4`) | `spd:void_black` unlit enclosure, 3-state `spd:vis` (0/1/2) Sewers floors, Sewers walls/wall_deco, animated water flipbook (`water0.png`), 3D crossed high grass, chasm abyss borders, hinged 3D door geometry, **3D recessed 4-step descending staircase** & **3D vaulted 4-step ascending staircase** (`≤30×30×30px` per block) | M1 | survey_1, survey_3, user |
| F05 | Audio Conversion Pipeline & Vanilla Sound Muting | 67 SPD `.mp3` SFX → `.ogg` Vorbis (mono 3D / stereo UI; PyAV `.wav` fallback), explicit `spd.ui.open` / `spd.ui.close` / `spd.ui.hover` cues, Menu & Sewers `.ogg` music (`stream: true`), `RP/sounds.json` + `sound_definitions.json` + `minecraft:swing_sounds` muting conflicting vanilla footsteps/hits/hurt/music | M1 | survey_1, survey_2, survey_3, user |
| F06 | Multi-Language i18n Compiler (`*_*.properties`) | Extract official SPD localization bundles (`es` default, `en`, plus `pt`/`fr` if present) into hot-swappable runtime dictionary supporting title screen language switching and all HUD/window/log/item text | M1 | survey_2, follow-up |
| F07 | Pack Validator & `.mcaddon` Release Bundler | `tools/validate-pack.ts` validating generated JSON against `reference/bedrock-samples/metadata/json_schemas/` + asset cross-references + `30×30×30` block bounds; `tools/package-addon.ts` creating `.mcpack`/`.mcaddon` | M1 | survey_1, survey_3 |
| F08 | Deterministic PRNG & Sewers Procedural Levelgen (Depths 1–5) | Seeded PRNG, all 40 `Terrain` IDs + 8 flags, `RegularLevel` (`Feeling` rolls), `LoopBuilder` & `FigureEightBuilder`, Standard/Special/Secret rooms (incl. `Entrance`, `Exit`, `Chasm`/`WeakFloor`/`Pit`, `Pool`, `Garden`, `Library`, `Laboratory`, `Armory`, `Treasury`, `Traps`, `Statue`, `Storage`, `MagicWell`, `Crypt`), `SewerLevel` (1–4) + `SewerBossLevel` (5 + Rat King secret room), guaranteed region progression drops (2 PoS, 3 SoU, 1 Stylus) | M2 | survey_2 |
| F09 | 8-Octant `ShadowCaster` FOV & 3-State Tile Memory | Exact SPD circular `ShadowCaster` (incl. `viewDistance=2` corner fill), `viewDistance` rules (8 default, 5 `DARK`, 6 Torch `Light` 250t, 2 Blindness), `heroFOV` / `visited` / `mapped` tracking | M2 | survey_2, user |
| F10 | Float-Time Priority `Actor` Turn Scheduler & 8-Dir Movement | Continuous float timeline (`TICK=1f`, `0.001f` snap, 6 priority tiers), fractional speeds (Crab `2.0x`, Gloves `0.5x`), 8-directional grid movement (cardinals + diagonals `NE/SE/SW/NW`), A* `PathFinder`, `Ballistica`, Door auto-open/close (item prop-open edge case), `HighGrass.trample`, `Chasm` jump/fall (`WeakFloor→PitRoom`, Bleeding+Cripple damage math) | M2 | survey_2, follow-up |
| F11 | All 6 Playable Hero Classes (Starter Gear, Stats & Core Abilities) | **Warrior** (`WornShortsword`, `BrokenSeal` regen shield, 3× `ThrowingStone`), **Mage** (`MagesStaff` imbued w/ `WandOfMagicMissile`), **Rogue** (`Dagger`, `CloakOfShadows`, 3× `ThrowingKnife`), **Huntress** (`Gloves`, `SpiritBow` infinite scaling arrows, `FURROWED_GRASS`), **Duelist** (`Rapier` weapon ability lunge + charges, 3× `ThrowingSpike`), **Cleric** (`Cudgel`, `HolyTome` w/ core Tier-1 spells: Guiding Light, Holy Weapon, Holy Ward), Lv1 stats (20 HP, 10 STR, 10 Atk, 5 Def), XP/Level-Up, Hunger (`300/450`, paused on locked boss floor), Waterskin (20 drops, 5% HT), Belongings (20-slot Backpack + VelvetPouch) | M2 | survey_2, follow-up |
| F12 | Combat Math, Surprise Attacks, Random ID & Sewers Item Economy | `Char.hit()` (`INFINITE_EVASION` before `INFINITE_ACCURACY`), surprise attacks (sleeping/doorway/high-grass/invisible), `drRoll()`, `FloatingText` color + `text_icons` events, random 12-color/rune/gem identification pools, T1–T2 weapons & armors, potions, scrolls, seeds, wands, rings, food, keys (`Iron`/`Golden`/`Crystal`/`Worn`), gold, traps | M2 | survey_2 |
| F13 | Complete Sewers Bestiary (14 Enemies + Sad Ghost Quest + Goo Boss) | 6-state AI (`SLEEPING`, `WANDERING`, `INVESTIGATING`, `HUNTING`, `FLEEING`, `PASSIVE`), exact stats/mechanics for Rat, Albino Rat, Sewer Snake (`def=25`), Gnoll Scout, Gnoll Exile, Sewer Crab (`speed=2.0`), Hermit Crab, Swarm of Flies (splits on hit), Slime & Caustic Slime (damage compression formula), Sad Ghost NPC + quest minibosses (Fetid Rat + StenchGas, Gnoll Trickster, Great Crab frontal parry), Rat King secret NPC, **Goo Boss** (100 HP, floor lock, water healing `+1/turn`, Ooze, 2-turn telegraphed Pump-Up AoE, `WornKey` unlock), Depth 1 `mobLimit=0` | M2 | survey_2 |
| F14 | World/Arena Manager (`2×2×4` Ping-Pong Arenas + Pitch-Black Void Lobby) | Pitch-black void chamber at `(0,100,0)` with zero visible stone walls & strict position lock; double-buffered Ping-Pong `Arena A` `(256,100,256)` & `Arena B` `(512,100,256)` with `tickingAreaManager`, chunked `fillBlocks` rendering, hinged 3D doors, chasm shafts `Y=86..98`, ceiling `Y=104` | M3 | survey_1, survey_3, follow-up |
| F15 | 2.5D Entity Sync, Looping Non-Flat Enemies & 1st-Person Floating Damage | Syncs all mobs, items, props, and hinged doors to 3D `2×2×4` centers; drives `spd:anim_state`, damped turn-to-face yaw + looping breathing/walk/lunge motion; masks out-of-FOV mobs via `player.setPropertyOverrideForEntity(mob, 'spd:in_fov', bool)`; renders 1st-person perspective damage numbers via `MolangVariableMap` GPU particles (`particles_alpha`, `lookat_xyz` + SPD icons) + `TextPrimitive` billboard for text popups | M3 | survey_1, survey_2, survey_3, user |
| F16 | Reduced Vision Fog Stack & 3-State Lighting | `player.fogSettings` stack (`spd:fog_title_void`, `spd:fog_sewers_normal`, `spd:fog_sewers_dark`, `spd:fog_torch`, `spd:fog_blind`, both fixed-distance AND `volumetric`), `@minecraft/server-graphics` ambient control (`GraphicsMode.Deferred` support), and 3-state custom floor `spd:vis` (0/1/2 → `light_emission: 0/3/10`) synchronized to `ShadowCaster` FOV | M3 | survey_1, survey_3, user |
| F17 | `SoundInstance` Audio Director & Crossfade | Manages all SPD SFX (3D spatial & UI), explicit `spd.ui.open` / `spd.click` / `spd.ui.close`, and looping music (`loopCount: -1` held in strong-reference `Map` preventing `1.26.60` GC stop) with smooth `SoundInstance.fade()` transitions across Title / Sewers / Tense / Goo Boss | M3 | survey_1, survey_2, user |
| F18 | 3rd-Person 3D Staircase & Chasm Fall Cinematics (Real User Skin) | `BP/cameras/presets/spd_cinematic.json` (`inherit_from:"minecraft:free"`, `player_effects:true`, `listener:"player"`, `extend_player_rendering:true`), 8-direction wall-safe boom raycast, `Camera.playAnimation(CatmullRomSpline)`, `player.playAnimation` preserving user's real skin, `camera.fade` (`RGB 0..1`), `camera.addShake` & `setFov` for Stair Descent (`2.85s`), Stair Ascent (`2.65s`), and Chasm Fall (`3.20s`), coordinated with async Ping-Pong Arena swap | M3 | survey_1, survey_3, user |
| F19 | 8-Directional Turn-Based Input & Double-Click Enemy Controls | `InputPermissionCategory.Movement=false` + `Camera=true`; reads `inputInfo.getMovementVector()` into **8 sectors (`N/NE/E/SE/S/SW/W/NW` — `W+A`, `W+D`, `S+A`, `S+D` diagonals enabled!)** with `0.35` deadzone & debounce + smooth 4-tick step interpolation; **double-click enemy** (`playerSwingStart`/`entityHitEntity` + `getEntitiesFromViewDirection`, 1st click lock/reticle + `spd.click`, 2nd click within `400ms` attack/approach); right-click inspect/bag; `Shift` wait/rest; `Space` examine/double-tap search; `1–6` quickslots + 2D panel fallback; Touch fallback via `playerInteractWithEntity` | M4 | survey_1, survey_2, survey_3, follow-up |
| F20 | Pitch-Black Left-Click Title Screen, Live Language Selector & 6-Class Hero Select | Fixed world-space 2D SPD Title Screen floating in pitch-black void (`Z=-3.0`, `ignore_lighting:true`) controlled 100% by left-clicks (`playerSwingStart` + analytical ray-plane): **Enter Dungeon**, **Language (`WndLangs` live hot-swap ES/EN/+)**, **Settings**, **Journal/Guide**, **Rankings**, **Badges**, **About/Credits** → **6-Class Hero Select Wall** (Warrior, Mage, Rogue, Huntress, Duelist, Cleric + class info + Start button) | M4 | survey_1, survey_2, survey_3, follow-up |
| F21 | In-Dungeon Fixed World-Space 2D Modal Windows (+ Mandatory Open SFX) | Wall-safe anchored 2D panels fixed in 3D world space (never blocking face screen!) using analytical ray-plane hit testing, `TextPrimitive` (`useRotation:true`, `depthTest:true`, transparent bg), `uv_anim` icons, and **mandatory `spd.ui.open` SFX on every open**: `WndOptions` (Chasm confirm w/ `0.2s` anti-misclick guard), `WndInfoMob`, `WndInfoCell`, `WndBag` (5-col inventory + sub-bag tabs), `WndUseItem`, `WndHero` (Stats/Buffs), `WndSadGhost`, `WndQuickBar` (touch/mouse quickslot/action access), `WndGame` (Pause/Lang/Main Menu), `WndDeath` | M4 | survey_1, survey_2, survey_3, user |
| F22 | Custom SPD Screen HUD (Zero Vanilla Hotbar/Hearts + User Skin Portrait) | `ScreenDisplay.hideAllExcept([HudElement.Crosshair])` + `gamerule playerwaypoints off` + `player.locatorBar.removeAllWaypoints()`; lean `RP/ui/hud_screen.json` namespace driven by 7-bit ASCII fixed-byte header on `#hud_title_text_string` / `#hud_subtitle_text_string` rendering `StatusPane` (embedding `hud_player_renderer` for user's live skin + compass + HP/Shield/DoT + EXP + Level + Buffs), `MenuPane` (Depth, Feeling, Keys, Danger skull+count), `BossHealthBar` (w/ enrage bleed), `Toolbar` (Wait, Search, 6 Quickslots, Backpack+Gold), and `GameLog` | M4 | survey_1, survey_2, user |
| F23 | Full Runtime Wiring, Rejoin Recovery & Bundle Packaging | `GameRuntimeController` wiring `SpdGameSession` ↔ all Bedrock controllers, `world.afterEvents.playerSpawn` camera/HUD/fog/input/lobby recovery on rejoin, `esbuild` bundle to `packs/behavior_pack/scripts/main.js`, full `validate-pack.ts` + `.mcaddon` build | M4 | survey_1, survey_3 |
| F24 | Opaque-Box 4-Tier E2E Test Suite (`TEST_INFRA.md` / `TEST_READY.md`) | Requirement-driven opaque-box E2E tests covering F01–F23 across Tier 1 (Feature ≥5/feature), Tier 2 (Boundary/Corner ≥5/feature), Tier 3 (Pairwise Cross-Feature), Tier 4 (Full Sewers Playthrough & Multi-Class Scenarios) | E2E Track | Dual Track |
| F25 | Final E2E Pass (Tiers 1–4), Tier 5 White-Box Adversarial Hardening & Release Sign-Off | Pass 100% of E2E Tiers 1–4 sequentially (Tier 1→2→3→4), execute Tier 5 Challenger-initiated white-box hardening loop until zero gaps remain, pass whole-project Forensic Audit, and deliver verified `dist/ShatteredPixelDungeon_Bedrock.mcaddon` | M5 | Dual Track |

**Feature Inventory Cross-Check**: 25/25 features (F01–F25) explicitly assigned to M1, M2, M3, M4, E2E Track, or M5. **0 unassigned.**

---

## Milestones

| # | Name | Scope | Dependencies | Status | Sub-Orch Conv ID |
|---|---|---|---|---|---|
| **M1** | Foundation, Asset Pipeline, Localization & 2.5D/3D Packs | F01–F07: Root workspace, `packages/shared`, GPLv3/Credits, upstream SPD v4.0.3 fetch, 3-layer 2.5D extruder + `arrays.geometries`, 3D stairs/doors/blocks, audio `.ogg` + vanilla mute, i18n compiler, `validate-pack.ts`, `package-addon.ts` | none | `IN_PROGRESS` (M1A DONE `20171a1`; M1B active) | `2abbd6e84726581dd29529ea14f277ce` (`sub_orch_m1b_r7`) |
| **E2E** | E2E Testing Track (Parallel) | F24: `TEST_INFRA.md`, opaque-box Tiers 1–4 E2E harness & test cases in `tests/e2e/**`, publishes `TEST_READY.md` | none | `IN_PROGRESS` (E2E-1 Iter 3 verification active) | `71f4a412969cffbfa5ff119115798ea6` (`sub_orch_e2e1_r7`) |
| **M2** | Pure Deterministic SPD Core Engine | F08–F13: `packages/spd-core/**` — full Sewers (Depths 1–5 + Goo + Rat King + Sad Ghost), all 6 Hero Classes, 8-dir movement/FOV/turn queue/combat/items/buffs + unit & 500-seed fuzz tests | M1A | `PLANNED` (queued next slot) | — |
| **M3** | Bedrock World, 2.5D Entities, FOV Lighting, Audio & 3D Cinematics | F14–F18: `packages/bedrock-adapter/src/{world,entities,camera,atmosphere,audio}/**` + headless Bedrock mock + unit tests | M1A | `PLANNED` | — |
| **M4** | Controls, Pitch-Black Title/Lang/HeroSelect, World-Space 2D UI, Custom HUD & Integration | F19–F23: `packages/bedrock-adapter/src/{input,ui,session,main.ts}/**` + `packs/resource_pack/ui/**` + `esbuild` bundle + `.mcaddon` build | M1D, M2, M3 | `PLANNED` | — |
| **M5** | Final Milestone: E2E Tiers 1–4 Pass + Tier 5 Adversarial Hardening | F25: Pass 100% of E2E Tiers 1–4 sequentially + Tier 5 Challenger-initiated white-box hardening + whole-project Forensic Audit + verified `.mcaddon` | M4, E2E (`TEST_READY.md`) | `PLANNED` | — |

---

## Interface Contracts

### 1. `packages/shared` ↔ `spd-core` ↔ `bedrock-adapter` (`packages/shared/src/contracts.ts`)

```ts
export type HeroClassId = 'warrior' | 'mage' | 'rogue' | 'huntress' | 'duelist' | 'cleric';
export type LocaleCode = 'es' | 'en' | 'pt' | 'fr';
export type Direction8 = 'N' | 'NE' | 'E' | 'SE' | 'S' | 'SW' | 'W' | 'NW';
export type TileVisState = 0 | 1 | 2; // 0=unseen, 1=explored_dim, 2=visible_fov
export type MobAnimState = 'idle' | 'run' | 'attack' | 'die' | 'sleep' | 'zap' | 'pump';

export interface GridPos { x: number; y: number; }
export interface Vec3 { x: number; y: number; z: number; }

export interface PlayerCommand =
  | { type: 'step'; dir: Direction8 }
  | { type: 'wait'; rest?: boolean }
  | { type: 'search' }
  | { type: 'attack_mob'; mobId: string }
  | { type: 'approach_mob'; mobId: string }
  | { type: 'interact_tile'; pos: GridPos }
  | { type: 'use_item'; itemId: string; action: string; targetCell?: GridPos }
  | { type: 'use_quickslot'; slotIndex: number; targetCell?: GridPos }
  | { type: 'confirm_chasm_jump'; confirmed: boolean }
  | { type: 'descend_stairs' }
  | { type: 'ascend_stairs' }
  | { type: 'quest_choice'; npcId: string; choiceIndex: number }
  | { type: 'set_locale'; locale: LocaleCode };

export type DomainEvent =
  | { type: 'level_changed'; depth: number; region: 'sewers'; mode: 'descend' | 'ascend' | 'fall' | 'start'; width: number; height: number; feeling: string }
  | { type: 'tile_updated'; pos: GridPos; terrain: number; vis: TileVisState }
  | { type: 'fov_updated'; viewDistance: number; isDarkFloor: boolean; hasTorch: boolean; isBlind: boolean; changedTiles: Array<{ pos: GridPos; terrain: number; vis: TileVisState }>; visibleMobIds: string[] }
  | { type: 'hero_moved'; from: GridPos; to: GridPos; durationTicks: number; terrain: number }
  | { type: 'mob_spawned'; mob: MobSnapshot }
  | { type: 'mob_moved'; mobId: string; from: GridPos; to: GridPos; anim: MobAnimState }
  | { type: 'mob_updated'; mob: MobSnapshot }
  | { type: 'mob_died'; mobId: string; pos: GridPos; xp: number }
  | { type: 'door_toggled'; pos: GridPos; open: boolean }
  | { type: 'item_heap_updated'; pos: GridPos; topItemSpriteId: string | null; count: number; heapType: string }
  | { type: 'floating_text'; pos: GridPos; text: string; color: 'default' | 'positive' | 'negative' | 'warning' | 'neutral'; iconId?: string }
  | { type: 'sound'; soundId: string; pos?: GridPos; pitch?: number; volume?: number }
  | { type: 'music'; trackId: string; fadeSeconds?: number }
  | { type: 'open_window'; window: WindowDescriptor }
  | { type: 'log'; messageKey: string; params?: Record<string, string | number>; color: 'default' | 'positive' | 'negative' | 'warning' | 'highlight' }
  | { type: 'boss_bar'; visible: boolean; nameKey?: string; hp?: number; maxHp?: number; shield?: number; enraged?: boolean }
  | { type: 'hero_died'; causeKey: string; depth: number; level: number; gold: number }
  | { type: 'hud_dirty'; hud: HudSnapshot };
```

### 2. Spatial & Input Math Contract (`packages/shared/src/spatial.ts`)
- `tileToWorldCenter(arenaOrigin: Vec3, tx: number, ty: number): Vec3` → `{ x: Ox + 2*tx + 1.0, y: Oy, z: Oz + 2*ty + 1.0 }`.
- `quantizeInputToDirection8(moveVec: { x: number; y: number }, cameraYawDeg: number, deadzone = 0.35): Direction8 | null`:
  - Returns `null` when `hypot(x, y) < deadzone`.
  - Rotates `(x, y)` by `cameraYawDeg` into world XZ, computes angle, snaps to nearest of 8 sectors (`0°, 45°, 90°, 135°, 180°, 225°, 270°, 315°` → `N, NE, E, SE, S, SW, W, NW`), enabling smooth `W+A`, `W+D`, `S+A`, `S+D` diagonal stepping!
- `intersectRayPlane(rayOrigin: Vec3, rayDir: Vec3, planeCenter: Vec3, planeNormal: Vec3, planeRight: Vec3, planeUp: Vec3, width: number, height: number): { hit: boolean; t: number; u: number; v: number }`:
  - Exact analytical intersection returning normalized panel UV `u, v ∈ [0, 1]` for arbitrary-angle world-space 2D panels.

### 3. Custom HUD 7-Bit ASCII Protocol (`packages/shared/src/hud-protocol.ts`)
- `encodeHudTitle(hud: HudSnapshot): string` — **Strictly 7-bit ASCII** (`^[\x20-\x7E]+$`) prefixed with `SPD:` followed by fixed-width fields (`HP3`, `MAX3`, `SHD3`, `EXP3`, `MXP3`, `LVL2`, `DPT2`, `GLD5`, `DNG2`, `KEY3`, `FLG2`, `BUF8`, `QS6`) so JSON UI `'%.Ns'` byte slicing NEVER drifts due to multi-byte UTF-8 characters (`§` or accented Spanish characters).
- Localized Spanish/English log lines and boss/status strings travel separately in `#hud_subtitle_text_string` and `$actionbar_text`.

### 4. Canonical Build, Test & Validation Commands (`package.json`)
- `npm run assets` — runs `tools/asset-pipeline/build_all.ts` (fetches SPD v4.0.3 if missing in `.cache/spd-upstream`, generates 2.5D geometries, 3D blocks/stairs, audio, i18n, UI textures, manifests).
- `npm run build` — typechecks all workspaces (`tsc --noEmit`) and bundles `packages/bedrock-adapter/src/main.ts` → `packs/behavior_pack/scripts/main.js` via `esbuild`.
- `npm run test:unit` — runs unit tests across `packages/shared`, `packages/spd-core`, and `packages/bedrock-adapter` (`bun test` / `vitest`).
- `npm run test:e2e` — runs opaque-box E2E test suite in `tests/e2e/**` (`bun test tests/e2e`).
- `npm run validate` — runs `tools/validate-pack.ts` against `reference/bedrock-samples/metadata/json_schemas/` and cross-reference invariants.
- `npm run pack` — runs `tools/package-addon.ts` producing `dist/SPD_BP.mcpack`, `dist/SPD_RP.mcpack`, and `dist/ShatteredPixelDungeon_Bedrock.mcaddon`.

### 5. Error Handling Rules
- `spd-core` never throws uncaught errors on invalid player commands; illegal moves/actions return structured `{ ok: false, reasonKey, events }` with appropriate audio/log feedback (e.g., bumped wall, locked door without key, insufficient STR warning).
- `bedrock-adapter` wraps every Bedrock runtime boundary (`teleport`, `setCamera`, `fogSettings`, `addText`, `playSound`) with defensive guards, cleans up `TextPrimitive` instances on window close (respecting `maxShapes`), retains strong JS references to looping `SoundInstance` handles in a `Map`, and re-initializes session state cleanly on `world.afterEvents.playerSpawn`.
