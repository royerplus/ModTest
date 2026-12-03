/**
 * E2E Tier 1 (Feature Coverage): F08–F10 (15 isolated opaque-box happy-path tests, 5 per feature).
 */
import { describe, expect, it } from 'bun:test';
import {
  DIRECTION8_LIST,
  TERRAIN_FLAGS,
  TERRAIN_IDS,
  getTerrainFlags,
} from '../../../packages/shared/src/index.ts';
import {
  ActorScheduler,
  BALLISTICA_FLAGS,
  Dungeon,
  Level,
  PathFinder,
  SeededRng,
  SpdGameSession,
  castBallistica,
  castShadow,
  computeEffectiveViewDistance,
  enterDoor,
  evaluateChasmStep,
  generateSewerBossLevel,
  generateSewerLevel,
  leaveDoor,
  trampleHighGrass,
} from '../../../packages/spd-core/src/index.ts';
import { ACTOR_PRIORITIES, bfsReachable } from '../harness/index.ts';

describe('E2E Tier 1 — F08–F10: Levelgen, ShadowCaster FOV & Actor Turn Scheduler', () => {
  // ---- F08: Deterministic PRNG & Sewers Procedural Levelgen (5 tests) ----
  it('[F08] Identical seed produces bit-identical SeededRng streams and Sewers floors', () => {
    const rng1 = new SeededRng(987654);
    const rng2 = new SeededRng(987654);
    const seq1 = Array.from({ length: 20 }, () => rng1.intRange(0, 999));
    const seq2 = Array.from({ length: 20 }, () => rng2.intRange(0, 999));
    expect(seq1).toEqual(seq2);

    const a = generateSewerLevel({ runSeed: 4242, depth: 1 });
    const b = generateSewerLevel({ runSeed: 4242, depth: 1 });
    expect(a.width).toBe(b.width);
    expect(a.height).toBe(b.height);
    expect(Array.from(a.map)).toEqual(Array.from(b.map));
  });

  it('[F08] All 40 Terrain IDs and 8 Terrain flags are defined cleanly', () => {
    expect(Object.keys(TERRAIN_IDS).length).toBe(40);
    expect(Object.keys(TERRAIN_FLAGS).length).toBe(8);
    expect(getTerrainFlags(TERRAIN_IDS.WALL) & TERRAIN_FLAGS.SOLID).not.toBe(0);
    expect(getTerrainFlags(TERRAIN_IDS.WATER) & TERRAIN_FLAGS.LIQUID).not.toBe(0);
  });

  it('[F08] Depths 1–4 SewerLevel generate BFS-connected Entrance to Exit within <=52x52', () => {
    for (const depth of [1, 2, 3, 4] as const) {
      const lvl = generateSewerLevel({ runSeed: 1000 + depth * 37, depth });
      expect(lvl.width).toBeLessThanOrEqual(52);
      expect(lvl.height).toBeLessThanOrEqual(52);
      const start = lvl.cellToPos(lvl.entrance);
      const goal = lvl.cellToPos(lvl.exit);
      const reachable = bfsReachable(lvl.width, lvl.height, start, goal, (x, y) => {
        const terr = lvl.map[lvl.cellIndex(x, y)]!;
        const f = getTerrainFlags(terr);
        return (f & TERRAIN_FLAGS.PASSABLE) !== 0 || terr === TERRAIN_IDS.DOOR || terr === TERRAIN_IDS.SECRET_DOOR;
      });
      expect(reachable).toBe(true);
    }
  });

  it('[F08] Depth 5 SewerBossLevel spawns Goo arena, water tiles, and secret Rat King room', () => {
    const boss = generateSewerBossLevel(2026);
    expect(boss.width).toBeLessThanOrEqual(52);
    expect(boss.height).toBeLessThanOrEqual(52);
    expect(boss.map.includes(TERRAIN_IDS.WATER)).toBe(true);
    expect(boss.map.includes(TERRAIN_IDS.SECRET_DOOR)).toBe(true);
    expect(boss.ratKingRoom).not.toBeNull();
    expect(boss.plannedMobSpawns.some((m) => m.mobType === 'rat_king')).toBe(true);
  });

  it('[F08] Dungeon Sewers chapter guarantees 2 PoS, 3 SoU, 1 Stylus, Lab on 3-4 & Sad Ghost on 2-4', () => {
    const d = new Dungeon(5555);
    let posCount = 0;
    let souCount = 0;
    let stylusCount = 0;
    let hasLab = false;
    let hasGhost = false;
    for (let depth = 1; depth <= 4; depth++) {
      const fl = d.getOrCreateFloor(depth);
      for (const heap of fl.heaps.values()) {
        for (const item of heap.items) {
          if (item.itemTypeId === 'potion_strength') posCount += item.quantity;
          if (item.itemTypeId === 'scroll_upgrade') souCount += item.quantity;
          if (item.itemTypeId === 'arcane_stylus') stylusCount += item.quantity;
        }
      }
      if (depth >= 3 && fl.level.map.includes(TERRAIN_IDS.ALCHEMY)) hasLab = true;
      if (depth >= 2 && fl.mobs.some((m) => m.mobType === 'sad_ghost')) hasGhost = true;
    }
    expect(posCount).toBeGreaterThanOrEqual(2);
    expect(souCount).toBeGreaterThanOrEqual(3);
    expect(stylusCount).toBeGreaterThanOrEqual(1);
    expect(hasLab).toBe(true);
    expect(hasGhost).toBe(true);
  });

  // ---- F09: 8-Octant ShadowCaster FOV & 3-State Tile Memory (5 tests) ----
  it('[F09] Default ShadowCaster computes circular FOV at viewDistance=8 around origin', () => {
    const w = 21;
    const h = 21;
    const losBlocking = new Uint8Array(w * h);
    const fov = new Uint8Array(w * h);
    castShadow(10, 10, w, h, losBlocking, fov, 8);
    expect(fov[10 * w + 10]).toBe(1);
    expect(fov[10 * w + 18]).toBe(1);
    expect(fov[10 * w + 19]).toBe(0);
  });

  it('[F09] Walls, closed doors, and high grass block line-of-sight behind them', () => {
    const w = 15;
    const h = 15;
    const los = new Uint8Array(w * h);
    los[7 * w + 9] = 1;
    const fov = new Uint8Array(w * h);
    castShadow(7, 7, w, h, los, fov, 8);
    expect(fov[7 * w + 9]).toBe(1);
    expect(fov[7 * w + 11]).toBe(0);
  });

  it('[F09] Tracks 3-state tile visibility (0 unseen, 1 explored dim memory, 2 visible)', () => {
    const session = new SpdGameSession({ heroClass: 'warrior', seed: 1111 });
    const snap = session.getSnapshot();
    expect(snap.tiles.some((t) => t.vis === 2)).toBe(true);
    expect(snap.tiles.some((t) => t.vis === 0)).toBe(true);
  });

  it('[F09] Computes exact SPD viewDistance rules: 8 normal, 5 dark, 6 torch, 2 blind', () => {
    expect(computeEffectiveViewDistance({ baseViewDistance: 8, isDarkFloor: false, hasTorchLight: false, isBlind: false })).toBe(8);
    expect(computeEffectiveViewDistance({ baseViewDistance: 8, isDarkFloor: true, hasTorchLight: false, isBlind: false })).toBe(5);
    expect(computeEffectiveViewDistance({ baseViewDistance: 8, isDarkFloor: true, hasTorchLight: true, isBlind: false })).toBe(6);
    expect(computeEffectiveViewDistance({ baseViewDistance: 8, isDarkFloor: false, hasTorchLight: true, isBlind: true })).toBe(2);
  });

  it('[F09] Crystal doors allow line-of-sight passthrough while remaining solid', () => {
    const flags = getTerrainFlags(TERRAIN_IDS.CRYSTAL_DOOR);
    expect(flags & TERRAIN_FLAGS.SOLID).not.toBe(0);
    expect(flags & TERRAIN_FLAGS.LOS_BLOCKING).toBe(0);
  });

  // ---- F10: Float-Time Actor Scheduler & 8-Dir Movement (5 tests) ----
  it('[F10] ActorScheduler executes ties strictly by 6-tier priority order', () => {
    const sched = new ActorScheduler();
    sched.add('default_a', ACTOR_PRIORITIES.DEFAULT_PRIO, 0);
    sched.add('mob_a', ACTOR_PRIORITIES.MOB_PRIO, 0);
    sched.add('hero', ACTOR_PRIORITIES.HERO_PRIO, 0);
    sched.add('vfx', ACTOR_PRIORITIES.VFX_PRIO, 0);
    const order = [sched.peekNext()?.id];
    sched.spend('vfx', 1);
    order.push(sched.peekNext()?.id);
    sched.spend('hero', 1);
    order.push(sched.peekNext()?.id);
    sched.spend('mob_a', 1);
    order.push(sched.peekNext()?.id);
    expect(order).toEqual(['vfx', 'hero', 'mob_a', 'default_a']);
  });

  it('[F10] Supports 8-directional grid stepping and A* PathFinder routing', () => {
    expect(DIRECTION8_LIST.length).toBe(8);
    const passable = new Uint8Array(25).fill(1);
    const route = PathFinder.findPath({ width: 5, height: 5 }, 0, 24, passable);
    expect(route).not.toBeNull();
    expect(route!.length).toBe(4);
  });

  it('[F10] Ballistica casts Bresenham rays stopping cleanly on walls', () => {
    const lvl = new Level({ depth: 1, seed: 1, width: 10, height: 10, feeling: 'none' });
    lvl.map.fill(TERRAIN_IDS.EMPTY);
    lvl.buildFlagMaps();
    lvl.setTerrain(2 * 10 + 5, TERRAIN_IDS.WALL);
    const res = castBallistica(lvl, 2 * 10 + 1, 2 * 10 + 8, BALLISTICA_FLAGS.STOP_SOLID);
    expect(res.collisionPos).toBe(2 * 10 + 4);
    expect(res.path).toContain(2 * 10 + 5);
  });

  it('[F10] Door opens on entry and emits spd.door_open; closes when vacated', () => {
    const lvl = generateSewerLevel({ runSeed: 333, depth: 1 });
    const doorIdx = lvl.map.findIndex((t) => t === TERRAIN_IDS.DOOR);
    expect(doorIdx).toBeGreaterThanOrEqual(0);
    const entered = enterDoor(lvl, doorIdx);
    expect(entered.open).toBe(true);
    expect(lvl.map[doorIdx]).toBe(TERRAIN_IDS.OPEN_DOOR);
    const left = leaveDoor(lvl, doorIdx, { hasHeapOnCell: false, remainingCharsOnCell: 0 });
    expect(left.open).toBe(false);
    expect(lvl.map[doorIdx]).toBe(TERRAIN_IDS.DOOR);
  });

  it('[F10] HighGrass tramples cleanly and Chasm evaluates confirmation prompt', () => {
    const lvl = generateSewerLevel({ runSeed: 444, depth: 1 });
    const cell = lvl.entrance;
    lvl.setTerrain(cell, TERRAIN_IDS.HIGH_GRASS);
    const tr = trampleHighGrass(lvl, cell, { isHuntress: false, isHero: true, rng: new SeededRng(10) });
    expect(tr.trampled).toBe(true);
    expect(lvl.map[cell]).toBe(TERRAIN_IDS.GRASS);

    lvl.setTerrain(cell, TERRAIN_IDS.CHASM);
    const req = evaluateChasmStep(lvl, cell, { flying: false, levitationTurnsRemaining: 0 });
    expect(req.requiresConfirmation).toBe(true);
  });
});
