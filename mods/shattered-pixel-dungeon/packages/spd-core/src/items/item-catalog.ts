/**
 * Complete Sewers Item Catalog (T1–T2 Weapons/Armor, Missiles, Wands, 12 Rings,
 * Class Artifacts, Waterskin, 12 Potions + Feather Fall, 12 Scrolls, Seeds, Food,
 * Keys, Gold, GooBlob, Bags) matching SPD v4.0.3.
 */
import { SOUND_IDS, type BagId, type ItemSnapshot, type QuickslotKind } from '@spd/shared';
import type { ItemStatusHandler } from './item-status.ts';

export type ItemCategory =
  | 'weapon'
  | 'armor'
  | 'missile'
  | 'wand'
  | 'ring'
  | 'artifact'
  | 'potion'
  | 'scroll'
  | 'seed'
  | 'food'
  | 'waterskin'
  | 'key'
  | 'gold'
  | 'bag'
  | 'misc';

export interface ItemTemplate {
  readonly itemTypeId: string;
  readonly category: ItemCategory;
  readonly spriteId: string;
  readonly nameKey: string;
  readonly descKey: string;
  readonly stackable: boolean;
  readonly bagId: BagId;
  readonly quickslotKind: QuickslotKind;
  readonly tier?: number;
  readonly minDmg?: number;
  readonly maxDmg?: number;
  readonly drMax?: number;
  readonly baseStrReq?: number;
  readonly delayFactor?: number;
  readonly reach?: number;
  readonly surpriseBonus?: boolean;
  readonly hitSound?: string;
  readonly maxCharges?: number;
  readonly weaponAbility?: 'lunge' | 'cleave' | 'sneak' | 'combo' | 'guard';
  readonly defaultAction?: string;
  readonly actions: readonly string[];
  readonly unique?: boolean;
}

export interface ItemInstance {
  id: string;
  itemTypeId: string;
  quantity: number;
  level: number;
  identified: boolean;
  cursed: boolean;
  cursedKnown: boolean;
  equipped: boolean;
  charges?: number;
  maxCharges?: number;
  /** Attached BrokenSeal shield metadata on Armor or imbued wand on Mage's Staff. */
  hasBrokenSeal?: boolean;
  imbuedWandType?: string;
  /** Enchantment or Glyph identifier if applied (e.g., via Arcane Stylus). */
  glyph?: string;
  enchantment?: string;
  /** Waterskin dewdrop volume (`0..20`). */
  volume?: number;
}

export const WATERSKIN_MAX_VOLUME = 20 as const;

export const ITEM_CATALOG: Readonly<Record<string, ItemTemplate>> = {
  // ---- T1 Starter Melee Weapons (6 classes) ----
  worn_shortsword: {
    itemTypeId: 'worn_shortsword',
    category: 'weapon',
    spriteId: 'worn_shortsword',
    nameKey: 'items.weapon.melee.wornshortsword.name',
    descKey: 'items.weapon.melee.wornshortsword.desc',
    stackable: false,
    bagId: 'backpack',
    quickslotKind: 'weapon',
    tier: 1,
    minDmg: 1,
    maxDmg: 10,
    baseStrReq: 10,
    delayFactor: 1.0,
    reach: 1,
    hitSound: SOUND_IDS.HIT_SLASH,
    defaultAction: 'EQUIP',
    actions: ['EQUIP', 'DROP', 'THROW'],
  },
  mages_staff: {
    itemTypeId: 'mages_staff',
    category: 'weapon',
    spriteId: 'mages_staff',
    nameKey: 'items.weapon.melee.magesstaff.name',
    descKey: 'items.weapon.melee.magesstaff.desc',
    stackable: false,
    bagId: 'backpack',
    quickslotKind: 'wand',
    tier: 1,
    minDmg: 1,
    maxDmg: 8,
    baseStrReq: 10,
    delayFactor: 1.0,
    reach: 1,
    maxCharges: 4,
    hitSound: SOUND_IDS.HIT_CRUSH,
    defaultAction: 'ZAP',
    actions: ['ZAP', 'EQUIP', 'DROP'],
    unique: true,
  },
  dagger: {
    itemTypeId: 'dagger',
    category: 'weapon',
    spriteId: 'dagger',
    nameKey: 'items.weapon.melee.dagger.name',
    descKey: 'items.weapon.melee.dagger.desc',
    stackable: false,
    bagId: 'backpack',
    quickslotKind: 'weapon',
    tier: 1,
    minDmg: 1,
    maxDmg: 8,
    baseStrReq: 10,
    delayFactor: 1.0,
    reach: 1,
    surpriseBonus: true,
    hitSound: SOUND_IDS.HIT_STAB,
    defaultAction: 'EQUIP',
    actions: ['EQUIP', 'DROP', 'THROW'],
  },
  gloves: {
    itemTypeId: 'gloves',
    category: 'weapon',
    spriteId: 'gloves',
    nameKey: 'items.weapon.melee.gloves.name',
    descKey: 'items.weapon.melee.gloves.desc',
    stackable: false,
    bagId: 'backpack',
    quickslotKind: 'weapon',
    tier: 1,
    minDmg: 1,
    maxDmg: 5,
    baseStrReq: 10,
    delayFactor: 0.5, // Fast 0.5x attack delay!
    reach: 1,
    hitSound: SOUND_IDS.HIT,
    defaultAction: 'EQUIP',
    actions: ['EQUIP', 'DROP', 'THROW'],
  },
  rapier: {
    itemTypeId: 'rapier',
    category: 'weapon',
    spriteId: 'rapier',
    nameKey: 'items.weapon.melee.rapier.name',
    descKey: 'items.weapon.melee.rapier.desc',
    stackable: false,
    bagId: 'backpack',
    quickslotKind: 'weapon',
    tier: 1,
    minDmg: 1,
    maxDmg: 8,
    baseStrReq: 10,
    delayFactor: 1.0,
    reach: 1,
    maxCharges: 3,
    weaponAbility: 'lunge',
    hitSound: SOUND_IDS.HIT_STAB,
    defaultAction: 'ABILITY',
    actions: ['ABILITY', 'EQUIP', 'DROP', 'THROW'],
  },
  cudgel: {
    itemTypeId: 'cudgel',
    category: 'weapon',
    spriteId: 'cudgel',
    nameKey: 'items.weapon.melee.cudgel.name',
    descKey: 'items.weapon.melee.cudgel.desc',
    stackable: false,
    bagId: 'backpack',
    quickslotKind: 'weapon',
    tier: 1,
    minDmg: 1,
    maxDmg: 8,
    baseStrReq: 10,
    delayFactor: 1.0,
    reach: 1,
    hitSound: SOUND_IDS.HIT_CRUSH,
    defaultAction: 'EQUIP',
    actions: ['EQUIP', 'DROP', 'THROW'],
  },

  // ---- T2 Sewers Melee Weapons ----
  shortsword: {
    itemTypeId: 'shortsword',
    category: 'weapon',
    spriteId: 'shortsword',
    nameKey: 'items.weapon.melee.shortsword.name',
    descKey: 'items.weapon.melee.shortsword.desc',
    stackable: false,
    bagId: 'backpack',
    quickslotKind: 'weapon',
    tier: 2,
    minDmg: 2,
    maxDmg: 15,
    baseStrReq: 12,
    delayFactor: 1.0,
    reach: 1,
    hitSound: SOUND_IDS.HIT_SLASH,
    defaultAction: 'EQUIP',
    actions: ['EQUIP', 'DROP', 'THROW'],
  },
  hand_axe: {
    itemTypeId: 'hand_axe',
    category: 'weapon',
    spriteId: 'hand_axe',
    nameKey: 'items.weapon.melee.handaxe.name',
    descKey: 'items.weapon.melee.handaxe.desc',
    stackable: false,
    bagId: 'backpack',
    quickslotKind: 'weapon',
    tier: 2,
    minDmg: 2,
    maxDmg: 12,
    baseStrReq: 12,
    delayFactor: 1.0,
    reach: 1,
    hitSound: SOUND_IDS.HIT_SLASH,
    defaultAction: 'EQUIP',
    actions: ['EQUIP', 'DROP', 'THROW'],
  },
  spear: {
    itemTypeId: 'spear',
    category: 'weapon',
    spriteId: 'spear',
    nameKey: 'items.weapon.melee.spear.name',
    descKey: 'items.weapon.melee.spear.desc',
    stackable: false,
    bagId: 'backpack',
    quickslotKind: 'weapon',
    tier: 2,
    minDmg: 2,
    maxDmg: 20,
    baseStrReq: 12,
    delayFactor: 1.5,
    reach: 2,
    hitSound: SOUND_IDS.HIT_STAB,
    defaultAction: 'EQUIP',
    actions: ['EQUIP', 'DROP', 'THROW'],
  },
  quarterstaff: {
    itemTypeId: 'quarterstaff',
    category: 'weapon',
    spriteId: 'quarterstaff',
    nameKey: 'items.weapon.melee.quarterstaff.name',
    descKey: 'items.weapon.melee.quarterstaff.desc',
    stackable: false,
    bagId: 'backpack',
    quickslotKind: 'weapon',
    tier: 2,
    minDmg: 2,
    maxDmg: 12,
    baseStrReq: 12,
    delayFactor: 1.0,
    reach: 1,
    hitSound: SOUND_IDS.HIT_CRUSH,
    defaultAction: 'EQUIP',
    actions: ['EQUIP', 'DROP', 'THROW'],
  },
  dirk: {
    itemTypeId: 'dirk',
    category: 'weapon',
    spriteId: 'dirk',
    nameKey: 'items.weapon.melee.dirk.name',
    descKey: 'items.weapon.melee.dirk.desc',
    stackable: false,
    bagId: 'backpack',
    quickslotKind: 'weapon',
    tier: 2,
    minDmg: 2,
    maxDmg: 12,
    baseStrReq: 12,
    delayFactor: 1.0,
    reach: 1,
    surpriseBonus: true,
    hitSound: SOUND_IDS.HIT_STAB,
    defaultAction: 'EQUIP',
    actions: ['EQUIP', 'DROP', 'THROW'],
  },

  // ---- Armor (T1–T3) ----
  cloth_armor: {
    itemTypeId: 'cloth_armor',
    category: 'armor',
    spriteId: 'cloth_armor',
    nameKey: 'items.armor.clotharmor.name',
    descKey: 'items.armor.clotharmor.desc',
    stackable: false,
    bagId: 'backpack',
    quickslotKind: 'item',
    tier: 1,
    drMax: 2,
    baseStrReq: 10,
    defaultAction: 'EQUIP',
    actions: ['EQUIP', 'DROP'],
  },
  leather_armor: {
    itemTypeId: 'leather_armor',
    category: 'armor',
    spriteId: 'leather_armor',
    nameKey: 'items.armor.leatherarmor.name',
    descKey: 'items.armor.leatherarmor.desc',
    stackable: false,
    bagId: 'backpack',
    quickslotKind: 'item',
    tier: 2,
    drMax: 4,
    baseStrReq: 12,
    defaultAction: 'EQUIP',
    actions: ['EQUIP', 'DROP'],
  },
  mail_armor: {
    itemTypeId: 'mail_armor',
    category: 'armor',
    spriteId: 'mail_armor',
    nameKey: 'items.armor.mailarmor.name',
    descKey: 'items.armor.mailarmor.desc',
    stackable: false,
    bagId: 'backpack',
    quickslotKind: 'item',
    tier: 3,
    drMax: 6,
    baseStrReq: 14,
    defaultAction: 'EQUIP',
    actions: ['EQUIP', 'DROP'],
  },

  // ---- Class Uniques & Artifacts ----
  broken_seal: {
    itemTypeId: 'broken_seal',
    category: 'misc',
    spriteId: 'broken_seal',
    nameKey: 'items.brokenseal.name',
    descKey: 'items.brokenseal.desc',
    stackable: false,
    bagId: 'backpack',
    quickslotKind: 'item',
    defaultAction: 'AFFIX',
    actions: ['AFFIX'],
    unique: true,
  },
  spirit_bow: {
    itemTypeId: 'spirit_bow',
    category: 'missile',
    spriteId: 'spirit_bow',
    nameKey: 'items.weapon.spiritbow.name',
    descKey: 'items.weapon.spiritbow.desc',
    stackable: false,
    bagId: 'magical_holster',
    quickslotKind: 'missile',
    tier: 1,
    minDmg: 1,
    maxDmg: 6,
    delayFactor: 1.0,
    hitSound: SOUND_IDS.ATK_SPIRITBOW,
    defaultAction: 'SHOOT',
    actions: ['SHOOT'],
    unique: true,
  },
  cloak_of_shadows: {
    itemTypeId: 'cloak_of_shadows',
    category: 'artifact',
    spriteId: 'cloak_of_shadows',
    nameKey: 'items.artifacts.cloakofshadows.name',
    descKey: 'items.artifacts.cloakofshadows.desc',
    stackable: false,
    bagId: 'backpack',
    quickslotKind: 'artifact',
    maxCharges: 3,
    defaultAction: 'STEALTH',
    actions: ['STEALTH', 'EQUIP', 'UNEQUIP'],
    unique: true,
  },
  holy_tome: {
    itemTypeId: 'holy_tome',
    category: 'artifact',
    spriteId: 'holy_tome',
    nameKey: 'items.artifacts.holytome.name',
    descKey: 'items.artifacts.holytome.desc',
    stackable: false,
    bagId: 'backpack',
    quickslotKind: 'artifact',
    maxCharges: 3,
    defaultAction: 'CAST',
    actions: ['CAST', 'EQUIP', 'UNEQUIP'],
    unique: true,
  },

  // ---- Missiles ----
  throwing_stone: {
    itemTypeId: 'throwing_stone',
    category: 'missile',
    spriteId: 'throwing_stone',
    nameKey: 'items.weapon.missiles.throwingstone.name',
    descKey: 'items.weapon.missiles.throwingstone.desc',
    stackable: true,
    bagId: 'magical_holster',
    quickslotKind: 'missile',
    tier: 1,
    minDmg: 2,
    maxDmg: 5,
    hitSound: SOUND_IDS.HIT_CRUSH,
    defaultAction: 'THROW',
    actions: ['THROW', 'DROP'],
  },
  throwing_knife: {
    itemTypeId: 'throwing_knife',
    category: 'missile',
    spriteId: 'throwing_knife',
    nameKey: 'items.weapon.missiles.throwingknife.name',
    descKey: 'items.weapon.missiles.throwingknife.desc',
    stackable: true,
    bagId: 'magical_holster',
    quickslotKind: 'missile',
    tier: 1,
    minDmg: 2,
    maxDmg: 6,
    surpriseBonus: true,
    hitSound: SOUND_IDS.HIT_STAB,
    defaultAction: 'THROW',
    actions: ['THROW', 'DROP'],
  },
  throwing_spike: {
    itemTypeId: 'throwing_spike',
    category: 'missile',
    spriteId: 'throwing_spike',
    nameKey: 'items.weapon.missiles.throwingspike.name',
    descKey: 'items.weapon.missiles.throwingspike.desc',
    stackable: true,
    bagId: 'magical_holster',
    quickslotKind: 'missile',
    tier: 1,
    minDmg: 2,
    maxDmg: 5,
    hitSound: SOUND_IDS.HIT_STAB,
    defaultAction: 'THROW',
    actions: ['THROW', 'DROP'],
  },
  fishing_spear: {
    itemTypeId: 'fishing_spear',
    category: 'missile',
    spriteId: 'fishing_spear',
    nameKey: 'items.weapon.missiles.fishingspear.name',
    descKey: 'items.weapon.missiles.fishingspear.desc',
    stackable: true,
    bagId: 'magical_holster',
    quickslotKind: 'missile',
    tier: 2,
    minDmg: 3,
    maxDmg: 10,
    hitSound: SOUND_IDS.HIT_STAB,
    defaultAction: 'THROW',
    actions: ['THROW', 'DROP'],
  },

  // ---- Wands ----
  wand_magic_missile: {
    itemTypeId: 'wand_magic_missile',
    category: 'wand',
    spriteId: 'wand_magic_missile',
    nameKey: 'items.wands.wandofmagicmissile.name',
    descKey: 'items.wands.wandofmagicmissile.desc',
    stackable: false,
    bagId: 'magical_holster',
    quickslotKind: 'wand',
    minDmg: 2,
    maxDmg: 8,
    maxCharges: 3,
    hitSound: SOUND_IDS.HIT_MAGIC,
    defaultAction: 'ZAP',
    actions: ['ZAP', 'DROP', 'THROW'],
  },
  wand_frost: {
    itemTypeId: 'wand_frost',
    category: 'wand',
    spriteId: 'wand_frost',
    nameKey: 'items.wands.wandoffrost.name',
    descKey: 'items.wands.wandoffrost.desc',
    stackable: false,
    bagId: 'magical_holster',
    quickslotKind: 'wand',
    minDmg: 2,
    maxDmg: 8,
    maxCharges: 3,
    hitSound: SOUND_IDS.HIT_MAGIC,
    defaultAction: 'ZAP',
    actions: ['ZAP', 'DROP', 'THROW'],
  },
  wand_fireblast: {
    itemTypeId: 'wand_fireblast',
    category: 'wand',
    spriteId: 'wand_fireblast',
    nameKey: 'items.wands.wandoffireblast.name',
    descKey: 'items.wands.wandoffireblast.desc',
    stackable: false,
    bagId: 'magical_holster',
    quickslotKind: 'wand',
    minDmg: 2,
    maxDmg: 8,
    maxCharges: 3,
    hitSound: SOUND_IDS.BURNING,
    defaultAction: 'ZAP',
    actions: ['ZAP', 'DROP', 'THROW'],
  },
  wand_lightning: {
    itemTypeId: 'wand_lightning',
    category: 'wand',
    spriteId: 'wand_lightning',
    nameKey: 'items.wands.wandoflightning.name',
    descKey: 'items.wands.wandoflightning.desc',
    stackable: false,
    bagId: 'magical_holster',
    quickslotKind: 'wand',
    minDmg: 5,
    maxDmg: 10,
    maxCharges: 3,
    hitSound: SOUND_IDS.LIGHTNING,
    defaultAction: 'ZAP',
    actions: ['ZAP', 'DROP', 'THROW'],
  },

  // ---- Waterskin & Food ----
  waterskin: {
    itemTypeId: 'waterskin',
    category: 'waterskin',
    spriteId: 'waterskin',
    nameKey: 'items.waterskin.name',
    descKey: 'items.waterskin.desc',
    stackable: false,
    bagId: 'backpack',
    quickslotKind: 'potion',
    maxCharges: WATERSKIN_MAX_VOLUME,
    defaultAction: 'DRINK',
    actions: ['DRINK'],
    unique: true,
  },
  dewdrop: {
    itemTypeId: 'dewdrop',
    category: 'misc',
    spriteId: 'dewdrop',
    nameKey: 'items.dewdrop.name',
    descKey: 'items.dewdrop.desc',
    stackable: true,
    bagId: 'velvet_pouch',
    quickslotKind: 'item',
    actions: [],
  },
  ration: {
    itemTypeId: 'ration',
    category: 'food',
    spriteId: 'ration',
    nameKey: 'items.food.food.name',
    descKey: 'items.food.food.desc',
    stackable: true,
    bagId: 'backpack',
    quickslotKind: 'food',
    defaultAction: 'EAT',
    actions: ['EAT', 'DROP', 'THROW'],
  },
  mystery_meat: {
    itemTypeId: 'mystery_meat',
    category: 'food',
    spriteId: 'mystery_meat',
    nameKey: 'items.food.mysterymeat.name',
    descKey: 'items.food.mysterymeat.desc',
    stackable: true,
    bagId: 'backpack',
    quickslotKind: 'food',
    defaultAction: 'EAT',
    actions: ['EAT', 'DROP', 'THROW'],
  },
  pasty: {
    itemTypeId: 'pasty',
    category: 'food',
    spriteId: 'pasty',
    nameKey: 'items.food.pasty.name',
    descKey: 'items.food.pasty.desc',
    stackable: true,
    bagId: 'backpack',
    quickslotKind: 'food',
    defaultAction: 'EAT',
    actions: ['EAT', 'DROP', 'THROW'],
  },

  // ---- 12 Base Potions + Elixir of Feather Fall ----
  ...Object.fromEntries(
    [
      ['potion_healing', 'potionofhealing'],
      ['potion_strength', 'potionofstrength'],
      ['potion_liquid_flame', 'potionofliquidflame'],
      ['potion_frost', 'potionoffrost'],
      ['potion_toxic_gas', 'potionoftoxicgas'],
      ['potion_paralytic_gas', 'potionofparalyticgas'],
      ['potion_purity', 'potionofpurity'],
      ['potion_levitation', 'potionoflevitation'],
      ['potion_mind_vision', 'potionofmindvision'],
      ['potion_invisibility', 'potionofinvisibility'],
      ['potion_experience', 'potionofexperience'],
      ['potion_haste', 'potionofhaste'],
      ['elixir_feather_fall', 'elixiroffeatherfall'],
    ].map(([id, key]) => [
      id,
      {
        itemTypeId: id,
        category: 'potion' as const,
        spriteId: id,
        nameKey: `items.potions.${key}.name`,
        descKey: `items.potions.${key}.desc`,
        stackable: true,
        bagId: 'potion_bandolier' as const,
        quickslotKind: 'potion' as const,
        defaultAction: 'DRINK',
        actions: ['DRINK', 'THROW', 'DROP'],
      },
    ]),
  ),

  // ---- 12 Base Scrolls ----
  ...Object.fromEntries(
    [
      ['scroll_identify', 'scrollofidentify'],
      ['scroll_upgrade', 'scrollofupgrade'],
      ['scroll_remove_curse', 'scrollofremovecurse'],
      ['scroll_magic_mapping', 'scrollofmagicmapping'],
      ['scroll_teleportation', 'scrollofteleportation'],
      ['scroll_rage', 'scrollofrage'],
      ['scroll_lullaby', 'scrolloflullaby'],
      ['scroll_mirror_image', 'scrollofmirrorimage'],
      ['scroll_recharging', 'scrollofrecharging'],
      ['scroll_retribution', 'scrollofretribution'],
      ['scroll_terror', 'scrollofterror'],
      ['scroll_transmutation', 'scrolloftransmutation'],
    ].map(([id, key]) => [
      id,
      {
        itemTypeId: id,
        category: 'scroll' as const,
        spriteId: id,
        nameKey: `items.scrolls.${key}.name`,
        descKey: `items.scrolls.${key}.desc`,
        stackable: true,
        bagId: 'scroll_holder' as const,
        quickslotKind: 'scroll' as const,
        defaultAction: 'READ',
        actions: ['READ', 'DROP', 'THROW'],
      },
    ]),
  ),

  // ---- 12 Rings ----
  ...Object.fromEntries(
    [
      'accuracy',
      'arcana',
      'elements',
      'energy',
      'evasion',
      'force',
      'furor',
      'haste',
      'might',
      'sharpshooting',
      'tenacity',
      'wealth',
    ].map((kind) => [
      `ring_${kind}`,
      {
        itemTypeId: `ring_${kind}`,
        category: 'ring' as const,
        spriteId: `ring_${kind}`,
        nameKey: `items.rings.ringof${kind}.name`,
        descKey: `items.rings.ringof${kind}.desc`,
        stackable: false,
        bagId: 'backpack' as const,
        quickslotKind: 'item' as const,
        defaultAction: 'EQUIP',
        actions: ['EQUIP', 'DROP', 'THROW'],
      },
    ]),
  ),

  // ---- 8 Sewers Seeds ----
  ...Object.fromEntries(
    ['sungrass', 'firebloom', 'icecap', 'sorrowmoss', 'swiftthistle', 'earthroot', 'fadeleaf', 'blindweed'].map(
      (plant) => [
        `seed_${plant}`,
        {
          itemTypeId: `seed_${plant}`,
          category: 'seed' as const,
          spriteId: `seed_${plant}`,
          nameKey: `plants.${plant}$seed.name`,
          descKey: `plants.${plant}$seed.desc`,
          stackable: true,
          bagId: 'velvet_pouch' as const,
          quickslotKind: 'seed' as const,
          defaultAction: 'THROW',
          actions: ['THROW', 'PLANT', 'DROP'],
        },
      ],
    ),
  ),

  // ---- Utility, Keys, Currency, Boss Drops, Bags ----
  arcane_stylus: {
    itemTypeId: 'arcane_stylus',
    category: 'misc',
    spriteId: 'arcane_stylus',
    nameKey: 'items.stylus.name',
    descKey: 'items.stylus.desc',
    stackable: true,
    bagId: 'backpack',
    quickslotKind: 'item',
    defaultAction: 'INSCRIBE',
    actions: ['INSCRIBE', 'DROP', 'THROW'],
  },
  torch: {
    itemTypeId: 'torch',
    category: 'misc',
    spriteId: 'torch',
    nameKey: 'items.torch.name',
    descKey: 'items.torch.desc',
    stackable: true,
    bagId: 'backpack',
    quickslotKind: 'item',
    defaultAction: 'LIGHT',
    actions: ['LIGHT', 'DROP', 'THROW'],
  },
  goo_blob: {
    itemTypeId: 'goo_blob',
    category: 'misc',
    spriteId: 'goo_blob',
    nameKey: 'items.quest.gooblob.name',
    descKey: 'items.quest.gooblob.desc',
    stackable: true,
    bagId: 'backpack',
    quickslotKind: 'item',
    actions: ['DROP', 'THROW'],
  },
  gold: {
    itemTypeId: 'gold',
    category: 'gold',
    spriteId: 'gold',
    nameKey: 'items.gold.name',
    descKey: 'items.gold.desc',
    stackable: true,
    bagId: 'backpack',
    quickslotKind: 'item',
    actions: [],
  },
  iron_key: {
    itemTypeId: 'iron_key',
    category: 'key',
    spriteId: 'iron_key',
    nameKey: 'items.keys.ironkey.name',
    descKey: 'items.keys.ironkey.desc',
    stackable: true,
    bagId: 'backpack',
    quickslotKind: 'item',
    actions: [],
  },
  golden_key: {
    itemTypeId: 'golden_key',
    category: 'key',
    spriteId: 'golden_key',
    nameKey: 'items.keys.goldenkey.name',
    descKey: 'items.keys.goldenkey.desc',
    stackable: true,
    bagId: 'backpack',
    quickslotKind: 'item',
    actions: [],
  },
  crystal_key: {
    itemTypeId: 'crystal_key',
    category: 'key',
    spriteId: 'crystal_key',
    nameKey: 'items.keys.crystalkey.name',
    descKey: 'items.keys.crystalkey.desc',
    stackable: true,
    bagId: 'backpack',
    quickslotKind: 'item',
    actions: [],
  },
  worn_key: {
    itemTypeId: 'worn_key',
    category: 'key',
    spriteId: 'worn_key',
    nameKey: 'items.keys.wornkey.name',
    descKey: 'items.keys.wornkey.desc',
    stackable: true,
    bagId: 'backpack',
    quickslotKind: 'item',
    actions: [],
  },
  velvet_pouch: {
    itemTypeId: 'velvet_pouch',
    category: 'bag',
    spriteId: 'velvet_pouch',
    nameKey: 'items.bags.velvetpouch.name',
    descKey: 'items.bags.velvetpouch.desc',
    stackable: false,
    bagId: 'velvet_pouch',
    quickslotKind: 'item',
    actions: [],
    unique: true,
  },
  scroll_holder: {
    itemTypeId: 'scroll_holder',
    category: 'bag',
    spriteId: 'scroll_holder',
    nameKey: 'items.bags.scrollholder.name',
    descKey: 'items.bags.scrollholder.desc',
    stackable: false,
    bagId: 'scroll_holder',
    quickslotKind: 'item',
    actions: [],
    unique: true,
  },
  potion_bandolier: {
    itemTypeId: 'potion_bandolier',
    category: 'bag',
    spriteId: 'potion_bandolier',
    nameKey: 'items.bags.potionbandolier.name',
    descKey: 'items.bags.potionbandolier.desc',
    stackable: false,
    bagId: 'potion_bandolier',
    quickslotKind: 'item',
    actions: [],
    unique: true,
  },
  magical_holster: {
    itemTypeId: 'magical_holster',
    category: 'bag',
    spriteId: 'magical_holster',
    nameKey: 'items.bags.magicalholster.name',
    descKey: 'items.bags.magicalholster.desc',
    stackable: false,
    bagId: 'magical_holster',
    quickslotKind: 'item',
    actions: [],
    unique: true,
  },
};

export function getItemTemplate(itemTypeId: string): ItemTemplate {
  return ITEM_CATALOG[itemTypeId] ?? ITEM_CATALOG.gold!;
}

/** Computes effective strength requirement for weapons/armor (`baseStrReq - floor((sqrt(8*lvl+1)-1)/2)`). */
export function getItemStrReq(item: ItemInstance): number {
  const tpl = getItemTemplate(item.itemTypeId);
  const base = tpl.baseStrReq ?? 10;
  const lvl = Math.max(0, item.level);
  const reduction = Math.floor((Math.sqrt(8 * lvl + 1) - 1) / 2);
  return Math.max(1, base - reduction);
}

/** Computes weapon min/max damage scaled by level (or hero level for `spirit_bow`). */
export function getWeaponDamageBounds(item: ItemInstance, heroLevel = 1): { min: number; max: number } {
  const tpl = getItemTemplate(item.itemTypeId);
  const tier = tpl.tier ?? 1;
  if (item.itemTypeId === 'spirit_bow') {
    const bowLvl = Math.floor(heroLevel / 5);
    return { min: 1 + bowLvl, max: 6 + bowLvl * 2 };
  }
  const lvl = Math.max(0, item.level);
  const min = (tpl.minDmg ?? 1) + lvl;
  const max = (tpl.maxDmg ?? 6) + lvl * (tier + 1);
  return { min, max };
}

/** Computes armor max DR (`drMax + level * tier`, plus +1 for BrokenSeal). */
export function getArmorDrMax(item: ItemInstance): number {
  const tpl = getItemTemplate(item.itemTypeId);
  const tier = tpl.tier ?? 1;
  const base = (tpl.drMax ?? 2) + Math.max(0, item.level) * tier;
  return base + (item.hasBrokenSeal ? 1 : 0);
}

export function createItemInstance(
  id: string,
  itemTypeId: string,
  opts: Partial<Omit<ItemInstance, 'id' | 'itemTypeId'>> = {},
): ItemInstance {
  const tpl = getItemTemplate(itemTypeId);
  const instance: ItemInstance = {
    id,
    itemTypeId: tpl.itemTypeId,
    quantity: opts.quantity ?? 1,
    level: opts.level ?? 0,
    identified: opts.identified ?? (tpl.category !== 'potion' && tpl.category !== 'scroll' && tpl.category !== 'ring'),
    cursed: opts.cursed ?? false,
    cursedKnown: opts.cursedKnown ?? true,
    equipped: opts.equipped ?? false,
  };
  if (tpl.maxCharges !== undefined) {
    instance.maxCharges = opts.maxCharges ?? tpl.maxCharges;
    instance.charges = opts.charges ?? (tpl.category === 'waterskin' ? 0 : instance.maxCharges);
  }
  if (tpl.category === 'waterskin') {
    instance.volume = opts.volume ?? 0;
    instance.charges = instance.volume;
    instance.maxCharges = WATERSKIN_MAX_VOLUME;
  }
  if (opts.hasBrokenSeal) instance.hasBrokenSeal = true;
  if (opts.imbuedWandType) instance.imbuedWandType = opts.imbuedWandType;
  if (opts.glyph) instance.glyph = opts.glyph;
  if (opts.enchantment) instance.enchantment = opts.enchantment;
  return instance;
}

export function toItemSnapshot(
  item: ItemInstance,
  status: ItemStatusHandler,
  ownedBags: ReadonlySet<BagId>,
): ItemSnapshot {
  const tpl = getItemTemplate(item.itemTypeId);
  const isId = item.identified || status.isKnown(item.itemTypeId);
  const effectiveBag: BagId = ownedBags.has(tpl.bagId) ? tpl.bagId : 'backpack';
  const actions = [...tpl.actions];
  if (item.equipped) {
    const eqIdx = actions.indexOf('EQUIP');
    if (eqIdx >= 0) actions[eqIdx] = 'UNEQUIP';
  }
  return {
    id: item.id,
    itemTypeId: item.itemTypeId,
    spriteId: tpl.spriteId,
    nameKey: isId ? tpl.nameKey : `items.unknown.${tpl.category}.${status.getDisguiseLabel(item.itemTypeId) ?? 'mystery'}`,
    descKey: tpl.descKey,
    quantity: item.quantity,
    level: item.level,
    identified: isId,
    cursed: item.cursed,
    cursedKnown: item.cursedKnown,
    equipped: item.equipped,
    charges: tpl.category === 'waterskin' ? (item.volume ?? 0) : item.charges,
    maxCharges: tpl.category === 'waterskin' ? WATERSKIN_MAX_VOLUME : item.maxCharges,
    actions,
    defaultAction: tpl.defaultAction,
    bagId: effectiveBag,
    quickslotKind: tpl.quickslotKind,
  };
}
