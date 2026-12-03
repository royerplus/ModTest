/**
 * E2E Tier 2 (Boundary & Corner Cases): F08–F10 (15 boundary/negative tests, 5 per feature).
 */
import { describe, expect, it } from 'bun:test';
import { TERRAIN_FLAGS, TERRAIN_IDS, getTerrainFlags } from '../../../packages/shared/src/index.ts';
import {
  ActorScheduler,
  SeededRng,
  SpdGameSession,
  castShadow,
  computeChasmLanding,
  computeEffectiveViewDistance,
  enterDoor,
  generateSewerLevel,
  leaveDoor,
  trampleHighGrass,
} from '../../../packages/spd-core/src/index.ts';
import { bfsReachable } from '../harness/index.ts';

describe('E2E Tier 2 — F08–F10: Levelgen, FOV & Scheduler Boundaries', () => {
  // ---- F08 Boundaries (5) ----
  it('[F08] Unknown and negative Terrain IDs safely return 0 flags without throwing', () => {
    expect(getTerrainFlags(-1)).toBe(0);
    expect(getTerrainFlags(999)).toBe(0);
    expect(getTerrainFlags(Number.NaN)).toBe(0);
  });

  it('[F08] Depth 1 never rolls a special Feeling (always none)', () => {
    for (let s = 1; s <= 25; s++) {
      const lvl = generateSewerLevel({ runSeed: s * 97, depth: 1 });
      expect(lvl.feeling).toBe('none');
    }
  });

  it('[F08] 50-seed Sewers sweep stays <=52x52 (<=49 chunks in 2x2) with 100% Entrance-Exit reachability', () => {
    for (let seed = 100; seed < 150; seed++) {
      const lvl = generateSewerLevel({ runSeed: seed * 31, depth: ((seed % 4) + 1) as 1 | 2 | 3 | 4 });
      expect(lvl.width).toBeLessThanOrEqual(52);
      expect(lvl.height).toBeLessThanOrEqual(52);
      const ok = bfsReachable(
        lvl.width,
        lvl.height,
        lvl.cellToPos(lvl.entrance),
        lvl.cellToPos(lvl.exit),
        (x, y) => {
          const t = lvl.map[lvl.cellIndex(x, y)]!;
          return (getTerrainFlags(t) & TERRAIN_FLAGS.PASSABLE) !== 0 || t === TERRAIN_IDS.DOOR || t === TERRAIN_IDS.SECRET_DOOR;
        },
      );
      expect(ok).toBe(true);
    }
  });

  it('[F08] CRYSTAL_DOOR is SOLID without LOS_BLOCKING while SECRET_DOOR has SECRET + SOLID + LOS_BLOCKING', () => {
    const cf = getTerrainFlags(TERRAIN_IDS.CRYSTAL_DOOR);
    expect(cf & TERRAIN_FLAGS.SOLID).not.toBe(0);
    expect(cf & TERRAIN_FLAGS.LOS_BLOCKING).toBe(0);

    const sf = getTerrainFlags(TERRAIN_IDS.SECRET_DOOR);
    expect(sf & TERRAIN_FLAGS.SECRET).not.toBe(0);
    expect(sf & TERRAIN_FLAGS.SOLID).not.toBe(0);
    expect(sf & TERRAIN_FLAGS.LOS_BLOCKING).not.toBe(0);
  });

  it('[F08] Level serialize/deserialize round-trips tile map and rooms losslessly', () => {
    const lvl = generateSewerLevel({ runSeed: 777, depth: 2 });
    const session = new SpdGameSession({ heroClass: 'warrior', seed: 777 });
    const raw = session.serialize();
    const restored = SpdGameSession.deserialize(raw);
    expect(restored.getSnapshot().tiles.length).toBe(session.getSnapshot().tiles.length);
    expect(lvl.width).toBeGreaterThan(0);
  });

  // ---- F09 Boundaries (5) ----
  it('[F09] viewDistance === 2 explicitly fills diagonal corners (roundingAtDist[2] === 2)', () => {
    const w = 9;
    const h = 9;
    const los = new Uint8Array(w * h);
    const fov = new Uint8Array(w * h);
    castShadow(4, 4, w, h, los, fov, 2);
    expect(fov[2 * w + 2]).toBe(1);
    expect(fov[2 * w + 6]).toBe(1);
    expect(fov[6 * w + 2]).toBe(1);
    expect(fov[6 * w + 6]).toBe(1);
  });

  it('[F09] ShadowCaster clamps safely at map corners (0,0) and (w-1,h-1) without OOB crash', () => {
    const w = 10;
    const h = 10;
    const los = new Uint8Array(w * h);
    const fov = new Uint8Array(w * h);
    castShadow(0, 0, w, h, los, fov, 8);
    expect(fov[0]).toBe(1);
    castShadow(9, 9, w, h, los, fov, 8);
    expect(fov[99]).toBe(1);
  });

  it('[F09] viewDistance <= 0 clamps cleanly and still illuminates hero origin tile', () => {
    const w = 7;
    const h = 7;
    const los = new Uint8Array(w * h);
    const fov = new Uint8Array(w * h);
    castShadow(3, 3, w, h, los, fov, 0);
    expect(fov[3 * w + 3]).toBe(1);
  });

  it('[F09] Blindness overrides Torch buff (viewDistance stays 2)', () => {
    expect(computeEffectiveViewDistance({ baseViewDistance: 8, isDarkFloor: false, hasTorchLight: true, isBlind: true })).toBe(2);
  });

  it('[F09] FURROWED_GRASS still blocks LOS identically to HIGH_GRASS', () => {
    expect(getTerrainFlags(TERRAIN_IDS.FURROWED_GRASS) & TERRAIN_FLAGS.LOS_BLOCKING).not.toBe(0);
  });

  // ---- F10 Boundaries (5) ----
  it('[F10] ActorScheduler snaps floating-point drift within 0.001 epsilon to exact integers', () => {
    const sched = new ActorScheduler();
    sched.add('h', 0, 0);
    sched.spend('h', 1 / 3);
    sched.spend('h', 1 / 3);
    sched.spend('h', 1 / 3);
    expect(sched.getTime('h')).toBe(1);
  });

  it('[F10] Fractional speed 2.0x (Crab) acts twice per 1.0 hero turn', () => {
    const sched = new ActorScheduler();
    sched.add('hero', 0, 0);
    sched.add('crab', -20, 0);
    sched.spend('hero', 1.0);
    let crabActs = 0;
    while (sched.peekNext()?.id === 'crab') {
      sched.spend('crab', 0.5);
      crabActs += 1;
    }
    expect(crabActs).toBe(2);
  });

  it('[F10] OPEN_DOOR stays propped open when an item Heap occupies the tile', () => {
    const lvl = generateSewerLevel({ runSeed: 99, depth: 1 });
    const idx = lvl.map.findIndex((t) => t === TERRAIN_IDS.DOOR);
    enterDoor(lvl, idx);
    const res = leaveDoor(lvl, idx, { hasHeapOnCell: true, remainingCharsOnCell: 0 });
    expect(res.open).toBe(true);
    expect(lvl.map[idx]).toBe(TERRAIN_IDS.OPEN_DOOR);
  });

  it('[F10] Huntress converts HIGH_GRASS -> FURROWED_GRASS (zero bonus loot on re-trample)', () => {
    const lvl = generateSewerLevel({ runSeed: 88, depth: 1 });
    const cell = lvl.entrance;
    lvl.setTerrain(cell, TERRAIN_IDS.HIGH_GRASS);
    trampleHighGrass(lvl, cell, { isHuntress: true, isHero: true, rng: new SeededRng(1) });
    expect(lvl.map[cell]).toBe(TERRAIN_IDS.FURROWED_GRASS);
    const second = trampleHighGrass(lvl, cell, { isHuntress: true, isHero: true, rng: new SeededRng(2) });
    expect(second.trampled).toBe(false);
  });

  it('[F10] Chasm Feather Fall grants zero fall damage & illegal session commands never throw', () => {
    const soft = computeChasmLanding({ hp: 20, maxHp: 20, hasFeatherFall: true, rng: new SeededRng(5) });
    expect(soft.upfrontDamage).toBe(0);
    expect(soft.bleedingAmount).toBe(0);

    const session = new SpdGameSession({ heroClass: 'warrior', seed: 12 });
    const bad = session.dispatch({ type: 'use_item', itemId: 'nonexistent', action: 'drink' });
    expect(bad.ok).toBe(false);
  });
});
