/**
 * HighGrass & FurrowedGrass trampling mechanics matching SPD v4.0.3 (`levels/features/HighGrass.java`).
 *
 * Exact rules:
 *  - `HIGH_GRASS`:
 *      * Huntress converts to `FURROWED_GRASS` (still blocks LOS, no further drops).
 *      * Other heroes / mobs convert to `GRASS`.
 *      * Drops Dewdrop (`1/6` base; halved to `1/12` on `grass` feeling) and Seed (`1/25` base).
 *  - `FURROWED_GRASS`:
 *      * Huntress leaves it intact (no change, no drops).
 *      * Non-Huntress converts to `GRASS` with NO drops.
 */
import { SOUND_IDS, TERRAIN_IDS } from '@spd/shared';
import type { Level } from '../level/level.ts';
import type { SeededRng } from '../rng/seeded-rng.ts';

const SEWERS_SEEDS: readonly string[] = [
  'seed_sungrass',
  'seed_firebloom',
  'seed_icecap',
  'seed_sorrowmoss',
  'seed_swiftthistle',
  'seed_earthroot',
  'seed_fadeleaf',
  'seed_blindweed',
];

export interface HighGrassTrampleResult {
  readonly trampled: boolean;
  readonly newTerrain: number;
  readonly droppedItems: string[];
  readonly soundId?: string;
}

export function trampleHighGrass(
  level: Level,
  cell: number,
  opts: { isHuntress: boolean; isHero: boolean; rng: SeededRng },
): HighGrassTrampleResult {
  const cur = level.getTerrain(cell);
  if (cur !== TERRAIN_IDS.HIGH_GRASS && cur !== TERRAIN_IDS.FURROWED_GRASS) {
    return { trampled: false, newTerrain: cur, droppedItems: [] };
  }

  if (cur === TERRAIN_IDS.FURROWED_GRASS) {
    if (opts.isHuntress) {
      return { trampled: false, newTerrain: TERRAIN_IDS.FURROWED_GRASS, droppedItems: [] };
    }
    level.setTerrain(cell, TERRAIN_IDS.GRASS);
    return { trampled: true, newTerrain: TERRAIN_IDS.GRASS, droppedItems: [], soundId: SOUND_IDS.TRAMPLE };
  }

  // HIGH_GRASS
  const nextTerrain = opts.isHuntress ? TERRAIN_IDS.FURROWED_GRASS : TERRAIN_IDS.GRASS;
  level.setTerrain(cell, nextTerrain);

  const droppedItems: string[] = [];
  if (opts.isHero) {
    const dewChance = level.feeling === 'grass' ? 1 / 12 : 1 / 6;
    if (opts.rng.chance(dewChance)) {
      droppedItems.push('dewdrop');
    }
    if (opts.rng.chance(1 / 25)) {
      droppedItems.push(opts.rng.oneOf(SEWERS_SEEDS));
    }
  }

  return {
    trampled: true,
    newTerrain: nextTerrain,
    droppedItems,
    soundId: SOUND_IDS.TRAMPLE,
  };
}
