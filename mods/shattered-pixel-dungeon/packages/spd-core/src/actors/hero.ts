/**
 * Playable `Hero` covering ALL 6 Shattered Pixel Dungeon v4.0.3 Classes:
 *   - Warrior  (`WornShortsword`, `BrokenSeal` regen shield, 3× `ThrowingStone`)
 *   - Mage     (`MagesStaff` imbued w/ `WandOfMagicMissile`)
 *   - Rogue    (`Dagger` surprise bonus, `CloakOfShadows`, 3× `ThrowingKnife`)
 *   - Huntress (`Gloves` 0.5x attack delay, infinite scaling `SpiritBow`, `FURROWED_GRASS`)
 *   - Duelist  (`Rapier` Lunge weapon ability + charges, 3× `ThrowingSpike`)
 *   - Cleric   (`Cudgel`, `HolyTome` w/ Tier-1 spells: `guiding_light`, `holy_weapon`, `holy_ward`)
 *
 * Universal Lv1 stats: `20 HP`, `10 STR`, `10 Atk`, `5 Def`, `maxExp(lvl) = 5 + 5*lvl`,
 * `+5 HT / +1 Atk / +1 Def` per level-up, cap Lv30.
 */
import type { HeroClassId, HeroSnapshot } from '@spd/shared';
import { Belongings, type SerializedBelongings } from '../items/belongings.ts';
import {
  createItemInstance,
  getArmorDrMax,
  getItemStrReq,
  getItemTemplate,
  getWeaponDamageBounds,
  toItemSnapshot,
} from '../items/item-catalog.ts';
import type { ItemStatusHandler } from '../items/item-status.ts';
import type { SeededRng } from '../rng/seeded-rng.ts';
import {
  applyBuff,
  buffsToSnapshots,
  createHungerTracker,
  getBuff,
  getHungerState,
  hasBuff,
  removeBuff,
  type ActiveBuff,
  type HungerTracker,
} from './buffs.ts';

export const HERO_MAX_LEVEL = 30 as const;

export type ClericSpellId = 'guiding_light' | 'holy_weapon' | 'holy_ward';

export interface SerializedHero {
  readonly heroClass: HeroClassId;
  readonly pos: number;
  readonly hp: number;
  readonly maxHp: number;
  readonly shield: number;
  readonly sealShieldCap: number;
  readonly sealRegenCounter: number;
  readonly exp: number;
  readonly level: number;
  readonly strength: number;
  readonly alive: boolean;
  readonly hunger: HungerTracker;
  readonly buffs: ActiveBuff[];
  readonly belongings: SerializedBelongings;
  readonly nextItemSeq: number;
  readonly cloakActive: boolean;
  readonly regenCounter: number;
}

export function heroMaxExp(level: number): number {
  return 5 + 5 * Math.max(1, Math.floor(level));
}

export class Hero {
  readonly heroClass: HeroClassId;
  pos = 0;
  hp = 20;
  maxHp = 20;
  shield = 0;
  sealShieldCap = 0;
  sealRegenCounter = 0;
  exp = 0;
  level = 1;
  strength = 10;
  alive = true;

  hunger: HungerTracker = createHungerTracker();
  buffs: ActiveBuff[] = [];
  belongings: Belongings = new Belongings();
  cloakActive = false;
  regenCounter = 0;
  private nextItemSeq = 1;

  constructor(heroClass: HeroClassId, initGear = true) {
    this.heroClass = heroClass;
    if (initGear) {
      this.initializeClassStarterKit();
    }
  }

  allocateItemId(prefix = 'it'): string {
    return `${prefix}_${this.nextItemSeq++}`;
  }

  private initializeClassStarterKit(): void {
    // Universal starter kit: ClothArmor (equipped, ID'd), Ration, Waterskin, VelvetPouch (owned by default)
    const cloth = createItemInstance(this.allocateItemId('arm'), 'cloth_armor', {
      identified: true,
      cursed: false,
      cursedKnown: true,
      hasBrokenSeal: this.heroClass === 'warrior',
    });
    this.belongings.collect(cloth);
    this.belongings.equip(cloth.id);

    const food = createItemInstance(this.allocateItemId('food'), 'ration', { quantity: 1, identified: true });
    this.belongings.collect(food);

    const waterskin = createItemInstance(this.allocateItemId('ws'), 'waterskin', {
      identified: true,
      volume: 0,
    });
    this.belongings.collect(waterskin);

    switch (this.heroClass) {
      case 'warrior': {
        const wep = createItemInstance(this.allocateItemId('wep'), 'worn_shortsword', { identified: true });
        this.belongings.collect(wep);
        this.belongings.equip(wep.id);
        const stones = createItemInstance(this.allocateItemId('mis'), 'throwing_stone', {
          quantity: 3,
          identified: true,
        });
        this.belongings.collect(stones);
        this.belongings.assignQuickslot(0, stones.id);
        this.belongings.assignQuickslot(1, waterskin.id);
        // BrokenSeal starts affixed to ClothArmor giving regenerating shield (cap = 2 + armor level)
        this.sealShieldCap = 2;
        this.shield = 2;
        break;
      }
      case 'mage': {
        const staff = createItemInstance(this.allocateItemId('wep'), 'mages_staff', {
          identified: true,
          charges: 4,
          maxCharges: 4,
          imbuedWandType: 'wand_magic_missile',
        });
        this.belongings.collect(staff);
        this.belongings.equip(staff.id);
        this.belongings.assignQuickslot(0, staff.id);
        this.belongings.assignQuickslot(1, waterskin.id);
        break;
      }
      case 'rogue': {
        const dagger = createItemInstance(this.allocateItemId('wep'), 'dagger', { identified: true });
        this.belongings.collect(dagger);
        this.belongings.equip(dagger.id);
        const cloak = createItemInstance(this.allocateItemId('art'), 'cloak_of_shadows', {
          identified: true,
          charges: 3,
          maxCharges: 3,
        });
        this.belongings.collect(cloak);
        this.belongings.equip(cloak.id);
        const knives = createItemInstance(this.allocateItemId('mis'), 'throwing_knife', {
          quantity: 3,
          identified: true,
        });
        this.belongings.collect(knives);
        this.belongings.assignQuickslot(0, cloak.id);
        this.belongings.assignQuickslot(1, knives.id);
        this.belongings.assignQuickslot(2, waterskin.id);
        break;
      }
      case 'huntress': {
        const gloves = createItemInstance(this.allocateItemId('wep'), 'gloves', { identified: true });
        this.belongings.collect(gloves);
        this.belongings.equip(gloves.id);
        const bow = createItemInstance(this.allocateItemId('mis'), 'spirit_bow', { identified: true });
        this.belongings.collect(bow);
        this.belongings.assignQuickslot(0, bow.id);
        this.belongings.assignQuickslot(1, waterskin.id);
        break;
      }
      case 'duelist': {
        const rapier = createItemInstance(this.allocateItemId('wep'), 'rapier', {
          identified: true,
          charges: 3,
          maxCharges: 3,
        });
        this.belongings.collect(rapier);
        this.belongings.equip(rapier.id);
        const spikes = createItemInstance(this.allocateItemId('mis'), 'throwing_spike', {
          quantity: 3,
          identified: true,
        });
        this.belongings.collect(spikes);
        this.belongings.assignQuickslot(0, rapier.id);
        this.belongings.assignQuickslot(1, spikes.id);
        this.belongings.assignQuickslot(2, waterskin.id);
        break;
      }
      case 'cleric': {
        const cudgel = createItemInstance(this.allocateItemId('wep'), 'cudgel', { identified: true });
        this.belongings.collect(cudgel);
        this.belongings.equip(cudgel.id);
        const tome = createItemInstance(this.allocateItemId('art'), 'holy_tome', {
          identified: true,
          charges: 3,
          maxCharges: 3,
        });
        this.belongings.collect(tome);
        this.belongings.equip(tome.id);
        this.belongings.assignQuickslot(0, tome.id);
        this.belongings.assignQuickslot(1, waterskin.id);
        break;
      }
    }
  }

  get maxExp(): number {
    return heroMaxExp(this.level);
  }

  /** Effective Strength including Ring of Might bonus. */
  get effectiveStrength(): number {
    return this.strength + this.belongings.getRingBonus('ring_might');
  }

  /** Base Attack Skill: `10 + (level - 1)`, adjusted by Ring of Accuracy & insufficient weapon STR. */
  get attackSkill(): number {
    let base = 10 + (this.level - 1);
    const accRing = this.belongings.getRingBonus('ring_accuracy');
    if (accRing > 0) base = Math.round(base * Math.pow(1.2, accRing));
    const wep = this.belongings.weapon;
    if (wep) {
      const deficit = getItemStrReq(wep) - this.effectiveStrength;
      if (deficit > 0) {
        base = Math.max(1, Math.round(base / Math.pow(1.5, deficit)));
      }
    }
    return base;
  }

  /** Base Defense Skill: `5 + (level - 1)`, adjusted by Ring of Evasion & insufficient armor STR. */
  get defenseSkill(): number {
    let base = 5 + (this.level - 1);
    const evaRing = this.belongings.getRingBonus('ring_evasion');
    if (evaRing > 0) base = Math.round(base * Math.pow(1.2, evaRing));
    const arm = this.belongings.armor;
    if (arm) {
      const deficit = getItemStrReq(arm) - this.effectiveStrength;
      if (deficit > 0) {
        base = Math.max(0, Math.round(base / Math.pow(1.5, deficit)));
      }
    }
    return base;
  }

  /** Movement speed multiplier (`> 1` faster, `< 1` slower). */
  get speed(): number {
    let s = 1.0;
    if (hasBuff(this.buffs, 'haste')) s *= 3.0;
    if (hasBuff(this.buffs, 'cripple')) s *= 0.5;
    if (hasBuff(this.buffs, 'chill')) s *= 0.75;
    const hasteRing = this.belongings.getRingBonus('ring_haste');
    if (hasteRing > 0) s *= Math.pow(1.15, hasteRing);
    const arm = this.belongings.armor;
    if (arm) {
      const deficit = getItemStrReq(arm) - this.effectiveStrength;
      if (deficit > 0) s /= Math.pow(1.2, deficit);
    }
    return Math.max(0.25, s);
  }

  /** Attack turn delay (e.g., Huntress Gloves `0.5`, Spear `1.5`, excess weapon STR penalty). */
  get attackDelay(): number {
    const wep = this.belongings.weapon;
    let delay = wep ? (getItemTemplate(wep.itemTypeId).delayFactor ?? 1.0) : 1.0;
    if (wep) {
      const deficit = getItemStrReq(wep) - this.effectiveStrength;
      if (deficit > 0) delay *= Math.pow(1.2, deficit);
    }
    const furorRing = this.belongings.getRingBonus('ring_furor');
    if (furorRing > 0) delay /= Math.pow(1.15, furorRing);
    if (hasBuff(this.buffs, 'chill')) delay *= 1.25;
    return Math.max(0.2, delay);
  }

  /** Melee weapon reach (`1` default, `2` for Spear). */
  get weaponReach(): number {
    const wep = this.belongings.weapon;
    return wep ? (getItemTemplate(wep.itemTypeId).reach ?? 1) : 1;
  }

  /** True if wearing weapon or armor heavier than `effectiveStrength`. */
  hasInsufficientStrWarning(): boolean {
    const wep = this.belongings.weapon;
    const arm = this.belongings.armor;
    return (
      (wep !== null && getItemStrReq(wep) > this.effectiveStrength) ||
      (arm !== null && getItemStrReq(arm) > this.effectiveStrength)
    );
  }

  get isInvisible(): boolean {
    return this.cloakActive || hasBuff(this.buffs, 'invisibility');
  }

  get isFlying(): boolean {
    return hasBuff(this.buffs, 'levitation');
  }

  get isBlind(): boolean {
    return hasBuff(this.buffs, 'blindness');
  }

  get hasTorchLight(): boolean {
    return hasBuff(this.buffs, 'light');
  }

  /** Rolls melee weapon damage (with excess STR bonus, Holy Weapon buff, and Dagger/Dirk surprise floor). */
  rollMeleeDamage(rng: SeededRng, isSurprise: boolean): number {
    const wep = this.belongings.weapon;
    let min = 1;
    let max = Math.max(4, this.effectiveStrength - 6);
    if (wep) {
      const bounds = getWeaponDamageBounds(wep, this.level);
      min = bounds.min;
      max = bounds.max;
      const excessStr = this.effectiveStrength - getItemStrReq(wep);
      if (excessStr > 0) {
        max += rng.intRange(0, excessStr);
      }
      if (isSurprise && getItemTemplate(wep.itemTypeId).surpriseBonus) {
        // Dagger/Dirk surprise raises min roll to 75% of range
        min = Math.min(max, Math.round(min + (max - min) * 0.75));
      }
    }
    const forceRing = this.belongings.getRingBonus('ring_force');
    if (forceRing > 0) {
      min += forceRing;
      max += forceRing * 2;
    }
    let dmg = rng.normalIntRange(min, max);
    if (hasBuff(this.buffs, 'holy_weapon')) {
      dmg += rng.normalIntRange(2, 6);
    }
    return Math.max(1, dmg);
  }

  /** Rolls armor damage reduction (`0..drMax`, plus Holy Ward bonus). */
  rollArmorDr(rng: SeededRng): number {
    const arm = this.belongings.armor;
    let maxDr = arm ? getArmorDrMax(arm) : 0;
    if (hasBuff(this.buffs, 'holy_ward')) {
      maxDr += 3;
    }
    if (maxDr <= 0) return 0;
    return rng.normalIntRange(0, maxDr);
  }

  /** Applies incoming damage to shield first, then HP. Returns actual total damage taken. */
  takeDamage(amount: number): number {
    const dmg = Math.max(0, Math.round(amount));
    if (dmg <= 0 || !this.alive) return 0;
    let remaining = dmg;
    if (this.shield > 0) {
      const absorbed = Math.min(this.shield, remaining);
      this.shield -= absorbed;
      remaining -= absorbed;
    }
    if (remaining > 0) {
      this.hp = Math.max(0, this.hp - remaining);
      if (this.hp <= 0) {
        this.alive = false;
      }
    }
    return dmg;
  }

  heal(amount: number): number {
    if (!this.alive || amount <= 0) return 0;
    const before = this.hp;
    this.hp = Math.min(this.maxHp, this.hp + Math.round(amount));
    return this.hp - before;
  }

  /** Awards XP, processing multi-level ups up to Lv30 (`+5 HT / +1 Atk / +1 Def` per level). */
  earnExp(amount: number): { leveledUp: number } {
    if (!this.alive || amount <= 0 || this.level >= HERO_MAX_LEVEL) {
      return { leveledUp: 0 };
    }
    this.exp += Math.floor(amount);
    let leveledUp = 0;
    while (this.level < HERO_MAX_LEVEL && this.exp >= this.maxExp) {
      this.exp -= this.maxExp;
      this.level += 1;
      this.maxHp += 5;
      this.hp = Math.min(this.maxHp, this.hp + 5);
      leveledUp += 1;
    }
    if (this.level >= HERO_MAX_LEVEL) {
      this.exp = 0;
    }
    return { leveledUp };
  }

  /** Passive per-turn hero regeneration, BrokenSeal shield recharge, wand/cloak/tome/rapier recharging. */
  tickPassiveSystems(turns: number, isStarving: boolean): void {
    if (!this.alive || turns <= 0) return;

    // Natural HP regen (1 HP per 10 turns while not starving)
    if (!isStarving && this.hp < this.maxHp) {
      this.regenCounter += turns;
      if (this.regenCounter >= 10) {
        const ticks = Math.floor(this.regenCounter / 10);
        this.regenCounter -= ticks * 10;
        this.heal(ticks);
      }
    }

    // Warrior BrokenSeal regenerating shield (1 shield every 20 turns up to cap)
    const arm = this.belongings.armor;
    if (arm?.hasBrokenSeal) {
      this.sealShieldCap = 2 + Math.max(0, arm.level) * 2;
      if (this.shield < this.sealShieldCap) {
        this.sealRegenCounter += turns;
        if (this.sealRegenCounter >= 20) {
          const add = Math.floor(this.sealRegenCounter / 20);
          this.sealRegenCounter -= add * 20;
          this.shield = Math.min(this.sealShieldCap, this.shield + add);
        }
      }
    }

    // Cloak of Shadows stealth consumption vs passive recharge
    const cloak = this.belongings.getItemByType('cloak_of_shadows');
    if (cloak && cloak.maxCharges !== undefined) {
      if (this.cloakActive) {
        const rem = (cloak.charges ?? 0) - turns;
        if (rem <= 0) {
          cloak.charges = 0;
          this.cloakActive = false;
          removeBuff(this.buffs, 'invisibility');
        } else {
          cloak.charges = Math.ceil(rem);
          applyBuff(this.buffs, 'invisibility', 2);
        }
      } else if ((cloak.charges ?? 0) < cloak.maxCharges && Math.floor(this.regenCounter) % 5 === 0) {
        cloak.charges = Math.min(cloak.maxCharges, (cloak.charges ?? 0) + 1);
      }
    }

    // Recharge Wands, Mage's Staff, Rapier ability charges, and Holy Tome slowly
    const rechargeRate = hasBuff(this.buffs, 'recharging') ? 0.25 : 0.04;
    for (const item of this.belongings.items) {
      if (item.itemTypeId === 'waterskin' || item.itemTypeId === 'cloak_of_shadows') continue;
      if (item.maxCharges !== undefined && (item.charges ?? 0) < item.maxCharges) {
        const cur = item.charges ?? 0;
        item.charges = Math.min(item.maxCharges, Math.round((cur + rechargeRate * turns) * 100) / 100);
      }
    }
  }

  /** Breaks invisibility / Cloak of Shadows when attacking (classic SPD rule). */
  breakStealth(): void {
    this.cloakActive = false;
    removeBuff(this.buffs, 'invisibility');
  }

  /** Toggles Rogue's Cloak of Shadows stealth. */
  toggleCloakOfShadows(): { ok: boolean; active: boolean; reasonKey?: string } {
    const cloak = this.belongings.getItemByType('cloak_of_shadows');
    if (!cloak || !cloak.equipped) {
      return { ok: false, active: false, reasonKey: 'items.artifacts.cloakofshadows.not_equipped' };
    }
    if (this.cloakActive) {
      this.breakStealth();
      return { ok: true, active: false };
    }
    if ((cloak.charges ?? 0) < 1) {
      return { ok: false, active: false, reasonKey: 'items.artifacts.cloakofshadows.no_charge' };
    }
    this.cloakActive = true;
    applyBuff(this.buffs, 'invisibility', 2);
    return { ok: true, active: true };
  }

  /** Consumes 1 charge from Cleric's Holy Tome for Tier-1 spells (`guiding_light`, `holy_weapon`, `holy_ward`). */
  consumeHolyTomeCharge(): { ok: boolean; reasonKey?: string } {
    const tome = this.belongings.getItemByType('holy_tome');
    if (!tome || !tome.equipped) {
      return { ok: false, reasonKey: 'items.artifacts.holytome.not_equipped' };
    }
    if ((tome.charges ?? 0) < 1) {
      return { ok: false, reasonKey: 'items.artifacts.holytome.no_charge' };
    }
    tome.charges = Math.max(0, (tome.charges ?? 0) - 1);
    return { ok: true };
  }

  /** Consumes 1 charge from Duelist's Rapier for Lunge weapon ability. */
  consumeWeaponAbilityCharge(): { ok: boolean; reasonKey?: string } {
    const wep = this.belongings.weapon;
    if (!wep || !getItemTemplate(wep.itemTypeId).weaponAbility) {
      return { ok: false, reasonKey: 'actors.hero.abilities.no_weapon_ability' };
    }
    if ((wep.charges ?? 0) < 1) {
      return { ok: false, reasonKey: 'actors.hero.abilities.no_charge' };
    }
    wep.charges = Math.max(0, (wep.charges ?? 0) - 1);
    return { ok: true };
  }

  getLevitationTurns(): number {
    return getBuff(this.buffs, 'levitation')?.turnsRemaining ?? 0;
  }

  toSnapshot(width: number, status: ItemStatusHandler): HeroSnapshot {
    return {
      heroClass: this.heroClass,
      pos: { x: this.pos % width, y: Math.floor(this.pos / width) },
      hp: this.hp,
      maxHp: this.maxHp,
      shield: this.shield,
      exp: this.exp,
      maxExp: this.maxExp,
      level: this.level,
      strength: this.effectiveStrength,
      gold: this.belongings.gold,
      hunger: Math.floor(this.hunger.level),
      hungerState: getHungerState(this.hunger),
      alive: this.alive,
      buffs: buffsToSnapshots(this.buffs),
      inventory: this.belongings.items.map((it) => toItemSnapshot(it, status, this.belongings.ownedBags)),
      quickslots: this.belongings.getQuickslotSnapshots(status),
      keys: { ...this.belongings.keys },
    };
  }

  serialize(): SerializedHero {
    return {
      heroClass: this.heroClass,
      pos: this.pos,
      hp: this.hp,
      maxHp: this.maxHp,
      shield: this.shield,
      sealShieldCap: this.sealShieldCap,
      sealRegenCounter: this.sealRegenCounter,
      exp: this.exp,
      level: this.level,
      strength: this.strength,
      alive: this.alive,
      hunger: { ...this.hunger },
      buffs: this.buffs.map((b) => ({ ...b })),
      belongings: this.belongings.serialize(),
      nextItemSeq: this.nextItemSeq,
      cloakActive: this.cloakActive,
      regenCounter: this.regenCounter,
    };
  }

  static deserialize(data: SerializedHero): Hero {
    const h = new Hero(data.heroClass, false);
    h.pos = data.pos;
    h.hp = data.hp;
    h.maxHp = data.maxHp;
    h.shield = data.shield;
    h.sealShieldCap = data.sealShieldCap;
    h.sealRegenCounter = data.sealRegenCounter;
    h.exp = data.exp;
    h.level = data.level;
    h.strength = data.strength;
    h.alive = data.alive;
    h.hunger = { ...data.hunger };
    h.buffs = data.buffs.map((b) => ({ ...b }));
    h.belongings = Belongings.deserialize(data.belongings);
    h.nextItemSeq = data.nextItemSeq;
    h.cloakActive = data.cloakActive;
    h.regenCounter = data.regenCounter;
    return h;
  }
}
