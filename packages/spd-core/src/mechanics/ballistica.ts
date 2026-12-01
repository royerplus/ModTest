/**
 * Exact Bresenham `Ballistica` Raycaster matching SPD v4.0.3 (`mechanics/Ballistica.java`).
 * Supports `STOP_TARGET`, `STOP_CHARS`, `STOP_SOLID`, `IGNORE_SOFT_SOLID`,
 * `PROJECTILE`, `MAGIC_BOLT`, and `STOP_BALLISTIC` masks.
 */
import type { Level } from '../level/level.ts';

export const BALLISTICA_FLAGS = {
  STOP_TARGET: 1,
  STOP_CHARS: 2,
  STOP_SOLID: 4,
  IGNORE_SOFT_SOLID: 8,
  PROJECTILE: 1 | 2 | 4,
  MAGIC_BOLT: 2 | 4,
  WONT_STOP: 0,
  STOP_BALLISTIC: 2 | 4,
} as const;

export interface BallisticaResult {
  readonly sourcePos: number;
  readonly targetPos: number;
  readonly path: readonly number[];
  readonly dist: number;
  readonly collisionPos: number;
  subPath(start: number, end: number): number[];
}

/**
 * Casts an SPD Bresenham ray from `from` through `to` across `level`, stopping according to `params`.
 */
export function castBallistica(
  level: Level,
  from: number,
  to: number,
  params: number,
  occupiedChars?: ReadonlySet<number>,
): BallisticaResult {
  const w = level.width;
  const h = level.height;
  const path: number[] = [];

  if (from < 0 || from >= level.length || to < 0 || to >= level.length) {
    return {
      sourcePos: from,
      targetPos: to,
      path: [from],
      dist: 0,
      collisionPos: from,
      subPath: (s, e) => [from].slice(s, e + 1),
    };
  }

  const stopTarget = (params & BALLISTICA_FLAGS.STOP_TARGET) !== 0;
  const stopChars = (params & BALLISTICA_FLAGS.STOP_CHARS) !== 0;
  const stopSolid = (params & BALLISTICA_FLAGS.STOP_SOLID) !== 0;
  const ignoreSoftSolid = (params & BALLISTICA_FLAGS.IGNORE_SOFT_SOLID) !== 0;

  let x0 = from % w;
  let y0 = Math.floor(from / w);
  const x1 = to % w;
  const y1 = Math.floor(to / w);

  let dx = x1 - x0;
  let dy = y1 - y0;
  const stepX = dx > 0 ? 1 : dx < 0 ? -1 : 0;
  const stepY = dy > 0 ? 1 : dy < 0 ? -1 : 0;
  dx = Math.abs(dx);
  dy = Math.abs(dy);

  let stepA: number;
  let stepB: number;
  let dA: number;
  let dB: number;
  let swapAxis = false;

  if (dx > dy) {
    stepA = stepX;
    stepB = stepY;
    dA = dx;
    dB = dy;
  } else {
    swapAxis = true;
    stepA = stepY;
    stepB = stepX;
    dA = dy;
    dB = dx;
  }

  let err = Math.floor(dA / 2);
  let dist = 0;
  let collided = false;
  let x = x0;
  let y = y0;

  const isSoftSolid = (cell: number): boolean =>
    level.solid[cell] === 1 && level.passable[cell] === 1; // e.g., closed DOOR

  while (x >= 0 && y >= 0 && x < w && y < h) {
    const cell = y * w + x;

    if (!collided && cell !== from) {
      const solidBlocked = stopSolid && level.solid[cell] === 1 && !(ignoreSoftSolid && isSoftSolid(cell));
      if (solidBlocked) {
        // Collide on previous tile before solid wall (matches SPD Ballistica)
        collided = true;
        dist = Math.max(0, path.length - 1);
      }
    }

    path.push(cell);

    if (!collided && cell !== from) {
      if (stopChars && occupiedChars && occupiedChars.has(cell)) {
        collided = true;
        dist = path.length - 1;
      } else if (stopTarget && cell === to) {
        collided = true;
        dist = path.length - 1;
      }
    }

    if (from === to) {
      collided = true;
      dist = 0;
      break;
    }

    // Advance one Bresenham step
    if (!swapAxis) {
      x += stepA;
    } else {
      y += stepA;
    }
    err += dB;
    if (err >= dA) {
      err -= dA;
      if (!swapAxis) {
        y += stepB;
      } else {
        x += stepB;
      }
    }

    if (path.length > w + h + 4) break;
  }

  if (!collided) {
    dist = Math.max(0, path.length - 1);
  }
  const collisionPos = path[dist] ?? from;

  return {
    sourcePos: from,
    targetPos: to,
    path,
    dist,
    collisionPos,
    subPath(start: number, end: number): number[] {
      const lo = Math.max(0, start);
      const hi = Math.min(path.length - 1, end);
      if (hi < lo) return [];
      return path.slice(lo, hi + 1);
    },
  };
}
