/**
 * Float-Time Priority `ActorScheduler` matching SPD v4.0.3 (`actors/Actor.java`).
 *
 * Exact SPD invariants:
 *  - `TICK = 1.0`
 *  - `0.001` snap (`Math.abs(time % 1) < 0.001` -> rounds to nearest integer, preventing float drift)
 *  - 6 priority tiers (highest executes first on exact time ties):
 *      `VFX = 100 > HERO = 0 > BLOB = -10 > MOB = -20 > BUFF = -30 > DEFAULT = -100`
 *  - Fractional speeds (e.g. Crab `2.0x` spends `0.5`, Gloves `0.5x` attack delay)
 *  - Full deterministic JSON serialization/deserialization.
 */

export const ACTOR_TICK = 1.0 as const;
export const TIME_SNAP_EPSILON = 0.001 as const;

export const ACTOR_PRIORITY = {
  VFX: 100,
  HERO: 0,
  BLOB: -10,
  MOB: -20,
  BUFF: -30,
  DEFAULT: -100,
} as const;

export type ActorPriority = (typeof ACTOR_PRIORITY)[keyof typeof ACTOR_PRIORITY] | number;

export interface ScheduledActorEntry {
  readonly id: string;
  time: number;
  priority: number;
}

export interface SerializedScheduler {
  readonly now: number;
  readonly entries: ScheduledActorEntry[];
}

/** Snaps `time` to nearest integer when within `0.001` of an integer (SPD `Actor.spendConstant`). */
export function snapActorTime(time: number): number {
  const nearest = Math.round(time);
  if (Math.abs(time - nearest) < TIME_SNAP_EPSILON) {
    return nearest;
  }
  return Math.round(time * 1e6) / 1e6;
}

export class ActorScheduler {
  private now = 0;
  private entries: Map<string, ScheduledActorEntry> = new Map();

  get currentTime(): number {
    return this.now;
  }

  get size(): number {
    return this.entries.size;
  }

  add(id: string, priority: number, delay = 0): void {
    const time = snapActorTime(this.now + Math.max(0, delay));
    this.entries.set(id, { id, time, priority });
  }

  remove(id: string): boolean {
    return this.entries.delete(id);
  }

  has(id: string): boolean {
    return this.entries.has(id);
  }

  getTime(id: string): number | undefined {
    return this.entries.get(id)?.time;
  }

  spend(id: string, delta: number): void {
    const entry = this.entries.get(id);
    if (!entry) return;
    const safeDelta = Number.isFinite(delta) ? Math.max(0, delta) : ACTOR_TICK;
    entry.time = snapActorTime(entry.time + safeDelta);
  }

  postpone(id: string, delta: number): void {
    const entry = this.entries.get(id);
    if (!entry) return;
    const target = snapActorTime(this.now + Math.max(0, delta));
    if (entry.time < target) {
      entry.time = target;
    }
  }

  /**
   * Returns the next actor due to act (lowest `time`; ties broken by highest `priority`,
   * then lexicographical `id` for 100% determinism). Advances `now` to that actor's time.
   */
  peekNext(): ScheduledActorEntry | null {
    let best: ScheduledActorEntry | null = null;
    for (const entry of this.entries.values()) {
      if (!best) {
        best = entry;
        continue;
      }
      if (entry.time < best.time - 1e-9) {
        best = entry;
      } else if (Math.abs(entry.time - best.time) <= 1e-9) {
        if (entry.priority > best.priority) {
          best = entry;
        } else if (entry.priority === best.priority && entry.id < best.id) {
          best = entry;
        }
      }
    }
    return best;
  }

  /** Advances scheduler clock to the next due actor and returns its entry (does NOT remove it). */
  stepNext(): ScheduledActorEntry | null {
    const next = this.peekNext();
    if (!next) return null;
    if (next.time > this.now) {
      this.now = next.time;
    }
    return next;
  }

  /** Returns all entries sorted in exact execution order. */
  listOrdered(): ScheduledActorEntry[] {
    return Array.from(this.entries.values()).sort((a, b) => {
      if (Math.abs(a.time - b.time) > 1e-9) return a.time - b.time;
      if (b.priority !== a.priority) return b.priority - a.priority;
      return a.id < b.id ? -1 : a.id > b.id ? 1 : 0;
    });
  }

  clear(): void {
    this.entries.clear();
    this.now = 0;
  }

  serialize(): SerializedScheduler {
    return {
      now: this.now,
      entries: this.listOrdered().map((e) => ({ ...e })),
    };
  }

  static deserialize(data: SerializedScheduler): ActorScheduler {
    const s = new ActorScheduler();
    s.now = data.now;
    for (const e of data.entries) {
      s.entries.set(e.id, { id: e.id, time: e.time, priority: e.priority });
    }
    return s;
  }
}
