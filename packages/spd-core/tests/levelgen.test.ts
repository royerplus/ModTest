import { describe, expect, it } from 'bun:test';
import { TERRAIN_IDS } from '@spd/shared';
import {
  Level,
  MAX_LEVEL_DIM,
  generateSewerBossLevel,
  generateSewerLevel,
  planSewersChapter,
} from '../src/level/index.ts';

function isBfsReachable(level: Level, from: number, to: number): boolean {
  const visited = new Uint8Array(level.length);
  const queue: number[] = [from];
  visited[from] = 1;
  let head = 0;

  const walkable = (c: number): boolean => {
    const t = level.getTerrain(c);
    if (
      t === TERRAIN_IDS.WALL ||
      t === TERRAIN_IDS.WALL_DECO ||
      t === TERRAIN_IDS.LOCKED_DOOR ||
      t === TERRAIN_IDS.CRYSTAL_DOOR ||
      t === TERRAIN_IDS.SECRET_DOOR ||
      t === TERRAIN_IDS.CHASM ||
      t === TERRAIN_IDS.STATUE ||
      t === TERRAIN_IDS.STATUE_SP ||
      t === TERRAIN_IDS.BOOKSHELF ||
      t === TERRAIN_IDS.ALCHEMY ||
      t === TERRAIN_IDS.BARRICADE
    ) {
      return false;
    }
    return true;
  };

  while (head < queue.length) {
    const cur = queue[head++]!;
    if (cur === to) return true;
    for (const nb of level.neighbors8(cur)) {
      if (nb === to) return true;
      if (!visited[nb] && walkable(nb)) {
        visited[nb] = 1;
        queue.push(nb);
      }
    }
  }
  return false;
}

describe('Sewers Procedural Levelgen (Depths 1–5) & 500-Seed Fuzz', () => {
  it('guarantees exact chapter progression drops (2 PoS, 3 SoU, 1 Stylus), Lab on 3/4, Sad Ghost on 2–4', () => {
    for (let seed = 1; seed <= 100; seed++) {
      const plan = planSewersChapter(seed * 7919);
      const allDrops = [
        ...plan.dropsByDepth[1],
        ...plan.dropsByDepth[2],
        ...plan.dropsByDepth[3],
        ...plan.dropsByDepth[4],
      ];
      expect(allDrops.filter((d) => d === 'potion_strength').length).toBe(2);
      expect(allDrops.filter((d) => d === 'scroll_upgrade').length).toBe(3);
      expect(allDrops.filter((d) => d === 'arcane_stylus').length).toBe(1);
      expect([3, 4]).toContain(plan.laboratoryDepth);
      expect([2, 3, 4]).toContain(plan.sadGhostDepth);
    }
  });

  it('500-seed fuzz across Depths 1–5: 100% BFS reachability, <= 52x52 bounds, Depth 1 rules, Rat King on Depth 5', () => {
    for (let i = 1; i <= 500; i++) {
      const runSeed = i * 2654435761;
      const plan = planSewersChapter(runSeed);

      for (const depth of [1, 2, 3, 4] as const) {
        const lvl = generateSewerLevel({ runSeed, depth, chapterPlan: plan });
        expect(lvl.width).toBeLessThanOrEqual(MAX_LEVEL_DIM);
        expect(lvl.height).toBeLessThanOrEqual(MAX_LEVEL_DIM);
        expect(lvl.width).toBeGreaterThanOrEqual(16);
        expect(lvl.height).toBeGreaterThanOrEqual(16);
        expect(lvl.getTerrain(lvl.entrance)).toBe(TERRAIN_IDS.ENTRANCE);
        expect(lvl.getTerrain(lvl.exit)).toBe(TERRAIN_IDS.EXIT);
        expect(isBfsReachable(lvl, lvl.entrance, lvl.exit)).toBe(true);
        if (depth === 1) {
          expect(lvl.feeling).toBe('none');
          expect(lvl.mobLimit).toBe(0);
        }
        if (depth === plan.laboratoryDepth) {
          expect(lvl.rooms.some((r) => r.kind === 'laboratory')).toBe(true);
        }
        if (depth === plan.sadGhostDepth) {
          expect(lvl.sadGhostPos).not.toBeNull();
          expect(lvl.plannedMobSpawns.some((m) => m.mobType === 'sad_ghost')).toBe(true);
          expect(lvl.plannedMobSpawns.some((m) => m.isQuestTarget === true)).toBe(true);
        }
      }

      const boss = generateSewerBossLevel(runSeed);
      expect(boss.width).toBeLessThanOrEqual(MAX_LEVEL_DIM);
      expect(boss.height).toBeLessThanOrEqual(MAX_LEVEL_DIM);
      expect(boss.feeling).toBe('none');
      expect(boss.getTerrain(boss.exit)).toBe(TERRAIN_IDS.LOCKED_EXIT);
      expect(isBfsReachable(boss, boss.entrance, boss.exit)).toBe(true);
      expect(boss.plannedMobSpawns.some((m) => m.mobType === 'goo')).toBe(true);
      expect(boss.ratKingRoom).not.toBeNull();
      expect(boss.plannedMobSpawns.some((m) => m.mobType === 'rat_king')).toBe(true);
      // Verify at least 1 SECRET_DOOR exists guarding Rat King and water exists for Goo
      let secretDoors = 0;
      let waterTiles = 0;
      for (let c = 0; c < boss.length; c++) {
        if (boss.getTerrain(c) === TERRAIN_IDS.SECRET_DOOR) secretDoors++;
        if (boss.getTerrain(c) === TERRAIN_IDS.WATER) waterTiles++;
      }
      expect(secretDoors).toBeGreaterThanOrEqual(1);
      expect(waterTiles).toBeGreaterThanOrEqual(4);
    }
  });

  it('generates bit-identical floors for the same seed and round-trips Level serialization', () => {
    const a = generateSewerLevel({ runSeed: 7777, depth: 3 });
    const b = generateSewerLevel({ runSeed: 7777, depth: 3 });
    expect(Array.from(a.map)).toEqual(Array.from(b.map));
    expect(a.entrance).toBe(b.entrance);
    expect(a.exit).toBe(b.exit);

    const restored = Level.deserialize(a.serialize());
    expect(Array.from(restored.map)).toEqual(Array.from(a.map));
    expect(restored.feeling).toBe(a.feeling);
    expect(restored.rooms.length).toBe(a.rooms.length);
  });
});
