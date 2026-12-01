/**
 * Per-run randomized 12-color Potion / 12-rune Scroll / 12-gem Ring identification pools
 * matching SPD v4.0.3 (`items/ItemStatusHandler.java`).
 */
import type { HeroClassId } from '@spd/shared';
import type { SeededRng } from '../rng/seeded-rng.ts';

export const POTION_TYPES = [
  'potion_healing',
  'potion_strength',
  'potion_liquid_flame',
  'potion_frost',
  'potion_toxic_gas',
  'potion_paralytic_gas',
  'potion_purity',
  'potion_levitation',
  'potion_mind_vision',
  'potion_invisibility',
  'potion_experience',
  'potion_haste',
] as const;

export const POTION_COLORS = [
  'crimson',
  'amber',
  'golden',
  'jade',
  'turquoise',
  'azure',
  'indigo',
  'magenta',
  'bistre',
  'charcoal',
  'silver',
  'ivory',
] as const;

export const SCROLL_TYPES = [
  'scroll_identify',
  'scroll_upgrade',
  'scroll_remove_curse',
  'scroll_magic_mapping',
  'scroll_teleportation',
  'scroll_rage',
  'scroll_lullaby',
  'scroll_mirror_image',
  'scroll_recharging',
  'scroll_retribution',
  'scroll_terror',
  'scroll_transmutation',
] as const;

export const SCROLL_RUNES = [
  'KAUNAN',
  'SOWILO',
  'LAGUZ',
  'YNGVI',
  'GYFU',
  'RAIDO',
  'ISAZ',
  'MANNAZ',
  'NAUDIZ',
  'BERKANAN',
  'ODAL',
  'TIWAZ',
] as const;

export const RING_TYPES = [
  'ring_accuracy',
  'ring_arcana',
  'ring_elements',
  'ring_energy',
  'ring_evasion',
  'ring_force',
  'ring_furor',
  'ring_haste',
  'ring_might',
  'ring_sharpshooting',
  'ring_tenacity',
  'ring_wealth',
] as const;

export const RING_GEMS = [
  'garnet',
  'ruby',
  'topaz',
  'emerald',
  'onyx',
  'opal',
  'tourmaline',
  'sapphire',
  'amethyst',
  'quartz',
  'agate',
  'diamond',
] as const;

export interface SerializedItemStatus {
  readonly potionLabels: Record<string, string>;
  readonly scrollLabels: Record<string, string>;
  readonly ringLabels: Record<string, string>;
  readonly known: string[];
}

/** Pre-identified class consumables matching SPD v4.0.3 `HeroClass.java`. */
export const CLASS_PRE_IDENTIFIED: Readonly<Record<HeroClassId, readonly string[]>> = {
  warrior: ['scroll_identify', 'potion_healing', 'scroll_rage'],
  mage: ['scroll_identify', 'scroll_upgrade', 'potion_liquid_flame'],
  rogue: ['scroll_identify', 'scroll_magic_mapping', 'potion_invisibility'],
  huntress: ['scroll_identify', 'potion_mind_vision', 'scroll_lullaby'],
  duelist: ['scroll_identify', 'potion_strength', 'scroll_mirror_image'],
  cleric: ['scroll_identify', 'potion_purity', 'scroll_remove_curse'],
};

export class ItemStatusHandler {
  private potionLabels: Record<string, string> = {};
  private scrollLabels: Record<string, string> = {};
  private ringLabels: Record<string, string> = {};
  private known: Set<string> = new Set();

  constructor(rng?: SeededRng, heroClass?: HeroClassId) {
    if (rng) {
      const colors = rng.shuffle([...POTION_COLORS]);
      POTION_TYPES.forEach((p, idx) => {
        this.potionLabels[p] = colors[idx]!;
      });
      const runes = rng.shuffle([...SCROLL_RUNES]);
      SCROLL_TYPES.forEach((s, idx) => {
        this.scrollLabels[s] = runes[idx]!;
      });
      const gems = rng.shuffle([...RING_GEMS]);
      RING_TYPES.forEach((r, idx) => {
        this.ringLabels[r] = gems[idx]!;
      });
    }
    this.known.add('scroll_identify');
    if (heroClass) {
      for (const id of CLASS_PRE_IDENTIFIED[heroClass]) {
        this.known.add(id);
      }
    }
  }

  isKnown(itemTypeId: string): boolean {
    if (
      !(itemTypeId in this.potionLabels) &&
      !(itemTypeId in this.scrollLabels) &&
      !(itemTypeId in this.ringLabels)
    ) {
      return true;
    }
    return this.known.has(itemTypeId);
  }

  identify(itemTypeId: string): boolean {
    if (this.known.has(itemTypeId)) return false;
    this.known.add(itemTypeId);
    return true;
  }

  getDisguiseLabel(itemTypeId: string): string | null {
    return (
      this.potionLabels[itemTypeId] ??
      this.scrollLabels[itemTypeId] ??
      this.ringLabels[itemTypeId] ??
      null
    );
  }

  getAllMappings(): {
    potions: Readonly<Record<string, string>>;
    scrolls: Readonly<Record<string, string>>;
    rings: Readonly<Record<string, string>>;
  } {
    return {
      potions: { ...this.potionLabels },
      scrolls: { ...this.scrollLabels },
      rings: { ...this.ringLabels },
    };
  }

  serialize(): SerializedItemStatus {
    return {
      potionLabels: { ...this.potionLabels },
      scrollLabels: { ...this.scrollLabels },
      ringLabels: { ...this.ringLabels },
      known: Array.from(this.known).sort(),
    };
  }

  static deserialize(data: SerializedItemStatus): ItemStatusHandler {
    const h = new ItemStatusHandler();
    h.potionLabels = { ...data.potionLabels };
    h.scrollLabels = { ...data.scrollLabels };
    h.ringLabels = { ...data.ringLabels };
    h.known = new Set(data.known);
    return h;
  }
}
