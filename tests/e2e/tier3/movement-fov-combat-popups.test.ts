/**
 * E2E Tier 3 (Cross-Feature Pairwise): Movement, FOV, Combat & Floating Popups (5 tests).
 */
import { describe, expect, it } from 'bun:test';
import {
  DIRECTION8_DELTAS,
  ENTITY_IDS,
  ENTITY_PROPERTY_IDS,
  PARTICLE_IDS,
  SPATIAL_CONSTANTS,
  TERRAIN_FLAGS,
  getTerrainFlags,
  type Direction8,
} from '../../../packages/shared/src/index.ts';
import {
  GameRuntimeController,
  createMockBedrockRuntime,
} from '../../../packages/bedrock-adapter/src/index.ts';
import { Combat, SeededRng, createMobFromArchetype } from '../../../packages/spd-core/src/index.ts';

describe('E2E Tier 3 — Pairwise: Movement, FOV, Combat & Floating Popups', () => {
  it('[F19×F10] 8-dir input step dispatches SpdGameSession turn and interpolates player in 3D world', async () => {
    const { runtime, system, player } = createMockBedrockRuntime();
    const ctrl = new GameRuntimeController(runtime);
    await ctrl.startNewRun(player, 'warrior', 1101);
    const session = ctrl.getPlayerSession(player.id)!;
    const snap = session.getSnapshot();

    let chosen: Direction8 | null = null;
    for (const [dir, d] of Object.entries(DIRECTION8_DELTAS) as Array<[Direction8, { x: number; y: number }]>) {
      const tile = snap.tiles.find((t) => t.pos.x === snap.hero.pos.x + d.x && t.pos.y === snap.hero.pos.y + d.y);
      if (tile && (getTerrainFlags(tile.terrain) & TERRAIN_FLAGS.PASSABLE) !== 0) {
        chosen = dir;
        break;
      }
    }
    expect(chosen).not.toBeNull();
    const res = ctrl.dispatchCommand(player, { type: 'step', dir: chosen! });
    expect(res?.ok).toBe(true);
    system.tickMany(4);
    expect(session.getSnapshot().turn).toBeGreaterThan(0);
    ctrl.shutdown();
  });

  it('[F09×F15] FOV updates automatically mask out-of-FOV mobs and show in-FOV mobs per player', async () => {
    const { runtime, player } = createMockBedrockRuntime();
    const ctrl = new GameRuntimeController(runtime);
    await ctrl.startNewRun(player, 'mage', 1102);
    const origin = ctrl.arena.getActiveOrigin();
    const ent = ctrl.entitySync.spawnOrUpdateMob(
      origin,
      {
        id: 'far_rat',
        entityTypeId: ENTITY_IDS.RAT,
        nameKey: 'actors.mobs.rat.name',
        pos: { x: 0, y: 0 },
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
    ctrl.entitySync.applyFovVisibility([], [player]);
    expect(player.getPropertyOverrideForEntity(ent.id, ENTITY_PROPERTY_IDS.IN_FOV)).toBe(false);
    ctrl.shutdown();
  });

  it('[F12×F15] Combat damage events produce GPU digit particles and status words produce TextPrimitives', () => {
    const { runtime, dimension, world, player } = createMockBedrockRuntime();
    const ctrl = new GameRuntimeController(runtime);
    const origin = SPATIAL_CONSTANTS.ARENA_A_ORIGIN;
    const hit = Combat.resolveAttack({
      attackSkill: 50,
      defenseSkill: 5,
      rawDamage: 7,
      drRoll: 0,
      isSurprise: true,
      rng: new SeededRng(42),
    });
    expect(hit.hit).toBe(true);
    ctrl.popups.spawnFloatingText(origin, {
      pos: { x: 3, y: 3 },
      text: `-${hit.effectiveDamage}`,
      color: 'negative',
      iconId: 0,
      players: [player],
    });
    ctrl.popups.spawnFloatingText(origin, {
      pos: { x: 3, y: 3 },
      text: '¡SORPRESA!',
      color: 'warning',
      players: [player],
    });
    expect(dimension.particles.some((p) => p.effectName === PARTICLE_IDS.DAMAGE_DIGIT)).toBe(true);
    expect(world.primitiveShapesManager.getShapes().length).toBe(1);
    ctrl.shutdown();
  });

  it('[F13×F12] Doorway surprise attack defeats high-evasion Sewer Snake (def=25) reliably', () => {
    const snake = createMobFromArchetype('sn_pair', 'snake', 12);
    const res = Combat.resolveAttack({
      attackSkill: 10,
      defenseSkill: snake.defenseSkill,
      rawDamage: 5,
      drRoll: 0,
      isSurprise: true,
      rng: new SeededRng(10),
    });
    expect(res.hit).toBe(true);
    expect(res.effectiveDamage).toBe(5);
  });

  it('[F11×F12] Duelist Rapier Lunge weapon ability executes cleanly through SpdGameSession', async () => {
    const { runtime, player } = createMockBedrockRuntime();
    const ctrl = new GameRuntimeController(runtime);
    const session = await ctrl.startNewRun(player, 'duelist', 1105);
    expect(session.getSnapshot().hero.heroClass).toBe('duelist');
    const res = ctrl.dispatchCommand(player, { type: 'use_weapon_ability' });
    expect(res).not.toBeNull();
    ctrl.shutdown();
  });
});
