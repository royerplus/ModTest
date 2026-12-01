# Shattered Pixel Dungeon (v4.0.3) — Authoritative Specification Survey (`spec_miner_survey_2`)

- **Authoritative Source**: `https://github.com/00-Evan/shattered-pixel-dungeon`
- **Inspected Ref / Release**: `master` @ commit `0fbf411d7e785c4cd99e2459d5361e2c534d65f6` (Release `v4.0.3`, `appVersionCode = 932`, 2026-11-23 / tagged 2026-11-25)
- **Target Context**: First-person Minecraft Bedrock Edition recreation per `/home/antigravity/royerplus/ModTest/.agents/teamwork/ORIGINAL_REQUEST.md`
- **Handoff Type**: Hard (Phase 0 Survey complete)

---

## 1. Observation

All observations below were extracted directly via `gh api` from `00-Evan/shattered-pixel-dungeon` (`master`, `v4.0.3`, 2,188 tree entries: 1,957 blobs, 231 directories).

### 1.1 Repository Structure, Version & Licensing
- **Build & Runtime** (`build.gradle`): `appVersionName = '4.0.3'`, `appVersionCode = 932`, Java 11, libGDX `1.14.2`, multi-module Gradle project (`core/`, `SPD-classes/`, `android/`, `desktop/`, `ios/`, `services/`, `docs/`, `metadata/`).
- **Codebase Volume**:
  - `core/src/main/java/com/shatteredpixel/shatteredpixeldungeon/`: **1,223 Java files** across 72 sub-packages:
    - `(root)` (13: `Assets`, `Badges`, `Challenges`, `Chrome`, `Dungeon`, `GamesInProgress`, `QuickSlot`, `Rankings`, `SPDAction`, `SPDSettings`, `ShatteredPixelDungeon`, `Statistics`, etc.)
    - `actors/` (2: `Actor`, `Char`), `actors/blobs/` (23), `actors/buffs/` (88), `actors/hero/` (6) + `abilities/` (20 across 6 classes) + `spells/` (30 Cleric spells), `actors/mobs/` (71) + `npcs/` (16) + `quest/vault/` (9)
    - `effects/` (34) + `effects/particles/` (24)
    - `items/` (23) + 28 item sub-packages (`armor/` 13, `armor/curses/` 8, `armor/glyphs/` 13, `artifacts/` 16, `bags/` 5, `bombs/` 11, `food/` 12, `journal/` 5, `keys/` 5, `potions/` 13 + `brews/` 7 + `elixirs/` 9 + `exotic/` 13, `quest/` 11, `remains/` 7, `rings/` 13, `scrolls/` 14 + `exotic/` 13, `spells/` 14, `stones/` 14, `trinkets/` 19, `wands/` 16, `weapon/` 2 + `curses/` 10 + `enchantments/` 17 + `melee/` 33 + `missiles/` 16 + `missiles/darts/` 14)
    - `journal/` (5), `levels/` (19) + `builders/` (7) + `features/` (5) + `painters/` (8) + `rooms/` (161 total across `standard/` 40, `standard/entrance/` 20, `standard/exit/` 22, `special/` 24, `secret/` 14, `connection/` 8, `sewerboss/` 7, `quest/` 10, `quest/vault/` 16, `quest/vault/treasure/` 10) + `traps/` (34)
    - `mechanics/` (3, incl. `ShadowCaster`, `Ballistica`), `messages/` (3), `plants/` (14), `scenes/` (17), `services/` (2), `sprites/` (90), `tiles/` (12), `ui/` (54) + `ui/changelist/` (19), `utils/` (3), `windows/` (54).
  - `SPD-classes/src/main/java/com/watabou/`: **79 Java files** (engine primitives: `noosa`, `glwrap`, `gltextures`, `input`, `utils`).
  - **Grand total**: **1,302 Java files**.
- **License & Legal / Attribution Requirements**:
  - `LICENSE.txt`: **GNU General Public License v3.0 (GPLv3)**.
  - `docs/recommended-changes.md`: States that under GPLv3, derivative works **must retain all existing credits** in `core/src/main/java/com/shatteredpixel/shatteredpixeldungeon/scenes/AboutScene.java`, including:
    - Shattered Pixel Dungeon: Evan Debenham (dev), Aleksandar Komitov (splash & dungeon art), Lumine Haaristo (composer), PumpkinVolt (item pixel art), Celesti (sound effects), Alastair Braun (additional pixel art).
    - Pixel Dungeon: Watabou / Oleg Dolya (original dev, inspired by Brian Walker's Brogue), Cube Code (original music).
    - libGDX + Edu García (PD GDX) + Kevin MacMartin (Shattered GDX help) + Transifex community translators.
    - **Freesound.org audio attributions** (`AboutScene.java` lines 250–270):
      - **CC-BY (Attribution required)**: `SFX ATTACK SWORD 001.wav` (JoelAudio), `Pack: Slingshots and Longbows` (saturdaysoundguy), `Cracking/Crunching, A.wav` (InspectorJ), `Extracting a sword.mp3` (Taira Komori), `Pack: Uni Sound Library` (timmy h123).
      - **CC0**: 12 packs/samples (Black Snow, qubodup ×2, Adam N, lolamadeus, Mediapaja2009, JohnBuhr, wilhellboy, TheFilmLook, zachrau, Filipe Chagas ×2).
  - `README.md` (Nov 2026): Contains an explicit author statement against generative AI ("This project does not use genAI/LLMs in ANY way... If you do use AI, do not message me asking for help, advice, permission, etc."). Note: while GPLv3 legally governs the code/repo distribution terms, any redistribution of SPD's copyrighted sprites/audio/code must comply with GPLv3 (source disclosure + credit retention + CC-BY audio attributions) and should never claim endorsement by or solicit support from upstream.

---

### 1.2 Complete Assets Inventory (`core/src/main/assets/` & `Assets.java`)

All paths relative to `core/src/main/assets/` (verified against `Assets.java` and git tree):

1. **`environment/` (17 PNGs) + `environment/custom_tiles/` (11 PNGs)**:
   - Base tile unit: **16×16 px** (`DungeonTilemap.SIZE = 16`, `DungeonTileSheet.WIDTH = 16` columns per sheet).
   - Region tilesets: `tiles_sewers.png`, `tiles_prison.png`, `tiles_caves.png`, `tiles_caves_crystal.png`, `tiles_caves_gnoll.png`, `tiles_city.png`, `tiles_halls.png`.
   - Animated water textures: `water0.png` (Sewers), `water1.png` (Prison), `water2.png` (Caves), `water3.png` (City), `water4.png` (Halls).
   - Overlays & features: `terrain_features.png` (traps, plants, high/furrowed grass), `raised_terrain.png`, `visual_grid.png`, `wall_blocking.png`, `occlusion_shadows.png`.
   - `custom_tiles/` (11): `carpet.png`, `caves_boss.png`, `caves_quest.png`, `city_boss.png`, `city_quest.png`, `halls_special.png`, `prison_exit.png`, `prison_quest.png`, `rat_king_room.png`, `sewer_boss.png`, `weak_floor.png`.

2. **`sprites/` (78 PNGs)**:
   - **Items**:
     - `items.png`: **256×512 px** (`ItemSpriteSheet.TX_WIDTH=256`, `TX_HEIGHT=512`, `SIZE=16`, 16×32 grid, **422** `public static final int` sprite indices covering weapons, armor, rings, wands, potions, scrolls, seeds, stones, bombs, artifacts, food, keys, bags, trinkets, quest/remains items).
     - `item_icons.png`: **8×8 px** (`ItemSpriteSheet.Icons.SIZE=8`, 16 columns) corner-badge icons for identified scrolls, exotic scrolls, potions, and exotic potions.
   - **Heroes** (6 sheets + `avatars.png` + `pet.png` + `amulet.png`):
     - `warrior.png`, `mage.png`, `rogue.png`, `huntress.png`, `duelist.png`, `cleric.png`.
     - Layout (`HeroSprite.java`): **`12×15 px`** per frame; rows indexed by `Dungeon.hero.tier()` (armor tiers 0..6: naked/cloth/leather/mail/scale/plate/class armor). Animations per row:
       - `idle`: 1 fps, frames `[0, 0, 0, 1, 0, 0, 1, 1]` (loop)
       - `run`: 20 fps (`RUN_FRAMERATE = 20`, scaled by speed), frames `[2, 3, 4, 5, 6, 7]` (loop)
       - `die`: 20 fps, frames `[8, 9, 10, 11, 12, 11]` (once)
       - `attack` & `zap`: 15 fps, frames `[13, 14, 15, 0]` (once)
       - `operate`: frames `[16, 17, 16, 17]`, `fly`: frame `[18]`, `read`: frames `[19, 20×8, 19]`.
   - **Enemies, Bosses, NPCs & Summons** (69 sheets):
     - Sewers & general: `rat.png` (16×15; idle 2fps `[0,0,0,1]`, run 10fps `[6..10]`, atk 15fps `[2..5,0]`, die 10fps `[11..14]`), `gnoll.png` (12×15; idle 2fps, run 12fps `[4..7]`, atk 12fps `[2,3,0]`, die 12fps `[8..10]`), `snake.png` (12×11; idle 10fps, run 8fps `[4..7]`, atk 15fps `[8,9,10,9,0]`, die 10fps `[11..13]`), `crab.png` (16×16; idle 5fps `[0,1,0,2]`, run 15fps `[3..6]`, atk 12fps `[7..9]`, die 12fps `[10..13]`), `swarm.png` (16×16; idle/run 15fps `[0..5]`, atk 20fps `[6..9]`, die 15fps `[10..14]`), `slime.png`, `goo.png` (**20×14**; idle 10fps `[2,1,0,0,1]`, run 15fps `[3,2,1,2]`, `pump` 20fps `[4,3,2,1,0]` loop + warning tile emitters, `pumpAttack` 20fps `[4,3,2,1,0,7]`, atk 10fps `[8..10]`, die 10fps `[5..7]`).
     - Prison/Caves/City/Halls/Quest/Special: `skeleton.png`, `thief.png`, `guard.png`, `dm100.png`, `necromancer.png`, `tengu.png` (14×16, has `zap`), `bat.png`, `brute.png`, `shaman.png`, `spinner.png`, `dm200.png`, `dm300.png` (25×22, enraged 15fps idle/run, `zap` 15fps), `pylon.png`, `ghoul.png`, `elemental.png`, `warlock.png` (12×15, has `zap`), `monk.png`, `golem.png`, `king.png` (16×16), `undead.png`, `succubus.png`, `eye.png`, `scorpio.png`, `ripper.png`, `spawner.png`, `yog.png` (20×19), `yog_fists.png`, `larva.png`, `piranha.png`, `wraith.png`, `statue.png`, `mimic.png`, `bee.png`, `sheep.png`, `rot_heart.png`, `rot_lasher.png`, `crystal_wisp.png`, `crystal_guardian.png`, `crystal_spire.png`, `gnoll_guard.png`, `gnoll_sapper.png`, `gnoll_geomancer.png`, `fungal_spinner.png`, `fungal_sentry.png`, `fungal_core.png`, `vault_boss_elemental.png`, `vault_mirror.png`, `vault_tokens_door.png`, `ghost.png`, `wandmaker.png`, `blacksmith.png`, `imp.png`, `ratking.png`, `shopkeeper.png`, `wards.png`, `guardian.png`, `lotus.png`, `ninja_log.png`, `spirit_hawk.png`, `sentry.png`.

3. **`effects/` (6 PNGs)**:
   - `effects.png`, `fireball-short.png`, `fireball-tall.png`, `specks.png`, `spell_icons.png`, `text_icons.png` (**7×8 px** icons rendered beside `FloatingText` numbers for combat damage types, DoTs, heals, currency, and hit/miss reason icons).

4. **`interfaces/` (21 PNGs)**:
   - `arcs1.png`, `arcs2.png`, `badges.png`, `banners.png`, `boss_hp.png`, `buffs.png` (small), `large_buffs.png`, `change_icons.png`, `chrome.png` (9-patch window/button borders), `hero_icons.png`, `icons.png`, `locked_badge.png`, `menu_button.png`, `menu_pane.png`, `radial_menu.png`, `shadow.png`, `status_pane.png`, `surface.png`, `talent_button.png`, `talent_icons.png`, `toolbar.png`.

5. **`splashes/` (11 JPGs) + `splashes/title/` (4 PNGs)**:
   - Class splashes: `warrior.jpg`, `mage.jpg`, `rogue.jpg`, `huntress.jpg`, `duelist.jpg`, `cleric.jpg`.
   - Region transition splashes (`InterlevelScene`): `sewers.jpg`, `prison.jpg`, `caves.jpg`, `city.jpg`, `halls.jpg`.
   - v4.0 Title parallax layers (`TitleBackground.java`): `splashes/title/archs.png` (333×100), `back_clusters.png` (450×250), `mid_mixed.png` (273×242), `front_small.png` (112×116).

6. **`fonts/` (2 files) & `gdx/` (5 files) & `messages/` (216 files)**:
   - `fonts/pixel_font.png`, `fonts/pixel_font.ttf`; `gdx/cursor_mouse.png`, `cursor_controller.png`, `textfield.{atlas,json,png}`; 9 localization bundles (`actors`, `items`, `journal`, `levels`, `misc`, `plants`, `scenes`, `ui`, `windows`) × 24 languages (including `_es.properties`).

7. **`sounds/` — ALL 67 Sound Effects (Format: `.mp3`!)**:
   - **UI & Meta**: `click.mp3`, `badge.mp3`, `gold.mp3`, `levelup.mp3`, `mastery.mp3`, `death.mp3`, `health_warn.mp3`, `health_critical.mp3`, `challenge.mp3`.
   - **Movement & World**: `step.mp3`, `water.mp3`, `grass.mp3`, `trample.mp3`, `door_open.mp3`, `unlock.mp3`, `descend.mp3`, `falling.mp3`, `secret.mp3`, `trap.mp3`, `rocks.mp3`, `mine.mp3`, `tomb.mp3`, `alert.mp3`, `boss.mp3`.
   - **Combat**: `hit.mp3`, `miss.mp3`, `hit_slash.mp3`, `hit_stab.mp3`, `hit_crush.mp3`, `hit_magic.mp3`, `hit_strong.mp3`, `hit_parry.mp3`, `hit_arrow.mp3`, `atk_spiritbow.mp3`, `atk_crossbow.mp3`, `sturdy.mp3`.
   - **Items, Spells & Effects**: `item.mp3`, `dewdrop.mp3`, `eat.mp3`, `drink.mp3`, `read.mp3`, `lullaby.mp3`, `shatter.mp3`, `zap.mp3`, `lightning.mp3`, `cursed.mp3`, `evoke.mp3`, `meld.mp3`, `blast.mp3`, `plant.mp3`, `ray.mp3`, `beacon.mp3`, `teleport.mp3`, `charms.mp3`, `puff.mp3`, `burning.mp3`, `ghost.mp3`, `bones.mp3`, `bee.mp3`, `degrade.mp3`, `mimic.mp3`, `debuff.mp3`, `chargeup.mp3`, `gas.mp3`, `chains.mp3`, `scan.mp3`, `sheep.mp3`.
   - *Bedrock Audio Format Note*: SPD ships SFX as `.mp3`; Minecraft Bedrock `sounds/sound_definitions.json` expects `.ogg` (Vorbis) or `.fsb` — audio assets must be transcoded `.mp3` → `.ogg` for Bedrock Resource Packs.

8. **`music/` — ALL 31 Music Tracks (Format: `.ogg`)**:
   - **Menu / Endgame**: `theme_1.ogg`, `theme_2.ogg` (`TitleScene`, `SurfaceScene`), `theme_finale.ogg` (`LastLevel`, post-Yog, and Sewer ascension finale).
   - **Sewers**: `sewers_1.ogg`, `sewers_2.ogg`, `sewers_3.ogg`, `sewers_tense.ogg`, `sewers_boss.ogg`.
   - **Prison**: `prison_1.ogg`, `prison_2.ogg`, `prison_3.ogg`, `prison_tense.ogg`, `prison_boss.ogg`.
   - **Caves**: `caves_1.ogg`, `caves_2.ogg`, `caves_3.ogg`, `caves_tense.ogg` (also `MiningLevel`), `caves_boss.ogg`, `caves_boss_finale.ogg`.
   - **Dwarven City**: `city_1.ogg`, `city_2.ogg`, `city_3.ogg`, `city_tense.ogg` (also `VaultLevel`), `city_boss.ogg`, `city_boss_finale.ogg`.
   - **Demon Halls**: `halls_1.ogg`, `halls_2.ogg`, `halls_3.ogg`, `halls_tense.ogg`, `halls_boss.ogg`, `halls_boss_finale.ogg`.

---

### 1.3 Dungeon Levels, Terrain & Procedural Generation

#### Regions, Depths, Branches & Map Sizes (`Dungeon.java`, `levels/*.java`)
| Region | Depths (`branch=0`) | Level Class(es) | Typical / Fixed Map Size | Room Counts (`RegularLevel`) | Shops / Special |
|---|---|---|---|---|---|
| **Sewers** | 1–4, Boss 5 | `SewerLevel`, `SewerBossLevel` | Dynamic ~28×28–44×44 (boss ~26×26–36×36) | 4–6 standard (avg 5), 1–2 special (avg 1.8); Boss: 2–3 standard + Goo room | Sad Ghost quest (depths 2–4); Rat King secret room (depth 5) |
| **Prison** | 6–9, Boss 10 | `PrisonLevel`, `PrisonBossLevel` | Dynamic ~32×32–46×46; Boss fixed **32×32** | 5–6 standard (avg 5.5), 1–3 special (avg 2.0) | Shop on depth 6; Wandmaker quest (7–9); Boss `viewDistance=12` |
| **Caves** | 11–14, Boss 15 | `CavesLevel`, `CavesBossLevel` | Dynamic ~34×34–48×48; Boss fixed **33×42** | 6–7 standard (avg 6.33), 2–3 special (avg 2.2) | Shop on depth 11; **`branch=1` `MiningLevel`** (Troll Blacksmith quest, 11–14) |
| **Dwarven City** | 16–19, Boss 20 | `CityLevel`, `CityBossLevel` | Dynamic ~36×36–50×50; Boss fixed **15×48** | 6–8 standard (avg 7), 2–3 special (avg 2.33) | Shop on depth 16; **`branch=1` `VaultLevel`** (v4.0 Imp Vault quest, 16–19, `GridBuilder`) |
| **Demon Halls** | 21–24, Boss 25 | `HallsLevel`, `HallsBossLevel` | Dynamic ~38×38–52×52; Boss fixed **32×32** | 8–9 standard (avg 8.33), 2–3 special (avg 2.5) | `LastShopLevel` (20/21 Imp shop); `viewDistance = min(26 - depth, viewDistance)` (5→4→3→2), Boss `min(4, v)` |
| **Amulet / Surface** | 26 / 0 | `LastLevel` / `SurfaceScene` | Fixed **16×64** (`viewDistance=4`) | Linear hall to Amulet pedestal | Ascend back to Depth 0 (`AscensionChallenge`) → `SurfaceScene` victory |

- **Dynamic Size Formula** (`RegularPainter.java` lines 80–116): Rooms are placed in abstract coordinates by `Builder`, shifted by `(-leftMost + padding, -topMost + padding)` where `padding = (feeling == CHASM ? 2 : 1)`, and `level.setSize(rightMost + 1, bottomMost + 1)`. On `Feeling.LARGE`, standard rooms increase by `ceil(n * 1.5)` and `+1` special room is added (pushing maps toward ~45×45–55×55).

#### Complete `Terrain` Enumeration (`Terrain.java` — ALL 40 IDs + 8 Flags)
Flags: `PASSABLE (0x01)`, `LOS_BLOCKING (0x02)`, `FLAMABLE (0x04)`, `SECRET (0x08)`, `SOLID (0x10)`, `AVOID (0x20)`, `LIQUID (0x40)`, `PIT (0x80)`.

| ID | Constant | Flags | Visual & Mechanical Behavior |
|---:|---|---|---|
| 0 | `CHASM` | `AVOID \| PIT` | Open pit to depth+1; stepping triggers `Chasm.heroJump()` confirmation (`WndOptions`) unless flying safely; mobs pushed in die immediately (`mobFall`). |
| 1 | `EMPTY` | `PASSABLE` | Standard walkable region floor. |
| 2 | `GRASS` | `PASSABLE \| FLAMABLE` | Short trampled grass; burns into `EMBERS`. |
| 3 | `EMPTY_WELL` | `PASSABLE` | Depleted magic well. |
| 4 | `WALL` | `LOS_BLOCKING \| SOLID` | Impassable dungeon wall blocking movement, projectiles, and FOV. |
| 5 | `DOOR` | `PASSABLE \| LOS_BLOCKING \| FLAMABLE \| SOLID` | Closed door: blocks FOV & projectiles; stepping onto it auto-opens (`Door.enter` → `OPEN_DOOR`, plays `door_open.mp3`), triggering surprise attack window when enemy steps through. |
| 6 | `OPEN_DOOR` | `PASSABLE \| FLAMABLE` | Open doorway; auto-closes (`Door.leave` → `DOOR`) when last char leaves and no heap rests on tile. |
| 7 | `ENTRANCE` | `PASSABLE` | Stairs ascending to `depth-1` (or Surface on depth 1). |
| 8 | `EXIT` | `PASSABLE` | Stairs descending to `depth+1`. |
| 9 | `EMBERS` | `PASSABLE` | Scorched ash left by burning grass/doors/barricades/bookshelves. |
| 10 | `LOCKED_DOOR` | `LOS_BLOCKING \| SOLID` | Requires matching floor `IronKey` (`HeroAction.Unlock`, plays `unlock.mp3`). |
| 11 | `PEDESTAL` | `PASSABLE` | Raised stone dais (holds statue/chest/quest/amulet/key). |
| 12 | `WALL_DECO` | `LOS_BLOCKING \| SOLID` | Region-themed decorative wall (sewer grates/pipes with water drips, prison torches, cave ore, city banners/windows, halls runes). |
| 13 | `BARRICADE` | `FLAMABLE \| SOLID \| LOS_BLOCKING` | Wooden barricade blocking storage rooms; destroyed by fire, bomb, Stone of Blast, or Disintegration. |
| 14 | `EMPTY_SP` | `PASSABLE` | Special flooring (planks, carpet, marble, stone tiles inside special rooms). |
| 15 | `HIGH_GRASS` | `PASSABLE \| LOS_BLOCKING \| FLAMABLE` | Tall grass blocking LOS; trampling (`HighGrass.trample`) converts to `GRASS` (or `FURROWED_GRASS` for Huntress), drops Dew (`1/6` base, half on GRASS feeling) and Seeds (`1/25` base), emits leaf particles. |
| 16 | `SECRET_DOOR` | `LOS_BLOCKING \| SOLID \| SECRET` | Looks identical to `WALL`; revealed via Search (`Hero.search`), passive awareness, or Magic Mapping (`Terrain.discover` → `DOOR`, plays `secret.mp3`). |
| 17 | `SECRET_TRAP` | `PASSABLE \| SECRET` | Looks like `EMPTY`; triggers when stepped on or revealed via Search (`Terrain.discover` → `TRAP`). |
| 18 | `TRAP` | `AVOID` | Visible active trap (`33` concrete subclasses in `levels/traps/`); stepping or throwing item triggers it and turns tile to `INACTIVE_TRAP` (or stays active for reusable traps). |
| 19 | `INACTIVE_TRAP` | `PASSABLE` | Spent/disarmed trap plate; safe to walk on. |
| 20 | `EMPTY_DECO` | `PASSABLE` | Decorative floor variant (cracks, moss, rubble). |
| 21 | `LOCKED_EXIT` | `SOLID` | Locked boss exit (`WornKey` / boss defeat unlocks to `UNLOCKED_EXIT`). |
| 22 | `UNLOCKED_EXIT` | `PASSABLE` | Unlocked boss exit stairs leading to next region. |
| 23 | `CUSTOM_DECO` | `SOLID` | Solid invisible collision tile overlaid by `CustomTilemap` visuals (reuses legacy sign ID). |
| 24 | `WELL` | `AVOID` | Active magic well (Health or Awareness); stepping into it consumes effect → `EMPTY_WELL`. |
| 25 | `STATUE` | `SOLID` | Decorative non-LOS-blocking stone statue. |
| 26 | `STATUE_SP` | `SOLID` | Special-floor variant statue. |
| 27 | `BOOKSHELF` | `FLAMABLE \| SOLID \| LOS_BLOCKING` | Library bookcase; burnable (reveals hidden Runestone rooms). |
| 28 | `ALCHEMY` | `SOLID` | Alchemy pot; clicking/interacting opens `AlchemyScene`. |
| 29 | `WATER` | `PASSABLE \| LIQUID` | Shallow water: extinguishes Burning, washes off Ooze/Corrosion, boosts Lightning/Frost, heals Goo, plays `water.mp3` ripples. |
| 30 | `FURROWED_GRASS` | `PASSABLE \| LOS_BLOCKING \| FLAMABLE` | Looted tall grass left by Huntress (blocks LOS, no further drops; non-Huntress tramples to `GRASS`). |
| 31 | `CRYSTAL_DOOR` | `SOLID` | Transparent locked door (does **NOT** block LOS — player can preview loot inside); requires `CrystalKey`. |
| 32 | `CUSTOM_DECO_EMPTY` | `PASSABLE` | Un-overridable passable floor reserved for custom tile visuals. |
| 33 | `REGION_DECO` | `SOLID` | Region-specific solid prop (pipes, pillars, crystals, braziers). |
| 34 | `REGION_DECO_ALT` | `SOLID` | Alternate / special-floor region solid prop. |
| 35 | `MINE_CRYSTAL` | `SOLID` | Mineable crystal wall in `MiningLevel` (requires Pickaxe). |
| 36 | `MINE_BOULDER` | `SOLID` | Mineable boulder in `MiningLevel` (requires Pickaxe). |
| 37 | `ENTRANCE_SP` | `PASSABLE` | Special-floor variant entrance stairs. |
| 38 | `HERO_LKD_DR` | `LOS_BLOCKING \| SOLID` | Door temporarily locked by hero using the `SkeletonKey` artifact. |
| 39 | `CUSTOM_DECO_WTR` | `SOLID` | Solid custom-visual tile allowing water rendering passthrough. |

#### Level Generation Pipeline (`RegularLevel.java`, `levels/builders/`, `levels/rooms/`)
1. **Feeling Roll** (`Level.java` lines 259–299): On `depth > 1`, 50% chance of a special feeling (~7.15% each across 7 non-NONE feelings: `CHASM`, `WATER`, `GRASS`, `DARK`, `LARGE`, `TRAPS`, `SECRETS`; `NONE` otherwise, modifiable by `MossyClump`/`TrapMechanism` trinkets).
2. **Room Selection** (`RegularLevel.initRooms()`):
   - 1 `EntranceRoom` (19 region/style variants in `rooms/standard/entrance/`) + 1 `ExitRoom` (21 variants in `rooms/standard/exit/`).
   - `standardRooms()` `StandardRoom`s (39 types; `SizeCategory`: `NORMAL` 4–10 [weight 1], `LARGE` 10–14 [weight 2], `GIANT` 14–18 [weight 3]).
   - `ShopRoom` if `depth == 6 || 11 || 16`.
   - `specialRooms()` `SpecialRoom`s (23 types: `Armory`, `Crypt`, `CrystalChoice`, `CrystalPath`, `CrystalVault`, `DemonSpawner`, `Garden`, `Laboratory` [1 guaranteed per region on floor 3 or 4], `Library`, `MagicWell`, `MagicalFire`, `Pit`, `Pool`, `Runestone`, `Sacrifice`, `Sentry`, `Shop`, `Statue`, `Storage`, `ToxicGas`, `Traps`, `Treasury`, `WeakFloor`).
   - `SecretRoom.secretsForFloor(depth)` (+1 on `SECRETS` feeling) from 13 `SecretRoom` types (`RatKing`, `SecretArtillery`, `SecretChestChasm`, `SecretGarden`, `SecretHoard`, `SecretHoneypot`, `SecretLaboratory`, `SecretLarder`, `SecretLibrary`, `SecretMaze`, `SecretRunestone`, `SecretSummoning`, `SecretWell`).
3. **Topology Construction (`Builder`)**:
   - Standard floors pick 50/50 between `LoopBuilder` (closed loop of rooms + branches) and `FigureEightBuilder` (two intersecting loops; also used by `SewerBossLevel` and `MiningLevel`). `VaultLevel` uses `GridBuilder`. Also available: `BranchesBuilder`, `LineBuilder`.
   - Connection rooms (`rooms/connection/`, 7 concrete types: `Bridge`, `MazeConnection`, `Perimeter`, `RingBridge`, `RingTunnel`, `Tunnel`, `Walkway`) stitch non-adjacent rooms.
4. **Painting (`RegularPainter` + region subclasses)**: Computes bounding box + padding, calls `r.paint(level)`, places/paints doors (`REGULAR`, `HIDDEN`, `LOCKED`, `BARRICADE`, `CRYSTAL`), overlays cellular-automata `Patch` water (`30%` base, `85–90%` on `WATER`) and grass (`15–20%` base, `65–80%` on `GRASS`), scatters `nTraps()` (`NormalIntRange(2, 3 + depth/5)`), spawns guaranteed per-region progression items (`Dungeon.java`: **2 Potions of Strength**, **3 Scrolls of Upgrade**, **1 Arcane Stylus** per 5-floor chapter; 1 Stone of Intuition + 1 Trinket Catalyst on floors 1–3; 1 Stone of Enchantment in chapter 2–3), then spawns mobs.

---

### 1.4 Turn-Based Engine, Vision (FOV), Combat Math & Enemy Roster

#### Actor Turn Scheduler (`Actor.java`)
- **Time Model**: Continuous floating-point timeline (`now`), discrete standard turn `TICK = 1f`.
- **Priority Ordering** (ties at identical `time` broken by highest `actPriority` first):
  - `VFX_PRIO = 100` → `HERO_PRIO = 0` → `BLOB_PRIO = -10` → `MOB_PRIO = -20` → `BUFF_PRIO = -30` → `DEFAULT = -100`.
- **Time Advancement**: `spend(float time)` / `spendConstant(float time)` adds `time` to `actor.time` and snaps to integer if `Math.abs(time % 1f) < 0.001f` (preventing float drift). `postpone(time)` advances `actor.time` to `max(this.time, now + time)`.
- **Speed Modifiers**: Moving spends `1f / speed()`, attacking spends `attackDelay()` (modified by weapon speed, Ring of Furor, Haste, Slow, etc.). Faster actors (e.g., Sewer Crab `baseSpeed = 2f`) act twice per standard `1f` hero turn.
- **Animation Synchronization** (`Actor.process()`): Before executing a `Char`'s turn, the actor thread waits (`sprite.wait()`) while `char.sprite.isMoving == true` so visual movement completes smoothly before the next turn resolves.

#### Vision / FOV & 3-State Fog of War (`ShadowCaster.java`, `Level.java`, `Light.java`)
- **Algorithm**: 8-octant recursive shadowcasting (`ShadowCaster.castShadow`) using precomputed circular `rounding[distance][row]` tables.
  - *Edge case*: At `distance == 2`, corners are explicitly filled (`roundingAtDist[2] = 2`) so diagonal movement isn't unfairly penalized.
- **`viewDistance` Rules**:
  - Default: **`8` tiles** (`Level.java` line 159).
  - `Challenges.DARKNESS`: base **`2` tiles**.
  - `Level.Feeling.DARK`: `Math.round(5 * viewDistance / 8f)` → **`5` tiles** (normal) or **`1` tile** (Darkness challenge).
  - `HallsLevel` (Depths 21–24): `Math.min(26 - depth, viewDistance)` → 5, 4, 3, 2 tiles.
  - `HallsBossLevel` & `LastLevel`: `Math.min(4, viewDistance)`.
  - `PrisonBossLevel`: **`12` tiles**.
  - **Torch / `Light` buff** (`Light.java`): lasts **`250f` turns**, raises `viewDistance = Math.max(Dungeon.level.viewDistance, 6)`.
- **3-State Tile Memory** (`Level.java`):
  1. **Unseen**: `!visited[i] && !mapped[i] && !heroFOV[i]` (opaque black fog).
  2. **Explored / Mapped (Fog)**: `(visited[i] || mapped[i]) && !heroFOV[i]` (dimmed static terrain/items remembered; live enemies hidden unless Mind Vision/Foresight).
  3. **Currently Visible**: `heroFOV[i] == true` (full brightness, live enemies/effects visible; visiting sets `visited[i] = true`).

#### Combat Math & Floating Damage Text (`Char.java`, `Mob.java`, `CharSprite.java`, `FloatingText.java`)
1. **Hit Check (`Char.hit(attacker, defender, accMulti, magic)`)**:
   - `magic == true` defaults `accMulti = 2f`; melee `accMulti = 1f`.
   - **Surprise Attack**: If `defender` is a `Mob` and `mob.surprisedBy(attacker)` is true — i.e., `attacker == Dungeon.hero && (attacker.invisible > 0 || !mob.enemySeen || !mob.fieldOfView[attacker.pos]) && attacker.canSurpriseAttack()` (e.g., sleeping mob, stepped through closed `DOOR` or `HIGH_GRASS` breaking LOS, or invisible) — `Mob.defenseSkill()` drops to `0` (and invisible hero gets `INFINITE_ACCURACY`), guaranteeing a hit!
   - **Infinity Precedence**: `INFINITE_EVASION` (e.g., Monk Focus, Great Crab frontal parry, Round Shield Guard) **beats** `INFINITE_ACCURACY` (checked first!).
   - **Roll**: `acuRoll = Random.Float(acuStat) * mods`, `defRoll = Random.Float(defStat) * mods`; hit if **`acuRoll >= defRoll`**.
   - Modifiers applied to both: `Bless ×1.25`, `Hex ×0.8`, `Daze ×0.5`, Champion/Ascension factors, `FerretTuft` evasion multiplier.
2. **Damage Pipeline (`Char.attack()`)**:
   - Base roll `dmg = damageRoll()` (or `Preparation.damageRoll()`), then `dmg = dmg * dmgMulti + dmgBonus`.
   - Multipliers: Berserk, Fury (`×1.5`), Weakness (`×0.67`), ChallengeArena (`×0.67`), Endure, etc.
   - `effectiveDamage = enemy.defenseProc(this, Math.round(dmg))` (if `< 0`, hit cancelled).
   - Armor reduction: `effectiveDamage = Math.max(effectiveDamage - enemy.drRoll(), 0)` (note: magic & armor-piercing physical sources bypass `drRoll()`).
   - Post-armor: Viscosity deferral, `Vulnerable ×1.33`, then `attackProc(enemy, effectiveDamage)`, then `enemy.damage(effectiveDamage, this)`.
   - On hit: blood burst particle + sprite flash + weapon-specific hit sound (`hit.mp3`, `hit_slash.mp3`, `hit_stab.mp3`, `hit_crush.mp3`, `hit_magic.mp3`, `hit_strong.mp3`, `hit_arrow.mp3`, pitch randomized `0.87–1.15`, or `hit_parry.mp3` if blocked to 0). On miss: `miss.mp3` + neutral status text (`"dodged"` / `"blocked"` / `"parried"` / rare `"dooked"` with Ferret Tuft).
3. **Floating Combat Text (`CharSprite.showStatusWithIcon` & `FloatingText.java`)**:
   - Colors: `DEFAULT = 0xFFFFFF` (white), `POSITIVE = 0x00FF00` (green: heal/shield/XP), `NEGATIVE = 0xFF0000` (red: damage), `WARNING = 0xFF8800` (orange: alerts/boss charge), `NEUTRAL = 0xFFFF00` (yellow: dodge/block/status).
   - Motion: floats upward `16 px` (`DungeonTilemap.SIZE` = 1 tile) over **`1.0f` second** (`LIFESPAN = 1f`).
   - Accompanied by a **7×8 px icon** from `effects/text_icons.png` distinguishing `PHYS_DMG`, `PHYS_DMG_NO_BLOCK`, `MAGIC_DMG`, `PICK_DMG`, 13 DoT/debuff icons (`HUNGER`, `BURNING`, `SHOCKING`, `FROST`, `WATER`, `BLEEDING`, `TOXIC`, `CORROSION`, `POISON`, `OOZE`, `DEFERRED`, `CORRUPTION`, `AMULET`), positive icons (`HEALING`, `SHIELDING`, `EXPERIENCE`, `STRENGTH`), currency (`GOLD`, `ENERGY`), and hit/miss reason icons (`HIT_SUPR` surprise attack, `HIT_WEP`, `HIT_ARM`, `HIT_BLS`, `HIT_HEX`, `HIT_DAZE`, `HIT_ACC`, `HIT_EVA`, etc.).

#### Enemy AI States & Roster (`Mob.java`, `MobSpawner.java`)
- **6 AI States** (`Mob.java` lines 119–125):
  1. `SLEEPING` (default on spawn; wakes when hero enters FOV/noise radius or takes damage; guarantees surprise attack if struck asleep).
  2. `WANDERING` (patrols random walkable target cells; checks for enemies each turn).
  3. `INVESTIGATING` (moves toward last heard noise/alert cell via `beckon()` before returning to wandering).
  4. `HUNTING` (pursues/attacks `enemy`; remembers `target` cell if LOS broken, drops back to `WANDERING` if lost).
  5. `FLEEING` (triggered by `Terror`/`Dread`; moves away from threat; returns to `HUNTING`/`WANDERING` with `"rage"` warning on expiry).
  6. `PASSIVE` (does not aggro unless provoked, e.g., NPCs, inactive guardians, passive quest enemies).
- **Respawn Rule** (`MobSpawner.java`): Checks every `respawnCooldown()` (`50` turns base, `Level.TIME_TO_RESPAWN`); spawns mob ≥12 tiles away if `mobCount() < mobLimit()`. On Depth 1 before obtaining Amulet, `mobLimit() = 0` (no respawns after initial population).
- **Rare Alt Swap**: `1/50` (`2%`, scaled by `RatSkull` trinket) chance to replace a standard mob with its exotic rare variant; plus `2.5%` chance on floor 4/9/14/19 for a floor-ahead preview enemy (`Thief` on 4, `Bat` on 9, `Ghoul` on 14, `Succubus` on 19).

##### Region 1 — Sewers Complete Roster (Verified Exact Stats)
| Enemy | Floors / Role | HP | Def | Atk | Damage | DR | Speed | EXP | MaxLvl | Special Mechanics & Loot |
|---|---|---:|---:|---:|---|---:|---:|---:|---:|---|
| **Marsupial Rat** (`Rat`) | 1–3 (common) | 8 | 2 | 8 | 1–4 | 0–1 | 1.0 | 1 | 5 | Basic intro enemy. |
| **Albino Rat** (`Albino`) | 1–3 (rare alt of Rat) | 12 | 2 | 8 | 1–4 | 0–1 | 1.0 | 2 | 5 | 50% chance to inflict `Bleeding`; 100% drops `MysteryMeat`. |
| **Sewer Snake** (`Snake`) | 1–3 | 4 | **25** | 10 | 1–4 | 0 | 1.0 | 2 | 7 | Extreme evasion tutorial mob — teaches doorway/grass **surprise attacks**; 25% drops `Seed`. |
| **Gnoll Scout** (`Gnoll`) | 2–4 | 12 | 4 | 10 | 1–6 | 0–2 | 1.0 | 2 | 8 | 50% drops `Gold`. |
| **Gnoll Exile** (`GnollExile`) | 2–4 (rare alt of Gnoll) | 24 | 6 | 10 | 1–6 | 0–2 | 1.0 | 2+ | 8 | Starts `PASSIVE` (non-hostile unless attacked); drops bonus loot. |
| **Sewer Crab** (`Crab`) | 3–4 | 15 | 5 | 12 | 1–7 | 0–4 | **2.0** | 4 | 9 | Double movement speed; 16.7% drops `MysteryMeat`. |
| **Hermit Crab** (`HermitCrab`) | 3–4 (rare alt of Crab) | 25 | 5 | 12 | 1–7 | high | **1.0** | 4+ | 9 | Slower armored shell variant; drops armor. |
| **Swarm of Flies** (`Swarm`) | 3–4 (also 6) | 50 | 5 | 10 | 1–4 | 0 | 1.0 | 3 (0 on splits) | 9 | Flying; splits into two half-HP swarms on physical hit (`defenseProc`); 16.7%/(gen+1) drops `PotionOfHealing`. |
| **Slime** (`Slime`) | 4 | 20 | 5 | 12 | 2–5 | 0 | 1.0 | 4 | 9 | **Damage cap**: incoming dmg `≥ 5` compressed to `4 + (sqrt(8*(d-4)+1)-1)/2` (5/7/10/14/19/25 → 5/6/7/8/9/10); 20% drops weapon (decaying 1/4 per drop). |
| **Caustic Slime** (`CausticSlime`) | 4 (rare alt of Slime) | 20 | 5 | 12 | 2–5 | 0 | 1.0 | 4 | 9 | Slime + applies `Ooze` DoT on hit; drops `GooBlob`. |
| **Fetid Rat** (`FetidRat`) | Sad Ghost quest miniboss (2) | 20 | 5 | 12 | 1–4 | 0–2 | 1.0 | 4 | — | Applies `Ooze` on hit; emits `StenchGas` (20 vol) when damaged; immune to `StenchGas`. |
| **Gnoll Trickster** (`GnollTrickster`) | Sad Ghost quest miniboss (3) | 20 | 5 | 16 | dart | 0–2 | 1.0 | 5 | — | Ranged dart attack + kites away; inflicts `Poison` or `Burning`; 100% drops Missile weapon. |
| **Great Crab** (`GreatCrab`) | Sad Ghost quest miniboss (4) | 25 | 0* | 12 | 1–7 | 0–4 | 1.0 | 6 | — | **Parries ALL frontal melee (`INFINITE_EVASION`) AND wand/Cleric spell damage** while seeing hero — must be surprise-attacked! Drops 2× `MysteryMeat`. |
| **Goo** (`Goo`) | **Depth 5 Boss** | 100 (120 chal) | 8 (12 ≤50% HP) | 10 (15 ≤50%, ×2 pumped) | 1–8 (1–12 ≤50%, ×3 pumped) | 0–2 | 1.0 | 10 | — | Seals floor; **heals +1 HP/turn on `WATER`** (up to +3 w/ challenge); 33% chance to inflict `Ooze`; **2-turn telegraphed Pump-Up AoE** (radius 2 `Ballistica` + `GooSprite.pumpUp` tile emitters + screen shake); drops `GooBlob` + `WornKey`. |

##### Regions 2–5 Summary (`MobSpawner.java` + Boss classes)
- **Region 2 — Prison (6–10)**: `Skeleton` (explodes on death), `Thief` (steals item & flees; rare: `Bandit`), `DM100` (ranged lightning), `Guard` (chains pull & cripple), `Necromancer` (summons/heals Skeleton; rare: `SpectralNecromancer`), Wandmaker quest (`RotHeart` + `RotLasher`, `NewbornFireElemental`, `Wraith` mass grave), Boss: **Tengu** (HP 200/250, 2 phases: trap-room teleporting + open arena fire/bomb/shocker abilities, drops `TengusMask`).
- **Region 3 — Caves (11–15)**: `Bat` (fast + lifesteal), `Brute` (enrages at 0 HP; rare: `ArmoredBrute`), `Shaman` (Red/Blue/Purple ranged debuff bolts), `Spinner` (webs + poison), `DM200` (corrosive gas; rare: `DM201`), Blacksmith `MiningLevel` branch (`CrystalWisp`/`CrystalGuardian`/`CrystalSpire`, `GnollGuard`/`GnollSapper`/`GnollGeomancer`, `FungalSpinner`/`FungalSentry`/`FungalCore`), Boss: **DM-300** (HP 300/400, invulnerable supercharge phases requiring destroying 4 corner `Pylon`s, rockfall + toxic gas, drops `MetalShard`).
- **Region 4 — Dwarven City (16–20)**: `Ghoul` (pairs that revive each other), `Elemental` (Fire/Frost/Shock; rare: `ChaosElemental`), `Warlock` (ranged `Degrade` bolts), `Monk` (fast double-strike + `Focus` parry; rare: `Senior`), `Golem` (teleports self/hero), Imp `VaultLevel` branch (9 `Vault*` enemy types + `VaultLaser`/`VaultMirror`/`VaultSentry`), Boss: **Dwarf King** (HP 300/450, 3 phases: summon waves, invulnerable throne wave, deferred-damage finale, drops `KingsCrown`).
- **Region 5 — Demon Halls (21–25)**: `Succubus` (blink + `Charm`), `Eye` (Evil Eye charging `DeathGaze` laser), `Scorpio` (ranged kiting + Cripple; rare: `Acidic`), `DemonSpawner` + `RipperDemon` (leap + bleed), Boss: **Yog-Dzewa** (HP 1,000, summons `Larva` + 3 of 6 `YogFist`s: Burning/Soiled/Rotting/Rusted/Bright/Dark, invulnerable while fist lives).
- **Universal Special Mobs**: `Piranha` (PoolRoom), `Wraith` (Tombstones/Cursed), `Statue` / `ArmoredStatue` (StatueRoom), `Mimic` / `GoldenMimic` / `CrystalMimic` / `EbonyMimic`, `Bee`.

---

### 1.5 Hero Classes, Progression, Items & Systems

#### Playable Hero Classes (`HeroClass.java`, `HeroSubClass.java`) — **6 Classes in v4.0.3**
All heroes start at **Level 1**: `HP = HT = 20` (`+5 HT/lvl`, `HT = 20 + 5*(lvl-1) + HTBoost`), `STR = 10`, `attackSkill = 10` (`+1/lvl`), `defenseSkill = 5` (`+1/lvl`), `MAX_LEVEL = 30`, XP per level `maxExp(lvl) = 5 + 5*lvl`. Universal starting gear: `ClothArmor` (equipped, ID'd), `Food` (1 ration), `VelvetPouch`, `Waterskin`, and `ScrollOfIdentify` pre-identified.

| Class | Starting Weapon | Class Unique / Secondary | Quickslot Defaults | Pre-ID'd Consumables | Subclasses (Tengu's Mask) | Armor Abilities (King's Crown) |
|---|---|---|---|---|---|---|
| **Warrior** | `WornShortsword` | `BrokenSeal` (affixed to armor → regenerating shield) + 3× `ThrowingStone` | `[0]` ThrowingStone | `PotionOfHealing`, `ScrollOfRage` | Berserker, Gladiator | Heroic Leap, Shockwave, Endure |
| **Mage** | `MagesStaff` (imbued w/ `WandOfMagicMissile`) | Staff melee + zap | `[0]` MagesStaff | `ScrollOfUpgrade`, `PotionOfLiquidFlame` | Battlemage, Warlock | Elemental Blast, Wild Magic, Warp Beacon |
| **Rogue** | `Dagger` (surprise bonus) | `CloakOfShadows` (artifact) + 3× `ThrowingKnife` | `[0]` Cloak, `[1]` ThrowingKnife | `ScrollOfMagicMapping`, `PotionOfInvisibility` | Assassin, Freerunner | Smoke Bomb, Death Mark, Shadow Clone |
| **Huntress** | `Gloves` (fast 0.5× delay) | `SpiritBow` (infinite ammo, scales w/ level) | `[0]` SpiritBow | `PotionOfMindVision`, `ScrollOfLullaby` | Sniper, Warden | Spectral Blades, Nature's Power, Spirit Hawk |
| **Duelist** | `Rapier` (weapon abilities) | 2× `ThrowingSpike` (normally qty 3) | `[0]` Rapier, `[1]` ThrowingSpike | `PotionOfStrength`, `ScrollOfMirrorImage` | Champion, Monk | Challenge, Elemental Strike, Feint |
| **Cleric** | `Cudgel` | `HolyTome` (artifact, 30 Cleric spells in `actors/hero/spells/`) | `[0]` HolyTome | `PotionOfPurity`, `ScrollOfRemoveCurse` | Priest, Paladin | Ascended Form, Trinity, Power of Many |

#### Core Progression & Survival Systems
- **Hunger (`Hunger.java`)**: Accumulates `1f` per turn (`HUNGRY = 300f` orange icon + log warning; `STARVING = 450f` red icon + 1 immediate dmg + `HT/1000f` dmg/turn accumulated in `partialDamage`). Paused during locked boss arenas (`Dungeon.level.locked`), `WellFed`, `ChallengeArena`.
- **Talents (`Talent.java`)**: `MAX_TALENT_TIERS = 4`, `tierLevelThresholds = {0, 2, 7, 13, 21, 31}` (1 talent point per level-up from Lv2 onward; Tier 1 unlocked Lv1–6, Tier 2 Lv7–12, Tier 3 Lv13–20 [includes subclass talents], Tier 4 Lv21–30 [includes armor ability talents]; expandable via `PotionOfDivineInspiration`).
- **Dew & Waterskin (`Waterskin.java`)**: Holds `MAX_VOLUME = 20` dewdrops; drinking heals **5% `HT` per drop** (auto-consuming only as many drops as needed to reach full HP).
- **Ankh (`Ankh.java`)**:
  - **Blessed** (use `AC_BLESS` with full 20/20 `Waterskin`): auto-revives hero on death with 25% HP + brief invulnerability, keeping all gear.
  - **Unblessed**: opens `WndResurrect` letting hero keep **2 items**, resets floor to entrance, drops remaining gear in a `LostBackpack` at death tile.
- **Inventory & Equipment (`Belongings.java`, `Bag.java`)**:
  - Equipment slots: `weapon`, `armor`, `artifact`, `misc` (ring or artifact), `ring`, plus Duelist Champion `secondWep`.
  - Main `Backpack`: **`20` base slots** (`+1` slot per sub-bag held so bags don't consume space). 4 specialized containers (20 slots each): `VelvetPouch` (seeds/stones/runestones/dew), `ScrollHolder`, `PotionBandolier`, `MagicalHolster` (wands/missiles).
- **Per-Run Random Identification (`ItemStatusHandler.java`, `Potion.java`, `Scroll.java`, `Ring.java`)**:
  - **12 Potion colors**: `crimson`, `amber`, `golden`, `jade`, `turquoise`, `azure`, `indigo`, `magenta`, `bistre`, `charcoal`, `silver`, `ivory`.
  - **12 Scroll runes**: `KAUNAN`, `SOWILO`, `LAGUZ`, `YNGVI`, `GYFU`, `RAIDO`, `ISAZ`, `MANNAZ`, `NAUDIZ`, `BERKANAN`, `ODAL`, `TIWAZ`.
  - **12 Ring gems**: `garnet`, `ruby`, `topaz`, `emerald`, `onyx`, `opal`, `tourmaline`, `sapphire`, `amethyst`, `quartz`, `agate`, `diamond`.

#### Complete Item Taxonomy (`Generator.java` & `items/**`)
- **Melee Weapons (32 concrete, Tiers 1–5)**:
  - T1 (6): `WornShortsword`, `MagesStaff`, `Dagger`, `Gloves`, `Rapier`, `Cudgel`
  - T2 (7): `Shortsword`, `HandAxe`, `Spear`, `Quarterstaff`, `Dirk`, `Sickle`, `Pickaxe` (quest)
  - T3 (6): `Sword`, `Mace`, `Scimitar`, `RoundShield`, `Sai`, `Whip`
  - T4 (7): `Longsword`, `BattleAxe`, `Flail`, `RunicBlade`, `AssassinsBlade`, `Crossbow`, `Katana`
  - T5 (7): `Greatsword`, `WarHammer`, `Glaive`, `Greataxe`, `Greatshield`, `Gauntlet`, `WarScythe`
  - + **17 Enchantments**, **10 Curses**.
- **Armor (5 base Tiers + 6 Class Armors)**: `ClothArmor` (T1), `LeatherArmor` (T2), `MailArmor` (T3), `ScaleArmor` (T4), `PlateArmor` (T5); Class armors (`Warrior`, `Mage`, `Rogue`, `Huntress`, `Duelist`, `Cleric`); + **13 Glyphs**, **8 Curses**.
- **Missile Weapons (15 + 12 Tipped Darts + `SpiritBow`)**: `ThrowingStone`, `ThrowingKnife`, `ThrowingSpike`, `FishingSpear`, `ThrowingClub`, `Shuriken`, `ThrowingSpear`, `Kunai`, `Bolas`, `Javelin`, `Tomahawk`, `HeavyBoomerang`, `Trident`, `ThrowingHammer`, `ForceCube` + `Dart` & 12 `TippedDart`s.
- **Wands (13)**: `BlastWave`, `Corrosion`, `Corruption`, `Disintegration`, `Fireblast`, `Frost`, `Lightning`, `LivingEarth`, `MagicMissile`, `PrismaticLight`, `Regrowth`, `Transfusion`, `Warding`.
- **Rings (12)**: `Accuracy`, `Arcana`, `Elements`, `Energy`, `Evasion`, `Force`, `Furor`, `Haste`, `Might`, `Sharpshooting`, `Tenacity`, `Wealth`.
- **Artifacts (15)**: `AlchemistsToolkit`, `CapeOfThorns`, `ChaliceOfBlood`, `CloakOfShadows`, `DriedRose`, `EtherealChains`, `HolyTome`, `HornOfPlenty`, `LloydsBeacon` (legacy/removed from gen), `MasterThievesArmband`, `SandalsOfNature`, `SkeletonKey`, `TalismanOfForesight`, `TimekeepersHourglass`, `UnstableSpellbook`.
- **Consumables & Alchemy**:
  - 12 Base Potions + 12 Exotic Potions + 6 Brews + 8 Elixirs = **38** alchemy liquids.
  - 12 Base Scrolls + 12 Exotic Scrolls + 12 Runestones + 12 Crafted Spells = **48** scroll/rune/spell items.
  - 13 Plants/Seeds (`plants/`), 10 Bombs (`items/bombs/`), 12 Foods (`items/food/`), 17 Trinkets (`items/trinkets/` + `TrinketCatalyst`), 4 Key types (`IronKey`, `GoldenKey`, `CrystalKey`, `WornKey`), `Gold`, `EnergyCrystal`, `Torch`, `Stylus`, `Dewdrop`, `Honeypot`, `ArcaneResin`, `LiquidMetal`, `Amulet`, 11 Quest items, 6 Hero Remains items.

---

### 1.6 UI, Menus, Windows & Interaction Flow (Critical for First-Person Bedrock Design)

#### Entry & Transition Flow
1. **`TitleScene.java`**:
   - Background: `TitleBackground` — 6-layer vertical parallax scrolling (`SCROLL_SPEED = 15f`) over `archs.png`, `back_clusters.png`, `mid_mixed.png` (×2), `front_small.png` (×2) — replacing legacy `Archs` (`arcs1/2.png`, now used in secondary menus).
   - Centerpiece: `BannerSprites` logo (`TITLE_LAND`/`TITLE_PORT`) flanked by two animated flickering `Fireball` torches (`leftFB`, `rightFB`) + pulsing glow overlay (`TITLE_GLOW_*`).
   - Music: `theme_1.ogg` & `theme_2.ogg`.
   - Buttons (8 `StyledButton`s, each playing `Assets.Sounds.CLICK` on press): **Enter the Dungeon** (`btnPlay` → `HeroSelectScene` if 0 saves, else `StartScene`), **Support the Game** (`btnSupport`), **Rankings** (`btnRankings`), **Journal** (`btnJournal`), **News** (`btnNews`), **Changes** (`btnChanges`), **Settings** (`btnSettings`), **About** (`btnAbout`).
   - *User Request Alignment*: In Bedrock (`ORIGINAL_REQUEST.md`), the player interacts with this title screen using left-click/punch hits before entering the dungeon — e.g., a 2D world-space menu board in front of the player where left-click raycasts select the SPD buttons with `click.mp3`!
2. **`HeroSelectScene.java`** (or `StartScene.java` for save slots):
   - Displays all 6 `HeroClass` selector buttons + full-screen hero splash artwork (`splashes/<class>.jpg`) + class info (`WndHeroInfo`) + options pane (Custom Seed, Daily Run, Challenges) + **Start** button → transitions to `InterlevelScene` (`Mode.DESCEND`).
3. **`InterlevelScene.java`**:
   - **8 Modes**: `DESCEND`, `ASCEND`, `CONTINUE`, `RESURRECT`, `RETURN`, `FALL`, `RESET`, `NONE`.
   - **3 Phases**: `FADE_IN` → `STATIC` (runs level gen/load on background thread, displays region splash `splashes/<region>.jpg` + animated `"Descending..."` dots) → `FADE_OUT`; `GameScene` plays `Assets.Sounds.DESCEND` (`descend.mp3`) on arrival, or `Assets.Sounds.FALLING` (`falling.mp3`) on `Mode.FALL` before `Chasm.heroLand()`.
   - *User Request Alignment*: Replaces the 2D fade screen on stair traversal with a **smooth 3rd-person staircase descent/ascent cinematic** (3D recessed 1-tile staircase going down/up) synchronized with `descend.mp3`!

#### In-Game HUD Layout (`GameScene.java`, `StatusPane.java`, `MenuPane.java`, `Toolbar.java`, `BossHealthBar.java`, `GameLog.java`)
- **Top-Left (`StatusPane`)**:
  - Supports compact (`uiSize == 0`, 82×38 frame, 50×4 HP bar) and large (`uiSize > 0`, 160×39 frame, 128×9 HP bar, anchored bottom-left in large mode).
  - Elements: Hero portrait avatar (clickable → `WndHero`; *user request: substitute player's Minecraft skin!*), rotating `Compass` needle pointing to stairs, **HP bar + Shield bar (`shieldHP`) + translucent dark incoming-DoT preview (`Dot` at 25% alpha) + numeric `HP/HT` text**, **EXP bar + `expText` + Level number**, `BuffIndicator` row(s), `BusyIndicator` spinner + action progress arc.
  - *User Request Alignment*: Vanilla Minecraft hearts & hotbar slots MUST be hidden/suppressed — damage & health render exclusively in the SPD HUD!
- **Top-Right (`MenuPane`, `WIDTH = 31`)**:
  - Version text, **Depth badge** (`depthIcon` = current `Level.Feeling` icon + `depthText` floor number; clicking shows feeling description or `WndJournal`), optional active Challenge count, **`JournalButton` containing live `KeyDisplay`** (Iron/Golden/Crystal/Worn keys on current floor), **`MenuButton`** (opens `WndGame`), and directly underneath **`DangerIndicator`** (red tag `0xC03838` with skull icon + count of visible enemies; clicking cycles camera across visible enemies).
- **Top-Center (`BossHealthBar`)**:
  - Shown during boss encounters (`bar` 64×16 compact / 128×30 large): HP + Shield + incoming-DoT overlay + `BuffIndicator` + skull icon + active **blood particle emitter** (`bleed(true)`) when boss is enraged/below 50%; clickable → `WndInfoMob`.
- **Bottom Bar (`Toolbar` + optional `InventoryPane`)**:
  - Left-to-right tools: **`btnWait`** (Clock: tap = wait 1 turn; long-press = sleep/rest until healed or interrupted), **`btnSearch`** (Magnifying glass: 1st tap = examine cell mode; **2nd tap / long-press = 2-turn area Search**), **Quickslots (`QuickSlot.SIZE = 6` slots)** + `btnSwap` (page swap on narrow screens), **`btnInventory`** (Backpack icon + live `CurrencyIndicator` gold counter; opens `WndBag`).
- **Contextual Side Tags** (stacked above toolbar):
  - `AttackIndicator` (auto-displays adjacent/last enemy sprite; clicking attacks it immediately), `LootIndicator` (shows item/chest on hero's tile), `ActionIndicator` (class abilities like Combo/Weapon Ability/Cleric Spell), `ResumeIndicator` (resume interrupted path/action).
- **Bottom-Left Overlay (`GameLog`)**:
  - 3 lines (compact) or 5 lines (large) of color-coded log messages (`DEFAULT` white, `POSITIVE` green, `NEGATIVE` red, `WARNING` orange, `HIGHLIGHT` yellow).

#### Modal Windows (`windows/*.java` — 51 Concrete Subclasses) & World-Anchored 2D Adaptation
In SPD, `Window` (`ui/Window.java`) renders a `NinePatch` (`chrome.png`) modal panel with a `0.5f` alpha `ShadowBox` backdrop; tapping outside calls `onBackPressed()` → `hide()`. **Important Audio Observation**: In vanilla SPD, `StyledButton` / HUD buttons play `Assets.Sounds.CLICK` on press, whereas `Window` constructor itself does **not** play an open sound. Per `ORIGINAL_REQUEST.md` (*"las ventanas de interfazes se activaran pero fijas en el mundo en 2d ... como el de caer y eso ... el iniciar una ventana de interfaz ponle un efecto de sonido"*), every world-anchored 2D popup in Bedrock should emit an explicit open sound (e.g., `click.mp3` or distinct UI chime)!

Key Windows to faithfully reproduce:
1. **`WndOptions`** (Generic confirmation dialog; e.g., **Chasm Jump** in `Chasm.heroJump()`):
   - Verbatim English text (`levels.properties`): Title `"Chasm"`, Body `"Do you really want to jump into the chasm? A fall that far will be painful."`, Buttons `"Yes, I know what I'm doing"` / `"No, I changed my mind"`.
   - Includes a **`0.2f` second anti-misclick grace guard** (`elapsed > 0.2f`) before dismissing or accepting selection!
2. **`WndInfoMob`**: Mob sprite, name, live `HealthBar`, active `BuffIndicator`s, AI state + lore description.
3. **`WndInfoCell`**: Tile sprite, terrain name, description, plus any trap/plant/blob on that cell.
4. **`WndBag`**: Tabbed 5-column inventory grid (`COLS = 5`, `SLOT_WIDTH = 28`) with tabs for Backpack + owned sub-bags (`VelvetPouch`, `ScrollHolder`, `PotionBandolier`, `MagicalHolster`) + gold display.
5. **`WndUseItem`** (extends `WndInfoItem`): Item sprite, title, stats/description, and dynamic `RedButton` action row (`EQUIP` / `UNEQUIP` / `DRINK` / `READ` / `EAT` / `ZAP` / `THROW` / `DROP` / `PLANT` / `BLESS` / etc.).
6. **`WndHero`**: 3-tab window (`StatsTab`: Lv/XP/HP/STR/Gold/Depth; `TalentsTab`: Tiers 1–4 talent grid; `BuffsTab`: scrollable active buff list with remaining turns).
7. **`WndGame`**: Pause/Game menu (`Settings`, `Challenges` [if active], `New Game` / `Rankings`, `Main Menu`, `Exit`).
8. **`WndSadGhost`** / **`WndWandmaker`** / **`WndBlacksmith`** / **`WndQuest`**: Quest giver dialogue + reward item picker (`WndSadGhost` offers 2-button Weapon vs Armor choice with confirmation).
9. **`WndTradeItem`**: Shop buy / sell / sell-1 / sell-all / Master Thieves' Armband steal prompt.
10. **`WndResurrect`**: Unblessed Ankh death recovery — select 2 items to preserve + Confirm button.
11. **`AlchemyScene`** (*Note*: In SPD v4.0.3, Alchemy is a full `Scene` rather than a `WndAlchemy` popup! Features 3 `InputButton` slots, output preview, `Alchemical Energy` counter (`Dungeon.energy` + Toolkit), Combine button (`puff.mp3`), and recipe guidebook button).

#### Enemy & World Interaction Model (`CellSelector.java`, `GameScene.java`, `Hero.java`, `QuickSlotButton.java`)
- **Tile / Enemy Left-Click (`Hero.handle(cell)`)**:
  - Priority order on clicking `cell`:
    1. `Terrain.ALCHEMY` → walk to pot & open `AlchemyScene`.
    2. Visible `Mob` (or `Property.OBJECT`): if `mob.heroShouldInteract()` (NPC/ally) → `HeroAction.Interact`; else → **`HeroAction.Attack`** (walks toward enemy if distant, strikes immediately if in weapon reach).
    3. `MiningLevel` mineable wall w/ Pickaxe → `HeroAction.Mine`.
    4. `Heap` (item/chest/shop item) → `PickUp` / `Buy` / `OpenChest` (note: regular heaps won't auto-pickup when enemies are visible unless clicking your own tile).
    5. Locked door / Crystal door / Locked exit → `HeroAction.Unlock`.
    6. `LevelTransition` (stairs) when no visible enemies (or standing on stairs) and level unlocked → `HeroAction.LvlTransition`.
    7. Otherwise → `HeroAction.Move` (multi-turn pathfinding; stops on enemy sighting, damage, trap in fog, or chasm edge triggering `Chasm.heroJump()`).
- **Double-Click / Double-Tap Mechanics in SPD**:
  - **Quickslot Ranged Auto-Targeting (`QuickSlotButton.java`)**: 1st tap selects the wand/thrown weapon/bow and locks red targeting reticle onto `lastTarget` (`useTargeting()`); **2nd tap immediately fires** at `lastTarget` via `autoAim()`!
  - **Search (`Toolbar.btnSearch`)**: 1st tap enters Examine mode (clicking enemy/cell shows `WndInfoMob`/`WndInfoCell`); **2nd tap** performs a 2-turn area search around the hero.
  - **Right-Click (`GameScene.defaultCellListener.onRightClick`)**: Opens `RightClickMenu` / inspect (`WndInfoMob`, `WndInfoCell`, etc.).
  - *User Request Adaptation Note*: In `ORIGINAL_REQUEST.md`, the user writes *"para interactuar con un enemigo doble click como en el juego y asi"*. In first-person Bedrock, a **1st click** targeting/highlighting an enemy (showing HP/target indicator, or opening `WndInfoMob` / aiming) and **2nd click** confirming melee/ranged attack (or double-click to engage/inspect cleanly without accidental walks into enemies) bridges SPD's targeting feel cleanly into 1st-person controls!

---

## Features Discovered

| # | Category | Feature | Description | Inputs | Outputs | Error Behavior | Discovered Via |
|---|---|---|---|---|---|---|---|
| 1 | Repo/Legal | GPLv3 & Credits Retention | SPD v4.0.3 (`0fbf411d`) is GPLv3 with mandatory upstream + Freesound CC-BY/CC0 credits | Repo source/assets | Credits in `AboutScene` + GPLv3 compliance | Removing credits violates GPLv3; anti-genAI upstream policy in README | `LICENSE.txt`, `README.md`, `AboutScene.java`, `docs/recommended-changes.md` |
| 2 | Assets | Tilesets & Custom Tiles | 7 region tilesets (16×16 tiles), 5 water sheets, 5 overlays, 11 custom tilemaps | Tile ID + region | Textured floor/wall/water/deco geometry | `NULL_TILE = -1` fallback | `Assets.java`, `DungeonTileSheet.java`, `environment/` |
| 3 | Assets | Hero & Mob Sprite Animations | 6 hero sheets (12×15, 7 armor rows) + 69 mob/NPC/boss sheets with looping idle/run & one-shot atk/zap/die | Actor state + speed | Animated frames (1–20 fps) + VFX emitters | Missing anim falls back to `idle` | `HeroSprite.java`, `CharSprite.java`, `*Sprite.java` |
| 4 | Assets | Item Atlas & Overlay Icons | `items.png` (256×512, 16×16 grid, 422 indices) + `item_icons.png` (8×8 badge icons) | `Item.image` + ID state | 2D item icon + identified scroll/potion overlay | Index 0 = `SOMETHING` placeholder | `ItemSpriteSheet.java` |
| 5 | Assets | Audio Suite (67 SFX + 31 Music) | 67 `.mp3` SFX + 31 `.ogg` dynamic region/tense/boss/finale tracks | Game event / depth / boss state | Positional/UI audio & looping regional music | Bedrock requires `.mp3`→`.ogg` conversion | `Assets.java`, `sounds/`, `music/`, `levels/*.java` |
| 6 | LevelGen | 5 Regions + 2 Branches + Depth 26 | Depths 1–25 (5 chapters × 4 reg + 1 boss), Depth 26 (`LastLevel`), `branch=1` (`MiningLevel`, `VaultLevel`) | Run seed + depth + branch | Deterministic per-floor RNG (`seedForDepth`) & `Level` | Invalid depth/branch → `DeadEndLevel` | `Dungeon.java`, `levels/*.java` |
| 7 | LevelGen | 40 Terrain Types & 8 Bitmask Flags | Full terrain mechanics (Chasm, Door, CrystalDoor, HighGrass, SecretDoor, Trap, Water, Alchemy, Well, etc.) | Terrain ID `0..39` | Passability, LOS, flammability, solid, liquid, pit, secret flags | Unknown ID defaults to 0 flags | `Terrain.java`, `Door.java`, `HighGrass.java`, `Chasm.java` |
| 8 | LevelGen | Procedural Room & Builder Pipeline | `RegularLevel` picks Feeling (8 types), Standard/Special/Secret/Shop rooms, builds via `LoopBuilder`/`FigureEightBuilder`/`GridBuilder`, paints water/grass/traps | Depth + seed + Feeling | Variable-size grid (~28×28–55×55) with guaranteed region drops (2 PoS, 3 SoU, 1 Stylus, 1 Lab) | Retries `builder.build()` if layout fails; rejects disconnected `SpecialRoom` | `RegularLevel.java`, `RegularPainter.java`, `Level.java`, `Dungeon.java` |
| 9 | Core Engine | Priority Float-Time Actor Scheduler | Continuous `time` queue, `TICK=1f`, 6 priority tiers (`VFX`→`HERO`→`BLOB`→`MOB`→`BUFF`→`DEFAULT`) | Actor `spend(dt)` / `speed()` | Deterministic turn order; waits for `sprite.isMoving` | `.001f` snap prevents float drift; interrupt pauses thread | `Actor.java` |
| 10 | Core Engine | ShadowCaster FOV & 3-State Memory | 8-octant circular shadowcasting; `viewDistance` 8 default (2 Darkness, 5 DARK feeling, 5→2 Halls, 6 Torch `Light` 250t); `heroFOV`/`visited`/`mapped` | Origin `(x,y)`, `losBlocking[]`, `viewDistance` | Visible set + explored fog + black unseen tiles | Caps at `MAX_DISTANCE`; catches exceptions & clears FOV | `ShadowCaster.java`, `Level.java`, `Light.java` |
| 11 | Combat | Accuracy/Evasion, Surprise & DR Math | `Random.Float(acu) >= Random.Float(def)`; surprise sets mob def=0; `INFINITE_EVASION` beats `INFINITE_ACCURACY`; `max(dmg - drRoll, 0)` | Attacker, Defender, `dmgMulti`, `dmgBonus`, `accMulti` | Hit/Miss, damage, procs, blood burst, weapon SFX, death/XP | Negative `defenseProc` cancels hit; dead defender aborts procs | `Char.java`, `Mob.java` |
| 12 | Combat | Floating Damage Text & Icons | 1.0s upward float (1 tile = 16px) with 5 color codes + 7×8px `TEXT_ICONS` (phys/magic/DoT/heal/surprise/miss reason) | Color, text string, icon ID | Animated world-space floating damage/status popup | `NO_ICON = -1` renders text-only | `CharSprite.java`, `FloatingText.java` |
| 13 | AI & Mobs | 6-State Mob AI & Region Rosters | `SLEEPING`/`WANDERING`/`INVESTIGATING`/`HUNTING`/`FLEEING`/`PASSIVE`; 66 mob classes + 9 Vault + 15 NPCs; 1/50 rare alts; 2.5% early preview | Depth, FOV, noise (`beckon`), buffs | Patrol, aggro, pursuit, flee, special boss/miniboss attacks | Respawn requires ≥12-tile path; Depth 1 `mobLimit=0` pre-Amulet | `Mob.java`, `MobSpawner.java`, `actors/mobs/*.java` |
| 14 | Hero/Items | 6 Classes, 12 Subclasses, 18 Abilities, 4 Talent Tiers | Warrior/Mage/Rogue/Huntress/Duelist/Cleric; Lv1 20 HP / 10 STR / 10 Atk / 5 Def; `maxExp=5+5*lvl`; `MAX_LEVEL=30` | Class choice, XP, Mask, Crown | Unique starter gear, spells/abilities, talent points at `{2,7,13,21,31}` | Caps at Lv30; locked gear requires STR | `Hero.java`, `HeroClass.java`, `HeroSubClass.java`, `Talent.java` |
| 15 | Survival | Hunger, Dew/Waterskin, Ankh & Random ID | Hungry 300 / Starving 450 (`HT/1000` dmg/t); Waterskin 20 drops (5% HT/drop); Blessed vs Unblessed Ankh; 12 colors/runes/gems | Turns elapsed, food, dew, death, items | Status icons, heals, revive/LostBackpack, per-run disguised items | Hunger paused in locked boss rooms; unblessed Ankh drops rest of bag | `Hunger.java`, `Waterskin.java`, `Ankh.java`, `Potion/Scroll/Ring.java` |
| 16 | Items | Complete Item Economy (~240+ classes) | 32 melee (T1–5), 11 armors, 15 missiles + 12 darts, 13 wands, 12 rings, 15 artifacts, 38 potions/brews/elixirs, 48 scrolls/stones/spells, 13 plants, 10 bombs, 12 foods, 17 trinkets, 4 bags | Floor depth, shops, alchemy, drops | Collect/Equip/Use/Throw/Drop/Alchemize | Backpack 20 slots (+1 per bag); cursed gear cannot unequip | `Generator.java`, `Belongings.java`, `Bag.java`, `items/**` |
| 17 | UI/Scenes | Title → HeroSelect → Interlevel → Surface | 6-layer parallax `TitleBackground`, 8 title buttons, 6 hero cards, 8-mode `InterlevelScene` transitions, `SurfaceScene` ending | Click/punch/button press | Scene transitions, splash screens, music changes | Missing/corrupt save shows error in `InterlevelScene` | `TitleScene.java`, `TitleBackground.java`, `HeroSelectScene.java`, `InterlevelScene.java`, `SurfaceScene.java` |
| 18 | UI/HUD | Full SPD HUD & Indicators | `StatusPane` (avatar/compass/HP+shield+DoT/EXP/Lv/buffs), `MenuPane` (depth/feeling/keys/journal/menu/danger), `BossHealthBar`, `Toolbar` (Wait/Search/6 Quickslots/Bag+Gold), `GameLog`, contextual tags | Hero/Mob/Level state | Compact & Large HUD overlays replacing Minecraft native HUD | Auto-scales & handles cutouts; `AttackIndicator` hides if no enemy | `GameScene.java`, `StatusPane.java`, `MenuPane.java`, `Toolbar.java`, `BossHealthBar.java`, `GameLog.java`, `DangerIndicator.java` |
| 19 | UI/Windows | 51 Modal Windows & AlchemyScene | `WndOptions` (Chasm), `WndInfoMob`, `WndInfoCell`, `WndBag` (5-col tabs), `WndUseItem`, `WndHero` (3 tabs), `WndGame`, `WndSadGhost`, `WndTradeItem`, `WndResurrect`, `WndQuest`, plus `AlchemyScene` (3 inputs + energy) | User action / trigger | World-anchored 2D modal panels; button clicks play `click.mp3` | `Chasm` `WndOptions` ignores clicks for `0.2s`; outside tap closes (`onBackPressed`) | `Window.java`, `windows/*.java`, `AlchemyScene.java` |
| 20 | Controls | Single/Double-Click & Targeting Model | Click tile/mob (`Hero.handle`), double-tap Quickslot auto-aims & fires (`QuickSlotButton`), double-tap Search scans area, right-click inspects | Cell click / quickslot / right-click | Move, melee/ranged attack, interact, unlock, examine, search | Walking into visible trap in fog/chasm/enemy interrupts pathing | `CellSelector.java`, `Hero.java`, `QuickSlotButton.java`, `Toolbar.java` |

---

## Edge Cases

| # | Feature | Input | Observed Behavior |
|---|---|---|---|
| 1 | `ShadowCaster` FOV | `viewDistance == 2` (Darkness challenge or Depth 24 Halls) | Explicitly fills diagonal corners (`roundingAtDist[2] = 2`) so diagonal movement is not unfairly blind (`ShadowCaster.java`). |
| 2 | `Chasm` Jump Confirmation | Player steps toward chasm edge (`!flying` or `Levitation` expiring within current move delay) | Interrupts move and opens `WndOptions` (`"Do you really want to jump into the chasm?..."`); input is locked for `0.2f` seconds to prevent accidental double-tap suicide (`Hero.java:1892`, `Chasm.java:63`). |
| 3 | `WeakFloorRoom` Fall | Jumping from a `WeakFloorRoom` chasm tile | Sets `InterlevelScene.fallIntoPit = true`, landing player inside the sealed `PitRoom` (crystal/bone room) on `depth+1` instead of a random open tile (`Chasm.java:104`). |
| 4 | `Chasm` Landing Damage | Hero lands on `depth+1` without `ElixirOfFeatherFall` | Screen shake `(4, 1f)`, applies `Cripple`, `Bleeding` scaled inversely by HP% (`HT / (6 + 6*HP/HT)`), and upfront damage `max(HP/2, NormalIntRange(HP/2, HT/4))` — 50% bleed-out risk at 66% HP, instant-death risk below 25% HP (`Chasm.java:137`). |
| 5 | `Door` Auto-Close | Character leaves `OPEN_DOOR` tile while a dropped item (`Heap`) or 2nd `Char` is on it | Door stays **open** (`heaps.get(pos) == null && chars <= 1`); propping a door open with an item is an intentional SPD tactic (`Door.java:49`). |
| 6 | `CRYSTAL_DOOR` LOS | Closed `CRYSTAL_DOOR` between hero and room interior | Flagged `SOLID` **without** `LOS_BLOCKING` (`Terrain.java:81`), so player sees through the door to decide which `CrystalChoiceRoom` / `CrystalVaultRoom` to unlock. |
| 7 | `Char.hit()` Infinity Tie | Attacker has `INFINITE_ACCURACY` (surprise/invisible) vs Defender has `INFINITE_EVASION` (Great Crab frontal parry / Monk Focus) | `INFINITE_EVASION` is checked **before** `INFINITE_ACCURACY` (`Char.java:638`) — defender evades/parries (except Great Crab only parries when `enemySeen && enemy.invisible == 0`, so surprise/invisible still bypasses it!). |
| 8 | `Slime` Damage Compression | Incoming hit `>= 5` damage to `Slime` / `CausticSlime` | Compressed via `4 + (sqrt(8*(d-4)+1)-1)/2`: 5→5, 7→6, 10→7, 14→8, 19→9, 25→10 (`Slime.java:61`). |
| 9 | `Goo` Water Healing & Pump-Up | Goo stands on `WATER` or charges `pumpedUp` | Heals `+1` HP/turn (`+1→+3` escalating on Stronger Bosses) and removes `LockedFloor` time; `pumpedUp` checks bidirectional `Ballistica` up to distance 2 and aborts if `state != HUNTING` (`Goo.java:78–130`). |
| 10 | `Hunger` on Boss Floors | Fighting a boss while `Dungeon.level.locked == true` | Hunger accumulation and starvation ticks **completely pause** until floor unlocks (`Hunger.java:62`). |
| 11 | `Hero.handle()` Pickup & Stairs with Visible Enemies | Clicking a ground `Heap` or `LevelTransition` while `visibleEnemies.size() > 0` | Walks to the tile without auto-picking up (`HEAP`/`FOR_SALE`) or descending stairs unless `cell == hero.pos` (prevents accidental descent/pickup mid-combat; chests still open) (`Hero.java:1977–2008`). |
| 12 | `Window` Open Audio Discrepancy | Programmatically opening `WndOptions` (e.g., Chasm jump) in vanilla SPD vs user request | Vanilla SPD `Window` has **no** open sound (only button clicks play `click.mp3`), whereas `ORIGINAL_REQUEST.md` explicitly mandates playing a sound whenever any UI window opens — must be added deliberately in Bedrock! |
| 13 | Depth 1 Respawns | Clearing all initial mobs on Depth 1 before obtaining Amulet | `RegularLevel.mobLimit()` returns `0` on Depth 1 (`!Statistics.amuletObtained`), preventing infinite Floor 1 farming (`RegularLevel.java:202`). |
| 14 | `Actor` Float-Time Drift | Fractional speed multipliers (e.g., `1/1.5f` × 3 turns) | `spendConstant()` snaps `time` to nearest integer whenever `abs(time % 1f) < 0.001f` (`Actor.java:76`). |

---

## 2. Logic Chain

1. **Repository & Scale Verification** (from §1.1 & §1.2): Inspecting the complete git tree (`v4.0.3`, `0fbf411d`) establishes that full SPD is not a small minigame — it spans **1,302 Java files**, **26 depths + 2 quest branches**, **6 playable classes**, **66+ mob classes**, **~240+ items**, **51 modal windows**, **78 sprite sheets**, **67 SFX (`.mp3`)**, and **31 music tracks (`.ogg`)**.
2. **Engine Determinism & First-Person Mapping** (from §1.3 & §1.4): Because SPD's core gameplay loop is strictly decoupled into grid-based `Level` arrays (`map[w*h]`, `heroFOV[]`, `visited[]`, `mapped[]`), a float-time `Actor` queue (`TICK=1f`), deterministic `ShadowCaster` FOV, and clean combat math (`Char.attack`/`hit`), the entire simulation can run as an authoritative grid engine in Minecraft Bedrock Script API (`@minecraft/server`) while rendering each 16×16 SPD tile as an N×N×H 3D Minecraft block cell (with depth-extruded 2D billboards/models for enemies/items, looping Bedrock animation controllers for `idle`/`run`/`attack`/`die`, per-tile lighting/fog mirroring `heroFOV`/`visited`/`mapped`, and world-space `FloatingText` damage particles/entities).
3. **User-Requested Game Feel Alignment** (from §1.6 + `ORIGINAL_REQUEST.md`):
   - **Title screen via left-click punches** maps cleanly to `TitleScene` rendered as a world-space 2D interactive board (parallax backdrop + torch-lit banner + 8 buttons emitting `click.mp3`).
   - **World-anchored 2D popup windows** map cleanly to SPD's `Window` hierarchy (`WndOptions` Chasm prompt, `WndInfoMob`, `WndInfoCell`, `WndBag`, `WndUseItem`, `WndHero`, `WndGame`, `WndSadGhost`) — adding the requested window-open SFX on top of vanilla's `click.mp3` button SFX.
   - **Removing Minecraft hearts & hotbar slots** maps directly to replacing native HUD with JSON UI `StatusPane` (using player's skin as avatar + HP/Shield/DoT/EXP/Lv/Buffs), `MenuPane` (depth/feeling/keys/danger), `BossHealthBar`, `Toolbar` (Wait/Search/Quickslots/Bag), and `GameLog`.
   - **3rd-person staircase descent cinematic** replaces `InterlevelScene`'s 2D fade with a smooth animated camera path (`camera` command / Script Camera API) descending/ascending a 3D staircase cell while playing `descend.mp3`.
   - **Enemy double-click interaction** reconciles SPD's single-click attack / double-tap quickslot targeting / examine model into ergonomic 1st-person controls (1st click targets/inspects, 2nd click attacks or engages).
4. **Licensing & Scope Realism** (from §1.1 & §1.2): Directly copying SPD's raw `.png`/`.mp3`/`.ogg` assets or Java logic into a distributed Bedrock add-on triggers **GPLv3 copyleft** + mandatory `AboutScene` + Freesound CC-BY attributions (and `.mp3`→`.ogg` conversion). Furthermore, trying to implement all 26 floors, 6 classes, 240+ items, alchemy, 2 quest branches, and 5 bosses in a single pass is high-risk; a **phased vertical slice** delivers an immediately playable, ultra-faithful Sewers (Depths 1–5 + Goo) first before scaling outward.

---

## 3. Caveats

1. **Remote Inspection Only**: All findings were verified via `gh api` against `00-Evan/shattered-pixel-dungeon` (`master` @ `0fbf411d`); the Java game was not compiled or executed locally (per read-only survey mandate).
2. **Binary Pixel Dimensions**: Tile/sprite/icon frame dimensions (`16×16`, `12×15`, `20×14`, `256×512`, `7×8`, etc.) were verified directly from Java `TextureFilm` and `ItemSpriteSheet` constants rather than decoding every PNG binary header individually; exact sprite sheet total pixel dimensions for all 69 mob PNGs were not individually parsed, though every Sewers mob + all 5 bosses + Hero + Items + FloatingText icons were verified directly from their `*Sprite.java` constructors.
3. **Regions 2–5 Per-Mob Stat Tables**: Full stat-by-stat tables were extracted for **all 14 Region 1 (Sewers) enemies/minibosses/boss**, while Regions 2–5 were verified at the roster, spawn-table (`MobSpawner.java`), boss HP/EXP/def, and mechanic summary level. Detailed stat extraction for Prison/Caves/City/Halls mobs should be performed when entering Phases 2–5.
4. **Upstream Anti-AI Stance & GPLv3**: `README.md` expresses strong author opposition to genAI; the orchestrator and user should decide whether to (a) comply strictly with GPLv3 + CC-BY attributions if reusing SPD assets for private/open-source study, or (b) commission/create original inspired pixel art & SFX if aiming for clean non-GPL distribution.

---

## 4. Conclusion — Scope Realism & Recommended Phased Roadmap

### Honest Full-SPD Content Volume (`v4.0.3`)
- **Floors**: 26 main depths + 2 quest branch sub-floors (`MiningLevel`, `VaultLevel`) + `SurfaceScene`.
- **Entities**: 66 non-NPC mob classes + 9 Vault enemies + 15 NPCs (incl. **5 multi-phase bosses**), 33 traps, 13 plants, 86 buffs, 22 gas/fire/effect blobs.
- **Hero & Progression**: 6 classes, 12 subclasses, 18 armor abilities, 4 talent tiers, 30 Cleric spells.
- **Items**: ~240+ concrete item classes (32 melee weapons, 11 armors, 15 missiles, 12 darts, 13 wands, 12 rings, 15 artifacts, 38 liquids, 48 scrolls/stones/spells, 10 bombs, 12 foods, 17 trinkets, bags, keys, enchants/glyphs/curses) + full Alchemy crafting.
- **UI & Assets**: 17 scenes, 51 modal windows, 78 sprite sheets, 28 environment sheets, 21 interface sheets, 67 SFX, 31 music tracks.

### Recommended Phased Roadmap (for User Alignment)
- **Phase 1 — Complete Playable Vertical Slice (Core Engine + UI/Cinematics + Sewers Depths 1–5 + Goo Boss)**:
  - Full turn-based `Actor` scheduler, `ShadowCaster` 3-state FOV/lighting, exact combat math + 1st-person `FloatingText` damage popups with icons.
  - Complete UX signature requested by the user: left-click interactive `TitleScene` → `HeroSelectScene` → **smooth 3rd-person 3D staircase descent/ascent cinematic** → custom Bedrock JSON UI (`StatusPane` w/ user skin, `MenuPane`, `BossHealthBar`, `Toolbar`, `GameLog`, zero vanilla hearts/hotbar) → **world-anchored 2D modal windows with open SFX** (`WndOptions` Chasm jump, `WndInfoMob`, `WndInfoCell`, `WndBag`, `WndUseItem`, `WndHero`, `WndGame`, `WndSadGhost`) → double-click enemy interaction.
  - Procedural `SewerLevel` (Depths 1–4, `LoopBuilder`/`FigureEightBuilder`, core `Terrain` set, core standard/special/secret rooms) + `SewerBossLevel` (Depth 5 + Rat King).
  - Starter classes (e.g., **Warrior** + **Rogue** to showcase both melee/shield and stealth/surprise/ranged), Hunger, Dew/Waterskin, random Potion/Scroll/Ring ID, T1–T2 gear + core Sewers consumables/traps.
  - Full Sewers bestiary (Rat, Albino, Snake, Gnoll, Crab, Swarm, Slime, Caustic Slime, Sad Ghost quest minibosses, **Goo Boss**) with looping 2D-depth animations & transcoded `.ogg` Sewers SFX + music.
- **Phase 2 — Prison (Depths 6–10) + Tengu + Shops & Alchemy**: Shopkeeper/trading (`WndTradeItem`), Wandmaker quest, Prison mobs & traps, `Tengu` 2-phase boss, Subclasses, `AlchemyScene`, Mage & Huntress classes.
- **Phase 3 — Caves (Depths 11–15) + Mining Branch + DM-300**: Caves tileset/mobs, Blacksmith `MiningLevel`, `DM300` + Pylons, T3–T4 gear, Rings/Artifacts expansion.
- **Phase 4 — Dwarven City (Depths 16–20) + Vault Branch + Dwarf King**: City tileset/mobs, Imp `VaultLevel`, `DwarfKing` 3-phase boss, Armor Abilities, Duelist class.
- **Phase 5 — Demon Halls (Depths 21–25) + Yog-Dzewa + Depth 26 & Ascension/Surface**: Shrinking FOV + Torches, Demon Spawners, `YogDzewa` + 6 Fists, `LastLevel` + `AscensionChallenge` + `SurfaceScene`, Cleric class (30 spells), full Trinkets/Talents/Challenges.

---

## 5. Verification Method

To independently verify any claim in this report:
1. **Check repo version & commit**:
   ```bash
   gh api repos/00-Evan/shattered-pixel-dungeon/commits/master --jq '{sha: .sha, date: .commit.committer.date, message: .commit.message}'
   gh release list -R 00-Evan/shattered-pixel-dungeon --limit 5
   ```
2. **Verify full asset/package counts**:
   ```bash
   gh api "repos/00-Evan/shattered-pixel-dungeon/git/trees/master?recursive=1" --jq '[.tree[] | select(.path | startswith("core/src/main/assets/sounds/"))] | length' # expects 67
   gh api "repos/00-Evan/shattered-pixel-dungeon/git/trees/master?recursive=1" --jq '[.tree[] | select(.path | startswith("core/src/main/assets/music/"))] | length'  # expects 31
   ```
3. **Spot-check core authoritative files**:
   ```bash
   for p in \
     core/src/main/java/com/shatteredpixel/shatteredpixeldungeon/Assets.java \
     core/src/main/java/com/shatteredpixel/shatteredpixeldungeon/levels/Terrain.java \
     core/src/main/java/com/shatteredpixel/shatteredpixeldungeon/actors/Actor.java \
     core/src/main/java/com/shatteredpixel/shatteredpixeldungeon/actors/Char.java \
     core/src/main/java/com/shatteredpixel/shatteredpixeldungeon/mechanics/ShadowCaster.java \
     core/src/main/java/com/shatteredpixel/shatteredpixeldungeon/actors/mobs/MobSpawner.java \
     core/src/main/java/com/shatteredpixel/shatteredpixeldungeon/actors/hero/HeroClass.java \
     core/src/main/java/com/shatteredpixel/shatteredpixeldungeon/levels/features/Chasm.java \
     core/src/main/java/com/shatteredpixel/shatteredpixeldungeon/scenes/TitleScene.java; do
     echo "=== $p ===" && gh api "repos/00-Evan/shattered-pixel-dungeon/contents/${p}?ref=0fbf411d7e785c4cd99e2459d5361e2c534d65f6" --jq .size
   done
   ```
4. **Invalidation Conditions**: This specification reflects SPD `v4.0.3` (`0fbf411d`); any future SPD release (`v4.1+`) altering hero classes, rooms, quest branches, or `Assets.java` would require re-checking the changed files.
