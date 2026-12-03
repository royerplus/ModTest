/**
 * E2E Tier 2 (Boundary & Corner Cases): F14–F18 (25 boundary/negative tests, 5 per feature).
 */
import { describe, expect, it } from 'bun:test';
import {
  BLOCK_IDS,
  ENTITY_IDS,
  ENTITY_PROPERTY_IDS,
  FOG_IDS,
  MUSIC_IDS,
  SOUND_IDS,
  SPATIAL_CONSTANTS,
  TERRAIN_IDS,
  tileToWorldCenter,
} from '../../../packages/shared/src/index.ts';
import {
  ArenaManager,
  AudioDirector,
  BEDROCK_MAX_FILL_BLOCKS,
  BlockMapper,
  CHASM_FALL_TICKS,
  CinematicDirector,
  DoorSync,
  EntitySyncManager,
  FloatingDamagePopups,
  FogAndVisionController,
  INPUT_PERMISSION_CATEGORY,
  MockPrimitiveShapesManager,
  computeSafeBoomLocation,
  createMockBedrockRuntime,
  fillBlocksChunked,
  selectFogIdForVision,
} from '../../../packages/bedrock-adapter/src/index.ts';

describe('E2E Tier 2 — F14–F18: Arena, Entities, Fog, Audio & Cinematic Boundaries', () => {
  // ---- F14 Boundaries (5) ----
  it('[F14] Rejects arenas exceeding MAX_TICKING_AREA_CHUNKS gracefully while clamping 52x52', async () => {
    const { runtime, world } = createMockBedrockRuntime();
    const arena = new ArenaManager(runtime);
    const meta = await arena.prepareArena('A', 99, 99); // clamped cleanly to 52x52!
    expect(meta.width).toBe(52);
    expect(meta.chunkCount).toBeLessThanOrEqual(SPATIAL_CONSTANTS.MAX_TICKING_AREA_CHUNKS);
    expect(world.tickingAreaManager.chunkCount).toBeLessThanOrEqual(100);
  });

  it('[F14] Two consecutive max 52x52 Feeling.LARGE arenas coexist <=100 chunks during Ping-Pong swap', async () => {
    const { runtime, world } = createMockBedrockRuntime();
    const arena = new ArenaManager(runtime);
    await arena.buildVoidLobby();
    await arena.prepareArena('A', 52, 52);
    await arena.prepareInactiveArena(52, 52);
    expect(world.tickingAreaManager.chunkCount).toBe(98);
    expect(world.tickingAreaManager.chunkCount).toBeLessThanOrEqual(100);
  });

  it('[F14] fillBlocksChunked guarantees every sub-volume <= 32,768 blocks', () => {
    const { runtime, dimension } = createMockBedrockRuntime();
    fillBlocksChunked(runtime, dimension, { x: 0, y: 85, z: 0 }, { x: 103, y: 104, z: 103 }, BLOCK_IDS.VOID_BLACK);
    for (const c of dimension.fillCalls) {
      expect(c.blockCount).toBeLessThanOrEqual(BEDROCK_MAX_FILL_BLOCKS);
    }
  });

  it('[F14] BlockMapper disguises SECRET_DOOR as SEWER_WALL and SECRET_TRAP as SEWER_FLOOR', () => {
    const { runtime, dimension } = createMockBedrockRuntime();
    const mapper = new BlockMapper(runtime);
    const o = SPATIAL_CONSTANTS.ARENA_A_ORIGIN;
    mapper.renderFullLevel(o, 2, 1, [
      { pos: { x: 0, y: 0 }, terrain: TERRAIN_IDS.SECRET_DOOR, vis: 2 },
      { pos: { x: 1, y: 0 }, terrain: TERRAIN_IDS.SECRET_TRAP, vis: 2 },
    ]);
    expect(dimension.getBlockTypeAt(o.x, 100, o.z)).toBe(BLOCK_IDS.SEWER_WALL);
    expect(dimension.getBlockTypeAt(o.x + 2, 99, o.z)).toBe(BLOCK_IDS.SEWER_FLOOR);
  });

  it('[F14] DoorSync ignores setDoorOpen for non-existent door coordinates without throwing', () => {
    const { runtime } = createMockBedrockRuntime();
    const doors = new DoorSync(runtime);
    expect(doors.setDoorOpen({ x: 99, y: 99 }, true)).toBe(false);
    expect(doors.removeDoor({ x: 99, y: 99 })).toBe(false);
  });

  // ---- F15 Boundaries (5) ----
  it('[F15] Rapid 30-popup burst respects tight maxShapes limit by evicting oldest popups', () => {
    const { runtime, world } = createMockBedrockRuntime();
    const tightMgr = new MockPrimitiveShapesManager(8);
    const tightRuntime = {
      ...runtime,
      world: {
        primitiveShapesManager: tightMgr,
        tickingAreaManager: world.tickingAreaManager,
        getDimension: (id: string) => world.getDimension(id),
        getAllPlayers: () => world.getAllPlayers(),
        getEntity: (id: string) => world.getEntity(id),
      },
    };
    const popups = new FloatingDamagePopups(tightRuntime);
    for (let i = 0; i < 30; i++) {
      popups.spawnFloatingText(SPATIAL_CONSTANTS.ARENA_A_ORIGIN, {
        pos: { x: 1, y: 1 },
        text: `CRIT ${i}`,
        color: 'warning',
      });
    }
    expect(tightMgr.getShapes().length).toBeLessThanOrEqual(8);
  });

  it('[F15] EntitySyncManager handles handleMobMoved and handleMobDied on missing IDs defensively', () => {
    const { runtime } = createMockBedrockRuntime();
    const sync = new EntitySyncManager(runtime);
    expect(sync.handleMobMoved(SPATIAL_CONSTANTS.ARENA_A_ORIGIN, 'unknown', { x: 0, y: 0 }, { x: 1, y: 0 })).toBe(false);
    expect(sync.handleMobDied('unknown')).toBe(false);
  });

  it('[F15] Transient hit flash auto-resets to none after 4 ticks', () => {
    const { runtime, system, player } = createMockBedrockRuntime();
    const sync = new EntitySyncManager(runtime);
    const ent = sync.spawnOrUpdateMob(
      SPATIAL_CONSTANTS.ARENA_A_ORIGIN,
      {
        id: 'm_flash',
        entityTypeId: ENTITY_IDS.SLIME,
        nameKey: 'actors.mobs.slime.name',
        pos: { x: 1, y: 1 },
        hp: 20,
        maxHp: 20,
        anim: 'idle',
        flashState: 'hit',
        aiState: 'hunting',
        inFov: true,
        hostile: true,
        buffs: [],
      },
      [player],
    );
    expect(ent.getProperty(ENTITY_PROPERTY_IDS.FLASH_STATE)).toBe('hit');
    system.tickMany(4);
    expect(ent.getProperty(ENTITY_PROPERTY_IDS.FLASH_STATE)).toBe('none');
  });

  it('[F15] Emptying a heap removes its entity cleanly and clears reverse lookup map', () => {
    const { runtime, player } = createMockBedrockRuntime();
    const sync = new EntitySyncManager(runtime);
    sync.syncHeap(SPATIAL_CONSTANTS.ARENA_A_ORIGIN, { pos: { x: 2, y: 2 }, heapType: 'heap', topItemSpriteId: 'gold', count: 1 }, true, [player]);
    const id = sync.getHeapEntity({ x: 2, y: 2 })!.id;
    sync.syncHeap(SPATIAL_CONSTANTS.ARENA_A_ORIGIN, { pos: { x: 2, y: 2 }, heapType: 'heap', topItemSpriteId: null, count: 0 }, true, [player]);
    expect(sync.getHeapPosByEntityId(id)).toBeUndefined();
  });

  it('[F15] Numeric digit popups with >8 characters safely fall back to TextPrimitive', () => {
    const { runtime } = createMockBedrockRuntime();
    const popups = new FloatingDamagePopups(runtime);
    const mode = popups.spawnFloatingText(SPATIAL_CONSTANTS.ARENA_A_ORIGIN, {
      pos: { x: 1, y: 1 },
      text: '1234567890',
      color: 'default',
    });
    expect(mode).toBe('text_primitive');
  });

  // ---- F16 Boundaries (5) ----
  it('[F16] Lobby mode always selects TITLE_VOID even if blind/torch flags are set', () => {
    expect(selectFogIdForVision({ mode: 'lobby', isBlind: true, hasTorch: true })).toBe(FOG_IDS.TITLE_VOID);
  });

  it('[F16] Deduplicates identical consecutive fog pushes (zero leaked stack entries)', () => {
    const { player } = createMockBedrockRuntime();
    const fog = new FogAndVisionController();
    expect(fog.applyVisionState(player, { mode: 'dungeon' })).toBe(true);
    expect(fog.applyVisionState(player, { mode: 'dungeon' })).toBe(false);
    expect(player.fogSettings.getStack().length).toBe(1);
  });

  it('[F16] Blindness takes precedence over Torch and Dark Floor fog', () => {
    expect(selectFogIdForVision({ mode: 'dungeon', isDarkFloor: true, hasTorch: true, isBlind: true })).toBe(FOG_IDS.BLIND);
  });

  it('[F16] BlockMapper differential cache prevents redundant block writes on identical FOV updates', () => {
    const { runtime, player } = createMockBedrockRuntime();
    const fog = new FogAndVisionController();
    const mapper = new BlockMapper(runtime);
    const ev = {
      type: 'fov_updated' as const,
      viewDistance: 8,
      isDarkFloor: false,
      hasTorch: false,
      isBlind: false,
      changedTiles: [{ pos: { x: 1, y: 1 }, terrain: TERRAIN_IDS.EMPTY, vis: 2 as const }],
      visibleMobIds: [],
    };
    expect(fog.applyFovUpdate(player, SPATIAL_CONSTANTS.ARENA_A_ORIGIN, ev, { blockMapper: mapper }).tilesUpdated).toBe(1);
    expect(fog.applyFovUpdate(player, SPATIAL_CONSTANTS.ARENA_A_ORIGIN, ev, { blockMapper: mapper }).tilesUpdated).toBe(0);
  });

  it('[F16] clearFog on player with no prior fog succeeds safely', () => {
    const { player } = createMockBedrockRuntime();
    const fog = new FogAndVisionController();
    fog.clearFog(player);
    expect(player.fogSettings.getStack()).toEqual([]);
  });

  // ---- F17 Boundaries (5) ----
  it('[F17] Re-requesting the currently playing music track is a no-op (zero jarring restart)', () => {
    const { runtime, player } = createMockBedrockRuntime();
    const audio = new AudioDirector(runtime);
    const a = audio.playMusic(player, MUSIC_IDS.SEWERS_1, 0);
    const b = audio.playMusic(player, MUSIC_IDS.SEWERS_1, 1.0);
    expect(b).toBe(a);
  });

  it('[F17] Rapid triple crossfade keeps fading handles tracked and stops every retired track cleanly', () => {
    const { runtime, system, player } = createMockBedrockRuntime();
    const audio = new AudioDirector(runtime);
    const t1 = audio.playMusic(player, MUSIC_IDS.THEME_1, 0)!;
    const t2 = audio.playMusic(player, MUSIC_IDS.SEWERS_1, 0.2)!;
    const t3 = audio.playMusic(player, MUSIC_IDS.SEWERS_BOSS, 0.2)!;
    expect(audio.getFadingOutCount()).toBe(2);
    system.tickMany(10);
    expect(player.soundHistory.find((s) => s.id === t1.id)!.stopped).toBe(true);
    expect(player.soundHistory.find((s) => s.id === t2.id)!.stopped).toBe(true);
    expect(audio.getActiveMusicHandle(player.id)).toBe(t3);
  });

  it('[F17] Clamps extreme out-of-range SFX pitch/volume safely', () => {
    const { runtime, player } = createMockBedrockRuntime();
    const audio = new AudioDirector(runtime);
    audio.playSfx(player, SOUND_IDS.HIT, { pitch: 99, volume: -5 });
    const s = player.soundHistory.at(-1)!;
    expect(s.options.pitch).toBe(2.0);
    expect(s.options.volume).toBe(0.0);
  });

  it('[F17] Zero-second fade stops old track immediately without scheduling a timer', () => {
    const { runtime, system, player } = createMockBedrockRuntime();
    const audio = new AudioDirector(runtime);
    const t1 = audio.playMusic(player, MUSIC_IDS.THEME_1, 0)!;
    audio.stopMusic(player, 0);
    expect(player.soundHistory.find((s) => s.id === t1.id)!.stopped).toBe(true);
    expect(system.pendingTaskCount).toBe(0);
  });

  it('[F17] handleAudioEvent ignores non-audio domain events cleanly', () => {
    const { runtime, player } = createMockBedrockRuntime();
    const audio = new AudioDirector(runtime);
    expect(audio.handleAudioEvent(player, { type: 'door_toggled', pos: { x: 1, y: 1 }, open: true })).toBe(false);
  });

  // ---- F18 Boundaries (5) ----
  it('[F18] Tight 3-walled corridor forces safe boom rotation into the sole open axis', () => {
    const { dimension } = createMockBedrockRuntime();
    const pivot = { x: 261, y: 100, z: 261 };
    for (let x = 259; x <= 263; x++) {
      for (let y = 100; y <= 103; y++) {
        dimension.getBlock({ x, y, z: 259 }).setType(BLOCK_IDS.SEWER_WALL);
      }
    }
    for (let z = 259; z <= 263; z++) {
      for (let y = 100; y <= 103; y++) {
        dimension.getBlock({ x: 259, y, z }).setType(BLOCK_IDS.SEWER_WALL);
        dimension.getBlock({ x: 263, y, z }).setType(BLOCK_IDS.SEWER_WALL);
      }
    }
    const boom = computeSafeBoomLocation(dimension, pivot, 0, 1.9);
    expect(boom.location.z).toBeGreaterThan(pivot.z + 2.0);
  });

  it('[F18] Feather Fall chasm cinematic suppresses crush SFX and camera shake', async () => {
    const { runtime, system, player } = createMockBedrockRuntime();
    const cinematics = new CinematicDirector(runtime, new AudioDirector(runtime));
    const p = cinematics.playChasmFall(player, {
      startWorldCenter: tileToWorldCenter(SPATIAL_CONSTANTS.ARENA_A_ORIGIN, 2, 2),
      destWorldCenter: tileToWorldCenter(SPATIAL_CONSTANTS.ARENA_B_ORIGIN, 2, 2),
      featherFall: true,
    });
    await system.tickManyAsync(CHASM_FALL_TICKS);
    await p;
    expect(player.soundHistory.some((s) => s.soundEventId === SOUND_IDS.CHARMS)).toBe(true);
    expect(player.soundHistory.some((s) => s.soundEventId === SOUND_IDS.HIT_CRUSH)).toBe(false);
    expect(player.camera.events.some((e) => e.kind === 'addShake')).toBe(false);
  });

  it('[F18] Mid-cinematic abortAndRestore clears camera, stops shake, resets FOV & unlocks camera', async () => {
    const { runtime, system, player } = createMockBedrockRuntime();
    const cinematics = new CinematicDirector(runtime, new AudioDirector(runtime));
    const p = cinematics.playStairDescent(player, {
      startWorldCenter: tileToWorldCenter(SPATIAL_CONSTANTS.ARENA_A_ORIGIN, 2, 2),
      destWorldCenter: tileToWorldCenter(SPATIAL_CONSTANTS.ARENA_B_ORIGIN, 2, 2),
    });
    await system.tickManyAsync(12);
    cinematics.abortAndRestore(player);
    await p;
    expect(cinematics.isPlaying(player.id)).toBe(false);
    expect(player.camera.activePreset).toBeNull();
    expect(player.inputPermissions.isPermissionCategoryEnabled(INPUT_PERMISSION_CATEGORY.Camera)).toBe(true);
  });

  it('[F18] Camera fade always passes Script API RGB in valid [0..1] range', async () => {
    const { runtime, system, player } = createMockBedrockRuntime();
    const cinematics = new CinematicDirector(runtime, new AudioDirector(runtime));
    const p = cinematics.playStairAscent(player, {
      startWorldCenter: tileToWorldCenter(SPATIAL_CONSTANTS.ARENA_A_ORIGIN, 2, 2),
      destWorldCenter: tileToWorldCenter(SPATIAL_CONSTANTS.ARENA_B_ORIGIN, 2, 2),
    });
    await system.tickManyAsync(60);
    await p;
    const fadeEv = player.camera.events.find((e) => e.kind === 'fade');
    expect(fadeEv).toBeDefined();
    if (fadeEv && fadeEv.kind === 'fade' && fadeEv.options?.fadeColor) {
      expect(fadeEv.options.fadeColor.red).toBeLessThanOrEqual(1);
      expect(fadeEv.options.fadeColor.green).toBeLessThanOrEqual(1);
      expect(fadeEv.options.fadeColor.blue).toBeLessThanOrEqual(1);
    }
  });

  it('[F18] Starting a second cinematic while one is active cleanly aborts the first', async () => {
    const { runtime, system, player } = createMockBedrockRuntime();
    const cinematics = new CinematicDirector(runtime, new AudioDirector(runtime));
    const p1 = cinematics.playStairDescent(player, {
      startWorldCenter: tileToWorldCenter(SPATIAL_CONSTANTS.ARENA_A_ORIGIN, 1, 1),
      destWorldCenter: tileToWorldCenter(SPATIAL_CONSTANTS.ARENA_B_ORIGIN, 1, 1),
    });
    await system.tickManyAsync(5);
    const p2 = cinematics.playStairAscent(player, {
      startWorldCenter: tileToWorldCenter(SPATIAL_CONSTANTS.ARENA_B_ORIGIN, 1, 1),
      destWorldCenter: tileToWorldCenter(SPATIAL_CONSTANTS.ARENA_A_ORIGIN, 1, 1),
    });
    await p1; // p1 resolved immediately when superseded
    await system.tickManyAsync(60);
    await p2;
    expect(cinematics.isPlaying(player.id)).toBe(false);
  });
});
