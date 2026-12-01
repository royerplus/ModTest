/**
 * Deterministic Seeded PRNG (SplitMix32 / Mulberry32 hybrid) for Shattered Pixel Dungeon.
 * Pure TypeScript — ZERO `@minecraft/*` imports, 100% bit-identical across JS runtimes.
 */

export interface SeededRngState {
  readonly seed: number;
  readonly state: number;
}

/** Mixes any 32-bit integer deterministically (Murmur3 finalizer). */
export function mix32(x: number): number {
  let h = x | 0;
  h ^= h >>> 16;
  h = Math.imul(h, 0x85ebca6b);
  h ^= h >>> 13;
  h = Math.imul(h, 0xc2b2ae35);
  h ^= h >>> 16;
  return h >>> 0;
}

/**
 * Derives an independent, deterministic 32-bit floor seed for `(runSeed, depth, branch)`
 * matching SPD's per-floor seed isolation so visiting floors in different orders
 * or reloading still produces identical layouts.
 */
export function deriveFloorSeed(runSeed: number, depth: number, branch = 0): number {
  const s = (Math.trunc(runSeed) >>> 0) || 0x9e3779b9;
  const d = Math.trunc(depth) | 0;
  const b = Math.trunc(branch) | 0;
  const combined = mix32(s ^ Math.imul(d + 1, 0x9e3779b1) ^ Math.imul(b + 7, 0x7f4a7c15));
  return combined === 0 ? 0x6d2b79f5 : combined;
}

/**
 * Deterministic stateful PRNG with exact JSON serialization and SPD-equivalent helpers:
 * `nextInt`, `intRange`, `normalIntRange`, `float`, `floatRange`, `chances`, `shuffle`, `oneOf`.
 */
export class SeededRng {
  readonly initialSeed: number;
  private state: number;

  constructor(seed: number) {
    const normalized = Number.isFinite(seed) ? (Math.trunc(seed) >>> 0) : 1;
    this.initialSeed = normalized === 0 ? 0x6d2b79f5 : normalized;
    this.state = mix32(this.initialSeed);
  }

  /** Creates a new `SeededRng` restored from serialized state. */
  static deserialize(saved: SeededRngState): SeededRng {
    const rng = new SeededRng(saved.seed);
    rng.state = (Math.trunc(saved.state) >>> 0) || 0x6d2b79f5;
    return rng;
  }

  /** Serializes exact internal PRNG state for bit-identical replay. */
  serialize(): SeededRngState {
    return {
      seed: this.initialSeed,
      state: this.state,
    };
  }

  /** Clones this PRNG at its exact current state. */
  clone(): SeededRng {
    return SeededRng.deserialize(this.serialize());
  }

  /** Returns the next uniform unsigned 32-bit integer in `[0, 0xFFFFFFFF]`. */
  nextUint32(): number {
    this.state = (this.state + 0x6d2b79f5) >>> 0;
    let t = this.state;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return (t ^ (t >>> 14)) >>> 0;
  }

  /** Returns uniform float in `[0, 1)`. */
  float(): number {
    return this.nextUint32() / 0x100000000;
  }

  /** Returns uniform float in `[min, max)` (or `[0, min)` if `max` omitted). */
  floatRange(min: number, max?: number): number {
    if (max === undefined) {
      return this.float() * min;
    }
    if (max <= min) return min;
    return min + this.float() * (max - min);
  }

  /** Returns uniform integer in `[0, maxExclusive)`. Returns `0` if `maxExclusive <= 1`. */
  nextInt(maxExclusive: number): number {
    const bound = Math.floor(maxExclusive);
    if (!Number.isFinite(bound) || bound <= 1) return 0;
    return Math.floor(this.float() * bound);
  }

  /** Returns uniform integer in inclusive `[min, max]`. */
  intRange(min: number, max: number): number {
    const lo = Math.trunc(Math.min(min, max));
    const hi = Math.trunc(Math.max(min, max));
    if (lo === hi) return lo;
    return lo + this.nextInt(hi - lo + 1);
  }

  /**
   * SPD `Random.NormalIntRange(min, max)`: triangular/bell-shaped integer distribution
   * computed as average of two uniform draws in `[min, max]`.
   */
  normalIntRange(min: number, max: number): number {
    const lo = Math.trunc(Math.min(min, max));
    const hi = Math.trunc(Math.max(min, max));
    if (lo === hi) return lo;
    const a = this.floatRange(lo, hi + 1);
    const b = this.floatRange(lo, hi + 1);
    return Math.min(hi, Math.max(lo, Math.floor((a + b) / 2)));
  }

  /** SPD `Random.NormalFloat(min, max)`. */
  normalFloat(min: number, max: number): number {
    return (this.floatRange(min, max) + this.floatRange(min, max)) / 2;
  }

  /** Returns true with probability `p` (`0..1`). */
  chance(p: number): boolean {
    if (p <= 0) return false;
    if (p >= 1) return true;
    return this.float() < p;
  }

  /**
   * SPD `Random.chances(float[] weights)`: picks an index proportional to non-negative weights.
   * Returns `-1` if total weight <= 0.
   */
  chances(weights: readonly number[]): number {
    let sum = 0;
    for (let i = 0; i < weights.length; i++) {
      const w = weights[i] ?? 0;
      if (w > 0 && Number.isFinite(w)) sum += w;
    }
    if (sum <= 0) return -1;
    let roll = this.float() * sum;
    for (let i = 0; i < weights.length; i++) {
      const w = weights[i] ?? 0;
      if (w <= 0 || !Number.isFinite(w)) continue;
      roll -= w;
      if (roll < 0) return i;
    }
    for (let i = weights.length - 1; i >= 0; i--) {
      if ((weights[i] ?? 0) > 0) return i;
    }
    return -1;
  }

  /** In-place deterministic Fisher-Yates shuffle returning the array. */
  shuffle<T>(items: T[]): T[] {
    for (let i = items.length - 1; i > 0; i--) {
      const j = this.nextInt(i + 1);
      const tmp = items[i]!;
      items[i] = items[j]!;
      items[j] = tmp;
    }
    return items;
  }

  /** Picks one random element from a non-empty array. */
  oneOf<T>(items: readonly T[]): T {
    if (items.length === 0) {
      throw new RangeError('SeededRng.oneOf called on empty array');
    }
    return items[this.nextInt(items.length)]!;
  }

  /** Derives a deterministic child PRNG without consuming large streams from parent. */
  fork(salt: number): SeededRng {
    return new SeededRng(mix32(this.nextUint32() ^ Math.imul(salt | 0, 0x9e3779b1)));
  }
}
