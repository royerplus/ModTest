/**
 * Complete Sewers Bestiary (ALL 14 Enemies + 2 NPCs + Goo Boss) with exact SPD v4.0.3
 * stats, special combat/split/parry/gas/kiting/pump-up mechanics, and loot tables.
 */
import { ENTITY_IDS, SOUND_IDS, TERRAIN_IDS } from '@spd/shared';
import { resolveAttack, type CombatAttackResult } from '../combat/combat.ts';
import type { Level } from '../level/level.ts';
import { BALLISTICA_FLAGS, castBallistica } from '../mechanics/ballistica.ts';
import { getStep, getStepBack } from '../mechanics/pathfinder.ts';
import type { SeededRng } from '../rng/seeded-rng.ts';
import { applyBuff, hasBuff, type GasGrid } from './buffs.ts';
import { Mob, type MobArchetype } from './mob.ts';

export const SEWERS_BESTIARY: Readonly<Record<string, MobArchetype>> = {
  // ---- Standard & Rare Sewers Enemies (10) ----
  rat: {
    mobType: 'rat',
    entityTypeId: ENTITY_IDS.RAT,
    nameKey: 'actors.mobs.rat.name',
    descKey: 'actors.mobs.rat.desc',
    maxHp: 8,
    defenseSkill: 2,
    attackSkill: 8,
    minDmg: 1,
    maxDmg: 4,
    drMin: 0,
    drMax: 1,
    baseSpeed: 1.0,
    exp: 1,
    maxLvl: 5,
    hostile: true,
  },
  albino_rat: {
    mobType: 'albino_rat',
    entityTypeId: ENTITY_IDS.ALBINO_RAT,
    nameKey: 'actors.mobs.albino.name',
    descKey: 'actors.mobs.albino.desc',
    maxHp: 12,
    defenseSkill: 2,
    attackSkill: 8,
    minDmg: 1,
    maxDmg: 4,
    drMin: 0,
    drMax: 1,
    baseSpeed: 1.0,
    exp: 2,
    maxLvl: 5,
    hostile: true,
    lootItem: 'mystery_meat',
    lootChance: 1.0,
  },
  snake: {
    mobType: 'snake',
    entityTypeId: ENTITY_IDS.SNAKE,
    nameKey: 'actors.mobs.snake.name',
    descKey: 'actors.mobs.snake.desc',
    maxHp: 4,
    defenseSkill: 25, // Extreme evasion -> teaches doorway/grass surprise attacks!
    attackSkill: 10,
    minDmg: 1,
    maxDmg: 4,
    drMin: 0,
    drMax: 0,
    baseSpeed: 1.0,
    exp: 2,
    maxLvl: 7,
    hostile: true,
    lootItem: 'seed_sungrass',
    lootChance: 0.25,
  },
  gnoll: {
    mobType: 'gnoll',
    entityTypeId: ENTITY_IDS.GNOLL,
    nameKey: 'actors.mobs.gnoll.name',
    descKey: 'actors.mobs.gnoll.desc',
    maxHp: 12,
    defenseSkill: 4,
    attackSkill: 10,
    minDmg: 1,
    maxDmg: 6,
    drMin: 0,
    drMax: 2,
    baseSpeed: 1.0,
    exp: 2,
    maxLvl: 8,
    hostile: true,
    lootItem: 'gold',
    lootChance: 0.5,
  },
  gnoll_exile: {
    mobType: 'gnoll_exile',
    entityTypeId: ENTITY_IDS.GNOLL_EXILE,
    nameKey: 'actors.mobs.gnollexile.name',
    descKey: 'actors.mobs.gnollexile.desc',
    maxHp: 24,
    defenseSkill: 6,
    attackSkill: 10,
    minDmg: 1,
    maxDmg: 6,
    drMin: 0,
    drMax: 2,
    baseSpeed: 1.0,
    exp: 4,
    maxLvl: 8,
    hostile: false,
    initialAiState: 'passive', // Non-hostile unless provoked!
    lootItem: 'shortsword',
    lootChance: 1.0,
  },
  crab: {
    mobType: 'crab',
    entityTypeId: ENTITY_IDS.CRAB,
    nameKey: 'actors.mobs.crab.name',
    descKey: 'actors.mobs.crab.desc',
    maxHp: 15,
    defenseSkill: 5,
    attackSkill: 12,
    minDmg: 1,
    maxDmg: 7,
    drMin: 0,
    drMax: 4,
    baseSpeed: 2.0, // Double movement speed!
    exp: 4,
    maxLvl: 9,
    hostile: true,
    lootItem: 'mystery_meat',
    lootChance: 1 / 6,
  },
  hermit_crab: {
    mobType: 'hermit_crab',
    entityTypeId: ENTITY_IDS.HERMIT_CRAB,
    nameKey: 'actors.mobs.hermitcrab.name',
    descKey: 'actors.mobs.hermitcrab.desc',
    maxHp: 25,
    defenseSkill: 5,
    attackSkill: 12,
    minDmg: 1,
    maxDmg: 7,
    drMin: 2,
    drMax: 6,
    baseSpeed: 1.0,
    exp: 5,
    maxLvl: 9,
    hostile: true,
    lootItem: 'leather_armor',
    lootChance: 1.0,
  },
  swarm: {
    mobType: 'swarm',
    entityTypeId: ENTITY_IDS.SWARM,
    nameKey: 'actors.mobs.swarm.name',
    descKey: 'actors.mobs.swarm.desc',
    maxHp: 50,
    defenseSkill: 5,
    attackSkill: 10,
    minDmg: 1,
    maxDmg: 4,
    drMin: 0,
    drMax: 0,
    baseSpeed: 1.0,
    exp: 3, // Split children get exp = 0!
    maxLvl: 9,
    flying: true,
    hostile: true,
    lootItem: 'potion_healing',
    lootChance: 1 / 6,
  },
  slime: {
    mobType: 'slime',
    entityTypeId: ENTITY_IDS.SLIME,
    nameKey: 'actors.mobs.slime.name',
    descKey: 'actors.mobs.slime.desc',
    maxHp: 20,
    defenseSkill: 5,
    attackSkill: 12,
    minDmg: 2,
    maxDmg: 5,
    drMin: 0,
    drMax: 0,
    baseSpeed: 1.0,
    exp: 4,
    maxLvl: 9,
    hostile: true,
    isSlime: true,
    lootItem: 'shortsword',
    lootChance: 0.2,
  },
  caustic_slime: {
    mobType: 'caustic_slime',
    entityTypeId: ENTITY_IDS.CAUSTIC_SLIME,
    nameKey: 'actors.mobs.causticslime.name',
    descKey: 'actors.mobs.causticslime.desc',
    maxHp: 20,
    defenseSkill: 5,
    attackSkill: 12,
    minDmg: 2,
    maxDmg: 5,
    drMin: 0,
    drMax: 0,
    baseSpeed: 1.0,
    exp: 4,
    maxLvl: 9,
    hostile: true,
    isSlime: true,
    lootItem: 'goo_blob',
    lootChance: 1.0,
  },

  // ---- Sad Ghost Quest Minibosses (3) ----
  fetid_rat: {
    mobType: 'fetid_rat',
    entityTypeId: ENTITY_IDS.FETID_RAT,
    nameKey: 'actors.mobs.fetidrat.name',
    descKey: 'actors.mobs.fetidrat.desc',
    maxHp: 20,
    defenseSkill: 5,
    attackSkill: 12,
    minDmg: 1,
    maxDmg: 4,
    drMin: 0,
    drMax: 2,
    baseSpeed: 1.0,
    exp: 4,
    maxLvl: 10,
    hostile: true,
  },
  gnoll_trickster: {
    mobType: 'gnoll_trickster',
    entityTypeId: ENTITY_IDS.GNOLL_TRICKSTER,
    nameKey: 'actors.mobs.gnolltrickster.name',
    descKey: 'actors.mobs.gnolltrickster.desc',
    maxHp: 20,
    defenseSkill: 5,
    attackSkill: 16,
    minDmg: 1,
    maxDmg: 6,
    drMin: 0,
    drMax: 2,
    baseSpeed: 1.0,
    exp: 5,
    maxLvl: 10,
    hostile: true,
    lootItem: 'fishing_spear',
    lootChance: 1.0,
  },
  great_crab: {
    mobType: 'great_crab',
    entityTypeId: ENTITY_IDS.GREAT_CRAB,
    nameKey: 'actors.mobs.greatcrab.name',
    descKey: 'actors.mobs.greatcrab.desc',
    maxHp: 25,
    defenseSkill: 0, // Frontal parry returns INFINITE_EVASION when seeing visible hero!
    attackSkill: 12,
    minDmg: 1,
    maxDmg: 7,
    drMin: 0,
    drMax: 4,
    baseSpeed: 1.0,
    exp: 6,
    maxLvl: 10,
    hostile: true,
    lootItem: 'mystery_meat',
    lootChance: 1.0,
  },

  // ---- Depth 5 Boss (1) ----
  goo: {
    mobType: 'goo',
    entityTypeId: ENTITY_IDS.GOO,
    nameKey: 'actors.mobs.goo.name',
    descKey: 'actors.mobs.goo.desc',
    maxHp: 100,
    defenseSkill: 8,
    attackSkill: 10,
    minDmg: 1,
    maxDmg: 8,
    drMin: 0,
    drMax: 2,
    baseSpeed: 1.0,
    exp: 10,
    maxLvl: 15,
    hostile: true,
    isBoss: true,
    lootItem: 'goo_blob',
    lootChance: 1.0,
  },

  // ---- Sewers NPCs (2) ----
  sad_ghost: {
    mobType: 'sad_ghost',
    entityTypeId: ENTITY_IDS.SAD_GHOST,
    nameKey: 'actors.mobs.npcs.ghost.name',
    descKey: 'actors.mobs.npcs.ghost.desc',
    maxHp: 1,
    defenseSkill: 0,
    attackSkill: 0,
    minDmg: 0,
    maxDmg: 0,
    drMin: 0,
    drMax: 0,
    baseSpeed: 1.0,
    exp: 0,
    maxLvl: 0,
    flying: true,
    hostile: false,
    isNpc: true,
    initialAiState: 'passive',
  },
  rat_king: {
    mobType: 'rat_king',
    entityTypeId: ENTITY_IDS.RAT_KING,
    nameKey: 'actors.mobs.npcs.ratking.name',
    descKey: 'actors.mobs.npcs.ratking.desc',
    maxHp: 1,
    defenseSkill: 0,
    attackSkill: 0,
    minDmg: 0,
    maxDmg: 0,
    drMin: 0,
    drMax: 0,
    baseSpeed: 1.0,
    exp: 0,
    maxLvl: 0,
    hostile: false,
    isNpc: true,
    initialAiState: 'sleeping',
  },
};

export function createMobFromArchetype(id: string, mobType: string, pos: number): Mob {
  const arch = SEWERS_BESTIARY[mobType] ?? SEWERS_BESTIARY.rat!;
  return new Mob(id, arch, pos);
}

/**
 * Splits a `Swarm` when damaged by physical attack with `hp >= 2` (exact SPD rule:
 * NO split if `hp <= 1`!). Child inherits half HP, `generation + 1`, and **`exp = 0`**.
 */
export function trySplitSwarm(
  parent: Mob,
  level: Level,
  occupiedCells: ReadonlySet<number>,
  allocateMobId: () => string,
  rng: SeededRng,
): Mob | null {
  if (parent.mobType !== 'swarm' || !parent.alive || parent.hp < 2) {
    return null;
  }
  const candidates = level
    .neighbors8(parent.pos)
    .filter((c) => level.solid[c] === 0 && !occupiedCells.has(c));
  if (candidates.length === 0) return null;

  const spawnCell = rng.oneOf(candidates);
  const childHp = Math.floor(parent.hp / 2);
  parent.hp -= childHp;

  const child = createMobFromArchetype(allocateMobId(), 'swarm', spawnCell);
  child.hp = childHp;
  child.generation = parent.generation + 1;
  child.exp = 0; // Split children NEVER grant duplicate XP!
  child.aiState = 'hunting';
  child.enemySeen = true;
  child.targetCell = parent.targetCell;
  child.anim = 'idle';
  return child;
}

/** On-hit mob-specific debuff procs (Albino Rat bleed, Caustic Slime/Fetid Rat/Goo Ooze, Gnoll Trickster poison/burn). */
export function applyMobAttackProc(
  mob: Mob,
  rng: SeededRng,
): { buffId: string; turns: number; potency?: number } | null {
  switch (mob.mobType) {
    case 'albino_rat':
      return rng.chance(0.5) ? { buffId: 'bleeding', turns: 6, potency: 3 } : null;
    case 'caustic_slime':
      return { buffId: 'ooze', turns: 20 };
    case 'fetid_rat':
      return { buffId: 'ooze', turns: 20 };
    case 'goo':
      return rng.chance(1 / 3) ? { buffId: 'ooze', turns: 20 } : null;
    case 'gnoll_trickster':
      return rng.chance(0.5) ? { buffId: 'poison', turns: 6 } : { buffId: 'burning', turns: 6 };
    default:
      return null;
  }
}

/** Handles Fetid Rat releasing `StenchGas` (volume 20) on taking damage. */
export function triggerMobDefenseProc(mob: Mob, stenchGas: GasGrid): boolean {
  if (mob.mobType === 'fetid_rat' && mob.alive) {
    stenchGas.seed(mob.pos, 20);
    return true;
  }
  return false;
}

export interface MobTurnOutcome {
  readonly timeSpent: number;
  readonly movedFrom?: number;
  readonly movedTo?: number;
  readonly attackResult?: CombatAttackResult;
  readonly attackProc?: { buffId: string; turns: number; potency?: number } | null;
  readonly gooHealed?: number;
  readonly gooPumpStarted?: boolean;
  readonly gooPumpUnleashed?: boolean;
  readonly gooPumpAborted?: boolean;
  readonly lockedFloor?: boolean;
  readonly rangedHit?: boolean;
  readonly soundId?: string;
}

/**
 * Executes one complete AI turn for `mob` across all 6 AI states + Goo Boss & Gnoll Trickster mechanics.
 */
export function executeMobTurn(opts: {
  mob: Mob;
  level: Level;
  heroPos: number;
  heroDefenseSkill: number;
  heroDrRoll: number;
  heroInvisible: boolean;
  heroBlessed: boolean;
  occupiedCells: ReadonlySet<number>;
  rng: SeededRng;
}): MobTurnOutcome {
  const { mob, level, heroPos, heroInvisible, occupiedCells, rng } = opts;

  if (!mob.alive || mob.isNpc) {
    return { timeSpent: 1.0 };
  }

  if (hasBuff(mob.buffs, 'paralysis')) {
    mob.anim = 'idle';
    return { timeSpent: 1.0 };
  }

  // Recompute mob FOV and visibility of hero
  const fov = mob.updateFov(level);
  const canSeeHero = !heroInvisible && fov[heroPos] === 1;
  mob.enemySeen = canSeeHero;

  // Goo Boss water healing (+1 HP/turn while standing on WATER!)
  let gooHealed = 0;
  if (mob.mobType === 'goo' && level.getTerrain(mob.pos) === TERRAIN_IDS.WATER && mob.hp < mob.maxHp) {
    mob.hp = Math.min(mob.maxHp, mob.hp + 1);
    gooHealed = 1;
  }

  // Terror forces FLEEING state
  if (hasBuff(mob.buffs, 'terror') && mob.aiState !== 'fleeing') {
    mob.aiState = 'fleeing';
  } else if (!hasBuff(mob.buffs, 'terror') && mob.aiState === 'fleeing') {
    mob.aiState = canSeeHero ? 'hunting' : 'wandering';
  }

  // State transitions
  let lockedFloor = false;
  if (mob.aiState === 'passive') {
    return { timeSpent: 1.0, gooHealed: gooHealed || undefined };
  }
  if (mob.aiState === 'sleeping') {
    if (canSeeHero && level.distance(mob.pos, heroPos) <= 5) {
      mob.aiState = 'hunting';
      mob.targetCell = heroPos;
      mob.anim = 'idle';
      if (mob.mobType === 'goo' && !level.locked) {
        level.locked = true;
        lockedFloor = true;
      }
      return { timeSpent: 1.0, lockedFloor: lockedFloor || undefined, gooHealed: gooHealed || undefined, soundId: mob.mobType === 'goo' ? SOUND_IDS.BOSS : undefined };
    }
    mob.anim = 'sleep';
    return { timeSpent: 1.0, gooHealed: gooHealed || undefined };
  }

  if (canSeeHero && mob.aiState !== 'fleeing') {
    mob.aiState = 'hunting';
    mob.targetCell = heroPos;
    if (mob.mobType === 'goo' && !level.locked) {
      level.locked = true;
      lockedFloor = true;
    }
  }

  // ---- Goo 2-turn telegraphed Pump-Up AoE (radius 2 Ballistica, ABORTED if state !== 'hunting'!) ----
  if (mob.mobType === 'goo' && mob.pumpedUp > 0) {
    if (mob.aiState !== 'hunting') {
      // Exact SPD edge case: Pump-Up aborts if Goo leaves HUNTING (e.g. Terror / lost target)!
      mob.pumpedUp = 0;
      mob.anim = 'idle';
      return { timeSpent: 1.0, gooPumpAborted: true, gooHealed: gooHealed || undefined };
    }

    const distToHero = level.distance(mob.pos, heroPos);
    const ray = castBallistica(level, mob.pos, heroPos, BALLISTICA_FLAGS.STOP_SOLID);
    const heroInBlast = distToHero <= 2 && ray.path.slice(0, ray.dist + 1).includes(heroPos);

    if (mob.pumpedUp === 1) {
      // Turn 2 of telegraph: ready to detonate next turn (or unleash immediately if hero still in range!)
      mob.pumpedUp = 2;
      mob.anim = 'pump';
      return { timeSpent: 1.0, gooPumpStarted: true, gooHealed: gooHealed || undefined, soundId: SOUND_IDS.CHARGEUP };
    }

    // pumpedUp >= 2: UNLEASH AoE!
    mob.anim = 'attack';
    let attackResult: CombatAttackResult | undefined;
    let attackProc: { buffId: string; turns: number; potency?: number } | null = null;
    if (heroInBlast) {
      const bounds = mob.effectiveDamageBounds(); // 3x pumped damage!
      attackResult = resolveAttack({
        attackSkill: mob.effectiveAttackSkill(),
        defenseSkill: opts.heroDefenseSkill,
        rawDamage: rng.normalIntRange(bounds.min, bounds.max),
        drRoll: opts.heroDrRoll,
        defenderBlessed: opts.heroBlessed,
        weaponHitSound: SOUND_IDS.BLAST,
        rng,
      });
      if (attackResult.hit) {
        attackProc = { buffId: 'ooze', turns: 20 };
      }
    }
    mob.pumpedUp = 0;
    return {
      timeSpent: 1.0,
      attackResult,
      attackProc,
      gooPumpUnleashed: true,
      gooHealed: gooHealed || undefined,
      soundId: SOUND_IDS.BLAST,
    };
  }

  // Helper passable grid (mobs cannot step onto solid walls, chasms unless flying, or occupied cells)
  const buildMobPassable = (): Uint8Array => {
    const p = new Uint8Array(level.length);
    for (let i = 0; i < level.length; i++) {
      if (occupiedCells.has(i) && i !== mob.pos) continue;
      if (mob.flying) {
        p[i] = level.solid[i] === 0 || level.getTerrain(i) === TERRAIN_IDS.DOOR ? 1 : 0;
      } else {
        p[i] = level.passable[i] === 1 && level.pit[i] === 0 ? 1 : 0;
      }
    }
    return p;
  };

  // ---- FLEEING state ----
  if (mob.aiState === 'fleeing') {
    const step = getStepBack(level, mob.pos, heroPos, buildMobPassable());
    if (step >= 0 && step !== mob.pos) {
      const from = mob.pos;
      mob.pos = step;
      mob.anim = 'run';
      return { timeSpent: 1.0 / mob.speed, movedFrom: from, movedTo: step, gooHealed: gooHealed || undefined };
    }
    mob.anim = 'idle';
    return { timeSpent: 1.0, gooHealed: gooHealed || undefined };
  }

  // ---- HUNTING state ----
  if (mob.aiState === 'hunting') {
    const dist = level.distance(mob.pos, heroPos);

    // Gnoll Trickster ranged dart + kiting behavior
    if (mob.mobType === 'gnoll_trickster' && canSeeHero) {
      if (dist === 1) {
        // Kite away first!
        const step = getStepBack(level, mob.pos, heroPos, buildMobPassable());
        if (step >= 0 && step !== mob.pos) {
          const from = mob.pos;
          mob.pos = step;
          mob.anim = 'run';
          return { timeSpent: 1.0 / mob.speed, movedFrom: from, movedTo: step };
        }
      } else if (dist <= 6) {
        const ray = castBallistica(level, mob.pos, heroPos, BALLISTICA_FLAGS.PROJECTILE, new Set([heroPos]));
        if (ray.collisionPos === heroPos) {
          mob.anim = 'zap';
          const attackResult = resolveAttack({
            attackSkill: mob.attackSkill,
            defenseSkill: opts.heroDefenseSkill,
            rawDamage: rng.normalIntRange(mob.minDmg, mob.maxDmg),
            drRoll: opts.heroDrRoll,
            defenderBlessed: opts.heroBlessed,
            weaponHitSound: SOUND_IDS.HIT_ARROW,
            rng,
          });
          const attackProc = attackResult.hit ? applyMobAttackProc(mob, rng) : null;
          return {
            timeSpent: 1.0,
            attackResult,
            attackProc,
            rangedHit: true,
            soundId: SOUND_IDS.HIT_ARROW,
          };
        }
      }
    }

    // Adjacent melee attack (or Goo initiating Pump-Up!)
    if (canSeeHero && dist === 1) {
      if (mob.mobType === 'goo' && rng.chance(mob.enraged ? 0.45 : 0.30)) {
        mob.pumpedUp = 1;
        mob.anim = 'pump';
        return {
          timeSpent: 1.0,
          gooPumpStarted: true,
          gooHealed: gooHealed || undefined,
          lockedFloor: lockedFloor || undefined,
          soundId: SOUND_IDS.CHARGEUP,
        };
      }

      mob.anim = 'attack';
      const bounds = mob.effectiveDamageBounds();
      const attackResult = resolveAttack({
        attackSkill: mob.effectiveAttackSkill(),
        defenseSkill: opts.heroDefenseSkill,
        rawDamage: rng.normalIntRange(bounds.min, bounds.max),
        drRoll: opts.heroDrRoll,
        defenderBlessed: opts.heroBlessed,
        rng,
      });
      const attackProc = attackResult.hit ? applyMobAttackProc(mob, rng) : null;
      return {
        timeSpent: 1.0,
        attackResult,
        attackProc,
        gooHealed: gooHealed || undefined,
        lockedFloor: lockedFloor || undefined,
      };
    }

    // Move toward target cell
    const goal = mob.targetCell ?? heroPos;
    if (goal !== mob.pos) {
      const step = getStep(level, mob.pos, goal, buildMobPassable());
      if (step >= 0 && step !== mob.pos && step !== heroPos) {
        const from = mob.pos;
        mob.pos = step;
        mob.anim = 'run';
        return {
          timeSpent: 1.0 / mob.speed,
          movedFrom: from,
          movedTo: step,
          gooHealed: gooHealed || undefined,
          lockedFloor: lockedFloor || undefined,
        };
      }
    }
    if (!canSeeHero) {
      mob.aiState = 'wandering';
      mob.targetCell = null;
    }
    mob.anim = 'idle';
    return { timeSpent: 1.0, gooHealed: gooHealed || undefined, lockedFloor: lockedFloor || undefined };
  }

  // ---- INVESTIGATING / WANDERING states ----
  if (mob.aiState === 'investigating' && mob.targetCell !== null) {
    if (mob.pos === mob.targetCell) {
      mob.aiState = 'wandering';
      mob.targetCell = null;
    } else {
      const step = getStep(level, mob.pos, mob.targetCell, buildMobPassable());
      if (step >= 0 && step !== mob.pos && step !== heroPos) {
        const from = mob.pos;
        mob.pos = step;
        mob.anim = 'run';
        return { timeSpent: 1.0 / mob.speed, movedFrom: from, movedTo: step, gooHealed: gooHealed || undefined };
      }
      mob.aiState = 'wandering';
      mob.targetCell = null;
    }
  }

  // Random wandering step
  const passable = buildMobPassable();
  const nbs = level.neighbors8(mob.pos).filter((c) => passable[c] === 1 && c !== heroPos);
  if (nbs.length > 0 && rng.chance(0.65)) {
    const step = rng.oneOf(nbs);
    const from = mob.pos;
    mob.pos = step;
    mob.anim = 'run';
    return { timeSpent: 1.0 / mob.speed, movedFrom: from, movedTo: step, gooHealed: gooHealed || undefined };
  }

  mob.anim = 'idle';
  return { timeSpent: 1.0, gooHealed: gooHealed || undefined };
}

/** Helper applying Terror buff to a mob (used by Scroll of Terror). */
export function applyMobTerror(mob: Mob, turns = 20): void {
  if (mob.isNpc || !mob.alive) return;
  applyBuff(mob.buffs, 'terror', turns);
  mob.aiState = 'fleeing';
  if (mob.mobType === 'goo' && mob.pumpedUp > 0) {
    mob.pumpedUp = 0;
  }
}
