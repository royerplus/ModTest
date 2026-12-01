/**
 * Hero `Belongings` (20-slot Backpack + +1 slot per sub-bag, 6 Quickslots, Equipment slots,
 * Cursed unequip lock) and ground `GroundHeap` containers matching SPD v4.0.3.
 */
import type {
  BagId,
  HeapSnapshot,
  HeapType,
  KeyCounts,
  QuickslotSnapshot,
} from '@spd/shared';
import {
  WATERSKIN_MAX_VOLUME,
  getItemTemplate,
  type ItemInstance,
} from './item-catalog.ts';
import type { ItemStatusHandler } from './item-status.ts';

export const BACKPACK_BASE_CAPACITY = 20 as const;
export const QUICKSLOT_COUNT = 6 as const;

export interface GroundHeap {
  pos: number;
  heapType: HeapType;
  items: ItemInstance[];
}

export interface SerializedBelongings {
  readonly weaponId: string | null;
  readonly armorId: string | null;
  readonly artifactId: string | null;
  readonly ringId: string | null;
  readonly miscId: string | null;
  readonly items: ItemInstance[];
  readonly ownedBags: BagId[];
  readonly quickslots: Array<string | null>;
  readonly selectedQuickslot: number;
  readonly keys: KeyCounts;
  readonly gold: number;
}

export class Belongings {
  weaponId: string | null = null;
  armorId: string | null = null;
  artifactId: string | null = null;
  ringId: string | null = null;
  miscId: string | null = null;

  items: ItemInstance[] = [];
  ownedBags: Set<BagId> = new Set(['backpack', 'velvet_pouch']);
  quickslots: Array<string | null> = Array.from({ length: QUICKSLOT_COUNT }, () => null);
  selectedQuickslot = 0;
  keys: KeyCounts = { iron: 0, golden: 0, crystal: 0, worn: 0 };
  gold = 0;

  /** Effective main backpack capacity: `20 + sub-bags held` (sub-bags don't waste space). */
  get backpackCapacity(): number {
    const subBags = Math.max(0, this.ownedBags.size - 1);
    return BACKPACK_BASE_CAPACITY + subBags;
  }

  getItemById(id: string | null): ItemInstance | null {
    if (!id) return null;
    return this.items.find((it) => it.id === id) ?? null;
  }

  getItemByType(itemTypeId: string): ItemInstance | null {
    return this.items.find((it) => it.itemTypeId === itemTypeId) ?? null;
  }

  get weapon(): ItemInstance | null {
    return this.getItemById(this.weaponId);
  }

  get armor(): ItemInstance | null {
    return this.getItemById(this.armorId);
  }

  get artifact(): ItemInstance | null {
    return this.getItemById(this.artifactId);
  }

  get ring(): ItemInstance | null {
    return this.getItemById(this.ringId);
  }

  get misc(): ItemInstance | null {
    return this.getItemById(this.miscId);
  }

  get waterskin(): ItemInstance | null {
    return this.getItemByType('waterskin');
  }

  /** Counts slots consumed in main backpack (unequipped items not routed to an owned sub-bag). */
  get usedBackpackSlots(): number {
    let used = 0;
    for (const item of this.items) {
      if (item.equipped) continue;
      const tpl = getItemTemplate(item.itemTypeId);
      if (tpl.category === 'bag') continue;
      if (tpl.bagId !== 'backpack' && this.ownedBags.has(tpl.bagId)) continue;
      used++;
    }
    return used;
  }

  /** Collects an item (auto-handling gold, keys, dewdrop -> Waterskin, sub-bags, and stacking). */
  collect(item: ItemInstance): { collected: boolean; reasonKey?: string; dewHealed?: number } {
    const tpl = getItemTemplate(item.itemTypeId);
    if (tpl.category === 'gold') {
      this.gold += Math.max(1, item.quantity);
      return { collected: true };
    }
    if (tpl.category === 'key') {
      const qty = Math.max(1, item.quantity);
      if (item.itemTypeId === 'iron_key') this.keys.iron += qty;
      else if (item.itemTypeId === 'golden_key') this.keys.golden += qty;
      else if (item.itemTypeId === 'crystal_key') this.keys.crystal += qty;
      else if (item.itemTypeId === 'worn_key') this.keys.worn += qty;
      return { collected: true };
    }
    if (item.itemTypeId === 'dewdrop') {
      const ws = this.waterskin;
      if (ws) {
        const cur = ws.volume ?? 0;
        if (cur < WATERSKIN_MAX_VOLUME) {
          ws.volume = Math.min(WATERSKIN_MAX_VOLUME, cur + Math.max(1, item.quantity));
          ws.charges = ws.volume;
          return { collected: true };
        }
      }
      return { collected: true, dewHealed: 1 };
    }
    if (tpl.category === 'bag') {
      this.ownedBags.add(tpl.bagId);
      return { collected: true };
    }

    if (tpl.stackable) {
      const existing = this.items.find(
        (it) => it.itemTypeId === item.itemTypeId && it.level === item.level && it.cursed === item.cursed,
      );
      if (existing) {
        existing.quantity += item.quantity;
        return { collected: true };
      }
    }

    // Check bag space if stored in main backpack
    const goesToSubBag = tpl.bagId !== 'backpack' && this.ownedBags.has(tpl.bagId);
    if (!goesToSubBag && this.usedBackpackSlots >= this.backpackCapacity) {
      return { collected: false, reasonKey: 'items.item.pack_full' };
    }

    this.items.push(item);
    return { collected: true };
  }

  /** Removes `count` units from an item stack (or removes entire non-stackable item). */
  consumeItem(itemId: string, count = 1): ItemInstance | null {
    const idx = this.items.findIndex((it) => it.id === itemId);
    if (idx < 0) return null;
    const item = this.items[idx]!;
    if (item.quantity > count) {
      item.quantity -= count;
      return { ...item, quantity: count };
    }
    this.items.splice(idx, 1);
    if (this.weaponId === itemId) this.weaponId = null;
    if (this.armorId === itemId) this.armorId = null;
    if (this.artifactId === itemId) this.artifactId = null;
    if (this.ringId === itemId) this.ringId = null;
    if (this.miscId === itemId) this.miscId = null;
    for (let s = 0; s < this.quickslots.length; s++) {
      if (this.quickslots[s] === itemId) this.quickslots[s] = null;
    }
    return item;
  }

  /** Equips a weapon, armor, artifact, or ring (respecting cursed lock on currently equipped slot!). */
  equip(itemId: string): { ok: boolean; reasonKey?: string; cursedTriggered?: boolean } {
    const item = this.getItemById(itemId);
    if (!item) return { ok: false, reasonKey: 'items.item.not_found' };
    const tpl = getItemTemplate(item.itemTypeId);

    const swapSlot = (slot: 'weaponId' | 'armorId' | 'artifactId' | 'ringId' | 'miscId'): { ok: boolean; reasonKey?: string; cursedTriggered?: boolean } => {
      const current = this.getItemById(this[slot]);
      if (current && current.id !== item.id) {
        if (current.cursed) {
          current.cursedKnown = true;
          return { ok: false, reasonKey: 'items.equipableitem.unequip_cursed' };
        }
        current.equipped = false;
      }
      this[slot] = item.id;
      item.equipped = true;
      if (item.cursed) {
        item.cursedKnown = true;
        return { ok: true, cursedTriggered: true };
      }
      return { ok: true };
    };

    if (tpl.category === 'weapon') return swapSlot('weaponId');
    if (tpl.category === 'armor') return swapSlot('armorId');
    if (tpl.category === 'artifact') {
      if (this.artifactId && this.artifactId !== item.id && !this.miscId) {
        return swapSlot('miscId');
      }
      return swapSlot('artifactId');
    }
    if (tpl.category === 'ring') {
      if (this.ringId && this.ringId !== item.id && !this.miscId) {
        return swapSlot('miscId');
      }
      return swapSlot('ringId');
    }
    return { ok: false, reasonKey: 'items.equipableitem.cant_equip' };
  }

  /** Unequips an equipped item — strictly blocked if `cursed === true`! */
  unequip(itemId: string): { ok: boolean; reasonKey?: string } {
    const item = this.getItemById(itemId);
    if (!item || !item.equipped) return { ok: false, reasonKey: 'items.equipableitem.not_equipped' };
    if (item.cursed) {
      item.cursedKnown = true;
      return { ok: false, reasonKey: 'items.equipableitem.unequip_cursed' };
    }
    item.equipped = false;
    if (this.weaponId === itemId) this.weaponId = null;
    if (this.armorId === itemId) this.armorId = null;
    if (this.artifactId === itemId) this.artifactId = null;
    if (this.ringId === itemId) this.ringId = null;
    if (this.miscId === itemId) this.miscId = null;
    return { ok: true };
  }

  assignQuickslot(slotIndex: number, itemId: string | null): boolean {
    if (!Number.isInteger(slotIndex) || slotIndex < 0 || slotIndex >= QUICKSLOT_COUNT) return false;
    if (itemId !== null && !this.getItemById(itemId)) return false;
    this.quickslots[slotIndex] = itemId;
    return true;
  }

  getQuickslotSnapshots(_status: ItemStatusHandler): QuickslotSnapshot[] {
    return this.quickslots.map((itemId, slotIndex) => {
      const item = this.getItemById(itemId);
      if (!item) {
        return {
          slotIndex,
          itemId: null,
          spriteId: null,
          kind: 'empty',
          selected: slotIndex === this.selectedQuickslot,
        };
      }
      const tpl = getItemTemplate(item.itemTypeId);
      const charges = tpl.category === 'waterskin' ? (item.volume ?? 0) : item.charges;
      const maxCharges = tpl.category === 'waterskin' ? WATERSKIN_MAX_VOLUME : item.maxCharges;
      const isDepleted =
        (charges !== undefined && charges <= 0 && (tpl.category === 'wand' || tpl.category === 'artifact' || tpl.category === 'waterskin')) ||
        item.quantity <= 0;
      return {
        slotIndex,
        itemId: item.id,
        spriteId: tpl.spriteId,
        kind: isDepleted ? 'depleted' : tpl.quickslotKind,
        count: tpl.stackable ? item.quantity : undefined,
        charges,
        maxCharges,
        selected: slotIndex === this.selectedQuickslot,
      };
    });
  }

  /** Computes Waterskin drink amount: heals 5% HT per drop, consuming ONLY drops needed to reach full HP. */
  drinkWaterskin(hp: number, maxHp: number): { dropsConsumed: number; healed: number } {
    const ws = this.waterskin;
    if (!ws) return { dropsConsumed: 0, healed: 0 };
    const vol = ws.volume ?? 0;
    const missing = Math.max(0, maxHp - hp);
    if (vol <= 0 || missing <= 0) return { dropsConsumed: 0, healed: 0 };

    const healPerDrop = Math.max(1, Math.round(maxHp * 0.05));
    const dropsNeeded = Math.ceil(missing / healPerDrop);
    const dropsConsumed = Math.min(vol, dropsNeeded);
    const healed = Math.min(missing, dropsConsumed * healPerDrop);
    ws.volume = vol - dropsConsumed;
    ws.charges = ws.volume;
    return { dropsConsumed, healed };
  }

  /** Total ring bonus level across `ring` and `misc` slots for a given `ringTypeId`. */
  getRingBonus(ringTypeId: string): number {
    let total = 0;
    for (const slot of [this.ring, this.misc]) {
      if (slot && slot.itemTypeId === ringTypeId) {
        total += 1 + Math.max(0, slot.level);
      }
    }
    return total;
  }

  serialize(): SerializedBelongings {
    return {
      weaponId: this.weaponId,
      armorId: this.armorId,
      artifactId: this.artifactId,
      ringId: this.ringId,
      miscId: this.miscId,
      items: this.items.map((it) => ({ ...it })),
      ownedBags: Array.from(this.ownedBags).sort(),
      quickslots: [...this.quickslots],
      selectedQuickslot: this.selectedQuickslot,
      keys: { ...this.keys },
      gold: this.gold,
    };
  }

  static deserialize(data: SerializedBelongings): Belongings {
    const b = new Belongings();
    b.weaponId = data.weaponId;
    b.armorId = data.armorId;
    b.artifactId = data.artifactId;
    b.ringId = data.ringId;
    b.miscId = data.miscId;
    b.items = data.items.map((it) => ({ ...it }));
    b.ownedBags = new Set(data.ownedBags);
    b.quickslots = [...data.quickslots];
    while (b.quickslots.length < QUICKSLOT_COUNT) b.quickslots.push(null);
    b.selectedQuickslot = data.selectedQuickslot;
    b.keys = { ...data.keys };
    b.gold = data.gold;
    return b;
  }
}

export function heapToSnapshot(heap: GroundHeap, width: number): HeapSnapshot {
  const top = heap.items[heap.items.length - 1];
  return {
    pos: { x: heap.pos % width, y: Math.floor(heap.pos / width) },
    heapType: heap.heapType,
    topItemSpriteId: top ? getItemTemplate(top.itemTypeId).spriteId : null,
    count: heap.items.length,
  };
}
