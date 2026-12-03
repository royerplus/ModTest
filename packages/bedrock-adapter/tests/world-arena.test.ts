import { describe, expect, it } from 'bun:test';
import {
  BLOCK_IDS,
  BLOCK_STATE_IDS,
  ENTITY_IDS,
  ENTITY_PROPERTY_IDS,
  SPATIAL_CONSTANTS,
  TERRAIN_IDS,
  type TileSnapshot,
} from '@spd/shared';
import { SpdGameSession } from '@spd/spd-core';
import {
  ARENA_TICKING_AREA_IDS,
  ArenaManager,
  BEDROCK_MAX_FILL_BLOCKS,
  BlockMapper,
  DEFAULT_LOBBY_BOUNDS,
  DOOR_EVENTS,
  DoorSync,
  INPUT_PERMISSION_CATEGORY,
  LOBBY_TICKING_AREA_ID,
  createMockBedrockRuntime,
  fillBlocksChunked,
  getArenaOrigin,
} from '../src/index.ts';

describe('M3 F14 — ArenaManager, BlockMapper & DoorSync', () => {
  it('builds a pitch-black 6-sided void lobby and locks player facing North', async () => {
    const { runtime, dimension, world, player } = createMockBedrockRuntime();
    const arena = new ArenaManager(runtime);

    await arena.buildVoidLobby();
    expect(arena.isLobbyBuilt()).toBe(true);
    expect(world.tickingAreaManager.hasTickingArea(LOBBY_TICKING_AREA_ID)).toBe(true);

    // Outer walls, floor, and ceiling must be 100% `spd:void_black` (zero stone/sky!)
    const b = DEFAULT_LOBBY_BOUNDS;
    expect(dimension.getBlockTypeAt(0, b.minY, 0)).toBe(BLOCK_IDS.VOID_BLACK);
    expect(dimension.getBlockTypeAt(0, b.maxY, 0)).toBe(BLOCK_IDS.VOID_BLACK);
    expect(dimension.getBlockTypeAt(b.minX, 101, 0)).toBe(BLOCK_IDS.VOID_BLACK);
    expect(dimension.getBlockTypeAt(b.maxX, 101, 0)).toBe(BLOCK_IDS.VOID_BLACK);
    expect(dimension.getBlockTypeAt(0, 101, b.minZ)).toBe(BLOCK_IDS.VOID_BLACK);
    expect(dimension.getBlockTypeAt(0, 101, b.maxZ)).toBe(BLOCK_IDS.VOID_BLACK);

    // Interior where player stands and title panel floats must be air
    expect(dimension.getBlockTypeAt(0, 100, 0)).toBe('minecraft:air');
    expect(dimension.getBlockTypeAt(0, 101, -3)).toBe('minecraft:air');

    arena.lockPlayerInLobby(player);
    expect(player.location).toEqual(SPATIAL_CONSTANTS.LOBBY_PLAYER_POS);
    expect(player.getRotation()).toEqual({ x: 0, y: SPATIAL_CONSTANTS.LOBBY_PLAYER_YAW_DEG });
    expect(player.inputPermissions.isPermissionCategoryEnabled(INPUT_PERMISSION_CATEGORY.Movement)).toBe(false);
    expect(player.inputPermissions.isPermissionCategoryEnabled(INPUT_PERMISSION_CATEGORY.Camera)).toBe(true);
  });

  it('chunks large fillBlocks volumes strictly below Bedrock 32,768 block limit', () => {
    const { runtime, dimension } = createMockBedrockRuntime();
    // 104 × 104 × 15 = 162,240 blocks (> 5× Bedrock limit)
    const calls = fillBlocksChunked(
      runtime,
      dimension,
      { x: 256, y: 90, z: 256 },
      { x: 359, y: 104, z: 359 },
      BLOCK_IDS.CEILING_VOID,
    );
    expect(calls).toBeGreaterThan(5);
    for (const call of dimension.fillCalls) {
      expect(call.blockCount).toBeLessThanOrEqual(BEDROCK_MAX_FILL_BLOCKS);
    }
  });

  it('handles double-buffered Ping-Pong A/B arena swaps even at max 52×52 Feeling.LARGE', async () => {
    const { runtime, dimension, world } = createMockBedrockRuntime();
    const arena = new ArenaManager(runtime);

    await arena.buildVoidLobby();
    const metaA = await arena.prepareArena('A', 52, 52);
    expect(metaA.origin).toEqual(getArenaOrigin('A'));
    expect(metaA.chunkCount).toBe(49);
    expect(world.tickingAreaManager.hasTickingArea(ARENA_TICKING_AREA_IDS.A)).toBe(true);

    // Spawn a mock mob inside Arena A so we verify cleanup on swap
    const mobA = dimension.spawnEntity(ENTITY_IDS.RAT, { x: 260, y: 100, z: 260 });
    expect(mobA.isValid).toBe(true);

    // Ceiling at Y=104, void cap at Y=85, dark floor at Y=99, air at Y=100..103
    expect(dimension.getBlockTypeAt(256, SPATIAL_CONSTANTS.CEILING_Y, 256)).toBe(BLOCK_IDS.CEILING_VOID);
    expect(dimension.getBlockTypeAt(256, SPATIAL_CONSTANTS.CHASM_FLOOR_Y, 256)).toBe(BLOCK_IDS.VOID_BLACK);
    expect(dimension.getBlockTypeAt(256, SPATIAL_CONSTANTS.FLOOR_BLOCK_Y, 256)).toBe(BLOCK_IDS.SEWER_FLOOR);
    expect(dimension.getBlockTypeAt(256, SPATIAL_CONSTANTS.FLOOR_WALK_Y, 256)).toBe('minecraft:air');

    // Prepare inactive Arena B ALSO at max 52×52 (49 + 49 = 98 <= 100 chunks after auto-releasing lobby!)
    const metaB = await arena.prepareInactiveArena(52, 52);
    expect(metaB.slot).toBe('B');
    expect(metaB.chunkCount).toBe(49);
    expect(world.tickingAreaManager.chunkCount).toBeLessThanOrEqual(100);
    expect(world.tickingAreaManager.hasTickingArea(ARENA_TICKING_AREA_IDS.B)).toBe(true);

    // Commit swap: Arena B becomes active, Arena A entities & ticking area are released!
    const nextSlot = arena.commitArenaSwap();
    expect(nextSlot).toBe('B');
    expect(arena.getActiveSlot()).toBe('B');
    expect(arena.getActiveOrigin()).toEqual(SPATIAL_CONSTANTS.ARENA_B_ORIGIN);
    expect(mobA.isValid).toBe(false);
    expect(world.tickingAreaManager.hasTickingArea(ARENA_TICKING_AREA_IDS.A)).toBe(false);
    expect(world.tickingAreaManager.hasTickingArea(ARENA_TICKING_AREA_IDS.B)).toBe(true);
  });

  it('maps SPD terrains accurately into 2×2×4 custom blocks and skips unchanged diffs', () => {
    const { runtime, dimension } = createMockBedrockRuntime();
    const mapper = new BlockMapper(runtime);
    const origin = SPATIAL_CONSTANTS.ARENA_A_ORIGIN;

    const tiles: TileSnapshot[] = [
      { pos: { x: 0, y: 0 }, terrain: TERRAIN_IDS.WALL, vis: 1 },
      { pos: { x: 1, y: 0 }, terrain: TERRAIN_IDS.SECRET_DOOR, vis: 2 },
      { pos: { x: 2, y: 0 }, terrain: TERRAIN_IDS.WATER, vis: 2 },
      { pos: { x: 3, y: 0 }, terrain: TERRAIN_IDS.HIGH_GRASS, vis: 2 },
      { pos: { x: 4, y: 0 }, terrain: TERRAIN_IDS.FURROWED_GRASS, vis: 2 },
      { pos: { x: 0, y: 1 }, terrain: TERRAIN_IDS.EXIT, vis: 2 },
      { pos: { x: 1, y: 1 }, terrain: TERRAIN_IDS.LOCKED_EXIT, vis: 2 },
      { pos: { x: 2, y: 1 }, terrain: TERRAIN_IDS.ENTRANCE, vis: 2 },
      { pos: { x: 3, y: 1 }, terrain: TERRAIN_IDS.TRAP, vis: 2 },
      { pos: { x: 4, y: 1 }, terrain: TERRAIN_IDS.SECRET_TRAP, vis: 2 },
      { pos: { x: 0, y: 2 }, terrain: TERRAIN_IDS.EMPTY, vis: 2 },
      { pos: { x: 1, y: 2 }, terrain: TERRAIN_IDS.CHASM, vis: 2 },
      { pos: { x: 2, y: 2 }, terrain: TERRAIN_IDS.DOOR, vis: 2 },
      { pos: { x: 3, y: 2 }, terrain: TERRAIN_IDS.ALCHEMY, vis: 2 },
      { pos: { x: 4, y: 2 }, terrain: TERRAIN_IDS.WELL, vis: 2 },
    ];

    mapper.renderFullLevel(origin, 5, 3, tiles);

    // SECRET_DOOR must disguise cleanly as SEWER_WALL (zero spoilers!)
    expect(dimension.getBlockTypeAt(origin.x + 2, 100, origin.z)).toBe(BLOCK_IDS.SEWER_WALL);
    expect(dimension.getBlockPermutationAt(origin.x + 2, 100, origin.z).getState(BLOCK_STATE_IDS.VIS)).toBe(2);

    // WATER at (2, 0) -> x = origin.x + 4, y = 99
    expect(dimension.getBlockTypeAt(origin.x + 4, 99, origin.z)).toBe(BLOCK_IDS.SEWER_WATER);

    // HIGH_GRASS vs FURROWED_GRASS (`spd:furrowed` 0 vs 1)
    expect(dimension.getBlockTypeAt(origin.x + 6, 100, origin.z)).toBe(BLOCK_IDS.SEWER_HIGH_GRASS);
    expect(dimension.getBlockPermutationAt(origin.x + 6, 100, origin.z).getState(BLOCK_STATE_IDS.FURROWED)).toBe(0);
    expect(dimension.getBlockPermutationAt(origin.x + 8, 100, origin.z).getState(BLOCK_STATE_IDS.FURROWED)).toBe(1);

    // EXIT & LOCKED_EXIT 2×2 stairs_down variants + locked state
    const exitPermBackLeft = dimension.getBlockPermutationAt(origin.x, 99, origin.z + 2);
    const exitPermFrontLeft = dimension.getBlockPermutationAt(origin.x, 99, origin.z + 3);
    expect(exitPermBackLeft.type.id).toBe(BLOCK_IDS.STAIRS_DOWN);
    expect(exitPermBackLeft.getState(BLOCK_STATE_IDS.LOCKED)).toBe(0);
    expect([1, 2, 3]).toContain(exitPermBackLeft.getState(BLOCK_STATE_IDS.VARIANT) as number);
    expect([1, 2, 3]).toContain(exitPermFrontLeft.getState(BLOCK_STATE_IDS.VARIANT) as number);

    const lockedExitPerm = dimension.getBlockPermutationAt(origin.x + 2, 99, origin.z + 2);
    expect(lockedExitPerm.type.id).toBe(BLOCK_IDS.STAIRS_DOWN);
    expect(lockedExitPerm.getState(BLOCK_STATE_IDS.LOCKED)).toBe(1);

    // ENTRANCE -> stairs_up at Y=100
    expect(dimension.getBlockTypeAt(origin.x + 4, 100, origin.z + 2)).toBe(BLOCK_IDS.STAIRS_UP);

    // TRAP (active=1) vs SECRET_TRAP (disguised as SEWER_FLOOR!)
    expect(dimension.getBlockTypeAt(origin.x + 6, 99, origin.z + 2)).toBe(BLOCK_IDS.SEWER_TRAP);
    expect(dimension.getBlockPermutationAt(origin.x + 6, 99, origin.z + 2).getState(BLOCK_STATE_IDS.ACTIVE)).toBe(1);
    expect(dimension.getBlockTypeAt(origin.x + 8, 99, origin.z + 2)).toBe(BLOCK_IDS.SEWER_FLOOR);

    // CHASM at (1, 2) -> open air at Y=99, void_black cap at Y=85; adjacent (0, 2) EMPTY -> chasm lip!
    expect(dimension.getBlockTypeAt(origin.x + 2, 99, origin.z + 4)).toBe('minecraft:air');
    expect(dimension.getBlockTypeAt(origin.x + 2, 85, origin.z + 4)).toBe(BLOCK_IDS.VOID_BLACK);
    expect(dimension.getBlockTypeAt(origin.x, 99, origin.z + 4)).toBe(BLOCK_IDS.SEWER_CHASM_LIP);

    // DOOR at (2, 2) -> door_frame lintel at Y=102, passable air at Y=100..101
    expect(dimension.getBlockTypeAt(origin.x + 4, 100, origin.z + 4)).toBe('minecraft:air');
    expect(dimension.getBlockTypeAt(origin.x + 4, 102, origin.z + 4)).toBe(BLOCK_IDS.DOOR_FRAME);

    // Differential cache: unchanged tile emits 0 block writes; changed vis emits writes
    mapper.resetBlockWriteCount();
    const skipped = mapper.applyTileUpdate(origin, { x: 2, y: 0 }, TERRAIN_IDS.WATER, 2);
    expect(skipped).toBe(false);
    expect(mapper.getBlockWriteCount()).toBe(0);

    const updated = mapper.applyTileUpdate(origin, { x: 2, y: 0 }, TERRAIN_IDS.WATER, 1);
    expect(updated).toBe(true);
    expect(mapper.getBlockWriteCount()).toBeGreaterThan(0);
    expect(dimension.getBlockPermutationAt(origin.x + 4, 99, origin.z).getState(BLOCK_STATE_IDS.VIS)).toBe(1);
  });

  it('renders a real SpdGameSession Depth 1 floor via renderLevelBudgeted', async () => {
    const { runtime, system } = createMockBedrockRuntime();
    const session = new SpdGameSession({ heroClass: 'warrior', seed: 4242, locale: 'es' });
    const snap = session.getSnapshot();

    const arena = new ArenaManager(runtime);
    await arena.prepareArena('A', snap.width, snap.height);

    const mapper = new BlockMapper(runtime);
    const renderPromise = mapper.renderLevelBudgeted(
      arena.getActiveOrigin(),
      snap.width,
      snap.height,
      snap.tiles,
      128,
    );
    await system.tickManyAsync(40);
    const rendered = await renderPromise;
    expect(rendered).toBe(snap.tiles.length);
  });

  it('syncs hinged 3D spd:door_entity open/close events, locked variants, and FOV overrides', () => {
    const { runtime, dimension, player } = createMockBedrockRuntime();
    const doorSync = new DoorSync(runtime);
    const origin = SPATIAL_CONSTANTS.ARENA_A_ORIGIN;

    const tiles: TileSnapshot[] = [
      { pos: { x: 1, y: 0 }, terrain: TERRAIN_IDS.WALL, vis: 2 },
      { pos: { x: 0, y: 1 }, terrain: TERRAIN_IDS.EMPTY, vis: 2 },
      { pos: { x: 1, y: 1 }, terrain: TERRAIN_IDS.DOOR, vis: 2 },
      { pos: { x: 2, y: 1 }, terrain: TERRAIN_IDS.EMPTY, vis: 2 },
      { pos: { x: 1, y: 2 }, terrain: TERRAIN_IDS.WALL, vis: 2 },
      { pos: { x: 3, y: 1 }, terrain: TERRAIN_IDS.CRYSTAL_DOOR, vis: 0 },
    ];

    const count = doorSync.syncFullLevel(origin, 5, 3, tiles, [player]);
    expect(count).toBe(2);

    const doorEnt = doorSync.getDoorEntity({ x: 1, y: 1 })!;
    expect(doorEnt.typeId).toBe(ENTITY_IDS.DOOR_ENTITY);
    // North & South walls flank (1,1) -> corridor runs East-West -> yaw 90°
    expect(doorEnt.getRotation().y).toBe(90);
    expect(doorEnt.getProperty(ENTITY_PROPERTY_IDS.DOOR_OPEN)).toBe(false);

    // Open door -> triggers `spd:open_door` pass-through event + sets `spd:door_open = true`
    doorSync.setDoorOpen({ x: 1, y: 1 }, true);
    expect(doorEnt.getProperty(ENTITY_PROPERTY_IDS.DOOR_OPEN)).toBe(true);
    const mockDoor = dimension.getEntityById(doorEnt.id)!;
    expect(mockDoor.triggeredEvents).toContain(DOOR_EVENTS.OPEN);

    // Crystal door starts hidden (`vis === 0`) via per-player override, then revealed on FOV diff
    const crystalEnt = doorSync.getDoorEntity({ x: 3, y: 1 })!;
    expect(crystalEnt.getProperty(ENTITY_PROPERTY_IDS.VARIANT)).toBe(2);
    expect(crystalEnt.getProperty(ENTITY_PROPERTY_IDS.DOOR_LOCKED)).toBe(true);
    expect(player.getPropertyOverrideForEntity(crystalEnt.id, ENTITY_PROPERTY_IDS.IN_FOV)).toBe(false);

    doorSync.updateDoorVisibility([{ pos: { x: 3, y: 1 }, terrain: TERRAIN_IDS.CRYSTAL_DOOR, vis: 2 }], [player]);
    expect(player.getPropertyOverrideForEntity(crystalEnt.id, ENTITY_PROPERTY_IDS.IN_FOV)).toBe(true);

    // Burning door to EMBERS removes the door entity cleanly
    doorSync.syncTile(origin, { x: 1, y: 1 }, TERRAIN_IDS.EMBERS, true, undefined, [player]);
    expect(doorSync.getDoorEntity({ x: 1, y: 1 })).toBeUndefined();
    expect(doorSync.getDoorCount()).toBe(1);
  });

  it('purges persisted ghost spd:* mobs, gold, doors and UI entities on prepareArena and buildVoidLobby', async () => {
    const { runtime, dimension } = createMockBedrockRuntime();
    const arena = new ArenaManager(runtime);
    const originA = SPATIAL_CONSTANTS.ARENA_A_ORIGIN;

    // Simulate leftover persisted entities saved in world chunks from an earlier session/run
    dimension.spawnEntity(ENTITY_IDS.RAT, { x: originA.x + 6, y: 100, z: originA.z + 6 });
    dimension.spawnEntity(ENTITY_IDS.ITEM_DROP, { x: originA.x + 8, y: 100, z: originA.z + 10 });
    dimension.spawnEntity(ENTITY_IDS.DOOR_ENTITY, { x: originA.x + 12, y: 100, z: originA.z + 12 });
    dimension.spawnEntity(ENTITY_IDS.TARGET_RETICLE, { x: originA.x + 6, y: 100, z: originA.z + 6 });
    dimension.spawnEntity(ENTITY_IDS.UI_BUTTON, { x: 0.5, y: 101, z: -2.8 });

    await arena.prepareArena('A', 20, 20);
    const leftoversInArena = dimension
      .getEntities({ location: { x: originA.x, y: 80, z: originA.z }, volume: { x: 110, y: 30, z: 110 } })
      .filter((e) => e.typeId.startsWith('spd:'));
    expect(leftoversInArena.length).toBe(0);

    await arena.buildVoidLobby();
    const leftoversInLobby = dimension
      .getEntities({ location: { x: -12, y: 94, z: -12 }, volume: { x: 24, y: 16, z: 24 } })
      .filter((e) => e.typeId.startsWith('spd:'));
    expect(leftoversInLobby.length).toBe(0);
  });
});
