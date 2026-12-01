import { spawnSync } from 'node:child_process';
import * as fs from 'node:fs';
import * as path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

// ============================================================================
// 1. Repository Paths & Public Contract Surface (ZERO static imports of repo)
// ============================================================================

const MODULE_DIR = path.dirname(fileURLToPath(import.meta.url));
export const REPO_ROOT = path.resolve(MODULE_DIR, '../../..');

export type MilestoneId = 'M1' | 'M2' | 'M3' | 'M4';

export const CONTRACT_PATHS = {
  // M1: packages/shared & tools & legal & packs
  sharedIndex: 'packages/shared/src/index.ts',
  sharedSpatial: 'packages/shared/src/spatial.ts',
  sharedHudProtocol: 'packages/shared/src/hud-protocol.ts',
  sharedI18n: 'packages/shared/src/i18n.ts',
  sharedIds: 'packages/shared/src/ids.ts',
  sharedContracts: 'packages/shared/src/contracts.ts',
  validatePackTool: 'tools/validate-pack.ts',
  packageAddonTool: 'tools/package-addon.ts',
  fetchAssetsTool: 'tools/asset-pipeline/fetch_spd_assets.py',
  license: 'LICENSE',
  credits: 'CREDITS.md',
  bpRoot: 'packs/behavior_pack',
  rpRoot: 'packs/resource_pack',
  distBpMcpack: 'dist/SPD_BP.mcpack',
  distRpMcpack: 'dist/SPD_RP.mcpack',
  distMcaddon: 'dist/ShatteredPixelDungeon_Bedrock.mcaddon',
  bedrockSchemasRoot: 'reference/bedrock-samples/metadata/json_schemas',

  // M2: packages/spd-core
  spdCoreIndex: 'packages/spd-core/src/index.ts',

  // M3 / M4: packages/bedrock-adapter & compiled BP script bundle
  bedrockAdapterIndex: 'packages/bedrock-adapter/src/index.ts',
  bedrockAdapterMain: 'packages/bedrock-adapter/src/main.ts',
  bpMainScript: 'packs/behavior_pack/scripts/main.js',
} as const;

export type ContractPathKey = keyof typeof CONTRACT_PATHS;

export interface ContractNotReadyOptions {
  readonly contract: string;
  readonly expectedPath: string;
  readonly milestone: MilestoneId;
  readonly missingExports?: string[];
  readonly detail?: string;
}

/**
 * Structured error thrown whenever an expected public module, artifact, tool,
 * or named contract export from M1–M4 has not yet been built.
 */
export class ContractNotReadyError extends Error {
  readonly contract: string;
  readonly expectedPath: string;
  readonly milestone: MilestoneId;
  readonly missingExports?: string[];

  constructor(opts: ContractNotReadyOptions) {
    const missingPart =
      opts.missingExports && opts.missingExports.length > 0
        ? ` (missing exports: ${opts.missingExports.join(', ')})`
        : '';
    const detailPart = opts.detail ? ` — ${opts.detail}` : '';
    super(
      `[ContractNotReadyError] ${opts.contract} (${opts.milestone}) not ready at ${opts.expectedPath}${missingPart}${detailPart}`,
    );
    this.name = 'ContractNotReadyError';
    this.contract = opts.contract;
    this.expectedPath = opts.expectedPath;
    this.milestone = opts.milestone;
    if (opts.missingExports && opts.missingExports.length > 0) {
      this.missingExports = [...opts.missingExports];
    }
  }
}

export function resolveRepoPath(relPath: string): string {
  return path.isAbsolute(relPath) ? relPath : path.resolve(REPO_ROOT, relPath);
}

/**
 * Verifies a required repository file or directory exists on disk and returns
 * its absolute path, throwing ContractNotReadyError if absent.
 */
export function requireExistingFile(
  contract: string,
  relPath: string,
  milestone: MilestoneId,
): string {
  const absPath = resolveRepoPath(relPath);
  if (!fs.existsSync(absPath)) {
    throw new ContractNotReadyError({
      contract,
      expectedPath: absPath,
      milestone,
      detail: `Expected artifact '${relPath}' does not exist yet`,
    });
  }
  return absPath;
}

/**
 * Resolves the compiled Bedrock add-on script bundle (preferred) or falls back
 * to the unbundled TypeScript adapter entrypoint.
 */
export function resolveAddonEntrypoint(): string {
  const primaryAbs = resolveRepoPath(CONTRACT_PATHS.bpMainScript);
  if (fs.existsSync(primaryAbs)) {
    return primaryAbs;
  }
  const fallbackAbs = resolveRepoPath(CONTRACT_PATHS.bedrockAdapterMain);
  if (fs.existsSync(fallbackAbs)) {
    return fallbackAbs;
  }
  throw new ContractNotReadyError({
    contract: 'bedrock-addon-entrypoint',
    expectedPath: `${primaryAbs} (or fallback ${fallbackAbs})`,
    milestone: 'M4',
    detail: 'Neither compiled packs/behavior_pack/scripts/main.js nor packages/bedrock-adapter/src/main.ts exists yet',
  });
}

async function importContractModule<T extends Record<string, unknown>>(
  contract: string,
  relPath: string,
  milestone: MilestoneId,
  requiredExports?: readonly string[],
): Promise<T> {
  const absPath = requireExistingFile(contract, relPath, milestone);
  const mod = (await import(pathToFileURL(absPath).href)) as Record<string, unknown>;
  if (requiredExports && requiredExports.length > 0) {
    const missing = requiredExports.filter((name) => !(name in mod) || mod[name] === undefined);
    if (missing.length > 0) {
      throw new ContractNotReadyError({
        contract,
        expectedPath: absPath,
        milestone,
        missingExports: missing,
      });
    }
  }
  return mod as T;
}

async function importPreferredOrBarrel<T extends Record<string, unknown>>(
  contract: string,
  specificRelPath: string,
  barrelRelPath: string,
  milestone: MilestoneId,
  requiredExports?: readonly string[],
): Promise<T> {
  const specificAbs = resolveRepoPath(specificRelPath);
  if (fs.existsSync(specificAbs)) {
    return importContractModule<T>(contract, specificRelPath, milestone, requiredExports);
  }
  const barrelAbs = resolveRepoPath(barrelRelPath);
  if (fs.existsSync(barrelAbs)) {
    return importContractModule<T>(contract, barrelRelPath, milestone, requiredExports);
  }
  throw new ContractNotReadyError({
    contract,
    expectedPath: `${specificAbs} (or ${barrelAbs})`,
    milestone,
    detail: `Neither '${specificRelPath}' nor '${barrelRelPath}' exists yet`,
  });
}

// ============================================================================
// 2. Public Contract TypeScript Interfaces (mirrors PROJECT.md § Interface Contracts)
// ============================================================================

export type HeroClassId = 'warrior' | 'mage' | 'rogue' | 'huntress' | 'duelist' | 'cleric';
export type LocaleCode = 'es' | 'en' | 'pt' | 'fr';
export type Direction8 = 'N' | 'NE' | 'E' | 'SE' | 'S' | 'SW' | 'W' | 'NW';
export type TileVisState = 0 | 1 | 2; // 0 = unseen, 1 = explored_dim, 2 = visible_fov
export type MobAnimState = 'idle' | 'run' | 'attack' | 'die' | 'sleep' | 'zap' | 'pump';

export interface GridPos {
  x: number;
  y: number;
}

export interface Vec3 {
  x: number;
  y: number;
  z: number;
}

export interface RayPlaneHit {
  hit: boolean;
  t: number;
  u: number;
  v: number;
}

export type LevelFeeling =
  | 'none'
  | 'chasm'
  | 'water'
  | 'grass'
  | 'dark'
  | 'large'
  | 'traps'
  | 'secrets';

export type HungerState = 'fed' | 'hungry' | 'starving';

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

export interface BuffSnapshot {
  id: string;
  nameKey: string;
  iconId?: string;
  turnsRemaining?: number;
  tint?: 'positive' | 'negative' | 'neutral';
}

export interface KeyCounts {
  iron: number;
  golden: number;
  crystal: number;
  worn: number;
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

export interface MobSnapshot {
  id: string;
  kind?: string;
  entityTypeId?: string;
  nameKey?: string;
  descKey?: string;
  pos: GridPos;
  hp: number;
  maxHp: number;
  shield?: number;
  state?: string;
  aiState?: string;
  anim?: MobAnimState;
  inFov?: boolean;
  hostile?: boolean;
  isBoss?: boolean;
  enraged?: boolean;
  isNpc?: boolean;
  buffs?: Array<BuffSnapshot | string>;
}

export interface WindowDescriptor {
  kind: string;
  titleKey?: string;
  bodyKey?: string;
  messageKey?: string;
  params?: Record<string, string | number>;
  messageParams?: Record<string, string | number>;
  options?: Array<{ id?: string; labelKey: string; disabled?: boolean; enabled?: boolean }>;
  guardMs?: number;
  guardSeconds?: number;
  targetMobId?: string;
  targetPos?: GridPos;
  [key: string]: unknown;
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
  floorLocked: boolean;
  buffs: BuffSnapshot[];
  quickslots: QuickslotSnapshot[];
  subtitleText?: string;
  locale?: LocaleCode;
  [key: string]: unknown;
}

/**
 * Pure test-data factory constructing a valid Lv1 Warrior baseline HudSnapshot
 * conforming to the public `packages/shared` HudSnapshot contract.
 */
export function createBaselineHudSnapshot(overrides: Partial<HudSnapshot> = {}): HudSnapshot {
  return {
    heroClass: 'warrior',
    hp: 20,
    maxHp: 20,
    shield: 0,
    exp: 0,
    maxExp: 10,
    level: 1,
    strength: 10,
    depth: 1,
    gold: 0,
    dangerCount: 0,
    keys: { iron: 0, golden: 0, crystal: 0, worn: 0 },
    feeling: 'none',
    hungerState: 'fed',
    hasTorch: false,
    isBlind: false,
    bossVisible: false,
    bossEnraged: false,
    floorLocked: false,
    buffs: [],
    quickslots: Array.from({ length: 6 }, (_, slotIndex) => ({
      slotIndex,
      itemId: null,
      spriteId: null,
      kind: 'empty' as const,
      selected: false,
    })),
    ...overrides,
  };
}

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
      feeling: string;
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
  | { type: 'item_heap_updated'; pos: GridPos; topItemSpriteId: string | null; count: number; heapType: string }
  | {
      type: 'floating_text';
      pos: GridPos;
      text: string;
      color: 'default' | 'positive' | 'negative' | 'warning' | 'neutral';
      iconId?: string;
    }
  | { type: 'sound'; soundId: string; pos?: GridPos; pitch?: number; volume?: number }
  | { type: 'music'; trackId: string; fadeSeconds?: number }
  | { type: 'open_window'; window: WindowDescriptor }
  | {
      type: 'log';
      messageKey: string;
      params?: Record<string, string | number>;
      color: 'default' | 'positive' | 'negative' | 'warning' | 'highlight';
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

export interface SpatialContractModule extends Record<string, unknown> {
  tileToWorldCenter(arenaOrigin: Vec3, tx: number, ty: number): Vec3;
  quantizeInputToDirection8(
    moveVec: { x: number; y: number },
    cameraYawDeg: number,
    deadzone?: number,
  ): Direction8 | null;
  intersectRayPlane(
    rayOrigin: Vec3,
    rayDir: Vec3,
    planeCenter: Vec3,
    planeNormal: Vec3,
    planeRight: Vec3,
    planeUp: Vec3,
    width: number,
    height: number,
  ): RayPlaneHit;
  tileToWorldBounds?: (arenaOrigin: Vec3, tx: number, ty: number) => { min: Vec3; max: Vec3 };
  worldToTile?: (arenaOrigin: Vec3, pos: Vec3) => GridPos;
  direction8ToYawDeg?: (dir: Direction8) => number;
  createPanelBasis?: (playerForwardHoriz: Vec3) => { normal: Vec3; right: Vec3; up: Vec3 };
}

export interface HudProtocolContractModule extends Record<string, unknown> {
  encodeHudTitle(hud: HudSnapshot): string;
  decodeHudTitle?: (encoded: string) => Record<string, unknown> | null;
  encodeHudSubtitle?: (input: string | Record<string, unknown>, maxLength?: number) => string;
  HUD_TITLE_PREFIX?: string;
  HUD_TITLE_LENGTH?: number;
  HUD_TITLE_FIELD_OFFSETS?: Readonly<Record<string, { offset: number; length: number; end: number }>>;
  HUD_FLAG_BITS?: Readonly<Record<string, number>>;
}

export type I18nParams = ReadonlyArray<string | number> | Readonly<Record<string, string | number>>;

export interface I18nInstanceLike {
  getLocale(): LocaleCode;
  setLocale(locale: LocaleCode): LocaleCode;
  hasKey(key: string, locale?: LocaleCode): boolean;
  t(key: string, paramsOrArgs?: I18nParams, locale?: LocaleCode): string;
  capitalize?(str: string, locale?: LocaleCode): string;
  titleCase?(str: string, locale?: LocaleCode): string;
}

export interface I18nContractModule extends Record<string, unknown> {
  DEFAULT_LOCALE?: LocaleCode;
  AVAILABLE_LOCALES?: readonly LocaleCode[];
  isLocaleCode?: (value: string) => value is LocaleCode;
  getAvailableLocales?: () => readonly LocaleCode[];
  getLocaleDisplayName?: (locale: LocaleCode) => string;
  getLocale(): LocaleCode;
  setLocale(locale: LocaleCode): LocaleCode;
  hasTranslationKey?: (key: string, locale?: LocaleCode) => boolean;
  t(key: string, paramsOrArgs?: I18nParams, locale?: LocaleCode): string;
  createI18n(initialLocale?: LocaleCode): I18nInstanceLike;
}

export interface IdsContractModule extends Record<string, unknown> {
  BLOCK_IDS: Readonly<Record<string, string>>;
  ENTITY_IDS: Readonly<Record<string, string>>;
  SOUND_IDS: Readonly<Record<string, string>>;
  FOG_IDS: Readonly<Record<string, string>>;
  CAMERA_PRESET_IDS: Readonly<Record<string, string>>;
  MUSIC_IDS?: Readonly<Record<string, string>>;
  PHASE1_MUSIC_IDS?: Readonly<Record<string, string>>;
  UPSTREAM_SOUND_IDS?: Readonly<Record<string, string>>;
  UI_SOUND_IDS?: Readonly<Record<string, string>>;
  PARTICLE_IDS?: Readonly<Record<string, string>>;
  ENTITY_PROPERTY_IDS?: Readonly<Record<string, string>>;
  BLOCK_STATE_IDS?: Readonly<Record<string, string>>;
  TERRAIN_IDS?: Readonly<Record<string, number>>;
  TERRAIN_FLAGS?: Readonly<Record<string, number>>;
  TERRAIN_FLAG_TABLE?: readonly number[];
  getTerrainFlags?: (terrainId: number) => number;
  discoverTerrain?: (terrainId: number) => number;
  SPATIAL_CONSTANTS?: Readonly<Record<string, unknown>>;
}

export interface CommandDispatchResult {
  ok: boolean;
  reasonKey?: string;
  reasonParams?: Record<string, string | number>;
  events: DomainEvent[];
  turnAdvanced?: boolean;
}

export interface SpdGameSessionLike {
  dispatch(cmd: PlayerCommand): CommandDispatchResult;
  getState?: () => unknown;
  getSnapshot?: () => unknown;
  getHudSnapshot?: () => HudSnapshot;
  serialize?: () => string;
  [key: string]: unknown;
}

// ============================================================================
// 3. Dynamic Contract Loaders & CLI Tool Runner
// ============================================================================

export async function loadSharedContracts(
  requiredExports?: readonly string[],
): Promise<Record<string, unknown>> {
  return importContractModule('packages/shared', CONTRACT_PATHS.sharedIndex, 'M1', requiredExports);
}

export async function loadSpatialContract(): Promise<SpatialContractModule> {
  return importPreferredOrBarrel<SpatialContractModule>(
    'packages/shared/spatial',
    CONTRACT_PATHS.sharedSpatial,
    CONTRACT_PATHS.sharedIndex,
    'M1',
    ['tileToWorldCenter', 'quantizeInputToDirection8', 'intersectRayPlane'],
  );
}

export async function loadHudProtocolContract(): Promise<HudProtocolContractModule> {
  return importPreferredOrBarrel<HudProtocolContractModule>(
    'packages/shared/hud-protocol',
    CONTRACT_PATHS.sharedHudProtocol,
    CONTRACT_PATHS.sharedIndex,
    'M1',
    ['encodeHudTitle'],
  );
}

export async function loadI18nContract(
  requiredExports: readonly string[] = ['t', 'setLocale', 'getLocale', 'createI18n'],
): Promise<I18nContractModule> {
  return importPreferredOrBarrel<I18nContractModule>(
    'packages/shared/i18n',
    CONTRACT_PATHS.sharedI18n,
    CONTRACT_PATHS.sharedIndex,
    'M1',
    requiredExports,
  );
}

export async function loadIdsContract(
  requiredExports: readonly string[] = [
    'BLOCK_IDS',
    'ENTITY_IDS',
    'SOUND_IDS',
    'FOG_IDS',
    'CAMERA_PRESET_IDS',
  ],
): Promise<IdsContractModule> {
  return importPreferredOrBarrel<IdsContractModule>(
    'packages/shared/ids',
    CONTRACT_PATHS.sharedIds,
    CONTRACT_PATHS.sharedIndex,
    'M1',
    requiredExports,
  );
}

export async function loadSpdCoreContracts(
  requiredExports: readonly string[] = ['SpdGameSession'],
): Promise<Record<string, unknown>> {
  return importContractModule('packages/spd-core', CONTRACT_PATHS.spdCoreIndex, 'M2', requiredExports);
}

export async function loadBedrockAdapterContracts(
  requiredExports?: readonly string[],
): Promise<Record<string, unknown>> {
  return importContractModule(
    'packages/bedrock-adapter',
    CONTRACT_PATHS.bedrockAdapterIndex,
    'M3',
    requiredExports,
  );
}

export interface ToolRunResult {
  readonly exitCode: number;
  readonly stdout: string;
  readonly stderr: string;
}

/**
 * Executes a repository CLI tool script (.ts via `bun run`, or .py via `python3`)
 * after asserting the file exists on disk.
 */
export function runToolScript(
  contract: string,
  relPath: string,
  args: readonly string[] = [],
  milestone: MilestoneId = 'M1',
): ToolRunResult {
  const absPath = requireExistingFile(contract, relPath, milestone);
  const pyBin = process.platform === 'win32' ? 'python' : 'python3';
  const isBun = typeof (globalThis as { Bun?: unknown }).Bun !== 'undefined';
  const [bin, cmdArgs] = absPath.endsWith('.py')
    ? [pyBin, [absPath, ...args]]
    : isBun
      ? [process.execPath, ['run', absPath, ...args]]
      : [process.execPath, [absPath, ...args]];

  const proc = spawnSync(bin, cmdArgs, {
    cwd: REPO_ROOT,
    encoding: 'utf8',
    stdio: ['ignore', 'pipe', 'pipe'],
  });

  return {
    exitCode: proc.status ?? 1,
    stdout: proc.stdout ?? '',
    stderr: proc.stderr ?? '',
  };
}

// ============================================================================
// 4. Authoritative SPD v4.0.3 & Bedrock 1.26.60.5 Spec Oracles
// ============================================================================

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

export interface TerrainOracle {
  readonly id: number;
  readonly name: string;
  readonly mask: number;
  readonly discoverTo: number;
}

const F = TERRAIN_FLAGS;

export const TERRAIN_ORACLES: readonly TerrainOracle[] = [
  { id: 0, name: 'CHASM', mask: F.AVOID | F.PIT, discoverTo: 0 },
  { id: 1, name: 'EMPTY', mask: F.PASSABLE, discoverTo: 1 },
  { id: 2, name: 'GRASS', mask: F.PASSABLE | F.FLAMABLE, discoverTo: 2 },
  { id: 3, name: 'EMPTY_WELL', mask: F.PASSABLE, discoverTo: 3 },
  { id: 4, name: 'WALL', mask: F.LOS_BLOCKING | F.SOLID, discoverTo: 4 },
  { id: 5, name: 'DOOR', mask: F.PASSABLE | F.LOS_BLOCKING | F.FLAMABLE | F.SOLID, discoverTo: 5 },
  { id: 6, name: 'OPEN_DOOR', mask: F.PASSABLE | F.FLAMABLE, discoverTo: 6 },
  { id: 7, name: 'ENTRANCE', mask: F.PASSABLE, discoverTo: 7 },
  { id: 8, name: 'EXIT', mask: F.PASSABLE, discoverTo: 8 },
  { id: 9, name: 'EMBERS', mask: F.PASSABLE, discoverTo: 9 },
  { id: 10, name: 'LOCKED_DOOR', mask: F.LOS_BLOCKING | F.SOLID, discoverTo: 10 },
  { id: 11, name: 'PEDESTAL', mask: F.PASSABLE, discoverTo: 11 },
  { id: 12, name: 'WALL_DECO', mask: F.LOS_BLOCKING | F.SOLID, discoverTo: 12 },
  { id: 13, name: 'BARRICADE', mask: F.FLAMABLE | F.SOLID | F.LOS_BLOCKING, discoverTo: 13 },
  { id: 14, name: 'EMPTY_SP', mask: F.PASSABLE, discoverTo: 14 },
  { id: 15, name: 'HIGH_GRASS', mask: F.PASSABLE | F.LOS_BLOCKING | F.FLAMABLE, discoverTo: 15 },
  { id: 16, name: 'SECRET_DOOR', mask: F.LOS_BLOCKING | F.SOLID | F.SECRET, discoverTo: 5 },
  { id: 17, name: 'SECRET_TRAP', mask: F.PASSABLE | F.SECRET, discoverTo: 18 },
  { id: 18, name: 'TRAP', mask: F.AVOID, discoverTo: 18 },
  { id: 19, name: 'INACTIVE_TRAP', mask: F.PASSABLE, discoverTo: 19 },
  { id: 20, name: 'EMPTY_DECO', mask: F.PASSABLE, discoverTo: 20 },
  { id: 21, name: 'LOCKED_EXIT', mask: F.SOLID, discoverTo: 21 },
  { id: 22, name: 'UNLOCKED_EXIT', mask: F.PASSABLE, discoverTo: 22 },
  { id: 23, name: 'CUSTOM_DECO', mask: F.SOLID, discoverTo: 23 },
  { id: 24, name: 'WELL', mask: F.AVOID, discoverTo: 24 },
  { id: 25, name: 'STATUE', mask: F.SOLID, discoverTo: 25 },
  { id: 26, name: 'STATUE_SP', mask: F.SOLID, discoverTo: 26 },
  { id: 27, name: 'BOOKSHELF', mask: F.FLAMABLE | F.SOLID | F.LOS_BLOCKING, discoverTo: 27 },
  { id: 28, name: 'ALCHEMY', mask: F.SOLID, discoverTo: 28 },
  { id: 29, name: 'WATER', mask: F.PASSABLE | F.LIQUID, discoverTo: 29 },
  { id: 30, name: 'FURROWED_GRASS', mask: F.PASSABLE | F.LOS_BLOCKING | F.FLAMABLE, discoverTo: 30 },
  { id: 31, name: 'CRYSTAL_DOOR', mask: F.SOLID, discoverTo: 31 },
  { id: 32, name: 'CUSTOM_DECO_EMPTY', mask: F.PASSABLE, discoverTo: 32 },
  { id: 33, name: 'REGION_DECO', mask: F.SOLID, discoverTo: 33 },
  { id: 34, name: 'REGION_DECO_ALT', mask: F.SOLID, discoverTo: 34 },
  { id: 35, name: 'MINE_CRYSTAL', mask: F.SOLID, discoverTo: 35 },
  { id: 36, name: 'MINE_BOULDER', mask: F.SOLID, discoverTo: 36 },
  { id: 37, name: 'ENTRANCE_SP', mask: F.PASSABLE, discoverTo: 37 },
  { id: 38, name: 'HERO_LKD_DR', mask: F.LOS_BLOCKING | F.SOLID, discoverTo: 38 },
  { id: 39, name: 'CUSTOM_DECO_WTR', mask: F.SOLID, discoverTo: 39 },
] as const;

export const TERRAIN_BY_NAME: Readonly<Record<string, TerrainOracle>> = Object.freeze(
  Object.fromEntries(TERRAIN_ORACLES.map((t) => [t.name, t])),
);

/** Returns authoritative SPD v4.0.3 Terrain.flags[id] bitmask (0 for unknown IDs). */
export function expectedTerrainMask(terrainId: number): number {
  if (!Number.isInteger(terrainId) || terrainId < 0 || terrainId >= TERRAIN_ORACLES.length) {
    return 0;
  }
  return TERRAIN_ORACLES[terrainId]!.mask;
}

/** Returns authoritative SPD v4.0.3 Terrain.discover(terr) target ID (16->5, 17->18, else identity). */
export function expectedDiscoverTerrain(terrainId: number): number {
  if (terrainId === 16) return 5;
  if (terrainId === 17) return 18;
  return terrainId;
}

export const HERO_BASE_STATS = {
  lvl: 1,
  hp: 20,
  ht: 20,
  str: 10,
  attackSkill: 10,
  defenseSkill: 5,
  maxLevel: 30,
  hpPerLevel: 5,
  atkPerLevel: 1,
  defPerLevel: 1,
  backpackSlots: 20,
  quickslotCount: 6,
  universalStarterItems: ['ClothArmor', 'Food', 'VelvetPouch', 'Waterskin', 'ScrollOfIdentify'] as const,
} as const;

export interface HeroClassOracle {
  readonly id: HeroClassId;
  readonly weapon: string;
  readonly uniqueGear: readonly string[];
  readonly starterSecondaryItem?: string;
  readonly starterSecondaryQtySpd?: number;
  readonly starterSecondaryQtyAllowed?: readonly number[];
  readonly preIdentified: readonly string[];
  readonly defaultQuickslots: readonly string[];
  readonly attackDelayMultiplier: number;
  readonly specialMechanics: readonly string[];
  readonly tier1Spells?: readonly string[];
}

export const HERO_CLASS_ORACLES: Readonly<Record<HeroClassId, HeroClassOracle>> = {
  warrior: {
    id: 'warrior',
    weapon: 'WornShortsword',
    uniqueGear: ['BrokenSeal'],
    starterSecondaryItem: 'ThrowingStone',
    starterSecondaryQtySpd: 3,
    starterSecondaryQtyAllowed: [3],
    preIdentified: ['PotionOfHealing', 'ScrollOfRage', 'ScrollOfIdentify'],
    defaultQuickslots: ['ThrowingStone'],
    attackDelayMultiplier: 1.0,
    specialMechanics: ['broken_seal_regen_shield'],
  },
  mage: {
    id: 'mage',
    weapon: 'MagesStaff',
    uniqueGear: ['MagesStaff', 'WandOfMagicMissile'],
    preIdentified: ['ScrollOfUpgrade', 'PotionOfLiquidFlame', 'ScrollOfIdentify'],
    defaultQuickslots: ['MagesStaff'],
    attackDelayMultiplier: 1.0,
    specialMechanics: ['staff_imbued_magic_missile', 'staff_zap'],
  },
  rogue: {
    id: 'rogue',
    weapon: 'Dagger',
    uniqueGear: ['CloakOfShadows'],
    starterSecondaryItem: 'ThrowingKnife',
    starterSecondaryQtySpd: 3,
    starterSecondaryQtyAllowed: [3],
    preIdentified: ['ScrollOfMagicMapping', 'PotionOfInvisibility', 'ScrollOfIdentify'],
    defaultQuickslots: ['CloakOfShadows', 'ThrowingKnife'],
    attackDelayMultiplier: 1.0,
    specialMechanics: ['cloak_invisibility', 'dagger_surprise_bonus'],
  },
  huntress: {
    id: 'huntress',
    weapon: 'Gloves',
    uniqueGear: ['SpiritBow'],
    preIdentified: ['PotionOfMindVision', 'ScrollOfLullaby', 'ScrollOfIdentify'],
    defaultQuickslots: ['SpiritBow'],
    attackDelayMultiplier: 0.5,
    specialMechanics: ['infinite_spirit_bow', 'furrowed_grass_trample'],
  },
  duelist: {
    id: 'duelist',
    weapon: 'Rapier',
    uniqueGear: ['Rapier'],
    starterSecondaryItem: 'ThrowingSpike',
    // Upstream HeroClass.java:239 overrides quantity(2); PROJECT.md:155 lists 3x.
    starterSecondaryQtySpd: 2,
    starterSecondaryQtyAllowed: [2, 3],
    preIdentified: ['PotionOfStrength', 'ScrollOfMirrorImage', 'ScrollOfIdentify'],
    defaultQuickslots: ['Rapier', 'ThrowingSpike'],
    attackDelayMultiplier: 1.0,
    specialMechanics: ['rapier_lunge_ability', 'weapon_ability_charges'],
  },
  cleric: {
    id: 'cleric',
    weapon: 'Cudgel',
    uniqueGear: ['HolyTome'],
    preIdentified: ['PotionOfPurity', 'ScrollOfRemoveCurse', 'ScrollOfIdentify'],
    defaultQuickslots: ['HolyTome'],
    attackDelayMultiplier: 1.0,
    specialMechanics: ['holy_tome_charges', 'tier1_cleric_spells'],
    tier1Spells: ['GuidingLight', 'HolyWeapon', 'HolyWard'],
  },
} as const;

export const ALL_HERO_CLASS_IDS: readonly HeroClassId[] = [
  'warrior',
  'mage',
  'rogue',
  'huntress',
  'duelist',
  'cleric',
] as const;

export interface SewersMobOracle {
  readonly id: string;
  readonly displayName: string;
  readonly role: 'enemy' | 'rare' | 'quest_miniboss' | 'boss' | 'npc';
  readonly floors: readonly number[];
  readonly hp: number;
  readonly defenseSkill: number;
  readonly attackSkill: number;
  readonly damageRange: readonly [number, number];
  readonly drRange: readonly [number, number];
  readonly speed: number;
  readonly exp: number;
  readonly maxLvl: number | null;
  readonly initialState: string;
  readonly survey2Summary?: {
    readonly attackSkill?: number;
    readonly damageRange?: readonly [number, number];
    readonly drRange?: readonly [number, number];
  };
  readonly specialMechanics: readonly string[];
}

export const SEWERS_MOB_ORACLES: Readonly<Record<string, SewersMobOracle>> = {
  Rat: {
    id: 'Rat',
    displayName: 'Marsupial Rat',
    role: 'enemy',
    floors: [1, 2, 3],
    hp: 8,
    defenseSkill: 2,
    attackSkill: 8,
    damageRange: [1, 4],
    drRange: [0, 1],
    speed: 1.0,
    exp: 1,
    maxLvl: 5,
    initialState: 'SLEEPING',
    specialMechanics: ['intro_mob'],
  },
  Albino: {
    id: 'Albino',
    displayName: 'Albino Rat',
    role: 'rare',
    floors: [1, 2, 3],
    hp: 12,
    defenseSkill: 2,
    attackSkill: 8,
    damageRange: [1, 4],
    drRange: [0, 1],
    speed: 1.0,
    exp: 2,
    maxLvl: 5,
    initialState: 'SLEEPING',
    specialMechanics: ['bleeding_50pct', 'guaranteed_mystery_meat'],
  },
  Snake: {
    id: 'Snake',
    displayName: 'Sewer Snake',
    role: 'enemy',
    floors: [1, 2, 3],
    hp: 4,
    defenseSkill: 25,
    attackSkill: 10,
    damageRange: [1, 4],
    drRange: [0, 0],
    speed: 1.0,
    exp: 2,
    maxLvl: 7,
    initialState: 'SLEEPING',
    specialMechanics: ['high_evasion_25', 'surprise_attack_tutorial', 'seed_drop_25pct'],
  },
  Gnoll: {
    id: 'Gnoll',
    displayName: 'Gnoll Scout',
    role: 'enemy',
    floors: [2, 3, 4],
    hp: 12,
    defenseSkill: 4,
    attackSkill: 10,
    damageRange: [1, 6],
    drRange: [0, 2],
    speed: 1.0,
    exp: 2,
    maxLvl: 8,
    initialState: 'SLEEPING',
    specialMechanics: ['gold_drop_50pct'],
  },
  GnollExile: {
    id: 'GnollExile',
    displayName: 'Gnoll Exile',
    role: 'rare',
    floors: [2, 3, 4],
    hp: 24,
    defenseSkill: 6,
    attackSkill: 15,
    damageRange: [1, 10],
    drRange: [0, 3],
    speed: 1.0,
    exp: 2,
    maxLvl: 8,
    initialState: 'PASSIVE',
    survey2Summary: { attackSkill: 10, damageRange: [1, 6], drRange: [0, 2] },
    specialMechanics: ['starts_passive', 'reach_2', 'bonus_loot'],
  },
  Crab: {
    id: 'Crab',
    displayName: 'Sewer Crab',
    role: 'enemy',
    floors: [3, 4],
    hp: 15,
    defenseSkill: 5,
    attackSkill: 12,
    damageRange: [1, 7],
    drRange: [0, 4],
    speed: 2.0,
    exp: 4,
    maxLvl: 9,
    initialState: 'SLEEPING',
    specialMechanics: ['double_speed_2x', 'mystery_meat_drop'],
  },
  HermitCrab: {
    id: 'HermitCrab',
    displayName: 'Hermit Crab',
    role: 'rare',
    floors: [3, 4],
    hp: 25,
    defenseSkill: 5,
    attackSkill: 12,
    damageRange: [1, 7],
    drRange: [2, 6],
    speed: 1.0,
    exp: 4,
    maxLvl: 9,
    initialState: 'SLEEPING',
    survey2Summary: { drRange: [2, 6] },
    specialMechanics: ['high_armor_dr', 'guaranteed_armor_drop'],
  },
  Swarm: {
    id: 'Swarm',
    displayName: 'Swarm of Flies',
    role: 'enemy',
    floors: [3, 4],
    hp: 50,
    defenseSkill: 5,
    attackSkill: 10,
    damageRange: [1, 4],
    drRange: [0, 0],
    speed: 1.0,
    exp: 3,
    maxLvl: 9,
    initialState: 'SLEEPING',
    specialMechanics: ['flying', 'split_on_physical_hit_hp_ge_2', 'children_exp_0', 'potion_of_healing_drop'],
  },
  Slime: {
    id: 'Slime',
    displayName: 'Slime',
    role: 'enemy',
    floors: [4],
    hp: 20,
    defenseSkill: 5,
    attackSkill: 12,
    damageRange: [2, 5],
    drRange: [0, 0],
    speed: 1.0,
    exp: 4,
    maxLvl: 9,
    initialState: 'SLEEPING',
    specialMechanics: ['damage_compression_ge_5', 'weapon_drop'],
  },
  CausticSlime: {
    id: 'CausticSlime',
    displayName: 'Caustic Slime',
    role: 'rare',
    floors: [4],
    hp: 20,
    defenseSkill: 5,
    attackSkill: 12,
    damageRange: [2, 5],
    drRange: [0, 0],
    speed: 1.0,
    exp: 4,
    maxLvl: 9,
    initialState: 'SLEEPING',
    specialMechanics: ['damage_compression_ge_5', 'inflicts_ooze', 'goo_blob_drop'],
  },
  FetidRat: {
    id: 'FetidRat',
    displayName: 'Fetid Rat',
    role: 'quest_miniboss',
    floors: [2],
    hp: 20,
    defenseSkill: 5,
    attackSkill: 12,
    damageRange: [1, 4],
    drRange: [0, 3],
    speed: 1.0,
    exp: 4,
    maxLvl: null,
    initialState: 'WANDERING',
    survey2Summary: { drRange: [0, 2] },
    specialMechanics: ['ooze_33pct', 'emits_stench_gas_vol_20', 'immune_stench_gas'],
  },
  GnollTrickster: {
    id: 'GnollTrickster',
    displayName: 'Gnoll Trickster',
    role: 'quest_miniboss',
    floors: [3],
    hp: 20,
    defenseSkill: 5,
    attackSkill: 16,
    damageRange: [1, 6],
    drRange: [0, 2],
    speed: 1.0,
    exp: 5,
    maxLvl: null,
    initialState: 'WANDERING',
    specialMechanics: ['ranged_ballistica', 'kites_hero', 'inflicts_poison_or_burning'],
  },
  GreatCrab: {
    id: 'GreatCrab',
    displayName: 'Great Crab',
    role: 'quest_miniboss',
    floors: [4],
    hp: 25,
    defenseSkill: 0,
    attackSkill: 12,
    damageRange: [1, 7],
    drRange: [0, 4],
    speed: 1.0,
    exp: 6,
    maxLvl: null,
    initialState: 'WANDERING',
    specialMechanics: ['frontal_parry_infinite_evasion', 'bypassed_by_surprise_or_invisible', 'negates_frontal_wand_and_cleric_spells'],
  },
  Goo: {
    id: 'Goo',
    displayName: 'Goo',
    role: 'boss',
    floors: [5],
    hp: 100,
    defenseSkill: 8,
    attackSkill: 10,
    damageRange: [1, 8],
    drRange: [0, 2],
    speed: 1.0,
    exp: 10,
    maxLvl: null,
    initialState: 'SLEEPING',
    specialMechanics: [
      'locks_floor_pauses_hunger',
      'water_heal_1hp_per_turn',
      'ooze_33pct',
      'enraged_at_50pct_hp',
      'pump_up_2turn_aoe_radius_2',
      'aborts_pump_up_if_not_hunting',
      'drops_worn_key_and_goo_blob',
    ],
  },
  Ghost: {
    id: 'Ghost',
    displayName: 'Sad Ghost',
    role: 'npc',
    floors: [2, 3, 4],
    hp: 1,
    defenseSkill: 0,
    attackSkill: 0,
    damageRange: [0, 0],
    drRange: [0, 0],
    speed: 1.0,
    exp: 0,
    maxLvl: null,
    initialState: 'PASSIVE',
    specialMechanics: ['quest_giver_weapon_or_armor_reward'],
  },
  RatKing: {
    id: 'RatKing',
    displayName: 'Rat King',
    role: 'npc',
    floors: [5],
    hp: 1,
    defenseSkill: 0,
    attackSkill: 0,
    damageRange: [0, 0],
    drRange: [0, 0],
    speed: 1.0,
    exp: 0,
    maxLvl: null,
    initialState: 'SLEEPING',
    specialMechanics: ['depth_5_secret_room_npc', 'surrounded_by_gold_chests'],
  },
} as const;

export const SEWERS_HOSTILE_MOB_IDS = [
  'Rat',
  'Albino',
  'Snake',
  'Gnoll',
  'GnollExile',
  'Crab',
  'HermitCrab',
  'Swarm',
  'Slime',
  'CausticSlime',
  'FetidRat',
  'GnollTrickster',
  'GreatCrab',
  'Goo',
] as const;

/** Exact SPD v4.0.3 Slime.java:58-66 damage compression oracle (scaleFactor = 1.0). */
export const SLIME_COMPRESSION_TABLE: readonly (readonly [number, number])[] = [
  [0, 0],
  [1, 1],
  [4, 4],
  [5, 5],
  [6, 5],
  [7, 6],
  [10, 7],
  [14, 8],
  [19, 9],
  [25, 10],
] as const;

export function slimeCompressedDamage(incomingDmg: number): number {
  if (incomingDmg <= 0) return 0;
  if (incomingDmg < 5) return Math.floor(incomingDmg);
  return Math.floor(4 + (Math.sqrt(8 * (incomingDmg - 4) + 1) - 1) / 2);
}

export interface FreesoundAttributionOracle {
  readonly sample: string;
  readonly author: string;
  readonly license: 'CC-BY';
}

export const FREESOUND_CC_BY_ATTRIBUTIONS: readonly FreesoundAttributionOracle[] = [
  { sample: 'SFX ATTACK SWORD 001.wav', author: 'JoelAudio', license: 'CC-BY' },
  { sample: 'Pack: Slingshots and Longbows', author: 'saturdaysoundguy', license: 'CC-BY' },
  { sample: 'Cracking/Crunching, A.wav', author: 'InspectorJ', license: 'CC-BY' },
  { sample: 'Extracting a sword.mp3', author: 'Taira Komori', license: 'CC-BY' },
  { sample: 'Pack: Uni Sound Library', author: 'timmy h123', license: 'CC-BY' },
] as const;

export const UPSTREAM_GPL_CREDITS = {
  repo: '00-Evan/shattered-pixel-dungeon',
  version: 'v4.0.3',
  commit: '0fbf411d7e785c4cd99e2459d5361e2c534d65f6',
  licenseName: 'GNU General Public License',
  licenseVersion: 'Version 3',
  spdCreators: [
    'Evan Debenham',
    'Aleksandar Komitov',
    'Lumine Haaristo',
    'PumpkinVolt',
    'Celesti',
    'Alastair Braun',
  ],
  pixelDungeonCreators: ['Watabou', 'Cube Code'],
  libraries: ['libGDX'],
} as const;

export const HUNGER_CONSTANTS = {
  perTurn: 1.0,
  hungryThreshold: 300,
  starvingThreshold: 450,
  starvingDamageDivisor: 1000,
  pausedWhenLevelLocked: true,
} as const;

export const WATERSKIN_CONSTANTS = {
  maxVolume: 20,
  healPercentPerDrop: 0.05,
} as const;

export const ACTOR_PRIORITIES = {
  TICK: 1.0,
  FLOAT_SNAP_EPSILON: 0.001,
  VFX_PRIO: 100,
  HERO_PRIO: 0,
  BLOB_PRIO: -10,
  MOB_PRIO: -20,
  BUFF_PRIO: -30,
  DEFAULT_PRIO: -100,
} as const;

export const FOV_CONSTANTS = {
  defaultViewDistance: 8,
  darkFloorViewDistance: 5,
  torchViewDistance: 6,
  torchDurationTurns: 250,
  blindViewDistance: 2,
  chasmConfirmGuardMs: 200,
} as const;

export const PROGRESSION_DROPS_SEWERS = {
  potionsOfStrength: 2,
  scrollsOfUpgrade: 3,
  arcaneStylus: 1,
  depth1MobLimitPreAmulet: 0,
} as const;

export const RANDOM_ID_POOLS = {
  potionColors: 12,
  scrollRunes: 12,
  ringGems: 12,
} as const;

export function expectedMaxExp(lvl: number): number {
  return 5 + 5 * lvl;
}

export function expectedHeroMaxHp(lvl: number, boost = 0): number {
  return 20 + 5 * (lvl - 1) + boost;
}

export function expectedWaterskinDrops(hp: number, ht: number, volume: number): number {
  if (volume <= 0 || hp >= ht || ht <= 0) return 0;
  const needed = Math.ceil((1 - hp / ht) / WATERSKIN_CONSTANTS.healPercentPerDrop - 0.01);
  return Math.max(1, Math.min(volume, needed));
}

export interface Direction8VectorOracle {
  readonly dir: Direction8;
  readonly dx: -1 | 0 | 1;
  readonly dy: -1 | 0 | 1;
  readonly ux: number;
  readonly uy: number;
  readonly wx: number;
  readonly wz: number;
  readonly azimuthDeg: number;
  readonly bedrockYawDeg: number;
}

const SQRT1_2 = Math.SQRT1_2;

export const DIRECTION8_VECTORS: Readonly<Record<Direction8, Direction8VectorOracle>> = {
  N: { dir: 'N', dx: 0, dy: -1, ux: 0, uy: -1, wx: 0, wz: -1, azimuthDeg: 0, bedrockYawDeg: 180 },
  NE: { dir: 'NE', dx: 1, dy: -1, ux: SQRT1_2, uy: -SQRT1_2, wx: SQRT1_2, wz: -SQRT1_2, azimuthDeg: 45, bedrockYawDeg: -135 },
  E: { dir: 'E', dx: 1, dy: 0, ux: 1, uy: 0, wx: 1, wz: 0, azimuthDeg: 90, bedrockYawDeg: -90 },
  SE: { dir: 'SE', dx: 1, dy: 1, ux: SQRT1_2, uy: SQRT1_2, wx: SQRT1_2, wz: SQRT1_2, azimuthDeg: 135, bedrockYawDeg: -45 },
  S: { dir: 'S', dx: 0, dy: 1, ux: 0, uy: 1, wx: 0, wz: 1, azimuthDeg: 180, bedrockYawDeg: 0 },
  SW: { dir: 'SW', dx: -1, dy: 1, ux: -SQRT1_2, uy: SQRT1_2, wx: -SQRT1_2, wz: SQRT1_2, azimuthDeg: 225, bedrockYawDeg: 45 },
  W: { dir: 'W', dx: -1, dy: 0, ux: -1, uy: 0, wx: -1, wz: 0, azimuthDeg: 270, bedrockYawDeg: 90 },
  NW: { dir: 'NW', dx: -1, dy: -1, ux: -SQRT1_2, uy: -SQRT1_2, wx: -SQRT1_2, wz: -SQRT1_2, azimuthDeg: 315, bedrockYawDeg: 135 },
} as const;

export const WORLD_REGION_ORACLES = {
  tileScaleXZ: 2,
  headroomY: 4,
  walkY: 100,
  floorY: 99,
  ceilingY: 104,
  chasmShaftMinY: 86,
  chasmShaftMaxY: 98,
  voidCapY: 85,
  lobbyOrigin: { x: 0, y: 100, z: 0 } as Vec3,
  lobbyPlayerPos: { x: 0.5, y: 100.0, z: 0.5 } as Vec3,
  lobbyPlayerYawDeg: 180,
  lobbyTitlePlaneZ: -3.0,
  arenaAOrigin: { x: 256, y: 100, z: 256 } as Vec3,
  arenaBOrigin: { x: 512, y: 100, z: 256 } as Vec3,
  arenaSeparationBlocks: 256,
  maxArenaChunks: 64,
  bedrockTickingAreaMaxChunks: 100,
  maxLargeFloorSide: 52,
  defaultDeadzone: 0.35,
  doubleClickWindowMs: 400,
} as const;

export const ASCII_PRINTABLE_REGEX = /^[\x20-\x7E]+$/;

export function isStrictAscii7(str: string): boolean {
  return str.length > 0 && ASCII_PRINTABLE_REGEX.test(str) && Buffer.byteLength(str, 'utf8') === str.length;
}

/**
 * Pure BFS grid connectivity checker supporting 8-directional (SPD default) or
 * 4-directional traversal.
 */
export function bfsReachable(
  width: number,
  height: number,
  start: GridPos,
  goal: GridPos,
  isPassable: (x: number, y: number) => boolean,
  allowDiagonal = true,
): boolean {
  const inBounds = (x: number, y: number): boolean => x >= 0 && y >= 0 && x < width && y < height;
  if (!inBounds(start.x, start.y) || !inBounds(goal.x, goal.y)) return false;
  if (start.x === goal.x && start.y === goal.y) return true;
  if (!isPassable(goal.x, goal.y)) return false;

  const dirs: ReadonlyArray<readonly [number, number]> = allowDiagonal
    ? [
        [0, -1],
        [1, -1],
        [1, 0],
        [1, 1],
        [0, 1],
        [-1, 1],
        [-1, 0],
        [-1, -1],
      ]
    : [
        [0, -1],
        [1, 0],
        [0, 1],
        [-1, 0],
      ];

  const visited = new Uint8Array(width * height);
  const queueX = new Int32Array(width * height);
  const queueY = new Int32Array(width * height);
  let head = 0;
  let tail = 0;

  visited[start.y * width + start.x] = 1;
  queueX[tail] = start.x;
  queueY[tail] = start.y;
  tail++;

  while (head < tail) {
    const cx = queueX[head]!;
    const cy = queueY[head]!;
    head++;

    for (const [dx, dy] of dirs) {
      const nx = cx + dx;
      const ny = cy + dy;
      if (!inBounds(nx, ny)) continue;
      const idx = ny * width + nx;
      if (visited[idx] === 1) continue;
      if (!isPassable(nx, ny)) continue;
      if (nx === goal.x && ny === goal.y) return true;
      visited[idx] = 1;
      queueX[tail] = nx;
      queueY[tail] = ny;
      tail++;
    }
  }

  return false;
}
