/**
 * Base `Mob` model with 6-state AI (`sleeping`, `wandering`, `investigating`, `hunting`, `fleeing`, `passive`),
 * surprise-attack detection, FOV tracking, flash states, and serialization.
 */
import type {
  MobAiState,
  MobAnimState,
  MobFlashState,
  MobSnapshot,
} from '@spd/shared';
import { INFINITE_EVASION } from '../combat/combat.ts';
import type { Level } from '../level/level.ts';
import { computeEntityFov } from '../mechanics/shadow-caster.ts';
import { buffsToSnapshots, hasBuff, type ActiveBuff } from './buffs.ts';

export interface MobArchetype {
  readonly mobType: string;
  readonly entityTypeId: string;
  readonly nameKey: string;
  readonly descKey: string;
  readonly maxHp: number;
  readonly defenseSkill: number;
  readonly attackSkill: number;
  readonly minDmg: number;
  readonly maxDmg: number;
  readonly drMin: number;
  readonly drMax: number;
  readonly baseSpeed: number;
  readonly exp: number;
  readonly maxLvl: number;
  readonly flying?: boolean;
  readonly hostile: boolean;
  readonly isBoss?: boolean;
  readonly isNpc?: boolean;
  readonly initialAiState?: MobAiState;
  readonly isSlime?: boolean;
  readonly lootItem?: string;
  readonly lootChance?: number;
}

export interface SerializedMob {
  readonly id: string;
  readonly mobType: string;
  readonly entityTypeId: string;
  readonly nameKey: string;
  readonly descKey: string;
  readonly pos: number;
  readonly hp: number;
  readonly maxHp: number;
  readonly shield: number;
  readonly defenseSkill: number;
  readonly attackSkill: number;
  readonly minDmg: number;
  readonly maxDmg: number;
  readonly drMin: number;
  readonly drMax: number;
  readonly baseSpeed: number;
  readonly exp: number;
  readonly maxLvl: number;
  readonly flying: boolean;
  readonly hostile: boolean;
  readonly isBoss: boolean;
  readonly isNpc: boolean;
  readonly isSlime: boolean;
  readonly aiState: MobAiState;
  readonly anim: MobAnimState;
  readonly flashState: MobFlashState;
  readonly enemySeen: boolean;
  readonly targetCell: number | null;
  readonly alive: boolean;
  readonly buffs: ActiveBuff[];
  readonly generation: number;
  readonly pumpedUp: number;
  readonly enraged: boolean;
  readonly alertTurns: number;
  readonly questType?: 'rat' | 'gnoll' | 'crab';
  readonly questCompleted?: boolean;
  readonly questRewardGiven?: boolean;
  readonly isQuestTarget?: boolean;
}

export class Mob {
  readonly id: string;
  readonly mobType: string;
  readonly entityTypeId: string;
  readonly nameKey: string;
  readonly descKey: string;

  pos: number;
  hp: number;
  maxHp: number;
  shield = 0;
  defenseSkill: number;
  attackSkill: number;
  minDmg: number;
  maxDmg: number;
  drMin: number;
  drMax: number;
  baseSpeed: number;
  exp: number;
  maxLvl: number;
  flying: boolean;
  hostile: boolean;
  isBoss: boolean;
  isNpc: boolean;
  isSlime: boolean;

  aiState: MobAiState;
  anim: MobAnimState;
  flashState: MobFlashState = 'none';
  enemySeen = false;
  targetCell: number | null = null;
  alive = true;
  buffs: ActiveBuff[] = [];

  /** Swarm split generation (0 = original, >=1 = split child with EXP=0). */
  generation = 0;
  /** Goo 2-turn Pump-Up charge state (`0` idle, `1` charging turn 1, `2` ready to unleash AoE). */
  pumpedUp = 0;
  enraged = false;
  alertTurns = 0;

  /** Sad Ghost quest metadata. */
  questType?: 'rat' | 'gnoll' | 'crab';
  questCompleted?: boolean;
  questRewardGiven?: boolean;
  isQuestTarget?: boolean;

  /** Last computed mob FOV (not serialized; recomputed on demand). */
  fieldOfView: Uint8Array | null = null;

  constructor(id: string, arch: MobArchetype, pos: number) {
    this.id = id;
    this.mobType = arch.mobType;
    this.entityTypeId = arch.entityTypeId;
    this.nameKey = arch.nameKey;
    this.descKey = arch.descKey;
    this.pos = pos;
    this.hp = arch.maxHp;
    this.maxHp = arch.maxHp;
    this.defenseSkill = arch.defenseSkill;
    this.attackSkill = arch.attackSkill;
    this.minDmg = arch.minDmg;
    this.maxDmg = arch.maxDmg;
    this.drMin = arch.drMin;
    this.drMax = arch.drMax;
    this.baseSpeed = arch.baseSpeed;
    this.exp = arch.exp;
    this.maxLvl = arch.maxLvl;
    this.flying = Boolean(arch.flying);
    this.hostile = arch.hostile;
    this.isBoss = Boolean(arch.isBoss);
    this.isNpc = Boolean(arch.isNpc);
    this.isSlime = Boolean(arch.isSlime);
    this.aiState = arch.initialAiState ?? (arch.isNpc ? 'passive' : 'sleeping');
    this.anim = this.aiState === 'sleeping' ? 'sleep' : 'idle';
  }

  get speed(): number {
    let s = this.baseSpeed;
    if (hasBuff(this.buffs, 'chill')) s *= 0.67;
    if (hasBuff(this.buffs, 'cripple')) s *= 0.5;
    if (hasBuff(this.buffs, 'haste')) s *= 2.0;
    return Math.max(0.25, s);
  }

  /** Effective defense skill (Goo enraged +50%, Great Crab frontal parry = INFINITE_EVASION). */
  effectiveDefenseSkill(heroIsInvisible: boolean, isSurprise: boolean): number {
    if (this.mobType === 'great_crab') {
      // Great Crab parries ALL frontal melee while seeing a visible hero; bypassed by surprise or invisibility!
      if (this.enemySeen && !heroIsInvisible && !isSurprise && this.aiState !== 'sleeping') {
        return INFINITE_EVASION;
      }
      return 0;
    }
    if (this.mobType === 'goo' && this.enraged) {
      return 12;
    }
    return this.defenseSkill;
  }

  effectiveAttackSkill(): number {
    if (this.mobType === 'goo') {
      const base = this.enraged ? 15 : 10;
      return this.pumpedUp >= 2 ? base * 2 : base;
    }
    return this.attackSkill;
  }

  effectiveDamageBounds(): { min: number; max: number } {
    if (this.mobType === 'goo') {
      const maxBase = this.enraged ? 12 : 8;
      if (this.pumpedUp >= 2) {
        return { min: 1 * 3, max: maxBase * 3 };
      }
      return { min: 1, max: maxBase };
    }
    return { min: this.minDmg, max: this.maxDmg };
  }

  updateFov(level: Level): Uint8Array {
    this.fieldOfView = computeEntityFov(level, this.pos, 8);
    return this.fieldOfView;
  }

  /**
   * Exact SPD `Mob.surprisedBy(hero)`:
   * True when hero is invisible, mob is sleeping/passive, mob hasn't seen hero (`!enemySeen`),
   * or hero is outside mob's current FOV (e.g. just pulled through a closed `DOOR` or `HIGH_GRASS`).
   */
  isSurprisedByHero(level: Level, heroPos: number, heroInvisible: boolean): boolean {
    if (this.isNpc) return false;
    if (heroInvisible) return true;
    if (this.aiState === 'sleeping' || this.aiState === 'passive') return true;
    if (!this.enemySeen) return true;
    const fov = this.fieldOfView ?? this.updateFov(level);
    return fov[heroPos] !== 1;
  }

  /** Wakes / alerts a mob toward `cell` (e.g., AlarmTrap, Scroll of Rage, or hearing combat). */
  beckon(cell: number): void {
    if (this.isNpc) return;
    this.targetCell = cell;
    if (this.aiState === 'sleeping' || this.aiState === 'wandering') {
      this.aiState = 'investigating';
      this.anim = 'run';
    }
  }

  /** Provokes passive mobs (e.g., Gnoll Exile) or sleeping mobs when damaged. */
  aggroOnDamage(attackerPos: number): void {
    if (this.isNpc) return;
    this.targetCell = attackerPos;
    this.enemySeen = true;
    this.hostile = true;
    if (this.aiState === 'sleeping' || this.aiState === 'passive' || this.aiState === 'wandering' || this.aiState === 'investigating') {
      this.aiState = 'hunting';
      this.anim = 'idle';
    }
  }

  takeDamage(amount: number): number {
    const dmg = Math.max(0, Math.round(amount));
    if (dmg <= 0 || !this.alive) return 0;
    let rem = dmg;
    if (this.shield > 0) {
      const abs = Math.min(this.shield, rem);
      this.shield -= abs;
      rem -= abs;
    }
    this.hp = Math.max(0, this.hp - rem);
    if (this.mobType === 'goo' && this.hp > 0 && this.hp <= Math.floor(this.maxHp / 2)) {
      this.enraged = true;
    }
    if (this.hp <= 0) {
      this.alive = false;
      this.anim = 'die';
    }
    return dmg;
  }

  toSnapshot(level: Level, inFov: boolean): MobSnapshot {
    return {
      id: this.id,
      entityTypeId: this.entityTypeId,
      nameKey: this.nameKey,
      descKey: this.descKey,
      pos: level.cellToPos(this.pos),
      hp: this.hp,
      maxHp: this.maxHp,
      shield: this.shield > 0 ? this.shield : undefined,
      anim: this.anim,
      flashState: this.flashState,
      aiState: this.aiState,
      inFov,
      hostile: this.hostile,
      isBoss: this.isBoss || undefined,
      enraged: this.enraged || undefined,
      buffs: buffsToSnapshots(this.buffs),
    };
  }

  serialize(): SerializedMob {
    return {
      id: this.id,
      mobType: this.mobType,
      entityTypeId: this.entityTypeId,
      nameKey: this.nameKey,
      descKey: this.descKey,
      pos: this.pos,
      hp: this.hp,
      maxHp: this.maxHp,
      shield: this.shield,
      defenseSkill: this.defenseSkill,
      attackSkill: this.attackSkill,
      minDmg: this.minDmg,
      maxDmg: this.maxDmg,
      drMin: this.drMin,
      drMax: this.drMax,
      baseSpeed: this.baseSpeed,
      exp: this.exp,
      maxLvl: this.maxLvl,
      flying: this.flying,
      hostile: this.hostile,
      isBoss: this.isBoss,
      isNpc: this.isNpc,
      isSlime: this.isSlime,
      aiState: this.aiState,
      anim: this.anim,
      flashState: this.flashState,
      enemySeen: this.enemySeen,
      targetCell: this.targetCell,
      alive: this.alive,
      buffs: this.buffs.map((b) => ({ ...b })),
      generation: this.generation,
      pumpedUp: this.pumpedUp,
      enraged: this.enraged,
      alertTurns: this.alertTurns,
      questType: this.questType,
      questCompleted: this.questCompleted,
      questRewardGiven: this.questRewardGiven,
      isQuestTarget: this.isQuestTarget,
    };
  }

  static deserialize(data: SerializedMob): Mob {
    const m = new Mob(
      data.id,
      {
        mobType: data.mobType,
        entityTypeId: data.entityTypeId,
        nameKey: data.nameKey,
        descKey: data.descKey,
        maxHp: data.maxHp,
        defenseSkill: data.defenseSkill,
        attackSkill: data.attackSkill,
        minDmg: data.minDmg,
        maxDmg: data.maxDmg,
        drMin: data.drMin,
        drMax: data.drMax,
        baseSpeed: data.baseSpeed,
        exp: data.exp,
        maxLvl: data.maxLvl,
        flying: data.flying,
        hostile: data.hostile,
        isBoss: data.isBoss,
        isNpc: data.isNpc,
        isSlime: data.isSlime,
        initialAiState: data.aiState,
      },
      data.pos,
    );
    m.hp = data.hp;
    m.shield = data.shield;
    m.anim = data.anim;
    m.flashState = data.flashState;
    m.enemySeen = data.enemySeen;
    m.targetCell = data.targetCell;
    m.alive = data.alive;
    m.buffs = data.buffs.map((b) => ({ ...b }));
    m.generation = data.generation;
    m.pumpedUp = data.pumpedUp;
    m.enraged = data.enraged;
    m.alertTurns = data.alertTurns;
    m.questType = data.questType;
    m.questCompleted = data.questCompleted;
    m.questRewardGiven = data.questRewardGiven;
    m.isQuestTarget = data.isQuestTarget;
    return m;
  }
}
