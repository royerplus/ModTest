import { describe, expect, it } from 'bun:test';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import {
  CAMERA_PRESET_IDS,
  ENTITY_IDS,
  ENTITY_PROPERTY_IDS,
  FOG_IDS,
  MUSIC_IDS,
  PARTICLE_IDS,
  PLAYER_ANIMATION_IDS,
  SOUND_IDS,
  SPATIAL_CONSTANTS,
  TERRAIN_IDS,
  tileToWorldCenter,
} from '@spd/shared';
import {
  AudioDirector,
  BlockMapper,
  CHASM_FALL_TICKS,
  CinematicDirector,
  EntitySyncManager,
  FogAndVisionController,
  INPUT_PERMISSION_CATEGORY,
  SPD_FOG_TAG,
  STAIR_ASCENT_TICKS,
  STAIR_DESCENT_TICKS,
  computeSafeBoomLocation,
  createMockBedrockRuntime,
  selectFogIdForVision,
} from '../src/index.ts';

function walkTsFiles(dir: string): string[] {
  const out: string[] = [];
  for (const ent of fs.readdirSync(dir, { withFileTypes: true })) {
    const full = path.join(dir, ent.name);
    if (ent.isDirectory()) out.push(...walkTsFiles(full));
    else if (ent.isFile() && ent.name.endsWith('.ts')) out.push(full);
  }
  return out;
}

describe('M3 F16–F18 — FogAndVision, AudioDirector & CinematicDirector', () => {
  it('enforces ZERO @minecraft/server-graphics runtime imports across bedrock-adapter/src', () => {
    const srcRoot = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../src');
    const files = walkTsFiles(srcRoot);
    expect(files.length).toBeGreaterThan(5);
    for (const file of files) {
      const content = fs.readFileSync(file, 'utf8');
      expect(content).not.toMatch(/from\s+['"]@minecraft\/server-graphics['"]/);
      expect(content).not.toMatch(/require\(\s*['"]@minecraft\/server-graphics['"]\s*\)/);
    }
  });

  it('resolves all 5 fog presets with priority Blind > Torch > Dark > Normal and deduplicates stack updates', () => {
    const { runtime, player } = createMockBedrockRuntime();
    const fog = new FogAndVisionController();
    const mapper = new BlockMapper(runtime);
    const entitySync = new EntitySyncManager(runtime);
    const origin = SPATIAL_CONSTANTS.ARENA_A_ORIGIN;

    expect(selectFogIdForVision({ mode: 'lobby', isBlind: true })).toBe(FOG_IDS.TITLE_VOID);
    expect(selectFogIdForVision({ mode: 'dungeon', isBlind: true, hasTorch: true, isDarkFloor: true })).toBe(FOG_IDS.BLIND);
    expect(selectFogIdForVision({ mode: 'dungeon', hasTorch: true, isDarkFloor: true })).toBe(FOG_IDS.TORCH);
    expect(selectFogIdForVision({ mode: 'dungeon', isDarkFloor: true })).toBe(FOG_IDS.SEWERS_DARK);
    expect(selectFogIdForVision({ mode: 'dungeon' })).toBe(FOG_IDS.SEWERS_NORMAL);

    // Push lobby fog -> deduplicate identical push -> switch to dark floor
    expect(fog.applyVisionState(player, { mode: 'lobby' })).toBe(true);
    expect(player.fogSettings.getStack()).toEqual([FOG_IDS.TITLE_VOID]);
    expect(player.fogSettings.getTags()).toEqual([SPD_FOG_TAG]);

    expect(fog.applyVisionState(player, { mode: 'lobby' })).toBe(false);
    expect(player.fogSettings.pushLog.length).toBe(1);

    // Rejoin forceReapply re-pushes current fog
    expect(fog.forceReapply(player)).toBe(true);
    expect(player.fogSettings.pushLog.length).toBe(2);

    // Coordinated `applyFovUpdate` syncs fog + BlockMapper + EntitySyncManager together
    entitySync.spawnOrUpdateMob(
      origin,
      {
        id: 'rat_hidden',
        entityTypeId: ENTITY_IDS.RAT,
        nameKey: 'actors.mobs.rat.name',
        pos: { x: 2, y: 2 },
        hp: 8,
        maxHp: 8,
        anim: 'idle',
        aiState: 'sleeping',
        inFov: true,
        hostile: true,
        buffs: [],
      },
      [player],
    );

    const res = fog.applyFovUpdate(
      player,
      origin,
      {
        type: 'fov_updated',
        viewDistance: 5,
        isDarkFloor: true,
        hasTorch: false,
        isBlind: false,
        changedTiles: [{ pos: { x: 1, y: 1 }, terrain: TERRAIN_IDS.EMPTY, vis: 2 }],
        visibleMobIds: [],
      },
      { blockMapper: mapper, entitySync, players: [player] },
    );
    expect(res.fogChanged).toBe(true);
    expect(res.tilesUpdated).toBe(1);
    expect(player.fogSettings.getStack()).toEqual([FOG_IDS.SEWERS_DARK]);
    const hiddenEnt = entitySync.getMobEntity('rat_hidden')!;
    expect(player.getPropertyOverrideForEntity(hiddenEnt.id, ENTITY_PROPERTY_IDS.IN_FOV)).toBe(false);

    fog.clearFog(player);
    expect(player.fogSettings.getStack()).toEqual([]);
  });

  it('retains looping music handles strongly in Map, crossfades smoothly, and plays UI/spatial SFX', () => {
    const { runtime, system, player } = createMockBedrockRuntime();
    const audio = new AudioDirector(runtime);

    // UI cues (mandatory `spd.ui.open`, `spd.click`, `spd.ui.close`, `spd.ui.hover`)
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

    // Start looping Title music (`loopCount: -1`) stored strongly in Map
    const h1 = audio.playMusic(player, MUSIC_IDS.THEME_1, 0)!;
    expect(h1.soundEventId).toBe(MUSIC_IDS.THEME_1);
    expect(audio.getActiveMusicHandle(player.id)).toBe(h1);
    expect(audio.getActiveMusicCount()).toBe(1);
    expect(player.soundHistory.at(-1)!.options.loopCount).toBe(-1);

    // Re-requesting the same track does NOT restart it
    const h1Same = audio.playMusic(player, MUSIC_IDS.THEME_1, 1.0);
    expect(h1Same).toBe(h1);

    // Crossfade to Sewers Boss music (1.0s = 20 ticks): old fades to 0 & stops at tick 20, new fades 0 -> 1
    const h2 = audio.playMusic(player, MUSIC_IDS.SEWERS_BOSS, 1.0)!;
    expect(h2.soundEventId).toBe(MUSIC_IDS.SEWERS_BOSS);
    expect(audio.getActiveMusicHandle(player.id)).toBe(h2);
    expect(audio.getFadingOutCount()).toBe(1);

    const mockOld = player.soundHistory.find((s) => s.id === h1.id)!;
    const mockNew = player.soundHistory.find((s) => s.id === h2.id)!;
    expect(mockOld.fades).toEqual([{ duration: 1.0, targetVolume: 0.0, tick: 0 }]);
    expect(mockOld.stopped).toBe(false);
    expect(mockNew.fades).toEqual([{ duration: 1.0, targetVolume: 1.0, tick: 0 }]);

    system.tickMany(20);
    expect(mockOld.stopped).toBe(true);
    expect(audio.getFadingOutCount()).toBe(0);

    // Spatial SFX & domain event routing
    const handled = audio.handleAudioEvent(
      player,
      { type: 'sound', soundId: SOUND_IDS.HIT_SLASH, pos: { x: 2, y: 3 }, pitch: 5.0, volume: 1.0 },
      SPATIAL_CONSTANTS.ARENA_A_ORIGIN,
    );
    expect(handled).toBe(true);
    const hitSfx = player.soundHistory.at(-1)!;
    expect(hitSfx.soundEventId).toBe(SOUND_IDS.HIT_SLASH);
    expect(hitSfx.options.pitch).toBe(2.0); // clamped safely
    expect(hitSfx.options.location).toEqual({
      ...tileToWorldCenter(SPATIAL_CONSTANTS.ARENA_A_ORIGIN, 2, 3),
      y: SPATIAL_CONSTANTS.ARENA_A_ORIGIN.y + 1.0,
    });

    audio.stopAll();
    expect(mockNew.stopped).toBe(true);
    expect(audio.getActiveMusicCount()).toBe(0);
  });

  it('computes 8-ray wall-safe camera booms avoiding walls in tight corridors', () => {
    const { dimension } = createMockBedrockRuntime();
    const pivot = { x: 261, y: 100, z: 261 };

    // Open space -> picks unobstructed primary rear-3/4 angle with full safe clearance
    const openBoom = computeSafeBoomLocation(dimension, pivot, 0, 1.9);
    expect(openBoom.obstructed).toBe(false);
    expect(openBoom.clearance).toBeGreaterThanOrEqual(2.4);

    // Wall directly behind/left/right leaving ONLY South (+Z) corridor open
    for (let x = 258; x <= 264; x++) {
      for (let y = 100; y <= 103; y++) {
        dimension.getBlock({ x, y, z: 259 }).setType('spd:sewer_wall'); // North wall
      }
    }
    for (let z = 259; z <= 264; z++) {
      for (let y = 100; y <= 103; y++) {
        dimension.getBlock({ x: 259, y, z }).setType('spd:sewer_wall'); // West wall
        dimension.getBlock({ x: 263, y, z }).setType('spd:sewer_wall'); // East wall
      }
    }
    const corridorBoom = computeSafeBoomLocation(dimension, pivot, 0, 1.9);
    // Must pivot into the open +Z corridor instead of clipping into the close N/E/W walls!
    expect(corridorBoom.obstructed).toBe(false);
    expect(corridorBoom.location.z).toBeGreaterThan(pivot.z + 2.0);
  });

  it('choreographs 57-tick Stair Descent, 53-tick Stair Ascent, and 64-tick Chasm Fall (normal + Feather Fall)', async () => {
    const { runtime, dimension, system, player } = createMockBedrockRuntime();
    const audio = new AudioDirector(runtime);
    const cinematics = new CinematicDirector(runtime, audio);

    const startA = tileToWorldCenter(SPATIAL_CONSTANTS.ARENA_A_ORIGIN, 4, 4);
    const destB = tileToWorldCenter(SPATIAL_CONSTANTS.ARENA_B_ORIGIN, 2, 2);

    // 1. Stair Descent (57 ticks)
    let builtB = false;
    let swappedAtBlack = false;
    const descDone = cinematics.playStairDescent(player, {
      startWorldCenter: startA,
      destWorldCenter: destB,
      travelDir: 'S',
      onBuildTargetArena: () => {
        builtB = true;
      },
      onSwapAtBlack: () => {
        swappedAtBlack = true;
      },
    });
    expect(builtB).toBe(true);
    expect(cinematics.isPlaying(player.id)).toBe(true);
    expect(player.inputPermissions.isPermissionCategoryEnabled(INPUT_PERMISSION_CATEGORY.Camera)).toBe(false);

    await system.tickManyAsync(STAIR_DESCENT_TICKS);
    await descDone;

    expect(cinematics.isPlaying(player.id)).toBe(false);
    expect(swappedAtBlack).toBe(true);
    expect(player.location.x).toBeCloseTo(destB.x, 3);
    expect(player.location.y).toBeCloseTo(destB.y, 3);
    expect(player.location.z).toBeCloseTo(destB.z, 3);
    expect(player.playedAnimations.some((a) => a.name === PLAYER_ANIMATION_IDS.STAIR_WALK)).toBe(true);
    expect(player.camera.events.some((e) => e.kind === 'setCamera' && e.preset === CAMERA_PRESET_IDS.CINEMATIC)).toBe(true);
    expect(player.camera.events.some((e) => e.kind === 'playAnimation')).toBe(true);
    expect(player.camera.events.some((e) => e.kind === 'fade')).toBe(true);
    expect(player.camera.events.at(-1)?.kind).toBe('clear');
    expect(player.soundHistory.some((s) => s.soundEventId === SOUND_IDS.DESCEND)).toBe(true);
    expect(player.inputPermissions.isPermissionCategoryEnabled(INPUT_PERMISSION_CATEGORY.Camera)).toBe(true);

    // 2. Stair Ascent (53 ticks)
    const ascDone = cinematics.playStairAscent(player, {
      startWorldCenter: destB,
      destWorldCenter: startA,
      travelDir: 'N',
    });
    await system.tickManyAsync(STAIR_ASCENT_TICKS);
    await ascDone;
    expect(player.playedAnimations.some((a) => a.name === PLAYER_ANIMATION_IDS.STAIR_CLIMB)).toBe(true);
    expect(player.location.x).toBeCloseTo(startA.x, 3);

    // 3a. Chasm Fall normal (64 ticks: crush + rocks + Positional & Rotational shake + mist particles)
    let landingEffectsCalled = false;
    const prevSounds = player.soundHistory.length;
    const prevCamEvents = player.camera.events.length;
    const fallDone = cinematics.playChasmFall(player, {
      startWorldCenter: startA,
      destWorldCenter: destB,
      featherFall: false,
      onLandingEffects: () => {
        landingEffectsCalled = true;
      },
    });
    await system.tickManyAsync(CHASM_FALL_TICKS);
    await fallDone;

    const fallSounds = player.soundHistory.slice(prevSounds).map((s) => s.soundEventId);
    const fallCamEvents = player.camera.events.slice(prevCamEvents);
    expect(landingEffectsCalled).toBe(true);
    expect(player.playedAnimations.some((a) => a.name === PLAYER_ANIMATION_IDS.CHASM_FALL)).toBe(true);
    expect(fallSounds).toContain(SOUND_IDS.FALLING);
    expect(fallSounds).toContain(SOUND_IDS.HIT_CRUSH);
    expect(fallSounds).toContain(SOUND_IDS.ROCKS);
    expect(fallCamEvents.some((e) => e.kind === 'addShake' && e.options.type === 'Positional')).toBe(true);
    expect(fallCamEvents.some((e) => e.kind === 'addShake' && e.options.type === 'Rotational')).toBe(true);
    expect(dimension.particles.some((p) => p.effectName === PARTICLE_IDS.CHASM_MIST)).toBe(true);
    expect(player.camera.currentFov).toBe(70);

    // 3b. Chasm Fall with Elixir of Feather Fall (soft landing: spd.charms, ZERO crush/shake!)
    const prevSounds2 = player.soundHistory.length;
    const prevCamEvents2 = player.camera.events.length;
    const featherDone = cinematics.playChasmFall(player, {
      startWorldCenter: destB,
      destWorldCenter: startA,
      featherFall: true,
    });
    await system.tickManyAsync(CHASM_FALL_TICKS);
    await featherDone;

    const featherSounds = player.soundHistory.slice(prevSounds2).map((s) => s.soundEventId);
    const featherCamEvents = player.camera.events.slice(prevCamEvents2);
    expect(featherSounds).toContain(SOUND_IDS.CHARMS);
    expect(featherSounds).not.toContain(SOUND_IDS.HIT_CRUSH);
    expect(featherCamEvents.some((e) => e.kind === 'addShake')).toBe(false);

    // 4. Defensive abortAndRestore mid-cinematic cleans up timers & unlocks camera
    const aborted = cinematics.playStairDescent(player, {
      startWorldCenter: startA,
      destWorldCenter: destB,
    });
    await system.tickManyAsync(10);
    expect(cinematics.isPlaying(player.id)).toBe(true);
    cinematics.abortAndRestore(player);
    await aborted;
    expect(cinematics.isPlaying(player.id)).toBe(false);
    expect(player.inputPermissions.isPermissionCategoryEnabled(INPUT_PERMISSION_CATEGORY.Camera)).toBe(true);
  });
});
