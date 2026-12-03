/**
 * Chasm jump confirmation, WeakFloor->PitRoom flag, and exact SPD v4.0.3 landing damage math
 * (`levels/features/Chasm.java`).
 */
import type { Level } from '../level/level.ts';
import type { SeededRng } from '../rng/seeded-rng.ts';

export interface ChasmJumpCheck {
  readonly requiresConfirmation: boolean;
  readonly fallIntoPit: boolean;
}

/**
 * Stepping onto a `CHASM` cell requires explicit `WndOptions` confirmation (with `0.2s` guard)
 * whenever `!flying` OR `Levitation` is expiring within the current move turn.
 */
export function evaluateChasmStep(
  level: Level,
  targetCell: number,
  opts: { flying: boolean; levitationTurnsRemaining: number; moveDelay?: number },
): ChasmJumpCheck {
  const moveDelay = opts.moveDelay ?? 1.0;
  const levitationExpiring = opts.flying && opts.levitationTurnsRemaining > 0 && opts.levitationTurnsRemaining <= moveDelay;
  const requiresConfirmation = !opts.flying || levitationExpiring;
  const fallIntoPit = level.weakFloorCells.has(targetCell);
  return { requiresConfirmation, fallIntoPit };
}

export interface ChasmLandingResult {
  readonly featherFallProtected: boolean;
  readonly upfrontDamage: number;
  readonly bleedingAmount: number;
  readonly crippleTurns: number;
  readonly shakeIntensity: number;
}

/**
 * Exact SPD v4.0.3 `Chasm.heroLand()` math:
 *  - If `hasFeatherFall`: 0 damage, 0 bleeding, 0 cripple (consumes Feather Fall buff).
 *  - Otherwise:
 *      * upfrontDamage = `max(floor(hp / 2), normalIntRange(floor(hp / 2), floor(maxHp / 4)))`
 *        (capped >= 1 when hp > 0 so jumping always hurts)
 *      * bleedingAmount = `round(maxHp / (6 + 6 * (hp / maxHp)))`
 *      * crippleTurns = 10
 *      * screen shake intensity = 4.
 */
export function computeChasmLanding(opts: {
  hp: number;
  maxHp: number;
  hasFeatherFall: boolean;
  rng: SeededRng;
}): ChasmLandingResult {
  if (opts.hasFeatherFall) {
    return {
      featherFallProtected: true,
      upfrontDamage: 0,
      bleedingAmount: 0,
      crippleTurns: 0,
      shakeIntensity: 0,
    };
  }

  const hp = Math.max(1, Math.floor(opts.hp));
  const maxHp = Math.max(1, Math.floor(opts.maxHp));
  const halfHp = Math.floor(hp / 2);
  const quarterMax = Math.floor(maxHp / 4);
  const roll = opts.rng.normalIntRange(Math.min(halfHp, quarterMax), Math.max(halfHp, quarterMax));
  const upfrontDamage = Math.max(1, Math.max(halfHp, roll));
  const hpRatio = Math.max(0, Math.min(1, hp / maxHp));
  const bleedingAmount = Math.max(1, Math.round(maxHp / (6 + 6 * hpRatio)));

  return {
    featherFallProtected: false,
    upfrontDamage,
    bleedingAmount,
    crippleTurns: 10,
    shakeIntensity: 4,
  };
}
