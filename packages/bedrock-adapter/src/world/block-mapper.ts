/**
 * F14 — `BlockMapper`: 2×2×4 SPD Terrain → Custom Bedrock `1.26.60.5` Block Renderer.
 *
 * Maps ALL 40 upstream `TERRAIN_IDS` + `TileVisState` (`0 | 1 | 2`) to the 19 generated
 * `spd:*` blocks with exact validated block states:
 *  - `spd:vis` (`0/1/2` → `light_emission: 0/3/10`)
 *  - `spd:variant` (`0..3` on `sewer_floor`, `sewer_chasm_lip`, `stairs_down`, `stairs_up`;
 *    `0..6` on `sewer_trap`; `0..2` on `door_frame`; `0..1` on walls/grass/bookshelf/statue)
 *  - `spd:furrowed` (`0/1` on `sewer_high_grass`)
 *  - `spd:active` (`0/1` on `sewer_trap`, `sewer_well`)
 *  - `spd:locked` (`0/1` on `stairs_down`, `door_frame`)
 *  - `minecraft:cardinal_direction` (`north | south | east | west`) on directional blocks
 *
 * Differential caching ensures `applyTileUpdate` & `applyFovDiff` rewrite ONLY tiles whose
 * `(terrain, vis)` actually changed!
 */

import {
  BLOCK_IDS,
  BLOCK_STATE_IDS,
  SPATIAL_CONSTANTS,
  TERRAIN_FLAGS,
  TERRAIN_IDS,
  getTerrainFlags,
  type GridPos,
  type TileSnapshot,
  type TileVisState,
  type Vec3,
} from '@spd/shared';
import type {
  BedrockBlockPermutationLike,
  BedrockDimensionLike,
  BedrockRuntime,
  BlockStateMap,
} from '../runtime/bedrock-types.ts';

export type CardinalDirection = 'north' | 'south' | 'east' | 'west';

export interface LevelGridContext {
  readonly width: number;
  readonly height: number;
  getTerrain(tx: number, ty: number): number;
}

interface CachedTileState {
  terrain: number;
  vis: TileVisState;
}

function tileHash(tx: number, ty: number): number {
  return Math.abs((tx * 73856093) ^ (ty * 19349663));
}

function isSolidLike(terrain: number): boolean {
  const flags = getTerrainFlags(terrain);
  return (flags & TERRAIN_FLAGS.SOLID) !== 0 && terrain !== TERRAIN_IDS.DOOR;
}

function isPassableOpen(terrain: number): boolean {
  const flags = getTerrainFlags(terrain);
  return (flags & TERRAIN_FLAGS.PASSABLE) !== 0;
}

/**
 * Picks a deterministic `minecraft:cardinal_direction` facing the nearest open floor neighbor
 * (for stairs approach, statues, bookshelves, wall decorations, and door frames).
 */
export function resolveFacingDirection(
  tx: number,
  ty: number,
  ctx?: LevelGridContext,
): CardinalDirection {
  if (!ctx) return 'south';
  const cardinals: ReadonlyArray<{ dir: CardinalDirection; dx: number; dy: number }> = [
    { dir: 'south', dx: 0, dy: 1 },
    { dir: 'north', dx: 0, dy: -1 },
    { dir: 'east', dx: 1, dy: 0 },
    { dir: 'west', dx: -1, dy: 0 },
  ];
  let bestDir: CardinalDirection = 'south';
  let bestScore = -1;
  for (const c of cardinals) {
    let score = 0;
    for (let d = 1; d <= 6; d++) {
      const nx = tx + c.dx * d;
      const ny = ty + c.dy * d;
      if (nx < 0 || ny < 0 || nx >= ctx.width || ny >= ctx.height) break;
      const tr = ctx.getTerrain(nx, ny);
      if (isPassableOpen(tr)) {
        score += 1;
      } else if (tr === TERRAIN_IDS.DOOR || tr === TERRAIN_IDS.OPEN_DOOR) {
        score += 3;
        break;
      } else {
        break;
      }
    }
    if (score > bestScore) {
      bestScore = score;
      bestDir = c.dir;
    }
  }
  return bestDir;
}

/**
 * Computes doorway axis orientation: `'east'` when walls flank North/South (corridor runs E–W),
 * `'south'` when walls flank West/East (corridor runs N–S).
 */
export function resolveDoorDirection(
  tx: number,
  ty: number,
  ctx?: LevelGridContext,
): CardinalDirection {
  if (!ctx) return 'south';
  const wallN = ty > 0 && isSolidLike(ctx.getTerrain(tx, ty - 1));
  const wallS = ty + 1 < ctx.height && isSolidLike(ctx.getTerrain(tx, ty + 1));
  const wallW = tx > 0 && isSolidLike(ctx.getTerrain(tx - 1, ty));
  const wallE = tx + 1 < ctx.width && isSolidLike(ctx.getTerrain(tx + 1, ty));
  if (wallN && wallS && !(wallW && wallE)) return 'east';
  return 'south';
}

/**
 * Computes the `2×2` sub-block `spd:variant` (`0..3`) for `spd:stairs_down` / `spd:stairs_up`
 * matching `packs/behavior_pack/blocks/stairs_down.json` bone visibility:
 *  - `variant = 1` → `curb_back` + `curb_left`
 *  - `variant = 2` → `curb_back` + `curb_right`
 *  - `variant = 3` → open front approach (no `curb_back`)
 */
export function getStairSubBlockVariant(
  dx: 0 | 1,
  dz: 0 | 1,
  facing: CardinalDirection,
): number {
  switch (facing) {
    case 'south': // open front at dz === 1, back curb at dz === 0
      if (dz === 1) return 3;
      return dx === 0 ? 1 : 2;
    case 'north': // open front at dz === 0, back curb at dz === 1
      if (dz === 0) return 3;
      return dx === 1 ? 1 : 2;
    case 'east': // open front at dx === 1, back curb at dx === 0
      if (dx === 1) return 3;
      return dz === 1 ? 1 : 2;
    case 'west': // open front at dx === 0, back curb at dx === 1
      if (dx === 0) return 3;
      return dz === 0 ? 1 : 2;
  }
}

export class BlockMapper {
  private readonly runtime: BedrockRuntime;
  private _dimension?: BedrockDimensionLike;
  private readonly tileCache = new Map<string, CachedTileState>();
  private readonly permCache = new Map<string, BedrockBlockPermutationLike>();
  private terrainGrid: Int32Array | null = null;
  private gridWidth = 0;
  private gridHeight = 0;
  private blockWriteCount = 0;

  constructor(runtime: BedrockRuntime, dimension?: BedrockDimensionLike) {
    this.runtime = runtime;
    this._dimension = dimension;
  }

  private get dimension(): BedrockDimensionLike {
    this._dimension ??= this.runtime.world.getDimension('overworld');
    return this._dimension;
  }

  getBlockWriteCount(): number {
    return this.blockWriteCount;
  }

  resetBlockWriteCount(): void {
    this.blockWriteCount = 0;
  }

  clearCache(): void {
    this.tileCache.clear();
    this.terrainGrid = null;
    this.gridWidth = 0;
    this.gridHeight = 0;
  }

  private resolvePerm(blockId: string, states?: BlockStateMap): BedrockBlockPermutationLike {
    const key = states ? `${blockId}|${JSON.stringify(states)}` : blockId;
    let cached = this.permCache.get(key);
    if (!cached) {
      cached = this.runtime.factories.resolvePermutation(blockId, states);
      this.permCache.set(key, cached);
    }
    return cached;
  }

  private setBlock(x: number, y: number, z: number, perm: BedrockBlockPermutationLike): void {
    const blk = this.dimension.getBlock({ x, y, z });
    if (!blk) return;
    blk.setPermutation(perm);
    this.blockWriteCount += 1;
  }

  private getGridContext(): LevelGridContext | undefined {
    if (!this.terrainGrid || this.gridWidth <= 0 || this.gridHeight <= 0) return undefined;
    const grid = this.terrainGrid;
    const w = this.gridWidth;
    const h = this.gridHeight;
    return {
      width: w,
      height: h,
      getTerrain(tx: number, ty: number): number {
        if (tx < 0 || ty < 0 || tx >= w || ty >= h) return TERRAIN_IDS.WALL;
        return grid[ty * w + tx] ?? TERRAIN_IDS.WALL;
      },
    };
  }

  /**
   * Renders an entire level snapshot synchronously into `arenaOrigin`.
   * Returns the number of tiles rendered.
   */
  renderFullLevel(
    arenaOrigin: Vec3,
    width: number,
    height: number,
    tiles: ReadonlyArray<TileSnapshot>,
  ): number {
    this.tileCache.clear();
    this.gridWidth = width;
    this.gridHeight = height;
    this.terrainGrid = new Int32Array(width * height);
    this.terrainGrid.fill(TERRAIN_IDS.WALL);

    for (const tile of tiles) {
      if (tile.pos.x >= 0 && tile.pos.x < width && tile.pos.y >= 0 && tile.pos.y < height) {
        this.terrainGrid[tile.pos.y * width + tile.pos.x] = tile.terrain;
      }
    }

    const ctx = this.getGridContext();
    let count = 0;
    for (const tile of tiles) {
      this.writeTileBlocks(arenaOrigin, tile.pos.x, tile.pos.y, tile.terrain, tile.vis, ctx);
      this.tileCache.set(this.cacheKey(arenaOrigin, tile.pos.x, tile.pos.y), {
        terrain: tile.terrain,
        vis: tile.vis,
      });
      count += 1;
    }
    return count;
  }

  /**
   * Tick-budgeted async level renderer for background Ping-Pong Arena B construction
   * during stair/chasm cinematics (renders `tilesPerTick` SPD tiles per Bedrock tick).
   */
  renderLevelBudgeted(
    arenaOrigin: Vec3,
    width: number,
    height: number,
    tiles: ReadonlyArray<TileSnapshot>,
    tilesPerTick = 64,
  ): Promise<number> {
    this.tileCache.clear();
    this.gridWidth = width;
    this.gridHeight = height;
    this.terrainGrid = new Int32Array(width * height);
    this.terrainGrid.fill(TERRAIN_IDS.WALL);

    for (const tile of tiles) {
      if (tile.pos.x >= 0 && tile.pos.x < width && tile.pos.y >= 0 && tile.pos.y < height) {
        this.terrainGrid[tile.pos.y * width + tile.pos.x] = tile.terrain;
      }
    }

    const ctx = this.getGridContext();
    const batch = Math.max(1, Math.floor(tilesPerTick));
    let cursor = 0;

    return new Promise<number>((resolve) => {
      if (tiles.length === 0) {
        resolve(0);
        return;
      }
      const intervalId = this.runtime.system.runInterval(() => {
        const end = Math.min(tiles.length, cursor + batch);
        for (; cursor < end; cursor++) {
          const tile = tiles[cursor]!;
          this.writeTileBlocks(arenaOrigin, tile.pos.x, tile.pos.y, tile.terrain, tile.vis, ctx);
          this.tileCache.set(this.cacheKey(arenaOrigin, tile.pos.x, tile.pos.y), {
            terrain: tile.terrain,
            vis: tile.vis,
          });
        }
        if (cursor >= tiles.length) {
          this.runtime.system.clearRun(intervalId);
          resolve(tiles.length);
        }
      }, 1);
    });
  }

  /**
   * Differential single-tile update: skips block writes completely when `(terrain, vis)`
   * is unchanged from the cached tile state. Returns `true` if blocks were updated.
   */
  applyTileUpdate(
    arenaOrigin: Vec3,
    pos: GridPos,
    terrain: number,
    vis: TileVisState,
  ): boolean {
    const key = this.cacheKey(arenaOrigin, pos.x, pos.y);
    const prev = this.tileCache.get(key);
    if (prev && prev.terrain === terrain && prev.vis === vis) {
      return false;
    }

    if (
      this.terrainGrid &&
      pos.x >= 0 &&
      pos.x < this.gridWidth &&
      pos.y >= 0 &&
      pos.y < this.gridHeight
    ) {
      this.terrainGrid[pos.y * this.gridWidth + pos.x] = terrain;
    }

    this.writeTileBlocks(arenaOrigin, pos.x, pos.y, terrain, vis, this.getGridContext());
    this.tileCache.set(key, { terrain, vis });
    return true;
  }

  /**
   * Applies a batch of changed tiles from a `fov_updated` domain event.
   * Returns the count of tiles actually rewritten.
   */
  applyFovDiff(
    arenaOrigin: Vec3,
    changedTiles: ReadonlyArray<TileSnapshot>,
  ): number {
    let updated = 0;
    for (const tile of changedTiles) {
      if (this.applyTileUpdate(arenaOrigin, tile.pos, tile.terrain, tile.vis)) {
        updated += 1;
      }
    }
    return updated;
  }

  private cacheKey(origin: Vec3, tx: number, ty: number): string {
    return `${origin.x},${origin.z}:${tx},${ty}`;
  }

  private writeTileBlocks(
    origin: Vec3,
    tx: number,
    ty: number,
    terrain: number,
    vis: TileVisState,
    ctx?: LevelGridContext,
  ): void {
    const baseX = origin.x + tx * SPATIAL_CONSTANTS.TILE_SIZE_XZ;
    const baseZ = origin.z + ty * SPATIAL_CONSTANTS.TILE_SIZE_XZ;
    const floorY = SPATIAL_CONSTANTS.FLOOR_BLOCK_Y; // 99
    const walkY = SPATIAL_CONSTANTS.FLOOR_WALK_Y; // 100
    const airPerm = this.resolvePerm('minecraft:air');
    const hash = tileHash(tx, ty);

    const fill2x2 = (y: number, perm: BedrockBlockPermutationLike): void => {
      this.setBlock(baseX, y, baseZ, perm);
      this.setBlock(baseX + 1, y, baseZ, perm);
      this.setBlock(baseX, y, baseZ + 1, perm);
      this.setBlock(baseX + 1, y, baseZ + 1, perm);
    };

    const clearInterior = (startY: number = walkY, endY: number = walkY + 3): void => {
      for (let y = startY; y <= endY; y++) {
        fill2x2(y, airPerm);
      }
    };

    // 1. CHASM — open pit + walled 13-block abyss shaft (Y = 86..98) + black void cap (Y = 85)
    if (terrain === TERRAIN_IDS.CHASM) {
      clearInterior(floorY, walkY + 3);
      for (let y = SPATIAL_CONSTANTS.CHASM_SHAFT_MIN_Y; y <= SPATIAL_CONSTANTS.CHASM_SHAFT_MAX_Y; y++) {
        fill2x2(y, airPerm);
      }
      fill2x2(SPATIAL_CONSTANTS.CHASM_FLOOR_Y, this.resolvePerm(BLOCK_IDS.VOID_BLACK));
      return;
    }

    // 2. Solid full-height 4-block Walls (+ SECRET_DOOR disguised identically as WALL!)
    if (
      terrain === TERRAIN_IDS.WALL ||
      terrain === TERRAIN_IDS.SECRET_DOOR ||
      terrain === TERRAIN_IDS.REGION_DECO ||
      terrain === TERRAIN_IDS.REGION_DECO_ALT ||
      terrain === TERRAIN_IDS.MINE_CRYSTAL ||
      terrain === TERRAIN_IDS.MINE_BOULDER ||
      terrain === TERRAIN_IDS.CUSTOM_DECO ||
      terrain === TERRAIN_IDS.CUSTOM_DECO_WTR
    ) {
      const wallPerm = this.resolvePerm(BLOCK_IDS.SEWER_WALL, {
        [BLOCK_STATE_IDS.VIS]: vis,
        [BLOCK_STATE_IDS.VARIANT]: hash % 2,
      });
      for (let y = floorY; y <= walkY + 3; y++) {
        fill2x2(y, wallPerm);
      }
      return;
    }

    // 3. Decorated Wall (sewer grate/moss pipes at floor level `walkY`, regular bricks above)
    if (terrain === TERRAIN_IDS.WALL_DECO) {
      const facing = resolveFacingDirection(tx, ty, ctx);
      const wallPerm = this.resolvePerm(BLOCK_IDS.SEWER_WALL, {
        [BLOCK_STATE_IDS.VIS]: vis,
        [BLOCK_STATE_IDS.VARIANT]: hash % 2,
      });
      const wallDecoPerm = this.resolvePerm(BLOCK_IDS.SEWER_WALL_DECO, {
        [BLOCK_STATE_IDS.VIS]: vis,
        [BLOCK_STATE_IDS.VARIANT]: hash % 2,
        'minecraft:cardinal_direction': facing,
      });
      fill2x2(floorY, wallPerm);
      fill2x2(walkY, wallDecoPerm);
      for (let y = walkY + 1; y <= walkY + 3; y++) {
        fill2x2(y, wallPerm);
      }
      return;
    }

    // 4. Bookshelf (full wall-height library shelf)
    if (terrain === TERRAIN_IDS.BOOKSHELF) {
      const facing = resolveFacingDirection(tx, ty, ctx);
      const shelfPerm = this.resolvePerm(BLOCK_IDS.SEWER_BOOKSHELF, {
        [BLOCK_STATE_IDS.VIS]: vis,
        [BLOCK_STATE_IDS.VARIANT]: hash % 2,
        'minecraft:cardinal_direction': facing,
      });
      const wallCap = this.resolvePerm(BLOCK_IDS.SEWER_WALL, {
        [BLOCK_STATE_IDS.VIS]: vis,
        [BLOCK_STATE_IDS.VARIANT]: 0,
      });
      for (let y = floorY; y <= walkY + 2; y++) {
        fill2x2(y, shelfPerm);
      }
      fill2x2(walkY + 3, wallCap);
      return;
    }

    // 5. Barricade (2-block wooden barrier over stone floor)
    if (terrain === TERRAIN_IDS.BARRICADE) {
      const facing = resolveFacingDirection(tx, ty, ctx);
      fill2x2(
        floorY,
        this.resolvePerm(BLOCK_IDS.SEWER_FLOOR, {
          [BLOCK_STATE_IDS.VIS]: vis,
          [BLOCK_STATE_IDS.VARIANT]: 0,
        }),
      );
      const barrPerm = this.resolvePerm(BLOCK_IDS.SEWER_BARRICADE, {
        [BLOCK_STATE_IDS.VIS]: vis,
        'minecraft:cardinal_direction': facing,
      });
      fill2x2(walkY, barrPerm);
      fill2x2(walkY + 1, barrPerm);
      clearInterior(walkY + 2, walkY + 3);
      return;
    }

    // 6. Doors (stone lintel header at Y = 102..103; passable Y = 100..101 holds `spd:door_entity`)
    if (
      terrain === TERRAIN_IDS.DOOR ||
      terrain === TERRAIN_IDS.OPEN_DOOR ||
      terrain === TERRAIN_IDS.LOCKED_DOOR ||
      terrain === TERRAIN_IDS.CRYSTAL_DOOR ||
      terrain === TERRAIN_IDS.HERO_LKD_DR
    ) {
      const dir = resolveDoorDirection(tx, ty, ctx);
      const locked =
        terrain === TERRAIN_IDS.LOCKED_DOOR ||
        terrain === TERRAIN_IDS.CRYSTAL_DOOR ||
        terrain === TERRAIN_IDS.HERO_LKD_DR
          ? 1
          : 0;
      const variant =
        terrain === TERRAIN_IDS.CRYSTAL_DOOR
          ? 2
          : terrain === TERRAIN_IDS.LOCKED_DOOR || terrain === TERRAIN_IDS.HERO_LKD_DR
            ? 1
            : 0;
      fill2x2(
        floorY,
        this.resolvePerm(BLOCK_IDS.SEWER_FLOOR, {
          [BLOCK_STATE_IDS.VIS]: vis,
          [BLOCK_STATE_IDS.VARIANT]: 0,
        }),
      );
      clearInterior(walkY, walkY + 1);
      // Variant 2 is the horizontal archway lintel flush on top of the 2.5m tall door leaf (`Y = 102.5..103.0`);
      // top row `Y = 103` is a clean solid stone wall header so ZERO vertical jamb posts dangle into the doorway!
      const framePerm = this.resolvePerm(BLOCK_IDS.DOOR_FRAME, {
        [BLOCK_STATE_IDS.VIS]: vis,
        [BLOCK_STATE_IDS.LOCKED]: locked,
        [BLOCK_STATE_IDS.VARIANT]: 2,
        'minecraft:cardinal_direction': dir,
      });
      const wallHeaderPerm = this.resolvePerm(BLOCK_IDS.SEWER_WALL, {
        [BLOCK_STATE_IDS.VIS]: vis,
        [BLOCK_STATE_IDS.VARIANT]: variant === 2 ? 1 : 0,
      });
      fill2x2(walkY + 2, framePerm);
      fill2x2(walkY + 3, wallHeaderPerm);
      return;
    }

    // 7. 3D Recessed Descending Staircase (EXIT / LOCKED_EXIT / UNLOCKED_EXIT)
    if (
      terrain === TERRAIN_IDS.EXIT ||
      terrain === TERRAIN_IDS.LOCKED_EXIT ||
      terrain === TERRAIN_IDS.UNLOCKED_EXIT
    ) {
      const facing = resolveFacingDirection(tx, ty, ctx);
      const locked = terrain === TERRAIN_IDS.LOCKED_EXIT ? 1 : 0;
      for (const dx of [0, 1] as const) {
        for (const dz of [0, 1] as const) {
          const variant = getStairSubBlockVariant(dx, dz, facing);
          this.setBlock(
            baseX + dx,
            floorY,
            baseZ + dz,
            this.resolvePerm(BLOCK_IDS.STAIRS_DOWN, {
              [BLOCK_STATE_IDS.VIS]: vis,
              [BLOCK_STATE_IDS.LOCKED]: locked,
              [BLOCK_STATE_IDS.VARIANT]: variant,
              'minecraft:cardinal_direction': facing,
            }),
          );
        }
      }
      clearInterior(walkY, walkY + 3);
      return;
    }

    // 8. 3D Vaulted Ascending Staircase (ENTRANCE / ENTRANCE_SP)
    if (terrain === TERRAIN_IDS.ENTRANCE || terrain === TERRAIN_IDS.ENTRANCE_SP) {
      const facing = resolveFacingDirection(tx, ty, ctx);
      fill2x2(
        floorY,
        this.resolvePerm(BLOCK_IDS.SEWER_FLOOR, {
          [BLOCK_STATE_IDS.VIS]: vis,
          [BLOCK_STATE_IDS.VARIANT]: 0,
        }),
      );
      for (const dx of [0, 1] as const) {
        for (const dz of [0, 1] as const) {
          const variant = getStairSubBlockVariant(dx, dz, facing);
          this.setBlock(
            baseX + dx,
            walkY,
            baseZ + dz,
            this.resolvePerm(BLOCK_IDS.STAIRS_UP, {
              [BLOCK_STATE_IDS.VIS]: vis,
              [BLOCK_STATE_IDS.VARIANT]: variant,
              'minecraft:cardinal_direction': facing,
            }),
          );
        }
      }
      clearInterior(walkY + 1, walkY + 3);
      return;
    }

    // 9. Animated Water
    if (terrain === TERRAIN_IDS.WATER) {
      fill2x2(floorY, this.resolvePerm(BLOCK_IDS.SEWER_WATER, { [BLOCK_STATE_IDS.VIS]: vis }));
      clearInterior(walkY, walkY + 3);
      return;
    }

    // 10. Low Grass
    if (terrain === TERRAIN_IDS.GRASS) {
      fill2x2(
        floorY,
        this.resolvePerm(BLOCK_IDS.SEWER_GRASS, {
          [BLOCK_STATE_IDS.VIS]: vis,
          [BLOCK_STATE_IDS.VARIANT]: hash % 2,
        }),
      );
      clearInterior(walkY, walkY + 3);
      return;
    }

    // 11. High Grass / Huntress Furrowed Grass (3D crossed blades at Y = 100)
    if (terrain === TERRAIN_IDS.HIGH_GRASS || terrain === TERRAIN_IDS.FURROWED_GRASS) {
      const furrowed = terrain === TERRAIN_IDS.FURROWED_GRASS ? 1 : 0;
      fill2x2(
        floorY,
        this.resolvePerm(BLOCK_IDS.SEWER_GRASS, {
          [BLOCK_STATE_IDS.VIS]: vis,
          [BLOCK_STATE_IDS.VARIANT]: hash % 2,
        }),
      );
      fill2x2(
        walkY,
        this.resolvePerm(BLOCK_IDS.SEWER_HIGH_GRASS, {
          [BLOCK_STATE_IDS.VIS]: vis,
          [BLOCK_STATE_IDS.FURROWED]: furrowed,
          [BLOCK_STATE_IDS.VARIANT]: hash % 2,
        }),
      );
      clearInterior(walkY + 1, walkY + 3);
      return;
    }

    // 12. Visible / Inactive Traps (note: SECRET_TRAP falls through to disguised floor below!)
    if (terrain === TERRAIN_IDS.TRAP || terrain === TERRAIN_IDS.INACTIVE_TRAP) {
      const active = terrain === TERRAIN_IDS.TRAP ? 1 : 0;
      fill2x2(
        floorY,
        this.resolvePerm(BLOCK_IDS.SEWER_TRAP, {
          [BLOCK_STATE_IDS.VIS]: vis,
          [BLOCK_STATE_IDS.ACTIVE]: active,
          [BLOCK_STATE_IDS.VARIANT]: hash % 7,
        }),
      );
      clearInterior(walkY, walkY + 3);
      return;
    }

    // 13. Pedestal
    if (terrain === TERRAIN_IDS.PEDESTAL) {
      fill2x2(floorY, this.resolvePerm(BLOCK_IDS.SEWER_PEDESTAL, { [BLOCK_STATE_IDS.VIS]: vis }));
      clearInterior(walkY, walkY + 3);
      return;
    }

    // 14. Statue / Special Statue
    if (terrain === TERRAIN_IDS.STATUE || terrain === TERRAIN_IDS.STATUE_SP) {
      const facing = resolveFacingDirection(tx, ty, ctx);
      fill2x2(
        floorY,
        this.resolvePerm(BLOCK_IDS.SEWER_FLOOR, {
          [BLOCK_STATE_IDS.VIS]: vis,
          [BLOCK_STATE_IDS.VARIANT]: terrain === TERRAIN_IDS.STATUE_SP ? 2 : 0,
        }),
      );
      clearInterior(walkY, walkY + 3);
      this.setBlock(
        baseX,
        walkY,
        baseZ,
        this.resolvePerm(BLOCK_IDS.SEWER_STATUE, {
          [BLOCK_STATE_IDS.VIS]: vis,
          [BLOCK_STATE_IDS.VARIANT]: terrain === TERRAIN_IDS.STATUE_SP ? 1 : 0,
          'minecraft:cardinal_direction': facing,
        }),
      );
      return;
    }

    // 15. Alchemy Pot
    if (terrain === TERRAIN_IDS.ALCHEMY) {
      fill2x2(
        floorY,
        this.resolvePerm(BLOCK_IDS.SEWER_FLOOR, {
          [BLOCK_STATE_IDS.VIS]: vis,
          [BLOCK_STATE_IDS.VARIANT]: 2,
        }),
      );
      clearInterior(walkY, walkY + 3);
      this.setBlock(
        baseX,
        walkY,
        baseZ,
        this.resolvePerm(BLOCK_IDS.SEWER_ALCHEMY, { [BLOCK_STATE_IDS.VIS]: vis }),
      );
      return;
    }

    // 16. Magic Well / Empty Well
    if (terrain === TERRAIN_IDS.WELL || terrain === TERRAIN_IDS.EMPTY_WELL) {
      const active = terrain === TERRAIN_IDS.WELL ? 1 : 0;
      fill2x2(
        floorY,
        this.resolvePerm(BLOCK_IDS.SEWER_WELL, {
          [BLOCK_STATE_IDS.VIS]: vis,
          [BLOCK_STATE_IDS.ACTIVE]: active,
        }),
      );
      clearInterior(walkY, walkY + 3);
      return;
    }

    // 17. Chasm-bordering Floor Lip vs Standard Floor (`EMPTY`, `EMPTY_SP`, `EMPTY_DECO`, `EMBERS`, `SECRET_TRAP`)
    const chasmDir = this.findAdjacentChasmDirection(tx, ty, ctx);
    if (chasmDir && terrain === TERRAIN_IDS.EMPTY) {
      fill2x2(
        floorY,
        this.resolvePerm(BLOCK_IDS.SEWER_CHASM_LIP, {
          [BLOCK_STATE_IDS.VIS]: vis,
          [BLOCK_STATE_IDS.VARIANT]: hash % 4,
          'minecraft:cardinal_direction': chasmDir,
        }),
      );
      clearInterior(walkY, walkY + 3);
      return;
    }

    const floorVariant =
      terrain === TERRAIN_IDS.EMPTY_SP
        ? 2
        : terrain === TERRAIN_IDS.EMPTY_DECO
          ? 3
          : terrain === TERRAIN_IDS.EMBERS
            ? 1
            : hash % 4;
    fill2x2(
      floorY,
      this.resolvePerm(BLOCK_IDS.SEWER_FLOOR, {
        [BLOCK_STATE_IDS.VIS]: vis,
        [BLOCK_STATE_IDS.VARIANT]: floorVariant,
      }),
    );
    clearInterior(walkY, walkY + 3);
  }

  private findAdjacentChasmDirection(
    tx: number,
    ty: number,
    ctx?: LevelGridContext,
  ): CardinalDirection | null {
    if (!ctx) return null;
    if (ty + 1 < ctx.height && ctx.getTerrain(tx, ty + 1) === TERRAIN_IDS.CHASM) return 'south';
    if (ty - 1 >= 0 && ctx.getTerrain(tx, ty - 1) === TERRAIN_IDS.CHASM) return 'north';
    if (tx + 1 < ctx.width && ctx.getTerrain(tx + 1, ty) === TERRAIN_IDS.CHASM) return 'east';
    if (tx - 1 >= 0 && ctx.getTerrain(tx - 1, ty) === TERRAIN_IDS.CHASM) return 'west';
    return null;
  }
}
