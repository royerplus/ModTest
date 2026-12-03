/**
 * F14 — `ArenaManager`: Pitch-Black Void Lobby + Double-Buffered Ping-Pong Arenas.
 *
 * Spatial guarantees (`SPATIAL_CONSTANTS`, 2×2×4 blocks per SPD tile):
 *  - Pitch-black Void Lobby centered at `(0, 100, 0)` enclosed on all 6 sides with
 *    `spd:void_black` so ZERO stone walls or sky are ever visible on the Title/Hero Select screen.
 *  - Player locked at `(0.5, 100.0, 0.5)` facing North (`yaw = 180°`, `pitch = 0°`).
 *  - Ping-Pong Arenas:
 *      - `Arena A`: origin `(256, 100, 256)` (16-chunk aligned)
 *      - `Arena B`: origin `(512, 100, 256)` (16-chunk aligned)
 *  - Manages `tickingAreaManager` lifecycle respecting Bedrock's `100`-chunk world cap
 *    (`<= 49` chunks for a max `52×52` `Feeling.LARGE` floor, releasing `spd_lobby`
 *    when in dungeon and releasing the retired arena immediately after swap).
 *  - Every bulk `fillBlocks` call is recursively split to stay strictly `<= 32,000`
 *    blocks (below Bedrock's `32,768`-block hard limit).
 */

import {
  BLOCK_IDS,
  BLOCK_STATE_IDS,
  SPATIAL_CONSTANTS,
  type Vec3,
} from '@spd/shared';
import {
  INPUT_PERMISSION_CATEGORY,
  type BedrockBlockPermutationLike,
  type BedrockDimensionLike,
  type BedrockEntityLike,
  type BedrockPlayerLike,
  type BedrockRuntime,
} from '../runtime/bedrock-types.ts';

export type ArenaSlot = 'A' | 'B';

export const LOBBY_TICKING_AREA_ID = 'spd_lobby';
export const ARENA_TICKING_AREA_IDS: Readonly<Record<ArenaSlot, string>> = {
  A: 'spd_arena_a',
  B: 'spd_arena_b',
};

/** Safe ceiling strictly below Bedrock's `32,768` per-`fillBlocks` hard cap. */
export const MAX_SAFE_FILL_VOLUME = 32_000;

export interface LobbyBounds {
  readonly minX: number;
  readonly maxX: number;
  readonly minY: number;
  readonly maxY: number;
  readonly minZ: number;
  readonly maxZ: number;
}

/**
 * Enclosed pitch-black void room around `LOBBY_ORIGIN (0, 100, 0)`:
 * - Player stands at `(0.5, 100.0, 0.5)` facing North (`-Z`).
 * - Title mural floats at `Z = -3.0`; walls sit cleanly behind at `Z = -7`..`+5`
 *   and `X = -6`..`+6`, floor at `Y = 99`, ceiling at `Y = 105`.
 */
export const DEFAULT_LOBBY_BOUNDS: LobbyBounds = {
  minX: -7,
  maxX: 7,
  minY: 96,
  maxY: 105,
  minZ: -7,
  maxZ: 5,
};

export interface ArenaMetadata {
  readonly slot: ArenaSlot;
  readonly origin: Vec3;
  readonly width: number;
  readonly height: number;
  readonly chunkCount: number;
}

export function getArenaOrigin(slot: ArenaSlot): Vec3 {
  const src = slot === 'A' ? SPATIAL_CONSTANTS.ARENA_A_ORIGIN : SPATIAL_CONSTANTS.ARENA_B_ORIGIN;
  return { x: src.x, y: src.y, z: src.z };
}

export function getOppositeArenaSlot(slot: ArenaSlot): ArenaSlot {
  return slot === 'A' ? 'B' : 'A';
}

export function computeAreaChunkCount(from: Vec3, to: Vec3): number {
  const minCx = Math.floor(Math.min(from.x, to.x) / 16);
  const maxCx = Math.floor(Math.max(from.x, to.x) / 16);
  const minCz = Math.floor(Math.min(from.z, to.z) / 16);
  const maxCz = Math.floor(Math.max(from.z, to.z) / 16);
  return (maxCx - minCx + 1) * (maxCz - minCz + 1);
}

/**
 * Splits a 3D integer bounding box into disjoint sub-volumes each containing at most
 * `maxVolume` blocks (default `32,000 < 32,768`), then fills each with `dimension.fillBlocks`.
 */
export function fillBlocksChunked(
  runtime: BedrockRuntime,
  dimension: BedrockDimensionLike,
  from: Vec3,
  to: Vec3,
  block: BedrockBlockPermutationLike | string,
  maxVolume = MAX_SAFE_FILL_VOLUME,
): number {
  const minX = Math.min(Math.floor(from.x), Math.floor(to.x));
  const maxX = Math.max(Math.floor(from.x), Math.floor(to.x));
  const minY = Math.min(Math.floor(from.y), Math.floor(to.y));
  const maxY = Math.max(Math.floor(from.y), Math.floor(to.y));
  const minZ = Math.min(Math.floor(from.z), Math.floor(to.z));
  const maxZ = Math.max(Math.floor(from.z), Math.floor(to.z));

  const stack: Array<{
    x0: number;
    x1: number;
    y0: number;
    y1: number;
    z0: number;
    z1: number;
  }> = [{ x0: minX, x1: maxX, y0: minY, y1: maxY, z0: minZ, z1: maxZ }];

  let calls = 0;
  while (stack.length > 0) {
    const box = stack.pop()!;
    const dx = box.x1 - box.x0 + 1;
    const dy = box.y1 - box.y0 + 1;
    const dz = box.z1 - box.z0 + 1;
    const vol = dx * dy * dz;

    if (vol <= maxVolume) {
      const volume = runtime.factories.createBlockVolume(
        { x: box.x0, y: box.y0, z: box.z0 },
        { x: box.x1, y: box.y1, z: box.z1 },
      );
      dimension.fillBlocks(volume, block, { ignoreChunkBoundErrors: true });
      calls += 1;
      continue;
    }

    // Split along the longest dimension for balanced chunking.
    if (dx >= dy && dx >= dz && dx > 1) {
      const mid = box.x0 + Math.floor((dx - 1) / 2);
      stack.push({ ...box, x0: mid + 1 });
      stack.push({ ...box, x1: mid });
    } else if (dz >= dx && dz >= dy && dz > 1) {
      const mid = box.z0 + Math.floor((dz - 1) / 2);
      stack.push({ ...box, z0: mid + 1 });
      stack.push({ ...box, z1: mid });
    } else if (dy > 1) {
      const mid = box.y0 + Math.floor((dy - 1) / 2);
      stack.push({ ...box, y0: mid + 1 });
      stack.push({ ...box, y1: mid });
    } else {
      // Degenerate 1×1×1 safety fallback
      const volume = runtime.factories.createBlockVolume(
        { x: box.x0, y: box.y0, z: box.z0 },
        { x: box.x1, y: box.y1, z: box.z1 },
      );
      dimension.fillBlocks(volume, block, { ignoreChunkBoundErrors: true });
      calls += 1;
    }
  }
  return calls;
}

export class ArenaManager {
  private readonly runtime: BedrockRuntime;
  private readonly dimensionId: string;
  private readonly lobbyBounds: LobbyBounds;

  private activeSlot: ArenaSlot = 'A';
  private lobbyBuilt = false;
  private readonly preparedArenas = new Map<ArenaSlot, ArenaMetadata>();

  constructor(
    runtime: BedrockRuntime,
    dimensionId = 'overworld',
    lobbyBounds: LobbyBounds = DEFAULT_LOBBY_BOUNDS,
  ) {
    this.runtime = runtime;
    this.dimensionId = dimensionId;
    this.lobbyBounds = lobbyBounds;
  }

  getDimension(): BedrockDimensionLike {
    return this.runtime.world.getDimension(this.dimensionId);
  }

  getActiveSlot(): ArenaSlot {
    return this.activeSlot;
  }

  getInactiveSlot(): ArenaSlot {
    return getOppositeArenaSlot(this.activeSlot);
  }

  getActiveOrigin(): Vec3 {
    return getArenaOrigin(this.activeSlot);
  }

  getInactiveOrigin(): Vec3 {
    return getArenaOrigin(this.getInactiveSlot());
  }

  getArenaMetadata(slot: ArenaSlot): ArenaMetadata | undefined {
    return this.preparedArenas.get(slot);
  }

  isLobbyBuilt(): boolean {
    return this.lobbyBuilt;
  }

  /**
   * Ensures the `spd_lobby` ticking area exists and constructs the pitch-black
   * `spd:void_black` 6-sided enclosure around `(0, 100, 0)` with air interior.
   */
  async buildVoidLobby(): Promise<void> {
    const dim = this.getDimension();
    const mgr = this.runtime.world.tickingAreaManager;
    const b = this.lobbyBounds;

    // If both arenas somehow occupy chunks near the 100-chunk cap, release inactive arena first.
    const lobbyChunks = computeAreaChunkCount(
      { x: b.minX, y: b.minY, z: b.minZ },
      { x: b.maxX, y: b.maxY, z: b.maxZ },
    );
    if (!mgr.hasTickingArea(LOBBY_TICKING_AREA_ID)) {
      if (mgr.chunkCount + lobbyChunks > mgr.maxChunkCount) {
        this.releaseArenaTickingArea(this.getInactiveSlot());
      }
      await mgr.createTickingArea(LOBBY_TICKING_AREA_ID, {
        dimension: dim,
        from: { x: b.minX, y: b.minY, z: b.minZ },
        to: { x: b.maxX, y: b.maxY, z: b.maxZ },
      });
    }

    // Purge any stale persisted `spd:*` UI entities from previous sessions/reloads in the Lobby box!
    this.purgeSpdEntitiesInBox(
      { x: b.minX - 6, y: b.minY - 2, z: b.minZ - 6 },
      { x: b.maxX + 6, y: b.maxY + 4, z: b.maxZ + 6 },
    );

    const voidPerm = this.runtime.factories.resolvePermutation(BLOCK_IDS.VOID_BLACK);
    // Solid outer shell in `spd:void_black`, then hollow interior to `minecraft:air`.
    fillBlocksChunked(
      this.runtime,
      dim,
      { x: b.minX, y: b.minY, z: b.minZ },
      { x: b.maxX, y: b.maxY, z: b.maxZ },
      voidPerm,
    );
    fillBlocksChunked(
      this.runtime,
      dim,
      { x: b.minX + 1, y: b.minY + 1, z: b.minZ + 1 },
      { x: b.maxX - 1, y: b.maxY - 1, z: b.maxZ - 1 },
      'minecraft:air',
    );
    // Solid void perch directly beneath the player's feet (`Y = 99`, `Z = 0..1`) so the
    // full-bleed Title Screen at `Z = -3.0` hangs in 100% unobstructed air from top to bottom!
    fillBlocksChunked(
      this.runtime,
      dim,
      { x: 0, y: SPATIAL_CONSTANTS.FLOOR_BLOCK_Y, z: 0 },
      { x: 1, y: SPATIAL_CONSTANTS.FLOOR_BLOCK_Y, z: 1 },
      voidPerm,
    );
    // Keep world locked to midnight so `spd:void_black` walls render pure `#000000` (zero sunset tint)
    try {
      dim.runCommand('time set midnight');
      dim.runCommand('gamerule doDaylightCycle false');
    } catch {
      // ignore in restricted/mock contexts
    }
    this.lobbyBuilt = true;
  }

  /**
   * Locks a player at `(0.5, 100.0, 0.5)` facing North (`yaw = 180°`, `pitch = 0°`)
   * with Movement/Jump/Sneak disabled and Camera aim enabled for pure left-click menus.
   */
  lockPlayerInLobby(player: BedrockPlayerLike): void {
    const dim = this.getDimension();
    player.teleport(
      { ...SPATIAL_CONSTANTS.LOBBY_PLAYER_POS },
      {
        dimension: dim,
        checkForBlocks: false,
        rotation: { x: 0, y: SPATIAL_CONSTANTS.LOBBY_PLAYER_YAW_DEG },
      },
    );
    player.inputPermissions.setPermissionCategory(INPUT_PERMISSION_CATEGORY.Movement, false);
    player.inputPermissions.setPermissionCategory(INPUT_PERMISSION_CATEGORY.Jump, false);
    player.inputPermissions.setPermissionCategory(INPUT_PERMISSION_CATEGORY.Sneak, false);
    player.inputPermissions.setPermissionCategory(INPUT_PERMISSION_CATEGORY.Camera, true);
  }

  /**
   * Releases the lobby ticking area once the player has entered the dungeon so both
   * Ping-Pong Arenas (even back-to-back max `52×52` `Feeling.LARGE` floors = `49 + 49 = 98`
   * chunks) always fit safely inside Bedrock's `100`-chunk ticking area limit!
   */
  releaseLobbyTickingArea(): void {
    const mgr = this.runtime.world.tickingAreaManager;
    if (mgr.hasTickingArea(LOBBY_TICKING_AREA_ID)) {
      mgr.removeTickingArea(LOBBY_TICKING_AREA_ID);
    }
  }

  releaseArenaTickingArea(slot: ArenaSlot): void {
    const mgr = this.runtime.world.tickingAreaManager;
    const id = ARENA_TICKING_AREA_IDS[slot];
    if (mgr.hasTickingArea(id)) {
      mgr.removeTickingArea(id);
    }
  }

  /**
   * Prepares a specific arena slot (`A` or `B`) for a floor of `(width, height)` SPD tiles:
   *  1. Validates chunk budget (`<= SPATIAL_CONSTANTS.MAX_TICKING_AREA_CHUNKS` = 64).
   *  2. Ensures the arena ticking area is loaded and ticking.
   *  3. Clears interior (`Y = 100..103`) and chasm shafts (`Y = 86..98`), places solid dark
   *     sub-floor (`Y = 99`), black abyss floor (`Y = 85`), and skylight-blocking ceiling (`Y = 104`).
   */
  async prepareArena(slot: ArenaSlot, width: number, height: number): Promise<ArenaMetadata> {
    const clampedW = Math.max(1, Math.min(52, Math.floor(width)));
    const clampedH = Math.max(1, Math.min(52, Math.floor(height)));
    const origin = getArenaOrigin(slot);
    const dim = this.getDimension();
    const mgr = this.runtime.world.tickingAreaManager;

    const maxX = origin.x + clampedW * SPATIAL_CONSTANTS.TILE_SIZE_XZ - 1;
    const maxZ = origin.z + clampedH * SPATIAL_CONSTANTS.TILE_SIZE_XZ - 1;
    const from: Vec3 = { x: origin.x, y: SPATIAL_CONSTANTS.CHASM_FLOOR_Y, z: origin.z };
    const to: Vec3 = { x: maxX, y: SPATIAL_CONSTANTS.CEILING_Y, z: maxZ };

    const chunkCount = computeAreaChunkCount(from, to);
    if (chunkCount > SPATIAL_CONSTANTS.MAX_TICKING_AREA_CHUNKS) {
      throw new Error(
        `Arena ${slot} (${clampedW}×${clampedH}) requires ${chunkCount} chunks, exceeding limit ${SPATIAL_CONSTANTS.MAX_TICKING_AREA_CHUNKS}`,
      );
    }

    const areaId = ARENA_TICKING_AREA_IDS[slot];
    if (mgr.hasTickingArea(areaId)) {
      mgr.removeTickingArea(areaId);
    }
    if (mgr.chunkCount + chunkCount > mgr.maxChunkCount) {
      // Free lobby ticking area first when transitioning to large dungeon floors.
      this.releaseLobbyTickingArea();
    }
    await mgr.createTickingArea(areaId, { dimension: dim, from, to });

    // Purge ALL leftover/persisted `spd:*` entities (ghost mobs, ghost gold, ghost chests, doors,
    // reticles, UI panels) across the full max 52x52 arena footprint BEFORE spawning the new floor!
    const sweepSpanXZ = 52 * SPATIAL_CONSTANTS.TILE_SIZE_XZ;
    this.purgeSpdEntitiesInBox(
      { x: origin.x - 4, y: SPATIAL_CONSTANTS.CHASM_FLOOR_Y - 2, z: origin.z - 4 },
      { x: origin.x + sweepSpanXZ + 4, y: SPATIAL_CONSTANTS.CEILING_Y + 4, z: origin.z + sweepSpanXZ + 4 },
    );

    // Build structural shell via chunked `fillBlocks` (each call <= 32,000 blocks).
    const ceilingPerm = this.runtime.factories.resolvePermutation(BLOCK_IDS.CEILING_VOID);
    const voidPerm = this.runtime.factories.resolvePermutation(BLOCK_IDS.VOID_BLACK);
    const darkFloorPerm = this.runtime.factories.resolvePermutation(BLOCK_IDS.SEWER_FLOOR, {
      [BLOCK_STATE_IDS.VIS]: 0,
      [BLOCK_STATE_IDS.VARIANT]: 0,
    });

    // 1. Ceiling slab at Y = 104 blocking 100% Overworld skylight
    fillBlocksChunked(
      this.runtime,
      dim,
      { x: origin.x, y: SPATIAL_CONSTANTS.CEILING_Y, z: origin.z },
      { x: maxX, y: SPATIAL_CONSTANTS.CEILING_Y, z: maxZ },
      ceilingPerm,
    );

    // 2. Interior 4-block clearance Y = 100..103
    fillBlocksChunked(
      this.runtime,
      dim,
      { x: origin.x, y: SPATIAL_CONSTANTS.FLOOR_WALK_Y, z: origin.z },
      { x: maxX, y: SPATIAL_CONSTANTS.FLOOR_WALK_Y + SPATIAL_CONSTANTS.ROOM_HEIGHT_Y - 1, z: maxZ },
      'minecraft:air',
    );

    // 3. Base floor layer Y = 99 (unseen dark floor; BlockMapper overwrites walls/water/chasm/stairs)
    fillBlocksChunked(
      this.runtime,
      dim,
      { x: origin.x, y: SPATIAL_CONSTANTS.FLOOR_BLOCK_Y, z: origin.z },
      { x: maxX, y: SPATIAL_CONSTANTS.FLOOR_BLOCK_Y, z: maxZ },
      darkFloorPerm,
    );

    // 4. Chasm shaft void cap at Y = 85 (`spd:void_black`)
    fillBlocksChunked(
      this.runtime,
      dim,
      { x: origin.x, y: SPATIAL_CONSTANTS.CHASM_FLOOR_Y, z: origin.z },
      { x: maxX, y: SPATIAL_CONSTANTS.CHASM_FLOOR_Y, z: maxZ },
      voidPerm,
    );

    const meta: ArenaMetadata = {
      slot,
      origin,
      width: clampedW,
      height: clampedH,
      chunkCount,
    };
    this.preparedArenas.set(slot, meta);
    return meta;
  }

  /**
   * Convenience helper: prepares the currently inactive Ping-Pong slot (`A` ↔ `B`)
   * in the background while the player is still inside the active arena.
   */
  async prepareInactiveArena(width: number, height: number): Promise<ArenaMetadata> {
    return this.prepareArena(this.getInactiveSlot(), width, height);
  }

  /**
   * Commits a Ping-Pong swap (`activeSlot` → `targetSlot`), despawning stale custom
   * entities in the retiring arena and releasing the retired arena's ticking area.
   */
  commitArenaSwap(targetSlot: ArenaSlot = this.getInactiveSlot()): ArenaSlot {
    const previousSlot = this.activeSlot;
    if (previousSlot === targetSlot) {
      return this.activeSlot;
    }
    this.activeSlot = targetSlot;
    this.clearArenaEntities(previousSlot);
    this.releaseArenaTickingArea(previousSlot);
    return this.activeSlot;
  }

  /**
   * Removes all non-player `spd:*` entities inside an arbitrary axis-aligned world box.
   * Essential when reopening persisted local worlds (`12345`) or starting a new run in the same
   * arena slot so old saved mobs, gold piles, doors, and reticles never survive as lifeless ghosts!
   */
  purgeSpdEntitiesInBox(from: Vec3, to: Vec3): number {
    const dim = this.getDimension();
    const minX = Math.min(from.x, to.x);
    const minY = Math.min(from.y, to.y);
    const minZ = Math.min(from.z, to.z);
    const volX = Math.max(1, Math.abs(to.x - from.x));
    const volY = Math.max(1, Math.abs(to.y - from.y));
    const volZ = Math.max(1, Math.abs(to.z - from.z));

    let entities: BedrockEntityLike[] = [];
    try {
      entities = dim.getEntities({
        location: { x: minX, y: minY, z: minZ },
        volume: { x: volX, y: volY, z: volZ },
      });
    } catch {
      return 0;
    }

    let removed = 0;
    for (const ent of entities) {
      if (ent.typeId === 'minecraft:player') continue;
      if (!ent.typeId.startsWith('spd:')) continue;
      try {
        if (ent.isValid) {
          ent.remove();
          removed += 1;
        }
      } catch {
        // ignore unloaded/removed entity
      }
    }
    return removed;
  }

  /**
   * Removes all non-player `spd:*` entities inside the given arena slot's bounding volume.
   */
  clearArenaEntities(slot: ArenaSlot): number {
    const meta = this.preparedArenas.get(slot);
    if (!meta) return 0;
    const volumeX = Math.max(meta.width, 52) * SPATIAL_CONSTANTS.TILE_SIZE_XZ;
    const volumeZ = Math.max(meta.height, 52) * SPATIAL_CONSTANTS.TILE_SIZE_XZ;
    return this.purgeSpdEntitiesInBox(
      { x: meta.origin.x - 2, y: SPATIAL_CONSTANTS.CHASM_FLOOR_Y - 2, z: meta.origin.z - 2 },
      { x: meta.origin.x + volumeX + 2, y: SPATIAL_CONSTANTS.CEILING_Y + 4, z: meta.origin.z + volumeZ + 2 },
    );
  }
}
