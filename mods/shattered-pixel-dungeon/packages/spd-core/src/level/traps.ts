/**
 * Sewers Trap definitions & trigger logic matching SPD v4.0.3 (`levels/traps/`).
 * Pure TypeScript — ZERO `@minecraft/*` imports.
 */
import type { SeededRng } from '../rng/seeded-rng.ts';

export type SewersTrapType =
  | 'worn_dart'
  | 'ooze'
  | 'toxic'
  | 'chilling'
  | 'flock'
  | 'alarm'
  | 'shocking'
  | 'teleportation'
  | 'gripping'
  | 'gateway'
  | 'burning';

export interface TrapInstance {
  readonly type: SewersTrapType;
  pos: number;
  visible: boolean;
  active: boolean;
  readonly reusable: boolean;
}

export const SEWERS_TRAP_POOL: ReadonlyArray<{ readonly type: SewersTrapType; readonly weight: number }> = [
  { type: 'worn_dart', weight: 4 },
  { type: 'ooze', weight: 4 },
  { type: 'chilling', weight: 4 },
  { type: 'shocking', weight: 4 },
  { type: 'toxic', weight: 3 },
  { type: 'burning', weight: 3 },
  { type: 'alarm', weight: 2 },
  { type: 'flock', weight: 2 },
  { type: 'teleportation', weight: 2 },
  { type: 'gripping', weight: 2 },
  { type: 'gateway', weight: 1 },
];

export function rollSewersTrapType(rng: SeededRng): SewersTrapType {
  const idx = rng.chances(SEWERS_TRAP_POOL.map((t) => t.weight));
  return (SEWERS_TRAP_POOL[idx] ?? SEWERS_TRAP_POOL[0])!.type;
}

export function createTrap(type: SewersTrapType, pos: number, visible: boolean): TrapInstance {
  return {
    type,
    pos,
    visible,
    active: true,
    reusable: type === 'gateway',
  };
}

export interface TrapTriggerOutcome {
  readonly damage: number;
  readonly buffId?: string;
  readonly buffTurns?: number;
  readonly gasType?: 'toxic_gas' | 'stench_gas';
  readonly gasVolume?: number;
  readonly alertMobs?: boolean;
  readonly teleportTarget?: boolean;
  readonly soundId: string;
}

/** Computes exact Sewers trap damage & side effects scaled to `depth`. */
export function evaluateTrapEffect(trap: TrapInstance, depth: number, rng: SeededRng): TrapTriggerOutcome {
  switch (trap.type) {
    case 'worn_dart':
      return { damage: rng.normalIntRange(1 + depth, 4 + depth), soundId: 'spd.hit_arrow' };
    case 'ooze':
      return { damage: 0, buffId: 'ooze', buffTurns: 20, soundId: 'spd.water' };
    case 'toxic':
      return { damage: 0, gasType: 'toxic_gas', gasVolume: 40 + 10 * depth, soundId: 'spd.gas' };
    case 'chilling':
      return { damage: rng.normalIntRange(2, 4 + depth), buffId: 'chill', buffTurns: 10, soundId: 'spd.shatter' };
    case 'burning':
      return { damage: rng.normalIntRange(2, 5 + depth), buffId: 'burning', buffTurns: 8, soundId: 'spd.burning' };
    case 'shocking':
      return { damage: rng.normalIntRange(3, 6 + depth), soundId: 'spd.lightning' };
    case 'gripping':
      return { damage: rng.normalIntRange(2, 4 + depth), buffId: 'bleeding', buffTurns: 6, soundId: 'spd.trap' };
    case 'alarm':
      return { damage: 0, alertMobs: true, soundId: 'spd.alert' };
    case 'teleportation':
    case 'gateway':
      return { damage: 0, teleportTarget: true, soundId: 'spd.teleport' };
    case 'flock':
      return { damage: 0, soundId: 'spd.sheep' };
  }
}
