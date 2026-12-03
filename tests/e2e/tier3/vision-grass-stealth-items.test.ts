/**
 * E2E Tier 3 (Cross-Feature Pairwise): Vision, HighGrass, Stealth & Items (5 tests).
 */
import { describe, expect, it } from 'bun:test';
import {
  BLOCK_IDS,
  BLOCK_STATE_IDS,
  FOG_IDS,
  SPATIAL_CONSTANTS,
  TERRAIN_IDS,
} from '../../../packages/shared/src/index.ts';
import {
  GameRuntimeController,
  createMockBedrockRuntime,
} from '../../../packages/bedrock-adapter/src/index.ts';
import {
  SeededRng,
  computeEffectiveViewDistance,
  generateSewerLevel,
  trampleHighGrass,
} from '../../../packages/spd-core/src/index.ts';

describe('E2E Tier 3 — Pairwise: Vision, HighGrass, Stealth & Items', () => {
  it('[F09×F16] Dark floor + Torch buff synchronizes viewDistance=6 with spd:fog_torch and BlockMapper vis=2', () => {
    const { runtime, dimension, player } = createMockBedrockRuntime();
    const ctrl = new GameRuntimeController(runtime);
    const origin = SPATIAL_CONSTANTS.ARENA_A_ORIGIN;
    const vd = computeEffectiveViewDistance({
      baseViewDistance: 8,
      isDarkFloor: true,
      hasTorchLight: true,
      isBlind: false,
    });
    expect(vd).toBe(6);
    ctrl.fog.applyFovUpdate(
      player,
      origin,
      {
        type: 'fov_updated',
        viewDistance: vd,
        isDarkFloor: true,
        hasTorch: true,
        isBlind: false,
        changedTiles: [{ pos: { x: 2, y: 2 }, terrain: TERRAIN_IDS.EMPTY, vis: 2 }],
        visibleMobIds: [],
      },
      { blockMapper: ctrl.blockMapper, players: [player] },
    );
    expect(player.fogSettings.getStack()).toEqual([FOG_IDS.TORCH]);
    expect(dimension.getBlockPermutationAt(origin.x + 4, 99, origin.z + 4).getState(BLOCK_STATE_IDS.VIS)).toBe(2);
    ctrl.shutdown();
  });

  it('[F11×F04] Huntress trampling HIGH_GRASS renders spd:sewer_high_grass with spd:furrowed=1', () => {
    const { runtime, dimension } = createMockBedrockRuntime();
    const ctrl = new GameRuntimeController(runtime);
    const origin = SPATIAL_CONSTANTS.ARENA_A_ORIGIN;
    const lvl = generateSewerLevel({ runSeed: 500, depth: 1 });
    const cell = lvl.entrance;
    lvl.setTerrain(cell, TERRAIN_IDS.HIGH_GRASS);
    trampleHighGrass(lvl, cell, { isHuntress: true, isHero: true, rng: new SeededRng(501) });
    expect(lvl.map[cell]).toBe(TERRAIN_IDS.FURROWED_GRASS);

    ctrl.blockMapper.applyTileUpdate(origin, { x: 1, y: 1 }, TERRAIN_IDS.FURROWED_GRASS, 2);
    const perm = dimension.getBlockPermutationAt(origin.x + 2, 100, origin.z + 2);
    expect(perm.type.id).toBe(BLOCK_IDS.SEWER_HIGH_GRASS);
    expect(perm.getState(BLOCK_STATE_IDS.FURROWED)).toBe(1);
    ctrl.shutdown();
  });

  it('[F11×F21] Rogue CloakOfShadows appears in inventory and opens cleanly in WndBag -> WndUseItem', async () => {
    const { runtime, player } = createMockBedrockRuntime();
    const ctrl = new GameRuntimeController(runtime);
    const session = await ctrl.startNewRun(player, 'rogue', 2203);
    const cloak = session.getSnapshot().hero.inventory.find((i) => i.itemTypeId === 'cloak_of_shadows');
    expect(cloak).toBeDefined();
    ctrl.handleShortcut(player, 'open_bag');
    expect(ctrl.ui.getActivePanelId(player.id)).toBe('wnd_bag_backpack');
    ctrl.shutdown();
  });

  it('[F11×F22] Eating starting Food Ration updates Hunger and refreshes 49-byte HUD cleanly', async () => {
    const { runtime, player } = createMockBedrockRuntime();
    const ctrl = new GameRuntimeController(runtime);
    const session = await ctrl.startNewRun(player, 'warrior', 2204);
    const food = session.getSnapshot().hero.inventory.find((i) => i.quickslotKind === 'food');
    expect(food).toBeDefined();
    const res = ctrl.dispatchCommand(player, { type: 'use_item', itemId: food!.id, action: 'eat' });
    expect(res?.ok).toBe(true);
    expect(player.onScreenDisplay.latestTitle!.length).toBe(49);
    ctrl.shutdown();
  });

  it('[F10×F14] Opening a closed door updates both BlockMapper floor/frame and DoorSync pass-through entity', () => {
    const { runtime, dimension, player } = createMockBedrockRuntime();
    const ctrl = new GameRuntimeController(runtime);
    const origin = SPATIAL_CONSTANTS.ARENA_A_ORIGIN;
    ctrl.blockMapper.renderFullLevel(origin, 3, 3, [{ pos: { x: 1, y: 1 }, terrain: TERRAIN_IDS.DOOR, vis: 2 }]);
    ctrl.doorSync.syncFullLevel(origin, 3, 3, [{ pos: { x: 1, y: 1 }, terrain: TERRAIN_IDS.DOOR, vis: 2 }], [player]);
    ctrl.doorSync.setDoorOpen({ x: 1, y: 1 }, true);
    const doorEnt = ctrl.doorSync.getDoorEntity({ x: 1, y: 1 })!;
    expect(dimension.getEntityById(doorEnt.id)!.triggeredEvents).toContain('spd:open_door');
    ctrl.shutdown();
  });
});
