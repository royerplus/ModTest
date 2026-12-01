/**
 * Core shared contract types between `packages/spd-core` and `packages/bedrock-adapter`.
 * Pure TypeScript — ZERO `@minecraft/*` runtime or type imports.
 */

export type HeroClassId = 'warrior' | 'mage' | 'rogue' | 'huntress' | 'duelist' | 'cleric';

export const HERO_CLASS_IDS: readonly HeroClassId[] = [
  'warrior',
  'mage',
  'rogue',
  'huntress',
  'duelist',
  'cleric',
] as const;

export type LocaleCode = 'es' | 'en' | 'pt' | 'fr';

export type Direction8 = 'N' | 'NE' | 'E' | 'SE' | 'S' | 'SW' | 'W' | 'NW';

export const DIRECTION8_LIST: readonly Direction8[] = [
  'N',
  'NE',
  'E',
  'SE',
  'S',
  'SW',
  'W',
  'NW',
] as const;

export interface GridPos {
  x: number;
  y: number;
}

export interface Vec2 {
  x: number;
  y: number;
}

export interface Vec3 {
  x: number;
  y: number;
  z: number;
}

export const DIRECTION8_DELTAS: Readonly<Record<Direction8, Readonly<GridPos>>> = {
  N: { x: 0, y: -1 },
  NE: { x: 1, y: -1 },
  E: { x: 1, y: 0 },
  SE: { x: 1, y: 1 },
  S: { x: 0, y: 1 },
  SW: { x: -1, y: 1 },
  W: { x: -1, y: 0 },
  NW: { x: -1, y: -1 },
};

/** 0 = unseen, 1 = explored (dimmed memory), 2 = currently visible in hero FOV. */
export type TileVisState = 0 | 1 | 2;

export type MobAnimState = 'idle' | 'run' | 'attack' | 'die' | 'sleep' | 'zap' | 'pump';

export type MobFlashState = 'none' | 'hit' | 'burn' | 'chill' | 'ooze' | 'bleed';

export type MobAiState =
  | 'sleeping'
  | 'wandering'
  | 'investigating'
  | 'hunting'
  | 'fleeing'
  | 'passive';

export type LevelFeeling =
  | 'none'
  | 'chasm'
  | 'water'
  | 'grass'
  | 'dark'
  | 'large'
  | 'traps'
  | 'secrets';

export type DungeonRegion = 'sewers';

export type FloatingTextColor = 'default' | 'positive' | 'negative' | 'warning' | 'neutral';

export type LogColor = 'default' | 'positive' | 'negative' | 'warning' | 'highlight';

export type HeapType =
  | 'heap'
  | 'chest'
  | 'locked_chest'
  | 'crystal_chest'
  | 'tomb'
  | 'skeleton'
  | 'remains'
  | 'for_sale';

export type BagId =
  | 'backpack'
  | 'velvet_pouch'
  | 'scroll_holder'
  | 'potion_bandolier'
  | 'magical_holster';

export type QuickslotKind =
  | 'empty'
  | 'depleted'
  | 'weapon'
  | 'missile'
  | 'wand'
  | 'artifact'
  | 'potion'
  | 'scroll'
  | 'seed'
  | 'food'
  | 'item';

export type HungerState = 'fed' | 'hungry' | 'starving';

export interface BuffSnapshot {
  id: string;
  nameKey: string;
  iconId?: string;
  turnsRemaining?: number;
  tint?: 'positive' | 'negative' | 'neutral';
}

export interface ItemSnapshot {
  id: string;
  itemTypeId: string;
  spriteId: string;
  nameKey: string;
  descKey?: string;
  quantity: number;
  level: number;
  identified: boolean;
  cursed: boolean;
  cursedKnown: boolean;
  equipped: boolean;
  charges?: number;
  maxCharges?: number;
  actions: string[];
  defaultAction?: string;
  bagId: BagId;
  quickslotKind: QuickslotKind;
}

export interface QuickslotSnapshot {
  slotIndex: number;
  itemId: string | null;
  spriteId: string | null;
  kind: QuickslotKind;
  count?: number;
  charges?: number;
  maxCharges?: number;
  selected: boolean;
}

export interface KeyCounts {
  iron: number;
  golden: number;
  crystal: number;
  worn: number;
}

export interface MobSnapshot {
  id: string;
  entityTypeId: string;
  nameKey: string;
  descKey?: string;
  pos: GridPos;
  hp: number;
  maxHp: number;
  shield?: number;
  anim: MobAnimState;
  flashState?: MobFlashState;
  aiState: MobAiState;
  inFov: boolean;
  hostile: boolean;
  isBoss?: boolean;
  enraged?: boolean;
  buffs: BuffSnapshot[];
}

export interface HudSnapshot {
  heroClass: HeroClassId;
  hp: number;
  maxHp: number;
  shield: number;
  exp: number;
  maxExp: number;
  level: number;
  strength: number;
  depth: number;
  gold: number;
  dangerCount: number;
  keys: KeyCounts;
  feeling: LevelFeeling;
  hungerState: HungerState;
  hasTorch: boolean;
  isBlind: boolean;
  bossVisible: boolean;
  bossEnraged: boolean;
  bossHp?: number;
  bossMaxHp?: number;
  bossShield?: number;
  floorLocked: boolean;
  buffs: BuffSnapshot[];
  quickslots: QuickslotSnapshot[];
  subtitleText?: string;
}

export interface TileSnapshot {
  pos: GridPos;
  terrain: number;
  vis: TileVisState;
}

export interface HeapSnapshot {
  pos: GridPos;
  heapType: HeapType;
  topItemSpriteId: string | null;
  count: number;
}

export interface HeroSnapshot {
  heroClass: HeroClassId;
  pos: GridPos;
  hp: number;
  maxHp: number;
  shield: number;
  exp: number;
  maxExp: number;
  level: number;
  strength: number;
  gold: number;
  hunger: number;
  hungerState: HungerState;
  alive: boolean;
  buffs: BuffSnapshot[];
  inventory: ItemSnapshot[];
  quickslots: QuickslotSnapshot[];
  keys: KeyCounts;
}

export interface WindowOptionItem {
  id: string;
  labelKey: string;
  params?: Record<string, string | number>;
  enabled?: boolean;
}

export type WindowDescriptor =
  | {
      kind: 'options';
      id: string;
      titleKey: string;
      messageKey: string;
      messageParams?: Record<string, string | number>;
      options: WindowOptionItem[];
      /** Anti-misclick input guard in seconds (e.g., 0.2s for Chasm confirmation). */
      guardSeconds?: number;
      cancelable?: boolean;
    }
  | {
      kind: 'info_mob';
      mob: MobSnapshot;
    }
  | {
      kind: 'info_cell';
      pos: GridPos;
      terrain: number;
      titleKey: string;
      descKey: string;
      items?: ItemSnapshot[];
      mob?: MobSnapshot;
    }
  | {
      kind: 'bag';
      activeBag: BagId;
      availableBags: BagId[];
      items: ItemSnapshot[];
      gold: number;
    }
  | {
      kind: 'use_item';
      item: ItemSnapshot;
    }
  | {
      kind: 'hero';
      hero: HeroSnapshot;
      depth: number;
      seed: number;
    }
  | {
      kind: 'sad_ghost';
      npcId: string;
      questType: 'rat' | 'gnoll' | 'crab';
      titleKey: string;
      messageKey: string;
      rewards: ItemSnapshot[];
    }
  | {
      kind: 'quick_bar';
      quickslots: QuickslotSnapshot[];
    }
  | {
      kind: 'game_menu';
      depth: number;
      locale: LocaleCode;
    }
  | {
      kind: 'death';
      causeKey: string;
      depth: number;
      level: number;
      gold: number;
      heroClass: HeroClassId;
    }
  | {
      kind: 'langs';
      currentLocale: LocaleCode;
      availableLocales: readonly LocaleCode[];
    }
  | {
      kind: 'about';
    }
  | {
      kind: 'hero_info';
      heroClass: HeroClassId;
    };

export type PlayerCommand =
  | { type: 'step'; dir: Direction8 }
  | { type: 'wait'; rest?: boolean }
  | { type: 'search' }
  | { type: 'attack_mob'; mobId: string }
  | { type: 'approach_mob'; mobId: string }
  | { type: 'interact_tile'; pos: GridPos }
  | { type: 'use_item'; itemId: string; action: string; targetCell?: GridPos }
  | { type: 'use_quickslot'; slotIndex: number; targetCell?: GridPos }
  | { type: 'confirm_chasm_jump'; confirmed: boolean }
  | { type: 'descend_stairs' }
  | { type: 'ascend_stairs' }
  | { type: 'quest_choice'; npcId: string; choiceIndex: number }
  | { type: 'set_locale'; locale: LocaleCode }
  | { type: 'assign_quickslot'; slotIndex: number; itemId: string | null }
  | { type: 'cast_cleric_spell'; spellId: string; targetCell?: GridPos }
  | { type: 'use_weapon_ability'; targetCell?: GridPos }
  | { type: 'inspect_mob'; mobId: string }
  | { type: 'inspect_tile'; pos: GridPos };

export type DomainEvent =
  | {
      type: 'level_changed';
      depth: number;
      region: 'sewers';
      mode: 'descend' | 'ascend' | 'fall' | 'start';
      width: number;
      height: number;
      feeling: LevelFeeling;
    }
  | { type: 'tile_updated'; pos: GridPos; terrain: number; vis: TileVisState }
  | {
      type: 'fov_updated';
      viewDistance: number;
      isDarkFloor: boolean;
      hasTorch: boolean;
      isBlind: boolean;
      changedTiles: Array<{ pos: GridPos; terrain: number; vis: TileVisState }>;
      visibleMobIds: string[];
    }
  | { type: 'hero_moved'; from: GridPos; to: GridPos; durationTicks: number; terrain: number }
  | { type: 'mob_spawned'; mob: MobSnapshot }
  | { type: 'mob_moved'; mobId: string; from: GridPos; to: GridPos; anim: MobAnimState }
  | { type: 'mob_updated'; mob: MobSnapshot }
  | { type: 'mob_died'; mobId: string; pos: GridPos; xp: number }
  | { type: 'door_toggled'; pos: GridPos; open: boolean }
  | {
      type: 'item_heap_updated';
      pos: GridPos;
      topItemSpriteId: string | null;
      count: number;
      heapType: HeapType;
    }
  | {
      type: 'floating_text';
      pos: GridPos;
      text: string;
      color: FloatingTextColor;
      iconId?: number | string;
    }
  | { type: 'sound'; soundId: string; pos?: GridPos; pitch?: number; volume?: number }
  | { type: 'music'; trackId: string; fadeSeconds?: number }
  | { type: 'open_window'; window: WindowDescriptor }
  | {
      type: 'log';
      messageKey: string;
      params?: Record<string, string | number>;
      color: LogColor;
    }
  | {
      type: 'boss_bar';
      visible: boolean;
      nameKey?: string;
      hp?: number;
      maxHp?: number;
      shield?: number;
      enraged?: boolean;
    }
  | { type: 'hero_died'; causeKey: string; depth: number; level: number; gold: number }
  | { type: 'hud_dirty'; hud: HudSnapshot };

export interface CommandResult {
  ok: boolean;
  reasonKey?: string;
  reasonParams?: Record<string, string | number>;
  events: DomainEvent[];
  turnAdvanced: boolean;
}

export interface WorldStateSnapshot {
  seed: number;
  depth: number;
  region: DungeonRegion;
  width: number;
  height: number;
  feeling: LevelFeeling;
  isDarkFloor: boolean;
  floorLocked: boolean;
  turn: number;
  locale: LocaleCode;
  hero: HeroSnapshot;
  tiles: TileSnapshot[];
  mobs: MobSnapshot[];
  heaps: HeapSnapshot[];
  hud: HudSnapshot;
}

export interface SpdSessionApi {
  getSnapshot(): WorldStateSnapshot;
  getHudSnapshot(): HudSnapshot;
  dispatch(command: PlayerCommand): CommandResult;
  serialize(): string;
}
