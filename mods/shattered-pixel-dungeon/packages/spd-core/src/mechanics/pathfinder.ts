/**
 * 8-Directional A* `PathFinder` & BFS Distance Maps (`watabou/utils/PathFinder.java`).
 * Supports forward pathing (`findPath`, `getStep`), fleeing/kiting (`getStepBack`),
 * and exact Chebyshev 8-neighbor grids (cardinals + diagonals).
 */

export interface PathFinderGrid {
  readonly width: number;
  readonly height: number;
}

const DIRS_8: readonly (readonly [number, number])[] = [
  [0, -1],
  [1, -1],
  [1, 0],
  [1, 1],
  [0, 1],
  [-1, 1],
  [-1, 0],
  [-1, -1],
];

function chebyshev(a: number, b: number, width: number): number {
  const ax = a % width;
  const ay = Math.floor(a / width);
  const bx = b % width;
  const by = Math.floor(b / width);
  return Math.max(Math.abs(ax - bx), Math.abs(ay - by));
}

/**
 * Finds the shortest 8-directional path from `from` to `to` (excluding `from`, including `to`).
 * Returns `null` if unreachable. Treats `to` as goal even if `passable[to] === 0` (e.g., mob tile).
 */
export function findPath(
  grid: PathFinderGrid,
  from: number,
  to: number,
  passable: Uint8Array,
): number[] | null {
  const len = grid.width * grid.height;
  if (from < 0 || from >= len || to < 0 || to >= len) return null;
  if (from === to) return [];

  const gScore = new Int32Array(len).fill(0x3fffffff);
  const fScore = new Int32Array(len).fill(0x3fffffff);
  const cameFrom = new Int32Array(len).fill(-1);
  const closed = new Uint8Array(len);
  const inOpen = new Uint8Array(len);

  gScore[from] = 0;
  fScore[from] = chebyshev(from, to, grid.width);
  const open: number[] = [from];
  inOpen[from] = 1;

  while (open.length > 0) {
    // Pick lowest fScore (tie-break by lowest gScore, then lowest cell index for determinism)
    let bestIdx = 0;
    let cur = open[0]!;
    for (let i = 1; i < open.length; i++) {
      const c = open[i]!;
      const fc = fScore[c]!;
      const fBest = fScore[cur]!;
      if (fc < fBest || (fc === fBest && (gScore[c]! < gScore[cur]! || (gScore[c] === gScore[cur] && c < cur)))) {
        bestIdx = i;
        cur = c;
      }
    }

    open[bestIdx] = open[open.length - 1]!;
    open.pop();
    inOpen[cur] = 0;

    if (cur === to) {
      const rev: number[] = [];
      let node = to;
      while (node !== from && node >= 0) {
        rev.push(node);
        node = cameFrom[node]!;
      }
      rev.reverse();
      return rev;
    }

    closed[cur] = 1;
    const cx = cur % grid.width;
    const cy = Math.floor(cur / grid.width);
    const nextG = gScore[cur]! + 1;

    for (let d = 0; d < DIRS_8.length; d++) {
      const [dx, dy] = DIRS_8[d]!;
      const nx = cx + dx;
      const ny = cy + dy;
      if (nx < 0 || ny < 0 || nx >= grid.width || ny >= grid.height) continue;
      const nb = ny * grid.width + nx;
      if (closed[nb] === 1) continue;
      if (nb !== to && passable[nb] !== 1) continue;

      if (nextG < gScore[nb]!) {
        cameFrom[nb] = cur;
        gScore[nb] = nextG;
        fScore[nb] = nextG + chebyshev(nb, to, grid.width);
        if (inOpen[nb] === 0) {
          open.push(nb);
          inOpen[nb] = 1;
        }
      }
    }
  }

  return null;
}

/** Returns the first step cell along the shortest 8-dir path from `from` to `to`, or `-1` if none. */
export function getStep(
  grid: PathFinderGrid,
  from: number,
  to: number,
  passable: Uint8Array,
): number {
  const path = findPath(grid, from, to, passable);
  if (!path || path.length === 0) return -1;
  return path[0]!;
}

/**
 * Builds an 8-directional BFS Chebyshev distance map from `targetCell` across `passable` cells.
 * Unreachable cells hold `0x3fffffff`.
 */
export function buildDistanceMap(
  grid: PathFinderGrid,
  targetCell: number,
  passable: Uint8Array,
): Int32Array {
  const len = grid.width * grid.height;
  const dist = new Int32Array(len).fill(0x3fffffff);
  if (targetCell < 0 || targetCell >= len) return dist;

  dist[targetCell] = 0;
  const queue: number[] = [targetCell];
  let head = 0;

  while (head < queue.length) {
    const cur = queue[head++]!;
    const cx = cur % grid.width;
    const cy = Math.floor(cur / grid.width);
    const nd = dist[cur]! + 1;

    for (let d = 0; d < DIRS_8.length; d++) {
      const [dx, dy] = DIRS_8[d]!;
      const nx = cx + dx;
      const ny = cy + dy;
      if (nx < 0 || ny < 0 || nx >= grid.width || ny >= grid.height) continue;
      const nb = ny * grid.width + nx;
      if (passable[nb] !== 1) continue;
      if (nd < dist[nb]!) {
        dist[nb] = nd;
        queue.push(nb);
      }
    }
  }
  return dist;
}

/**
 * SPD `PathFinder.getStepBack(from, threat, passable)`: picks the adjacent passable cell
 * that maximizes BFS distance away from `threat` (used by fleeing mobs & Gnoll Trickster kiting).
 */
export function getStepBack(
  grid: PathFinderGrid,
  from: number,
  threat: number,
  passable: Uint8Array,
): number {
  const distMap = buildDistanceMap(grid, threat, passable);
  const cx = from % grid.width;
  const cy = Math.floor(from / grid.width);
  let bestCell = -1;
  let bestDist = distMap[from] ?? 0;

  for (let d = 0; d < DIRS_8.length; d++) {
    const [dx, dy] = DIRS_8[d]!;
    const nx = cx + dx;
    const ny = cy + dy;
    if (nx < 0 || ny < 0 || nx >= grid.width || ny >= grid.height) continue;
    const nb = ny * grid.width + nx;
    if (passable[nb] !== 1) continue;
    const dVal = distMap[nb]!;
    if (dVal < 0x3fffffff && dVal > bestDist) {
      bestDist = dVal;
      bestCell = nb;
    }
  }

  return bestCell;
}
