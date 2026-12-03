/**
 * E2E Tier 1 (Feature Coverage): F14–F18 (25 isolated opaque-box happy-path tests, 5 per feature).
 */
import { describe, expect, it } from 'bun:test';
import path from 'node:path';
import {
  BLOCK_IDS,
  CAMERA_PRESET_IDS,
  ENTITY_IDS,
  ENTITY_PROPERTY_IDS,
  FLOATING_TEXT_ICON_IDS,
  FOG_IDS,
  MUSIC_IDS,
  PARTICLE_IDS,
  PLAYER_ANIMATION_IDS,
  SOUND_IDS,
  SPATIAL_CONSTANTS,
  TERRAIN_IDS,
  tileToWorldCenter,
} from '../../../packages/shared/src/index.ts';
import {
  ARENA_TICKING_AREA_IDS,
  ArenaManager,
  AudioDirector,
  BlockMapper,
  CHASM_FALL_TICKS,
  CinematicDirector,
  DOOR_EVENTS,
  DoorSync,
  EntitySyncManager,
  FloatingDamagePopups,
  FogAndVisionController,
  LOBBY_TICKING_AREA_ID,
  STAIR_ASCENT_TICKS,
  STAIR_DESCENT_TICKS,
  computeSafeBoomLocation,
  createMockBedrockRuntime,
  selectFogIdForVision,
} from '../../../packages/bedrock-adapter/src/index.ts';
import {
  CONTRACT_PATHS,
  readJsoncFile,
  resolveRepoPath,
  validateCameraPreset,
  validateFog12660,
} from '../harness/index.ts';

const BP_DIR = resolveRepoPath(CONTRACT_PATHS.bpRoot);
const RP_DIR = resolveRepoPath(CONTRACT_PATHS.rpRoot);

describe('E2E Tier 1 — F14–F18: Arena, 2.5D Entities, Vision/Fog, Audio & 3D Cinematics', () => {
  // ---- F14: World/Arena Manager (5 tests) ----
  it('[F14] Builds pitch-black Void Lobby enclosed in spd:void_black and locks player facing North', async () => {
    const { runtime, dimension, player } = createMockBedrockRuntime();
    const arena = new ArenaManager(runtime);
    await arena.buildVoidLobby();
    arena.lockPlayerInLobby(player);
    expect(dimension.getBlockTypeAt(0, 99, 0)).toBe(BLOCK_IDS.VOID_BLACK);
    expect(dimension.getBlockTypeAt(0, 105, 0)).toBe(BLOCK_IDS.VOID_BLACK);
    expect(player.location).toEqual(SPATIAL_CONSTANTS.LOBBY_PLAYER_POS);
    expect(player.getRotation().y).toBe(180);
  });

  it('[F14] Prepares Arena A (256,100,256) with Y=104 ceiling, Y=99 floor, and Y=85 void cap', async () => {
    const { runtime, dimension, world } = createMockBedrockRuntime();
    const arena = new ArenaManager(runtime);
    await arena.prepareArena('A', 24, 24);
    expect(world.tickingAreaManager.hasTickingArea(ARENA_TICKING_AREA_IDS.A)).toBe(true);
    expect(dimension.getBlockTypeAt(256, 104, 256)).toBe(BLOCK_IDS.CEILING_VOID);
    expect(dimension.getBlockTypeAt(256, 85, 256)).toBe(BLOCK_IDS.VOID_BLACK);
  });

  it('[F14] Ping-Pong swaps Arena A -> Arena B and frees retired Arena A ticking area', async () => {
    const { runtime, world } = createMockBedrockRuntime();
    const arena = new ArenaManager(runtime);
    await arena.prepareArena('A', 20, 20);
    await arena.prepareInactiveArena(20, 20);
    arena.commitArenaSwap('B');
    expect(arena.getActiveSlot()).toBe('B');
    expect(world.tickingAreaManager.hasTickingArea(ARENA_TICKING_AREA_IDS.A)).toBe(false);
    expect(world.tickingAreaManager.hasTickingArea(ARENA_TICKING_AREA_IDS.B)).toBe(true);
  });

  it('[F14] BlockMapper maps 2x2x4 tiles including stairs, water, high grass, and chasm shafts', () => {
    const { runtime, dimension } = createMockBedrockRuntime();
    const mapper = new BlockMapper(runtime);
    const origin = SPATIAL_CONSTANTS.ARENA_A_ORIGIN;
    mapper.renderFullLevel(origin, 4, 1, [
      { pos: { x: 0, y: 0 }, terrain: TERRAIN_IDS.WATER, vis: 2 },
      { pos: { x: 1, y: 0 }, terrain: TERRAIN_IDS.HIGH_GRASS, vis: 2 },
      { pos: { x: 2, y: 0 }, terrain: TERRAIN_IDS.EXIT, vis: 2 },
      { pos: { x: 3, y: 0 }, terrain: TERRAIN_IDS.CHASM, vis: 2 },
    ]);
    expect(dimension.getBlockTypeAt(origin.x, 99, origin.z)).toBe(BLOCK_IDS.SEWER_WATER);
    expect(dimension.getBlockTypeAt(origin.x + 2, 100, origin.z)).toBe(BLOCK_IDS.SEWER_HIGH_GRASS);
    expect(dimension.getBlockTypeAt(origin.x + 4, 99, origin.z)).toBe(BLOCK_IDS.STAIRS_DOWN);
    expect(dimension.getBlockTypeAt(origin.x + 6, 99, origin.z)).toBe('minecraft:air');
  });

  it('[F14] DoorSync spawns hinged 3D spd:door_entity and toggles pass-through open/close events', () => {
    const { runtime, dimension, player } = createMockBedrockRuntime();
    const doors = new DoorSync(runtime);
    doors.syncFullLevel(
      SPATIAL_CONSTANTS.ARENA_A_ORIGIN,
      3,
      3,
      [{ pos: { x: 1, y: 1 }, terrain: TERRAIN_IDS.DOOR, vis: 2 }],
      [player],
    );
    const ent = doors.getDoorEntity({ x: 1, y: 1 })!;
    expect(ent.typeId).toBe(ENTITY_IDS.DOOR_ENTITY);
    doors.setDoorOpen({ x: 1, y: 1 }, true);
    expect(dimension.getEntityById(ent.id)!.triggeredEvents).toContain(DOOR_EVENTS.OPEN);
    expect(LOBBY_TICKING_AREA_ID).toBe('spd_lobby');
  });

  // ---- F15: 2.5D Entity Sync & 1st-Person Floating Damage (5 tests) ----
  it('[F15] EntitySyncManager spawns mobs at exact 2x2x4 tileToWorldCenter coordinates', () => {
    const { runtime, player } = createMockBedrockRuntime();
    const sync = new EntitySyncManager(runtime);
    const origin = SPATIAL_CONSTANTS.ARENA_A_ORIGIN;
    const ent = sync.spawnOrUpdateMob(
      origin,
      {
        id: 'rat_1',
        entityTypeId: ENTITY_IDS.RAT,
        nameKey: 'actors.mobs.rat.name',
        pos: { x: 3, y: 4 },
        hp: 8,
        maxHp: 8,
        anim: 'idle',
        aiState: 'wandering',
        inFov: true,
        hostile: true,
        buffs: [],
      },
      [player],
    );
    expect(ent.location).toEqual(tileToWorldCenter(origin, 3, 4));
  });

  it('[F15] Masks out-of-FOV mobs per player using setPropertyOverrideForEntity', () => {
    const { runtime, player } = createMockBedrockRuntime();
    const sync = new EntitySyncManager(runtime);
    const ent = sync.spawnOrUpdateMob(
      SPATIAL_CONSTANTS.ARENA_A_ORIGIN,
      {
        id: 'gnoll_1',
        entityTypeId: ENTITY_IDS.GNOLL,
        nameKey: 'actors.mobs.gnoll.name',
        pos: { x: 2, y: 2 },
        hp: 12,
        maxHp: 12,
        anim: 'idle',
        aiState: 'sleeping',
        inFov: true,
        hostile: true,
        buffs: [],
      },
      [player],
    );
    sync.applyFovVisibility([], [player]);
    expect(player.getPropertyOverrideForEntity(ent.id, ENTITY_PROPERTY_IDS.IN_FOV)).toBe(false);
    sync.applyFovVisibility(['gnoll_1'], [player]);
    expect(player.getPropertyOverrideForEntity(ent.id, ENTITY_PROPERTY_IDS.IN_FOV)).toBe(true);
  });

  it('[F15] Interpolates mob movement smoothly over 4 ticks and removes entity after death anim', () => {
    const { runtime, system, player } = createMockBedrockRuntime();
    const sync = new EntitySyncManager(runtime);
    const origin = SPATIAL_CONSTANTS.ARENA_A_ORIGIN;
    const ent = sync.spawnOrUpdateMob(
      origin,
      {
        id: 'crab_1',
        entityTypeId: ENTITY_IDS.CRAB,
        nameKey: 'actors.mobs.crab.name',
        pos: { x: 1, y: 1 },
        hp: 15,
        maxHp: 15,
        anim: 'idle',
        aiState: 'hunting',
        inFov: true,
        hostile: true,
        buffs: [],
      },
      [player],
    );
    sync.handleMobMoved(origin, 'crab_1', { x: 1, y: 1 }, { x: 2, y: 1 }, 'run');
    sync.tick();
    sync.tick();
    sync.tick();
    sync.tick();
    expect(ent.location).toEqual(tileToWorldCenter(origin, 2, 1));
    sync.handleMobDied('crab_1');
    system.tickMany(8);
    expect(ent.isValid).toBe(false);
  });

  it('[F15] Renders numeric damage popups via spd:damage_digit and spd:damage_icon GPU particles', () => {
    const { runtime, dimension } = createMockBedrockRuntime();
    const popups = new FloatingDamagePopups(runtime);
    const mode = popups.spawnFloatingText(SPATIAL_CONSTANTS.ARENA_A_ORIGIN, {
      pos: { x: 4, y: 4 },
      text: '-9',
      color: 'negative',
      iconId: FLOATING_TEXT_ICON_IDS.PHYS_DMG,
    });
    expect(mode).toBe('particle');
    expect(dimension.particles.some((p) => p.effectName === PARTICLE_IDS.DAMAGE_DIGIT)).toBe(true);
    expect(dimension.particles.some((p) => p.effectName === PARTICLE_IDS.DAMAGE_ICON)).toBe(true);
  });

  it('[F15] Renders localized status words via TextPrimitive billboard with depthTest=true and auto-cleanup', () => {
    const { runtime, world, player } = createMockBedrockRuntime();
    const popups = new FloatingDamagePopups(runtime);
    const mode = popups.spawnFloatingText(SPATIAL_CONSTANTS.ARENA_A_ORIGIN, {
      pos: { x: 2, y: 2 },
      text: 'ESQUIVADO',
      color: 'default',
      players: [player],
    });
    expect(mode).toBe('text_primitive');
    const prim = world.primitiveShapesManager.getShapes()[0]!;
    expect(prim.depthTest).toBe(true);
    expect(prim.useRotation).toBe(false);
    for (let i = 0; i < 16; i++) popups.tick();
    expect(world.primitiveShapesManager.getShapes().length).toBe(0);
  });

  // ---- F16: Reduced Vision Fog Stack & 3-State Lighting (5 tests) ----
  it('[F16] All 5 RP fog definitions pass 1.26.60 validation with fixed distance + volumetric blocks', () => {
    const fogFiles = [
      'spd_fog_title_void.fog.json',
      'spd_fog_sewers_normal.fog.json',
      'spd_fog_sewers_dark.fog.json',
      'spd_fog_torch.fog.json',
      'spd_fog_blind.fog.json',
    ];
    for (const f of fogFiles) {
      const doc = readJsoncFile(path.join(RP_DIR, 'fogs', f));
      expect(validateFog12660(doc).valid).toBe(true);
    }
  });

  it('[F16] Pushes spd:fog_title_void in Lobby and spd:fog_sewers_normal in Sewers', () => {
    const { player } = createMockBedrockRuntime();
    const fog = new FogAndVisionController();
    fog.applyVisionState(player, { mode: 'lobby' });
    expect(player.fogSettings.getStack()).toEqual([FOG_IDS.TITLE_VOID]);
    fog.applyVisionState(player, { mode: 'dungeon' });
    expect(player.fogSettings.getStack()).toEqual([FOG_IDS.SEWERS_NORMAL]);
  });

  it('[F16] Switches smoothly between sewers_dark, torch, and blind fog presets', () => {
    expect(selectFogIdForVision({ mode: 'dungeon', isDarkFloor: true })).toBe(FOG_IDS.SEWERS_DARK);
    expect(selectFogIdForVision({ mode: 'dungeon', isDarkFloor: true, hasTorch: true })).toBe(FOG_IDS.TORCH);
    expect(selectFogIdForVision({ mode: 'dungeon', isBlind: true })).toBe(FOG_IDS.BLIND);
  });

  it('[F16] Coordinates fov_updated across fog stack, BlockMapper spd:vis, and EntitySyncManager', () => {
    const { runtime, player } = createMockBedrockRuntime();
    const fog = new FogAndVisionController();
    const mapper = new BlockMapper(runtime);
    const res = fog.applyFovUpdate(
      player,
      SPATIAL_CONSTANTS.ARENA_A_ORIGIN,
      {
        type: 'fov_updated',
        viewDistance: 6,
        isDarkFloor: true,
        hasTorch: true,
        isBlind: false,
        changedTiles: [{ pos: { x: 1, y: 1 }, terrain: TERRAIN_IDS.EMPTY, vis: 2 }],
        visibleMobIds: [],
      },
      { blockMapper: mapper, players: [player] },
    );
    expect(res.fogChanged).toBe(true);
    expect(res.tilesUpdated).toBe(1);
    expect(player.fogSettings.getStack()).toEqual([FOG_IDS.TORCH]);
  });

  it('[F16] Supports rejoin forceReapply and clean clearFog removal', () => {
    const { player } = createMockBedrockRuntime();
    const fog = new FogAndVisionController();
    fog.applyVisionState(player, { mode: 'dungeon', isDarkFloor: true });
    expect(fog.forceReapply(player)).toBe(true);
    fog.clearFog(player);
    expect(player.fogSettings.getStack()).toEqual([]);
  });

  // ---- F17: SoundInstance Audio Director & Crossfade (5 tests) ----
  it('[F17] Plays mandatory UI lifecycle cues spd.ui.open, spd.click, spd.ui.hover & spd.ui.close', () => {
    const { runtime, player } = createMockBedrockRuntime();
    const audio = new AudioDirector(runtime);
    audio.playUiOpen(player);
    audio.playUiClick(player);
    audio.playUiHover(player);
    audio.playUiClose(player);
    expect(player.soundHistory.map((s) => s.soundEventId)).toEqual([
      SOUND_IDS.UI_OPEN,
      SOUND_IDS.CLICK,
      SOUND_IDS.UI_HOVER,
      SOUND_IDS.UI_CLOSE,
    ]);
  });

  it('[F17] Retains looping SoundInstance handles (loopCount:-1) in strong Map', () => {
    const { runtime, player } = createMockBedrockRuntime();
    const audio = new AudioDirector(runtime);
    const handle = audio.playMusic(player, MUSIC_IDS.SEWERS_1, 0)!;
    expect(audio.getActiveMusicHandle(player.id)).toBe(handle);
    expect(player.soundHistory.at(-1)!.options.loopCount).toBe(-1);
  });

  it('[F17] Crossfades smoothly between music tracks via SoundInstance.fade() and stops old track', () => {
    const { runtime, system, player } = createMockBedrockRuntime();
    const audio = new AudioDirector(runtime);
    const t1 = audio.playMusic(player, MUSIC_IDS.THEME_1, 0)!;
    const t2 = audio.playMusic(player, MUSIC_IDS.SEWERS_BOSS, 0.5)!;
    expect(audio.getActiveMusicHandle(player.id)).toBe(t2);
    system.tickMany(10);
    expect(player.soundHistory.find((s) => s.id === t1.id)!.stopped).toBe(true);
  });

  it('[F17] Positions spatial 3D SFX at exact tileToWorldCenter (+1.0m Y)', () => {
    const { runtime, player } = createMockBedrockRuntime();
    const audio = new AudioDirector(runtime);
    audio.playSfx(player, SOUND_IDS.DOOR_OPEN, {
      pos: { x: 2, y: 3 },
      arenaOrigin: SPATIAL_CONSTANTS.ARENA_A_ORIGIN,
    });
    expect(player.soundHistory.at(-1)!.options.location).toEqual({
      ...tileToWorldCenter(SPATIAL_CONSTANTS.ARENA_A_ORIGIN, 2, 3),
      y: SPATIAL_CONSTANTS.ARENA_A_ORIGIN.y + 1.0,
    });
  });

  it('[F17] Handles sound and music DomainEvents cleanly and cleans up on stopAll()', () => {
    const { runtime, player } = createMockBedrockRuntime();
    const audio = new AudioDirector(runtime);
    expect(audio.handleAudioEvent(player, { type: 'music', trackId: MUSIC_IDS.SEWERS_2 })).toBe(true);
    expect(audio.handleAudioEvent(player, { type: 'sound', soundId: SOUND_IDS.GOLD })).toBe(true);
    audio.stopAll();
    expect(audio.getActiveMusicCount()).toBe(0);
  });

  // ---- F18: 3rd-Person 3D Staircase & Chasm Fall Cinematics (5 tests) ----
  it('[F18] BP/cameras/presets/spd_cinematic.json inherits minecraft:free with player_effects & listener', () => {
    const doc = readJsoncFile(path.join(BP_DIR, 'cameras', 'presets', 'spd_cinematic.json'));
    const res = validateCameraPreset(doc);
    expect(res.valid).toBe(true);
    expect(res.identifier).toBe(CAMERA_PRESET_IDS.CINEMATIC);
    expect(res.inheritFrom).toBe('minecraft:free');
  });

  it('[F18] 8-direction wall-safe boom raycast selects unobstructed camera placement', () => {
    const { dimension } = createMockBedrockRuntime();
    const boom = computeSafeBoomLocation(dimension, { x: 261, y: 100, z: 261 }, 0, 1.9);
    expect(boom.obstructed).toBe(false);
    expect(boom.clearance).toBeGreaterThanOrEqual(2.4);
  });

  it('[F18] Stair Descent cinematic (57 ticks) plays CatmullRomSpline, stair_walk & swaps arena', async () => {
    const { runtime, system, player } = createMockBedrockRuntime();
    const cinematics = new CinematicDirector(runtime, new AudioDirector(runtime));
    let swapped = false;
    const p = cinematics.playStairDescent(player, {
      startWorldCenter: tileToWorldCenter(SPATIAL_CONSTANTS.ARENA_A_ORIGIN, 2, 2),
      destWorldCenter: tileToWorldCenter(SPATIAL_CONSTANTS.ARENA_B_ORIGIN, 2, 2),
      onSwapAtBlack: () => {
        swapped = true;
      },
    });
    await system.tickManyAsync(STAIR_DESCENT_TICKS);
    await p;
    expect(swapped).toBe(true);
    expect(player.playedAnimations.some((a) => a.name === PLAYER_ANIMATION_IDS.STAIR_WALK)).toBe(true);
    expect(player.camera.events.at(-1)?.kind).toBe('clear');
  });

  it('[F18] Stair Ascent cinematic (53 ticks) plays stair_climb and restores first-person camera', async () => {
    const { runtime, system, player } = createMockBedrockRuntime();
    const cinematics = new CinematicDirector(runtime, new AudioDirector(runtime));
    const p = cinematics.playStairAscent(player, {
      startWorldCenter: tileToWorldCenter(SPATIAL_CONSTANTS.ARENA_B_ORIGIN, 2, 2),
      destWorldCenter: tileToWorldCenter(SPATIAL_CONSTANTS.ARENA_A_ORIGIN, 2, 2),
    });
    await system.tickManyAsync(STAIR_ASCENT_TICKS);
    await p;
    expect(player.playedAnimations.some((a) => a.name === PLAYER_ANIMATION_IDS.STAIR_CLIMB)).toBe(true);
    expect(player.camera.activePreset).toBeNull();
  });

  it('[F18] Chasm Fall cinematic (64 ticks) runs parabolic fall, FOV zoom, falling SFX & impact shake', async () => {
    const { runtime, system, player } = createMockBedrockRuntime();
    const cinematics = new CinematicDirector(runtime, new AudioDirector(runtime));
    const p = cinematics.playChasmFall(player, {
      startWorldCenter: tileToWorldCenter(SPATIAL_CONSTANTS.ARENA_A_ORIGIN, 3, 3),
      destWorldCenter: tileToWorldCenter(SPATIAL_CONSTANTS.ARENA_B_ORIGIN, 3, 3),
      featherFall: false,
    });
    await system.tickManyAsync(CHASM_FALL_TICKS);
    await p;
    expect(player.playedAnimations.some((a) => a.name === PLAYER_ANIMATION_IDS.CHASM_FALL)).toBe(true);
    expect(player.camera.events.some((e) => e.kind === 'addShake')).toBe(true);
    expect(player.camera.currentFov).toBe(70);
  });
});
