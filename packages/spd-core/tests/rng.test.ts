import { describe, expect, it } from 'bun:test';
import { SeededRng, deriveFloorSeed } from '../src/rng/seeded-rng.ts';

describe('SeededRng & deriveFloorSeed', () => {
  it('produces bit-identical streams for identical seeds and round-trips serialization', () => {
    const a = new SeededRng(424242);
    const b = new SeededRng(424242);
    for (let i = 0; i < 50; i++) {
      expect(a.nextUint32()).toBe(b.nextUint32());
    }
    const saved = a.serialize();
    const restored = SeededRng.deserialize(saved);
    for (let i = 0; i < 50; i++) {
      expect(restored.nextUint32()).toBe(b.nextUint32());
    }
  });

  it('derives distinct deterministic floor seeds across depths and branches', () => {
    const seen = new Set<number>();
    for (let depth = 1; depth <= 5; depth++) {
      const s1 = deriveFloorSeed(12345, depth, 0);
      const s2 = deriveFloorSeed(12345, depth, 0);
      expect(s1).toBe(s2);
      expect(seen.has(s1)).toBe(false);
      seen.add(s1);
    }
    expect(deriveFloorSeed(12345, 2, 0)).not.toBe(deriveFloorSeed(12345, 2, 1));
  });

  it('respects inclusive bounds on intRange, normalIntRange, chances, shuffle, and oneOf', () => {
    const rng = new SeededRng(98765);
    for (let i = 0; i < 200; i++) {
      const n = rng.intRange(3, 7);
      expect(n).toBeGreaterThanOrEqual(3);
      expect(n).toBeLessThanOrEqual(7);
      const norm = rng.normalIntRange(1, 10);
      expect(norm).toBeGreaterThanOrEqual(1);
      expect(norm).toBeLessThanOrEqual(10);
      const f = rng.float();
      expect(f).toBeGreaterThanOrEqual(0);
      expect(f).toBeLessThan(1);
    }
    expect(rng.chances([0, 0, 5, 0])).toBe(2);
    expect(rng.chances([0, 0, 0])).toBe(-1);

    const arr = [1, 2, 3, 4, 5, 6];
    const shuf = rng.shuffle([...arr]);
    expect(shuf.sort((x, y) => x - y)).toEqual(arr);
    expect([10, 20, 30]).toContain(rng.oneOf([10, 20, 30]));
  });
});
