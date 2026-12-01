/**
 * Procedural `SewerBossLevel` (Depth 5 — Goo Boss Arena + Guaranteed Rat King Secret Room).
 *
 * Faithful to SPD v4.0.3:
 *  - Always uses `FigureEightBuilder` (`<= 52×52`)
 *  - Goo boss room with `LOCKED_EXIT` and guaranteed `WATER` tiles for Goo healing
 *  - **Guaranteed `RatKing` secret room** hidden behind a `SECRET_DOOR` with up to 8 chests
 *  - `Feeling` is always `'none'` on boss floors.
 */
import { TERRAIN_IDS } from '@spd/shared';
import { SeededRng, deriveFloorSeed } from '../rng/seeded-rng.ts';
import { buildRoomGraphLevel, type RoomBlueprint } from './builders.ts';
import type { Level } from './level.ts';
import { generatePatch } from './sewer-level.ts';

export function generateSewerBossLevel(runSeed: number): Level {
  const floorSeed = deriveFloorSeed(runSeed, 5, 0);
  const rng = new SeededRng(floorSeed);

  // FigureEight layout: entrance -> standard -> sewer_boss (hub/arena) -> 2–3 standard loop rooms
  const mainLoopRooms: RoomBlueprint[] = [
    { kind: 'sewer_boss' },
    { kind: 'standard' },
    { kind: 'entrance' },
    { kind: 'standard' },
    { kind: 'standard' },
  ];

  // Guaranteed Rat King secret room behind a SECRET_DOOR
  const secretRooms: RoomBlueprint[] = [{ kind: 'rat_king', isSecret: true }];

  const { level } = buildRoomGraphLevel({
    depth: 5,
    seed: floorSeed,
    feeling: 'none',
    builderKind: 'figure_eight',
    mainLoopRooms,
    branchRooms: [],
    secretRooms,
    rng,
    mobLimit: 0, // Boss floor does not spawn wandering trash mobs
  });

  // Light water & grass flavor outside the boss room & Rat King room
  const waterPatch = generatePatch(level.width, level.height, 0.28, 4, rng);
  const grassPatch = generatePatch(level.width, level.height, 0.14, 4, rng);
  for (let i = 0; i < level.length; i++) {
    if (level.getTerrain(i) === TERRAIN_IDS.EMPTY) {
      if (waterPatch[i] === 1) {
        level.setTerrain(i, TERRAIN_IDS.WATER);
      } else if (grassPatch[i] === 1) {
        level.setTerrain(i, TERRAIN_IDS.GRASS);
      }
    }
  }

  // Ensure LOCKED_EXIT is set cleanly
  level.setTerrain(level.exit, TERRAIN_IDS.LOCKED_EXIT);
  level.buildFlagMaps();
  return level;
}
