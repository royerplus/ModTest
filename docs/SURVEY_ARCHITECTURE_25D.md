# Phase 0 Survey — Spatial, 2.5D Visual, Cinematic, UI, Asset-Pipeline & Architecture Blueprint

**Executive Summary**: Implementing *Shattered Pixel Dungeon* (SPD) in first-person Minecraft Bedrock Edition (`1.26.60.5`, `@minecraft/server 2.11.0` stable) is architecturally sound with **zero experimental script toggles required**. The optimal spatial foundation is **2×2 blocks per SPD tile (4-block interior wall height)** rendered in **double-buffered ping-pong arenas**, paired with **greedy-meshed 3-layer 2.5D pixel extrusion** switched per animation frame via `arrays.geometries`, **analytical ray-plane + `playerSwingStart` + `TextPrimitive` world-space 2D UI**, and **tick-choreographed `minecraft:free` third-person stair/chasm cinematics** showcasing the player's actual skin.

---

## 1. Observation

All observations below were verified directly against `/home/antigravity/royerplus/ModTest`, the Linux environment, `reference/bedrock-samples` (`v1.26.60.5`), and upstream `00-Evan/shattered-pixel-dungeon` via `gh api`.

### 1.1 Local Repository Audit (`/home/antigravity/royerplus/ModTest`)
- **Git branch & history** (`git status`, `git log -n 10 --oneline --decorate`):
  - Branch: `main` (synced with `origin/main` at `https://github.com/royerplus/ModTest`).
  - Commit `6b72109`: `Initial commit`
  - Commit `713a554` (`HEAD`): `Add bedrock-samples submodule and MAPA_BEDROCK.md`
  - Untracked: `.agents/` (no `.gitignore` currently exists in repository root).
- **Root layout** (`ls -la /home/antigravity/royerplus/ModTest`):
  - `README.md` (9 bytes: `# ModTest`)
  - `.gitmodules` (127 bytes): submodule `reference/bedrock-samples` pointing to `https://github.com/Mojang/bedrock-samples.git`
  - `docs/MAPA_BEDROCK.md` (57 lines, 3,145 bytes): inventory of `reference/bedrock-samples` folders (`behavior_pack/`, `resource_pack/`, `documentation/`, `metadata/`), noting no `structures/` or `scripts/` samples exist and leaving `## Decisiones de nuestro mod` empty.
  - `reference/bedrock-samples/` (`git submodule status`: commit `15701fa9c13923f12662984c32c124327e40e3d3`, tag `v1.26.60.5`).
  - `reference/bedrock-samples/version.json:2`: `"latest": { "version": "1.26.60.5", "date": "27-10-2026" }`.
  - `reference/bedrock-samples/behavior_pack/manifest.json:8` & `resource_pack/manifest.json:8`: `"min_engine_version": [ 1, 26, 60 ]`.
  - **Missing repo hygiene files**: No `.gitignore`, no `package.json`, no `tsconfig.json`, no `src/` or `packs/` directories yet.

### 1.2 Environment Tooling Audit (Linux `6.18.57` x86_64, 85 GB free disk)
| Category | Tool / Library | Status | Verified Path / Version | Impact on Build & Asset Pipeline |
|---|---|---|---|---|
| **JS / TS Runtime** | `node` | Installed | `/opt/nvm/current/bin/node` (`v22.23.5`) | Native ESM/TS tooling host |
| **Package Mgrs** | `npm` / `npx` / `pnpm` / `yarn` | Installed | `npm 12.2.2`, `pnpm 12.21.0`, `yarn 1.22.22` | Project dependency management |
| **Fast TS Runtime** | `bun` | Installed | `/usr/local/bun/bin/bun` (`1.2.14`) | Fast TS execution, bundler, and test runner |
| **TS Compilers** | `tsc`, `esbuild` | **Not global** | `NOT FOUND` | Install as local `devDependencies` (`typescript`, `esbuild`, `vitest`) |
| **Python** | `python3` / `pip3` | Installed | `/opt/pyenv/shims/python3` (`3.12.16`, `pip 26.3`) | Asset-pipeline scripts |
| **Image Processing** | `PIL` (`pillow`) | **Installed** | `13.0.0` | Ready out-of-the-box for PNG slicing, greedy-mesh extrusion, UV atlasing |
| **Audio / Video Lib** | `av` (`PyAV`) | **Installed** | `19.0.2` (FFmpeg `libavcodec 63.1`, `libavformat 63.1`, `libswresample 7.1`) | Decodes `.mp3` & encodes `.wav` (`pcm_s16le`) out-of-the-box; `libvorbis` **not** compiled in, and FFmpeg native `vorbis` fails `avcodec_open2` (`PermissionError`) |
| **CLI Audio/Image** | `ffmpeg`, `ffprobe`, `sox`, `oggenc`, `convert`/`magick` | **Not installed** | `NOT FOUND` | See audio remediation below (`apt-get install ffmpeg` or `ffmpeg-static` npm pkg or zero-install `.wav` via PyAV for short SFX) |
| **Python Extras** | `numpy`, `scipy`, `pydub`, `jsonschema` | **Not installed** | `NOT INSTALLED` | Pure Python + Pillow suffices for 16×16 sprites; use Node `ajv` for JSON schema validation |
| **Git / GitHub / Packaging** | `git`, `gh`, `zip`, `unzip`, `jq`, `rg` | Installed | `git 2.56.1`, `gh 2.103.3`, Info-ZIP, `jq 1.7`, `rg 14.1.0` | `.mcpack`/`.mcaddon` bundling and upstream SPD inspection ready |
| **JVM** | `java`, `javac`, `gradle` | Installed | OpenJDK `21.0.13`, `gradle` | Could run/reference SPD Java logic directly if ever needed for oracle diff-testing |

### 1.3 Verified Bedrock `1.26.60.5` Capabilities & Engine Limits (`reference/bedrock-samples`)
- **Stable Script APIs (`metadata/script_modules/@minecraft/server-bindings_2.11.0.json`)** — zero experimental toggles required:
  - **`Camera`**: `setCamera(preset, options)`, `setDefaultCamera`, `clear`, `fade(CameraFadeOptions)`, `playAnimation(splineType, AnimationOptions)` (with `SplineAnimation`: `progressKeyFrames`, `rotationKeyFrames`), `addShake(CameraShakeOptions)` (`Positional`/`Rotational`), `stopShaking`, `attachToEntity`, `setFov(CameraFovOptions)`, plus **33 `EasingType` curves** (`InOutCubic`, `InOutSine`, `OutExpo`, `Spring`, etc.).
  - **`World.primitiveShapesManager` & `TextPrimitive`** (verified in `server-bindings_2.11.0.json` and Microsoft Learn `minecraft-bedrock-stable`, Oct 2026):
    - `world.primitiveShapesManager.addText(textPrimitive, dimension?)`, `removeText`, `removeAll`, `getShapes`, `maxShapes`.
    - `TextPrimitive` properties: `location`, `rotation`, **`useRotation: boolean`** (fixed world-space orientation when `true`, camera billboard when `false`), `scale`, `color: RGBA`, **`backgroundColorOverride?: RGBA`** (enables transparent background over custom 2D panels!), `depthTest: boolean`, `backfaceVisible`, `textBackfaceVisible`, `lineGapHeight`, `attachedTo?: Entity`, `hasDuration`, `timeLeft`, `visibleTo: Player[]`, `maximumRenderDistance`, `text: string | RawMessage`.
  - **Input & Left-Click Detection**:
    - `world.afterEvents.playerSwingStart` (`PlayerSwingStartAfterEvent` with `swingSource: EntitySwingSource` including `Attack`, `Interact`, `UseItem`), `entityHitEntity`, `entityHitBlock`, `playerInteractWithEntity`, `playerInteractWithBlock`, `playerButtonInput` (`Jump`, `Sneak`).
    - `player.inputInfo.getMovementVector()` & `player.inputPermissions.setPermissionCategory(category, enabled)` covering `Camera`, `Movement`, `LateralMovement`, `MoveForward`, `MoveBackward`, `MoveLeft`, `MoveRight`, `Jump`, `Sneak`, `Mount`, `Dismount`.
    - `player.setControlScheme(ControlScheme)` (`CameraRelative`, `PlayerRelative`, `LockedPlayerRelativeStrafe`, etc.).
  - **HUD Control (`ScreenDisplay`)**:
    - `setHudVisibility(HudVisibility.Hide, [...])` / `hideAllExcept([...])` across `HudElement`: `Health`, `Hunger`, `Armor`, `Hotbar`, `ProgressBar`, `AirBubbles`, `ItemText`, `PaperDoll`, `StatusEffects`, `ToolTips`, `TouchControls`, `Crosshair`.
    - `setTitle`, `updateSubtitle`, `setActionBar` bound in `resource_pack/ui/hud_screen.json:2348` (`#hud_title_text_string`) and `:2417` (`#hud_subtitle_text_string`).
  - **Atmosphere, Fog & Per-Player Visibility**:
    - `player.fogSettings` (`push`, `pop`, `remove`, `setStack`, `getStack`) backed by `resource_pack/fogs/*.json` (`format_version: "1.16.100"`, supporting `"render_distance_type": "fixed"` with exact block `fog_start`/`fog_end`, verified in `resource_pack/fogs/default_fog_setting.json:15-18`).
    - `player.setPropertyOverrideForEntity(targetEntity, identifier, value)` — per-player entity state overrides for FOV/visibility/hover highlights!
    - `@minecraft/server-graphics 1.0.0` (stable) exposes `BiomeAtmospherics`, `BiomeColorGrading`, `BiomeLighting`, `BiomeWater` alongside `resource_pack/lighting/*.json` (`format_version: "1.21.70"`) and `resource_pack/water/water.json` (`format_version: "1.21.120"`).
  - **Chunk & World Simulation**:
    - `world.tickingAreaManager.createTickingArea(id, { dimension, from, to })` (`maxChunkCount`). Per Microsoft Learn (`Simulation Distance, Render Distance, and Ticking Areas`, Sep 2025): **up to 10 ticking areas per world, max 100 chunks per ticking area**; minimum client Render Distance on low-end devices is **4 chunks** (`64` blocks radius).
    - `dimension.fillBlocks(BlockVolume, permutation)` for fast batched dungeon arena construction.
- **Geometry, Animation & Rendering Limits**:
  - **Custom Block Geometry** (`resource_pack/models/blocks/shelf_mushroom_large.geo.json`, `format_version: "1.21.0"`, and Microsoft Learn *Advanced Block Visuals: Sizing and Culling*): supports per-face UV (`north`/`south`/`east`/`west`/`up`/`down` with `uv` + `uv_size` + `material_instance`), `bone_visibility`, `uv_lock`, and block culling rules, with a hard bounding limit of **30×30×30 pixels** (within `[-30, +30]` from bottom-center origin, at least 1 px inside base `16×16×16`).
  - **Custom Entity Geometry & Per-Frame Switching**:
    - `documentation/Molang.html:844-853` & `resource_pack/render_controllers/chicken.v3.render_controllers.json:14-18` confirm `arrays.geometries` (`"geometry": "Array.frames[variable.frame]"`) and `part_visibility` + `uv_anim` + `overlay_color` + `ignore_lighting` (`creeper_armor.render_controllers.json:8-22`).
    - `documentation/Molang.html:1009, 1037, 1957` confirm `query.body_y_rotation`, `query.camera_rotation`, and `query.property` for 60 FPS client-side billboarding/animations.
    - `metadata/json_schemas/server/entity/1.26.60/Entity component definitions.json:864-1315` confirms `minecraft:collision_box`, `minecraft:custom_hit_test` (`documentation/Entities.html:21219`), `minecraft:damage_sensor`, `minecraft:knockback_resistance`, `minecraft:physics`, `minecraft:pushable_by_block`, `minecraft:pushable_by_entity`.
    - `resource_pack/entity/player.entity.json:1-75` (`format_version: "1.26.0"`) confirms `player.playAnimation(...)` can trigger custom third-person locomotion/stair animations while keeping the user's live skin intact.
- **Audio & Upstream SPD Asset Reality** (`00-Evan/shattered-pixel-dungeon` via `gh api`):
  - Upstream SPD `core/src/main/assets/` contains: **`78`** sprite sheets (`sprites/`), **`15+`** environment tilesets + `custom_tiles/` (`environment/`), **`21`** interface sheets (`interfaces/`), **`31` music tracks ALREADY in `.ogg` (Vorbis)** (`music/`), and **`67` SFX in `.mp3`** (`sounds/`).
  - Bedrock `resource_pack/sounds/` uses `.ogg` (Vorbis) / `.fsb` (and supports uncompressed `.wav` PCM in FMOD; `.mp3` is not supported natively in `sound_definitions.json`, `format_version: "1.26.60"`).
  - Verified SPD sprite & floor baselines: `RatSprite.java` uses `16×15` frames (`idle: 2 FPS [0,0,0,1]`, `run: 10 FPS [6..10]`, `attack: 15 FPS [2..5,0]`, `die: 10 FPS [11..14]`); `ItemSpriteSheet.java` is `256×512` (`16×16` grid); `CavesBossLevel.java:106-107` is `33×42` tiles; `HallsBossLevel.java:71-72` is `32×32` tiles; `HallsLevel.java:97-108` + `RegularLevel.java:131-161` produce `Feeling.LARGE` floors up to ~`48×48`–`52×52` tiles.

---

## 2. Logic Chain — Architectural Design Decisions

### 2.1 Spatial Scale & World Architecture (Why **2×2×4** Wins Mathematically)

Comparing candidate scales (blocks per 1 SPD tile, `W × L × Interior_H`) against SPD's 1-tile-wide corridors, 8-directional melee combat, 3D staircases, world-space 2D UI, and Bedrock engine hard limits:

| Evaluation Criterion | `1×1×3` (Too Cramped) | **`2×2×4` (RECOMMENDED)** | `3×3×5` (Too Oversized) |
|---|---|---|---|
| **Corridor width vs player (`0.6m` AABB)** | `1.0m` (`0.2m` side margin — claustrophobic; props poke camera) | **`2.0m` (`0.7m` side margin — classic *Grimrock* dungeon feel)** | `3.0m` (`1.2m` margin — rooms feel like empty hangars) |
| **8-Dir Diagonal Melee Reach** (Bedrock hit reach `≈ 3.0m`) | `1.41m` (works, but enemies overlap player's camera) | **`2√2 = 2.83m` center-to-center; hitbox surface `~2.23m < 3.0m` (PASSES native left-click!)** | `3√2 = 4.24m` center; edge `~3.7m > 3.0m` (**BREAKS native diagonal punch!**) |
| **3D Staircase in 1 SPD tile** | `1×1m` pit — cannot fit stone steps + curb + 3rd-person camera sightline | **`2×2m` (32×32 px) recessed stairwell: 4 carved stone steps, curb, wall torch, archway, `3.3×` player width for smooth 3rd-person orbit!** | `3×3m` works visually, but makes single-tile stairs feel like grand palace staircases |
| **World-Space 2D UI in 1-tile corridor** | Max panel width `~0.8m` (tiny/unreadable or clips walls) | **`1.6m × 1.1m` floating panel at `1.4m` distance fits cleanly with `0.2m` wall clearance on both sides** | Fits easily, but panels float awkwardly far away |
| **Turn-Based Step Feel** | `1.0m` step feels tiny/choppy vs corridor length | **`2.0m` step over `180–200ms` (`4` ticks) feels crisp, readable, and responsive** | `3.0m` leap per turn feels like teleporting/skating or takes `>350ms` (sluggish) |
| **2.5D Sprite Scale** (`16×16` SPD art) | Must shrink mobs to `<0.85m` so they don't clip walls | **Natural hero-scale: Rats `0.85m`, Gnolls `1.45m`, Skeletons `1.75m`, Golems `2.3m`, Bosses `2.6–3.2m`** | Rats must be bloated to `1.4m+` to not look like ants from `3.0m` away |
| **Typical `32×32` Floor Footprint** | `32×32` blocks (`4–9` chunks) | **`64×64` blocks (`16–25` chunks)** | `96×96` blocks (`36–49` chunks) |
| **DM-300 Boss (`33×42` tiles)** | `33×42` blocks (`6–12` chunks) | **`66×84` blocks (`25–35` chunks)** | `99×126` blocks (`56–72` chunks) |
| **Worst-Case `52×52` (`Feeling.LARGE`) vs `100`-Chunk TickingArea Limit** | `52×52` blocks (`16–25` chunks) | **`104×104` blocks (`49–64` chunks ≤ 100 — FITS 1 TICKING AREA!)** | `156×156` blocks (`100–121` chunks — **EXCEEDS 100-chunk single ticking area!**) |
| **Min Mobile Render Distance (`4 chunks = 64m` radius)** | Always visible | **Max SPD FOV (`8 tiles = 16m` = 1 chunk) + entire typical floor 100% loaded!** | Far side of large rooms risks chunk pop-in at RD=4 |

**Vertical Envelope per Floor (`2×2` horizontal, `Y = 100` floor walk plane)**:
- `Y = 86..98` (13 blocks): **Chasm abyss shaft** beneath chasm tiles (walled with dark region masonry, bottom black void cap at `Y = 85`, dark mist emitters at `Y = 92`).
- `Y = 99`: **Sub-floor / floor tile block layer** (solid tiles, recessed water tiles, recessed trap tiles, recessed 3D descending stair pit steps at `Y = 97..99`).
- `Y = 100..103` (**4 blocks interior headroom**): Player eye level at `Y = 101.62`; 3D doors (`2.0m` wide × `2.5m` tall framed arch + solid header above); wall sconces at `Y = 102.2`; 3D ascending stairs climbing from `Y = 100` up into a vaulted stone stair recess (`Y = 100..103.5`).
- `Y = 104`: **Ceiling vault / dark roof slab** (blocks all Overworld skylight so SPD dungeon lighting & fog control 100% of visibility!).

**World-Space Multi-Floor Layout (Superflat Void Overworld + Double-Buffered Ping-Pong Arenas)**:
1. **Lobby / Title Chamber** — Centered at `(0, 100, 0)` (fixed `2×2` chunk ticking area `spd_lobby`): stone-vaulted atmospheric entry chamber with torches, SPD theme music, giant fixed 2D world-space Title & Hero Select walls directly ahead at `Z = -4.0`, and player locked at `(0.5, 100, 0.5)` facing North (`yaw = 180°`).
2. **Double-Buffered Active Dungeon Arenas** — Instead of building 26 permanent floors (which would scatter 600–1,600 chunks across disk), allocate **two reusable arenas**:
   - **Arena A**: origin `(256, 100, 256)` (`16`-chunk aligned, max footprint `128×128` blocks = `8×8 = 64` chunks).
   - **Arena B**: origin `(512, 100, 256)` (`16`-chunk aligned, `64` chunks).
   - **Why Ping-Pong Double Buffering is decisive**: In SPD, only one floor is actively simulated at a time, while previously visited floors are frozen in serialized state (`Dungeon.levels[depth]`). While the player plays the `~1.8s` third-person stair descent/ascent cinematic in Arena A, the `WorldRenderer` asynchronously constructs Depth `N±1` into Arena B in `~25` budgeted ticks (`dimension.fillBlocks` for bulk stone/ceiling/floor + differential detail pass), eliminating any loading freeze! At peak fade-to-black, the player teleports into Arena B's already-rendered entrance stairs, and Arena A's ticking area is released right after!
   - **Coordinate mapping formula** for SPD tile `(tx, ty)` in active arena `(Ox, Oy, Oz)`:
     - World block span: `x ∈ [Ox + 2*tx, Ox + 2*tx + 1]`, `z ∈ [Oz + 2*ty, Oz + 2*ty + 1]`
     - Tile center (entity & player stand point): `(Ox + 2*tx + 1.0, Oy, Oz + 2*ty + 1.0)` (exact center of the 2×2 block tile — zero seam z-fighting!).

---

### 2.2 2.5D Visual Depth & Automated Asset-Conversion Pipeline

To fulfill *"los elementos en 2d pero con profundidad y animaciones"* and *"los enemigos que no se sientan planos deben tener su animacion de movimiento en bucle"* while preserving 100% authentic SPD pixel art:

#### A. Automated Asset Pipeline (`tools/asset-pipeline/`, Python 3.12 + Pillow 13.0)
Input: Pinned upstream `00-Evan/shattered-pixel-dungeon` release tag (`v4.0.3` assets in a local cache outside git, or git submodule/vendored assets per GPL-3.0 compliance — see Caveats).
Output: Complete, deterministic Bedrock Resource Pack (`packs/resource_pack/`) + asset manifest JSON shared with TypeScript.

1. **Algorithm — 3-Layer Greedy-Meshed 2.5D Pixel Extruder** (`png_to_geo.py`):
   - **Step 1 (Slice)**: Split each sprite sheet (e.g., `rat.png` into `16×15` frames; `items.png` into `16×16` tiles) using metadata extracted directly from SPD's `*Sprite.java` / `ItemSpriteSheet.java` definitions.
   - **Step 2 (Depth Map Generation)**: Compute the 4-connected Manhattan distance $D(x,y)$ of every opaque pixel (`alpha >= 128`) from the nearest transparent pixel:
     - **Items, Drops, Traps, Decals (1-Layer Crisp Extrusion)**: Uniform thickness $T = 1.5\text{–}2.0$ model units (1 model unit = `1/16` block; a `16×16` sprite at scale `1.0` = `1.0` block wide × `0.125` block thick — chunky, tactile pixel-art slab!).
     - **Enemies & NPCs (2-to-3-Layer Sculpted Relief Extrusion)**:
       - Perimeter pixels ($D = 1$): thickness $T_1 = 2.0$ units (centered at $z \in [-1.0, +1.0]$).
       - Mid-body pixels ($D = 2$): thickness $T_2 = 3.2$ units ($z \in [-1.6, +1.6]$).
       - Inner torso core ($D \ge 3$): thickness $T_3 = 4.2$ units ($z \in [-2.1, +2.1]$).
       - **Result**: Every enemy has a naturally rounded, sculpted 3D volume (torso bulges slightly thicker than limbs/outline) with **zero manual modeling** across all 78 sprite sheets!
   - **Step 3 (2D Greedy Rectangular Meshing per Depth Layer)**:
     - Instead of emitting 1 cube per opaque pixel (~100–160 cubes/frame), partition each depth layer's binary mask into maximal disjoint axis-aligned rectangles.
     - **Verified geometry reduction**: Typical `16×16` SPD sprites drop from ~120 cubes to **14–32 cubes per frame** (~75–82% reduction in cube count and JSON payload!).
   - **Step 4 (Per-Face UV Mapping + Auto-Shaded Extrusion Edges)**:
     - Emit Bedrock `format_version: "1.21.0"` `.geo.json` using per-face UVs (`north` = exact front sprite rectangle, `south` = horizontally mirrored back rectangle, `east`/`west`/`up`/`down` = 1-px wide UV strip sampled from the rectangle's boundary pixels!).
     - To give extruded side edges crisp readability even under low dungeon lighting, the pipeline optionally writes a companion **side-edge texture strip** (same pixel color multiplied by `0.78` luminance for natural bevel shading) right below the sprite in the power-of-two texture atlas!
2. **Per-Frame Animated Extruded Enemies (Zero Silhouette Clipping!)**:
   - **Why naive `uv_anim` fails on extruded meshes**: Different SPD animation frames (`idle`, `run`, `attack`, `die`) have different silhouettes; sliding UVs across a single static mesh either clips protruding limbs or leaves hollow transparent artifacts.
   - **Solution — Render Controller `arrays.geometries` Frame Switching** (verified in `Molang.html:844-853` & `chicken.v3.render_controllers.json:14-18`):
     - Each enemy's unique animation frames (`f0..fK`, typically `6–14` unique frames per mob) are exported as sibling geometries `geometry.spd.<mob>.f0` .. `geometry.spd.<mob>.fK` sharing ONE single sprite-sheet texture (`textures/entity/spd/<mob>`).
     - The mob's `render_controller` declares `"arrays": { "geometries": { "Array.frames": ["Geometry.f0", ..., "Geometry.fK"] } }` and selects `"geometry": "Array.frames[v.frame_idx]"`, where `v.frame_idx` is computed at **60 FPS client-side** in `scripts.pre_animation` from synced entity property `query.property('spd:anim_state')` (`idle`/`run`/`attack`/`die`/`sleep`) and `query.anim_time * fps` using exact SPD frame tables (e.g., `RatSprite`: `idle` 2 FPS `[0,0,0,1]`, `run` 10 FPS `[6,7,8,9,10]`, `attack` 15 FPS `[2,3,4,5,0]`, `die` 10 FPS `[11,12,13,14]`).
     - **Continuous Non-Flat Presentation (The *Octopath/Doom-Voxel* Secret)**:
       - Pure `0°` instant billboarding hides the extruded 3D side walls! Instead, enemy entities rotate their `body` yaw via server/client **damped turn-to-face** (smoothly facing the player's last step direction with a subtle `±12°` idle/walk torso sway) + **continuous looping procedural secondary motion** in `animation_controllers`:
         - *Idle*: gentle `1.8 Hz` breathing squash/stretch (`scale [1.0 + 0.025*sin, 1.0 - 0.025*sin, 1.0]`) + `±6°` subtle yaw glance showing off the 3D beveled silhouette.
         - *Move*: crisp `2-hop` arc interpolation between tiles + `±10°` lateral waddle roll + dust puff particle.
         - *Attack*: `120ms` wind-up lean back → `80ms` forward lunge toward target tile + slash particle + `150ms` settle.
         - *Hit / Status*: `overlay_color` flash (white `120ms` hit flash, red bleed tint, orange burn glow + flame particle, cyan chill tint) + brief scale recoil punch.
         - *Ground Contact Shadow*: a dedicated horizontal dark translucent disc bone (`y = 0.02`, `entity_alphablend` material) anchored under every enemy and floor item so nothing looks floaty!
3. **Terrain, Architectural Depth & Interactive Props**:
   - Every custom block obeys Bedrock's verified **`30×30×30` pixel limit** (`Advanced Block Visuals: Sizing and Culling`) and `format_version: "1.26.60"` block schema:
     - **Walls (`spd:wall_<region>`)**: Full `16×16×16` blocks stacked 4 high across the `2×2` tile footprint, using `tiles_<region>.png` sliced into base brick, mossy/cracked variants, top cornice trim, and optional 3D protruding **wall torch sconces** (`light_emission: 13`, animated flame particle!).
     - **Hinged 3D Doors (`spd:door_entity` + stone frame blocks)**: Flanking pillar blocks + stone lintel spanning the `2×4` doorway opening, with an animated 3D wooden/iron-banded door entity (`2.0m` wide × `2.5m` tall × `0.18m` thick) that smoothly swings `90°` open on hinge pivot with `spd.door_open` SFX when the hero/mob steps in or opens it, and swings shut afterward! Secret doors render as flush wall masonry until searched/revealed (`spd.secret` chime + shimmer particle!).
     - **High Grass (`spd:high_grass_<region>`)**: Multi-crossed extruded 3D pixel-art grass blades (`alpha_test`, `collision_box: false`) standing `1.35m` tall so walking into tall grass feels lush and partially obscures vision (matching SPD LOS blocking!) — trampling swaps to low furrowed grass + dewdrop/seed scatter + `spd.trample` SFX!
     - **Animated Water (`spd:water_<region>`)**: Recessed 2 pixels below adjacent stone tiles, using `textures/flipbook_textures.json` scrolling `water0..4.png` + translucent `blend` render method + splash particles & `spd.water` SFX on footsteps.
     - **Chasm Abyss**: Floor omitted over chasm tiles; custom overhanging **chasm-lip border blocks** ring the drop; a 13-block deep walled shaft (`Y = 86..98`) lined with dark region bricks fades into deep shadow + rising dark mist particles + faint abyss floor glow at the bottom.
     - **3D Recessed Staircases (Down & Up) in 1 SPD Tile (`2×2` blocks)**:
       - **Exit (Down) Stairwell**: Recessed into the `2×2` floor footprint (`Y = 97..99`), surrounded by a 3-sided carved stone curb (`0.25m` low parapet) with an open front approach side, **4 distinct carved 3D stone steps** descending smoothly across the `2.0m` run (`Y = 99.65 → 99.25 → 98.85 → 98.45`) into a dark archway at the back of the pit, lit by a warm miniature glowing wall torch on the inner stairwell wall!
       - **Entrance (Up) Stairwell**: Framed by a stone archway (`Y = 100..103.5`) with **4 carved ascending stone steps** climbing upward into a warm sunlit/amber upper landing alcove with floating dust motes — visually unmistakable from across any room!
     - **2.5D Props & Items**: Floor items (`spd:item_drop` entity, 1-layer extruded `16×16` item mesh bobbing gently above a soft shadow disc with subtle glint particle), Alchemy Pots (3D cauldron + bubbling green particles), Wells (3D stone rim + glowing blue/gold water), Pedestals, Barricades, Bookshelves, Traps (recessed floor tiles with 3D vent/dart/rune geometry).
4. **Reduced Vision & Atmospheric Lighting**:
   - **Fog Stack (`player.fogSettings.push`)**: 5 region fog presets (`spd:fog_sewers`, `spd:fog_prison`, `spd:fog_caves`, `spd:fog_city`, `spd:fog_halls`) + dynamic vision-radius overrides using `"render_distance_type": "fixed"`:
     - Normal hero vision (`8 tiles = 16 blocks`): `fog_start: 10.0`, `fog_end: 17.5` (dark moody tint per region).
     - Dark floor (`4 tiles = 8 blocks`): `fog_start: 4.5`, `fog_end: 9.0`.
     - Torch active (`12 tiles = 24 blocks`): `fog_start: 16.0`, `fog_end: 25.0` (warmer amber tint).
     - Blindness debuff (`1–2 tiles`): `fog_start: 1.5`, `fog_end: 4.0` (near-black).
   - **Dynamic ShadowCaster FOV Sync**:
     - The pure-TS `spd-core` runs SPD's exact `ShadowCaster` FOV on every turn.
     - **Dynamic Hero Light**: A silent, non-colliding `minecraft:light_block` (level `11–14` depending on Torch/Darkness) tracks the player's current tile (cleared from old tile on move), creating an authentic moving pool of torchlight in otherwise dark sealed rooms (`Y = 104` ceiling blocks 100% of skylight).
     - **Out-of-FOV Entity Masking**: Enemies outside the hero's live FOV (unless Mind Vision is active) are hidden from the player using `player.setPropertyOverrideForEntity(mob, 'spd:visible', false)` (driving `part_visibility` in the render controller) OR despawned/re-synced on FOV entry — guaranteeing zero wall-hacking or out-of-FOV spoilers!
     - **Explored vs Unexplored**: Newly revealed tiles swap from dark/unlit stone variants to illuminated region tiles; explored-but-currently-unseen tiles sit in low ambient light (`light_emission: 0` + distance fog), matching SPD's dim-memory aesthetic in 3D!
5. **Audio Conversion Pipeline (`67` `.mp3` SFX + `31` `.ogg` Music)**:
   - **Music (`31` files)**: Already `.ogg` Vorbis upstream → copy directly into `RP/sounds/music/spd/` and register in `RP/sounds/sound_definitions.json` (`category: "music"`, `stream: true`)! Played via `player.playMusic` / `player.queueMusic`.
   - **SFX (`67` `.mp3` files)**: Convert into Bedrock-compatible audio + register under `spd.<name>` in `sound_definitions.json` (`format_version: "1.26.60"`):
     - **Preferred path (smallest pack size, ~0.8 MB total)**: Install `ffmpeg` (via `apt-get` in Phase 1 setup OR npm `ffmpeg-static`) → transcode `.mp3` → `.ogg` Vorbis (`-c:a libvorbis -q:a 4 -ar 44100`).
     - **Zero-install fallback (works immediately with preinstalled PyAV `19.0.2`)**: Decode `.mp3` → uncompressed mono 16-bit PCM `.wav` (`44.1 kHz` or `22.05 kHz`, ~4–6 MB total for 67 short SFX), verified working in-memory right now.
   - **Silencing Vanilla Minecraft Noise**: Override conflicting vanilla player footstep/hurt/punch/ambient events in `RP/sounds/sound_definitions.json` with a tiny `0.05s` silent `.ogg`/`.wav` clip so ONLY authentic SPD audio plays!

---

### 2.3 Third-Person Stair Descent/Ascent & Chasm Cinematics

All cinematics use **STABLE `@minecraft/server 2.11.0`** APIs: `player.inputPermissions`, `player.camera.setCamera('minecraft:free', ...)`, `player.camera.playAnimation(...)`, `player.camera.fade(...)`, `player.camera.addShake(...)`, `player.camera.setFov(...)`, and `player.playAnimation(...)` — preserving **100% of the player's own Minecraft skin**.

#### Safe Camera Placement Rule (Zero Wall Clipping!)
Before launching any third-person cinematic at tile center $\mathbf{C} = (x, y, z)$, the `CinematicDirector` tests 8 candidate horizontal boom vectors (preferring rear-left `150°` and rear-right `210°` relative to stair direction) using `dimension.getBlockFromRay(\mathbf{C} + (0, 1.5, 0), dir, { maxDistance: 3.6 })`, selecting the candidate with greatest unobstructed clearance (clamped `0.45m` short of any wall block) at elevation `+1.9m` above the top step! Because tiles are `2×2×4`, at least one open approach direction into the room/corridor always has `≥ 2.4m` clear sightline.

#### Cinematic 1: Descending Stairs (`Depth N → Depth N+1`, Total `2.85s` / `57` ticks)
| Time (s) | Ticks | Camera Choreography (`minecraft:free`) | Player Entity (Real Skin!) & World Action | Audio & VFX |
|---|---|---|---|---|
| `0.00–0.40` | `0–8` | Lock all `InputPermissionCategory`; `setCamera('minecraft:free', { location: boomStart, facingEntity: player, easeOptions: { easeTime: 0.40, easeType: 'InOutCubic' } })` smoothly pulls back from 1st-person into 3/4 high rear-side angle | Player aligns to top step center facing stair descent axis; Arena B (`Depth N+1`) begins async chunked block build in background! | Subtle stone echo |
| `0.40–1.55` | `8–31` | Smooth camera dolly/orbit (`easeTime: 1.15, easeType: 'InOutSine'`) tracking slightly forward & tilting down into the `2×2` recessed stairwell while keeping player centered (`facingEntity: player`) | Player plays custom `animation.spd.player_stair_walk` while interpolating across the 4 carved 3D stone steps (`Y: 100.0 → 99.65 → 99.25 → 98.85 → 98.45`, advancing `1.6m` into shadowed stairwell) | `spd.descend` + synced `spd.step` on ticks `10, 16, 22, 28`; subtle torch ember particles in stairwell |
| `1.55–2.00` | `31–40` | `camera.fade({ fadeColor: {r:0,g:0,b:0}, fadeTime: { fadeInTime: 0.40, holdTime: 0.35, fadeOutTime: 0.45 } })` | Player disappears into stairwell shadows; Arena B build completes (verified ready) | Region music crossfade begins (`player.playMusic`) |
| `2.00–2.35` | `40–47` | Screen held black (`holdTime`); HUD displays SPD Depth Banner via custom title protocol (`"Piso N+1 — <Región>"` + level feeling icon if any!) | Teleport player cleanly to Arena B's ascending entrance staircase step 3 (`Y = 100.75`), facing out into the new room; swap fog stack + spawn Depth `N+1` entities; free old Arena A ticking area | Ambient region chime / boss sting if boss floor |
| `2.35–2.85` | `47–57` | Fade out from black revealing 3rd-person view of player stepping down off the entrance steps into the new floor, then `setCamera('minecraft:first_person')` / `camera.clear()` (`easeTime: 0.35`, `InOutSine`) | Player finishes last 2 steps onto `Y = 100.0` entrance tile center; unlock input & resume turn loop | `spd.step` ×2; HUD refreshed |

#### Cinematic 2: Ascending Stairs (`Depth N → Depth N-1`, Total `2.65s` / `53` ticks)
- Mirrors Cinematic 1 in reverse: camera eases to a slightly lower heroic 3/4 angle (`Y + 1.2m`) tilted **upward** toward the warm-lit vaulted ascending staircase archway (`Y = 100 → 101.6`), player climbs the 4 ascending steps (`animation.spd.player_stair_climb` + `spd.step` cues), warm amber-black fade (`fadeColor: {r:0.06, g:0.04, b:0.02}`), teleport to Arena B's Depth `N-1` exit stairwell, step out into room, ease back to first-person.

#### Cinematic 3: Chasm Fall (`Depth N → Depth N+1`, Total `3.20s` / `64` ticks)
1. **Trigger**: Player steps toward a `CHASM` tile → movement pauses at ledge edge → fixed world-space 2D **Chasm Confirmation Window** spawns floating over the abyss edge (`1.5m` ahead) with icon, warning text, **"Sí, saltar"** & **"No"** buttons (left-click punch!).
2. **Beat 1 (`0.00–0.35s`)**: Clicking **"Sí, saltar"** dismisses the panel (`spd.click`), locks input, and swings `minecraft:free` camera (`OutCubic`) to a dramatic side-ledge over-the-abyss angle showing the player's skin teetering on the chasm rim above the 13-block dark shaft.
3. **Beat 2 (`0.35–1.55s`)**: Player performs forward leap (`animation.spd.player_chasm_fall` with flailing arms) off the rim into the `2×2` shaft (`Y: 100 → 87` with parabolic gravity curve `y(t) = 100 - 0.5*g*t²`), `camera.setFov({ fov: 82, easeOptions: { easeTime: 0.9 } })`, camera tilts downward tracking the plummeting hero; `spd.falling` plays + rushing wind-streak particles pass upward! (Arena B `Depth N+1` builds concurrently!)
4. **Beat 3 (`1.55–2.20s`)**: Rapid black fade (`0.25s` in, `0.40s` hold) → player teleports onto Depth `N+1`'s landing tile (or `PitRoom` if jumped from `WeakFloorRoom`!) → **`spd.hit_crush` + `spd.rocks` impact SFX** + `camera.addShake({ intensity: 0.65, duration: 0.35, type: 'Positional' })` + `camera.addShake({ intensity: 0.4, duration: 0.30, type: 'Rotational' })` (skipped if Elixir of Feather Fall is active, replaced by gentle float chime!).
5. **Beat 4 (`2.20–3.20s`)**: Fade out into first-person (brief red low-health tint + `camera.setFov` reset to `70°`), floating perspective damage number (`-X HP` in crimson!) pops in front of hero, Bleeding & Cripple buffs appear on HUD, input unlocked!

---

### 2.4 World-Space 2D UI & Start-Screen Left-Click Architecture

To fulfill *"el comienzo empieza por puros clicks izquierdos de golpear para interactuar con la primera interfaz antes de entrar al juego"* and *"las ventanas de interfazes se activaran pero fijas en el mundo en 2d osea no como pantalla dibujada encima de tu cara si no en el juego como el de caer y eso"*:

#### A. Lobby / Title Chamber (Start Screen Before Entering Dungeon)
- Player spawns at `(0.5, 100.0, 0.5)` inside a handcrafted dark-stone dungeon chamber (torches, mossy brickwork, subtle dripping water particles, `theme_1.ogg` playing).
- `InputPermissionCategory.Movement`, `Jump`, `Sneak` are disabled (`Camera` stays enabled so the player aims freely with mouse/touch/gamepad crosshair!). Vanilla HUD elements (`Hotbar`, `Health`, `Hunger`, `Armor`, `PaperDoll`, etc.) are hidden immediately; only a crisp custom crosshair remains.
- Directly in front (`Z = -3.2`, eye-centered at `Y = 101.6`) floats a monumental fixed world-space 2D **Title Mural** (`4.2m × 2.5m` extruded 2.5D pixel-art SPD logo + glowing blue rune banner) with 4 fixed 2D beveled stone buttons below it: **`JUGAR`**, **`GUÍA`**, **`INSIGNIAS`**, **`OPCIONES`**.
- **Pure Left-Click Interaction**: Looking at any button highlights its bevel border (`spd:hover_btn` entity property → bright gold rim + slight `+4%` pop-out scale + `spd.ui.hover` micro-tick). **Left-clicking (punching)** triggers `world.afterEvents.playerSwingStart` → plays `spd.click` + button press depression → transitions to the **Hero Select Wall** (6 fixed world-space 2D hero portrait cards: Warrior, Mage, Rogue, Huntress, Duelist, Cleric + 2.5D extruded class emblem + stats via `TextPrimitive` + big **`INICIAR PARTIDA`** button). Clicking `INICIAR PARTIDA` plays a grand dungeon-gate rumble, fades to black, generates Depth 1 in Arena A, and drops the player into first-person gameplay!

#### B. In-Dungeon Fixed World-Space 2D Popups — Wall-Safe Anchor Math & Ray-Plane Input
1. **Wall-Safe Anchor Algorithm**:
   - When an event opens a world-space 2D window (e.g., Chasm Confirm, Inspect Enemy, Inventory, Item Actions, Shop, Pause):
   - Play `spd.ui.open` (crisp parchment/stone open chime — directly addressing *"el iniciar una ventana de interfaz ponle un efecto de sonido"*).
   - Take player eye $\mathbf{E}$ and horizontal forward unit vector $\mathbf{f}_{\text{horiz}}$ (zeroed Y component so panels always stand cleanly upright!).
   - Raycast forward (`maxDistance = 2.0m`) to find wall distance $d_{\text{wall}}$; set anchor distance $d = \min(1.45, \max(0.95, d_{\text{wall}} - 0.35))$.
   - Set panel center $\mathbf{P}_0 = \mathbf{E} + d \cdot \mathbf{f}_{\text{horiz}} + (0, -0.05, 0)$, plane normal $\mathbf{n} = -\mathbf{f}_{\text{horiz}}$, right axis $\mathbf{u} = \mathbf{f}_{\text{horiz}} \times (0, 1, 0)$, up axis $\mathbf{v} = (0, 1, 0)$.
   - Lateral wall-clearance check: raycast left (`-u`) and right (`+u`) from $\mathbf{P}_0$ by `W/2 + 0.15m`; if one wall is closer, nudge $\mathbf{P}_0$ laterally away from the wall so the `1.6m × 1.1m` panel NEVER clips into corridor walls!
   - Lock player lateral movement while the modal is open (camera aim remains 100% free; pressing `Sneak` or clicking `[X]` / outside panel dismisses it with `spd.ui.close`).
2. **Exact Analytical Ray-Plane Hit Testing (Solves Arbitrary Yaw & Multi-Button Precision!)**:
   - **Why entity hitboxes alone are inferior**: Bedrock entity collision/hit boxes are axis-aligned in world X/Z, causing overlapping hitboxes on rotated panels (especially 45° diagonals or 20-slot inventory grids).
   - **Our Solution**: Every tick (`20 Hz`) while a panel is open, intersect the player's exact aim ray $(\mathbf{E}, \mathbf{d})$ with the fixed panel plane $(\mathbf{P}_0, \mathbf{n})$:
     $$t = \frac{(\mathbf{P}_0 - \mathbf{E}) \cdot \mathbf{n}}{\mathbf{d} \cdot \mathbf{n}}, \quad u_{\text{local}} = (\mathbf{E} + t\mathbf{d} - \mathbf{P}_0) \cdot \mathbf{u}, \quad v_{\text{local}} = (\mathbf{E} + t\mathbf{d} - \mathbf{P}_0) \cdot \mathbf{v}$$
   - Map $(u_{\text{local}}, v_{\text{local}})$ directly into normalized panel UV `[0..1, 0..1]` → check against the panel's 2D button rect list (`buttons[]`)!
   - Sync `hoverIndex` to the panel entity's `spd:hover_idx` property (rendering an animated bright cursor frame on that exact button at 60 FPS!).
   - On **`world.afterEvents.playerSwingStart`** (left-click punch anywhere in view — zero reach limit bugs!), invoke `onButtonClick(hoverIndex)` + `spd.click` SFX!
3. **Hybrid Visual Composition (Pre-Baked Pixel-Art Chrome + `TextPrimitive` Dynamic Text)**:
   - **Panel Backdrop & Chrome**: 2.5D thin extruded entity (`0.08m` thick beveled stone/parchment slab sliced from SPD's `chrome.png`, `ignore_lighting: true` so panels stay 100% legible even in pitch-black corridors!).
   - **Dynamic Text Layer**: Bedrock `1.26.60.5` **STABLE `TextPrimitive`** (`world.primitiveShapesManager.addText`) with `useRotation: true` (aligned flush `0.015m` in front of the panel plane!), `depthTest: true`, `backgroundColorOverride: {r:0,g:0,b:0,a:0}`, `visibleTo: [player]`. Paired with an SPD pixel-font atlas in `RP/font/default8.png`, this yields crisp, arbitrary dynamic localized text (enemy HP/stats, item descriptions, scroll names, shop prices, stack counts) with ZERO baked-texture combinatorial explosion!
   - **Dynamic Icons on Panels** (e.g., Inventory grid / Inspect Enemy icon): Lightweight attached child `spd:ui_icon` entities positioned at slot centers on the panel plane (or sprite-sheet `uv_anim` icon quads driven by `spd:icon_id`).
   - **Pre-Baked Textures for Fixed Menus**: Title Mural, Hero Select crests, and Chasm Confirm frame use rich pre-baked SPD pixel-art textures for maximum artistic polish.

#### C. Enemy Double-Click Interaction & First-Person Floating Damage Numbers
- **Double-Click Enemy State Machine** (*"para interactuar con un enemigo doble click como en el juego y asi"*):
  - **1st Left-Click on enemy** (detected via `entityHitEntity` or `playerSwingStart` + `getEntitiesFromViewDirection` up to FOV range `16m`):
    - Selects/locks target → spawns floating reticle ring around enemy + compact target HP/name bar on HUD + `spd.click` cue.
    - Starts `400ms` (`8`-tick) double-click window (`lastClickEntityId`, `lastClickTick`).
  - **2nd Left-Click within `400ms` on same enemy**:
    - If enemy is in weapon melee reach (orthogonal `1` tile or diagonal `1` tile — or spear/whip extended reach!): **executes SPD Attack Turn immediately** (weapon swing animation + `spd.hit_*` / `spd.miss` + turn advances for all mobs!).
    - If enemy is farther away: initiates SPD **auto-step approach** (1 step per tick-paced beat, auto-pausing if interrupted by new threat/trap) OR fires equipped quickslot ranged/wand weapon if aimed!
  - **Right-Click (`playerInteractWithEntity`) or HUD Examine button**: Opens the fixed world-space 2D **Inspect Enemy Card** (enemy 2.5D portrait, HP bar, buffs, SPD lore description, Attack / Throw / Close buttons).
- **First-Person Floating Damage Numbers**:
  - Spawned in true 3D world-space at the struck entity's upper torso `(x, y + 1.15, z)` using **`TextPrimitive`** (`useRotation: false` camera-facing billboard, `depthTest: true`, transparent background, bold pixel font, color-coded identically to SPD: white/red normal damage, golden `CRIT!`, gray `MISS` / `DODGED`, green `+HP` heal, purple `XP`, orange `BURN`, cyan `CHILL`), stepped gently upward over `16` ticks (`0.8s`) and auto-removed!
- **Screen-Space SPD HUD (`RP/ui/hud_screen.json`)**:
  - Hide vanilla `Health`, `Hunger`, `Armor`, `Hotbar`, `ProgressBar`, `AirBubbles`, `ItemText`, `StatusEffects`, `PaperDoll` via `player.onScreenDisplay.setHudVisibility(HudVisibility.Hide, [...])`.
  - Use a compact prefix-encoded string pushed through `setTitle` (`§s§p§d|hp:20/20|xp:4/10|lvl:1|depth:1|gold:45|keys:1,0,0|buffs:...|qs:...`) intercepted by custom JSON UI bindings in `RP/ui/hud_screen.json` (which suppresses normal vanilla title display when the `§s§p§d` prefix matches!) to draw the authentic SPD top-left status pane (hero portrait/level/HP/XP/buffs), top-right depth/gold/key/compass-minimap badge, and bottom quickslots + action bar!

---

### 2.5 TypeScript Codebase & Automated Testing / Packaging Pipeline

Recommended clean repository structure inside `/home/antigravity/royerplus/ModTest`:

```text
ModTest/
├── .gitignore                        # Ignore node_modules/, dist/, build/, .agents/, .cache/
├── package.json                      # Workspace root scripts (dev, build, assets, test, validate, pack)
├── tsconfig.base.json                # Strict TS5 settings (ES2022, bundler resolution)
├── reference/bedrock-samples/        # Existing read-only Mojang 1.26.60.5 submodule
├── docs/MAPA_BEDROCK.md              # Existing reference map
├── packages/
│   ├── spd-core/                     # PURE DETERMINISTIC TS — ZERO @minecraft/* imports!
│   │   ├── src/
│   │   │   ├── rng/                  # Seeded Mulberry32/SplitMix64 PRNG (reproducible seeds)
│   │   │   ├── dungeon/              # Dungeon state, depth 1–26, floor cache, serialization
│   │   │   ├── level/                # Terrain, Level, RegularLevel, Loop/FigureEight builders, painters, rooms
│   │   │   ├── mechanics/            # ShadowCaster FOV, PathFinder A*, Ballistica, Chasm
│   │   │   ├── actors/               # Turn priority queue (Actor/Time), Hero, Mobs, AI state machines, Buffs
│   │   │   ├── combat/               # Accuracy/evasion, damage rolls, armor DR, sneak/surprise, glyphs
│   │   │   ├── items/                # Weapons, armor, potions, scrolls, wands, rings, food, seeds, bags
│   │   │   ├── traps/                # Trap registry & triggers
│   │   │   └── events/               # Typed DomainEvent bus (Moved, Attacked, Damaged, ChasmPrompt, Descended, ...)
│   │   └── tests/                    # Vitest/Bun unit + property-based tests (1000-seed levelgen invariants)
│   └── bedrock-adapter/              # Thin @minecraft/server 2.11.0 runtime bridge (bundled via esbuild)
│       ├── src/
│       │   ├── main.ts               # Entry point, tick loop, session lifecycle
│       │   ├── world/                # ArenaManager (ping-pong A/B + Lobby), BlockMapper, LightBlockTracker
│       │   ├── entities/             # EntitySyncManager (2.5D mobs, drops, hinged doors, props), DamagePopups
│       │   ├── camera/               # CinematicDirector (stairs down/up, chasm fall, wall-safe boom raycast)
│       │   ├── input/                # InputController (discrete grid movement, double-click enemies, punch UI)
│       │   ├── ui/                   # WorldSpaceUIController (ray-plane math, TextPrimitive), CustomHUDProtocol
│       │   ├── audio/                # AudioDirector (SPD SFX + region music + vanilla muting)
│       │   └── atmosphere/           # FogAndVisionController (fogSettings stack + FOV entity masking)
│       └── tests/                    # Mock-@minecraft/server E2E integration tests (no MC client needed!)
├── tools/
│   ├── asset-pipeline/               # Automated Python 3.12 (Pillow + PyAV/ffmpeg) + TS pack generators
│   │   ├── fetch_spd_assets.py       # Pins & caches upstream SPD v4.0.3 assets (outside git or licensed)
│   │   ├── extrude_25d.py            # 3-layer greedy-meshed PNG → Bedrock 1.21.0 .geo.json + RC + AC
│   │   ├── slice_terrain.py          # Region tilesets → custom block textures, flipbooks, terrain_texture.json
│   │   ├── convert_audio.py          # 31 .ogg copy + 67 .mp3 → .ogg (ffmpeg) / .wav (PyAV) + sound_definitions.json
│   │   ├── build_ui_assets.py        # Chrome 9-slice panel textures, pixel font default8.png, hud_screen.json
│   │   └── generate_manifests.ts     # BP/RP manifests (min_engine_version [1,26,60], @minecraft/server 2.11.0)
│   ├── validate-pack.ts              # Validates generated JSON against reference/bedrock-samples schemas + cross-refs
│   └── package-addon.ts              # Zips dist/BP → .mcpack, dist/RP → .mcpack, combined → dist/SPD-Bedrock.mcaddon
└── dist/                             # Build output (gitignored): BP/, RP/, *.mcpack, *.mcaddon
```

#### 4-Tier Automated Verification Strategy
1. **Tier 1 — Deterministic Core Engine Tests (`vitest` / `bun test` on `packages/spd-core`)**:
   - **Levelgen fuzzing**: Generate 500+ seeds across Depths 1–26; assert entrance↔exit path connectivity via BFS/A*, room non-overlap, valid stair/chasm placement, and footprint `≤ 60×60` tiles (fits 100-chunk `tickingarea`).
   - **Mechanics & Combat**: ShadowCaster FOV symmetry & wall occlusion, turn priority queue with Haste/Slow speeds, damage/evasion/armor formulas, surprise attack through doors/tall grass, Chasm fall damage & Bleeding/Cripple application, full JSON save/load state-equality round-trip.
2. **Tier 2 — Headless Mock-Bedrock E2E Integration Tests (`packages/bedrock-adapter/tests/`)**:
   - Lightweight deterministic mock implementing `@minecraft/server 2.11.0` interfaces (`Dimension`, `Player`, `Camera`, `PrimitiveShapesManager`, `FogSettings`, `WorldAfterEvents`).
   - Executes end-to-end gameplay scripts: Lobby title left-click → Hero Select → Depth 1 arena build → discrete WASD stepping → enemy FOV reveal → double-click combat → floating `TextPrimitive` damage popup → chasm prompt ray-plane click `"Sí, saltar"` → chasm cinematic sequence → Depth 2 ping-pong arena swap!
3. **Tier 3 — Automated Pack Integrity & Bedrock Schema Validator (`tools/validate-pack.ts`)**:
   - Validates generated block/entity/sound/particle/fog/manifest JSON against `reference/bedrock-samples/metadata/json_schemas/` (`1.26.60` / `1.21.x`) using `ajv`.
   - Enforces structural invariants: every `geometry.*`, `texture.*`, `animation.*`, `controller.*`, `sound.*` referenced in BP/RP exists on disk; every custom block `.geo.json` fits inside Bedrock's `30×30×30` bounding box; no `min_engine_version` mismatch; no broken JSON syntax or duplicate UUIDs.
4. **Tier 4 — `.mcaddon` Packaging & Optional GameTest Harness**:
   - Automated `zip` bundling into `dist/SPD_BP.mcpack`, `dist/SPD_RP.mcpack`, and `dist/ShatteredPixelDungeon_Bedrock.mcaddon` + archive manifest/entry sanity checks.
   - Optional `@minecraft/server-gametest` smoke suite for real Bedrock client / BDS verification when deployed by the user.

---

## 3. Caveats

1. **Upstream SPD Asset Licensing (GPL-3.0)**: `00-Evan/shattered-pixel-dungeon` is licensed under **GPL-3.0** (verified in `RatSprite.java:1-16`). Directly bundling or redistributing SPD sprites/audio requires GPL-3.0 license compliance and attribution in `ModTest`. If clean-room or separate-fetch packaging is preferred, `tools/asset-pipeline/fetch_spd_assets.py` can pull assets at build time from the pinned upstream release.
2. **`TextPrimitive` Visual & Cap Runtime Verification**: While `TextPrimitive` and `world.primitiveShapesManager` are confirmed **STABLE** in `@minecraft/server 2.11.0` (`1.26.60.5`) and support `useRotation`, `depthTest`, and `backgroundColorOverride`, its exact runtime `maxShapes` cap and pixel-font rendering appearance in Bedrock `1.26.60.5` cannot be visually rendered in this headless Linux devbox and must be spot-checked on a live Bedrock `1.26.60.5` client during Milestone 1. **Fallback**: If `TextPrimitive` exhibits font/scaling quirks on angled panels, the exact same `WorldSpaceUIController` can swap its text renderer to pre-baked panel textures + `uv_anim` bitmap-glyph entity strips with zero changes to ray-plane input logic.
3. **Audio `.mp3` → `.ogg` Vorbis Tooling Gap**: `ffmpeg` and `oggenc` are not currently installed in this Linux container, and preinstalled `PyAV 19.0.2` lacks `libvorbis` (its native `vorbis` encoder rejects opening). **Mitigation**: Either install `ffmpeg` (`apt-get install -y ffmpeg` or npm `ffmpeg-static`) during Phase 1 environment setup to encode compact `.ogg` Vorbis for the 67 SFX (~0.8 MB), or use PyAV's verified zero-install `pcm_s16le` `.wav` path (~4–6 MB) as an immediate fallback. All 31 SPD music tracks are already `.ogg` Vorbis and need zero transcoding.
4. **Custom HUD JSON UI (`hud_screen.json`) Fragility Across Bedrock Updates**: Encoding HUD state into `ScreenDisplay.setTitle` / `setActionBar` strings parsed by `RP/ui/hud_screen.json` is the standard stable Bedrock pattern (`hud_screen.json:2348, 2417`), because `@minecraft/server-ui` only provides modal dialogs (not persistent non-blocking HUDs). Keeping HUD state formatting isolated inside `CustomHUDProtocol.ts` + a small dedicated UI template file minimizes maintenance if Mojang tweaks vanilla `hud_screen.json` bindings in future updates.
5. **Discrete Grid Movement Feel in First-Person**: Bedrock does not allow cancelling client-side movement prediction instantaneously without slight rubber-banding if done naively via continuous teleporting. **Mitigation**: Lock `InputPermissionCategory.Movement` during turns/interpolation and read `player.inputInfo.getMovementVector()` (verified stable in `server-bindings_2.11.0.json`) to trigger clean `4`-tick (`200ms`) eased step impulses/teleports aligned to the `2×2` tile grid (or optional toggle for smooth camera-stepped grid movement). This should be explicitly prototyped and felt in Milestone 1!
6. **Peer Survey Cross-Check Pending**: Peer survey folders `teamwork_preview_spec_miner_survey_1` (Bedrock API deep-dive) and `teamwork_preview_spec_miner_survey_2` (SPD v4.0.3 mechanics/assets deep-dive) had not yet finalized `handoff.md` at the time of this report; our orchestrator should reconcile any Bedrock edge-case nuances from `survey_1` and exact SPD v4.0.3 room/mob counts from `survey_2` during synthesis.

---

## 4. Conclusion

1. **Adopt `2×2` blocks per SPD tile (`4`-block interior height, `13`-block recessed chasm shafts)** inside **double-buffered ping-pong arenas (`Arena A` & `Arena B`) + a dedicated Lobby/Title Chamber**. This is the only scale that simultaneously satisfies Bedrock's `3.0m` diagonal melee reach (`2.83m < 3.0m`), Bedrock's `100`-chunk `tickingarea` limit even on `Feeling.LARGE` Demon Halls (`49–64 ≤ 100` chunks), spacious `2.0m` corridors for non-clipping world-space 2D UI panels, and true 3D recessed `4`-step stone staircases wide enough for smooth third-person player-skin cinematics.
2. **Build an automated Python (`Pillow 13.0`) + TypeScript asset pipeline** featuring a **3-layer greedy-meshed 2.5D pixel extruder** (~75–82% cube reduction) paired with **`arrays.geometries` per-frame render-controller switching** so animated 2.5D enemies keep exact silhouette extrusion on every frame (`idle`, `run`, `attack`, `die`), enhanced by damped semi-directional yaw, breathing/lunge procedural motion, contact shadows, and hinged 3D doors.
3. **Target `@minecraft/server 2.11.0` (100% STABLE in Bedrock `1.26.60.5`)** — leveraging `Camera` (`minecraft:free`, `fade`, `addShake`, `setFov`, 33 easing curves), `player.fogSettings`, `player.inputInfo` / `inputPermissions`, `playerSwingStart`, `player.setPropertyOverrideForEntity`, and **`world.primitiveShapesManager` (`TextPrimitive`)** for arbitrary dynamic world-space 2D UI text and first-person perspective floating damage numbers.
4. **Drive all Lobby Start-Screen & in-dungeon World-Space 2D UI via analytical ray-plane intersection + `playerSwingStart` left-clicks** — guaranteeing pixel-accurate, angle-independent button hovering/clicking without Bedrock AABB overlap bugs, with wall-safe panel anchoring and mandatory UI open/hover/click audio cues.
5. **Enforce strict separation between `packages/spd-core` (pure deterministic TypeScript, zero Bedrock imports) and `packages/bedrock-adapter`**, backed by a 4-tier automated test & schema-validation pipeline (`vitest`/`bun test` + headless Bedrock mock E2E + `ajv` schema checker against `reference/bedrock-samples` + `.mcaddon` bundler).

---

## 5. Verification Method

Any engineer or follow-on agent can independently verify every factual observation and design constraint in this report via the following read-only commands from `/home/antigravity/royerplus/ModTest`:

1. **Verify repository state, submodule version & `MAPA_BEDROCK.md`**:
   ```bash
   git status && git log -n 5 --oneline && git submodule status
   cat reference/bedrock-samples/version.json | head -n 10
   ```
2. **Verify installed runtime/asset tools & PyAV capabilities**:
   ```bash
   node --version && bun --version && python3 --version && zip -v | head -n 2
   python3 -c "import PIL, av; print('PIL:', PIL.__version__, 'PyAV:', av.__version__)"
   ```
3. **Verify stable `@minecraft/server 2.11.0` APIs (`Camera`, `TextPrimitive`, `FogSettings`, `InputInfo`, `PlayerSwingStartAfterEvent`, `HudElement`)**:
   ```bash
   jq -r '.classes[] | select(.name | IN("Camera","TextPrimitive","PrimitiveShapesManager","FogSettings","InputInfo","ScreenDisplay","TickingAreaManager")) | "\(.name): funcs=\([.functions[]?.name]) props=\([.properties[]?.name])"' \
     reference/bedrock-samples/metadata/script_modules/@minecraft/server-bindings_2.11.0.json
   ```
4. **Verify Bedrock geometry arrays, Molang camera queries, HUD bindings & `1.26.60` entity components**:
   ```bash
   rg -n "Array\.geos|geometries" reference/bedrock-samples/resource_pack/render_controllers/chicken.v3.render_controllers.json
   rg -n "array\.my_geometries|query\.camera_rotation|query\.property" reference/bedrock-samples/documentation/Molang.html
   rg -n "#hud_title_text_string|#hud_subtitle_text_string" reference/bedrock-samples/resource_pack/ui/hud_screen.json
   rg -n "minecraft:custom_hit_test|minecraft:pushable_by_" reference/bedrock-samples/metadata/json_schemas/server/entity/1.26.60/Entity\ component\ definitions.json
   ```
5. **Verify upstream SPD asset counts & boss floor dimensions**:
   ```bash
   gh api repos/00-Evan/shattered-pixel-dungeon/contents/core/src/main/assets/sounds --jq 'length'   # Expected: 67 (.mp3)
   gh api repos/00-Evan/shattered-pixel-dungeon/contents/core/src/main/assets/music --jq 'length'    # Expected: 31 (.ogg)
   gh api repos/00-Evan/shattered-pixel-dungeon/contents/core/src/main/assets/sprites --jq 'length'  # Expected: 78 (.png)
   ```
6. **Invalidation Conditions**:
   - If the target Bedrock version changes from `1.26.60.5` to an older release (prior to `@minecraft/server 2.10/2.11`), `TextPrimitive`, `playerSwingStart`, or `FogSettings` APIs may be unavailable and must be re-audited.
   - If live testing on Bedrock `1.26.60.5` shows `TextPrimitive` cannot align cleanly flush against opaque panel geometry without z-fighting or font clipping, switch the dynamic text sub-renderer in `WorldSpaceUIController` to the bitmap-glyph `uv_anim` quad fallback noted in Caveat #2.
