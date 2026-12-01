/**
 * 40 SPD v4.0.3 Terrains + 8 Semantic Flag Predicates built directly on `@spd/shared`.
 * Pure TypeScript — ZERO `@minecraft/*` imports.
 */
import {
  TERRAIN_FLAGS,
  TERRAIN_FLAG_TABLE,
  TERRAIN_IDS,
  discoverTerrain,
  getTerrainFlags,
  type TerrainId,
} from '@spd/shared';

export {
  TERRAIN_FLAGS,
  TERRAIN_FLAG_TABLE,
  TERRAIN_IDS,
  discoverTerrain,
  getTerrainFlags,
  type TerrainId,
};

export function isPassable(terrainId: number): boolean {
  return (getTerrainFlags(terrainId) & TERRAIN_FLAGS.PASSABLE) !== 0;
}

export function isLosBlocking(terrainId: number): boolean {
  return (getTerrainFlags(terrainId) & TERRAIN_FLAGS.LOS_BLOCKING) !== 0;
}

export function isFlammable(terrainId: number): boolean {
  return (getTerrainFlags(terrainId) & TERRAIN_FLAGS.FLAMABLE) !== 0;
}

export function isSecret(terrainId: number): boolean {
  return (getTerrainFlags(terrainId) & TERRAIN_FLAGS.SECRET) !== 0;
}

export function isSolid(terrainId: number): boolean {
  return (getTerrainFlags(terrainId) & TERRAIN_FLAGS.SOLID) !== 0;
}

export function isAvoid(terrainId: number): boolean {
  return (getTerrainFlags(terrainId) & TERRAIN_FLAGS.AVOID) !== 0;
}

export function isLiquid(terrainId: number): boolean {
  return (getTerrainFlags(terrainId) & TERRAIN_FLAGS.LIQUID) !== 0;
}

export function isPit(terrainId: number): boolean {
  return (getTerrainFlags(terrainId) & TERRAIN_FLAGS.PIT) !== 0;
}

/** True for tiles a walking (non-flying) character can step onto (passable or avoid-without-pit/solid like visible trap/well; closed DOOR is passable+solid and auto-opens!). */
export function isWalkableTerrain(terrainId: number): boolean {
  if (isPassable(terrainId)) return true;
  if (terrainId === TERRAIN_IDS.TRAP || terrainId === TERRAIN_IDS.WELL) return true;
  return false;
}

/** True if a closed or open traversable door (not locked). */
export function isOpenableDoor(terrainId: number): boolean {
  return terrainId === TERRAIN_IDS.DOOR || terrainId === TERRAIN_IDS.OPEN_DOOR;
}

/** True if any locked barrier requiring a key. */
export function isLockedTerrain(terrainId: number): boolean {
  return (
    terrainId === TERRAIN_IDS.LOCKED_DOOR ||
    terrainId === TERRAIN_IDS.CRYSTAL_DOOR ||
    terrainId === TERRAIN_IDS.LOCKED_EXIT
  );
}

/** True if terrain is an entrance staircase (ascending). */
export function isEntranceTerrain(terrainId: number): boolean {
  return terrainId === TERRAIN_IDS.ENTRANCE || terrainId === TERRAIN_IDS.ENTRANCE_SP;
}

/** True if terrain is an unlocked exit staircase (descending). */
export function isExitTerrain(terrainId: number): boolean {
  return terrainId === TERRAIN_IDS.EXIT || terrainId === TERRAIN_IDS.UNLOCKED_EXIT;
}

/** Localization title & description keys for `WndInfoCell` inspection. */
export function getTerrainInfoKeys(terrainId: number): { titleKey: string; descKey: string } {
  switch (terrainId) {
    case TERRAIN_IDS.CHASM:
      return { titleKey: 'levels.level.chasm_name', descKey: 'levels.level.chasm_desc' };
    case TERRAIN_IDS.EMPTY:
    case TERRAIN_IDS.EMPTY_SP:
    case TERRAIN_IDS.EMPTY_DECO:
      return { titleKey: 'levels.sewerlevel.tile_desc_empty', descKey: 'levels.sewerlevel.tile_desc_empty' };
    case TERRAIN_IDS.GRASS:
      return { titleKey: 'levels.level.grass_name', descKey: 'levels.level.grass_desc' };
    case TERRAIN_IDS.HIGH_GRASS:
      return { titleKey: 'levels.level.high_grass_name', descKey: 'levels.level.high_grass_desc' };
    case TERRAIN_IDS.FURROWED_GRASS:
      return { titleKey: 'levels.level.furrowed_grass_name', descKey: 'levels.level.furrowed_grass_desc' };
    case TERRAIN_IDS.WALL:
    case TERRAIN_IDS.WALL_DECO:
    case TERRAIN_IDS.SECRET_DOOR:
      return { titleKey: 'levels.level.wall_name', descKey: 'levels.level.wall_desc' };
    case TERRAIN_IDS.DOOR:
      return { titleKey: 'levels.level.door_name', descKey: 'levels.level.door_desc' };
    case TERRAIN_IDS.OPEN_DOOR:
      return { titleKey: 'levels.level.open_door_name', descKey: 'levels.level.open_door_desc' };
    case TERRAIN_IDS.LOCKED_DOOR:
      return { titleKey: 'levels.level.locked_door_name', descKey: 'levels.level.locked_door_desc' };
    case TERRAIN_IDS.CRYSTAL_DOOR:
      return { titleKey: 'levels.level.crystal_door_name', descKey: 'levels.level.crystal_door_desc' };
    case TERRAIN_IDS.ENTRANCE:
    case TERRAIN_IDS.ENTRANCE_SP:
      return { titleKey: 'levels.level.entrance_name', descKey: 'levels.level.entrance_desc' };
    case TERRAIN_IDS.EXIT:
    case TERRAIN_IDS.UNLOCKED_EXIT:
      return { titleKey: 'levels.level.exit_name', descKey: 'levels.level.exit_desc' };
    case TERRAIN_IDS.LOCKED_EXIT:
      return { titleKey: 'levels.level.locked_exit_name', descKey: 'levels.level.locked_exit_desc' };
    case TERRAIN_IDS.WATER:
      return { titleKey: 'levels.sewerlevel.tile_name_water', descKey: 'levels.sewerlevel.tile_desc_water' };
    case TERRAIN_IDS.TRAP:
      return { titleKey: 'levels.traps.trap.name', descKey: 'levels.traps.trap.desc' };
    case TERRAIN_IDS.INACTIVE_TRAP:
      return { titleKey: 'levels.level.inactive_trap_name', descKey: 'levels.level.inactive_trap_desc' };
    case TERRAIN_IDS.BARRICADE:
      return { titleKey: 'levels.level.barricade_name', descKey: 'levels.level.barricade_desc' };
    case TERRAIN_IDS.BOOKSHELF:
      return { titleKey: 'levels.level.bookshelf_name', descKey: 'levels.level.bookshelf_desc' };
    case TERRAIN_IDS.ALCHEMY:
      return { titleKey: 'levels.level.alchemy_name', descKey: 'levels.level.alchemy_desc' };
    case TERRAIN_IDS.PEDESTAL:
      return { titleKey: 'levels.level.pedestal_name', descKey: 'levels.level.pedestal_desc' };
    case TERRAIN_IDS.STATUE:
    case TERRAIN_IDS.STATUE_SP:
      return { titleKey: 'levels.level.statue_name', descKey: 'levels.level.statue_desc' };
    case TERRAIN_IDS.WELL:
      return { titleKey: 'levels.level.well_name', descKey: 'levels.level.well_desc' };
    case TERRAIN_IDS.EMPTY_WELL:
      return { titleKey: 'levels.level.empty_well_name', descKey: 'levels.level.empty_well_desc' };
    default:
      return { titleKey: 'levels.level.default_name', descKey: 'levels.level.default_desc' };
  }
}
