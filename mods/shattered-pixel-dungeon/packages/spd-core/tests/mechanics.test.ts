import { describe, expect, it } from 'bun:test';
import { SOUND_IDS, TERRAIN_IDS } from '@spd/shared';
import { Level } from '../src/level/level.ts';
import {
  BALLISTICA_FLAGS,
  castBallistica,
  castShadow,
  computeChasmLanding,
  computeEffectiveViewDistance,
  enterDoor,
  evaluateChasmStep,
  findPath,
  getStepBack,
  leaveDoor,
  trampleHighGrass,
  updateHeroFov,
} from '../src/mechanics/index.ts';
import { SeededRng } from '../src/rng/seeded-rng.ts';

function makeOpenRoom(w = 15, h = 15): Level {
  const lvl = new Level({ depth: 1, seed: 1, width: w, height: h });
  for (let y = 1; y < h - 1; y++) {
    for (let x = 1; x < w - 1; x++) {
      lvl.setTerrain(lvl.cellIndex(x, y), TERRAIN_IDS.EMPTY);
    }
  }
  return lvl;
}

describe('ShadowCaster FOV, PathFinder, Ballistica, Door, HighGrass & Chasm', () => {
  it('ShadowCaster fills diagonal corners at viewDistance === 2 and sees through CRYSTAL_DOOR', () => {
    const lvl = makeOpenRoom(11, 11);
    const fov = new Uint8Array(lvl.length);
    castShadow(5, 5, lvl.width, lvl.height, lvl.losBlocking, fov, 2);
    // Exact SPD distance=2 diagonal corner fill check
    expect(fov[lvl.cellIndex(7, 7)]).toBe(1);
    expect(fov[lvl.cellIndex(3, 3)]).toBe(1);
    expect(fov[lvl.cellIndex(7, 3)]).toBe(1);
    expect(fov[lvl.cellIndex(3, 7)]).toBe(1);

    // CRYSTAL_DOOR is SOLID without LOS_BLOCKING
    const wallX = 6;
    for (let y = 1; y < 10; y++) {
      lvl.setTerrain(lvl.cellIndex(wallX, y), y === 5 ? TERRAIN_IDS.CRYSTAL_DOOR : TERRAIN_IDS.WALL);
    }
    castShadow(5, 5, lvl.width, lvl.height, lvl.losBlocking, fov, 8);
    expect(lvl.solid[lvl.cellIndex(6, 5)]).toBe(1);
    expect(lvl.losBlocking[lvl.cellIndex(6, 5)]).toBe(0);
    expect(fov[lvl.cellIndex(8, 5)]).toBe(1);

    // Closed DOOR blocks LOS
    lvl.setTerrain(lvl.cellIndex(6, 5), TERRAIN_IDS.DOOR);
    castShadow(5, 5, lvl.width, lvl.height, lvl.losBlocking, fov, 8);
    expect(fov[lvl.cellIndex(8, 5)]).toBe(0);
  });

  it('computes viewDistance rules (8 default, 5 dark, 6 torch, 2 blind) and 3-state tile memory', () => {
    expect(computeEffectiveViewDistance({ baseViewDistance: 8, isDarkFloor: false, hasTorchLight: false, isBlind: false })).toBe(8);
    expect(computeEffectiveViewDistance({ baseViewDistance: 8, isDarkFloor: true, hasTorchLight: false, isBlind: false })).toBe(5);
    expect(computeEffectiveViewDistance({ baseViewDistance: 8, isDarkFloor: true, hasTorchLight: true, isBlind: false })).toBe(6);
    expect(computeEffectiveViewDistance({ baseViewDistance: 8, isDarkFloor: false, hasTorchLight: true, isBlind: true })).toBe(2);

    const lvl = makeOpenRoom(15, 15);
    const farCell = lvl.cellIndex(13, 13);
    expect(lvl.getTileVisState(farCell)).toBe(0);
    updateHeroFov(lvl, lvl.cellIndex(12, 12), { hasTorchLight: false, isBlind: false });
    expect(lvl.getTileVisState(farCell)).toBe(2);
    updateHeroFov(lvl, lvl.cellIndex(2, 2), { hasTorchLight: false, isBlind: false });
    expect(lvl.getTileVisState(farCell)).toBe(1); // Visited dim memory!
  });

  it('PathFinder handles 8-dir diagonals around walls and getStepBack flees away from threat', () => {
    const lvl = makeOpenRoom(11, 11);
    lvl.setTerrain(lvl.cellIndex(5, 4), TERRAIN_IDS.WALL);
    lvl.setTerrain(lvl.cellIndex(5, 5), TERRAIN_IDS.WALL);
    lvl.setTerrain(lvl.cellIndex(5, 6), TERRAIN_IDS.WALL);

    const path = findPath(lvl, lvl.cellIndex(3, 5), lvl.cellIndex(7, 5), lvl.passable);
    expect(path).not.toBeNull();
    expect(path![path!.length - 1]).toBe(lvl.cellIndex(7, 5));

    const flee = getStepBack(lvl, lvl.cellIndex(3, 5), lvl.cellIndex(4, 5), lvl.passable);
    expect(flee).toBeGreaterThanOrEqual(0);
    expect(lvl.distance(flee, lvl.cellIndex(4, 5))).toBeGreaterThan(lvl.distance(lvl.cellIndex(3, 5), lvl.cellIndex(4, 5)));
  });

  it('Ballistica stops on walls and characters according to stop flags', () => {
    const lvl = makeOpenRoom(11, 11);
    lvl.setTerrain(lvl.cellIndex(6, 5), TERRAIN_IDS.WALL);
    const rayWall = castBallistica(lvl, lvl.cellIndex(2, 5), lvl.cellIndex(9, 5), BALLISTICA_FLAGS.MAGIC_BOLT);
    expect(rayWall.collisionPos).toBe(lvl.cellIndex(5, 5));

    const charCell = lvl.cellIndex(4, 5);
    const rayChar = castBallistica(lvl, lvl.cellIndex(2, 5), lvl.cellIndex(9, 5), BALLISTICA_FLAGS.PROJECTILE, new Set([charCell]));
    expect(rayChar.collisionPos).toBe(charCell);
  });

  it('Door auto-opens and stays propped open if an item Heap or Char remains on the tile', () => {
    const lvl = makeOpenRoom(7, 7);
    const doorCell = lvl.cellIndex(3, 3);
    lvl.setTerrain(doorCell, TERRAIN_IDS.DOOR);

    const openRes = enterDoor(lvl, doorCell);
    expect(openRes.changed).toBe(true);
    expect(openRes.soundId).toBe(SOUND_IDS.DOOR_OPEN);
    expect(lvl.getTerrain(doorCell)).toBe(TERRAIN_IDS.OPEN_DOOR);

    // Propped open by dropped item heap!
    const propped = leaveDoor(lvl, doorCell, { hasHeapOnCell: true, remainingCharsOnCell: 0 });
    expect(propped.changed).toBe(false);
    expect(lvl.getTerrain(doorCell)).toBe(TERRAIN_IDS.OPEN_DOOR);

    // Closes once heap is picked up and tile is clear
    const closed = leaveDoor(lvl, doorCell, { hasHeapOnCell: false, remainingCharsOnCell: 0 });
    expect(closed.changed).toBe(true);
    expect(lvl.getTerrain(doorCell)).toBe(TERRAIN_IDS.DOOR);
  });

  it('HighGrass converts to FURROWED_GRASS for Huntress and GRASS for others (no drops on FURROWED_GRASS)', () => {
    const lvl = makeOpenRoom(7, 7);
    const cell = lvl.cellIndex(3, 3);
    lvl.setTerrain(cell, TERRAIN_IDS.HIGH_GRASS);

    const hRes = trampleHighGrass(lvl, cell, { isHuntress: true, isHero: true, rng: new SeededRng(1) });
    expect(hRes.trampled).toBe(true);
    expect(lvl.getTerrain(cell)).toBe(TERRAIN_IDS.FURROWED_GRASS);

    // Non-Huntress trampling FURROWED_GRASS gets GRASS with zero drops
    const wRes = trampleHighGrass(lvl, cell, { isHuntress: false, isHero: true, rng: new SeededRng(2) });
    expect(wRes.trampled).toBe(true);
    expect(lvl.getTerrain(cell)).toBe(TERRAIN_IDS.GRASS);
    expect(wRes.droppedItems.length).toBe(0);
  });

  it('Chasm evaluates confirmation, WeakFloor->PitRoom flag, Feather Fall immunity, and landing damage', () => {
    const lvl = makeOpenRoom(7, 7);
    const cell = lvl.cellIndex(3, 3);
    lvl.setTerrain(cell, TERRAIN_IDS.CHASM);
    lvl.weakFloorCells.add(cell);

    const walkCheck = evaluateChasmStep(lvl, cell, { flying: false, levitationTurnsRemaining: 0 });
    expect(walkCheck.requiresConfirmation).toBe(true);
    expect(walkCheck.fallIntoPit).toBe(true);

    const flySafe = evaluateChasmStep(lvl, cell, { flying: true, levitationTurnsRemaining: 5 });
    expect(flySafe.requiresConfirmation).toBe(false);

    const flyExpiring = evaluateChasmStep(lvl, cell, { flying: true, levitationTurnsRemaining: 1 });
    expect(flyExpiring.requiresConfirmation).toBe(true);

    const immune = computeChasmLanding({ hp: 20, maxHp: 20, hasFeatherFall: true, rng: new SeededRng(5) });
    expect(immune.upfrontDamage).toBe(0);
    expect(immune.bleedingAmount).toBe(0);
    expect(immune.crippleTurns).toBe(0);

    const hurt = computeChasmLanding({ hp: 20, maxHp: 20, hasFeatherFall: false, rng: new SeededRng(5) });
    expect(hurt.upfrontDamage).toBeGreaterThanOrEqual(10);
    expect(hurt.bleedingAmount).toBeGreaterThan(0);
    expect(hurt.crippleTurns).toBe(10);
  });
});
