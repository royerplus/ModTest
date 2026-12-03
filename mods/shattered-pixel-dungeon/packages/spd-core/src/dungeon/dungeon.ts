/**
 * Multi-Floor `Dungeon` Manager (Sewers Depths 1–5) with deterministic per-floor caching,
 * chapter progression drops ledger, Sad Ghost quest state, Goo boss lock/unlock,
 * chasm `WeakFloor -> PitRoom` transitions, mob respawner (Depth 1 `mobLimit = 0`),
 * and lossless JSON serialization.
 */
import { MUSIC_IDS, TERRAIN_IDS } from '@spd/shared';
import { createMobFromArchetype, SEWERS_BESTIARY } from '../actors/bestiary.ts';
import { GasGrid, type SerializedGasBlob } from '../actors/buffs.ts';
import { Mob, type SerializedMob } from '../actors/mob.ts';
import type { GroundHeap } from '../items/belongings.ts';
import { createItemInstance, type ItemInstance } from '../items/item-catalog.ts';
import { Level, type SerializedLevel } from '../level/level.ts';
import { generateSewerBossLevel } from '../level/sewer-boss-level.ts';
import {
  generateSewerLevel,
  planSewersChapter,
  type SewersChapterPlan,
} from '../level/sewer-level.ts';
import { SeededRng, deriveFloorSeed } from '../rng/seeded-rng.ts';

export const SEWERS_MAX_DEPTH = 5 as const;

export interface FloorState {
  readonly depth: number;
  readonly level: Level;
  mobs: Mob[];
  heaps: Map<number, GroundHeap>;
  toxicGas: GasGrid;
  stenchGas: GasGrid;
  respawnTimer: number;
}

export interface SerializedFloorState {
  readonly depth: number;
  readonly level: SerializedLevel;
  readonly mobs: SerializedMob[];
  readonly heaps: GroundHeap[];
  readonly toxicGas: SerializedGasBlob;
  readonly stenchGas: SerializedGasBlob;
  readonly respawnTimer: number;
}

export interface SadGhostQuestState {
  readonly depth: 2 | 3 | 4;
  readonly questType: 'rat' | 'gnoll' | 'crab';
  completed: boolean;
  rewardClaimed: boolean;
  readonly rewardWeapon: ItemInstance;
  readonly rewardArmor: ItemInstance;
}

export interface SerializedDungeon {
  readonly runSeed: number;
  readonly currentDepth: number;
  readonly chapterPlan: SewersChapterPlan;
  readonly floors: SerializedFloorState[];
  readonly nextMobSeq: number;
  readonly nextItemSeq: number;
  readonly sadGhostQuest: SadGhostQuestState;
  readonly gooDefeated: boolean;
  readonly amuletObtained: boolean;
  readonly pendingPitDepths: number[];
}

export class Dungeon {
  readonly runSeed: number;
  readonly chapterPlan: SewersChapterPlan;
  currentDepth = 1;
  floors: Map<number, FloorState> = new Map();
  sadGhostQuest: SadGhostQuestState;
  gooDefeated = false;
  amuletObtained = false;
  pendingPitDepths: Set<number> = new Set();

  private nextMobSeq = 1;
  private nextItemSeq = 1000;

  constructor(runSeed: number, initFirstFloor = true) {
    this.runSeed = Number.isFinite(runSeed) ? (Math.trunc(runSeed) >>> 0) || 1 : 1;
    this.chapterPlan = planSewersChapter(this.runSeed);

    const questRng = new SeededRng(deriveFloorSeed(this.runSeed, 99, 7));
    const rewardWeaponType = questRng.oneOf(['shortsword', 'hand_axe', 'spear', 'quarterstaff', 'dirk']);
    const rewardArmorType = questRng.oneOf(['leather_armor', 'mail_armor']);
    const rewardLevel = questRng.chances([1, 2, 1]) + 1; // +1 to +3 upgraded reward!
    this.sadGhostQuest = {
      depth: this.chapterPlan.sadGhostDepth,
      questType: this.chapterPlan.sadGhostQuestType,
      completed: false,
      rewardClaimed: false,
      rewardWeapon: createItemInstance(this.allocateItemId('q_wep'), rewardWeaponType, {
        level: rewardLevel,
        identified: true,
        cursed: false,
      }),
      rewardArmor: createItemInstance(this.allocateItemId('q_arm'), rewardArmorType, {
        level: rewardLevel,
        identified: true,
        cursed: false,
      }),
    };

    if (initFirstFloor) {
      this.getOrCreateFloor(1);
    }
  }

  allocateMobId(prefix = 'mob'): string {
    return `${prefix}_${this.nextMobSeq++}`;
  }

  allocateItemId(prefix = 'fl_it'): string {
    return `${prefix}_${this.nextItemSeq++}`;
  }

  get currentFloor(): FloorState {
    return this.getOrCreateFloor(this.currentDepth);
  }

  get level(): Level {
    return this.currentFloor.level;
  }

  getOrCreateFloor(depth: number, forcePitRoom = false): FloorState {
    const clamped = Math.max(1, Math.min(SEWERS_MAX_DEPTH, Math.trunc(depth)));
    const existing = this.floors.get(clamped);
    if (existing) return existing;

    const wantPit = forcePitRoom || this.pendingPitDepths.has(clamped);
    const level =
      clamped === 5
        ? generateSewerBossLevel(this.runSeed)
        : generateSewerLevel({
            runSeed: this.runSeed,
            depth: clamped as 1 | 2 | 3 | 4,
            chapterPlan: this.chapterPlan,
            forcePitRoom: wantPit,
          });

    const floorRng = new SeededRng(deriveFloorSeed(this.runSeed, clamped, 55));

    // Instantiate mobs from plannedMobSpawns
    const mobs: Mob[] = [];
    for (const spawn of level.plannedMobSpawns) {
      const m = createMobFromArchetype(this.allocateMobId(spawn.mobType), spawn.mobType, spawn.pos);
      if (spawn.isQuestTarget) m.isQuestTarget = true;
      if (spawn.mobType === 'sad_ghost') {
        m.questType = this.sadGhostQuest.questType;
        m.questCompleted = this.sadGhostQuest.completed;
        m.questRewardGiven = this.sadGhostQuest.rewardClaimed;
      }
      mobs.push(m);
    }

    // Instantiate heaps from plannedHeaps
    const heaps = new Map<number, GroundHeap>();
    for (const planned of level.plannedHeaps) {
      const items: ItemInstance[] = [];
      for (const itemType of planned.itemTypes) {
        const isGold = itemType === 'gold';
        const qty = isGold ? floorRng.intRange(15 + clamped * 5, 40 + clamped * 12) : 1;
        items.push(createItemInstance(this.allocateItemId('it'), itemType, { quantity: qty }));
      }
      const existingHeap = heaps.get(planned.pos);
      if (existingHeap) {
        existingHeap.items.push(...items);
      } else {
        heaps.set(planned.pos, {
          pos: planned.pos,
          heapType: planned.heapType,
          items,
        });
      }
    }

    const state: FloorState = {
      depth: clamped,
      level,
      mobs,
      heaps,
      toxicGas: new GasGrid('toxic_gas'),
      stenchGas: new GasGrid('stench_gas'),
      respawnTimer: 0,
    };
    this.floors.set(clamped, state);
    return state;
  }

  /** Drops an item onto `cell` in the active floor's heap map. */
  dropItem(floor: FloorState, cell: number, item: ItemInstance): GroundHeap {
    const existing = floor.heaps.get(cell);
    if (existing) {
      existing.items.push(item);
      return existing;
    }
    const heap: GroundHeap = { pos: cell, heapType: 'heap', items: [item] };
    floor.heaps.set(cell, heap);
    return heap;
  }

  /** Finds a safe landing cell for a chasm fall (using `pitSpawnCell` if `fallIntoPit` is true). */
  findFallLandingCell(targetFloor: FloorState, fallIntoPit: boolean, rng: SeededRng): number {
    if (fallIntoPit && targetFloor.level.pitSpawnCell !== null) {
      return targetFloor.level.pitSpawnCell;
    }
    const candidates: number[] = [];
    for (let i = 0; i < targetFloor.level.length; i++) {
      const t = targetFloor.level.getTerrain(i);
      if (
        (t === TERRAIN_IDS.EMPTY || t === TERRAIN_IDS.EMPTY_DECO || t === TERRAIN_IDS.GRASS) &&
        !targetFloor.mobs.some((m) => m.alive && m.pos === i)
      ) {
        candidates.push(i);
      }
    }
    return candidates.length > 0 ? rng.oneOf(candidates) : targetFloor.level.entrance;
  }

  /** Transitions to target depth and returns `{ floor, landingCell, musicTrackId }`. */
  transitionToDepth(
    targetDepth: number,
    mode: 'descend' | 'ascend' | 'fall',
    fallIntoPit: boolean,
    rng: SeededRng,
  ): { floor: FloorState; landingCell: number; musicTrackId: string } {
    const clamped = Math.max(1, Math.min(SEWERS_MAX_DEPTH, Math.trunc(targetDepth)));
    if (fallIntoPit) {
      this.pendingPitDepths.add(clamped);
    }
    this.currentDepth = clamped;
    const floor = this.getOrCreateFloor(clamped, fallIntoPit);

    let landingCell = floor.level.entrance;
    if (mode === 'ascend') {
      landingCell = floor.level.exit;
    } else if (mode === 'fall') {
      landingCell = this.findFallLandingCell(floor, fallIntoPit, rng);
    }

    const musicTrackId = this.getMusicTrackForDepth(clamped, floor.level.locked);
    return { floor, landingCell, musicTrackId };
  }

  getMusicTrackForDepth(depth: number, floorLocked: boolean): string {
    if (depth === 5) {
      return floorLocked ? MUSIC_IDS.SEWERS_BOSS : MUSIC_IDS.SEWERS_TENSE;
    }
    const tracks = [MUSIC_IDS.SEWERS_1, MUSIC_IDS.SEWERS_2, MUSIC_IDS.SEWERS_3];
    return tracks[(Math.max(1, depth) - 1) % tracks.length]!;
  }

  /** Periodic mob respawner (every 50 turns, >=12 tiles from hero, strictly disabled on Depth 1 pre-Amulet!). */
  tickRespawner(floor: FloorState, heroPos: number, turns: number, rng: SeededRng): Mob | null {
    const effectiveLimit = floor.depth === 1 && !this.amuletObtained ? 0 : floor.level.mobLimit;
    if (effectiveLimit <= 0 || floor.level.locked) return null;

    floor.respawnTimer += turns;
    if (floor.respawnTimer < 50) return null;
    floor.respawnTimer -= 50;

    const aliveHostiles = floor.mobs.filter((m) => m.alive && !m.isNpc).length;
    if (aliveHostiles >= effectiveLimit) return null;

    const occupied = new Set<number>([heroPos, ...floor.mobs.filter((m) => m.alive).map((m) => m.pos)]);
    const candidates: number[] = [];
    for (let i = 0; i < floor.level.length; i++) {
      if (
        floor.level.passable[i] === 1 &&
        floor.level.pit[i] === 0 &&
        !occupied.has(i) &&
        floor.level.heroFOV[i] === 0 &&
        floor.level.distance(i, heroPos) >= 12
      ) {
        candidates.push(i);
      }
    }
    if (candidates.length === 0) return null;

    const pos = rng.oneOf(candidates);
    const pool =
      floor.depth <= 2
        ? ['rat', 'snake', 'gnoll']
        : floor.depth === 3
          ? ['gnoll', 'crab', 'swarm']
          : ['gnoll', 'crab', 'slime', 'swarm'];
    const mobType = rng.oneOf(pool);
    if (!(mobType in SEWERS_BESTIARY)) return null;
    const spawned = createMobFromArchetype(this.allocateMobId(mobType), mobType, pos);
    spawned.aiState = 'wandering';
    spawned.anim = 'idle';
    floor.mobs.push(spawned);
    return spawned;
  }

  serialize(): SerializedDungeon {
    return {
      runSeed: this.runSeed,
      currentDepth: this.currentDepth,
      chapterPlan: this.chapterPlan,
      floors: Array.from(this.floors.values())
        .sort((a, b) => a.depth - b.depth)
        .map((f) => ({
          depth: f.depth,
          level: f.level.serialize(),
          mobs: f.mobs.map((m) => m.serialize()),
          heaps: Array.from(f.heaps.values())
            .sort((a, b) => a.pos - b.pos)
            .map((h) => ({ pos: h.pos, heapType: h.heapType, items: h.items.map((it) => ({ ...it })) })),
          toxicGas: f.toxicGas.serialize(),
          stenchGas: f.stenchGas.serialize(),
          respawnTimer: f.respawnTimer,
        })),
      nextMobSeq: this.nextMobSeq,
      nextItemSeq: this.nextItemSeq,
      sadGhostQuest: {
        ...this.sadGhostQuest,
        rewardWeapon: { ...this.sadGhostQuest.rewardWeapon },
        rewardArmor: { ...this.sadGhostQuest.rewardArmor },
      },
      gooDefeated: this.gooDefeated,
      amuletObtained: this.amuletObtained,
      pendingPitDepths: Array.from(this.pendingPitDepths).sort((a, b) => a - b),
    };
  }

  static deserialize(data: SerializedDungeon): Dungeon {
    const d = new Dungeon(data.runSeed, false);
    d.currentDepth = data.currentDepth;
    d.nextMobSeq = data.nextMobSeq;
    d.nextItemSeq = data.nextItemSeq;
    d.sadGhostQuest = {
      ...data.sadGhostQuest,
      rewardWeapon: { ...data.sadGhostQuest.rewardWeapon },
      rewardArmor: { ...data.sadGhostQuest.rewardArmor },
    };
    d.gooDefeated = data.gooDefeated;
    d.amuletObtained = data.amuletObtained;
    d.pendingPitDepths = new Set(data.pendingPitDepths);

    for (const sf of data.floors) {
      const heaps = new Map<number, GroundHeap>();
      for (const h of sf.heaps) {
        heaps.set(h.pos, {
          pos: h.pos,
          heapType: h.heapType,
          items: h.items.map((it) => ({ ...it })),
        });
      }
      d.floors.set(sf.depth, {
        depth: sf.depth,
        level: Level.deserialize(sf.level),
        mobs: sf.mobs.map((m) => Mob.deserialize(m)),
        heaps,
        toxicGas: GasGrid.deserialize(sf.toxicGas),
        stenchGas: GasGrid.deserialize(sf.stenchGas),
        respawnTimer: sf.respawnTimer,
      });
    }
    return d;
  }
}
