/**
 * Authoritative Combat Math matching SPD v4.0.3 (`actors/Char.java`, `Slime.java`, `FloatingText.java`).
 *
 * Key SPD invariants:
 *  - `Char.hit()`: **`INFINITE_EVASION` is checked BEFORE `INFINITE_ACCURACY`**!
 *  - Surprise attack (`surprisedBy`): sets defender `defenseSkill = 0` (guaranteed hit unless `INFINITE_EVASION`).
 *  - `Slime` / `CausticSlime` damage compression: incoming `dmg >= 5` compressed to
 *    `4 + floor((sqrt(8 * (d - 4) + 1) - 1) / 2)` -> `4->4, 5->5, 7->6, 10->7, 14->8, 19->9, 25->10`!
 *  - Emits typed `FloatingText` descriptors (`5` colors + exact `FLOATING_TEXT_ICON_IDS`) and weapon SFX IDs.
 */
import {
  FLOATING_TEXT_ICON_IDS,
  SOUND_IDS,
  type FloatingTextColor,
  type GridPos,
} from '@spd/shared';
import type { SeededRng } from '../rng/seeded-rng.ts';

export const INFINITE_ACCURACY = 1_000_000 as const;
export const INFINITE_EVASION = 1_000_000 as const;

export interface HitCheckInput {
  readonly attackSkill: number;
  readonly defenseSkill: number;
  readonly accMulti?: number;
  readonly magic?: boolean;
  readonly attackerBlessed?: boolean;
  readonly defenderBlessed?: boolean;
  readonly isSurprise?: boolean;
  readonly rng: SeededRng;
}

export interface HitCheckResult {
  readonly hit: boolean;
  readonly reason: 'hit' | 'surprise' | 'parried' | 'dodged';
}

/**
 * Exact SPD `Char.hit(attacker, defender, accMulti, magic)`:
 *  1. `defenseSkill >= INFINITE_EVASION` -> ALWAYS misses (`parried`), checked **BEFORE** `INFINITE_ACCURACY`!
 *  2. `attackSkill >= INFINITE_ACCURACY` -> ALWAYS hits!
 *  3. Surprise attack -> sets effective `defStat = 0` -> ALWAYS hits!
 *  4. Otherwise `acuRoll = rng.float() * acuStat * accMulti`, `defRoll = rng.float() * defStat`;
 *     hits iff `acuRoll >= defRoll`.
 */
export function resolveHitCheck(input: HitCheckInput): HitCheckResult {
  // CRITICAL SPD ORDERING: INFINITE_EVASION checked FIRST!
  if (input.defenseSkill >= INFINITE_EVASION) {
    return { hit: false, reason: 'parried' };
  }
  if (input.attackSkill >= INFINITE_ACCURACY) {
    return { hit: true, reason: input.isSurprise ? 'surprise' : 'hit' };
  }
  if (input.isSurprise) {
    return { hit: true, reason: 'surprise' };
  }

  let acuStat = Math.max(0, input.attackSkill);
  let defStat = Math.max(0, input.defenseSkill);
  if (input.attackerBlessed) acuStat *= 1.25;
  if (input.defenderBlessed) defStat *= 1.25;

  const mult = input.accMulti ?? (input.magic ? 2.0 : 1.0);
  const acuRoll = input.rng.float() * acuStat * mult;
  const defRoll = input.rng.float() * defStat;

  if (acuRoll >= defRoll) {
    return { hit: true, reason: 'hit' };
  }
  return { hit: false, reason: 'dodged' };
}

/**
 * Exact SPD v4.0.3 `Slime.damage()` compression formula:
 *   `dmg >= 5` -> `4 + Math.floor((Math.sqrt(8 * (dmg - 4) + 1) - 1) / 2)`
 * Exact verified points: `4->4, 5->5, 6->5, 7->6, 10->7, 14->8, 19->9, 25->10`.
 */
export function compressSlimeDamage(rawDamage: number): number {
  const d = Math.max(0, Math.round(rawDamage));
  if (d < 5) return d;
  return 4 + Math.floor((Math.sqrt(8 * (d - 4) + 1) - 1) / 2);
}

export interface CombatAttackInput {
  readonly attackSkill: number;
  readonly defenseSkill: number;
  readonly rawDamage: number;
  readonly drRoll: number;
  readonly isSurprise?: boolean;
  readonly isMagic?: boolean;
  readonly bypassArmor?: boolean;
  readonly dmgMulti?: number;
  readonly dmgBonus?: number;
  readonly attackerWeak?: boolean;
  readonly attackerBlessed?: boolean;
  readonly defenderBlessed?: boolean;
  readonly isTargetSlime?: boolean;
  readonly weaponHitSound?: string;
  readonly rng: SeededRng;
}

export interface CombatFloatingText {
  readonly text: string;
  readonly color: FloatingTextColor;
  readonly iconId: number;
}

export interface CombatAttackResult {
  readonly hit: boolean;
  readonly isSurprise: boolean;
  readonly parried: boolean;
  readonly effectiveDamage: number;
  readonly soundId: string;
  readonly floatingText: CombatFloatingText;
}

/** Full SPD `Char.attack()` resolution returning effective damage, SFX ID, and FloatingText payload. */
export function resolveAttack(input: CombatAttackInput): CombatAttackResult {
  const hitCheck = resolveHitCheck({
    attackSkill: input.attackSkill,
    defenseSkill: input.defenseSkill,
    magic: input.isMagic,
    attackerBlessed: input.attackerBlessed,
    defenderBlessed: input.defenderBlessed,
    isSurprise: input.isSurprise,
    rng: input.rng,
  });

  if (!hitCheck.hit) {
    const parried = hitCheck.reason === 'parried';
    return {
      hit: false,
      isSurprise: false,
      parried,
      effectiveDamage: 0,
      soundId: parried ? SOUND_IDS.HIT_PARRY : SOUND_IDS.MISS,
      floatingText: {
        text: parried ? 'PARRIED' : 'DODGED',
        color: 'neutral',
        iconId: parried ? FLOATING_TEXT_ICON_IDS.MISS_DEF : FLOATING_TEXT_ICON_IDS.MISS_EVA,
      },
    };
  }

  let dmg = input.rawDamage * (input.dmgMulti ?? 1.0) + (input.dmgBonus ?? 0);
  if (input.attackerWeak) {
    dmg *= 0.67;
  }
  let effective = Math.round(dmg);
  if (!input.isMagic && !input.bypassArmor) {
    effective = Math.max(0, effective - Math.max(0, Math.round(input.drRoll)));
  } else {
    effective = Math.max(0, effective);
  }

  if (input.isTargetSlime) {
    effective = compressSlimeDamage(effective);
  }

  const isSurprise = hitCheck.reason === 'surprise';
  const soundId =
    effective === 0
      ? SOUND_IDS.HIT_PARRY
      : input.isMagic
        ? SOUND_IDS.HIT_MAGIC
        : input.weaponHitSound ?? SOUND_IDS.HIT;

  const iconId = input.isMagic
    ? FLOATING_TEXT_ICON_IDS.MAGIC_DMG
    : isSurprise
      ? FLOATING_TEXT_ICON_IDS.HIT_SUPR
      : input.bypassArmor
        ? FLOATING_TEXT_ICON_IDS.PHYS_DMG_NO_BLOCK
        : FLOATING_TEXT_ICON_IDS.PHYS_DMG;

  return {
    hit: true,
    isSurprise,
    parried: false,
    effectiveDamage: effective,
    soundId,
    floatingText: {
      text: String(effective),
      color: effective === 0 ? 'neutral' : 'negative',
      iconId,
    },
  };
}

export function buildFloatingTextEvent(
  pos: GridPos,
  text: string,
  color: FloatingTextColor,
  iconId: number = FLOATING_TEXT_ICON_IDS.NO_ICON,
) {
  return {
    type: 'floating_text' as const,
    pos,
    text,
    color,
    iconId,
  };
}
