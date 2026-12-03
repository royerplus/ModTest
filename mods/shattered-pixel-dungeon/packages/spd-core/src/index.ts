/**
 * `@spd/spd-core` — Pure deterministic Shattered Pixel Dungeon v4.0.3 core engine.
 * ZERO `@minecraft/*` imports (runtime or type).
 */
export * from './rng/seeded-rng.ts';
export * from './level/index.ts';
export * from './mechanics/index.ts';
export * from './items/index.ts';
export * from './actors/index.ts';
export * from './combat/combat.ts';
export * from './dungeon/dungeon.ts';
export * from './engine/game-session.ts';

// Grouped namespaces matching M2_SCOPE.md public barrel exports
import * as Combat from './combat/combat.ts';
import * as Bestiary from './actors/bestiary.ts';
import * as Items from './items/index.ts';
import * as ShadowCaster from './mechanics/shadow-caster.ts';
import * as PathFinder from './mechanics/pathfinder.ts';
import * as Ballistica from './mechanics/ballistica.ts';
import * as SewerLevel from './level/sewer-level.ts';
import * as SewerBossLevel from './level/sewer-boss-level.ts';

export {
  Ballistica,
  Bestiary,
  Combat,
  Items,
  PathFinder,
  SewerBossLevel,
  SewerLevel,
  ShadowCaster,
};
