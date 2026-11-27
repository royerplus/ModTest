/**
 * Canonical Bedrock 1.26.60.5 & Shattered Pixel Dungeon v4.0.3 identifier registry.
 * Pure TypeScript — ZERO `@minecraft/*` imports.
 */

import type { HeroClassId, Vec3 } from './contracts.ts';

/** 19 canonical Phase 1 custom Bedrock 1.26.60.5 block identifiers (`spd:*`). */
export const BLOCK_IDS = {
  VOID_BLACK: 'spd:void_black',
  CEILING_VOID: 'spd:ceiling_void',
  SEWER_FLOOR: 'spd:sewer_floor',
  SEWER_WALL: 'spd:sewer_wall',
  SEWER_WALL_DECO: 'spd:sewer_wall_deco',
  SEWER_WATER: 'spd:sewer_water',
  SEWER_HIGH_GRASS: 'spd:sewer_high_grass',
  SEWER_GRASS: 'spd:sewer_grass',
  SEWER_CHASM_LIP: 'spd:sewer_chasm_lip',
  SEWER_TRAP: 'spd:sewer_trap',
  SEWER_PEDESTAL: 'spd:sewer_pedestal',
  SEWER_STATUE: 'spd:sewer_statue',
  SEWER_BOOKSHELF: 'spd:sewer_bookshelf',
  SEWER_BARRICADE: 'spd:sewer_barricade',
  SEWER_ALCHEMY: 'spd:sewer_alchemy',
  SEWER_WELL: 'spd:sewer_well',
  DOOR_FRAME: 'spd:door_frame',
  STAIRS_DOWN: 'spd:stairs_down',
  STAIRS_UP: 'spd:stairs_up',
} as const;

export type BlockId = (typeof BLOCK_IDS)[keyof typeof BLOCK_IDS];

export const BLOCK_STATE_IDS = {
  VIS: 'spd:vis',
  ACTIVE: 'spd:active',
  VARIANT: 'spd:variant',
  FURROWED: 'spd:furrowed',
  LOCKED: 'spd:locked',
} as const;

export const BLOCK_TAG_IDS = {
  FLOOR: 'spd:floor',
  WALL: 'spd:wall',
  LIQUID: 'spd:liquid',
  FOLIAGE: 'spd:foliage',
  STAIRS: 'spd:stairs',
  VOID: 'spd:void',
  SILENT: 'spd:silent',
} as const;

export const BLOCK_SOUND_GROUPS = {
  SILENT: 'spd_silent',
} as const;

/** 33 canonical Phase 1 custom Bedrock entity identifiers (`spd:*`). */
export const ENTITY_IDS = {
  // 6 Playable Hero Classes
  HERO_WARRIOR: 'spd:hero_warrior',
  HERO_MAGE: 'spd:hero_mage',
  HERO_ROGUE: 'spd:hero_rogue',
  HERO_HUNTRESS: 'spd:hero_huntress',
  HERO_DUELIST: 'spd:hero_duelist',
  HERO_CLERIC: 'spd:hero_cleric',

  // 14 Sewers Mobs, Minibosses & Goo Boss
  RAT: 'spd:rat',
  ALBINO_RAT: 'spd:albino_rat',
  SNAKE: 'spd:snake',
  GNOLL: 'spd:gnoll',
  GNOLL_EXILE: 'spd:gnoll_exile',
  CRAB: 'spd:crab',
  HERMIT_CRAB: 'spd:hermit_crab',
  SWARM: 'spd:swarm',
  SLIME: 'spd:slime',
  CAUSTIC_SLIME: 'spd:caustic_slime',
  FETID_RAT: 'spd:fetid_rat',
  GNOLL_TRICKSTER: 'spd:gnoll_trickster',
  GREAT_CRAB: 'spd:great_crab',
  GOO: 'spd:goo',

  // 2 Sewers NPCs
  SAD_GHOST: 'spd:sad_ghost',
  RAT_KING: 'spd:rat_king',

  // Floor Item Drop & 3 Interactive Props
  ITEM_DROP: 'spd:item_drop',
  CHEST: 'spd:chest',
  TOMB: 'spd:tomb',
  CRYSTAL_CHEST: 'spd:crystal_chest',

  // 6 World-Space 2D UI Entities
  UI_PANEL: 'spd:ui_panel',
  UI_TITLE_PANEL: 'spd:ui_title_panel',
  UI_HERO_CARD: 'spd:ui_hero_card',
  UI_BUTTON: 'spd:ui_button',
  UI_ICON: 'spd:ui_icon',
  TARGET_RETICLE: 'spd:target_reticle',

  // 1 Hinged 3D Door Entity
  DOOR_ENTITY: 'spd:door_entity',
} as const;

export type EntityId = (typeof ENTITY_IDS)[keyof typeof ENTITY_IDS];

export const HERO_CLASS_ENTITY_IDS: Readonly<Record<HeroClassId, EntityId>> = {
  warrior: ENTITY_IDS.HERO_WARRIOR,
  mage: ENTITY_IDS.HERO_MAGE,
  rogue: ENTITY_IDS.HERO_ROGUE,
  huntress: ENTITY_IDS.HERO_HUNTRESS,
  duelist: ENTITY_IDS.HERO_DUELIST,
  cleric: ENTITY_IDS.HERO_CLERIC,
};

/** 11 synced entity property identifiers (`client_sync: true`). */
export const ENTITY_PROPERTY_IDS = {
  ANIM_STATE: 'spd:anim_state',
  IN_FOV: 'spd:in_fov',
  HOVERED: 'spd:hovered',
  VARIANT: 'spd:variant',
  HOVER_IDX: 'spd:hover_idx',
  ICON_U: 'spd:icon_u',
  ICON_V: 'spd:icon_v',
  DOOR_OPEN: 'spd:door_open',
  DOOR_LOCKED: 'spd:door_locked',
  FLASH_STATE: 'spd:flash_state',
  ENRAGED: 'spd:enraged',
} as const;

export type EntityPropertyId = (typeof ENTITY_PROPERTY_IDS)[keyof typeof ENTITY_PROPERTY_IDS];

/** All 67 upstream Shattered Pixel Dungeon v4.0.3 SFX (`Assets.Sounds`, `sounds/*.mp3`). */
export const UPSTREAM_SOUND_IDS = {
  ALERT: 'spd.alert',
  ATK_CROSSBOW: 'spd.atk_crossbow',
  ATK_SPIRITBOW: 'spd.atk_spiritbow',
  BADGE: 'spd.badge',
  BEACON: 'spd.beacon',
  BEE: 'spd.bee',
  BLAST: 'spd.blast',
  BONES: 'spd.bones',
  BOSS: 'spd.boss',
  BURNING: 'spd.burning',
  CHAINS: 'spd.chains',
  CHALLENGE: 'spd.challenge',
  CHARGEUP: 'spd.chargeup',
  CHARMS: 'spd.charms',
  CLICK: 'spd.click',
  CURSED: 'spd.cursed',
  DEATH: 'spd.death',
  DEBUFF: 'spd.debuff',
  DEGRADE: 'spd.degrade',
  DESCEND: 'spd.descend',
  DEWDROP: 'spd.dewdrop',
  DOOR_OPEN: 'spd.door_open',
  DRINK: 'spd.drink',
  EAT: 'spd.eat',
  EVOKE: 'spd.evoke',
  FALLING: 'spd.falling',
  GAS: 'spd.gas',
  GHOST: 'spd.ghost',
  GOLD: 'spd.gold',
  GRASS: 'spd.grass',
  HEALTH_CRITICAL: 'spd.health_critical',
  HEALTH_WARN: 'spd.health_warn',
  HIT: 'spd.hit',
  HIT_ARROW: 'spd.hit_arrow',
  HIT_CRUSH: 'spd.hit_crush',
  HIT_MAGIC: 'spd.hit_magic',
  HIT_PARRY: 'spd.hit_parry',
  HIT_SLASH: 'spd.hit_slash',
  HIT_STAB: 'spd.hit_stab',
  HIT_STRONG: 'spd.hit_strong',
  ITEM: 'spd.item',
  LEVELUP: 'spd.levelup',
  LIGHTNING: 'spd.lightning',
  LULLABY: 'spd.lullaby',
  MASTERY: 'spd.mastery',
  MELD: 'spd.meld',
  MIMIC: 'spd.mimic',
  MINE: 'spd.mine',
  MISS: 'spd.miss',
  PLANT: 'spd.plant',
  PUFF: 'spd.puff',
  RAY: 'spd.ray',
  READ: 'spd.read',
  ROCKS: 'spd.rocks',
  SCAN: 'spd.scan',
  SECRET: 'spd.secret',
  SHATTER: 'spd.shatter',
  SHEEP: 'spd.sheep',
  STEP: 'spd.step',
  STURDY: 'spd.sturdy',
  TELEPORT: 'spd.teleport',
  TOMB: 'spd.tomb',
  TRAMPLE: 'spd.trample',
  TRAP: 'spd.trap',
  UNLOCK: 'spd.unlock',
  WATER: 'spd.water',
  ZAP: 'spd.zap',
} as const;

/** 3 Bedrock UI lifecycle sound cues (window open/close/hover). */
export const UI_SOUND_IDS = {
  UI_OPEN: 'spd.ui.open',
  UI_CLOSE: 'spd.ui.close',
  UI_HOVER: 'spd.ui.hover',
} as const;

/** All 70 canonical sound identifiers (67 upstream SPD SFX + 3 UI lifecycle cues). */
export const SOUND_IDS = {
  ...UPSTREAM_SOUND_IDS,
  ...UI_SOUND_IDS,
} as const;

export type SoundId = (typeof SOUND_IDS)[keyof typeof SOUND_IDS];

/** Phase 1 active music tracks (Title + Sewers + Goo Boss = 8 tracks). */
export const PHASE1_MUSIC_IDS = {
  THEME_1: 'spd.music.theme_1',
  THEME_2: 'spd.music.theme_2',
  THEME_FINALE: 'spd.music.theme_finale',
  SEWERS_1: 'spd.music.sewers_1',
  SEWERS_2: 'spd.music.sewers_2',
  SEWERS_3: 'spd.music.sewers_3',
  SEWERS_TENSE: 'spd.music.sewers_tense',
  SEWERS_BOSS: 'spd.music.sewers_boss',
} as const;

/** All 31 upstream Shattered Pixel Dungeon v4.0.3 music tracks (`Assets.Music`). */
export const MUSIC_IDS = {
  ...PHASE1_MUSIC_IDS,
  PRISON_1: 'spd.music.prison_1',
  PRISON_2: 'spd.music.prison_2',
  PRISON_3: 'spd.music.prison_3',
  PRISON_TENSE: 'spd.music.prison_tense',
  PRISON_BOSS: 'spd.music.prison_boss',
  CAVES_1: 'spd.music.caves_1',
  CAVES_2: 'spd.music.caves_2',
  CAVES_3: 'spd.music.caves_3',
  CAVES_TENSE: 'spd.music.caves_tense',
  CAVES_BOSS: 'spd.music.caves_boss',
  CAVES_BOSS_FINALE: 'spd.music.caves_boss_finale',
  CITY_1: 'spd.music.city_1',
  CITY_2: 'spd.music.city_2',
  CITY_3: 'spd.music.city_3',
  CITY_TENSE: 'spd.music.city_tense',
  CITY_BOSS: 'spd.music.city_boss',
  CITY_BOSS_FINALE: 'spd.music.city_boss_finale',
  HALLS_1: 'spd.music.halls_1',
  HALLS_2: 'spd.music.halls_2',
  HALLS_3: 'spd.music.halls_3',
  HALLS_TENSE: 'spd.music.halls_tense',
  HALLS_BOSS: 'spd.music.halls_boss',
  HALLS_BOSS_FINALE: 'spd.music.halls_boss_finale',
} as const;

export type MusicId = (typeof MUSIC_IDS)[keyof typeof MUSIC_IDS];

/** 5 reduced-vision & void fog settings (`RP/fogs/`). */
export const FOG_IDS = {
  TITLE_VOID: 'spd:fog_title_void',
  SEWERS_NORMAL: 'spd:fog_sewers_normal',
  SEWERS_DARK: 'spd:fog_sewers_dark',
  TORCH: 'spd:fog_torch',
  BLIND: 'spd:fog_blind',
} as const;

export type FogId = (typeof FOG_IDS)[keyof typeof FOG_IDS];

/** Core Phase 1 GPU floating damage particle definitions. */
export const PHASE1_PARTICLE_IDS = {
  DAMAGE_DIGIT: 'spd:damage_digit',
  DAMAGE_ICON: 'spd:damage_icon',
} as const;

/** All custom particle effect identifiers (`RP/particles/`). */
export const PARTICLE_IDS = {
  ...PHASE1_PARTICLE_IDS,
  BLOOD_BURST: 'spd:blood_burst',
  GOO_WARN: 'spd:goo_warn',
  WATER_SPLASH: 'spd:water_splash',
  GRASS_LEAF: 'spd:grass_leaf',
  SECRET_GLINT: 'spd:secret_glint',
  CHASM_MIST: 'spd:chasm_mist',
} as const;

export type ParticleId = (typeof PARTICLE_IDS)[keyof typeof PARTICLE_IDS];

/** Namespace-qualified custom + vanilla Bedrock 1.26.60.5 camera preset identifiers. */
export const CAMERA_PRESET_IDS = {
  CINEMATIC: 'spd:cinematic',
  FIRST_PERSON: 'minecraft:first_person',
  THIRD_PERSON: 'minecraft:third_person',
  THIRD_PERSON_FRONT: 'minecraft:third_person_front',
  FREE: 'minecraft:free',
  FOLLOW_ORBIT: 'minecraft:follow_orbit',
  FIXED_BOOM: 'minecraft:fixed_boom',
  CONTROL_SCHEME_CAMERA: 'minecraft:control_scheme_camera',
} as const;

export type CameraPresetId = (typeof CAMERA_PRESET_IDS)[keyof typeof CAMERA_PRESET_IDS];

/** Exact 1:1 transcription of upstream `Terrain.java` (v4.0.3, IDs 0..39). */
export const TERRAIN_IDS = {
  CHASM: 0,
  EMPTY: 1,
  GRASS: 2,
  EMPTY_WELL: 3,
  WALL: 4,
  DOOR: 5,
  OPEN_DOOR: 6,
  ENTRANCE: 7,
  EXIT: 8,
  EMBERS: 9,
  LOCKED_DOOR: 10,
  PEDESTAL: 11,
  WALL_DECO: 12,
  BARRICADE: 13,
  EMPTY_SP: 14,
  HIGH_GRASS: 15,
  SECRET_DOOR: 16,
  SECRET_TRAP: 17,
  TRAP: 18,
  INACTIVE_TRAP: 19,
  EMPTY_DECO: 20,
  LOCKED_EXIT: 21,
  UNLOCKED_EXIT: 22,
  CUSTOM_DECO: 23,
  WELL: 24,
  STATUE: 25,
  STATUE_SP: 26,
  BOOKSHELF: 27,
  ALCHEMY: 28,
  WATER: 29,
  FURROWED_GRASS: 30,
  CRYSTAL_DOOR: 31,
  CUSTOM_DECO_EMPTY: 32,
  REGION_DECO: 33,
  REGION_DECO_ALT: 34,
  MINE_CRYSTAL: 35,
  MINE_BOULDER: 36,
  ENTRANCE_SP: 37,
  HERO_LKD_DR: 38,
  CUSTOM_DECO_WTR: 39,
} as const;

export type TerrainId = (typeof TERRAIN_IDS)[keyof typeof TERRAIN_IDS];

/** Exact 8 terrain bitmask flags from upstream `Terrain.java`. */
export const TERRAIN_FLAGS = {
  PASSABLE: 0x01,
  LOS_BLOCKING: 0x02,
  FLAMABLE: 0x04,
  SECRET: 0x08,
  SOLID: 0x10,
  AVOID: 0x20,
  LIQUID: 0x40,
  PIT: 0x80,
} as const;

const F = TERRAIN_FLAGS;

/** Indexed 0..39 lookup table matching upstream `Terrain.flags` 1:1. */
export const TERRAIN_FLAG_TABLE: readonly number[] = [
  /* 0  CHASM             */ F.AVOID | F.PIT,
  /* 1  EMPTY             */ F.PASSABLE,
  /* 2  GRASS             */ F.PASSABLE | F.FLAMABLE,
  /* 3  EMPTY_WELL        */ F.PASSABLE,
  /* 4  WALL              */ F.LOS_BLOCKING | F.SOLID,
  /* 5  DOOR              */ F.PASSABLE | F.LOS_BLOCKING | F.FLAMABLE | F.SOLID,
  /* 6  OPEN_DOOR         */ F.PASSABLE | F.FLAMABLE,
  /* 7  ENTRANCE          */ F.PASSABLE,
  /* 8  EXIT              */ F.PASSABLE,
  /* 9  EMBERS            */ F.PASSABLE,
  /* 10 LOCKED_DOOR       */ F.LOS_BLOCKING | F.SOLID,
  /* 11 PEDESTAL          */ F.PASSABLE,
  /* 12 WALL_DECO         */ F.LOS_BLOCKING | F.SOLID,
  /* 13 BARRICADE         */ F.FLAMABLE | F.SOLID | F.LOS_BLOCKING,
  /* 14 EMPTY_SP          */ F.PASSABLE,
  /* 15 HIGH_GRASS        */ F.PASSABLE | F.LOS_BLOCKING | F.FLAMABLE,
  /* 16 SECRET_DOOR       */ F.LOS_BLOCKING | F.SOLID | F.SECRET,
  /* 17 SECRET_TRAP       */ F.PASSABLE | F.SECRET,
  /* 18 TRAP              */ F.AVOID,
  /* 19 INACTIVE_TRAP     */ F.PASSABLE,
  /* 20 EMPTY_DECO        */ F.PASSABLE,
  /* 21 LOCKED_EXIT       */ F.SOLID,
  /* 22 UNLOCKED_EXIT     */ F.PASSABLE,
  /* 23 CUSTOM_DECO       */ F.SOLID,
  /* 24 WELL              */ F.AVOID,
  /* 25 STATUE            */ F.SOLID,
  /* 26 STATUE_SP         */ F.SOLID,
  /* 27 BOOKSHELF         */ F.FLAMABLE | F.SOLID | F.LOS_BLOCKING,
  /* 28 ALCHEMY           */ F.SOLID,
  /* 29 WATER             */ F.PASSABLE | F.LIQUID,
  /* 30 FURROWED_GRASS    */ F.PASSABLE | F.LOS_BLOCKING | F.FLAMABLE,
  /* 31 CRYSTAL_DOOR      */ F.SOLID,
  /* 32 CUSTOM_DECO_EMPTY */ F.PASSABLE,
  /* 33 REGION_DECO       */ F.SOLID,
  /* 34 REGION_DECO_ALT   */ F.SOLID,
  /* 35 MINE_CRYSTAL      */ F.SOLID,
  /* 36 MINE_BOULDER      */ F.SOLID,
  /* 37 ENTRANCE_SP       */ F.PASSABLE,
  /* 38 HERO_LKD_DR       */ F.LOS_BLOCKING | F.SOLID,
  /* 39 CUSTOM_DECO_WTR   */ F.SOLID,
];

/** Returns bitmask flags for `terrainId`, or `0` for unknown / out-of-range IDs. */
export function getTerrainFlags(terrainId: number): number {
  if (!Number.isInteger(terrainId) || terrainId < 0 || terrainId >= TERRAIN_FLAG_TABLE.length) {
    return 0;
  }
  return TERRAIN_FLAG_TABLE[terrainId] ?? 0;
}

/** Exact port of upstream `Terrain.discover(int terr)`. */
export function discoverTerrain(terrainId: number): number {
  if (terrainId === TERRAIN_IDS.SECRET_DOOR) {
    return TERRAIN_IDS.DOOR;
  }
  if (terrainId === TERRAIN_IDS.SECRET_TRAP) {
    return TERRAIN_IDS.TRAP;
  }
  return terrainId;
}

/** Exact sprite indices from upstream `FloatingText.java` (`effects/text_icons.png`, 7×8 px). */
export const FLOATING_TEXT_ICON_IDS = {
  NO_ICON: -1,
  // Combat damage icons
  PHYS_DMG: 0,
  PHYS_DMG_NO_BLOCK: 1,
  MAGIC_DMG: 2,
  PICK_DMG: 3,
  // Debuff / DoT damage icons
  HUNGER: 5,
  BURNING: 6,
  SHOCKING: 7,
  FROST: 8,
  WATER: 9,
  BLEEDING: 10,
  TOXIC: 11,
  CORROSION: 12,
  POISON: 13,
  OOZE: 14,
  DEFERRED: 15,
  CORRUPTION: 16,
  AMULET: 17,
  // Positive icons
  HEALING: 18,
  SHIELDING: 19,
  EXPERIENCE: 20,
  STRENGTH: 21,
  // Currency icons
  GOLD: 23,
  ENERGY: 24,
  // Hit reason icons
  HIT_WEP: 36,
  HIT_ARM: 37,
  HIT_BLS: 38,
  HIT_HEX: 39,
  HIT_DAZE: 40,
  HIT_ACC: 41,
  HIT_EVA: 42,
  HIT_LIQ: 43,
  HIT_DANCE: 44,
  HIT_SUPR: 45,
  HIT_PRES: 46,
  HIT_MOMEN: 47,
  // Miss reason icons
  MISS_WEP: 72,
  MISS_ARM: 73,
  MISS_BLS: 74,
  MISS_HEX: 75,
  MISS_DAZE: 76,
  MISS_ACC: 77,
  MISS_EVA: 78,
  MISS_LIQ: 79,
  MISS_DEF: 80,
  MISS_TUFT: 81,
  MISS_RUN: 82,
} as const;

export type FloatingTextIconId =
  (typeof FLOATING_TEXT_ICON_IDS)[keyof typeof FLOATING_TEXT_ICON_IDS];

/** Player 3rd-person cinematic animations preserving the user's live Minecraft skin. */
export const PLAYER_ANIMATION_IDS = {
  STAIR_WALK: 'animation.spd.player_stair_walk',
  STAIR_CLIMB: 'animation.spd.player_stair_climb',
  CHASM_FALL: 'animation.spd.player_chasm_fall',
} as const;

export type PlayerAnimationId =
  (typeof PLAYER_ANIMATION_IDS)[keyof typeof PLAYER_ANIMATION_IDS];

/** Canonical 2×2×4 spatial, lobby, ping-pong arena, timing, and FOV constants. */
export const SPATIAL_CONSTANTS = {
  TILE_SIZE_XZ: 2,
  ROOM_HEIGHT_Y: 4,
  FLOOR_BLOCK_Y: 99,
  FLOOR_WALK_Y: 100,
  PLAYER_EYE_HEIGHT: 1.62,
  PLAYER_EYE_Y: 101.62,
  CEILING_Y: 104,
  CHASM_FLOOR_Y: 85,
  CHASM_SHAFT_MIN_Y: 86,
  CHASM_SHAFT_MAX_Y: 98,
  LOBBY_ORIGIN: { x: 0, y: 100, z: 0 } as Readonly<Vec3>,
  LOBBY_PLAYER_POS: { x: 0.5, y: 100.0, z: 0.5 } as Readonly<Vec3>,
  LOBBY_PLAYER_YAW_DEG: 180,
  LOBBY_TITLE_PANEL_Z: -3.0,
  ARENA_A_ORIGIN: { x: 256, y: 100, z: 256 } as Readonly<Vec3>,
  ARENA_B_ORIGIN: { x: 512, y: 100, z: 256 } as Readonly<Vec3>,
  MAX_TICKING_AREA_CHUNKS: 64,
  DEFAULT_DEADZONE: 0.35,
  DOUBLE_CLICK_WINDOW_MS: 400,
  DOUBLE_CLICK_WINDOW_TICKS: 8,
  CHASM_GUARD_SECONDS: 0.2,
  CHASM_GUARD_TICKS: 4,
  STEP_INTERP_TICKS: 4,
  DEFAULT_FOV_DISTANCE: 8,
  DARK_FLOOR_FOV_DISTANCE: 5,
  TORCH_FOV_DISTANCE: 6,
  BLIND_FOV_DISTANCE: 2,
  TICK_RATE_HZ: 20,
} as const;
