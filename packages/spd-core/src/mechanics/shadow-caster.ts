/**
 * Exact 8-Octant Circular `ShadowCaster` FOV & 3-State Tile Memory (`mechanics/ShadowCaster.java`).
 *
 * Faithful to SPD v4.0.3:
 *  - Precomputed circular `rounding[distance][row]` tables for `1..MAX_DISTANCE (20)`
 *  - Explicit `viewDistance === 2` diagonal corner fill (`rounding[2][2] = 2`)
 *  - `CRYSTAL_DOOR` is `SOLID` without `LOS_BLOCKING` -> lets FOV see through it
 *  - Walls, closed `DOOR`, `HIGH_GRASS`, `FURROWED_GRASS`, `LOCKED_DOOR`, `BARRICADE`, `BOOKSHELF` block LOS
 *  - `viewDistance` rules: `8` default, `5` `DARK` floor, `6` Torch `Light` (250 turns), `2` Blindness
 *  - 3-state memory: `0` unseen, `1` visited/mapped dim, `2` currently visible in `heroFOV`.
 */
import { SPATIAL_CONSTANTS, type GridPos, type TileVisState } from '@spd/shared';
import type { Level } from '../level/level.ts';

export const MAX_FOV_DISTANCE = 20 as const;

/** Exact SPD `ShadowCaster.rounding` precomputed quarter-circle row limits. */
export const SHADOW_CASTER_ROUNDING: readonly (readonly number[])[] = (() => {
  const table: number[][] = [[]];
  for (let dist = 1; dist <= MAX_FOV_DISTANCE; dist++) {
    const row = new Array<number>(dist + 1).fill(0);
    for (let i = 1; i <= dist; i++) {
      // Half-tile offset produces SPD's crisp circular silhouette
      row[i] = Math.min(dist, Math.round(dist * Math.cos(Math.asin(i / (dist + 0.5)))));
    }
    table.push(row);
  }
  // Exact SPD edge case: at distance === 2, fill diagonal corners so diagonal movement isn't blind
  table[2]![2] = 2;
  return table;
})();

/** Computes effective hero `viewDistance` from floor feeling and active buffs. */
export function computeEffectiveViewDistance(opts: {
  baseViewDistance: number;
  isDarkFloor: boolean;
  hasTorchLight: boolean;
  isBlind: boolean;
}): number {
  if (opts.isBlind) {
    return SPATIAL_CONSTANTS.BLIND_FOV_DISTANCE; // 2
  }
  let dist = opts.isDarkFloor
    ? SPATIAL_CONSTANTS.DARK_FLOOR_FOV_DISTANCE // 5
    : opts.baseViewDistance; // 8 default
  if (opts.hasTorchLight) {
    dist = Math.max(dist, SPATIAL_CONSTANTS.TORCH_FOV_DISTANCE); // 6
  }
  return Math.max(1, Math.min(MAX_FOV_DISTANCE, Math.round(dist)));
}

/**
 * Casts an exact 8-octant circular shadowcast FOV from `(x, y)` into `fieldOfView` (`Uint8Array`).
 */
export function castShadow(
  x: number,
  y: number,
  width: number,
  height: number,
  losBlocking: Uint8Array,
  fieldOfView: Uint8Array,
  distance: number,
): void {
  fieldOfView.fill(0);
  if (x < 0 || y < 0 || x >= width || y >= height) return;

  const dist = Math.max(0, Math.min(MAX_FOV_DISTANCE, Math.floor(distance)));
  fieldOfView[y * width + x] = 1;
  if (dist === 0) return;

  const rounding = SHADOW_CASTER_ROUNDING[dist]!;

  // Scan all 8 octants (2 axes × 4 quadrant sign pairs)
  for (const rowAxis of [false, true]) {
    for (const sX of [-1, 1]) {
      for (const sY of [-1, 1]) {
        scanOctant(
          x,
          y,
          width,
          height,
          losBlocking,
          fieldOfView,
          dist,
          rounding,
          rowAxis,
          sX,
          sY,
          1,
          0.0,
          1.0,
        );
      }
    }
  }
}

function scanOctant(
  originX: number,
  originY: number,
  width: number,
  height: number,
  losBlocking: Uint8Array,
  fieldOfView: Uint8Array,
  maxDist: number,
  rounding: readonly number[],
  swapAxes: boolean,
  stepX: number,
  stepY: number,
  startRow: number,
  startSlope: number,
  endSlope: number,
): void {
  let lSlope = startSlope;
  const rSlope = endSlope;

  for (let row = startRow; row <= maxDist; row++) {
    const maxCol = rounding[row] ?? 0;
    const minCol = Math.floor(row * lSlope + 0.5);
    const colEnd = Math.min(maxCol, Math.ceil(row * rSlope - 0.5));

    let prevBlocked = false;
    let savedSlope = lSlope;

    for (let col = minCol; col <= colEnd; col++) {
      const gx = swapAxes ? originX + col * stepX : originX + row * stepX;
      const gy = swapAxes ? originY + row * stepY : originY + col * stepY;

      if (gx < 0 || gy < 0 || gx >= width || gy >= height) {
        continue;
      }

      const cell = gy * width + gx;
      fieldOfView[cell] = 1;

      const blocked = losBlocking[cell] === 1;
      if (prevBlocked) {
        if (blocked) {
          savedSlope = (col + 0.5) / (row - 0.5);
        } else {
          prevBlocked = false;
          lSlope = savedSlope;
        }
      } else if (blocked && row < maxDist) {
        prevBlocked = true;
        const nextEndSlope = (col - 0.5) / (row + 0.5);
        if (nextEndSlope >= lSlope) {
          scanOctant(
            originX,
            originY,
            width,
            height,
            losBlocking,
            fieldOfView,
            maxDist,
            rounding,
            swapAxes,
            stepX,
            stepY,
            row + 1,
            lSlope,
            nextEndSlope,
          );
        }
        savedSlope = (col + 0.5) / (row - 0.5);
      }
    }

    if (prevBlocked) {
      return;
    }
  }
}

export interface FovUpdateResult {
  readonly viewDistance: number;
  readonly changedTiles: Array<{ pos: GridPos; terrain: number; vis: TileVisState }>;
}

/**
 * Recomputes `level.heroFOV`, marks newly visible tiles in `level.visited`,
 * and returns the exact list of tiles whose 3-state visibility changed (`0/1/2`).
 */
export function updateHeroFov(
  level: Level,
  heroCell: number,
  opts: { hasTorchLight: boolean; isBlind: boolean },
): FovUpdateResult {
  const prevVis = new Uint8Array(level.length);
  for (let i = 0; i < level.length; i++) {
    prevVis[i] = level.getTileVisState(i);
  }

  const viewDistance = computeEffectiveViewDistance({
    baseViewDistance: level.viewDistance,
    isDarkFloor: level.feeling === 'dark',
    hasTorchLight: opts.hasTorchLight,
    isBlind: opts.isBlind,
  });

  const pos = level.cellToPos(heroCell);
  castShadow(pos.x, pos.y, level.width, level.height, level.losBlocking, level.heroFOV, viewDistance);

  const changedTiles: Array<{ pos: GridPos; terrain: number; vis: TileVisState }> = [];
  for (let i = 0; i < level.length; i++) {
    if (level.heroFOV[i] === 1) {
      level.visited[i] = 1;
    }
    const nextVis = level.getTileVisState(i);
    if (nextVis !== prevVis[i]) {
      changedTiles.push({
        pos: level.cellToPos(i),
        terrain: level.getTerrain(i),
        vis: nextVis,
      });
    }
  }

  return { viewDistance, changedTiles };
}

/** Casts a standalone FOV array for a Mob or NPC. */
export function computeEntityFov(level: Level, originCell: number, viewDistance = 8): Uint8Array {
  const fov = new Uint8Array(level.length);
  const pos = level.cellToPos(originCell);
  castShadow(pos.x, pos.y, level.width, level.height, level.losBlocking, fov, viewDistance);
  return fov;
}
