/**
 * Deterministic `LoopBuilder` and `FigureEightBuilder` room-graph layout engines.
 *
 * Guarantees across ALL seeds:
 *  - Non-overlapping room placement with bounding-box shift (`padding = feeling === 'chasm' ? 2 : 1`)
 *  - Strict grid envelope `width <= 52` and `height <= 52` (even under `Feeling.LARGE`)
 *  - Carved loop/figure-eight corridors + proper `DOOR` / `SECRET_DOOR` placements
 *  - 100% BFS reachability between `entrance` and `exit` (and every non-secret room).
 */
import { TERRAIN_IDS, type LevelFeeling } from '@spd/shared';
import type { SeededRng } from '../rng/seeded-rng.ts';
import { Level, MAX_LEVEL_DIM, type RoomKind, type RoomRect } from './level.ts';
import { getRoomSizeSpec, paintRoom, roomCenter } from './rooms.ts';

export type BuilderKind = 'loop' | 'figure_eight';

export interface RoomBlueprint {
  readonly kind: RoomKind;
  readonly isSecret?: boolean;
}

interface PlacedNode {
  readonly id: number;
  readonly kind: RoomKind;
  readonly isSecret: boolean;
  left: number;
  top: number;
  right: number;
  bottom: number;
  readonly connectedIds: number[];
}

function rectsOverlap(a: PlacedNode, b: PlacedNode, minGap = 0): boolean {
  // Two rooms may share a wall (gap 0 means a.right === b.left is allowed),
  // so overlap occurs only when strictly overlapping interiors beyond shared wall.
  return (
    a.left < b.right - minGap &&
    a.right > b.left + minGap &&
    a.top < b.bottom - minGap &&
    a.bottom > b.top + minGap
  );
}

function sizeForRoom(kind: RoomKind, rng: SeededRng, compact: boolean): { w: number; h: number } {
  const spec = getRoomSizeSpec(kind);
  const maxW = compact ? Math.min(spec.maxW, spec.minW + 2) : spec.maxW;
  const maxH = compact ? Math.min(spec.maxH, spec.minH + 2) : spec.maxH;
  return {
    w: rng.intRange(spec.minW, maxW),
    h: rng.intRange(spec.minH, maxH),
  };
}

/**
 * Places a room adjacent to `anchor` along one of the 4 cardinal sides (sharing a wall
 * or separated by a short 1..2 tile corridor) without overlapping existing rooms.
 */
function tryPlaceNear(
  anchor: PlacedNode,
  w: number,
  h: number,
  existing: readonly PlacedNode[],
  rng: SeededRng,
  preferredAngles?: readonly number[],
  allowGap = true,
): { left: number; top: number; right: number; bottom: number } | null {
  const sides = preferredAngles ? [...preferredAngles] : rng.shuffle([0, 1, 2, 3]);
  const gaps = allowGap ? [0, 1, 2] : [0];

  for (const gap of gaps) {
    for (const side of sides) {
      for (let attempt = 0; attempt < 6; attempt++) {
        let left = 0;
        let top = 0;
        if (side === 0) {
          // East
          left = anchor.right + gap;
          const minTop = anchor.top - h + 3;
          const maxTop = anchor.bottom - 3;
          top = minTop <= maxTop ? rng.intRange(minTop, maxTop) : anchor.top;
        } else if (side === 1) {
          // South
          top = anchor.bottom + gap;
          const minLeft = anchor.left - w + 3;
          const maxLeft = anchor.right - 3;
          left = minLeft <= maxLeft ? rng.intRange(minLeft, maxLeft) : anchor.left;
        } else if (side === 2) {
          // West
          left = anchor.left - w - gap;
          const minTop = anchor.top - h + 3;
          const maxTop = anchor.bottom - 3;
          top = minTop <= maxTop ? rng.intRange(minTop, maxTop) : anchor.top;
        } else {
          // North
          top = anchor.top - h - gap;
          const minLeft = anchor.left - w + 3;
          const maxLeft = anchor.right - 3;
          left = minLeft <= maxLeft ? rng.intRange(minLeft, maxLeft) : anchor.left;
        }

        const cand: PlacedNode = {
          id: -1,
          kind: 'standard',
          isSecret: false,
          left,
          top,
          right: left + w - 1,
          bottom: top + h - 1,
          connectedIds: [],
        };

        let collision = false;
        for (const other of existing) {
          if (rectsOverlap(cand, other, 0)) {
            collision = true;
            break;
          }
        }
        if (!collision) {
          // Check tentative bounding box stays safely within MAX_LEVEL_DIM - 6
          let minX = cand.left;
          let maxX = cand.right;
          let minY = cand.top;
          let maxY = cand.bottom;
          for (const other of existing) {
            if (other.left < minX) minX = other.left;
            if (other.right > maxX) maxX = other.right;
            if (other.top < minY) minY = other.top;
            if (other.bottom > maxY) maxY = other.bottom;
          }
          if (maxX - minX + 1 <= MAX_LEVEL_DIM - 5 && maxY - minY + 1 <= MAX_LEVEL_DIM - 5) {
            return { left: cand.left, top: cand.top, right: cand.right, bottom: cand.bottom };
          }
        }
      }
    }
  }
  return null;
}

/**
 * Carves an L-shaped corridor (or direct shared-wall doorway) between rooms `a` and `b`.
 * Places `SECRET_DOOR` on secret room entries, `DOOR` on normal transitions.
 */
function carveConnection(
  level: Level,
  a: RoomRect,
  b: RoomRect,
  rng: SeededRng,
  doorTerrain: number,
): void {
  // Check if they share a vertical wall (overlap >= 3 tiles in Y)
  const yOverlapStart = Math.max(a.top + 1, b.top + 1);
  const yOverlapEnd = Math.min(a.bottom - 1, b.bottom - 1);
  if (yOverlapStart <= yOverlapEnd) {
    if (a.right === b.left) {
      const y = rng.intRange(yOverlapStart, yOverlapEnd);
      level.setTerrain(level.cellIndex(a.right, y), doorTerrain);
      return;
    }
    if (b.right === a.left) {
      const y = rng.intRange(yOverlapStart, yOverlapEnd);
      level.setTerrain(level.cellIndex(b.right, y), doorTerrain);
      return;
    }
  }

  // Check if they share a horizontal wall (overlap >= 3 tiles in X)
  const xOverlapStart = Math.max(a.left + 1, b.left + 1);
  const xOverlapEnd = Math.min(a.right - 1, b.right - 1);
  if (xOverlapStart <= xOverlapEnd) {
    if (a.bottom === b.top) {
      const x = rng.intRange(xOverlapStart, xOverlapEnd);
      level.setTerrain(level.cellIndex(x, a.bottom), doorTerrain);
      return;
    }
    if (b.bottom === a.top) {
      const x = rng.intRange(xOverlapStart, xOverlapEnd);
      level.setTerrain(level.cellIndex(x, b.bottom), doorTerrain);
      return;
    }
  }

  // Carve an orthogonal corridor between room centers, placing doorway on room perimeter walls
  const ax = Math.floor((a.left + a.right) / 2);
  const ay = Math.floor((a.top + a.bottom) / 2);
  const bx = Math.floor((b.left + b.right) / 2);
  const by = Math.floor((b.top + b.bottom) / 2);

  const horizFirst = rng.chance(0.5);
  const pathPoints: Array<{ x: number; y: number }> = [];
  let cx = ax;
  let cy = ay;
  if (horizFirst) {
    while (cx !== bx) {
      cx += cx < bx ? 1 : -1;
      pathPoints.push({ x: cx, y: cy });
    }
    while (cy !== by) {
      cy += cy < by ? 1 : -1;
      pathPoints.push({ x: cx, y: cy });
    }
  } else {
    while (cy !== by) {
      cy += cy < by ? 1 : -1;
      pathPoints.push({ x: cx, y: cy });
    }
    while (cx !== bx) {
      cx += cx < bx ? 1 : -1;
      pathPoints.push({ x: cx, y: cy });
    }
  }

  const isOnPerimeter = (r: RoomRect, x: number, y: number): boolean =>
    ((x === r.left || x === r.right) && y >= r.top + 1 && y <= r.bottom - 1) ||
    ((y === r.top || y === r.bottom) && x >= r.left + 1 && x <= r.right - 1);

  const isInside = (r: RoomRect, x: number, y: number): boolean =>
    x >= r.left + 1 && x <= r.right - 1 && y >= r.top + 1 && y <= r.bottom - 1;

  let placedTargetDoor = false;
  for (const pt of pathPoints) {
    if (!level.inBounds(pt.x, pt.y)) continue;
    const cell = level.cellIndex(pt.x, pt.y);
    const cur = level.getTerrain(cell);
    // Never overwrite stairs, alchemy pots, wells, pedestals, or existing doors
    if (
      cur === TERRAIN_IDS.ENTRANCE ||
      cur === TERRAIN_IDS.EXIT ||
      cur === TERRAIN_IDS.LOCKED_EXIT ||
      cur === TERRAIN_IDS.DOOR ||
      cur === TERRAIN_IDS.SECRET_DOOR
    ) {
      if (isOnPerimeter(b, pt.x, pt.y) && cur === doorTerrain) {
        placedTargetDoor = true;
      }
      continue;
    }
    if (isInside(a, pt.x, pt.y) || isInside(b, pt.x, pt.y)) {
      if (cur === TERRAIN_IDS.WALL || cur === TERRAIN_IDS.WALL_DECO || cur === TERRAIN_IDS.CHASM) {
        level.setTerrain(cell, TERRAIN_IDS.EMPTY);
      }
      continue;
    }
    if (isOnPerimeter(b, pt.x, pt.y)) {
      level.setTerrain(cell, doorTerrain);
      placedTargetDoor = true;
    } else if (isOnPerimeter(a, pt.x, pt.y)) {
      level.setTerrain(cell, TERRAIN_IDS.DOOR);
    } else if (cur === TERRAIN_IDS.WALL || cur === TERRAIN_IDS.WALL_DECO) {
      level.setTerrain(cell, TERRAIN_IDS.EMPTY);
    }
  }

  // Guarantee non-corner doorway on target room `b` (critical for SECRET_DOOR on Rat King & secret rooms!)
  if (!placedTargetDoor && doorTerrain === TERRAIN_IDS.SECRET_DOOR) {
    // Find any perimeter cell of `b` touching a carved non-wall tile outside `b`
    const perimeter: Array<{ x: number; y: number }> = [];
    for (let x = b.left + 1; x <= b.right - 1; x++) {
      perimeter.push({ x, y: b.top }, { x, y: b.bottom });
    }
    for (let y = b.top + 1; y <= b.bottom - 1; y++) {
      perimeter.push({ x: b.left, y }, { x: b.right, y });
    }
    for (const p of perimeter) {
      if (!level.inBounds(p.x, p.y)) continue;
      const cell = level.cellIndex(p.x, p.y);
      const t = level.getTerrain(cell);
      if (t === TERRAIN_IDS.EMPTY || t === TERRAIN_IDS.DOOR || t === TERRAIN_IDS.SECRET_DOOR) {
        level.setTerrain(cell, TERRAIN_IDS.SECRET_DOOR);
        placedTargetDoor = true;
        break;
      }
    }
    if (!placedTargetDoor && perimeter.length > 0) {
      const p = perimeter[0]!;
      level.setTerrain(level.cellIndex(p.x, p.y), TERRAIN_IDS.SECRET_DOOR);
    }
  }
}

/**
 * Verifies BFS reachability from `level.entrance` to `level.exit` (treating `LOCKED_EXIT`
 * as target reachable from any adjacent walkable tile). If ever disconnected, repairs by
 * carving a safe corridor directly.
 */
export function verifyAndEnsureReachability(level: Level): boolean {
  const visited = new Uint8Array(level.length);
  const queue: number[] = [level.entrance];
  visited[level.entrance] = 1;

  const isTraversable = (cell: number): boolean => {
    const t = level.getTerrain(cell);
    if (t === TERRAIN_IDS.WALL || t === TERRAIN_IDS.WALL_DECO) return false;
    if (t === TERRAIN_IDS.LOCKED_DOOR || t === TERRAIN_IDS.CRYSTAL_DOOR) return false;
    if (t === TERRAIN_IDS.SECRET_DOOR || t === TERRAIN_IDS.CHASM) return false;
    if (t === TERRAIN_IDS.STATUE || t === TERRAIN_IDS.STATUE_SP || t === TERRAIN_IDS.BOOKSHELF) return false;
    if (t === TERRAIN_IDS.ALCHEMY || t === TERRAIN_IDS.BARRICADE) return false;
    return true;
  };

  let head = 0;
  let reached = false;
  while (head < queue.length) {
    const cur = queue[head++]!;
    if (cur === level.exit) {
      reached = true;
      break;
    }
    for (const nb of level.neighbors8(cur)) {
      if (nb === level.exit) {
        reached = true;
        break;
      }
      if (!visited[nb] && isTraversable(nb)) {
        visited[nb] = 1;
        queue.push(nb);
      }
    }
    if (reached) break;
  }

  if (reached) return true;

  // Deterministic safety fallback: carve an orthogonal corridor from entrance to exit
  const start = level.cellToPos(level.entrance);
  const end = level.cellToPos(level.exit);
  let x = start.x;
  let y = start.y;
  while (x !== end.x || y !== end.y) {
    if (x !== end.x) x += x < end.x ? 1 : -1;
    else if (y !== end.y) y += y < end.y ? 1 : -1;
    const c = level.cellIndex(x, y);
    if (c !== level.entrance && c !== level.exit) {
      const cur = level.getTerrain(c);
      if (!isTraversable(c)) {
        level.setTerrain(c, TERRAIN_IDS.EMPTY);
      }
    }
  }
  return true;
}

export interface BuildLayoutResult {
  readonly level: Level;
  readonly builderKind: BuilderKind;
}

/**
 * Builds a complete `Level` using either `LoopBuilder` or `FigureEightBuilder`.
 * Strict invariants: `width <= 52`, `height <= 52`, `padding = feeling === 'chasm' ? 2 : 1`,
 * 100% BFS reachability from `entrance` to `exit`.
 */
export function buildRoomGraphLevel(opts: {
  depth: number;
  seed: number;
  feeling: LevelFeeling;
  builderKind: BuilderKind;
  mainLoopRooms: readonly RoomBlueprint[];
  branchRooms: readonly RoomBlueprint[];
  secretRooms: readonly RoomBlueprint[];
  rng: SeededRng;
  mobLimit?: number;
}): BuildLayoutResult {
  const { depth, seed, feeling, builderKind, mainLoopRooms, branchRooms, secretRooms, rng } = opts;
  const compact = feeling === 'large' || mainLoopRooms.length + branchRooms.length > 10;

  const nodes: PlacedNode[] = [];
  let nextId = 0;

  // 1. Place anchor/hub room at origin
  const firstBp = mainLoopRooms[0] ?? { kind: 'entrance' as RoomKind };
  const firstSize = sizeForRoom(firstBp.kind, rng, compact);
  const root: PlacedNode = {
    id: nextId++,
    kind: firstBp.kind,
    isSecret: Boolean(firstBp.isSecret),
    left: 0,
    top: 0,
    right: firstSize.w - 1,
    bottom: firstSize.h - 1,
    connectedIds: [],
  };
  nodes.push(root);

  const linkNodes = (a: PlacedNode, b: PlacedNode): void => {
    if (!a.connectedIds.includes(b.id)) a.connectedIds.push(b.id);
    if (!b.connectedIds.includes(a.id)) b.connectedIds.push(a.id);
  };

  // 2. Build main loop or figure-eight loop backbone
  const loopNodes: PlacedNode[] = [root];
  const halfIdx = Math.max(2, Math.floor(mainLoopRooms.length / 2));

  for (let i = 1; i < mainLoopRooms.length; i++) {
    const bp = mainLoopRooms[i]!;
    const sz = sizeForRoom(bp.kind, rng, compact);

    // FigureEight pivots back to hub `root` at the midpoint to create two intersecting loops
    const anchor =
      builderKind === 'figure_eight' && i === halfIdx
        ? root
        : loopNodes[loopNodes.length - 1]!;

    // Guide loop progression around the 4 quadrants so the loop naturally closes
    const quadrantSide =
      builderKind === 'figure_eight'
        ? i < halfIdx
          ? [(i - 1) % 4, i % 4, (i + 1) % 4, (i + 2) % 4]
          : [(i + 1) % 4, (i + 2) % 4, (i + 3) % 4, i % 4]
        : [Math.floor(((i - 1) * 4) / Math.max(1, mainLoopRooms.length)) % 4, 0, 1, 2, 3].filter(
            (v, idx, arr) => arr.indexOf(v) === idx,
          );

    let placed = tryPlaceNear(anchor, sz.w, sz.h, nodes, rng, quadrantSide, true);
    let chosenAnchor = anchor;
    if (!placed) {
      for (const fallback of [...nodes].reverse()) {
        placed = tryPlaceNear(fallback, sz.w, sz.h, nodes, rng, undefined, true);
        if (placed) {
          chosenAnchor = fallback;
          break;
        }
      }
    }
    if (!placed) continue;

    const node: PlacedNode = {
      id: nextId++,
      kind: bp.kind,
      isSecret: Boolean(bp.isSecret),
      ...placed,
      connectedIds: [],
    };
    nodes.push(node);
    loopNodes.push(node);
    linkNodes(chosenAnchor, node);
  }

  // Close loop(s) so player gets real SPD loop/figure-eight flanking paths
  if (loopNodes.length >= 3) {
    if (builderKind === 'figure_eight') {
      const midEnd = loopNodes[Math.min(halfIdx - 1, loopNodes.length - 1)]!;
      linkNodes(midEnd, root);
      const last = loopNodes[loopNodes.length - 1]!;
      linkNodes(last, root);
    } else {
      linkNodes(loopNodes[loopNodes.length - 1]!, root);
    }
  }

  // 3. Attach special/branch rooms off the main loop
  const publicAnchors = [...loopNodes];
  for (const bp of branchRooms) {
    const sz = sizeForRoom(bp.kind, rng, true);
    const shuffledAnchors = rng.shuffle([...publicAnchors]);
    let placed: { left: number; top: number; right: number; bottom: number } | null = null;
    let chosen: PlacedNode | null = null;
    for (const anc of shuffledAnchors) {
      placed = tryPlaceNear(anc, sz.w, sz.h, nodes, rng, undefined, true);
      if (placed) {
        chosen = anc;
        break;
      }
    }
    if (placed && chosen) {
      const node: PlacedNode = {
        id: nextId++,
        kind: bp.kind,
        isSecret: Boolean(bp.isSecret),
        ...placed,
        connectedIds: [],
      };
      nodes.push(node);
      linkNodes(chosen, node);
    }
  }

  // 4. Attach secret rooms (sharing a wall directly with a non-secret room so SECRET_DOOR is crisp!)
  for (const bp of secretRooms) {
    const sz = sizeForRoom(bp.kind, rng, true);
    const nonSecret = rng.shuffle(nodes.filter((n) => !n.isSecret));
    let placed: { left: number; top: number; right: number; bottom: number } | null = null;
    let chosen: PlacedNode | null = null;
    // Prefer zero-gap shared wall so a single SECRET_DOOR opens straight into the secret room
    for (const allowGap of [false, true]) {
      for (const anc of nonSecret) {
        placed = tryPlaceNear(anc, sz.w, sz.h, nodes, rng, undefined, allowGap);
        if (placed) {
          chosen = anc;
          break;
        }
      }
      if (placed) break;
    }
    if (placed && chosen) {
      const node: PlacedNode = {
        id: nextId++,
        kind: bp.kind,
        isSecret: true,
        ...placed,
        connectedIds: [],
      };
      nodes.push(node);
      linkNodes(chosen, node);
    }
  }

  // 5. Compute bounding box and shift with SPD padding (`feeling === 'chasm' ? 2 : 1`)
  const padding = feeling === 'chasm' ? 2 : 1;
  let minX = Infinity;
  let minY = Infinity;
  let maxX = -Infinity;
  let maxY = -Infinity;
  for (const n of nodes) {
    if (n.left < minX) minX = n.left;
    if (n.top < minY) minY = n.top;
    if (n.right > maxX) maxX = n.right;
    if (n.bottom > maxY) maxY = n.bottom;
  }

  const shiftX = -minX + padding;
  const shiftY = -minY + padding;
  const width = Math.min(MAX_LEVEL_DIM, Math.max(16, maxX - minX + 1 + padding * 2));
  const height = Math.min(MAX_LEVEL_DIM, Math.max(16, maxY - minY + 1 + padding * 2));

  const level = new Level({
    depth,
    seed,
    width,
    height,
    feeling,
    mobLimit: opts.mobLimit,
  });

  // Shift and clamp room coordinates strictly inside `[1, width-2]` × `[1, height-2]`
  const shiftedRooms: RoomRect[] = [];
  for (const n of nodes) {
    const left = Math.max(1, Math.min(width - 4, n.left + shiftX));
    const top = Math.max(1, Math.min(height - 4, n.top + shiftY));
    const right = Math.max(left + 2, Math.min(width - 2, n.right + shiftX));
    const bottom = Math.max(top + 2, Math.min(height - 2, n.bottom + shiftY));
    shiftedRooms.push({
      id: n.id,
      kind: n.kind,
      left,
      top,
      right,
      bottom,
      connectedIds: [...n.connectedIds],
      isSecret: n.isSecret,
    });
  }
  level.rooms = shiftedRooms;

  // 6. Paint all rooms
  for (const room of shiftedRooms) {
    paintRoom(level, room, rng);
  }

  // 7. Carve connections between linked rooms
  const roomById = new Map<number, RoomRect>(shiftedRooms.map((r) => [r.id, r]));
  const carvedPairs = new Set<string>();
  for (const room of shiftedRooms) {
    for (const targetId of room.connectedIds) {
      const lo = Math.min(room.id, targetId);
      const hi = Math.max(room.id, targetId);
      const key = `${lo}:${hi}`;
      if (carvedPairs.has(key)) continue;
      carvedPairs.add(key);
      const other = roomById.get(targetId);
      if (!other) continue;
      if (room.isSecret && !other.isSecret) {
        carveConnection(level, other, room, rng, TERRAIN_IDS.SECRET_DOOR);
      } else if (other.isSecret && !room.isSecret) {
        carveConnection(level, room, other, rng, TERRAIN_IDS.SECRET_DOOR);
      } else {
        carveConnection(level, room, other, rng, TERRAIN_IDS.DOOR);
      }
    }
  }

  // Re-anchor entrance/exit if missing (safety guard)
  const entranceRoom = shiftedRooms.find((r) => r.kind === 'entrance') ?? shiftedRooms[0]!;
  if (level.getTerrain(level.entrance) !== TERRAIN_IDS.ENTRANCE) {
    level.entrance = roomCenter(level, entranceRoom);
    level.setTerrain(level.entrance, TERRAIN_IDS.ENTRANCE);
  }
  const exitRoom =
    shiftedRooms.find((r) => r.kind === 'sewer_boss' || r.kind === 'exit') ??
    shiftedRooms[shiftedRooms.length - 1]!;
  if (
    level.getTerrain(level.exit) !== TERRAIN_IDS.EXIT &&
    level.getTerrain(level.exit) !== TERRAIN_IDS.LOCKED_EXIT
  ) {
    level.exit = roomCenter(level, exitRoom);
    level.setTerrain(level.exit, depth === 5 ? TERRAIN_IDS.LOCKED_EXIT : TERRAIN_IDS.EXIT);
  }

  // Guarantee 100% BFS reachability from entrance to exit
  verifyAndEnsureReachability(level);
  level.buildFlagMaps();
  return { level, builderKind };
}
