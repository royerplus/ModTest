/**
 * Buffs, Hunger (`300` Hungry / `450` Starving, paused on locked boss floor),
 * Torch Light (`250` turns), and Gas Blobs (`toxic_gas` / `stench_gas`) matching SPD v4.0.3.
 */
import type { BuffSnapshot, HungerState } from '@spd/shared';

export const HUNGER_HUNGRY = 300 as const;
export const HUNGER_STARVING = 450 as const;
export const TORCH_LIGHT_DURATION = 250 as const;

export interface ActiveBuff {
  id: string;
  nameKey: string;
  turnsRemaining: number; // <= 0 when expired, Infinity for permanent/toggle
  tint: 'positive' | 'negative' | 'neutral';
  /** Numeric intensity (e.g., Bleeding damage amount, Barrier/Shield amount). */
  potency?: number;
}

export interface HungerTracker {
  level: number;
  partialDamage: number;
}

export function createHungerTracker(): HungerTracker {
  return { level: 0, partialDamage: 0 };
}

export function getHungerState(hunger: HungerTracker): HungerState {
  if (hunger.level >= HUNGER_STARVING) return 'starving';
  if (hunger.level >= HUNGER_HUNGRY) return 'hungry';
  return 'fed';
}

export interface HungerTickResult {
  readonly stateChanged: boolean;
  readonly newState: HungerState;
  readonly starvationDamage: number;
}

/**
 * Exact SPD `Hunger.act()` tick:
 *  - **Paused completely** while `floorLocked === true` (e.g., fighting Goo Boss!) or `wellFed === true`.
 *  - Advances hunger by `turns` (default `1.0`).
 *  - At `>= 300`: Hungry (`hungry`).
 *  - At `>= 450`: Starving (`starving`), deals `1` immediate damage on first crossing + `HT / 1000` per turn.
 */
export function tickHunger(
  hunger: HungerTracker,
  opts: { turns: number; maxHp: number; floorLocked: boolean; wellFed: boolean },
): HungerTickResult {
  const prevState = getHungerState(hunger);
  if (opts.floorLocked || opts.wellFed || opts.turns <= 0) {
    return { stateChanged: false, newState: prevState, starvationDamage: 0 };
  }

  let starvationDamage = 0;
  const wasStarving = hunger.level >= HUNGER_STARVING;
  hunger.level = Math.min(HUNGER_STARVING, hunger.level + opts.turns);
  const nowState = getHungerState(hunger);

  if (nowState === 'starving') {
    if (!wasStarving) {
      starvationDamage += 1;
    } else {
      hunger.partialDamage += (opts.maxHp / 1000) * opts.turns;
      if (hunger.partialDamage >= 1) {
        const dmg = Math.floor(hunger.partialDamage);
        hunger.partialDamage -= dmg;
        starvationDamage += dmg;
      }
    }
  }

  return {
    stateChanged: nowState !== prevState,
    newState: nowState,
    starvationDamage,
  };
}

export function satisfyHunger(hunger: HungerTracker, energy: number): HungerState {
  hunger.level = Math.max(0, hunger.level - Math.max(0, energy));
  hunger.partialDamage = 0;
  return getHungerState(hunger);
}

const BUFF_META: Readonly<Record<string, { nameKey: string; tint: 'positive' | 'negative' | 'neutral' }>> = {
  light: { nameKey: 'actors.buffs.light.name', tint: 'positive' },
  blindness: { nameKey: 'actors.buffs.blindness.name', tint: 'negative' },
  invisibility: { nameKey: 'actors.buffs.invisibility.name', tint: 'positive' },
  bleeding: { nameKey: 'actors.buffs.bleeding.name', tint: 'negative' },
  cripple: { nameKey: 'actors.buffs.cripple.name', tint: 'negative' },
  ooze: { nameKey: 'actors.buffs.ooze.name', tint: 'negative' },
  poison: { nameKey: 'actors.buffs.poison.name', tint: 'negative' },
  burning: { nameKey: 'actors.buffs.burning.name', tint: 'negative' },
  chill: { nameKey: 'actors.buffs.chill.name', tint: 'negative' },
  levitation: { nameKey: 'actors.buffs.levitation.name', tint: 'positive' },
  feather_fall: { nameKey: 'actors.buffs.featherfall.name', tint: 'positive' },
  mind_vision: { nameKey: 'actors.buffs.mindvision.name', tint: 'positive' },
  terror: { nameKey: 'actors.buffs.terror.name', tint: 'negative' },
  weakness: { nameKey: 'actors.buffs.weakness.name', tint: 'negative' },
  bless: { nameKey: 'actors.buffs.bless.name', tint: 'positive' },
  haste: { nameKey: 'actors.buffs.haste.name', tint: 'positive' },
  paralysis: { nameKey: 'actors.buffs.paralysis.name', tint: 'negative' },
  barrier: { nameKey: 'actors.buffs.barrier.name', tint: 'positive' },
  holy_weapon: { nameKey: 'actors.hero.spells.holyweapon.name', tint: 'positive' },
  holy_ward: { nameKey: 'actors.hero.spells.holyward.name', tint: 'positive' },
  guiding_light: { nameKey: 'actors.hero.spells.guidinglight.name', tint: 'positive' },
  well_fed: { nameKey: 'actors.buffs.wellfed.name', tint: 'positive' },
  recharging: { nameKey: 'actors.buffs.recharging.name', tint: 'positive' },
  toxic_gas: { nameKey: 'actors.blobs.toxicgas.name', tint: 'negative' },
};

export function createBuff(id: string, turns: number, potency?: number): ActiveBuff {
  const meta = BUFF_META[id] ?? { nameKey: `actors.buffs.${id}.name`, tint: 'neutral' as const };
  return {
    id,
    nameKey: meta.nameKey,
    turnsRemaining: turns,
    tint: meta.tint,
    potency,
  };
}

export function applyBuff(buffs: ActiveBuff[], id: string, turns: number, potency?: number): ActiveBuff {
  const existing = buffs.find((b) => b.id === id);
  if (existing) {
    existing.turnsRemaining = Math.max(existing.turnsRemaining, turns);
    if (potency !== undefined) {
      existing.potency = Math.max(existing.potency ?? 0, potency);
    }
    return existing;
  }
  const b = createBuff(id, turns, potency);
  buffs.push(b);
  return b;
}

export function removeBuff(buffs: ActiveBuff[], id: string): boolean {
  const idx = buffs.findIndex((b) => b.id === id);
  if (idx < 0) return false;
  buffs.splice(idx, 1);
  return true;
}

export function hasBuff(buffs: readonly ActiveBuff[], id: string): boolean {
  return buffs.some((b) => b.id === id && b.turnsRemaining > 0);
}

export function getBuff(buffs: readonly ActiveBuff[], id: string): ActiveBuff | undefined {
  return buffs.find((b) => b.id === id && b.turnsRemaining > 0);
}

export function buffsToSnapshots(buffs: readonly ActiveBuff[]): BuffSnapshot[] {
  return buffs
    .filter((b) => b.turnsRemaining > 0)
    .map((b) => ({
      id: b.id,
      nameKey: b.nameKey,
      iconId: b.id,
      turnsRemaining: Number.isFinite(b.turnsRemaining) ? Math.ceil(b.turnsRemaining) : undefined,
      tint: b.tint,
    }));
}

export interface BuffTickDamage {
  readonly buffId: string;
  readonly damage: number;
}

/**
 * Advances timed buffs by `turns` and computes DoT ticks (`bleeding`, `ooze`, `poison`, `burning`).
 * Standing in `WATER` automatically washes off `ooze` and extinguishes `burning`!
 */
export function tickBuffs(
  buffs: ActiveBuff[],
  opts: { turns: number; inWater: boolean; depth: number },
): BuffTickDamage[] {
  const damages: BuffTickDamage[] = [];
  if (opts.inWater) {
    removeBuff(buffs, 'ooze');
    removeBuff(buffs, 'burning');
  }

  for (let i = buffs.length - 1; i >= 0; i--) {
    const b = buffs[i]!;
    if (b.id === 'bleeding') {
      const amt = Math.max(1, Math.round((b.potency ?? 2) * 0.4));
      damages.push({ buffId: 'bleeding', damage: amt });
      b.potency = Math.max(0, (b.potency ?? 2) - amt);
      if ((b.potency ?? 0) <= 0) {
        buffs.splice(i, 1);
        continue;
      }
    } else if (b.id === 'ooze') {
      damages.push({ buffId: 'ooze', damage: Math.max(1, Math.floor(1 + opts.depth / 5)) });
    } else if (b.id === 'poison') {
      damages.push({ buffId: 'poison', damage: Math.max(1, Math.ceil((b.turnsRemaining || 1) / 3)) });
    } else if (b.id === 'burning') {
      damages.push({ buffId: 'burning', damage: Math.max(1, 1 + Math.floor(opts.depth / 2)) });
    }

    if (Number.isFinite(b.turnsRemaining)) {
      b.turnsRemaining -= opts.turns;
      if (b.turnsRemaining <= 0) {
        buffs.splice(i, 1);
      }
    }
  }
  return damages;
}

export type GasKind = 'toxic_gas' | 'stench_gas';

export interface SerializedGasBlob {
  readonly kind: GasKind;
  readonly cells: Array<[number, number]>;
}

/** Simple deterministic gas cloud (Fetid Rat `StenchGas` and Toxic Trap `ToxicGas`). */
export class GasGrid {
  readonly kind: GasKind;
  cells: Map<number, number> = new Map();

  constructor(kind: GasKind) {
    this.kind = kind;
  }

  seed(cell: number, volume: number): void {
    if (volume <= 0) return;
    this.cells.set(cell, (this.cells.get(cell) ?? 0) + volume);
  }

  volumeAt(cell: number): number {
    return this.cells.get(cell) ?? 0;
  }

  /** Diffuses gas slightly into adjacent passable cells and decays volume each turn. */
  tick(width: number, height: number, solid: Uint8Array): void {
    if (this.cells.size === 0) return;
    const next = new Map<number, number>();
    for (const [cell, vol] of this.cells.entries()) {
      const remaining = Math.floor(vol * 0.72) - 1;
      if (remaining <= 0) continue;
      const cx = cell % width;
      const cy = Math.floor(cell / width);
      const openNeighbors: number[] = [];
      for (const [dx, dy] of [
        [1, 0],
        [-1, 0],
        [0, 1],
        [0, -1],
      ] as const) {
        const nx = cx + dx;
        const ny = cy + dy;
        if (nx >= 0 && ny >= 0 && nx < width && ny < height) {
          const nb = ny * width + nx;
          if (solid[nb] === 0) openNeighbors.push(nb);
        }
      }
      const share = openNeighbors.length > 0 ? Math.floor(remaining / (openNeighbors.length + 2)) : 0;
      const keep = remaining - share * openNeighbors.length;
      if (keep > 0) next.set(cell, (next.get(cell) ?? 0) + keep);
      if (share > 0) {
        for (const nb of openNeighbors) {
          next.set(nb, (next.get(nb) ?? 0) + share);
        }
      }
    }
    this.cells = next;
  }

  serialize(): SerializedGasBlob {
    return {
      kind: this.kind,
      cells: Array.from(this.cells.entries()).sort((a, b) => a[0] - b[0]),
    };
  }

  static deserialize(data: SerializedGasBlob): GasGrid {
    const g = new GasGrid(data.kind);
    for (const [cell, vol] of data.cells) {
      g.cells.set(cell, vol);
    }
    return g;
  }
}
