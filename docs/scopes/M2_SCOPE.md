# Milestone M2 Scope & Sequential Decomposition (`packages/spd-core/**`)

## Global M2 Invariants (Non-Negotiable Across M2A, M2B, M2C)
1. **Exclusive Ownership**: `packages/spd-core/**` ONLY.
   - **FORBIDDEN PATHS**: `packages/shared/**`, `packages/bedrock-adapter/**`, `tools/**`, `packs/**`, `tests/e2e/**`, root `package.json`, `tsconfig.base.json`, `PROJECT.md`, `TEST_INFRA.md`, `TEST_READY.md`, `LICENSE`, `CREDITS.md`.
2. **Pure Deterministic TypeScript**:
   - **ZERO `@minecraft/*` imports** (runtime or type) anywhere in `packages/spd-core/**`.
   - Strict TypeScript compilation matching `tsconfig.base.json` (`strict: true`, `noUncheckedIndexedAccess: true`, `noImplicitOverride: true`, `isolatedModules: true`, `allowImportingTsExtensions: true`, `moduleResolution: "bundler"`).
   - Import shared contracts from `@spd/shared` (resolving to `packages/shared/src/index.ts`; verify exact workspace/relative resolution in `M2A` so both `tsc --noEmit -p packages/spd-core/tsconfig.json` and `bun test packages/spd-core/tests` pass with zero errors!).
3. **Canonical Build & Test Commands**:
   - Typecheck: `npx tsc --noEmit -p packages/spd-core/tsconfig.json` and `npm run build`
   - Unit tests: `bun test packages/spd-core/tests` and `npm run test:unit`
   - Note: `packages/shared` tests must remain 100% passing under `npm run test:unit`.
4. **Authoritative SPD v4.0.3 References**:
   - Phase 0 Survey (REUSE — skip redundant broad Step a on Iteration 1): `/home/antigravity/royerplus/ModTest/.agents/teamwork/teamwork_preview_spec_miner_survey_2/handoff.md`
   - Local Upstream SPD v4.0.3 Source (`0fbf411d`): `/home/antigravity/royerplus/ModTest/.cache/spd-upstream`
   - Shared Contracts (`@spd/shared`, committed at `20171a1`): `/home/antigravity/royerplus/ModTest/packages/shared/src/{contracts,ids,spatial,i18n,hud-protocol,index}.ts`
   - Project Spec: `/home/antigravity/royerplus/ModTest/PROJECT.md`
5. **No Stubbing / No Cheating**:
   - Every sub-milestone delivers 100% genuine, complete, standalone-compiling & tested implementations for its owned paths.
   - Non-skippable `teamwork_preview_auditor` runs in EVERY Verification Wave (`M2A` intermediate audit on M2A owned paths, `M2B` intermediate audit on M2B owned paths, `M2C` final M2 audit on ALL of `packages/spd-core/**`).
6. **Serialized Git Commits**:
   - Sub-milestones NEVER run `git commit` or `git push`.
   - Upon each Gate PASS, `sub_orch_m2_r5` reports immediately to Parent (`282fb37c235f3e1b06f5ea995601dbf9`) with exact verified owned file paths so Parent can serialize `git commit + push` before the next sub-milestone starts.

---

## Sub-Milestone `M2A` — PRNG, 40-Terrain Sewers Levelgen (Depths 1–5), FOV & Tile Mechanics (F08, F09, partial F10)
- **Dependencies**: M1A (`packages/shared/**`, committed at `20171a1`).
- **Exclusive Owned Paths**:
  - `packages/spd-core/package.json` (`"name": "@spd/spd-core"`, `"type": "module"`, `"license": "GPL-3.0-only"`, `"dependencies": { "@spd/shared": "workspace:*" }`, `"exports"` pointing to `./src/index.ts` or subpaths once created; ensure `M2A` cleanly passes `tsc` and `bun test` without needing `M2C`'s `src/index.ts` yet, OR expose clean `exports` for `./rng`, `./level`, `./mechanics` until `M2C` adds `src/index.ts`!)
  - `packages/spd-core/tsconfig.json`
  - `packages/spd-core/src/rng/**`
  - `packages/spd-core/src/level/**`
  - `packages/spd-core/src/mechanics/**`
  - `packages/spd-core/tests/rng*.test.ts`
  - `packages/spd-core/tests/level*.test.ts`
  - `packages/spd-core/tests/mechanics*.test.ts`
- **Deliverables**:
  1. **Deterministic Seeded PRNG (`src/rng/`)**: SplitMix64/Mulberry32 deterministic PRNG (`SeededRng`) with state serialization/deserialization, `nextInt`, `intRange`, `normalIntRange`, `float`, `chances`, `shuffle`, `oneOf`, and `deriveFloorSeed(runSeed, depth, branch)` producing bit-identical Depths 1–5 for any seed.
  2. **40 Terrains + 8 Flags (`src/level/terrain.ts`)**: Builds directly on `@spd/shared`'s `TERRAIN_IDS`, `TERRAIN_FLAGS`, `TERRAIN_FLAG_TABLE`, `getTerrainFlags`, `discoverTerrain` with semantic predicates (`isPassable`, `isLosBlocking`, `isSolid`, `isFlammable`, `isSecret`, `isAvoid`, `isLiquid`, `isPit`).
  3. **Procedural Sewers Levelgen (`src/level/`)**:
     - `Level` base structure (`depth`, `width`, `height`, `feeling`, `viewDistance`, `locked`, `map`, `visited`, `mapped`, `heroFOV`, flag bitmaps, `entrance`, `exit`, `rooms`, `traps`, `weakFloorCells`, `pitSpawnCell`, `plannedDrops`, `plannedMobSpawns`, `plannedHeaps`, `ratKingRoom`, `sadGhostPos`, `getTileVisState`, JSON serialize/deserialize).
     - `LoopBuilder` & `FigureEightBuilder` (abstract room graph placement, connection rooms, bounding box shift with `padding = feeling === 'chasm' ? 2 : 1`, strict max grid dimensions `<= 52×52` even under `Feeling.LARGE` so worst-case fits `<= 64` chunks at `2×2` scale).
     - Standard, Special, and Secret Rooms: `Entrance`, `Exit`, `Standard` (multiple variants/sizes), `Chasm`/`WeakFloor`/`Pit`, `Pool`, `Garden`, `Library`, `Laboratory`, `Armory`, `Treasury`, `Traps`, `Statue`, `Storage`, `MagicWell`, `Crypt`, `RatKing` (Depth 5 secret room), plus other Sewers Secret rooms (`SecretGarden`, `SecretHoard`, `SecretLarder`, `SecretLibrary`, `SecretRunestone`, `SecretWell`, etc.).
     - `SewerLevel` (Depths 1–4): `Feeling` roll (`NONE` forced on Depth 1; 50% special across 7 feelings on Depths 2–4), cellular-automata water/grass patches, Sewers traps, Sad Ghost spawn marker on Depths 2–4, Depth 1 `mobLimit = 0` pre-Amulet metadata.
     - `SewerBossLevel` (Depth 5): `FigureEightBuilder` boss arena (`<= 52×52`) with `LOCKED_EXIT`, water patches for Goo healing, and **guaranteed `RatKing` secret room** behind a `SECRET_DOOR`.
     - **Guaranteed Sewers Chapter Progression Drops Planner**: Deterministically allocates exactly **2 Potions of Strength**, **3 Scrolls of Upgrade**, and **1 Arcane Stylus** across Depths 1–4 for every seed (plus Laboratory room guarantee on Depth 3 or 4).
     - **100% BFS Entrance↔Exit Reachability** verified across 500+ seeds (and `Entrance`↔`LOCKED_EXIT` on Depth 5).
  4. **Exact 8-Octant `ShadowCaster` FOV & 3-State Tile Memory (`src/mechanics/shadow-caster.ts`)**:
     - Exact circular `ShadowCaster` with precomputed `rounding[distance][row]` tables and explicit `viewDistance === 2` diagonal corner fill (`roundingAtDist[2] = 2`).
     - `CRYSTAL_DOOR` is `SOLID` without `LOS_BLOCKING`; walls, closed doors, `HIGH_GRASS`, `FURROWED_GRASS` block LOS.
     - `viewDistance` rules: `8` default, `5` `DARK` floor, `6` Torch `Light` buff (`250` turns), `2` Blindness.
     - 3-state tile memory (`0` unseen, `1` visited/mapped dim, `2` currently visible in `heroFOV`).
  5. **8-Directional A* `PathFinder`, `Ballistica`, `Door`, `HighGrass`, `Chasm` (`src/mechanics/`)**:
     - 8-dir (`N/NE/E/SE/S/SW/W/NW`) A* `PathFinder` (forward pathing + fleeing `getStepBack` + BFS distance map).
     - Exact Bresenham `Ballistica` rays with SPD stop flags (`STOP_TARGET`, `STOP_CHARS`, `STOP_SOLID`, `PROJECTILE`, `MAGIC_BOLT`, `STOP_BALLISTIC`).
     - `Door`: auto-open (`DOOR` → `OPEN_DOOR`, `spd.door_open`) & auto-close (`OPEN_DOOR` → `DOOR` ONLY if no `Heap` and no `Char` remains on tile — item `Heap` props door open!).
     - `HighGrass.trample`: converts `HIGH_GRASS` → `FURROWED_GRASS` for Huntress (or `GRASS` for others), `FURROWED_GRASS` → `GRASS` for non-Huntress with no drops, Dew (`1/6`, halved on `grass` feeling) & Seed (`1/25`) drops.
     - `Chasm`: jump confirmation rule (`!flying` or `Levitation` expiring), `WeakFloor→PitRoom` flag, exact landing math (Feather Fall immunity vs Bleeding + Cripple + upfront damage).
  6. **Tests**: Comprehensive unit tests + 500-seed levelgen fuzz test (`rng.test.ts`, `levelgen.test.ts`, `mechanics.test.ts`).

---

## Sub-Milestone `M2B` — Actor Scheduler, Items/Random ID, All 6 Hero Classes, Combat & Complete Sewers Bestiary (F10, F11, F12, F13)
- **Dependencies**: `M2A` verified & committed.
- **Exclusive Owned Paths**:
  - `packages/spd-core/src/items/**`
  - `packages/spd-core/src/actors/**`
  - `packages/spd-core/src/combat/**`
  - `packages/spd-core/tests/actor*.test.ts`
  - `packages/spd-core/tests/items*.test.ts`
  - `packages/spd-core/tests/heroes*.test.ts`
  - `packages/spd-core/tests/combat*.test.ts`
  - `packages/spd-core/tests/bestiary*.test.ts`
- **Read-Only on `M2A` paths** (`src/{rng,level,mechanics}/**`).
- **Deliverables**:
  1. **Float-Time Priority `Actor` Queue (`src/actors/actor-scheduler.ts`)**: `TICK=1.0`, `0.001` snap, 6 priority tiers (`VFX=100 > HERO=0 > BLOB=-10 > MOB=-20 > BUFF=-30 > DEFAULT=-100`), fractional speeds (Crab `2.0x`, Gloves `0.5x`), deterministic serialization.
  2. **Items, Belongings & Per-Run Random ID (`src/items/`)**:
     - Per-run randomized 12-color Potion / 12-rune Scroll / 12-gem Ring identification pools (`ItemStatusHandler`).
     - T1–T2 melee weapons & armors, `BrokenSeal`, `SpiritBow`, missiles (`ThrowingStone`, `ThrowingKnife`, `ThrowingSpike`, T2 missiles), wands (`WandOfMagicMissile` + core Sewers wands), rings (12), artifacts (`CloakOfShadows`, `HolyTome`), food, `Waterskin` (`MAX_VOLUME=20`, `5% HT/drop`, partial drink only consuming drops needed), potions (12 + `ElixirOfFeatherFall`), scrolls (12), seeds, `ArcaneStylus`, `Torch`, keys (`Iron`/`Golden`/`Crystal`/`Worn`), gold, `GooBlob`, cursed equipment (cannot unequip while cursed), insufficient STR penalty/warning.
     - `Belongings`: `20`-slot Backpack + `+1` slot per sub-bag (`VelvetPouch`, `ScrollHolder`, `PotionBandolier`, `MagicalHolster`), 6 quickslots, ground `Heap` containers.
  3. **All 6 Playable Hero Classes (`src/actors/hero.ts` & `src/actors/buffs.ts`)**:
     - Universal Lv1 stats (`20 HP, 10 STR, 10 Atk, 5 Def`), universal gear (`ClothArmor`, `Food`, `VelvetPouch`, `Waterskin`, ID'd `ScrollOfIdentify`).
     - **Warrior** (`WornShortsword`, `BrokenSeal` regen shield, 3× `ThrowingStone`, pre-ID `PotionOfHealing`/`ScrollOfRage`).
     - **Mage** (`MagesStaff` imbued w/ `WandOfMagicMissile`, pre-ID `ScrollOfUpgrade`/`PotionOfLiquidFlame`).
     - **Rogue** (`Dagger` surprise bonus, `CloakOfShadows` stealth charges, 3× `ThrowingKnife`, pre-ID `ScrollOfMagicMapping`/`PotionOfInvisibility`).
     - **Huntress** (`Gloves` `0.5x` attack delay, infinite scaling `SpiritBow`, `FURROWED_GRASS`, pre-ID `PotionOfMindVision`/`ScrollOfLullaby`).
     - **Duelist** (`Rapier` weapon ability lunge + charges, 3× `ThrowingSpike` [note upstream `HeroClass.java` uses 2 vs `PROJECT.md` 3 — check exact spec!], pre-ID `PotionOfStrength`/`ScrollOfMirrorImage`).
     - **Cleric** (`Cudgel`, `HolyTome` w/ Tier-1 spells: `Guiding Light`, `Holy Weapon`, `Holy Ward`, pre-ID `PotionOfPurity`/`ScrollOfRemoveCurse`).
     - XP & Level-Up (`maxExp(lvl) = 5 + 5*lvl`, `+5 HT/+1 Atk/+1 Def`, cap Lv30).
     - `Hunger` (`300` Hungry, `450` Starving `HT/1000` dmg/turn, **paused on locked boss floor**).
  4. **Combat Math & FloatingText (`src/combat/`)**:
     - `Char.hit()` (`INFINITE_EVASION` checked BEFORE `INFINITE_ACCURACY`), surprise attacks (sleeping/doorway/high-grass/invisible → `def=0`), `drRoll()`, `FloatingText` events (5 colors + `FLOATING_TEXT_ICON_IDS`), weapon-specific hit/miss SFX IDs.
     - Exact `Slime` damage compression (`4→4, 5→5, 7→6, 10→7, 14→8, 19→9, 25→10`).
  5. **Complete Sewers Bestiary (`src/actors/mob.ts`, `src/actors/bestiary.ts`)**:
     - 6-state AI (`SLEEPING`, `WANDERING`, `INVESTIGATING`, `HUNTING`, `FLEEING`, `PASSIVE`).
     - Exact SPD `v4.0.3` stats & mechanics for ALL 14 enemies + 2 NPCs: `Rat`, `AlbinoRat`, `Snake` (`def=25`), `Gnoll`, `GnollExile` (`PASSIVE`), `Crab` (`speed=2.0`), `HermitCrab`, `Swarm` (splits at `HP>=2` w/ `EXP=0` children; no split at `HP=1`), `Slime`, `CausticSlime`, `FetidRat` (+ `StenchGas`), `GnollTrickster` (ranged dart + kiting), `GreatCrab` (frontal parry `INFINITE_EVASION` bypassed only by surprise/invisible), `SadGhost` (quest NPC + weapon/armor reward), `RatKing` (Depth 5 secret NPC), and **`Goo` Boss** (`100 HP`, floor lock, `+1 HP/turn` water healing, `Ooze`, 2-turn telegraphed Pump-Up AoE aborted if `!HUNTING`, enrage `<=50% HP`, `WornKey` unlock), Depth 1 `mobLimit=0` pre-Amulet.
  6. **Tests**: Full unit test suites for scheduler, items/ID, all 6 heroes, hunger/waterskin, combat, and every enemy/NPC/boss.

---

## Sub-Milestone `M2C` — Dungeon Progression, `SpdGameSession` Public Facade, Serialization & Final M2 Audit
- **Dependencies**: `M2A` and `M2B` verified & committed.
- **Exclusive Owned Paths**:
  - `packages/spd-core/src/dungeon/**`
  - `packages/spd-core/src/engine/**`
  - `packages/spd-core/src/index.ts`
  - `packages/spd-core/tests/dungeon*.test.ts`
  - `packages/spd-core/tests/session*.test.ts`
  - `packages/spd-core/tests/fuzz*.test.ts`
  - *(May update `packages/spd-core/package.json` `main`/`types`/`exports` to point cleanly to `./src/index.ts` if not already set; may only fix verified integration defects in `M2A`/`M2B` if strictly necessary and documented.)*
- **Deliverables**:
  1. **`Dungeon` Multi-Floor State (`src/dungeon/`)**: Depths 1–5 deterministic generation & caching, floor transitions (descend, ascend, chasm fall incl. `WeakFloor→PitRoom`), chapter drops inventory accounting, Sad Ghost quest progression, Goo boss lock/unlock, full JSON serialization/deserialization.
  2. **`SpdGameSession` Public Facade (`src/engine/` & `src/index.ts`)**:
     - Implements `SpdSessionApi` from `@spd/shared/src/contracts.ts` (`getSnapshot()`, `getHudSnapshot()`, `dispatch(command)`, `serialize()`, plus `SpdGameSession.deserialize(json)` and `createGameSession()`).
     - Handles ALL 18 `PlayerCommand` variants returning `{ ok, reasonKey?, reasonParams?, events, turnAdvanced }`, NEVER throwing uncaught errors on invalid/malformed inputs.
     - Emits complete, coherent `DomainEvent[]` and `@spd/shared`-compatible `HudSnapshot` (verified round-trip with `encodeHudTitle`/`decodeHudTitle`).
     - Clean public barrel exports from `packages/spd-core/src/index.ts`: `SpdGameSession`, `Dungeon`, `SeededRng`, `ShadowCaster`, `PathFinder`, `Ballistica`, `ActorScheduler`, `Level`, `SewerLevel`, `SewerBossLevel`, `Combat`, `Hero`, `Bestiary`, `Items`, and types.
  3. **Integration, Replay & Campaign Fuzz Tests**: Full Depths 1–5 campaign simulation, all 6 classes session runs, serialization/replay bit-identity, zero `@minecraft/*` static/dynamic import check.
  4. **Final M2 Verification Wave**: Full 5-agent Verification Wave where `auditor_1` audits ALL of `packages/spd-core/**` as the complete M2 milestone deliverable!
