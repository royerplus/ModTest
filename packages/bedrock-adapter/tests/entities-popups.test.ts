import { describe, expect, it } from 'bun:test';
import {
  ENTITY_IDS,
  ENTITY_PROPERTY_IDS,
  FLOATING_TEXT_ICON_IDS,
  PARTICLE_IDS,
  SPATIAL_CONSTANTS,
  tileToWorldCenter,
  type HeapSnapshot,
  type MobSnapshot,
} from '@spd/shared';
import {
  DAMAGE_POPUP_TORSO_Y,
  EntitySyncManager,
  FloatingDamagePopups,
  MOB_DEATH_REMOVE_TICKS,
  MOB_HIT_FLASH_TICKS,
  MOB_STEP_INTERP_TICKS,
  MockPrimitiveShapesManager,
  TEXT_POPUP_LIFETIME_TICKS,
  createMockBedrockRuntime,
} from '../src/index.ts';

function makeRat(overrides: Partial<MobSnapshot> = {}): MobSnapshot {
  return {
    id: 'mob_rat_1',
    entityTypeId: ENTITY_IDS.RAT,
    nameKey: 'actors.mobs.rat.name',
    pos: { x: 4, y: 5 },
    hp: 8,
    maxHp: 8,
    anim: 'idle',
    flashState: 'none',
    aiState: 'wandering',
    inFov: true,
    hostile: true,
    buffs: [],
    ...overrides,
  };
}

describe('M3 F15 — EntitySyncManager & FloatingDamagePopups', () => {
  it('syncs mobs, smooth 4-tick hop movement, hit-flash auto-reset, death cleanup, and FOV masking', () => {
    const { runtime, system, player } = createMockBedrockRuntime();
    const sync = new EntitySyncManager(runtime);
    const origin = SPATIAL_CONSTANTS.ARENA_A_ORIGIN;

    const rat = makeRat({ flashState: 'hit', enraged: false });
    const ent = sync.spawnOrUpdateMob(origin, rat, [player]);
    expect(ent.typeId).toBe(ENTITY_IDS.RAT);
    expect(ent.location).toEqual(tileToWorldCenter(origin, 4, 5));
    expect(sync.getMobIdByEntityId(ent.id)).toBe('mob_rat_1');
    expect(ent.getProperty(ENTITY_PROPERTY_IDS.FLASH_STATE)).toBe('hit');
    expect(player.getPropertyOverrideForEntity(ent.id, ENTITY_PROPERTY_IDS.IN_FOV)).toBe(true);

    // Transient 'hit' flash auto-resets to 'none' after 4 ticks
    system.tickMany(MOB_HIT_FLASH_TICKS);
    expect(ent.getProperty(ENTITY_PROPERTY_IDS.FLASH_STATE)).toBe('none');

    // Out-of-FOV masking hides mob via per-player override (zero wall-hack spoilers!)
    sync.applyFovVisibility([], [player]);
    expect(ent.getProperty(ENTITY_PROPERTY_IDS.IN_FOV)).toBe(false);
    expect(player.getPropertyOverrideForEntity(ent.id, ENTITY_PROPERTY_IDS.IN_FOV)).toBe(false);

    sync.applyFovVisibility(['mob_rat_1'], [player]);
    expect(player.getPropertyOverrideForEntity(ent.id, ENTITY_PROPERTY_IDS.IN_FOV)).toBe(true);

    // Smooth 4-tick step interpolation with hop arc (`y > origin.y` mid-step, exact target at tick 4)
    sync.handleMobMoved(origin, 'mob_rat_1', { x: 4, y: 5 }, { x: 5, y: 5 }, 'run');
    expect(ent.getProperty(ENTITY_PROPERTY_IDS.ANIM_STATE)).toBe('run');

    sync.tick();
    sync.tick();
    expect(ent.location.y).toBeGreaterThan(origin.y);
    expect(ent.location.x).toBeGreaterThan(tileToWorldCenter(origin, 4, 5).x);
    expect(ent.location.x).toBeLessThan(tileToWorldCenter(origin, 5, 5).x);

    for (let i = 2; i < MOB_STEP_INTERP_TICKS; i++) {
      sync.tick();
    }
    expect(ent.location).toEqual(tileToWorldCenter(origin, 5, 5));
    expect(ent.getProperty(ENTITY_PROPERTY_IDS.ANIM_STATE)).toBe('idle');

    // Death animation + scheduled cleanup after MOB_DEATH_REMOVE_TICKS
    sync.handleMobDied('mob_rat_1');
    expect(ent.getProperty(ENTITY_PROPERTY_IDS.ANIM_STATE)).toBe('die');
    expect(ent.isValid).toBe(true);

    system.tickMany(MOB_DEATH_REMOVE_TICKS);
    expect(ent.isValid).toBe(false);
    expect(sync.getTrackedMobCount()).toBe(0);
    expect(sync.getMobIdByEntityId(ent.id)).toBeUndefined();
  });

  it('syncs floor item drops, chests, crystal chests, tombs, and removes empty heaps', () => {
    const { runtime, player } = createMockBedrockRuntime();
    const sync = new EntitySyncManager(runtime);
    const origin = SPATIAL_CONSTANTS.ARENA_A_ORIGIN;

    const itemHeap: HeapSnapshot = {
      pos: { x: 2, y: 3 },
      heapType: 'heap',
      topItemSpriteId: 'gold',
      count: 1,
    };
    const chestHeap: HeapSnapshot = {
      pos: { x: 3, y: 3 },
      heapType: 'crystal_chest',
      topItemSpriteId: 'ring',
      count: 1,
    };
    const tombHeap: HeapSnapshot = {
      pos: { x: 4, y: 3 },
      heapType: 'tomb',
      topItemSpriteId: null,
      count: 1,
    };

    sync.syncHeap(origin, itemHeap, true, [player]);
    sync.syncHeap(origin, chestHeap, false, [player]);
    sync.syncHeap(origin, tombHeap, true, [player]);

    const itemEnt = sync.getHeapEntity({ x: 2, y: 3 })!;
    expect(itemEnt.typeId).toBe(ENTITY_IDS.ITEM_DROP);
    // Upstream ItemSpriteSheet.GOLD = xy(3, 2) -> (u=2, v=1)
    expect(itemEnt.getProperty(ENTITY_PROPERTY_IDS.ICON_U)).toBe(2);
    expect(itemEnt.getProperty(ENTITY_PROPERTY_IDS.ICON_V)).toBe(1);
    expect(sync.getHeapPosByEntityId(itemEnt.id)).toEqual({ x: 2, y: 3 });

    const chestEnt = sync.getHeapEntity({ x: 3, y: 3 })!;
    expect(chestEnt.typeId).toBe(ENTITY_IDS.CRYSTAL_CHEST);
    expect(player.getPropertyOverrideForEntity(chestEnt.id, ENTITY_PROPERTY_IDS.IN_FOV)).toBe(false);

    const tombEnt = sync.getHeapEntity({ x: 4, y: 3 })!;
    expect(tombEnt.typeId).toBe(ENTITY_IDS.TOMB);

    // Emptying the item heap despawns its entity cleanly
    sync.syncHeap(origin, { pos: { x: 2, y: 3 }, heapType: 'heap', topItemSpriteId: null, count: 0 }, true, [player]);
    expect(sync.getHeapEntity({ x: 2, y: 3 })).toBeUndefined();
    expect(sync.getTrackedHeapCount()).toBe(2);
  });

  it('spawns GPU damage digit + icon particles with exact Molang variables matching damage_digits atlas', () => {
    const { runtime, dimension } = createMockBedrockRuntime();
    const popups = new FloatingDamagePopups(runtime);
    const origin = SPATIAL_CONSTANTS.ARENA_A_ORIGIN;

    const mode = popups.spawnFloatingText(origin, {
      pos: { x: 3, y: 4 },
      text: '-14',
      color: 'negative',
      iconId: FLOATING_TEXT_ICON_IDS.PHYS_DMG,
      viewerPos: tileToWorldCenter(origin, 3, 6),
    });

    expect(mode).toBe('particle');
    // 3 digits ('-', '1', '4') + 1 icon particle = 4 particles
    expect(dimension.particles.length).toBe(4);
    expect(dimension.particles[0]!.effectName).toBe(PARTICLE_IDS.DAMAGE_DIGIT);
    // DIGIT_ORDER = "0123456789-+!?M " -> '-' is index 10, '1' is 1, '4' is 4
    expect(dimension.particles[0]!.floats['variable.digit']).toBe(10);
    expect(dimension.particles[1]!.floats['variable.digit']).toBe(1);
    expect(dimension.particles[2]!.floats['variable.digit']).toBe(4);
    expect(dimension.particles[0]!.floats['variable.color_r']).toBe(1.0);
    expect(dimension.particles[0]!.location.y).toBeCloseTo(origin.y + DAMAGE_POPUP_TORSO_Y, 4);

    // Icon particle uses exact 18×8 atlas mapping
    const iconPart = dimension.particles[3]!;
    expect(iconPart.effectName).toBe(PARTICLE_IDS.DAMAGE_ICON);
    expect(iconPart.floats['variable.icon_id']).toBe(FLOATING_TEXT_ICON_IDS.PHYS_DMG);
    expect(iconPart.floats['variable.icon_u']).toBe(0);
    expect(iconPart.floats['variable.icon_v']).toBe(0);

    // Elemental / combat FX particles
    popups.spawnEffectParticle(origin, { x: 3, y: 4 }, PARTICLE_IDS.GOO_WARN);
    expect(dimension.particles[4]!.effectName).toBe(PARTICLE_IDS.GOO_WARN);
  });

  it('spawns TextPrimitive billboard popups with depthTest=true, rises over 16 ticks, and respects maxShapes', () => {
    const { runtime, world, player } = createMockBedrockRuntime();
    const popups = new FloatingDamagePopups(runtime);
    const origin = SPATIAL_CONSTANTS.ARENA_A_ORIGIN;

    const mode = popups.spawnFloatingText(origin, {
      pos: { x: 2, y: 2 },
      text: '¡SORPRESA!',
      color: 'warning',
      players: [player],
    });
    expect(mode).toBe('text_primitive');
    expect(popups.getActiveTextPopupCount()).toBe(1);

    const shapes = world.primitiveShapesManager.getShapes();
    expect(shapes.length).toBe(1);
    const prim = shapes[0]!;
    expect(prim.useRotation).toBe(false);
    expect(prim.depthTest).toBe(true);
    expect(prim.backgroundColorOverride?.alpha).toBe(0);

    const startY = prim.location.y;
    popups.tick();
    expect(prim.location.y).toBeGreaterThan(startY);

    // Advance through remaining lifetime ticks -> cleanly auto-removed!
    for (let i = 1; i < TEXT_POPUP_LIFETIME_TICKS; i++) {
      popups.tick();
    }
    expect(popups.getActiveTextPopupCount()).toBe(0);
    expect(world.primitiveShapesManager.getShapes().length).toBe(0);

    // Stress-test maxShapes guard with a tight manager cap (never throws PrimitiveShapeError!)
    const tightMgr = new MockPrimitiveShapesManager(5);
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
    const tightPopups = new FloatingDamagePopups(tightRuntime);
    for (let i = 0; i < 20; i++) {
      tightPopups.spawnFloatingText(origin, {
        pos: { x: 1, y: 1 },
        text: `ESQUIVADO ${i}`,
        color: 'default',
      });
    }
    expect(tightMgr.getShapes().length).toBeLessThanOrEqual(5);
    tightPopups.clearAll();
    expect(tightMgr.getShapes().length).toBe(0);
  });

  it('never spawns blinding billboard particles on hero own tile (distXZ < 0.9m) and lowers foot splashes', () => {
    const { runtime, dimension, world, player } = createMockBedrockRuntime();
    const popups = new FloatingDamagePopups(runtime);
    const origin = SPATIAL_CONSTANTS.ARENA_A_ORIGIN;
    const heroPos = { x: 4, y: 4 };
    const heroCenter = tileToWorldCenter(origin, heroPos.x, heroPos.y);

    // Damage popup directly on hero tile -> MUST NOT spawn giant camera-blinding digit/icon particles!
    const mode = popups.spawnFloatingText(origin, {
      pos: heroPos,
      text: '-4',
      color: 'negative',
      iconId: FLOATING_TEXT_ICON_IDS.PHYS_DMG,
      viewerPos: heroCenter,
      players: [player],
    });
    expect(mode).toBe('text_primitive');
    expect(dimension.particles.length).toBe(0);
    expect(world.primitiveShapesManager.getShapes().length).toBe(1);
    const prim = world.primitiveShapesManager.getShapes()[0]!;
    // Shifted cleanly in front of the viewer (>= 1.4m away from eye!)
    expect(Math.hypot(prim.location.x - heroCenter.x, prim.location.z - heroCenter.z)).toBeGreaterThan(1.4);

    // BLOOD_BURST on hero tile is suppressed; WATER_SPLASH spawns at low foot level (`y + 0.12`)
    popups.spawnEffectParticle(origin, heroPos, PARTICLE_IDS.BLOOD_BURST, undefined, heroCenter);
    expect(dimension.particles.length).toBe(0);
    popups.spawnEffectParticle(origin, heroPos, PARTICLE_IDS.WATER_SPLASH, undefined, heroCenter);
    expect(dimension.particles.length).toBe(1);
    expect(dimension.particles[0]!.location.y).toBeCloseTo(origin.y + 0.12, 3);
  });
});
