/**
 * Procedural `SewerLevel` (Depths 1–4) + Sewers Chapter Guaranteed Progression Drops Planner.
 *
 * Faithful to SPD v4.0.3:
 *  - Feeling roll: `none` forced on Depth 1; 50% special across 7 non-none feelings on Depths 2–4
 *  - Guaranteed Sewers chapter drops across Depths 1–4: exact `2× potion_strength`,
 *    `3× scroll_upgrade`, `1× arcane_stylus`, plus `laboratory` room on Depth 3 or 4
 *  - Cellular-automata water & grass patches scaled by Feeling (`water` / `grass`)
 *  - Sewers traps (`normalIntRange(2, 3 + floor(depth/5))`, doubled on `traps` feeling)
 *  - Sad Ghost NPC & quest miniboss marker on deterministic depth in `{2, 3, 4}`
 *  - Depth 1 `mobLimit = 0` (pre-Amulet no respawns after initial population).
 */
import { TERRAIN_IDS, type LevelFeeling } from '@spd/shared';
import { SeededRng, deriveFloorSeed } from '../rng/seeded-rng.ts';
import { buildRoomGraphLevel, type BuilderKind, type RoomBlueprint } from './builders.ts';
import type { Level, RoomKind } from './level.ts';
import { randomInteriorCell } from './rooms.ts';
import { createTrap, rollSewersTrapType } from './traps.ts';

const SPECIAL_FEELINGS: readonly LevelFeeling[] = [
  'chasm',
  'water',
  'grass',
  'dark',
  'large',
  'traps',
  'secrets',
];

const SEWERS_SPECIAL_ROOMS: readonly RoomKind[] = [
  'pool',
  'garden',
  'library',
  'armory',
  'treasury',
  'traps',
  'statue',
  'storage',
  'magic_well',
  'crypt',
  'weak_floor',
];

const SEWERS_SECRET_ROOMS: readonly RoomKind[] = [
  'secret_garden',
  'secret_hoard',
  'secret_larder',
  'secret_library',
  'secret_runestone',
  'secret_well',
];

export interface SewersChapterPlan {
  readonly runSeed: number;
  readonly dropsByDepth: Readonly<Record<1 | 2 | 3 | 4, readonly string[]>>;
  readonly laboratoryDepth: 3 | 4;
  readonly sadGhostDepth: 2 | 3 | 4;
  readonly sadGhostQuestType: 'rat' | 'gnoll' | 'crab';
}

/**
 * Deterministically plans guaranteed Sewers Chapter (Depths 1–4) progression drops and quests:
 *  - Exactly **2 Potions of Strength** (1 in Depths 1–2, 1 in Depths 3–4)
 *  - Exactly **3 Scrolls of Upgrade** (spread across Depths 1–4, max 2 per pair)
 *  - Exactly **1 Arcane Stylus** (in Depths 1–4)
 *  - Exactly **1 Laboratory room** on Depth 3 or 4
 *  - Exactly **1 Sad Ghost quest** on Depth 2 (`rat` → Fetid Rat), 3 (`gnoll` → Gnoll Trickster), or 4 (`crab` → Great Crab).
 */
export function planSewersChapter(runSeed: number): SewersChapterPlan {
  const rng = new SeededRng(deriveFloorSeed(runSeed, 0, 101));
  const drops: Record<1 | 2 | 3 | 4, string[]> = { 1: [], 2: [], 3: [], 4: [] };

  // 2 Potions of Strength: one in {1, 2}, one in {3, 4} (matches SPD Generator.LimitedDrop)
  const pos1 = (rng.intRange(1, 2) as 1 | 2);
  const pos2 = (rng.intRange(3, 4) as 3 | 4);
  drops[pos1].push('potion_strength');
  drops[pos2].push('potion_strength');

  // 3 Scrolls of Upgrade across Depths 1..4 (at least 1 in {1,2}, at least 1 in {3,4})
  const souDepths: Array<1 | 2 | 3 | 4> = [
    rng.intRange(1, 2) as 1 | 2,
    rng.intRange(3, 4) as 3 | 4,
    rng.intRange(1, 4) as 1 | 2 | 3 | 4,
  ];
  for (const d of souDepths) {
    drops[d].push('scroll_upgrade');
  }

  // 1 Arcane Stylus across Depths 1..4
  const stylusDepth = rng.intRange(1, 4) as 1 | 2 | 3 | 4;
  drops[stylusDepth].push('arcane_stylus');

  // 1 Laboratory room guaranteed on Depth 3 or 4
  const laboratoryDepth = rng.intRange(3, 4) as 3 | 4;

  // Sad Ghost appears on Depth 2, 3, or 4 with matching quest miniboss
  const sadGhostDepth = rng.intRange(2, 4) as 2 | 3 | 4;
  const sadGhostQuestType: 'rat' | 'gnoll' | 'crab' =
    sadGhostDepth === 2 ? 'rat' : sadGhostDepth === 3 ? 'gnoll' : 'crab';

  return {
    runSeed,
    dropsByDepth: drops,
    laboratoryDepth,
    sadGhostDepth,
    sadGhostQuestType,
  };
}

/** Cellular-automata patch generator mirroring SPD `Patch.generate(w, h, seedPercent, nGen)`. */
export function generatePatch(
  width: number,
  height: number,
  fillRatio: number,
  generations: number,
  rng: SeededRng,
): Uint8Array {
  let cur = new Uint8Array(width * height);
  let next = new Uint8Array(width * height);
  for (let i = 0; i < cur.length; i++) {
    cur[i] = rng.float() < fillRatio ? 1 : 0;
  }
  for (let g = 0; g < generations; g++) {
    for (let y = 1; y < height - 1; y++) {
      for (let x = 1; x < width - 1; x++) {
        let count = 0;
        for (let dy = -1; dy <= 1; dy++) {
          for (let dx = -1; dx <= 1; dx++) {
            count += cur[(y + dy) * width + (x + dx)]!;
          }
        }
        next[y * width + x] = count >= 5 ? 1 : 0;
      }
    }
    const tmp = cur;
    cur = next;
    next = tmp;
  }
  return cur;
}

export function rollSewerFeeling(depth: number, rng: SeededRng): LevelFeeling {
  if (depth <= 1) return 'none';
  if (!rng.chance(0.5)) return 'none';
  return rng.oneOf(SPECIAL_FEELINGS);
}

function rollStandardSewerMob(depth: number, rng: SeededRng): string {
  // Exact SPD MobSpawner Sewers weights + 2% rare alt swap
  const rollRare = (base: string, rare: string): string => (rng.chance(0.02) ? rare : base);
  if (depth === 1) {
    const idx = rng.chances([3, 1]);
    return idx === 0 ? rollRare('rat', 'albino_rat') : 'snake';
  }
  if (depth === 2) {
    const idx = rng.chances([2, 1, 2]);
    if (idx === 0) return rollRare('rat', 'albino_rat');
    if (idx === 1) return 'snake';
    return rollRare('gnoll', 'gnoll_exile');
  }
  if (depth === 3) {
    const idx = rng.chances([1, 2, 1, 1]);
    if (idx === 0) return rollRare('rat', 'albino_rat');
    if (idx === 1) return rollRare('gnoll', 'gnoll_exile');
    if (idx === 2) return rollRare('crab', 'hermit_crab');
    return 'swarm';
  }
  // Depth 4
  const idx = rng.chances([1, 2, 1, 2]);
  if (idx === 0) return rollRare('gnoll', 'gnoll_exile');
  if (idx === 1) return rollRare('crab', 'hermit_crab');
  if (idx === 2) return 'swarm';
  return rollRare('slime', 'caustic_slime');
}

export interface GenerateSewerLevelOptions {
  readonly runSeed: number;
  readonly depth: 1 | 2 | 3 | 4;
  readonly chapterPlan?: SewersChapterPlan;
  readonly forceFeeling?: LevelFeeling;
  readonly forcePitRoom?: boolean;
}

/** Generates a deterministic `SewerLevel` for Depths 1–4. */
export function generateSewerLevel(opts: GenerateSewerLevelOptions): Level {
  const { runSeed, depth } = opts;
  const plan = opts.chapterPlan ?? planSewersChapter(runSeed);
  const floorSeed = deriveFloorSeed(runSeed, depth, 0);
  const rng = new SeededRng(floorSeed);

  const feeling = opts.forceFeeling ?? rollSewerFeeling(depth, rng);
  const builderKind: BuilderKind = rng.chance(0.5) ? 'loop' : 'figure_eight';

  // Standard room count (SPD: 4–6 base, scaled ×1.5 on `large`)
  let nStandard = rng.intRange(4, 6);
  if (feeling === 'large') {
    nStandard = Math.min(8, Math.ceil(nStandard * 1.5));
  }

  const mainLoopRooms: RoomBlueprint[] = [{ kind: 'entrance' }];
  const exitPosInLoop = Math.max(2, Math.floor((nStandard + 2) / 2));
  for (let i = 0; i < nStandard; i++) {
    if (i === exitPosInLoop - 1) {
      mainLoopRooms.push({ kind: 'exit' });
    }
    mainLoopRooms.push({ kind: feeling === 'chasm' && rng.chance(0.35) ? 'chasm' : 'standard' });
  }
  if (!mainLoopRooms.some((r) => r.kind === 'exit')) {
    mainLoopRooms.push({ kind: 'exit' });
  }

  // Special branch rooms (1–2, +1 on large, guaranteed Laboratory on labDepth, Pit if forced from WeakFloor above)
  const branchRooms: RoomBlueprint[] = [];
  if (plan.laboratoryDepth === depth) {
    branchRooms.push({ kind: 'laboratory' });
  }
  if (opts.forcePitRoom) {
    branchRooms.push({ kind: 'pit' });
  }
  const desiredSpecial = rng.intRange(1, 2) + (feeling === 'large' ? 1 : 0);
  const specialPool = rng.shuffle([...SEWERS_SPECIAL_ROOMS]);
  for (const kind of specialPool) {
    if (branchRooms.length >= desiredSpecial) break;
    if (kind === 'weak_floor' && depth === 4) continue; // Don't drop into Depth 5 boss via pit
    if (!branchRooms.some((b) => b.kind === kind)) {
      branchRooms.push({ kind });
    }
  }

  // Secret rooms (1 on depths >= 2, +1 on `secrets` feeling)
  const secretRooms: RoomBlueprint[] = [];
  const nSecrets = (depth >= 2 && rng.chance(0.45) ? 1 : 0) + (feeling === 'secrets' ? 1 : 0);
  const secretPool = rng.shuffle([...SEWERS_SECRET_ROOMS]);
  for (let i = 0; i < Math.min(nSecrets, secretPool.length); i++) {
    secretRooms.push({ kind: secretPool[i]!, isSecret: true });
  }

  const { level } = buildRoomGraphLevel({
    depth,
    seed: floorSeed,
    feeling,
    builderKind,
    mainLoopRooms,
    branchRooms,
    secretRooms,
    rng,
    mobLimit: depth === 1 ? 0 : 8,
  });

  // Cellular-automata water & grass overlays (preserving special tiles/stairs/doors)
  const waterFill = feeling === 'water' ? 0.72 : 0.30;
  const grassFill = feeling === 'grass' ? 0.68 : 0.20;
  const waterPatch = generatePatch(level.width, level.height, waterFill, 4, rng);
  const grassPatch = generatePatch(level.width, level.height, grassFill, 4, rng);

  for (let i = 0; i < level.length; i++) {
    const t = level.getTerrain(i);
    if (t === TERRAIN_IDS.EMPTY) {
      if (waterPatch[i] === 1) {
        level.setTerrain(i, TERRAIN_IDS.WATER);
      } else if (grassPatch[i] === 1) {
        level.setTerrain(i, rng.chance(0.65) ? TERRAIN_IDS.HIGH_GRASS : TERRAIN_IDS.GRASS);
      }
    }
  }

  // Scatter Sewers traps (`normalIntRange(2, 3 + floor(depth/5))`, extra on `traps` feeling)
  const trapCount = rng.normalIntRange(2, 3 + Math.floor(depth / 5)) * (feeling === 'traps' ? 2 : 1);
  const emptyCandidates: number[] = [];
  for (let i = 0; i < level.length; i++) {
    const t = level.getTerrain(i);
    if (t === TERRAIN_IDS.EMPTY && i !== level.entrance && i !== level.exit && !level.traps.has(i)) {
      emptyCandidates.push(i);
    }
  }
  rng.shuffle(emptyCandidates);
  for (let i = 0; i < Math.min(trapCount, emptyCandidates.length); i++) {
    const cell = emptyCandidates[i]!;
    const visible = feeling === 'traps' || rng.chance(0.35);
    const trap = createTrap(rollSewersTrapType(rng), cell, visible);
    level.traps.set(cell, trap);
    level.setTerrain(cell, visible ? TERRAIN_IDS.TRAP : TERRAIN_IDS.SECRET_TRAP);
  }

  // Place guaranteed chapter progression drops + standard floor loot (food ration, torch on dark floor, gold)
  const floorDrops = [...(plan.dropsByDepth[depth] ?? [])];
  floorDrops.push('ration');
  if (feeling === 'dark') {
    floorDrops.push('torch');
  }
  level.plannedDrops = [...floorDrops];

  const dropRooms = level.rooms.filter((r) => !r.isSecret && r.kind !== 'entrance');
  const occupiedLoot = new Set<number>([level.entrance, level.exit]);
  for (const itemType of floorDrops) {
    const room = dropRooms.length > 0 ? rng.oneOf(dropRooms) : level.rooms[0]!;
    const pos = randomInteriorCell(level, room, rng, occupiedLoot);
    occupiedLoot.add(pos);
    level.plannedHeaps.push({
      pos,
      heapType: 'heap',
      itemTypes: [itemType],
    });
  }

  // Extra ambient Sewers loot (gold + random scroll/potion/seed/gear)
  const extraLootCount = rng.intRange(2, 4);
  const ambientPool = [
    'gold',
    'gold',
    'potion_healing',
    'potion_liquid_flame',
    'potion_frost',
    'potion_mind_vision',
    'potion_levitation',
    'potion_invisibility',
    'scroll_identify',
    'scroll_magic_mapping',
    'scroll_remove_curse',
    'scroll_teleportation',
    'scroll_rage',
    'seed_sungrass',
    'seed_firebloom',
    'seed_earthroot',
    'throwing_stone',
    'shortsword',
    'leather_armor',
    'dewdrop',
  ];
  for (let i = 0; i < extraLootCount; i++) {
    const room = dropRooms.length > 0 ? rng.oneOf(dropRooms) : level.rooms[0]!;
    const pos = randomInteriorCell(level, room, rng, occupiedLoot);
    occupiedLoot.add(pos);
    level.plannedHeaps.push({
      pos,
      heapType: 'heap',
      itemTypes: [rng.oneOf(ambientPool)],
    });
  }

  // Spawn initial mobs (avoiding entrance room!)
  const mobRooms = level.rooms.filter(
    (r) => !r.isSecret && r.kind !== 'entrance' && r.kind !== 'pit' && r.kind !== 'weak_floor',
  );
  const occupiedMobs = new Set<number>([level.entrance, level.exit]);
  const initialMobCount = depth === 1 ? rng.intRange(4, 5) : rng.intRange(5, 7);
  for (let i = 0; i < initialMobCount; i++) {
    if (mobRooms.length === 0) break;
    const room = rng.oneOf(mobRooms);
    const pos = randomInteriorCell(level, room, rng, occupiedMobs);
    occupiedMobs.add(pos);
    level.plannedMobSpawns.push({
      mobType: rollStandardSewerMob(depth, rng),
      pos,
    });
  }

  // Sad Ghost NPC + Quest Miniboss on deterministic depth in {2, 3, 4}
  if (plan.sadGhostDepth === depth && mobRooms.length > 0) {
    const ghostRoom = rng.oneOf(mobRooms);
    const ghostPos = randomInteriorCell(level, ghostRoom, rng, occupiedMobs);
    occupiedMobs.add(ghostPos);
    level.sadGhostPos = ghostPos;
    level.plannedMobSpawns.push({ mobType: 'sad_ghost', pos: ghostPos, isNpc: true });

    const bossRoom = rng.oneOf(mobRooms);
    const bossPos = randomInteriorCell(level, bossRoom, rng, occupiedMobs);
    occupiedMobs.add(bossPos);
    const questMobType =
      plan.sadGhostQuestType === 'rat'
        ? 'fetid_rat'
        : plan.sadGhostQuestType === 'gnoll'
          ? 'gnoll_trickster'
          : 'great_crab';
    level.plannedMobSpawns.push({ mobType: questMobType, pos: bossPos, isQuestTarget: true });
  }

  level.buildFlagMaps();
  return level;
}
