/**
 * Door mechanics matching SPD v4.0.3 (`levels/features/Door.java`).
 *
 * Key SPD invariants:
 *  - `Door.enter`: `DOOR` -> `OPEN_DOOR`, emits `spd.door_open` SFX.
 *  - `Door.leave`: `OPEN_DOOR` -> `DOOR` **ONLY** if NO `Heap` (dropped item) and NO other `Char`
 *    remains on the tile (propping a door open with an item is an intentional SPD tactic!).
 */
import { SOUND_IDS, TERRAIN_IDS } from '@spd/shared';
import type { Level } from '../level/level.ts';

export interface DoorTransitionResult {
  readonly changed: boolean;
  readonly open: boolean;
  readonly soundId?: string;
}

export function enterDoor(level: Level, cell: number): DoorTransitionResult {
  if (level.getTerrain(cell) !== TERRAIN_IDS.DOOR) {
    return { changed: false, open: level.getTerrain(cell) === TERRAIN_IDS.OPEN_DOOR };
  }
  level.setTerrain(cell, TERRAIN_IDS.OPEN_DOOR);
  return { changed: true, open: true, soundId: SOUND_IDS.DOOR_OPEN };
}

export function leaveDoor(
  level: Level,
  cell: number,
  opts: { hasHeapOnCell: boolean; remainingCharsOnCell: number },
): DoorTransitionResult {
  if (level.getTerrain(cell) !== TERRAIN_IDS.OPEN_DOOR) {
    return { changed: false, open: false };
  }
  if (opts.hasHeapOnCell || opts.remainingCharsOnCell > 0) {
    // Propped open by dropped item heap or another character!
    return { changed: false, open: true };
  }
  level.setTerrain(cell, TERRAIN_IDS.DOOR);
  return { changed: true, open: false };
}

export type RequiredKeyKind = 'iron' | 'crystal' | 'worn';

export function getRequiredKeyForTerrain(terrainId: number): RequiredKeyKind | null {
  if (terrainId === TERRAIN_IDS.LOCKED_DOOR) return 'iron';
  if (terrainId === TERRAIN_IDS.CRYSTAL_DOOR) return 'crystal';
  if (terrainId === TERRAIN_IDS.LOCKED_EXIT) return 'worn';
  return null;
}

export function unlockTerrain(level: Level, cell: number): { unlocked: boolean; newTerrain: number; soundId?: string } {
  const cur = level.getTerrain(cell);
  if (cur === TERRAIN_IDS.LOCKED_DOOR || cur === TERRAIN_IDS.CRYSTAL_DOOR) {
    level.setTerrain(cell, TERRAIN_IDS.DOOR);
    return { unlocked: true, newTerrain: TERRAIN_IDS.DOOR, soundId: SOUND_IDS.UNLOCK };
  }
  if (cur === TERRAIN_IDS.LOCKED_EXIT) {
    level.setTerrain(cell, TERRAIN_IDS.UNLOCKED_EXIT);
    return { unlocked: true, newTerrain: TERRAIN_IDS.UNLOCKED_EXIT, soundId: SOUND_IDS.UNLOCK };
  }
  return { unlocked: false, newTerrain: cur };
}
