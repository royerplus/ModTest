/**
 * Sewers Standard, Special, and Secret Room painters (`levels/rooms/`).
 * Pure TypeScript — ZERO `@minecraft/*` imports.
 */
import { TERRAIN_IDS } from '@spd/shared';
import type { SeededRng } from '../rng/seeded-rng.ts';
import type { Level, RoomKind, RoomRect } from './level.ts';
import { createTrap, rollSewersTrapType } from './traps.ts';

export interface RoomSizeSpec {
  readonly minW: number;
  readonly maxW: number;
  readonly minH: number;
  readonly maxH: number;
}

export function getRoomSizeSpec(kind: RoomKind): RoomSizeSpec {
  switch (kind) {
    case 'entrance':
    case 'exit':
      return { minW: 5, maxW: 7, minH: 5, maxH: 7 };
    case 'sewer_boss':
      return { minW: 9, maxW: 11, minH: 9, maxH: 11 };
    case 'rat_king':
      return { minW: 5, maxW: 7, minH: 5, maxH: 7 };
    case 'standard':
      return { minW: 5, maxW: 9, minH: 5, maxH: 9 };
    case 'pool':
    case 'garden':
    case 'library':
    case 'laboratory':
    case 'armory':
    case 'treasury':
    case 'traps':
    case 'statue':
    case 'storage':
    case 'magic_well':
    case 'crypt':
    case 'weak_floor':
    case 'pit':
    case 'chasm':
      return { minW: 5, maxW: 7, minH: 5, maxH: 7 };
    case 'secret_garden':
    case 'secret_hoard':
    case 'secret_larder':
    case 'secret_library':
    case 'secret_runestone':
    case 'secret_well':
      return { minW: 5, maxW: 7, minH: 5, maxH: 7 };
    default:
      return { minW: 5, maxW: 7, minH: 5, maxH: 7 };
  }
}

export function fillRect(
  level: Level,
  left: number,
  top: number,
  right: number,
  bottom: number,
  terrain: number,
): void {
  const x0 = Math.max(1, left);
  const y0 = Math.max(1, top);
  const x1 = Math.min(level.width - 2, right);
  const y1 = Math.min(level.height - 2, bottom);
  for (let y = y0; y <= y1; y++) {
    for (let x = x0; x <= x1; x++) {
      level.setTerrain(level.cellIndex(x, y), terrain);
    }
  }
}

export function roomCenter(level: Level, room: RoomRect): number {
  const cx = Math.floor((room.left + room.right) / 2);
  const cy = Math.floor((room.top + room.bottom) / 2);
  return level.cellIndex(cx, cy);
}

export function roomInteriorCells(level: Level, room: RoomRect): number[] {
  const cells: number[] = [];
  for (let y = room.top + 1; y <= room.bottom - 1; y++) {
    for (let x = room.left + 1; x <= room.right - 1; x++) {
      if (level.inBounds(x, y)) {
        cells.push(level.cellIndex(x, y));
      }
    }
  }
  return cells;
}

export function randomInteriorCell(level: Level, room: RoomRect, rng: SeededRng, avoidSet?: Set<number>): number {
  const cells = roomInteriorCells(level, room).filter(
    (c) => (!avoidSet || !avoidSet.has(c)) && level.passable[c] === 1 && !level.pit[c],
  );
  if (cells.length === 0) return roomCenter(level, room);
  return rng.oneOf(cells);
}

/** Paints room interior according to SPD v4.0.3 room semantics while preserving perimeter walls. */
export function paintRoom(level: Level, room: RoomRect, rng: SeededRng): void {
  const inL = room.left + 1;
  const inT = room.top + 1;
  const inR = room.right - 1;
  const inB = room.bottom - 1;
  if (inL > inR || inT > inB) return;

  const center = roomCenter(level, room);

  // Base floor fill
  fillRect(level, inL, inT, inR, inB, TERRAIN_IDS.EMPTY);

  // Occasional wall decorations on top wall
  for (let x = inL; x <= inR; x++) {
    const wallCell = level.cellIndex(x, room.top);
    if (level.getTerrain(wallCell) === TERRAIN_IDS.WALL && rng.chance(0.18)) {
      level.setTerrain(wallCell, TERRAIN_IDS.WALL_DECO);
    }
  }

  switch (room.kind) {
    case 'entrance': {
      level.entrance = center;
      level.setTerrain(center, TERRAIN_IDS.ENTRANCE);
      break;
    }
    case 'exit': {
      level.exit = center;
      level.setTerrain(center, level.depth === 5 ? TERRAIN_IDS.LOCKED_EXIT : TERRAIN_IDS.EXIT);
      break;
    }
    case 'sewer_boss': {
      // Wide arena with scattered water pools for Goo healing and clear center
      fillRect(level, inL, inT, inR, inB, TERRAIN_IDS.EMPTY);
      for (let y = inT; y <= inB; y++) {
        for (let x = inL; x <= inR; x++) {
          const cell = level.cellIndex(x, y);
          const distEdge = Math.min(x - inL, inR - x, y - inT, inB - y);
          if (distEdge >= 1 && distEdge <= 2 && rng.chance(0.42)) {
            level.setTerrain(cell, TERRAIN_IDS.WATER);
          }
        }
      }
      // Guarantee at least 4 water tiles for Goo healing mechanics
      const waterSpot = [
        level.cellIndex(inL + 1, inT + 1),
        level.cellIndex(inR - 1, inT + 1),
        level.cellIndex(inL + 1, inB - 1),
        level.cellIndex(inR - 1, inB - 1),
      ];
      for (const wc of waterSpot) {
        if (wc !== center) level.setTerrain(wc, TERRAIN_IDS.WATER);
      }
      // Boss exit locked in upper interior corner, Goo spawns at center
      const exitCell = level.cellIndex(Math.floor((inL + inR) / 2), inT + 1);
      level.exit = exitCell;
      level.setTerrain(exitCell, TERRAIN_IDS.LOCKED_EXIT);
      level.plannedMobSpawns.push({ mobType: 'goo', pos: center });
      break;
    }
    case 'rat_king': {
      fillRect(level, inL, inT, inR, inB, TERRAIN_IDS.EMPTY_SP);
      level.ratKingRoom = room;
      level.plannedMobSpawns.push({ mobType: 'rat_king', pos: center, isNpc: true });
      // Ring chests along perimeter of interior (up to 8 chests)
      const chestCells: number[] = [];
      for (let x = inL; x <= inR; x++) {
        chestCells.push(level.cellIndex(x, inT));
        if (inB !== inT) chestCells.push(level.cellIndex(x, inB));
      }
      for (let y = inT + 1; y <= inB - 1; y++) {
        chestCells.push(level.cellIndex(inL, y));
        if (inR !== inL) chestCells.push(level.cellIndex(inR, y));
      }
      const uniqueChests = Array.from(new Set(chestCells)).filter((c) => c !== center).slice(0, 8);
      for (const cc of uniqueChests) {
        level.plannedHeaps.push({
          pos: cc,
          heapType: 'chest',
          itemTypes: ['gold'],
        });
      }
      break;
    }
    case 'standard': {
      // Occasional decorative floor or center pedestal/statue (never blocking perimeter doors)
      for (let y = inT; y <= inB; y++) {
        for (let x = inL; x <= inR; x++) {
          if (rng.chance(0.08)) {
            level.setTerrain(level.cellIndex(x, y), TERRAIN_IDS.EMPTY_DECO);
          }
        }
      }
      if (inR - inL >= 4 && inB - inT >= 4 && rng.chance(0.25)) {
        level.setTerrain(center, TERRAIN_IDS.PEDESTAL);
      }
      break;
    }
    case 'pool': {
      fillRect(level, inL, inT, inR, inB, TERRAIN_IDS.WATER);
      level.setTerrain(center, TERRAIN_IDS.PEDESTAL);
      level.plannedHeaps.push({
        pos: center,
        heapType: 'heap',
        itemTypes: [rng.oneOf(['shortsword', 'hand_axe', 'leather_armor', 'potion_invisibility'])],
      });
      break;
    }
    case 'garden':
    case 'secret_garden': {
      fillRect(level, inL, inT, inR, inB, TERRAIN_IDS.HIGH_GRASS);
      level.setTerrain(center, TERRAIN_IDS.GRASS);
      level.plannedHeaps.push({
        pos: center,
        heapType: 'heap',
        itemTypes: ['seed_sungrass', 'dewdrop'],
      });
      break;
    }
    case 'library':
    case 'secret_library': {
      fillRect(level, inL, inT, inR, inB, TERRAIN_IDS.EMPTY_SP);
      // Perimeter bookshelves on top/sides if wide enough so center stays walkable
      if (inR - inL >= 2 && inB - inT >= 2) {
        level.setTerrain(level.cellIndex(inL, inT), TERRAIN_IDS.BOOKSHELF);
        level.setTerrain(level.cellIndex(inR, inT), TERRAIN_IDS.BOOKSHELF);
      }
      level.plannedHeaps.push({
        pos: center,
        heapType: 'heap',
        itemTypes: [rng.oneOf(['scroll_identify', 'scroll_remove_curse', 'scroll_magic_mapping'])],
      });
      break;
    }
    case 'laboratory': {
      fillRect(level, inL, inT, inR, inB, TERRAIN_IDS.EMPTY_SP);
      level.setTerrain(center, TERRAIN_IDS.ALCHEMY);
      const dropCell = level.cellIndex(inL, inB);
      level.plannedHeaps.push({
        pos: dropCell,
        heapType: 'heap',
        itemTypes: [rng.oneOf(['potion_healing', 'potion_liquid_flame', 'potion_frost', 'potion_purity'])],
      });
      break;
    }
    case 'armory': {
      fillRect(level, inL, inT, inR, inB, TERRAIN_IDS.EMPTY_SP);
      level.setTerrain(center, TERRAIN_IDS.STATUE_SP);
      const dropCell = level.cellIndex(inL, inT);
      level.plannedHeaps.push({
        pos: dropCell,
        heapType: 'heap',
        itemTypes: [rng.oneOf(['shortsword', 'spear', 'leather_armor', 'dirk'])],
      });
      break;
    }
    case 'treasury':
    case 'secret_hoard': {
      fillRect(level, inL, inT, inR, inB, TERRAIN_IDS.EMPTY_SP);
      level.setTerrain(center, TERRAIN_IDS.STATUE_SP);
      const c1 = level.cellIndex(inL, inT);
      const c2 = level.cellIndex(inR, inB);
      level.plannedHeaps.push({ pos: c1, heapType: 'chest', itemTypes: ['gold'] });
      if (c2 !== c1 && c2 !== center) {
        level.plannedHeaps.push({ pos: c2, heapType: 'heap', itemTypes: ['gold'] });
      }
      break;
    }
    case 'traps': {
      fillRect(level, inL, inT, inR, inB, TERRAIN_IDS.EMPTY);
      for (let y = inT + 1; y <= inB - 1; y++) {
        for (let x = inL + 1; x <= inR - 1; x++) {
          const cell = level.cellIndex(x, y);
          if (cell === center) continue;
          const trap = createTrap(rollSewersTrapType(rng), cell, true);
          level.traps.set(cell, trap);
          level.setTerrain(cell, TERRAIN_IDS.TRAP);
        }
      }
      level.setTerrain(center, TERRAIN_IDS.PEDESTAL);
      level.plannedHeaps.push({
        pos: center,
        heapType: 'chest',
        itemTypes: [rng.oneOf(['hand_axe', 'quarterstaff', 'wand_magic_missile', 'ring_haste'])],
      });
      break;
    }
    case 'statue': {
      fillRect(level, inL, inT, inR, inB, TERRAIN_IDS.EMPTY_SP);
      level.setTerrain(center, TERRAIN_IDS.STATUE);
      break;
    }
    case 'storage': {
      fillRect(level, inL, inT, inR, inB, TERRAIN_IDS.EMPTY_SP);
      level.plannedHeaps.push({
        pos: center,
        heapType: 'heap',
        itemTypes: [rng.oneOf(['ration', 'torch', 'potion_healing']), 'gold'],
      });
      break;
    }
    case 'magic_well':
    case 'secret_well': {
      fillRect(level, inL, inT, inR, inB, TERRAIN_IDS.EMPTY_SP);
      level.setTerrain(center, TERRAIN_IDS.WELL);
      break;
    }
    case 'crypt': {
      fillRect(level, inL, inT, inR, inB, TERRAIN_IDS.EMPTY_SP);
      level.plannedHeaps.push({
        pos: center,
        heapType: 'tomb',
        itemTypes: [rng.oneOf(['leather_armor', 'mail_armor', 'ring_evasion'])],
      });
      break;
    }
    case 'weak_floor': {
      // WeakFloor chasm room: jumping from these chasm cells sets fallIntoPit = true on depth+1
      fillRect(level, inL, inT, inR, inB, TERRAIN_IDS.EMPTY_SP);
      for (let y = inT + 1; y <= inB - 1; y++) {
        for (let x = inL + 1; x <= inR - 1; x++) {
          const c = level.cellIndex(x, y);
          level.setTerrain(c, TERRAIN_IDS.CHASM);
          level.weakFloorCells.add(c);
        }
      }
      if (level.weakFloorCells.size === 0) {
        level.setTerrain(center, TERRAIN_IDS.CHASM);
        level.weakFloorCells.add(center);
      }
      break;
    }
    case 'pit': {
      fillRect(level, inL, inT, inR, inB, TERRAIN_IDS.EMPTY_SP);
      level.pitSpawnCell = center;
      level.plannedHeaps.push({
        pos: center,
        heapType: 'skeleton',
        itemTypes: [rng.oneOf(['iron_key', 'crystal_key']), rng.oneOf(['ring_might', 'wand_frost', 'potion_healing'])],
      });
      break;
    }
    case 'chasm': {
      fillRect(level, inL, inT, inR, inB, TERRAIN_IDS.EMPTY);
      if (inR - inL >= 2 && inB - inT >= 2) {
        level.setTerrain(center, TERRAIN_IDS.CHASM);
      }
      break;
    }
    case 'secret_larder': {
      fillRect(level, inL, inT, inR, inB, TERRAIN_IDS.EMPTY_SP);
      level.plannedHeaps.push({ pos: center, heapType: 'heap', itemTypes: ['pasty', 'ration'] });
      break;
    }
    case 'secret_runestone': {
      fillRect(level, inL, inT, inR, inB, TERRAIN_IDS.EMPTY_SP);
      level.plannedHeaps.push({ pos: center, heapType: 'heap', itemTypes: ['arcane_stylus', 'scroll_upgrade'] });
      break;
    }
    default:
      break;
  }
}
