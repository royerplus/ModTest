/**
 * F14 — `DoorSync`: Hinged 3D `spd:door_entity` lifecycle & collision-swap manager.
 *
 * Keeps a `spd:door_entity` synchronized at every doorway tile (`DOOR`, `OPEN_DOOR`,
 * `LOCKED_DOOR`, `CRYSTAL_DOOR`, `HERO_LKD_DR`) in the active arena:
 *  - Fires `entity.triggerEvent('spd:open_door' | 'spd:close_door')` AND sets
 *    `spd:door_open` so open doors swap to pass-through `spd:door_open_hit`
 *    (`minecraft:cannot_be_attacked` + 0.01 hitbox) and NEVER block melee surprise attacks!
 *  - Syncs `spd:door_locked`, `spd:variant` (`0=wood, 1=locked, 2=crystal`), and
 *    per-player `spd:in_fov` overrides.
 */

import {
  ENTITY_IDS,
  ENTITY_PROPERTY_IDS,
  TERRAIN_IDS,
  tileToWorldCenter,
  type GridPos,
  type TileSnapshot,
  type Vec3,
} from '@spd/shared';
import type {
  BedrockDimensionLike,
  BedrockEntityLike,
  BedrockPlayerLike,
  BedrockRuntime,
} from '../runtime/bedrock-types.ts';
import { resolveDoorDirection, type LevelGridContext } from './block-mapper.ts';

export const DOOR_EVENTS = {
  OPEN: 'spd:open_door',
  CLOSE: 'spd:close_door',
} as const;

export function isDoorTerrain(terrain: number): boolean {
  return (
    terrain === TERRAIN_IDS.DOOR ||
    terrain === TERRAIN_IDS.OPEN_DOOR ||
    terrain === TERRAIN_IDS.LOCKED_DOOR ||
    terrain === TERRAIN_IDS.CRYSTAL_DOOR ||
    terrain === TERRAIN_IDS.HERO_LKD_DR
  );
}

interface TrackedDoor {
  readonly key: string;
  readonly pos: GridPos;
  readonly entity: BedrockEntityLike;
  open: boolean;
  locked: boolean;
  variant: number;
  inFov: boolean;
}

export class DoorSync {
  private readonly runtime: BedrockRuntime;
  private _dimension?: BedrockDimensionLike;
  private readonly doors = new Map<string, TrackedDoor>();

  constructor(runtime: BedrockRuntime, dimension?: BedrockDimensionLike) {
    this.runtime = runtime;
    this._dimension = dimension;
  }

  private get dimension(): BedrockDimensionLike {
    this._dimension ??= this.runtime.world.getDimension('overworld');
    return this._dimension;
  }

  private static posKey(pos: GridPos): string {
    return `${pos.x},${pos.y}`;
  }

  getDoorCount(): number {
    return this.doors.size;
  }

  getDoorEntity(pos: GridPos): BedrockEntityLike | undefined {
    const entry = this.doors.get(DoorSync.posKey(pos));
    return entry && entry.entity.isValid ? entry.entity : undefined;
  }

  /**
   * Rebuilds all door entities for a freshly rendered floor.
   */
  syncFullLevel(
    arenaOrigin: Vec3,
    width: number,
    height: number,
    tiles: ReadonlyArray<TileSnapshot>,
    players: ReadonlyArray<BedrockPlayerLike> = this.runtime.world.getAllPlayers(),
  ): number {
    this.clear();

    const grid = new Int32Array(width * height);
    grid.fill(TERRAIN_IDS.WALL);
    for (const tile of tiles) {
      if (tile.pos.x >= 0 && tile.pos.x < width && tile.pos.y >= 0 && tile.pos.y < height) {
        grid[tile.pos.y * width + tile.pos.x] = tile.terrain;
      }
    }
    const ctx: LevelGridContext = {
      width,
      height,
      getTerrain: (tx, ty) =>
        tx >= 0 && ty >= 0 && tx < width && ty < height
          ? (grid[ty * width + tx] ?? TERRAIN_IDS.WALL)
          : TERRAIN_IDS.WALL,
    };

    for (const tile of tiles) {
      if (isDoorTerrain(tile.terrain)) {
        this.upsertDoor(arenaOrigin, tile.pos, tile.terrain, tile.vis > 0, ctx, players);
      }
    }
    return this.doors.size;
  }

  /**
   * Handles a `tile_updated` event (e.g., `SECRET_DOOR → DOOR`, `LOCKED_DOOR → DOOR`,
   * `DOOR → OPEN_DOOR`, or door burned down to `EMBERS`).
   */
  syncTile(
    arenaOrigin: Vec3,
    pos: GridPos,
    terrain: number,
    inFov: boolean,
    ctx?: LevelGridContext,
    players: ReadonlyArray<BedrockPlayerLike> = this.runtime.world.getAllPlayers(),
  ): void {
    if (!isDoorTerrain(terrain)) {
      this.removeDoor(pos);
      return;
    }
    this.upsertDoor(arenaOrigin, pos, terrain, inFov, ctx, players);
  }

  /**
   * Handles a `door_toggled` domain event (`open: true | false`), firing the Bedrock
   * component-group swap event so open doors never block melee hits.
   */
  setDoorOpen(pos: GridPos, open: boolean): boolean {
    const entry = this.doors.get(DoorSync.posKey(pos));
    if (!entry || !entry.entity.isValid) return false;
    if (entry.open === open) return true;

    entry.open = open;
    entry.entity.triggerEvent(open ? DOOR_EVENTS.OPEN : DOOR_EVENTS.CLOSE);
    entry.entity.setProperty(ENTITY_PROPERTY_IDS.DOOR_OPEN, open);
    return true;
  }

  /**
   * Updates per-player FOV visibility overrides for doors whose tile visibility changed.
   */
  updateDoorVisibility(
    changedTiles: ReadonlyArray<TileSnapshot>,
    players: ReadonlyArray<BedrockPlayerLike> = this.runtime.world.getAllPlayers(),
  ): void {
    for (const tile of changedTiles) {
      const entry = this.doors.get(DoorSync.posKey(tile.pos));
      if (!entry || !entry.entity.isValid) continue;
      // Explored (`vis >= 1`) doors remain visible in dim memory; unseen (`vis === 0`) are hidden.
      const visible = tile.vis > 0;
      if (entry.inFov !== visible) {
        entry.inFov = visible;
        entry.entity.setProperty(ENTITY_PROPERTY_IDS.IN_FOV, visible);
      }
      for (const player of players) {
        try {
          player.setPropertyOverrideForEntity(entry.entity, ENTITY_PROPERTY_IDS.IN_FOV, visible);
        } catch {
          // ignore invalid player/entity during teardown
        }
      }
    }
  }

  removeDoor(pos: GridPos): boolean {
    const key = DoorSync.posKey(pos);
    const existing = this.doors.get(key);
    if (!existing) return false;
    this.doors.delete(key);
    try {
      if (existing.entity.isValid) existing.entity.remove();
    } catch {
      // ignore already removed
    }
    return true;
  }

  clear(): void {
    for (const entry of this.doors.values()) {
      try {
        if (entry.entity.isValid) entry.entity.remove();
      } catch {
        // ignore already removed
      }
    }
    this.doors.clear();
  }

  private upsertDoor(
    arenaOrigin: Vec3,
    pos: GridPos,
    terrain: number,
    visible: boolean,
    ctx: LevelGridContext | undefined,
    players: ReadonlyArray<BedrockPlayerLike>,
  ): void {
    const key = DoorSync.posKey(pos);
    const open = terrain === TERRAIN_IDS.OPEN_DOOR;
    const locked =
      terrain === TERRAIN_IDS.LOCKED_DOOR ||
      terrain === TERRAIN_IDS.CRYSTAL_DOOR ||
      terrain === TERRAIN_IDS.HERO_LKD_DR;
    const variant =
      terrain === TERRAIN_IDS.CRYSTAL_DOOR
        ? 2
        : terrain === TERRAIN_IDS.LOCKED_DOOR || terrain === TERRAIN_IDS.HERO_LKD_DR
          ? 1
          : 0;

    let entry = this.doors.get(key);
    if (!entry || !entry.entity.isValid) {
      const center = tileToWorldCenter(arenaOrigin, pos.x, pos.y);
      const ent = this.dimension.spawnEntity(ENTITY_IDS.DOOR_ENTITY, center);
      const dir = resolveDoorDirection(pos.x, pos.y, ctx);
      ent.setRotation({ x: 0, y: dir === 'east' ? 90 : 0 });
      ent.triggerEvent(open ? DOOR_EVENTS.OPEN : DOOR_EVENTS.CLOSE);
      ent.setProperty(ENTITY_PROPERTY_IDS.DOOR_OPEN, open);
      ent.setProperty(ENTITY_PROPERTY_IDS.DOOR_LOCKED, locked);
      ent.setProperty(ENTITY_PROPERTY_IDS.VARIANT, variant);
      ent.setProperty(ENTITY_PROPERTY_IDS.IN_FOV, visible);

      entry = { key, pos: { ...pos }, entity: ent, open, locked, variant, inFov: visible };
      this.doors.set(key, entry);
    } else {
      if (entry.open !== open) {
        entry.open = open;
        entry.entity.triggerEvent(open ? DOOR_EVENTS.OPEN : DOOR_EVENTS.CLOSE);
        entry.entity.setProperty(ENTITY_PROPERTY_IDS.DOOR_OPEN, open);
      }
      if (entry.locked !== locked) {
        entry.locked = locked;
        entry.entity.setProperty(ENTITY_PROPERTY_IDS.DOOR_LOCKED, locked);
      }
      if (entry.variant !== variant) {
        entry.variant = variant;
        entry.entity.setProperty(ENTITY_PROPERTY_IDS.VARIANT, variant);
      }
      if (entry.inFov !== visible) {
        entry.inFov = visible;
        entry.entity.setProperty(ENTITY_PROPERTY_IDS.IN_FOV, visible);
      }
    }

    for (const player of players) {
      try {
        player.setPropertyOverrideForEntity(entry.entity, ENTITY_PROPERTY_IDS.IN_FOV, visible);
      } catch {
        // ignore invalid entity/player
      }
    }
  }
}
