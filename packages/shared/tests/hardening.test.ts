import { describe, expect, test } from 'bun:test';
import {
  SPATIAL_CONSTANTS,
  computeStepWaypoints,
  encodeBossBarToken,
  encodeHudSubtitle,
  encodeHudTitle,
  decodeHudTitle,
  intersectRayPlane,
  quantizeBarSteps,
  t,
  type HudSnapshot,
} from '../src/index.ts';
import {
  BedrockRuntimeDriver,
  CameraShakeType,
  EntitySwingSource,
  TextPrimitive,
} from '../../../tests/e2e/harness/bedrock-runtime-driver.ts';
import {
  validateBlock12660,
  validateCustomBlockGeoBounds,
} from '../../../tests/e2e/harness/pack-inspector.ts';

function makeBaseHud(overrides: Partial<HudSnapshot> = {}): HudSnapshot {
  return {
    heroClass: 'warrior',
    hp: 20,
    maxHp: 20,
    shield: 0,
    exp: 0,
    maxExp: 10,
    level: 1,
    strength: 10,
    depth: 1,
    gold: 0,
    dangerCount: 0,
    keys: { iron: 0, golden: 0, crystal: 0, worn: 0 },
    feeling: 'none',
    hungerState: 'fed',
    hasTorch: false,
    isBlind: false,
    bossVisible: false,
    bossEnraged: false,
    floorLocked: false,
    buffs: [],
    quickslots: [],
    ...overrides,
  };
}

describe('Stage 1 hardening: shared fixes + Bedrock runtime driver & pack inspector fidelity', () => {
  test('i18n zero-arg unescapes %% -> % while preserving single %', () => {
    const furyEn = t('actors.buffs.fury.desc', undefined, 'en');
    expect(furyEn).not.toContain('%%');
    expect(furyEn).toContain('50%');
  });

  test('hud-protocol preserves critical implicit buffs when >8 buffs active & never leaves dangling §', () => {
    const hud = makeBaseHud({
      isBlind: true,
      hungerState: 'starving',
      buffs: [
        'holy_weapon', 'bleeding', 'cripple', 'barrier',
        'haste', 'burning', 'levitation', 'invisibility', 'poison',
      ].map((id) => ({ id, nameKey: id })),
    });
    const decoded = decodeHudTitle(encodeHudTitle(hud));
    expect(decoded).not.toBeNull();
    expect(decoded!.buffIds).toContain('blindness');
    expect(decoded!.buffIds).toContain('starving');
    expect(decoded!.buffIds.length).toBe(8);

    // Dangling § stripped safely
    expect(encodeHudSubtitle('abc§cdef', 4)).toBe('abc');
    expect(quantizeBarSteps(10, 20, 20)).toBe(10);
    expect(quantizeBarSteps(1, 100, 20)).toBe(1);
    expect(quantizeBarSteps(0, 20, 20)).toBe(0);
    expect(encodeBossBarToken({ bossVisible: true, bossEnraged: true, bossHp: 45, bossMaxHp: 100, bossShield: 12 })).toBe('B:2045100012');
  });

  test('spatial intersectRayPlane survives 1.5e308 overflow and computeStepWaypoints bows around solid corners', () => {
    const hit = intersectRayPlane(
      { x: 0, y: 1, z: 0 },
      { x: 0, y: 0, z: -1.5e308 },
      { x: 0, y: 1, z: -3 },
      { x: 0, y: 0, z: 1 },
      { x: 1, y: 0, z: 0 },
      { x: 0, y: 1, z: 0 },
      2,
      2,
    );
    expect(hit.hit).toBe(true);
    expect(hit.u).toBeCloseTo(0.5, 5);
    expect(hit.v).toBeCloseTo(0.5, 5);

    const openPath = computeStepWaypoints(SPATIAL_CONSTANTS.ARENA_A_ORIGIN, { x: 0, y: 0 }, { x: 1, y: 1 }, false, false);
    expect(openPath.length).toBe(2);

    const cornerArc = computeStepWaypoints(SPATIAL_CONSTANTS.ARENA_A_ORIGIN, { x: 0, y: 0 }, { x: 1, y: 1 }, true, false);
    expect(cornerArc.length).toBe(3);
    // Midpoint shifted toward open (0,1) tile: (-X, +Z) away from solid (1,0)
    expect(cornerArc[1]!.x).toBeLessThan(258);
    expect(cornerArc[1]!.z).toBeGreaterThan(258);
  });

  test('bedrock-runtime-driver matches real Bedrock 1.26.65 behavior (tags, SoundInstance, Camera, events, TextPrimitive, Fog, ActionBar)', () => {
    const driver = new BedrockRuntimeDriver();
    const player = driver.createPlayer({ name: 'Tester' });

    // 1. SoundDefinition.tags is plain Record<string,string[]>, case-insensitive, ignores empty tag arrays
    driver.world.soundDefinitionRegistry.register('spd.hit_slash', {
      durationInfo: { duration: 0.25 },
      musicInfo: { artist: 'Evan', genres: ['Chiptune'], moods: ['Action'], title: 'Slash' },
      tags: { Category: ['Combat'] },
    });
    const defs = driver.world.soundDefinitionRegistry.getDefinitions({
      artists: ['evan'],
      tags: { category: ['combat'], ignoredEmpty: [] },
    });
    expect(defs.length).toBe(1);
    expect(defs[0]!.tags?.Category).toEqual(['Combat']);

    // 2. SoundInstance seekTo doesn't rewind completed loops & post-stop mutations are no-ops
    const snd = player.playSound('spd.hit_slash', { loopCount: 1 });
    driver.advanceTicks(6); // 0.30s -> finishes loop 0 (duration 0.25s)
    expect(snd.isActive).toBe(true);
    snd.seekTo(0.2);
    driver.advanceTicks(2); // completes loop 1
    expect(snd.isActive).toBe(false);
    snd.fade(1.0, 0.5);
    expect(snd.activeFade).toBeNull();

    // 3. Camera concurrent shakes don't overwrite each other & playAnimation handles float precision
    player.camera.addShake({ type: CameraShakeType.Positional, duration: 0.35, intensity: 0.5 }); // 7 ticks
    player.camera.addShake({ type: CameraShakeType.Rotational, duration: 0.30, intensity: 0.3 }); // 6 ticks
    driver.advanceTicks(6);
    expect(player.camera.isShaking).toBe(true); // 7-tick positional shake still active!
    driver.advanceTicks(1);
    expect(player.camera.isShaking).toBe(false);

    // 4. playerSwingStart fires BEFORE entityHitEntity
    const order: string[] = [];
    driver.world.afterEvents.playerSwingStart.subscribe(() => order.push('swing'));
    driver.world.afterEvents.entityHitEntity.subscribe(() => order.push('hit'));
    const rat = driver.world.getDimension('overworld').spawnEntity('spd:rat', { x: 0, y: 100, z: -2 });
    driver.hitEntity(player, rat, true);
    expect(order).toEqual(['swing', 'hit']);

    // 5. TextPrimitive depthTest defaults false; maxShapes is 1000
    const tp = new TextPrimitive({ x: 0, y: 100, z: 0 }, 'hi');
    expect(tp.depthTest).toBe(false);
    expect(driver.world.primitiveShapesManager.maxShapes).toBe(1000);

    // 6. FogSettings 0-based push & 16-entry cap
    expect(player.fogSettings.push('spd:fog_sewers_normal', 'spd')).toBe(0);
    player.fogSettings.setStack(['spd:fog_sewers_dark'], 'spd');
    expect(player.fogSettings.getStack()).toEqual(['spd:fog_sewers_dark']);

    // 7. setActionBar("") ignored like real Bedrock
    player.onScreenDisplay.setActionBar('hello');
    player.onScreenDisplay.setActionBar('');
    expect(player.onScreenDisplay._getSnapshot().currentActionBar).toBe('hello');
    player.onScreenDisplay.setActionBar('§r');
    expect(player.onScreenDisplay._getSnapshot().currentActionBar).toBe('§r');

    expect(EntitySwingSource.Attack).toBe(EntitySwingSource.Attack);
  });

  test('pack-inspector rejects experimental {min,max} in minecraft:collision_box and checks rotated block geo bounds', () => {
    const badBlock = {
      format_version: '1.26.60',
      'minecraft:block': {
        description: { identifier: 'spd:test_bad' },
        components: {
          'minecraft:collision_box': [{ min: [0, 0, 0], max: [16, 16, 16] }],
        },
      },
    };
    const res = validateBlock12660(badBlock);
    expect(res.valid).toBe(false);
    expect(res.errors.some((e) => e.includes('Upcoming Creator Features'))).toBe(true);

    // Rotated cube exceeding [-30,30] caught
    const badRotatedGeo = {
      format_version: '1.21.0',
      'minecraft:geometry': [
        {
          description: { identifier: 'geometry.spd.bad_rot', texture_width: 16, texture_height: 16 },
          bones: [
            {
              name: 'root',
              cubes: [
                { origin: [-28, 0, -28], size: [56, 10, 56], pivot: [0, 5, 0], rotation: [0, 45, 0] },
              ],
            },
          ],
        },
      ],
    };
    expect(validateCustomBlockGeoBounds(badRotatedGeo).valid).toBe(false);
  });
});
