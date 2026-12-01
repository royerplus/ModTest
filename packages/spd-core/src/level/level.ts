/**
 * Base `Level` grid structure, 3-state tile memory, flag bitmaps, room/trap/drop metadata,
 * and lossless JSON serialization for Shattered Pixel Dungeon Sewers (Depths 1–5).
 * Pure TypeScript — ZERO `@minecraft/*` imports.
 */
import {
  SPATIAL_CONSTANTS,
  TERRAIN_FLAGS,
  TERRAIN_IDS,
  type GridPos,
  type HeapType,
  type LevelFeeling,
  type TileVisState,
} from '@spd/shared';
import { getTerrainFlags, discoverTerrain as rawDiscoverTerrain } from './terrain.ts';
import type { TrapInstance } from './traps.ts';

export type RoomKind =
  | 'entrance'
  | 'exit'
  | 'standard'
  | 'connection'
  | 'chasm'
  | 'weak_floor'
  | 'pit'
  | 'pool'
  | 'garden'
  | 'library'
  | 'laboratory'
  | 'armory'
  | 'treasury'
  | 'traps'
  | 'statue'
  | 'storage'
  | 'magic_well'
  | 'crypt'
  | 'sewer_boss'
  | 'rat_king'
  | 'secret_garden'
  | 'secret_hoard'
  | 'secret_larder'
  | 'secret_library'
  | 'secret_runestone'
  | 'secret_well';

export interface RoomRect {
  readonly id: number;
  readonly kind: RoomKind;
  left: number;
  top: number;
  right: number;
  bottom: number;
  readonly connectedIds: number[];
  readonly isSecret: boolean;
}

export interface PlannedMobSpawn {
  readonly mobType: string;
  readonly pos: number;
  readonly isQuestTarget?: boolean;
  readonly isNpc?: boolean;
}

export interface PlannedHeapSpawn {
  readonly pos: number;
  readonly heapType: HeapType;
  readonly itemTypes: string[];
}

export interface SerializedLevel {
  readonly depth: number;
  readonly seed: number;
  readonly width: number;
  readonly height: number;
  readonly feeling: LevelFeeling;
  readonly viewDistance: number;
  readonly locked: boolean;
  readonly mobLimit: number;
  readonly entrance: number;
  readonly exit: number;
  readonly map: number[];
  readonly visited: number[];
  readonly mapped: number[];
  readonly heroFOV: number[];
  readonly rooms: RoomRect[];
  readonly traps: TrapInstance[];
  readonly weakFloorCells: number[];
  readonly pitSpawnCell: number | null;
  readonly plannedDrops: string[];
  readonly plannedMobSpawns: PlannedMobSpawn[];
  readonly plannedHeaps: PlannedHeapSpawn[];
  readonly ratKingRoom: RoomRect | null;
  readonly sadGhostPos: number | null;
}

export const MAX_LEVEL_DIM = 52 as const;

export class Level {
  readonly depth: number;
  readonly seed: number;
  width: number;
  height: number;
  feeling: LevelFeeling;
  viewDistance: number;
  locked: boolean;
  mobLimit: number;
  entrance: number;
  exit: number;

  map: Int32Array;
  visited: Uint8Array;
  mapped: Uint8Array;
  heroFOV: Uint8Array;

  // Derived terrain flag bitmaps kept in sync via `buildFlagMaps()` / `setTerrain()`
  passable: Uint8Array;
  losBlocking: Uint8Array;
  flammable: Uint8Array;
  secret: Uint8Array;
  solid: Uint8Array;
  avoid: Uint8Array;
  water: Uint8Array;
  pit: Uint8Array;

  rooms: RoomRect[] = [];
  traps: Map<number, TrapInstance> = new Map();
  weakFloorCells: Set<number> = new Set();
  pitSpawnCell: number | null = null;
  plannedDrops: string[] = [];
  plannedMobSpawns: PlannedMobSpawn[] = [];
  plannedHeaps: PlannedHeapSpawn[] = [];
  ratKingRoom: RoomRect | null = null;
  sadGhostPos: number | null = null;

  constructor(opts: {
    depth: number;
    seed: number;
    width: number;
    height: number;
    feeling?: LevelFeeling;
    mobLimit?: number;
  }) {
    this.depth = opts.depth;
    this.seed = opts.seed;
    this.width = opts.width;
    this.height = opts.height;
    this.feeling = opts.feeling ?? 'none';
    this.viewDistance =
      this.feeling === 'dark'
        ? SPATIAL_CONSTANTS.DARK_FLOOR_FOV_DISTANCE
        : SPATIAL_CONSTANTS.DEFAULT_FOV_DISTANCE;
    this.locked = false;
    this.mobLimit = opts.mobLimit ?? (opts.depth === 1 ? 0 : 8);
    this.entrance = 0;
    this.exit = 0;

    const len = this.width * this.height;
    this.map = new Int32Array(len).fill(TERRAIN_IDS.WALL);
    this.visited = new Uint8Array(len);
    this.mapped = new Uint8Array(len);
    this.heroFOV = new Uint8Array(len);

    this.passable = new Uint8Array(len);
    this.losBlocking = new Uint8Array(len);
    this.flammable = new Uint8Array(len);
    this.secret = new Uint8Array(len);
    this.solid = new Uint8Array(len);
    this.avoid = new Uint8Array(len);
    this.water = new Uint8Array(len);
    this.pit = new Uint8Array(len);
    this.buildFlagMaps();
  }

  get length(): number {
    return this.width * this.height;
  }

  inBounds(x: number, y: number): boolean {
    return x >= 0 && y >= 0 && x < this.width && y < this.height;
  }

  cellIndex(x: number, y: number): number {
    return y * this.width + x;
  }

  cellToPos(cell: number): GridPos {
    return {
      x: cell % this.width,
      y: Math.floor(cell / this.width),
    };
  }

  distance(cellA: number, cellB: number): number {
    const ax = cellA % this.width;
    const ay = Math.floor(cellA / this.width);
    const bx = cellB % this.width;
    const by = Math.floor(cellB / this.width);
    return Math.max(Math.abs(ax - bx), Math.abs(ay - by));
  }

  adjacent(cellA: number, cellB: number): boolean {
    return this.distance(cellA, cellB) === 1;
  }

  neighbors8(cell: number): number[] {
    const x = cell % this.width;
    const y = Math.floor(cell / this.width);
    const out: number[] = [];
    for (let dy = -1; dy <= 1; dy++) {
      for (let dx = -1; dx <= 1; dx++) {
        if (dx === 0 && dy === 0) continue;
        const nx = x + dx;
        const ny = y + dy;
        if (this.inBounds(nx, ny)) {
          out.push(ny * this.width + nx);
        }
      }
    }
    return out;
  }

  setTerrain(cell: number, terrainId: number): void {
    if (cell < 0 || cell >= this.map.length) return;
    this.map[cell] = terrainId;
    this.updateFlagCell(cell, terrainId);
  }

  getTerrain(cell: number): number {
    return this.map[cell] ?? TERRAIN_IDS.WALL;
  }

  discover(cell: number): number {
    const cur = this.getTerrain(cell);
    const next = rawDiscoverTerrain(cur);
    if (next !== cur) {
      this.setTerrain(cell, next);
      const trap = this.traps.get(cell);
      if (trap) trap.visible = true;
    }
    return next;
  }

  updateFlagCell(cell: number, terrainId: number): void {
    const f = getTerrainFlags(terrainId);
    this.passable[cell] = (f & TERRAIN_FLAGS.PASSABLE) !== 0 ? 1 : 0;
    this.losBlocking[cell] = (f & TERRAIN_FLAGS.LOS_BLOCKING) !== 0 ? 1 : 0;
    this.flammable[cell] = (f & TERRAIN_FLAGS.FLAMABLE) !== 0 ? 1 : 0;
    this.secret[cell] = (f & TERRAIN_FLAGS.SECRET) !== 0 ? 1 : 0;
    this.solid[cell] = (f & TERRAIN_FLAGS.SOLID) !== 0 ? 1 : 0;
    this.avoid[cell] = (f & TERRAIN_FLAGS.AVOID) !== 0 ? 1 : 0;
    this.water[cell] = (f & TERRAIN_FLAGS.LIQUID) !== 0 ? 1 : 0;
    this.pit[cell] = (f & TERRAIN_FLAGS.PIT) !== 0 ? 1 : 0;
  }

  buildFlagMaps(): void {
    for (let i = 0; i < this.map.length; i++) {
      this.updateFlagCell(i, this.map[i]!);
    }
  }

  /** Returns 3-state tile visibility: `0` unseen, `1` visited/mapped dim, `2` in `heroFOV`. */
  getTileVisState(cell: number): TileVisState {
    if (cell < 0 || cell >= this.map.length) return 0;
    if (this.heroFOV[cell] === 1) return 2;
    if (this.visited[cell] === 1 || this.mapped[cell] === 1) return 1;
    return 0;
  }

  /** Marks all non-wall tiles (and walls adjacent to non-wall tiles) as mapped (Scroll of Magic Mapping). */
  revealMap(): number[] {
    const discovered: number[] = [];
    for (let i = 0; i < this.map.length; i++) {
      const t = this.map[i]!;
      if (t === TERRAIN_IDS.SECRET_DOOR || t === TERRAIN_IDS.SECRET_TRAP) {
        this.discover(i);
        discovered.push(i);
      }
      this.mapped[i] = 1;
    }
    return discovered;
  }

  serialize(): SerializedLevel {
    return {
      depth: this.depth,
      seed: this.seed,
      width: this.width,
      height: this.height,
      feeling: this.feeling,
      viewDistance: this.viewDistance,
      locked: this.locked,
      mobLimit: this.mobLimit,
      entrance: this.entrance,
      exit: this.exit,
      map: Array.from(this.map),
      visited: Array.from(this.visited),
      mapped: Array.from(this.mapped),
      heroFOV: Array.from(this.heroFOV),
      rooms: this.rooms.map((r) => ({ ...r, connectedIds: [...r.connectedIds] })),
      traps: Array.from(this.traps.values()).map((t) => ({ ...t })),
      weakFloorCells: Array.from(this.weakFloorCells).sort((a, b) => a - b),
      pitSpawnCell: this.pitSpawnCell,
      plannedDrops: [...this.plannedDrops],
      plannedMobSpawns: this.plannedMobSpawns.map((m) => ({ ...m })),
      plannedHeaps: this.plannedHeaps.map((h) => ({ ...h, itemTypes: [...h.itemTypes] })),
      ratKingRoom: this.ratKingRoom ? { ...this.ratKingRoom, connectedIds: [...this.ratKingRoom.connectedIds] } : null,
      sadGhostPos: this.sadGhostPos,
    };
  }

  static deserialize(data: SerializedLevel): Level {
    const lvl = new Level({
      depth: data.depth,
      seed: data.seed,
      width: data.width,
      height: data.height,
      feeling: data.feeling,
      mobLimit: data.mobLimit,
    });
    lvl.viewDistance = data.viewDistance;
    lvl.locked = data.locked;
    lvl.entrance = data.entrance;
    lvl.exit = data.exit;
    lvl.map.set(data.map);
    lvl.visited.set(data.visited);
    lvl.mapped.set(data.mapped);
    lvl.heroFOV.set(data.heroFOV);
    lvl.rooms = data.rooms.map((r) => ({ ...r, connectedIds: [...r.connectedIds] }));
    lvl.traps = new Map(data.traps.map((t) => [t.pos, { ...t }]));
    lvl.weakFloorCells = new Set(data.weakFloorCells);
    lvl.pitSpawnCell = data.pitSpawnCell;
    lvl.plannedDrops = [...data.plannedDrops];
    lvl.plannedMobSpawns = data.plannedMobSpawns.map((m) => ({ ...m }));
    lvl.plannedHeaps = data.plannedHeaps.map((h) => ({ ...h, itemTypes: [...h.itemTypes] }));
    lvl.ratKingRoom = data.ratKingRoom
      ? { ...data.ratKingRoom, connectedIds: [...data.ratKingRoom.connectedIds] }
      : null;
    lvl.sadGhostPos = data.sadGhostPos;
    lvl.buildFlagMaps();
    return lvl;
  }
}
