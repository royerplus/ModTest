import * as crypto from 'node:crypto';
import * as fs from 'node:fs';
import * as os from 'node:os';
import * as path from 'node:path';
import { pathToFileURL } from 'node:url';
import { mock } from 'bun:test';
import {
  ContractNotReadyError,
  DIRECTION8_VECTORS,
  type Direction8,
  resolveAddonEntrypoint,
} from './contract-loader.ts';

// ============================================================================
// 1. Exact Bedrock 1.26.60.5 Constants, Enums & Errors
// ============================================================================

export const HudElementsCount = 13;
export const HudVisibilityCount = 2;
export const MoonPhaseCount = 8;
export const TicksPerDay = 24000;
export const TicksPerSecond = 20;

// --- Numeric Enums (exact integer values from server-bindings_2.11.0.json) ---

export enum HudElement {
  PaperDoll = 0,
  Armor = 1,
  ToolTips = 2,
  TouchControls = 3,
  Crosshair = 4,
  Hotbar = 5,
  Health = 6,
  ProgressBar = 7,
  Hunger = 8,
  AirBubbles = 9,
  HorseHealth = 10,
  StatusEffects = 11,
  ItemText = 12,
}

export const ALL_HUD_ELEMENTS: readonly HudElement[] = [
  HudElement.PaperDoll,
  HudElement.Armor,
  HudElement.ToolTips,
  HudElement.TouchControls,
  HudElement.Crosshair,
  HudElement.Hotbar,
  HudElement.Health,
  HudElement.ProgressBar,
  HudElement.Hunger,
  HudElement.AirBubbles,
  HudElement.HorseHealth,
  HudElement.StatusEffects,
  HudElement.ItemText,
];

export enum HudVisibility {
  Hide = 0,
  Reset = 1,
}

/** Exact numeric values (note 0 and 3 are intentionally absent in Bedrock 1.26.60). */
export enum InputPermissionCategory {
  Camera = 1,
  Movement = 2,
  LateralMovement = 4,
  Sneak = 5,
  Jump = 6,
  Mount = 7,
  Dismount = 8,
  MoveForward = 9,
  MoveBackward = 10,
  MoveLeft = 11,
  MoveRight = 12,
}

export enum TimeOfDay {
  Day = 1000,
  Noon = 6000,
  Sunset = 12000,
  Night = 13000,
  Midnight = 18000,
  Sunrise = 23000,
}

export enum BlockVolumeIntersection {
  Disjoint = 0,
  Contains = 1,
  Intersects = 2,
}

export enum MoonPhase {
  FullMoon = 0,
  WaningGibbous = 1,
  FirstQuarter = 2,
  WaningCrescent = 3,
  NewMoon = 4,
  WaxingCrescent = 5,
  LastQuarter = 6,
  WaxingGibbous = 7,
}

export enum PlayerPermissionLevel {
  Visitor = 0,
  Member = 1,
  Operator = 2,
  Custom = 3,
}

export enum CommandPermissionLevel {
  Any = 0,
  GameDirectors = 1,
  Admin = 2,
  Host = 3,
  Owner = 4,
}

// --- String Enums ---

export enum InputMode {
  Gamepad = 'Gamepad',
  KeyboardAndMouse = 'KeyboardAndMouse',
  MotionController = 'MotionController',
  Touch = 'Touch',
}

export enum InputButton {
  Jump = 'Jump',
  Sneak = 'Sneak',
}

export enum ButtonState {
  Pressed = 'Pressed',
  Released = 'Released',
}

export enum EntitySwingSource {
  Attack = 'Attack',
  Build = 'Build',
  DropItem = 'DropItem',
  Event = 'Event',
  Interact = 'Interact',
  Mine = 'Mine',
  None = 'None',
  ThrowItem = 'ThrowItem',
  UseItem = 'UseItem',
}

export enum GraphicsMode {
  Deferred = 'Deferred',
  Fancy = 'Fancy',
  RayTraced = 'RayTraced',
  Simple = 'Simple',
}

export enum CameraShakeType {
  Positional = 'Positional',
  Rotational = 'Rotational',
}

export enum ControlScheme {
  CameraRelative = 'CameraRelative',
  CameraRelativeStrafe = 'CameraRelativeStrafe',
  LockedPlayerRelativeStrafe = 'LockedPlayerRelativeStrafe',
  PlayerRelative = 'PlayerRelative',
  PlayerRelativeStrafe = 'PlayerRelativeStrafe',
}

export enum Direction {
  Down = 'Down',
  East = 'East',
  North = 'North',
  South = 'South',
  Up = 'Up',
  West = 'West',
}

export enum EasingType {
  Linear = 'Linear',
  Spring = 'Spring',
  InBack = 'InBack',
  OutBack = 'OutBack',
  InOutBack = 'InOutBack',
  InBounce = 'InBounce',
  OutBounce = 'OutBounce',
  InOutBounce = 'InOutBounce',
  InCirc = 'InCirc',
  OutCirc = 'OutCirc',
  InOutCirc = 'InOutCirc',
  InCubic = 'InCubic',
  OutCubic = 'OutCubic',
  InOutCubic = 'InOutCubic',
  InElastic = 'InElastic',
  OutElastic = 'OutElastic',
  InOutElastic = 'InOutElastic',
  InExpo = 'InExpo',
  OutExpo = 'OutExpo',
  InOutExpo = 'InOutExpo',
  InQuad = 'InQuad',
  OutQuad = 'OutQuad',
  InOutQuad = 'InOutQuad',
  InQuart = 'InQuart',
  OutQuart = 'OutQuart',
  InOutQuart = 'InOutQuart',
  InQuint = 'InQuint',
  OutQuint = 'OutQuint',
  InOutQuint = 'InOutQuint',
  InSine = 'InSine',
  OutSine = 'OutSine',
  InOutSine = 'InOutSine',
}

/** All 36 exact camelCase members of @minecraft/server@2.11.0 EntityDamageCause. */
export enum EntityDamageCause {
  anvil = 'anvil',
  blockExplosion = 'blockExplosion',
  campfire = 'campfire',
  charging = 'charging',
  contact = 'contact',
  drowning = 'drowning',
  entityAttack = 'entityAttack',
  entityExplosion = 'entityExplosion',
  fall = 'fall',
  fallingBlock = 'fallingBlock',
  fire = 'fire',
  fireTick = 'fireTick',
  fireworks = 'fireworks',
  flyIntoWall = 'flyIntoWall',
  freezing = 'freezing',
  lava = 'lava',
  lightning = 'lightning',
  maceSmash = 'maceSmash',
  magic = 'magic',
  magma = 'magma',
  none = 'none',
  override = 'override',
  piston = 'piston',
  projectile = 'projectile',
  ramAttack = 'ramAttack',
  selfDestruct = 'selfDestruct',
  sonicBoom = 'sonicBoom',
  soulCampfire = 'soulCampfire',
  stalactite = 'stalactite',
  stalagmite = 'stalagmite',
  starve = 'starve',
  suffocation = 'suffocation',
  temperature = 'temperature',
  thorns = 'thorns',
  void = 'void',
  wither = 'wither',
}

export enum GameMode {
  Adventure = 'Adventure',
  Creative = 'Creative',
  Spectator = 'Spectator',
  Survival = 'Survival',
}

export enum HeldItemOption {
  AnyItem = 'AnyItem',
  NoItem = 'NoItem',
}

export enum EntityAttachPoint {
  Body = 'Body',
  BreathingPoint = 'BreathingPoint',
  DropAttachPoint = 'DropAttachPoint',
  ExplosionPoint = 'ExplosionPoint',
  Eyes = 'Eyes',
  Feet = 'Feet',
  Head = 'Head',
  Mouth = 'Mouth',
  WeaponAttachPoint = 'WeaponAttachPoint',
}

export enum EquipmentSlot {
  Chest = 'Chest',
  Feet = 'Feet',
  Head = 'Head',
  Legs = 'Legs',
  Mainhand = 'Mainhand',
  Offhand = 'Offhand',
}

export enum WeatherType {
  Clear = 'Clear',
  Rain = 'Rain',
  Thunder = 'Thunder',
}

export enum Difficulty {
  Easy = 'Easy',
  Hard = 'Hard',
  Normal = 'Normal',
  Peaceful = 'Peaceful',
}

export enum TickingAreaErrorReason {
  IdentifierAlreadyExists = 'IdentifierAlreadyExists',
  OverChunkLimit = 'OverChunkLimit',
  SideLengthExceeded = 'SideLengthExceeded',
  UnknownIdentifier = 'UnknownIdentifier',
}

export enum LocatorBarErrorReason {
  WaypointAlreadyExists = 'WaypointAlreadyExists',
  WaypointLimitExceeded = 'WaypointLimitExceeded',
  WaypointNotFound = 'WaypointNotFound',
}

export enum EntityComponentTypes {
  Health = 'minecraft:health',
  Inventory = 'minecraft:inventory',
  Equippable = 'minecraft:equippable',
}

// --- @minecraft/server Error Classes ---

export class TickingAreaError extends Error {
  readonly reason: TickingAreaErrorReason;
  constructor(message: string, reason: TickingAreaErrorReason) {
    super(message);
    this.name = 'TickingAreaError';
    this.reason = reason;
  }
}

export class LocatorBarError extends Error {
  readonly reason: LocatorBarErrorReason;
  constructor(message: string, reason: LocatorBarErrorReason) {
    super(message);
    this.name = 'LocatorBarError';
    this.reason = reason;
  }
}

export class PrimitiveShapeError extends Error {
  constructor(message: string) {
    super(message);
    this.name = 'PrimitiveShapeError';
  }
}

export class FogSettingsError extends Error {
  constructor(message: string) {
    super(message);
    this.name = 'FogSettingsError';
  }
}

// --- @minecraft/server-ui@2.3.0 Enums & Errors ---

export enum DataDrivenScreenClosedReason {
  ClientClosed = 'ClientClosed',
  ServerClosed = 'ServerClosed',
  UserBusy = 'UserBusy',
}

export enum FormCancelationReason {
  UserBusy = 'UserBusy',
  UserClosed = 'UserClosed',
}

export enum FormRejectReason {
  MalformedResponse = 'MalformedResponse',
  PlayerQuit = 'PlayerQuit',
  ServerShutdown = 'ServerShutdown',
}

export enum FormVisibilityErrorReason {
  AlreadyShowing = 'AlreadyShowing',
  NotShowing = 'NotShowing',
}

export enum TextFilteringError {
  DisabledByPlayer = 'DisabledByPlayer',
  TextProcessorServiceUnreachable = 'TextProcessorServiceUnreachable',
  Unknown = 'Unknown',
}

export class FormRejectError extends Error {
  readonly reason: FormRejectReason;
  constructor(message: string, reason: FormRejectReason = FormRejectReason.MalformedResponse) {
    super(message);
    this.name = 'FormRejectError';
    this.reason = reason;
  }
}

export class FormVisibilityError extends Error {
  readonly reason: FormVisibilityErrorReason;
  constructor(message: string, reason: FormVisibilityErrorReason = FormVisibilityErrorReason.AlreadyShowing) {
    super(message);
    this.name = 'FormVisibilityError';
    this.reason = reason;
  }
}

export class InvalidFormError extends Error {
  constructor(message: string) {
    super(message);
    this.name = 'InvalidFormError';
  }
}

export class InvalidFormModificationError extends Error {
  constructor(message: string) {
    super(message);
    this.name = 'InvalidFormModificationError';
  }
}

export class InvalidObservableError extends Error {
  constructor(message: string) {
    super(message);
    this.name = 'InvalidObservableError';
  }
}

export class PlayerLeftError extends Error {
  constructor(message: string) {
    super(message);
    this.name = 'PlayerLeftError';
  }
}

// ============================================================================
// 2. Shared Bedrock Struct Interfaces
// ============================================================================

export interface Vector2 {
  x: number;
  y: number;
}

export interface Vector3 {
  x: number;
  y: number;
  z: number;
}

export interface VectorXZ {
  x: number;
  z: number;
}

export interface RGB {
  red: number;
  green: number;
  blue: number;
}

export interface RGBA extends RGB {
  alpha: number;
}

export interface RawMessage {
  rawtext?: RawMessage[];
  text?: string;
  translate?: string;
  with?: string[] | RawMessage;
}

export type RawDisplayText = (RawMessage | string)[] | RawMessage | string;

export interface DimensionLocation extends Vector3 {
  dimension: Dimension;
}

export interface BlockFilter {
  excludePermutations?: BlockPermutation[];
  excludeTags?: string[];
  excludeTypes?: string[];
  includePermutations?: BlockPermutation[];
  includeTags?: string[];
  includeTypes?: string[];
}

export interface BlockFillOptions {
  blockFilter?: BlockFilter;
  ignoreChunkBoundErrors?: boolean;
}

export interface BlockRaycastOptions extends BlockFilter {
  includeLiquidBlocks?: boolean;
  includePassableBlocks?: boolean;
  maxDistance?: number;
}

export interface BlockRaycastHit {
  readonly block: Block;
  readonly face: Direction;
  readonly faceLocation: Vector3;
}

export interface EntityFilter {
  excludeFamilies?: string[];
  excludeNames?: string[];
  excludeTags?: string[];
  excludeTypes?: string[];
  families?: string[];
  location?: Vector3;
  maxDistance?: number;
  minDistance?: number;
  name?: string;
  tags?: string[];
  type?: string;
}

export interface EntityQueryOptions extends EntityFilter {
  closest?: number;
  farthest?: number;
}

export interface EntityRaycastOptions extends EntityFilter {
  ignoreBlockCollision?: boolean;
  includeLiquidBlocks?: boolean;
  includePassableBlocks?: boolean;
  maxDistance?: number;
}

export interface EntityRaycastHit {
  readonly distance: number;
  readonly entity: Entity;
}

export interface TeleportOptions {
  checkForBlocks?: boolean;
  dimension?: Dimension;
  facingLocation?: Vector3;
  forceProvidedPositionOnDimensionChange?: boolean;
  keepVelocity?: boolean;
  rotation?: Vector2;
}

export interface PlayAnimationOptions {
  blendOutTime?: number;
  controller?: string;
  nextState?: string;
  players?: Player[];
  stopExpression?: string;
}

export interface SpawnEntityOptions {
  initialPersistence?: boolean;
  initialRotation?: number;
  spawnEvent?: string;
}

export interface EaseOptions {
  easeTime?: number;
  easeType?: EasingType;
}

export interface ProgressKeyFrame {
  alpha: number;
  easingFunc?: EasingType;
  timeSeconds: number;
}

export interface RotationKeyFrame {
  easingFunc?: EasingType;
  rotation: Vector3;
  timeSeconds: number;
}

export interface SplineAnimation {
  progressKeyFrames: ProgressKeyFrame[];
  rotationKeyFrames: RotationKeyFrame[];
}

export interface AnimationOptions {
  animation: SplineAnimation;
  totalTimeSeconds: number;
}

export interface CameraFadeTimeOptions {
  fadeInTime: number;
  fadeOutTime: number;
  holdTime: number;
}

export interface CameraFadeOptions {
  fadeColor?: RGB;
  fadeTime?: CameraFadeTimeOptions;
}

export interface CameraShakeOptions {
  duration: number;
  intensity: number;
  type: CameraShakeType;
}

export interface CameraFovOptions {
  easeOptions?: EaseOptions;
  fov?: number;
}

export interface CameraAttachOptions {
  entity: Entity;
  locator: EntityAttachPoint;
}

export type CameraSetOptions =
  | { easeOptions?: EaseOptions; facingLocation: Vector3; location?: Vector3 }
  | { easeOptions?: EaseOptions; location?: Vector3; rotation: Vector2 }
  | { easeOptions?: EaseOptions; location: Vector3 }
  | { easeOptions?: EaseOptions; facingEntity: Entity; location?: Vector3 }
  | { offsetFromTargetCenter?: Vector3; targetEntity: Entity }
  | { entityOffset?: Vector3; viewOffset?: Vector2 };

export interface TitleDisplayOptions {
  fadeInDuration: number;
  fadeOutDuration: number;
  stayDuration: number;
  subtitle?: RawDisplayText;
}

export interface PlayerSoundOptions {
  location?: Vector3;
  loopCount?: number;
  pitch?: number;
  volume?: number;
}

export interface WorldSoundOptions {
  isBroadcast?: boolean;
  loopCount?: number;
  pitch?: number;
  volume?: number;
}

export interface MusicOptions {
  fade?: number;
  loop?: boolean;
  volume?: number;
}

export interface SoundDefinitionDurationInfo {
  readonly duration: number;
}

export interface SoundDefinitionMusicInfo {
  readonly artist?: string;
  readonly genres?: string[];
  readonly moods?: string[];
  readonly title?: string;
}

export interface SoundDefinitionFilter {
  artists?: string[];
  genres?: string[];
  maxDuration?: number;
  minDuration?: number;
  moods?: string[];
  tags?: Record<string, string[]> | Map<string, string[]>;
  titles?: string[];
}

export interface SoundDefinitionOptions {
  durationInfo?: SoundDefinitionDurationInfo;
  musicInfo?: SoundDefinitionMusicInfo;
  tags?: Map<string, string[]> | Record<string, string[]>;
}

export interface TickingAreaOptions {
  dimension: Dimension;
  from: Vector3;
  to: Vector3;
}

export interface TickingArea {
  readonly boundingBox: { min: Vector3; max: Vector3 };
  readonly chunkCount: number;
  readonly dimension: Dimension;
  readonly identifier: string;
  readonly isFullyLoaded: boolean;
}

export interface EntityDamageSource {
  cause: EntityDamageCause;
  damagingEntity?: Entity;
  damagingProjectile?: Entity;
}

export interface PrimitiveShapeQueryOptions {
  attachedTo?: Entity;
  location?: Vector3;
  maxDistance?: number;
  minDistance?: number;
}

export interface CommandResult {
  readonly successCount: number;
}

export interface AABB {
  readonly center: Vector3;
  readonly extent: Vector3;
}

// ============================================================================
// 3. Pure Value / Data Classes (Zero Shared Mutable Runtime State)
// ============================================================================

export class BiomeType {
  readonly id: string;
  private readonly _tags: Set<string>;
  constructor(id: string, tags: string[] = []) {
    this.id = id;
    this._tags = new Set(tags);
  }
  getTags(): string[] {
    return [...this._tags];
  }
  hasTags(tags: string[]): boolean {
    return tags.every((t) => this._tags.has(t));
  }
}

export class BiomeTypes {
  private static readonly _builtins: ReadonlyMap<string, BiomeType> = new Map([
    ['minecraft:plains', new BiomeType('minecraft:plains', ['overworld', 'plains'])],
    ['minecraft:the_void', new BiomeType('minecraft:the_void', ['overworld'])],
    ['minecraft:deep_dark', new BiomeType('minecraft:deep_dark', ['overworld', 'caves'])],
    ['minecraft:lush_caves', new BiomeType('minecraft:lush_caves', ['overworld', 'caves'])],
  ]);

  static get(typeName: string): BiomeType | undefined {
    const norm = typeName.includes(':') ? typeName : `minecraft:${typeName}`;
    return BiomeTypes._builtins.get(norm) ?? new BiomeType(norm);
  }

  static getAll(): BiomeType[] {
    return [...BiomeTypes._builtins.values()];
  }
}

export class BlockType {
  readonly id: string;
  constructor(id: string) {
    this.id = id;
  }
}

export class BlockPermutation {
  readonly type: BlockType;
  readonly localizationKey: string;
  private readonly _states: Readonly<Record<string, boolean | number | string>>;
  private readonly _tags: readonly string[];

  private constructor(
    blockName: string,
    states: Record<string, boolean | number | string> = {},
    tags: string[] = [],
  ) {
    const norm = blockName.includes(':') ? blockName : `minecraft:${blockName}`;
    this.type = new BlockType(norm);
    this.localizationKey = `tile.${norm}.name`;
    this._states = Object.freeze({ ...states });
    this._tags = Object.freeze([...tags]);
  }

  static resolve(
    blockName: string,
    states?: Record<string, boolean | number | string>,
  ): BlockPermutation {
    return new BlockPermutation(blockName, states ?? {});
  }

  getState(stateName: string): boolean | number | string | undefined {
    return this._states[stateName];
  }

  getAllStates(): Record<string, boolean | number | string> {
    return { ...this._states };
  }

  withState(name: string, value: boolean | number | string): BlockPermutation {
    return new BlockPermutation(this.type.id, { ...this._states, [name]: value }, [...this._tags]);
  }

  matches(blockName: string, states?: Record<string, boolean | number | string>): boolean {
    const norm = blockName.includes(':') ? blockName : `minecraft:${blockName}`;
    if (this.type.id !== norm) return false;
    if (!states) return true;
    for (const [k, v] of Object.entries(states)) {
      if (this._states[k] !== v) return false;
    }
    return true;
  }

  getTags(): string[] {
    return [...this._tags];
  }

  hasTag(tag: string): boolean {
    return this._tags.includes(tag);
  }

  getItemStack(amount = 1): ItemStack {
    return new ItemStack(this.type.id, amount);
  }
}

export abstract class BlockVolumeBase {
  abstract getBlockLocationIterator(): IterableIterator<Vector3>;
  abstract getMin(): Vector3;
  abstract getMax(): Vector3;
  abstract getCapacity(): number;
  abstract isInside(location: Vector3): boolean;
  abstract translate(delta: Vector3): void;

  getSpan(): Vector3 {
    const min = this.getMin();
    const max = this.getMax();
    return {
      x: max.x - min.x + 1,
      y: max.y - min.y + 1,
      z: max.z - min.z + 1,
    };
  }

  getClosest(count: number, location: Vector3): Vector3[] {
    const pts = [...this.getBlockLocationIterator()];
    pts.sort((a, b) => distSq3(a, location) - distSq3(b, location));
    return pts.slice(0, count);
  }

  getFarthest(count: number, location: Vector3): Vector3[] {
    const pts = [...this.getBlockLocationIterator()];
    pts.sort((a, b) => distSq3(b, location) - distSq3(a, location));
    return pts.slice(0, count);
  }
}

export class BlockVolume extends BlockVolumeBase {
  from: Vector3;
  to: Vector3;

  constructor(from: Vector3, to: Vector3) {
    super();
    this.from = { x: Math.floor(from.x), y: Math.floor(from.y), z: Math.floor(from.z) };
    this.to = { x: Math.floor(to.x), y: Math.floor(to.y), z: Math.floor(to.z) };
  }

  getMin(): Vector3 {
    return {
      x: Math.min(this.from.x, this.to.x),
      y: Math.min(this.from.y, this.to.y),
      z: Math.min(this.from.z, this.to.z),
    };
  }

  getMax(): Vector3 {
    return {
      x: Math.max(this.from.x, this.to.x),
      y: Math.max(this.from.y, this.to.y),
      z: Math.max(this.from.z, this.to.z),
    };
  }

  getCapacity(): number {
    const span = this.getSpan();
    return span.x * span.y * span.z;
  }

  isInside(location: Vector3): boolean {
    const min = this.getMin();
    const max = this.getMax();
    const x = Math.floor(location.x);
    const y = Math.floor(location.y);
    const z = Math.floor(location.z);
    return x >= min.x && x <= max.x && y >= min.y && y <= max.y && z >= min.z && z <= max.z;
  }

  translate(delta: Vector3): void {
    this.from = { x: this.from.x + delta.x, y: this.from.y + delta.y, z: this.from.z + delta.z };
    this.to = { x: this.to.x + delta.x, y: this.to.y + delta.y, z: this.to.z + delta.z };
  }

  *getBlockLocationIterator(): IterableIterator<Vector3> {
    const min = this.getMin();
    const max = this.getMax();
    for (let x = min.x; x <= max.x; x++) {
      for (let y = min.y; y <= max.y; y++) {
        for (let z = min.z; z <= max.z; z++) {
          yield { x, y, z };
        }
      }
    }
  }

  doesLocationTouchFaces(pos: Vector3): boolean {
    if (!this.isInside(pos)) return false;
    const min = this.getMin();
    const max = this.getMax();
    const x = Math.floor(pos.x);
    const y = Math.floor(pos.y);
    const z = Math.floor(pos.z);
    return x === min.x || x === max.x || y === min.y || y === max.y || z === min.z || z === max.z;
  }

  doesVolumeTouchFaces(other: BlockVolume): boolean {
    return this.intersects(other) !== BlockVolumeIntersection.Disjoint;
  }

  intersects(other: BlockVolume): BlockVolumeIntersection {
    const aMin = this.getMin();
    const aMax = this.getMax();
    const bMin = other.getMin();
    const bMax = other.getMax();
    if (
      aMax.x < bMin.x ||
      aMin.x > bMax.x ||
      aMax.y < bMin.y ||
      aMin.y > bMax.y ||
      aMax.z < bMin.z ||
      aMin.z > bMax.z
    ) {
      return BlockVolumeIntersection.Disjoint;
    }
    if (
      bMin.x >= aMin.x &&
      bMax.x <= aMax.x &&
      bMin.y >= aMin.y &&
      bMax.y <= aMax.y &&
      bMin.z >= aMin.z &&
      bMax.z <= aMax.z
    ) {
      return BlockVolumeIntersection.Contains;
    }
    return BlockVolumeIntersection.Intersects;
  }
}

export class ListBlockVolume extends BlockVolumeBase {
  private readonly _locations = new Map<string, Vector3>();

  constructor(locations: Vector3[]) {
    super();
    this.add(locations);
  }

  add(locations: Vector3[]): void {
    for (const loc of locations) {
      const f = { x: Math.floor(loc.x), y: Math.floor(loc.y), z: Math.floor(loc.z) };
      this._locations.set(blockKey(f.x, f.y, f.z), f);
    }
  }

  remove(locations: Vector3[]): void {
    for (const loc of locations) {
      this._locations.delete(blockKey(Math.floor(loc.x), Math.floor(loc.y), Math.floor(loc.z)));
    }
  }

  getCapacity(): number {
    return this._locations.size;
  }

  isInside(location: Vector3): boolean {
    return this._locations.has(blockKey(Math.floor(location.x), Math.floor(location.y), Math.floor(location.z)));
  }

  translate(delta: Vector3): void {
    const moved: Vector3[] = [];
    for (const loc of this._locations.values()) {
      moved.push({ x: loc.x + delta.x, y: loc.y + delta.y, z: loc.z + delta.z });
    }
    this._locations.clear();
    this.add(moved);
  }

  getMin(): Vector3 {
    if (this._locations.size === 0) return { x: 0, y: 0, z: 0 };
    let minX = Infinity;
    let minY = Infinity;
    let minZ = Infinity;
    for (const p of this._locations.values()) {
      if (p.x < minX) minX = p.x;
      if (p.y < minY) minY = p.y;
      if (p.z < minZ) minZ = p.z;
    }
    return { x: minX, y: minY, z: minZ };
  }

  getMax(): Vector3 {
    if (this._locations.size === 0) return { x: 0, y: 0, z: 0 };
    let maxX = -Infinity;
    let maxY = -Infinity;
    let maxZ = -Infinity;
    for (const p of this._locations.values()) {
      if (p.x > maxX) maxX = p.x;
      if (p.y > maxY) maxY = p.y;
      if (p.z > maxZ) maxZ = p.z;
    }
    return { x: maxX, y: maxY, z: maxZ };
  }

  *getBlockLocationIterator(): IterableIterator<Vector3> {
    for (const p of this._locations.values()) {
      yield { ...p };
    }
  }
}

/** 0-arg constructor per @minecraft/server@2.11.0 spec. */
export class CatmullRomSpline {
  controlPoints: Vector3[] = [];
  constructor() {}
}

/** 0-arg constructor per @minecraft/server@2.11.0 spec. */
export class LinearSpline {
  controlPoints: Vector3[] = [];
  constructor() {}
}

/** 0-arg constructor per @minecraft/server@2.11.0 spec. */
export class MolangVariableMap {
  private readonly _values = new Map<string, unknown>();
  constructor() {}

  setColorRGB(variableName: string, color: RGB): void {
    this._values.set(variableName, { red: color.red, green: color.green, blue: color.blue });
  }
  setColorRGBA(variableName: string, color: RGBA): void {
    this._values.set(variableName, {
      red: color.red,
      green: color.green,
      blue: color.blue,
      alpha: color.alpha,
    });
  }
  setFloat(variableName: string, number: number): void {
    this._values.set(variableName, number);
  }
  setSpeedAndDirection(variableName: string, speed: number, direction: Vector3): void {
    this._values.set(variableName, { speed, direction: { ...direction } });
  }
  setVector3(variableName: string, vector: Vector3): void {
    this._values.set(variableName, { ...vector });
  }
  /** Harness inspection helper: returns shallow copy of recorded Molang bindings. */
  toRecord(): Record<string, unknown> {
    return Object.fromEntries(this._values.entries());
  }
}

export class ItemStack {
  readonly typeId: string;
  amount: number;
  nameTag?: string;
  private _lore: string[] = [];

  constructor(typeId: string, amount = 1) {
    this.typeId = typeId.includes(':') ? typeId : `minecraft:${typeId}`;
    this.amount = amount;
  }

  getLore(): string[] {
    return [...this._lore];
  }
  setLore(loreList?: string[]): void {
    this._lore = loreList ? [...loreList] : [];
  }
  clone(): ItemStack {
    const copy = new ItemStack(this.typeId, this.amount);
    copy.nameTag = this.nameTag;
    copy.setLore(this._lore);
    return copy;
  }
}

export class Container {
  readonly size: number;
  private readonly _slots: Array<ItemStack | undefined>;

  constructor(size = 36) {
    this.size = size;
    this._slots = new Array<ItemStack | undefined>(size);
  }

  get emptySlotsCount(): number {
    let count = 0;
    for (const s of this._slots) if (!s) count++;
    return count;
  }

  getItem(slot: number): ItemStack | undefined {
    return this._slots[slot];
  }
  setItem(slot: number, itemStack?: ItemStack): void {
    if (slot < 0 || slot >= this.size) throw new RangeError(`Container slot out of range: ${slot}`);
    this._slots[slot] = itemStack;
  }
  addItem(itemStack: ItemStack): ItemStack | undefined {
    for (let i = 0; i < this.size; i++) {
      if (!this._slots[i]) {
        this._slots[i] = itemStack;
        return undefined;
      }
    }
    return itemStack;
  }
  clearAll(): void {
    this._slots.fill(undefined);
  }
}

export class Waypoint {
  readonly id: string;
  location: Vector3;
  constructor(location: Vector3, id?: string) {
    this.location = { ...location };
    this.id = id ?? crypto.randomUUID();
  }
}

export class PrimitiveShape {
  protected _dimension!: Dimension;
  protected _location: Vector3;
  /** @internal */
  _ownerManager: PrimitiveShapesManager | null = null;
  attachedTo: Entity | undefined = undefined;
  color: RGBA = { red: 1, green: 1, blue: 1, alpha: 1 };
  maximumRenderDistance: number | undefined = undefined;
  rotation: Vector3 = { x: 0, y: 0, z: 0 };
  scale = 1;
  timeLeft: number | undefined = undefined;
  visibleTo: Player[] = [];

  constructor(location: DimensionLocation | Vector3) {
    this._location = { x: location.x, y: location.y, z: location.z };
    if ('dimension' in location && location.dimension) {
      this._dimension = location.dimension;
    }
  }

  get dimension(): Dimension {
    return this._dimension;
  }
  get location(): Vector3 {
    return { ...this._location };
  }
  get hasDuration(): boolean {
    return this.timeLeft !== undefined;
  }
  get totalTimeLeft(): number | undefined {
    return this.timeLeft;
  }

  /** @internal */
  _bindDimension(dim: Dimension): void {
    if (!this._dimension) this._dimension = dim;
  }

  setLocation(location: DimensionLocation | Vector3): void {
    this._location = { x: location.x, y: location.y, z: location.z };
    if ('dimension' in location && location.dimension) {
      this._dimension = location.dimension;
    }
  }

  remove(): void {
    if (this._ownerManager) {
      this._ownerManager._removeShape(this);
    }
  }
}

export class TextPrimitive extends PrimitiveShape {
  private _text: RawMessage | string;
  backfaceVisible = true;
  backgroundColorOverride: RGBA | undefined = undefined;
  /** Matches real Bedrock `@minecraft/server@2.11.0`: defaults to `false` (X-ray unless explicitly enabled). */
  depthTest = false;
  lineGapHeight = 0;
  textBackfaceVisible = true;
  useRotation = false;

  constructor(location: DimensionLocation | Vector3, text: RawMessage | string) {
    super(location);
    this._text = text;
  }

  get text(): RawMessage | string {
    return this._text;
  }

  setText(text: RawMessage | string): void {
    this._text = text;
  }
}

// ============================================================================
// 4. Generic Event Signal Implementation (honors subscribe return & filters)
// ============================================================================

type ListenerEntry<E, O> = {
  callback: (event: E) => void;
  options?: O;
};

export class EventSignal<E, O = undefined> {
  private readonly _listeners: ListenerEntry<E, O>[] = [];
  private readonly _matcher?: (event: E, options: O) => boolean;

  constructor(matcher?: (event: E, options: O) => boolean) {
    this._matcher = matcher;
  }

  subscribe(callback: (event: E) => void, options?: O): (event: E) => void {
    this._listeners.push({ callback, options });
    return callback;
  }

  unsubscribe(callback: (event: E) => void): void {
    const idx = this._listeners.findIndex((l) => l.callback === callback);
    if (idx !== -1) this._listeners.splice(idx, 1);
  }

  emit(event: E): void {
    const snapshot = [...this._listeners];
    for (const entry of snapshot) {
      if (entry.options !== undefined && this._matcher && !this._matcher(event, entry.options)) {
        continue;
      }
      entry.callback(event);
    }
  }

  clear(): void {
    this._listeners.length = 0;
  }

  get listenerCount(): number {
    return this._listeners.length;
  }
}

// ============================================================================
// 5. Observable / Inspection Record Interfaces
// ============================================================================

export interface RecordedSoundEvent {
  readonly tick: number;
  readonly id: string;
  readonly soundEventId: string;
  readonly scope: 'player' | 'dimension';
  readonly recipientPlayerId?: string;
  readonly location?: Vector3;
  readonly baseVolume: number;
  readonly pitch: number;
  readonly loopCount: number;
  readonly instance: SoundInstance;
}

export interface RecordedParticleEvent {
  readonly tick: number;
  readonly effectName: string;
  readonly location: Vector3;
  readonly scope: 'player' | 'dimension';
  readonly playerId?: string;
  readonly molang: Record<string, unknown>;
}

export interface PropertyOverrideRecord {
  readonly playerId: string;
  readonly targetEntityId: string;
  readonly identifier: string;
  readonly value: boolean | number | string;
}

export interface ExecutedCommandRecord {
  readonly tick: number;
  readonly source: 'dimension' | 'entity';
  readonly sourceId: string;
  readonly command: string;
}

export interface CameraEventRecord {
  readonly tick: number;
  readonly playerId: string;
  readonly action:
    | 'setCamera'
    | 'setDefaultCamera'
    | 'clear'
    | 'fade'
    | 'playAnimation'
    | 'addShake'
    | 'stopShaking'
    | 'setFov'
    | 'attachToEntity';
  readonly preset?: string;
  readonly payload?: unknown;
}

export interface FogEventRecord {
  readonly tick: number;
  readonly playerId: string;
  readonly action: 'push' | 'pop' | 'remove' | 'setStack';
  readonly fogIds?: string[];
  readonly tag?: string;
  readonly resultingStack: string[];
}

export interface GraphicsCallRecord {
  readonly tick: number;
  readonly scope: 'biome' | 'player';
  readonly domain: 'lighting' | 'colorGrading' | 'atmospherics' | 'water';
  readonly biomeId: string;
  readonly playerId?: string;
  readonly method: string;
  readonly args: unknown[];
}

export interface HudStateSnapshot {
  readonly playerId: string;
  readonly hiddenElements: HudElement[];
  readonly currentTitle: string | null;
  readonly currentSubtitle: string | null;
  readonly currentActionBar: string | null;
  readonly titleHistory: ReadonlyArray<{ tick: number; text: string; raw: RawDisplayText; options?: TitleDisplayOptions }>;
  readonly subtitleHistory: ReadonlyArray<{ tick: number; text: string; raw: RawDisplayText }>;
  readonly actionBarHistory: ReadonlyArray<{ tick: number; text: string; raw: RawDisplayText }>;
}

// ============================================================================
// 6. Core Driver-Scoped Runtime Classes
// ============================================================================

function blockKey(x: number, y: number, z: number): string {
  return `${x},${y},${z}`;
}

function distSq3(a: Vector3, b: Vector3): number {
  const dx = a.x - b.x;
  const dy = a.y - b.y;
  const dz = a.z - b.z;
  return dx * dx + dy * dy + dz * dz;
}

function normalizeDimensionId(id: string): string {
  const lower = id.toLowerCase();
  if (lower === 'overworld' || lower === 'minecraft:overworld') return 'minecraft:overworld';
  if (lower === 'nether' || lower === 'minecraft:nether') return 'minecraft:nether';
  if (lower === 'the_end' || lower === 'minecraft:the_end') return 'minecraft:the_end';
  return id.includes(':') ? id : `minecraft:${id}`;
}

function rawDisplayTextToString(input: RawDisplayText): string {
  if (typeof input === 'string') return input;
  if (Array.isArray(input)) {
    return input.map((part) => rawDisplayTextToString(part)).join('');
  }
  if (input && typeof input === 'object') {
    if (typeof input.text === 'string') return input.text;
    if (Array.isArray(input.rawtext)) return input.rawtext.map((r) => rawDisplayTextToString(r)).join('');
    if (typeof input.translate === 'string') return input.translate;
  }
  return '';
}

function matchesEntityFilter(entity: Entity, filter?: EntityFilter): boolean {
  if (!filter) return true;
  if (filter.type && entity.typeId !== filter.type) return false;
  if (filter.excludeTypes && filter.excludeTypes.includes(entity.typeId)) return false;
  if (filter.name && entity.nameTag !== filter.name && (!(entity instanceof Player) || entity.name !== filter.name)) {
    return false;
  }
  if (
    filter.excludeNames &&
    (filter.excludeNames.includes(entity.nameTag) ||
      (entity instanceof Player && filter.excludeNames.includes(entity.name)))
  ) {
    return false;
  }
  if (filter.tags && !filter.tags.every((t) => entity.hasTag(t))) return false;
  if (filter.excludeTags && filter.excludeTags.some((t) => entity.hasTag(t))) return false;
  if (filter.location) {
    const d = Math.sqrt(distSq3(entity.location, filter.location));
    if (filter.minDistance !== undefined && d < filter.minDistance) return false;
    if (filter.maxDistance !== undefined && d > filter.maxDistance) return false;
  }
  return true;
}

const TICK_EPSILON = 1e-9;

export class SoundDefinition {
  readonly soundEventId: string;
  readonly durationInfo: SoundDefinitionDurationInfo | undefined;
  readonly musicInfo: SoundDefinitionMusicInfo | undefined;
  /** Matches `@minecraft/server@2.11.0`: plain `Record<string, string[]>` object. */
  readonly tags: Record<string, string[]> | undefined;

  constructor(soundEventId: string, options?: SoundDefinitionOptions | number) {
    this.soundEventId = soundEventId;
    if (typeof options === 'number') {
      this.durationInfo = { duration: options };
      this.musicInfo = undefined;
      this.tags = undefined;
    } else {
      this.durationInfo = options?.durationInfo
        ? { duration: options.durationInfo.duration }
        : undefined;
      this.musicInfo = options?.musicInfo
        ? {
            artist: options.musicInfo.artist,
            genres: options.musicInfo.genres ? [...options.musicInfo.genres] : undefined,
            moods: options.musicInfo.moods ? [...options.musicInfo.moods] : undefined,
            title: options.musicInfo.title,
          }
        : undefined;
      if (options?.tags instanceof Map) {
        const rec: Record<string, string[]> = {};
        for (const [k, vals] of options.tags.entries()) {
          rec[k] = [...vals];
        }
        this.tags = rec;
      } else if (options?.tags) {
        const rec: Record<string, string[]> = {};
        for (const [k, vals] of Object.entries(options.tags)) {
          rec[k] = [...vals];
        }
        this.tags = rec;
      } else {
        this.tags = undefined;
      }
    }
  }
}

export class SoundDefinitionRegistry {
  private readonly _defs = new Map<string, SoundDefinition>();

  /** Harness setup helper to populate BP sound definitions for tests. */
  register(definition: SoundDefinition): SoundDefinition;
  register(soundEventId: string, options?: SoundDefinitionOptions | number): SoundDefinition;
  register(
    definitionOrId: SoundDefinition | string,
    options?: SoundDefinitionOptions | number,
  ): SoundDefinition {
    const def =
      definitionOrId instanceof SoundDefinition
        ? definitionOrId
        : new SoundDefinition(definitionOrId, options);
    this._defs.set(def.soundEventId, def);
    return def;
  }

  /** @internal */
  _get(soundEventId: string): SoundDefinition | undefined {
    return this._defs.get(soundEventId);
  }

  /** Official `@minecraft/server@2.11.0` method. */
  getDefinitions(filter?: SoundDefinitionFilter): SoundDefinition[] {
    if (!filter) {
      return [...this._defs.values()];
    }
    if (filter.minDuration !== undefined && (!Number.isFinite(filter.minDuration) || filter.minDuration < 0)) {
      throw new RangeError(`SoundDefinitionFilter.minDuration must be a finite number >= 0, got ${filter.minDuration}`);
    }
    if (filter.maxDuration !== undefined && (!Number.isFinite(filter.maxDuration) || filter.maxDuration < 0)) {
      throw new RangeError(`SoundDefinitionFilter.maxDuration must be a finite number >= 0, got ${filter.maxDuration}`);
    }
    if (
      filter.minDuration !== undefined &&
      filter.maxDuration !== undefined &&
      filter.minDuration > filter.maxDuration
    ) {
      throw new RangeError(
        `SoundDefinitionFilter.minDuration (${filter.minDuration}) cannot exceed maxDuration (${filter.maxDuration})`,
      );
    }

    const ciIncludes = (haystack: readonly string[], needle: string): boolean => {
      const low = needle.toLowerCase();
      return haystack.some((h) => h.toLowerCase() === low);
    };

    const filterTagEntries: Array<[string, string[]]> = filter.tags
      ? filter.tags instanceof Map
        ? [...filter.tags.entries()]
        : Object.entries(filter.tags)
      : [];
    const activeTagFilters = filterTagEntries.filter(([, vals]) => vals.length > 0);

    const out: SoundDefinition[] = [];
    for (const def of this._defs.values()) {
      if (filter.minDuration !== undefined) {
        if (!def.durationInfo || def.durationInfo.duration < filter.minDuration) continue;
      }
      if (filter.maxDuration !== undefined) {
        if (!def.durationInfo || def.durationInfo.duration > filter.maxDuration) continue;
      }
      if (filter.artists && filter.artists.length > 0) {
        if (!def.musicInfo?.artist || !ciIncludes(filter.artists, def.musicInfo.artist)) continue;
      }
      if (filter.titles && filter.titles.length > 0) {
        if (!def.musicInfo?.title || !ciIncludes(filter.titles, def.musicInfo.title)) continue;
      }
      if (filter.genres && filter.genres.length > 0) {
        const defGenres = def.musicInfo?.genres;
        if (!defGenres || !filter.genres.some((g) => ciIncludes(defGenres, g))) continue;
      }
      if (filter.moods && filter.moods.length > 0) {
        const defMoods = def.musicInfo?.moods;
        if (!defMoods || !filter.moods.some((m) => ciIncludes(defMoods, m))) continue;
      }
      if (activeTagFilters.length > 0) {
        if (!def.tags) continue;
        const defTagEntries = Object.entries(def.tags);
        let tagsMatch = true;
        for (const [key, expectedVals] of activeTagFilters) {
          const lowKey = key.toLowerCase();
          const matchedEntry = defTagEntries.find(([dk]) => dk.toLowerCase() === lowKey);
          if (!matchedEntry) {
            tagsMatch = false;
            break;
          }
          const defVals = matchedEntry[1];
          if (!expectedVals.some((v) => ciIncludes(defVals, v))) {
            tagsMatch = false;
            break;
          }
        }
        if (!tagsMatch) continue;
      }
      out.push(def);
    }
    return out;
  }
}

export class SoundDurationInfo {
  private readonly _instance: SoundInstance;
  readonly duration: number;

  constructor(instance: SoundInstance, duration: number) {
    this._instance = instance;
    this.duration = duration;
  }

  get isActive(): boolean {
    return this._instance.isActive;
  }

  getPlaybackPosition(): number {
    return this._instance._getPlaybackPosition();
  }
}

export class SoundInstance {
  readonly id: string;
  readonly soundEventId: string;
  readonly recipient: Player | undefined;
  readonly baseVolume: number;
  readonly loopCount: number;
  private readonly _driver: BedrockRuntimeDriver;
  private readonly _durationInfo: SoundDurationInfo;
  private _volumeMultiplier = 1.0;
  private _pitch: number;
  private _isActive = true;
  private _isPaused = false;
  private _duration: number;
  private _completedLoops = 0;
  private _clipSeekBaseSeconds = 0;
  private _ticksSinceSeek = 0;
  private _activeFade: {
    startVolume: number;
    targetVolume: number;
    durationSeconds: number;
    elapsedTicks: number;
    elapsedSeconds: number;
  } | null = null;

  constructor(
    driver: BedrockRuntimeDriver,
    soundEventId: string,
    recipient: Player | undefined,
    opts?: { volume?: number; pitch?: number; loopCount?: number; duration?: number },
  ) {
    const volume = opts?.volume ?? 1.0;
    const pitch = opts?.pitch ?? 1.0;
    const loopCount = opts?.loopCount ?? 0;
    if (!Number.isFinite(volume) || volume < 0 || volume > 10) {
      throw new RangeError(`SoundInstance volume must be in [0, 10], got ${volume}`);
    }
    if (!Number.isFinite(pitch) || pitch < 0.01 || pitch > 10) {
      throw new RangeError(`SoundInstance pitch must be in [0.01, 10], got ${pitch}`);
    }
    if (!Number.isInteger(loopCount) || loopCount < -1) {
      throw new RangeError(`SoundInstance loopCount must be an integer >= -1, got ${loopCount}`);
    }
    this._driver = driver;
    this.id = `snd_${driver._nextId()}`;
    this.soundEventId = soundEventId;
    this.recipient = recipient;
    this.baseVolume = volume;
    this._pitch = pitch;
    this.loopCount = loopCount;
    this._duration = opts?.duration ?? 1.0;
    this._durationInfo = new SoundDurationInfo(this, this._duration);
  }

  get durationInfo(): SoundDurationInfo | undefined {
    return this._durationInfo;
  }

  /** Harness inspection getters */
  get currentVolume(): number {
    return this._volumeMultiplier;
  }
  get effectiveVolume(): number {
    return this.baseVolume * this._volumeMultiplier;
  }
  get currentPitch(): number {
    return this._pitch;
  }
  get isActive(): boolean {
    return this._isActive;
  }
  get isPaused(): boolean {
    return this._isPaused;
  }
  get isLooping(): boolean {
    return this.loopCount === -1;
  }
  get activeFade(): { targetVolume: number; durationSeconds: number; elapsedSeconds: number } | null {
    return this._activeFade
      ? {
          targetVolume: this._activeFade.targetVolume,
          durationSeconds: this._activeFade.durationSeconds,
          elapsedSeconds: this._activeFade.elapsedSeconds,
        }
      : null;
  }

  private _rawClipElapsedSeconds(): number {
    return this._clipSeekBaseSeconds + this._ticksSinceSeek / TicksPerSecond;
  }

  /** @internal */
  _getPlaybackPosition(): number {
    if (this._duration <= 0) return 0;
    const pos = Math.max(0, this._rawClipElapsedSeconds());
    if (!this._isActive) {
      return Math.min(this._duration, pos);
    }
    if (pos + TICK_EPSILON >= this._duration) {
      if (this.loopCount === 0) return this._duration;
      const mod = pos % this._duration;
      return mod < TICK_EPSILON || this._duration - mod < TICK_EPSILON ? 0 : mod;
    }
    return pos;
  }

  fade(duration: number, targetVolume: number): void {
    if (!Number.isFinite(duration) || duration < 0) {
      throw new RangeError(`SoundInstance.fade duration must be >= 0, got ${duration}`);
    }
    if (!Number.isFinite(targetVolume) || targetVolume < 0 || targetVolume > 10) {
      throw new RangeError(`SoundInstance.fade targetVolume must be in [0, 10], got ${targetVolume}`);
    }
    if (!this._isActive) return;
    if (duration === 0) {
      this._activeFade = null;
      this._volumeMultiplier = targetVolume;
      return;
    }
    this._activeFade = {
      startVolume: this._volumeMultiplier,
      targetVolume,
      durationSeconds: duration,
      elapsedTicks: 0,
      elapsedSeconds: 0,
    };
  }

  setVolume(volume: number): void {
    if (!Number.isFinite(volume) || volume < 0 || volume > 10) {
      throw new RangeError(`SoundInstance.setVolume must be in [0, 10], got ${volume}`);
    }
    if (!this._isActive) return;
    this._activeFade = null;
    this._volumeMultiplier = volume;
  }

  setPitch(pitch: number): void {
    if (!Number.isFinite(pitch) || pitch < 0.01 || pitch > 10) {
      throw new RangeError(`SoundInstance.setPitch must be in [0.01, 10], got ${pitch}`);
    }
    if (!this._isActive) return;
    this._pitch = pitch;
  }

  seekTo(seconds: number): void {
    if (!Number.isFinite(seconds) || seconds < 0 || seconds > 107374184) {
      throw new RangeError(`SoundInstance.seekTo must be in [0, 107374184], got ${seconds}`);
    }
    if (!this._isActive) return;
    // Clamp seek target cleanly into [0, duration] without resetting _completedLoops.
    this._clipSeekBaseSeconds = this._duration > 0 ? Math.min(seconds, this._duration) : 0;
    this._ticksSinceSeek = 0;
  }

  pause(): void {
    if (!this._isActive) return;
    this._isPaused = true;
  }

  resume(): void {
    if (!this._isActive) return;
    this._isPaused = false;
  }

  stop(): void {
    if (!this._isActive) return;
    this._isActive = false;
    this._activeFade = null;
  }

  /** @internal called each tick (dt = 1/20s) by BedrockRuntimeDriver.advanceTicks */
  _tick(dtSeconds: number): boolean {
    if (!this._isActive || this._isPaused) return false;

    const isCanonicalTick = Math.abs(dtSeconds - 1 / TicksPerSecond) < 1e-12;

    if (this._activeFade) {
      this._activeFade.elapsedTicks++;
      this._activeFade.elapsedSeconds = isCanonicalTick
        ? this._activeFade.elapsedTicks / TicksPerSecond
        : this._activeFade.elapsedSeconds + dtSeconds;
      if (this._activeFade.elapsedSeconds + TICK_EPSILON >= this._activeFade.durationSeconds) {
        this._volumeMultiplier = this._activeFade.targetVolume;
        this._activeFade = null;
      } else {
        const t = Math.min(1, this._activeFade.elapsedSeconds / this._activeFade.durationSeconds);
        this._volumeMultiplier =
          this._activeFade.startVolume + (this._activeFade.targetVolume - this._activeFade.startVolume) * t;
      }
    }

    if (isCanonicalTick) {
      this._ticksSinceSeek++;
    } else {
      this._clipSeekBaseSeconds += dtSeconds;
    }

    if (this._duration <= 0) {
      return false;
    }

    let elapsedInClip = this._rawClipElapsedSeconds();
    if (elapsedInClip + TICK_EPSILON < this._duration) {
      return false;
    }

    if (this.loopCount === -1) {
      // Infinite loop: wrap clip position cleanly
      this._clipSeekBaseSeconds = elapsedInClip % this._duration;
      this._ticksSinceSeek = 0;
      return false;
    }

    const totalPlays = Math.max(1, this.loopCount + 1);
    while (elapsedInClip + TICK_EPSILON >= this._duration) {
      this._completedLoops++;
      if (this._completedLoops >= totalPlays) {
        this._clipSeekBaseSeconds = this._duration;
        this._ticksSinceSeek = 0;
        this._isActive = false;
        this._activeFade = null;
        this._driver.world.afterEvents.soundCompleted.emit({ soundInstanceId: this.id });
        return true;
      }
      elapsedInClip = Math.max(0, elapsedInClip - this._duration);
    }
    this._clipSeekBaseSeconds = elapsedInClip;
    this._ticksSinceSeek = 0;
    return false;
  }
}

export class PrimitiveShapesManager {
  readonly maxShapes: number;
  private readonly _driver: BedrockRuntimeDriver;
  private readonly _shapes = new Set<PrimitiveShape>();

  /** Empirically verified on BDS 1.26.65.1: `world.primitiveShapesManager.maxShapes === 1000`. */
  constructor(driver: BedrockRuntimeDriver, maxShapes = 1000) {
    this._driver = driver;
    this.maxShapes = maxShapes;
  }

  addText(text: TextPrimitive, dimension?: Dimension): void {
    if (!this._shapes.has(text)) {
      if (this._shapes.size >= this.maxShapes) {
        throw new PrimitiveShapeError(
          `PrimitiveShapesManager exceeded maxShapes limit (${this.maxShapes})`,
        );
      }
      this._shapes.add(text);
    }
    text._bindDimension(dimension ?? this._driver.world.getDimension('minecraft:overworld'));
    text._ownerManager = this;
  }

  removeText(text: TextPrimitive): void {
    this._removeShape(text);
  }

  /** @internal */
  _removeShape(shape: PrimitiveShape): void {
    this._shapes.delete(shape);
    if (shape._ownerManager === this) {
      shape._ownerManager = null;
    }
  }

  getShapes(options?: PrimitiveShapeQueryOptions): PrimitiveShape[] {
    const out: PrimitiveShape[] = [];
    for (const s of this._shapes) {
      if (options?.attachedTo && s.attachedTo !== options.attachedTo) continue;
      if (options?.location) {
        const d = Math.sqrt(distSq3(s.location, options.location));
        if (options.minDistance !== undefined && d < options.minDistance) continue;
        if (options.maxDistance !== undefined && d > options.maxDistance) continue;
      }
      out.push(s);
    }
    return out;
  }

  removeAll(): void {
    for (const s of this._shapes) s._ownerManager = null;
    this._shapes.clear();
  }

  /** @internal called each tick by BedrockRuntimeDriver.advanceTicks */
  _tick(dtSeconds: number): void {
    const expired: PrimitiveShape[] = [];
    for (const shape of this._shapes) {
      if (shape.timeLeft !== undefined) {
        shape.timeLeft -= dtSeconds;
        if (shape.timeLeft <= TICK_EPSILON) {
          shape.timeLeft = 0;
          expired.push(shape);
        }
      }
    }
    for (const shape of expired) {
      this._removeShape(shape);
    }
  }
}

export class FogSettings {
  private readonly _driver: BedrockRuntimeDriver;
  private readonly _player: Player;
  private _entries: Array<{ fogId: string; tag?: string }> = [];

  constructor(driver: BedrockRuntimeDriver, player: Player) {
    this._driver = driver;
    this._player = player;
  }

  getStack(): string[] {
    return this._entries.map((e) => e.fogId);
  }

  getTags(): string[] {
    const tags = new Set<string>();
    for (const e of this._entries) {
      if (e.tag !== undefined) tags.add(e.tag);
    }
    return [...tags];
  }

  push(fogId: string, tag?: string): number {
    if (!fogId || typeof fogId !== 'string') {
      throw new FogSettingsError('FogSettings.push requires a non-empty fogId');
    }
    if (this._entries.length >= 16) {
      throw new FogSettingsError('FogSettings stack cannot exceed 16 entries');
    }
    this._entries.push({ fogId, tag });
    this._driver._recordFog({
      tick: this._driver.system.currentTick,
      playerId: this._player.id,
      action: 'push',
      fogIds: [fogId],
      tag,
      resultingStack: this.getStack(),
    });
    // Real Bedrock FogSettings.push returns 0-based insertion index.
    return this._entries.length - 1;
  }

  pop(tag?: string): string | undefined {
    let idx = -1;
    if (tag === undefined) {
      idx = this._entries.length - 1;
    } else {
      for (let i = this._entries.length - 1; i >= 0; i--) {
        if (this._entries[i]!.tag === tag) {
          idx = i;
          break;
        }
      }
    }
    const removed = idx >= 0 ? this._entries.splice(idx, 1)[0]?.fogId : undefined;
    this._driver._recordFog({
      tick: this._driver.system.currentTick,
      playerId: this._player.id,
      action: 'pop',
      fogIds: removed ? [removed] : [],
      tag,
      resultingStack: this.getStack(),
    });
    return removed;
  }

  remove(tag?: string): boolean {
    const before = this._entries.length;
    if (tag === undefined) {
      this._entries = [];
    } else {
      this._entries = this._entries.filter((e) => e.tag !== tag);
    }
    const changed = this._entries.length !== before;
    this._driver._recordFog({
      tick: this._driver.system.currentTick,
      playerId: this._player.id,
      action: 'remove',
      tag,
      resultingStack: this.getStack(),
    });
    return changed;
  }

  setStack(fogIds: string[], tag?: string): void {
    if (fogIds.length > 16) {
      throw new FogSettingsError(`FogSettings.setStack cannot exceed 16 entries (got ${fogIds.length})`);
    }
    for (const id of fogIds) {
      if (!id || typeof id !== 'string') {
        throw new FogSettingsError('FogSettings.setStack requires non-empty string fogIds');
      }
    }
    // Real Bedrock setStack replaces the entire managed fog stack with fogIds tagged by `tag`.
    this._entries = fogIds.map((fogId) => ({ fogId, tag }));
    this._driver._recordFog({
      tick: this._driver.system.currentTick,
      playerId: this._player.id,
      action: 'setStack',
      fogIds: [...fogIds],
      tag,
      resultingStack: this.getStack(),
    });
  }
}

export class ScreenDisplay {
  readonly isValid = true;
  private readonly _driver: BedrockRuntimeDriver;
  private readonly _player: Player;
  private readonly _hidden = new Set<HudElement>();
  private _currentTitle: string | null = null;
  private _currentSubtitle: string | null = null;
  private _currentActionBar: string | null = null;
  private readonly _titleHistory: Array<{
    tick: number;
    text: string;
    raw: RawDisplayText;
    options?: TitleDisplayOptions;
  }> = [];
  private readonly _subtitleHistory: Array<{ tick: number; text: string; raw: RawDisplayText }> = [];
  private readonly _actionBarHistory: Array<{ tick: number; text: string; raw: RawDisplayText }> = [];

  constructor(driver: BedrockRuntimeDriver, player: Player) {
    this._driver = driver;
    this._player = player;
  }

  hideAllExcept(hudElements?: HudElement[]): void {
    const keep = new Set(hudElements ?? []);
    this._hidden.clear();
    for (const el of ALL_HUD_ELEMENTS) {
      if (!keep.has(el)) this._hidden.add(el);
    }
  }

  setHudVisibility(visible: HudVisibility, hudElements?: HudElement[]): void {
    const targets = hudElements ?? [...ALL_HUD_ELEMENTS];
    for (const el of targets) {
      if (visible === HudVisibility.Hide) {
        this._hidden.add(el);
      } else {
        this._hidden.delete(el);
      }
    }
  }

  getHiddenHudElements(): HudElement[] {
    return [...this._hidden].sort((a, b) => a - b);
  }

  isForcedHidden(hudElement: HudElement): boolean {
    return this._hidden.has(hudElement);
  }

  resetHudElementsVisibility(): void {
    this._hidden.clear();
  }

  setTitle(title: RawDisplayText, options?: TitleDisplayOptions): void {
    const text = rawDisplayTextToString(title);
    this._currentTitle = text;
    this._titleHistory.push({ tick: this._driver.system.currentTick, text, raw: title, options });
    if (options?.subtitle !== undefined) {
      this.updateSubtitle(options.subtitle);
    }
  }

  updateSubtitle(subtitle: RawDisplayText): void {
    const text = rawDisplayTextToString(subtitle);
    this._currentSubtitle = text;
    this._subtitleHistory.push({ tick: this._driver.system.currentTick, text, raw: subtitle });
  }

  setActionBar(text: RawDisplayText): void {
    const normalized = rawDisplayTextToString(text);
    // Matches real Bedrock: empty string "" is silently ignored (use "§r" or " " to clear immediately).
    if (normalized === '') {
      return;
    }
    this._currentActionBar = normalized;
    this._actionBarHistory.push({ tick: this._driver.system.currentTick, text: normalized, raw: text });
  }

  /** Harness inspection snapshot */
  _getSnapshot(): HudStateSnapshot {
    return {
      playerId: this._player.id,
      hiddenElements: this.getHiddenHudElements(),
      currentTitle: this._currentTitle,
      currentSubtitle: this._currentSubtitle,
      currentActionBar: this._currentActionBar,
      titleHistory: [...this._titleHistory],
      subtitleHistory: [...this._subtitleHistory],
      actionBarHistory: [...this._actionBarHistory],
    };
  }
}

export class LocatorBar {
  readonly maxCount = 64;
  private readonly _waypoints = new Set<Waypoint>();

  get count(): number {
    return this._waypoints.size;
  }

  addWaypoint(waypoint: Waypoint): void {
    if (this._waypoints.has(waypoint)) {
      throw new LocatorBarError('Waypoint already exists', LocatorBarErrorReason.WaypointAlreadyExists);
    }
    if (this._waypoints.size >= this.maxCount) {
      throw new LocatorBarError('Waypoint limit exceeded', LocatorBarErrorReason.WaypointLimitExceeded);
    }
    this._waypoints.add(waypoint);
  }

  getAllWaypoints(): Waypoint[] {
    return [...this._waypoints];
  }

  hasWaypoint(waypoint: Waypoint): boolean {
    return this._waypoints.has(waypoint);
  }

  removeAllWaypoints(): void {
    this._waypoints.clear();
  }

  removeWaypoint(waypoint: Waypoint): void {
    if (!this._waypoints.delete(waypoint)) {
      throw new LocatorBarError('Waypoint not found', LocatorBarErrorReason.WaypointNotFound);
    }
  }
}

export class TickingAreaManager {
  readonly maxChunkCount: number;
  readonly maxSideLengthChunks: number;
  readonly maxAreas: number;
  private readonly _areas = new Map<string, TickingArea>();

  constructor(maxChunkCount = 100, maxAreas = 10, maxSideLengthChunks = maxChunkCount) {
    this.maxChunkCount = maxChunkCount;
    this.maxAreas = maxAreas;
    this.maxSideLengthChunks = maxSideLengthChunks;
  }

  get chunkCount(): number {
    let total = 0;
    for (const a of this._areas.values()) total += a.chunkCount;
    return total;
  }

  private _computeChunks(options: TickingAreaOptions): {
    chunks: number;
    cxSpan: number;
    czSpan: number;
    min: Vector3;
    max: Vector3;
    finite: boolean;
  } {
    const finite =
      Number.isFinite(options.from.x) &&
      Number.isFinite(options.from.y) &&
      Number.isFinite(options.from.z) &&
      Number.isFinite(options.to.x) &&
      Number.isFinite(options.to.y) &&
      Number.isFinite(options.to.z);
    if (!finite) {
      return {
        chunks: Infinity,
        cxSpan: Infinity,
        czSpan: Infinity,
        min: { x: 0, y: 0, z: 0 },
        max: { x: 0, y: 0, z: 0 },
        finite: false,
      };
    }
    const min: Vector3 = {
      x: Math.floor(Math.min(options.from.x, options.to.x)),
      y: Math.floor(Math.min(options.from.y, options.to.y)),
      z: Math.floor(Math.min(options.from.z, options.to.z)),
    };
    const max: Vector3 = {
      x: Math.floor(Math.max(options.from.x, options.to.x)),
      y: Math.floor(Math.max(options.from.y, options.to.y)),
      z: Math.floor(Math.max(options.from.z, options.to.z)),
    };
    const cxSpan = Math.floor(max.x / 16) - Math.floor(min.x / 16) + 1;
    const czSpan = Math.floor(max.z / 16) - Math.floor(min.z / 16) + 1;
    return { chunks: cxSpan * czSpan, cxSpan, czSpan, min, max, finite: true };
  }

  hasCapacity(options: TickingAreaOptions): boolean {
    const { chunks, cxSpan, czSpan, finite } = this._computeChunks(options);
    return (
      finite &&
      cxSpan <= this.maxSideLengthChunks &&
      czSpan <= this.maxSideLengthChunks &&
      this._areas.size < this.maxAreas &&
      chunks <= this.maxChunkCount &&
      this.chunkCount + chunks <= this.maxChunkCount
    );
  }

  async createTickingArea(identifier: string, options: TickingAreaOptions): Promise<void> {
    if (this._areas.has(identifier)) {
      throw new TickingAreaError(
        `Ticking area '${identifier}' already exists`,
        TickingAreaErrorReason.IdentifierAlreadyExists,
      );
    }
    const { chunks, cxSpan, czSpan, min, max, finite } = this._computeChunks(options);
    if (!finite || cxSpan > this.maxSideLengthChunks || czSpan > this.maxSideLengthChunks) {
      throw new TickingAreaError(
        `Ticking area '${identifier}' side length [${cxSpan}x${czSpan}] chunks exceeds max side length (${this.maxSideLengthChunks})`,
        TickingAreaErrorReason.SideLengthExceeded,
      );
    }
    if (chunks > this.maxChunkCount || this.chunkCount + chunks > this.maxChunkCount) {
      throw new TickingAreaError(
        `Ticking area '${identifier}' requires ${chunks} chunks (current=${this.chunkCount}, max=${this.maxChunkCount})`,
        TickingAreaErrorReason.OverChunkLimit,
      );
    }
    if (this._areas.size >= this.maxAreas) {
      throw new TickingAreaError(
        `Ticking area limit exceeded (${this.maxAreas} areas)`,
        TickingAreaErrorReason.OverChunkLimit,
      );
    }
    this._areas.set(identifier, {
      identifier,
      dimension: options.dimension,
      boundingBox: { min, max },
      chunkCount: chunks,
      isFullyLoaded: true,
    });
  }

  getAllTickingAreas(): TickingArea[] {
    return [...this._areas.values()];
  }

  getTickingArea(identifier: string | TickingArea): TickingArea | undefined {
    const id = typeof identifier === 'string' ? identifier : identifier.identifier;
    return this._areas.get(id);
  }

  hasTickingArea(identifier: string): boolean {
    return this._areas.has(identifier);
  }

  removeAllTickingAreas(): void {
    this._areas.clear();
  }

  removeTickingArea(identifier: string | TickingArea): void {
    const id = typeof identifier === 'string' ? identifier : identifier.identifier;
    if (!this._areas.delete(id)) {
      throw new TickingAreaError(
        `Unknown ticking area '${id}'`,
        TickingAreaErrorReason.UnknownIdentifier,
      );
    }
  }
}

export class InputInfo {
  private _lastInputModeUsed: InputMode;
  private _touchOnlyAffectsHotbar = false;
  private _movementVector: Vector2 = { x: 0, y: 0 };
  private readonly _buttons = new Map<InputButton, ButtonState>([
    [InputButton.Jump, ButtonState.Released],
    [InputButton.Sneak, ButtonState.Released],
  ]);

  constructor(initialMode: InputMode = InputMode.KeyboardAndMouse) {
    this._lastInputModeUsed = initialMode;
  }

  get lastInputModeUsed(): InputMode {
    return this._lastInputModeUsed;
  }
  get touchOnlyAffectsHotbar(): boolean {
    return this._touchOnlyAffectsHotbar;
  }
  getButtonState(button: InputButton): ButtonState {
    return this._buttons.get(button) ?? ButtonState.Released;
  }
  getMovementVector(): Vector2 {
    return { x: this._movementVector.x, y: this._movementVector.y };
  }

  /** @internal simulator mutators */
  _setMovementVector(x: number, y: number): void {
    this._movementVector = { x, y };
  }
  _setButtonState(button: InputButton, state: ButtonState): void {
    this._buttons.set(button, state);
  }
  _setInputMode(mode: InputMode): void {
    this._lastInputModeUsed = mode;
  }
}

export class PlayerInputPermissions {
  private readonly _enabled = new Map<InputPermissionCategory, boolean>();
  private readonly _driver?: BedrockRuntimeDriver;
  private readonly _player?: Player;

  constructor(driver?: BedrockRuntimeDriver, player?: Player) {
    this._driver = driver;
    this._player = player;
  }

  isPermissionCategoryEnabled(permissionCategory: InputPermissionCategory): boolean {
    return this._enabled.get(permissionCategory) ?? true;
  }

  setPermissionCategory(permissionCategory: InputPermissionCategory, isEnabled: boolean): void {
    const prev = this.isPermissionCategoryEnabled(permissionCategory);
    this._enabled.set(permissionCategory, isEnabled);
    if (prev !== isEnabled && this._driver && this._player) {
      this._driver.world.afterEvents.playerInputPermissionCategoryChange.emit({
        category: permissionCategory,
        enabled: isEnabled,
        player: this._player,
      });
    }
  }
}

export class Camera {
  readonly isValid = true;
  private readonly _driver: BedrockRuntimeDriver;
  private readonly _player: Player;
  private _activePreset = 'minecraft:first_person';
  private _defaultPreset = 'minecraft:first_person';
  private _activeFov: number | undefined = undefined;
  private _isShaking = false;
  private _activeShakes: Array<{
    shakeType: CameraShakeType;
    intensity: number;
    remainingTicks: number;
  }> = [];
  private _attachedTo: CameraAttachOptions | undefined = undefined;
  private _activeAnimation: {
    spline: CatmullRomSpline | LinearSpline;
    options: AnimationOptions;
    remainingTicks: number;
  } | null = null;
  private _activeFade: { options?: CameraFadeOptions; remainingTicks: number } | null = null;

  constructor(driver: BedrockRuntimeDriver, player: Player) {
    this._driver = driver;
    this._player = player;
  }

  get activePreset(): string {
    return this._activePreset;
  }
  get defaultPreset(): string {
    return this._defaultPreset;
  }
  get activeFov(): number | undefined {
    return this._activeFov;
  }
  get isShaking(): boolean {
    return this._isShaking;
  }
  get isAnimating(): boolean {
    return this._activeAnimation !== null;
  }
  get isFading(): boolean {
    return this._activeFade !== null;
  }
  get attachedTo(): CameraAttachOptions | undefined {
    return this._attachedTo;
  }

  setCamera(cameraPreset: string, setOptions?: CameraSetOptions): void {
    this._activePreset = cameraPreset;
    this._driver._recordCamera({
      tick: this._driver.system.currentTick,
      playerId: this._player.id,
      action: 'setCamera',
      preset: cameraPreset,
      payload: setOptions,
    });
  }

  setDefaultCamera(cameraPreset: string, easeOptions?: EaseOptions): void {
    this._defaultPreset = cameraPreset;
    this._activePreset = cameraPreset;
    this._driver._recordCamera({
      tick: this._driver.system.currentTick,
      playerId: this._player.id,
      action: 'setDefaultCamera',
      preset: cameraPreset,
      payload: easeOptions,
    });
  }

  clear(): void {
    this._activePreset = this._defaultPreset;
    this._activeAnimation = null;
    this._activeFade = null;
    this._activeFov = undefined;
    this._activeShakes = [];
    this._isShaking = false;
    this._attachedTo = undefined;
    this._driver._recordCamera({
      tick: this._driver.system.currentTick,
      playerId: this._player.id,
      action: 'clear',
      preset: this._activePreset,
    });
  }

  fade(fadeCameraOptions?: CameraFadeOptions): void {
    if (fadeCameraOptions?.fadeColor) {
      const { red, green, blue } = fadeCameraOptions.fadeColor;
      for (const [ch, val] of [
        ['red', red],
        ['green', green],
        ['blue', blue],
      ] as const) {
        if (typeof val !== 'number' || !Number.isFinite(val) || val < 0 || val > 1) {
          throw new RangeError(`Camera.fade fadeColor.${ch} must be in [0.0, 1.0], got ${val}`);
        }
      }
    }
    if (fadeCameraOptions?.fadeTime) {
      const { fadeInTime, holdTime, fadeOutTime } = fadeCameraOptions.fadeTime;
      for (const [k, val] of [
        ['fadeInTime', fadeInTime],
        ['holdTime', holdTime],
        ['fadeOutTime', fadeOutTime],
      ] as const) {
        if (typeof val !== 'number' || !Number.isFinite(val) || val < 0 || val > 10) {
          throw new RangeError(`Camera.fade fadeTime.${k} must be in [0, 10] seconds, got ${val}`);
        }
      }
      const rawFadeTicks = (fadeInTime + holdTime + fadeOutTime) * TicksPerSecond;
      const totalTicks = rawFadeTicks <= 0 ? 0 : Math.ceil(rawFadeTicks - TICK_EPSILON);
      this._activeFade = totalTicks > 0 ? { options: fadeCameraOptions, remainingTicks: totalTicks } : null;
    } else {
      this._activeFade = { options: fadeCameraOptions, remainingTicks: TicksPerSecond };
    }
    this._driver._recordCamera({
      tick: this._driver.system.currentTick,
      playerId: this._player.id,
      action: 'fade',
      payload: fadeCameraOptions,
    });
  }

  playAnimation(splineType: CatmullRomSpline | LinearSpline, cameraAnimationOptions: AnimationOptions): void {
    if (
      !Number.isFinite(cameraAnimationOptions.totalTimeSeconds) ||
      cameraAnimationOptions.totalTimeSeconds <= 0
    ) {
      throw new RangeError(
        `Camera.playAnimation totalTimeSeconds must be > 0, got ${cameraAnimationOptions.totalTimeSeconds}`,
      );
    }
    const rawAnimTicks = cameraAnimationOptions.totalTimeSeconds * TicksPerSecond;
    const ticks = Math.max(1, Math.ceil(rawAnimTicks - TICK_EPSILON));
    this._activeAnimation = {
      spline: splineType,
      options: cameraAnimationOptions,
      remainingTicks: ticks,
    };
    this._driver._recordCamera({
      tick: this._driver.system.currentTick,
      playerId: this._player.id,
      action: 'playAnimation',
      preset: this._activePreset,
      payload: {
        splineKind: splineType instanceof CatmullRomSpline ? 'CatmullRomSpline' : 'LinearSpline',
        controlPoints: splineType.controlPoints.map((p) => ({ ...p })),
        options: cameraAnimationOptions,
      },
    });
  }

  addShake(shakeCameraOptions: CameraShakeOptions): void {
    if (!Number.isFinite(shakeCameraOptions.duration) || shakeCameraOptions.duration < 0) {
      throw new RangeError(`Camera.addShake duration must be >= 0, got ${shakeCameraOptions.duration}`);
    }
    if (
      !Number.isFinite(shakeCameraOptions.intensity) ||
      shakeCameraOptions.intensity < 0 ||
      shakeCameraOptions.intensity > 4
    ) {
      throw new RangeError(
        `Camera.addShake intensity must be in [0, 4], got ${shakeCameraOptions.intensity}`,
      );
    }
    const rawShakeTicks = shakeCameraOptions.duration * TicksPerSecond;
    const shakeTicks = rawShakeTicks <= 0 ? 0 : Math.ceil(rawShakeTicks - TICK_EPSILON);
    if (shakeTicks > 0) {
      // Queue concurrently so Positional + Rotational shakes coexist instead of overwriting each other.
      this._activeShakes.push({
        shakeType: shakeCameraOptions.type ?? CameraShakeType.Positional,
        intensity: shakeCameraOptions.intensity,
        remainingTicks: shakeTicks,
      });
      this._isShaking = true;
    }
    this._driver._recordCamera({
      tick: this._driver.system.currentTick,
      playerId: this._player.id,
      action: 'addShake',
      payload: shakeCameraOptions,
    });
  }

  stopShaking(): void {
    this._activeShakes = [];
    this._isShaking = false;
    this._driver._recordCamera({
      tick: this._driver.system.currentTick,
      playerId: this._player.id,
      action: 'stopShaking',
    });
  }

  setFov(fovCameraOptions?: CameraFovOptions): void {
    if (fovCameraOptions?.fov !== undefined) {
      if (!Number.isFinite(fovCameraOptions.fov) || fovCameraOptions.fov <= 0 || fovCameraOptions.fov >= 180) {
        throw new RangeError(`Camera.setFov fov must be in (0, 180), got ${fovCameraOptions.fov}`);
      }
    }
    this._activeFov = fovCameraOptions?.fov;
    this._driver._recordCamera({
      tick: this._driver.system.currentTick,
      playerId: this._player.id,
      action: 'setFov',
      payload: fovCameraOptions,
    });
  }

  attachToEntity(attachCameraOptions?: CameraAttachOptions): void {
    this._attachedTo = attachCameraOptions;
    this._driver._recordCamera({
      tick: this._driver.system.currentTick,
      playerId: this._player.id,
      action: 'attachToEntity',
      payload: attachCameraOptions
        ? { entityId: attachCameraOptions.entity.id, locator: attachCameraOptions.locator }
        : undefined,
    });
  }

  /** @internal resets camera state on player rejoin per Bedrock 1.26.60 spec */
  _resetOnRejoin(): void {
    this._activePreset = 'minecraft:first_person';
    this._defaultPreset = 'minecraft:first_person';
    this._activeFov = undefined;
    this._activeShakes = [];
    this._isShaking = false;
    this._attachedTo = undefined;
    this._activeAnimation = null;
    this._activeFade = null;
  }

  /** @internal */
  _tick(): void {
    if (this._activeAnimation) {
      this._activeAnimation.remainingTicks--;
      if (this._activeAnimation.remainingTicks <= 0) this._activeAnimation = null;
    }
    if (this._activeFade) {
      this._activeFade.remainingTicks--;
      if (this._activeFade.remainingTicks <= 0) this._activeFade = null;
    }
    if (this._activeShakes.length > 0) {
      for (const s of this._activeShakes) {
        s.remainingTicks--;
      }
      this._activeShakes = this._activeShakes.filter((s) => s.remainingTicks > 0);
      this._isShaking = this._activeShakes.length > 0;
    }
  }
}

export class Block {
  readonly dimension: Dimension;
  readonly x: number;
  readonly y: number;
  readonly z: number;

  constructor(dimension: Dimension, x: number, y: number, z: number) {
    this.dimension = dimension;
    this.x = Math.floor(x);
    this.y = Math.floor(y);
    this.z = Math.floor(z);
  }

  get isValid(): boolean {
    return true;
  }
  get location(): Vector3 {
    return { x: this.x, y: this.y, z: this.z };
  }
  get permutation(): BlockPermutation {
    return this.dimension._getPermutationAt(this.x, this.y, this.z);
  }
  get type(): BlockType {
    return this.permutation.type;
  }
  get typeId(): string {
    return this.permutation.type.id;
  }
  get localizationKey(): string {
    return this.permutation.localizationKey;
  }
  get isAir(): boolean {
    return this.typeId === 'minecraft:air';
  }
  get isLiquid(): boolean {
    return this.typeId === 'minecraft:water' || this.typeId === 'minecraft:lava' || this.typeId.includes('water');
  }
  get isWaterlogged(): boolean {
    return Boolean(this.permutation.getState('waterlogged'));
  }

  setType(blockType: BlockType | string): void {
    const id = typeof blockType === 'string' ? blockType : blockType.id;
    this.dimension.setBlockType(this.location, id);
  }
  setPermutation(permutation: BlockPermutation): void {
    this.dimension.setBlockPermutation(this.location, permutation);
  }
  setWaterlogged(isWaterlogged: boolean): void {
    this.setPermutation(this.permutation.withState('waterlogged', isWaterlogged));
  }
  matches(blockName: string, states?: Record<string, boolean | number | string>): boolean {
    return this.permutation.matches(blockName, states);
  }
  above(steps = 1): Block | undefined {
    return this.dimension.getBlock({ x: this.x, y: this.y + steps, z: this.z });
  }
  below(steps = 1): Block | undefined {
    return this.dimension.getBlock({ x: this.x, y: this.y - steps, z: this.z });
  }
  north(steps = 1): Block | undefined {
    return this.dimension.getBlock({ x: this.x, y: this.y, z: this.z - steps });
  }
  south(steps = 1): Block | undefined {
    return this.dimension.getBlock({ x: this.x, y: this.y, z: this.z + steps });
  }
  east(steps = 1): Block | undefined {
    return this.dimension.getBlock({ x: this.x + steps, y: this.y, z: this.z });
  }
  west(steps = 1): Block | undefined {
    return this.dimension.getBlock({ x: this.x - steps, y: this.y, z: this.z });
  }
  offset(offset: Vector3): Block | undefined {
    return this.dimension.getBlock({ x: this.x + offset.x, y: this.y + offset.y, z: this.z + offset.z });
  }
  center(): Vector3 {
    return { x: this.x + 0.5, y: this.y + 0.5, z: this.z + 0.5 };
  }
  bottomCenter(): Vector3 {
    return { x: this.x + 0.5, y: this.y, z: this.z + 0.5 };
  }
  getLightLevel(): number {
    return this.dimension.getLightLevel(this.location);
  }
  getSkyLightLevel(): number {
    return this.dimension.getSkyLightLevel(this.location);
  }
  getTags(): string[] {
    return this.permutation.getTags();
  }
  hasTag(tag: string): boolean {
    return this.permutation.hasTag(tag);
  }
  getItemStack(amount = 1): ItemStack {
    return this.permutation.getItemStack(amount);
  }
}

export class EntityHealthComponent {
  readonly typeId = EntityComponentTypes.Health;
  currentValue: number;
  readonly effectiveMax: number;
  readonly effectiveMin = 0;
  readonly defaultValue: number;
  constructor(max = 20) {
    this.defaultValue = max;
    this.effectiveMax = max;
    this.currentValue = max;
  }
  setCurrentValue(val: number): void {
    this.currentValue = Math.max(this.effectiveMin, Math.min(this.effectiveMax, val));
  }
  resetToMaxValue(): void {
    this.currentValue = this.effectiveMax;
  }
}

export class EntityInventoryComponent {
  readonly typeId = EntityComponentTypes.Inventory;
  readonly container: Container;
  readonly inventorySize: number;
  constructor(size = 36) {
    this.inventorySize = size;
    this.container = new Container(size);
  }
}

export class EntityEquippableComponent {
  readonly typeId = EntityComponentTypes.Equippable;
  private readonly _slots = new Map<EquipmentSlot, ItemStack | undefined>();
  getEquipment(slot: EquipmentSlot): ItemStack | undefined {
    return this._slots.get(slot);
  }
  setEquipment(slot: EquipmentSlot, itemStack?: ItemStack): boolean {
    this._slots.set(slot, itemStack);
    return true;
  }
}

export class Entity {
  readonly id: string;
  readonly typeId: string;
  readonly localizationKey: string;
  protected _dimension: Dimension;
  protected _driver: BedrockRuntimeDriver;
  protected _location: Vector3;
  protected _rotation: Vector2 = { x: 0, y: 0 };
  protected _velocity: Vector3 = { x: 0, y: 0, z: 0 };
  protected _isValid = true;
  isClimbing = false;
  isFalling = false;
  isInWater = false;
  isOnGround = true;
  isSleeping = false;
  isSneaking = false;
  isSprinting = false;
  isSwimming = false;
  nameTag = '';
  nameplateDepthTested = true;
  nameplateRenderDistance = 64;

  private readonly _properties = new Map<string, boolean | number | string>();
  private readonly _dynamicProperties = new Map<string, boolean | number | string | Vector3>();
  private readonly _tags = new Set<string>();
  private readonly _effects = new Map<string, { typeId: string; duration: number; amplifier: number }>();
  private readonly _playedAnimations: Array<{ tick: number; name: string; options?: PlayAnimationOptions }> = [];
  private readonly _triggeredEvents: Array<{ tick: number; eventName: string }> = [];
  protected readonly _components = new Map<string, unknown>();

  constructor(
    driver: BedrockRuntimeDriver,
    dimension: Dimension,
    typeId: string,
    location: Vector3,
    id?: string,
  ) {
    this._driver = driver;
    this._dimension = dimension;
    this.typeId = typeId.includes(':') ? typeId : `minecraft:${typeId}`;
    this.localizationKey = `entity.${this.typeId}.name`;
    this.id = id ?? `ent_${driver._nextId()}`;
    this._location = { x: location.x, y: location.y, z: location.z };
    this._components.set(EntityComponentTypes.Health, new EntityHealthComponent(20));
    this._components.set(EntityComponentTypes.Inventory, new EntityInventoryComponent(36));
    this._components.set(EntityComponentTypes.Equippable, new EntityEquippableComponent());
  }

  get dimension(): Dimension {
    return this._dimension;
  }
  get isValid(): boolean {
    return this._isValid;
  }
  get location(): Vector3 {
    return { ...this._location };
  }
  get playedAnimations(): ReadonlyArray<{ tick: number; name: string; options?: PlayAnimationOptions }> {
    return this._playedAnimations;
  }
  get triggeredEvents(): ReadonlyArray<{ tick: number; eventName: string }> {
    return this._triggeredEvents;
  }

  getRotation(): Vector2 {
    return { x: this._rotation.x, y: this._rotation.y };
  }

  setRotation(rotation: Vector2): void {
    this._rotation = { x: rotation.x, y: rotation.y };
  }

  getHeadLocation(): Vector3 {
    const eyeHeight = this.typeId === 'minecraft:player' ? 1.62 : 1.0;
    return { x: this._location.x, y: this._location.y + eyeHeight, z: this._location.z };
  }

  getViewDirection(): Vector3 {
    const pitchRad = (this._rotation.x * Math.PI) / 180;
    const yawRad = (this._rotation.y * Math.PI) / 180;
    return {
      x: -Math.sin(yawRad) * Math.cos(pitchRad),
      y: -Math.sin(pitchRad),
      z: Math.cos(yawRad) * Math.cos(pitchRad),
    };
  }

  lookAt(targetLocation: Vector3): void {
    const head = this.getHeadLocation();
    const dx = targetLocation.x - head.x;
    const dy = targetLocation.y - head.y;
    const dz = targetLocation.z - head.z;
    const horiz = Math.hypot(dx, dz);
    const yawDeg = (Math.atan2(-dx, dz) * 180) / Math.PI;
    const pitchDeg = (Math.atan2(-dy, horiz) * 180) / Math.PI;
    this._rotation = { x: pitchDeg, y: yawDeg };
  }

  teleport(location: Vector3, teleportOptions?: TeleportOptions): void {
    if (teleportOptions?.dimension && teleportOptions.dimension !== this._dimension) {
      this._dimension._unregisterEntity(this);
      this._dimension = teleportOptions.dimension;
      this._dimension._registerEntity(this);
    }
    this._location = { x: location.x, y: location.y, z: location.z };
    if (teleportOptions?.rotation) {
      this._rotation = { x: teleportOptions.rotation.x, y: teleportOptions.rotation.y };
    } else if (teleportOptions?.facingLocation) {
      this.lookAt(teleportOptions.facingLocation);
    }
    if (!teleportOptions?.keepVelocity) {
      this._velocity = { x: 0, y: 0, z: 0 };
    }
  }

  tryTeleport(location: Vector3, teleportOptions?: TeleportOptions): boolean {
    this.teleport(location, teleportOptions);
    return true;
  }

  getVelocity(): Vector3 {
    return { ...this._velocity };
  }
  clearVelocity(): void {
    this._velocity = { x: 0, y: 0, z: 0 };
  }
  applyImpulse(vector: Vector3): void {
    this._velocity = {
      x: this._velocity.x + vector.x,
      y: this._velocity.y + vector.y,
      z: this._velocity.z + vector.z,
    };
  }
  applyKnockback(horizontalForce: VectorXZ, verticalStrength: number): void {
    this._velocity = {
      x: this._velocity.x + horizontalForce.x,
      y: this._velocity.y + verticalStrength,
      z: this._velocity.z + horizontalForce.z,
    };
  }

  getAABB(): AABB {
    const halfW = this.typeId === 'minecraft:player' ? 0.3 : 0.45;
    const halfH = this.typeId === 'minecraft:player' ? 0.9 : 0.9;
    return {
      center: { x: this._location.x, y: this._location.y + halfH, z: this._location.z },
      extent: { x: halfW, y: halfH, z: halfW },
    };
  }

  getEntitiesFromViewDirection(options?: EntityRaycastOptions): EntityRaycastHit[] {
    return this._dimension
      .getEntitiesFromRay(this.getHeadLocation(), this.getViewDirection(), options)
      .filter((hit) => hit.entity.id !== this.id);
  }

  getBlockFromViewDirection(options?: BlockRaycastOptions): BlockRaycastHit | undefined {
    return this._dimension.getBlockFromRay(this.getHeadLocation(), this.getViewDirection(), options);
  }

  getBlockStandingOn(): Block | undefined {
    return this._dimension.getBlock({
      x: Math.floor(this._location.x),
      y: Math.floor(this._location.y - 0.1),
      z: Math.floor(this._location.z),
    });
  }

  getProperty(identifier: string): boolean | number | string | undefined {
    return this._properties.get(identifier);
  }
  setProperty(identifier: string, value: boolean | number | string): void {
    this._properties.set(identifier, value);
  }
  resetProperty(identifier: string): boolean | number | string {
    const prev = this._properties.get(identifier);
    this._properties.delete(identifier);
    return prev ?? false;
  }

  playAnimation(animationName: string, options?: PlayAnimationOptions): void {
    this._playedAnimations.push({
      tick: this._driver.system.currentTick,
      name: animationName,
      options,
    });
  }

  triggerEvent(eventName: string): void {
    this._triggeredEvents.push({ tick: this._driver.system.currentTick, eventName });
  }

  addTag(tag: string): boolean {
    if (this._tags.has(tag)) return false;
    this._tags.add(tag);
    return true;
  }
  removeTag(tag: string): boolean {
    return this._tags.delete(tag);
  }
  hasTag(tag: string): boolean {
    return this._tags.has(tag);
  }
  getTags(): string[] {
    return [...this._tags];
  }

  applyDamage(
    amount: number,
    options?: { cause?: EntityDamageCause; damagingEntity?: Entity; damagingProjectile?: Entity },
  ): boolean {
    const res = this._driver.hurtEntity(this, amount, {
      cause: options?.cause ?? EntityDamageCause.none,
      damagingEntity: options?.damagingEntity,
      damagingProjectile: options?.damagingProjectile,
    });
    return !res.canceled;
  }

  kill(): boolean {
    const health = this._components.get(EntityComponentTypes.Health) as EntityHealthComponent | undefined;
    if (health) health.setCurrentValue(0);
    this._driver.world.afterEvents.entityDie.emit({
      deadEntity: this,
      damageSource: { cause: EntityDamageCause.override },
    });
    if (!(this instanceof Player)) {
      this.remove();
    }
    return true;
  }

  remove(): void {
    this._isValid = false;
    this._dimension._unregisterEntity(this);
  }

  addEffect(effectType: string | { getName(): string }, duration: number, options?: { amplifier?: number }): void {
    const id = typeof effectType === 'string' ? effectType : effectType.getName();
    this._effects.set(id, { typeId: id, duration, amplifier: options?.amplifier ?? 0 });
  }
  getEffect(effectType: string | { getName(): string }): { typeId: string; duration: number; amplifier: number } | undefined {
    const id = typeof effectType === 'string' ? effectType : effectType.getName();
    return this._effects.get(id);
  }
  getEffects(): Array<{ typeId: string; duration: number; amplifier: number }> {
    return [...this._effects.values()];
  }
  removeEffect(effectType: string | { getName(): string }): boolean {
    const id = typeof effectType === 'string' ? effectType : effectType.getName();
    return this._effects.delete(id);
  }

  getComponent(componentId: string): unknown {
    return this._components.get(componentId);
  }
  getComponents(): unknown[] {
    return [...this._components.values()];
  }
  hasComponent(componentId: string): boolean {
    return this._components.has(componentId);
  }

  matches(options: EntityQueryOptions): boolean {
    return matchesEntityFilter(this, options);
  }

  runCommand(commandString: string): CommandResult {
    return this._driver._executeCommand('entity', this.id, commandString);
  }

  getDynamicProperty(identifier: string): boolean | number | string | Vector3 | undefined {
    return this._dynamicProperties.get(identifier);
  }
  setDynamicProperty(identifier: string, value?: boolean | number | string | Vector3): void {
    if (value === undefined) this._dynamicProperties.delete(identifier);
    else this._dynamicProperties.set(identifier, value);
  }
  setDynamicProperties(values: Record<string, boolean | number | string | Vector3 | undefined>): void {
    for (const [k, v] of Object.entries(values)) this.setDynamicProperty(k, v);
  }
  getDynamicPropertyIds(): string[] {
    return [...this._dynamicProperties.keys()];
  }
  getDynamicPropertyTotalByteCount(): number {
    let bytes = 0;
    for (const [k, v] of this._dynamicProperties.entries()) {
      bytes += k.length + JSON.stringify(v).length;
    }
    return bytes;
  }
  clearDynamicProperties(): void {
    this._dynamicProperties.clear();
  }
}

export class Player extends Entity {
  readonly name: string;
  readonly camera: Camera;
  readonly fogSettings: FogSettings;
  readonly onScreenDisplay: ScreenDisplay;
  readonly locatorBar: LocatorBar;
  readonly inputInfo: InputInfo;
  readonly inputPermissions: PlayerInputPermissions;
  readonly clientSystemInfo = { maxRenderDistance: 16, memoryTier: 4, platformType: 'Desktop' };
  readonly playerPermissionLevel = PlayerPermissionLevel.Operator;
  commandPermissionLevel = CommandPermissionLevel.Owner;
  selectedSlotIndex = 0;
  isEmoting = false;
  isFlying = false;
  isGliding = false;
  isJumping = false;
  level = 0;
  xpEarnedAtCurrentLevel = 0;
  totalXpNeededForNextLevel = 7;

  private _graphicsMode: GraphicsMode;
  private _controlScheme = ControlScheme.CameraRelative;
  private _gameMode = GameMode.Adventure;
  private _spawnPoint: DimensionLocation | undefined = undefined;
  private readonly _cooldowns = new Map<string, number>();
  private readonly _messages: Array<{ tick: number; text: string; raw: RawDisplayText }> = [];
  private readonly _musicHistory: Array<{ tick: number; action: 'play' | 'queue' | 'stop'; trackId?: string; options?: MusicOptions }> = [];

  constructor(
    driver: BedrockRuntimeDriver,
    dimension: Dimension,
    opts?: {
      id?: string;
      name?: string;
      location?: Vector3;
      rotation?: Vector2;
      graphicsMode?: GraphicsMode;
      inputMode?: InputMode;
    },
  ) {
    super(driver, dimension, 'minecraft:player', opts?.location ?? { x: 0.5, y: 100.0, z: 0.5 }, opts?.id);
    this.name = opts?.name ?? 'Player1';
    this.nameTag = this.name;
    if (opts?.rotation) this._rotation = { ...opts.rotation };
    this._graphicsMode = opts?.graphicsMode ?? GraphicsMode.Fancy;
    this.camera = new Camera(driver, this);
    this.fogSettings = new FogSettings(driver, this);
    this.onScreenDisplay = new ScreenDisplay(driver, this);
    this.locatorBar = new LocatorBar();
    this.inputInfo = new InputInfo(opts?.inputMode ?? InputMode.KeyboardAndMouse);
    this.inputPermissions = new PlayerInputPermissions(driver, this);
  }

  get graphicsMode(): GraphicsMode {
    return this._graphicsMode;
  }
  /** Harness helper to switch Vibrant Visuals / Deferred mode for F16 tests */
  _setGraphicsMode(mode: GraphicsMode): void {
    this._graphicsMode = mode;
  }

  get receivedMessages(): ReadonlyArray<{ tick: number; text: string; raw: RawDisplayText }> {
    return this._messages;
  }
  get musicHistory(): ReadonlyArray<{ tick: number; action: 'play' | 'queue' | 'stop'; trackId?: string; options?: MusicOptions }> {
    return this._musicHistory;
  }

  playSound(soundId: SoundDefinition | string, soundOptions?: PlayerSoundOptions): SoundInstance {
    const id = typeof soundId === 'string' ? soundId : soundId.soundEventId;
    const passedDuration = typeof soundId === 'string' ? undefined : soundId.durationInfo?.duration;
    const regDef = this._driver.world.soundDefinitionRegistry._get(id);
    const instance = new SoundInstance(this._driver, id, this, {
      volume: soundOptions?.volume,
      pitch: soundOptions?.pitch,
      loopCount: soundOptions?.loopCount,
      duration: passedDuration ?? regDef?.durationInfo?.duration,
    });
    this._driver._recordSound({
      tick: this._driver.system.currentTick,
      id: instance.id,
      soundEventId: id,
      scope: 'player',
      recipientPlayerId: this.id,
      location: soundOptions?.location ? { ...soundOptions.location } : this.location,
      baseVolume: instance.baseVolume,
      pitch: instance.currentPitch,
      loopCount: instance.loopCount,
      instance,
    });
    return instance;
  }

  playMusic(trackId: string, musicOptions?: MusicOptions): void {
    this._musicHistory.push({
      tick: this._driver.system.currentTick,
      action: 'play',
      trackId,
      options: musicOptions,
    });
  }
  queueMusic(trackId: string, musicOptions?: MusicOptions): void {
    this._musicHistory.push({
      tick: this._driver.system.currentTick,
      action: 'queue',
      trackId,
      options: musicOptions,
    });
  }
  stopMusic(): void {
    this._musicHistory.push({ tick: this._driver.system.currentTick, action: 'stop' });
  }

  spawnParticle(effectName: string, location: Vector3, molangVariables?: MolangVariableMap): void {
    this._driver._recordParticle({
      tick: this._driver.system.currentTick,
      effectName,
      location: { ...location },
      scope: 'player',
      playerId: this.id,
      molang: molangVariables ? molangVariables.toRecord() : {},
    });
  }

  setPropertyOverrideForEntity(
    targetEntity: Entity,
    identifier: string,
    value: boolean | number | string,
  ): void {
    this._driver._setPropertyOverride(this.id, targetEntity.id, identifier, value);
  }
  removePropertyOverrideForEntity(targetEntity: Entity, identifier: string): void {
    this._driver._removePropertyOverride(this.id, targetEntity.id, identifier);
  }
  clearPropertyOverridesForEntity(targetEntity: Entity | string): void {
    const id = typeof targetEntity === 'string' ? targetEntity : targetEntity.id;
    this._driver._clearPropertyOverrides(this.id, id);
  }

  getControlScheme(): ControlScheme {
    return this._controlScheme;
  }
  setControlScheme(controlScheme?: ControlScheme): void {
    this._controlScheme = controlScheme ?? ControlScheme.CameraRelative;
  }

  getGameMode(): GameMode {
    return this._gameMode;
  }
  setGameMode(gameMode?: GameMode): void {
    this._gameMode = gameMode ?? GameMode.Survival;
  }

  sendMessage(message: RawDisplayText): void {
    this._messages.push({
      tick: this._driver.system.currentTick,
      text: rawDisplayTextToString(message),
      raw: message,
    });
  }

  getSpawnPoint(): DimensionLocation | undefined {
    return this._spawnPoint;
  }
  setSpawnPoint(spawnPoint?: DimensionLocation): void {
    this._spawnPoint = spawnPoint;
  }

  addExperience(amount: number): number {
    this.xpEarnedAtCurrentLevel = Math.max(0, this.xpEarnedAtCurrentLevel + amount);
    return this.xpEarnedAtCurrentLevel;
  }
  addLevels(amount: number): number {
    this.level = Math.max(0, this.level + amount);
    return this.level;
  }
  getTotalXp(): number {
    return this.level * 10 + this.xpEarnedAtCurrentLevel;
  }
  resetLevel(): void {
    this.level = 0;
    this.xpEarnedAtCurrentLevel = 0;
  }

  getItemCooldown(cooldownCategory: string): number {
    const endTick = this._cooldowns.get(cooldownCategory) ?? 0;
    return Math.max(0, endTick - this._driver.system.currentTick);
  }
  startItemCooldown(cooldownCategory: string, tickDuration: number): void {
    this._cooldowns.set(cooldownCategory, this._driver.system.currentTick + tickDuration);
  }
}

export class Dimension {
  readonly id: string;
  readonly localizationKey: string;
  readonly heightRange = { min: -64, max: 320 };
  private readonly _driver: BedrockRuntimeDriver;
  private readonly _blocks = new Map<string, BlockPermutation>();
  private readonly _entities = new Map<string, Entity>();
  private _biome: BiomeType;

  constructor(driver: BedrockRuntimeDriver, id: string) {
    this._driver = driver;
    this.id = normalizeDimensionId(id);
    this.localizationKey = `dimension.${this.id}`;
    this._biome = new BiomeType('minecraft:plains', ['overworld']);
  }

  /** @internal */
  _getPermutationAt(x: number, y: number, z: number): BlockPermutation {
    return this._blocks.get(blockKey(x, y, z)) ?? BlockPermutation.resolve('minecraft:air');
  }

  /** @internal */
  _registerEntity(entity: Entity): void {
    this._entities.set(entity.id, entity);
  }

  /** @internal */
  _unregisterEntity(entity: Entity): void {
    this._entities.delete(entity.id);
  }

  getBlock(location: Vector3): Block | undefined {
    const y = Math.floor(location.y);
    if (y < this.heightRange.min || y > this.heightRange.max) return undefined;
    return new Block(this, Math.floor(location.x), y, Math.floor(location.z));
  }

  setBlockType(location: Vector3, blockType: BlockType | string): void {
    const id = typeof blockType === 'string' ? blockType : blockType.id;
    this.setBlockPermutation(location, BlockPermutation.resolve(id));
  }

  setBlockPermutation(location: Vector3, permutation: BlockPermutation): void {
    const key = blockKey(Math.floor(location.x), Math.floor(location.y), Math.floor(location.z));
    if (permutation.type.id === 'minecraft:air') {
      this._blocks.delete(key);
    } else {
      this._blocks.set(key, permutation);
    }
  }

  fillBlocks(
    volume: BlockVolumeBase,
    block: BlockPermutation | BlockType | string,
    options?: BlockFillOptions,
  ): ListBlockVolume {
    const perm =
      block instanceof BlockPermutation
        ? block
        : BlockPermutation.resolve(typeof block === 'string' ? block : block.id);
    if (volume.getCapacity() > 32768) {
      throw new RangeError(
        `Dimension.fillBlocks exceeds Bedrock 32,768-block limit (got ${volume.getCapacity()})`,
      );
    }
    const modified: Vector3[] = [];
    for (const loc of volume.getBlockLocationIterator()) {
      if (options?.blockFilter) {
        const cur = this._getPermutationAt(loc.x, loc.y, loc.z);
        if (!matchesBlockFilter(cur, options.blockFilter)) continue;
      }
      this.setBlockPermutation(loc, perm);
      modified.push(loc);
    }
    return new ListBlockVolume(modified);
  }

  getBlocks(volume: BlockVolumeBase, options: BlockFilter): ListBlockVolume {
    const matched: Vector3[] = [];
    for (const loc of volume.getBlockLocationIterator()) {
      if (matchesBlockFilter(this._getPermutationAt(loc.x, loc.y, loc.z), options)) {
        matched.push(loc);
      }
    }
    return new ListBlockVolume(matched);
  }

  containsBlock(volume: BlockVolumeBase, filter: BlockFilter): boolean {
    for (const loc of volume.getBlockLocationIterator()) {
      if (matchesBlockFilter(this._getPermutationAt(loc.x, loc.y, loc.z), filter)) return true;
    }
    return false;
  }

  cloneBlocks(
    beginLocation: Vector3,
    endLocation: Vector3,
    destination: Vector3,
    _cloneMode?: string,
    filter?: BlockFilter,
  ): void {
    const vol = new BlockVolume(beginLocation, endLocation);
    const min = vol.getMin();
    const destMin = { x: Math.floor(destination.x), y: Math.floor(destination.y), z: Math.floor(destination.z) };
    const snapshot: Array<{ dx: number; dy: number; dz: number; perm: BlockPermutation }> = [];
    for (const loc of vol.getBlockLocationIterator()) {
      const perm = this._getPermutationAt(loc.x, loc.y, loc.z);
      if (filter && !matchesBlockFilter(perm, filter)) continue;
      snapshot.push({ dx: loc.x - min.x, dy: loc.y - min.y, dz: loc.z - min.z, perm });
    }
    for (const item of snapshot) {
      this.setBlockPermutation(
        { x: destMin.x + item.dx, y: destMin.y + item.dy, z: destMin.z + item.dz },
        item.perm,
      );
    }
  }

  getBlockAbove(location: Vector3, options?: BlockRaycastOptions): Block | undefined {
    const hit = this.getBlockFromRay(location, { x: 0, y: 1, z: 0 }, options);
    return hit?.block;
  }

  getBlockBelow(location: Vector3, options?: BlockRaycastOptions): Block | undefined {
    const hit = this.getBlockFromRay(location, { x: 0, y: -1, z: 0 }, options);
    return hit?.block;
  }

  getTopmostBlock(locationXZ: VectorXZ, minHeight?: number): Block | undefined {
    const bx = Math.floor(locationXZ.x);
    const bz = Math.floor(locationXZ.z);
    const floorMin = Math.max(this.heightRange.min, Math.floor(minHeight ?? this.heightRange.min));
    for (let y = this.heightRange.max; y >= floorMin; y--) {
      if (this._getPermutationAt(bx, y, bz).type.id !== 'minecraft:air') {
        return new Block(this, bx, y, bz);
      }
    }
    return undefined;
  }

  getBlockFromRay(
    location: Vector3,
    direction: Vector3,
    options?: BlockRaycastOptions,
  ): BlockRaycastHit | undefined {
    const len = Math.hypot(direction.x, direction.y, direction.z);
    if (len < 1e-9) return undefined;
    const dx = direction.x / len;
    const dy = direction.y / len;
    const dz = direction.z / len;
    const maxDist = options?.maxDistance ?? 16;
    const step = 0.05;
    let prevX = Math.floor(location.x);
    let prevY = Math.floor(location.y);
    let prevZ = Math.floor(location.z);

    for (let t = step; t <= maxDist; t += step) {
      const px = location.x + dx * t;
      const py = location.y + dy * t;
      const pz = location.z + dz * t;
      const bx = Math.floor(px);
      const by = Math.floor(py);
      const bz = Math.floor(pz);
      if (bx === prevX && by === prevY && bz === prevZ) continue;

      const perm = this._getPermutationAt(bx, by, bz);
      if (perm.type.id !== 'minecraft:air') {
        const isLiq = perm.type.id === 'minecraft:water' || perm.type.id === 'minecraft:lava';
        if (isLiq && !options?.includeLiquidBlocks) {
          prevX = bx;
          prevY = by;
          prevZ = bz;
          continue;
        }
        if (options && !matchesBlockFilter(perm, options)) {
          prevX = bx;
          prevY = by;
          prevZ = bz;
          continue;
        }
        let face = Direction.Up;
        if (bx > prevX) face = Direction.West;
        else if (bx < prevX) face = Direction.East;
        else if (by > prevY) face = Direction.Down;
        else if (by < prevY) face = Direction.Up;
        else if (bz > prevZ) face = Direction.North;
        else if (bz < prevZ) face = Direction.South;

        return {
          block: new Block(this, bx, by, bz),
          face,
          faceLocation: { x: px - bx, y: py - by, z: pz - bz },
        };
      }
      prevX = bx;
      prevY = by;
      prevZ = bz;
    }
    return undefined;
  }

  spawnEntity(identifier: string | { id: string }, location: Vector3, options?: SpawnEntityOptions): Entity {
    const typeId = typeof identifier === 'string' ? identifier : identifier.id;
    const entity = new Entity(this._driver, this, typeId, location);
    if (options?.initialRotation !== undefined) {
      entity.setRotation({ x: 0, y: options.initialRotation });
    }
    if (options?.spawnEvent) {
      entity.triggerEvent(options.spawnEvent);
    }
    this._registerEntity(entity);
    return entity;
  }

  spawnItem(itemStack: ItemStack, location: Vector3): Entity {
    const ent = this.spawnEntity('minecraft:item', location);
    ent.setDynamicProperty('item_type', itemStack.typeId);
    ent.setDynamicProperty('item_amount', itemStack.amount);
    return ent;
  }

  spawnXp(location: Vector3, amount: number): void {
    const orb = this.spawnEntity('minecraft:xp_orb', location);
    orb.setDynamicProperty('xp_amount', Math.max(0, Math.floor(amount)));
  }

  getEntities(options?: EntityQueryOptions): Entity[] {
    let list = [...this._entities.values()].filter((e) => e.isValid && matchesEntityFilter(e, options));
    if (options?.location && (options.closest !== undefined || options.farthest !== undefined)) {
      const origin = options.location;
      list.sort((a, b) => distSq3(a.location, origin) - distSq3(b.location, origin));
      if (options.closest !== undefined) list = list.slice(0, options.closest);
      else if (options.farthest !== undefined) list = list.slice(-options.farthest).reverse();
    }
    return list;
  }

  getEntitiesAtBlockLocation(location: Vector3): Entity[] {
    const bx = Math.floor(location.x);
    const by = Math.floor(location.y);
    const bz = Math.floor(location.z);
    return [...this._entities.values()].filter(
      (e) =>
        e.isValid &&
        Math.floor(e.location.x) === bx &&
        Math.floor(e.location.y) === by &&
        Math.floor(e.location.z) === bz,
    );
  }

  getEntitiesFromRay(
    location: Vector3,
    direction: Vector3,
    options?: EntityRaycastOptions,
  ): EntityRaycastHit[] {
    const len = Math.hypot(direction.x, direction.y, direction.z);
    if (len < 1e-9) return [];
    const dir = { x: direction.x / len, y: direction.y / len, z: direction.z / len };
    let maxDist = options?.maxDistance ?? 16;

    if (!options?.ignoreBlockCollision) {
      const blockHit = this.getBlockFromRay(location, dir, {
        maxDistance: maxDist,
        includeLiquidBlocks: options?.includeLiquidBlocks,
        includePassableBlocks: options?.includePassableBlocks,
      });
      if (blockHit) {
        const hitWorld = {
          x: blockHit.block.x + blockHit.faceLocation.x,
          y: blockHit.block.y + blockHit.faceLocation.y,
          z: blockHit.block.z + blockHit.faceLocation.z,
        };
        maxDist = Math.min(maxDist, Math.sqrt(distSq3(location, hitWorld)));
      }
    }

    const hits: EntityRaycastHit[] = [];
    for (const ent of this._entities.values()) {
      if (!ent.isValid || !matchesEntityFilter(ent, options)) continue;
      const aabb = ent.getAABB();
      const tHit = rayIntersectsAABB(location, dir, aabb, maxDist);
      if (tHit !== null) {
        hits.push({ distance: tHit, entity: ent });
      }
    }
    hits.sort((a, b) => a.distance - b.distance);
    return hits;
  }

  getPlayers(options?: EntityQueryOptions): Player[] {
    return this.getEntities(options).filter((e): e is Player => e instanceof Player);
  }

  playSound(
    soundId: SoundDefinition | string,
    location: Vector3,
    soundOptions?: WorldSoundOptions,
  ): SoundInstance {
    const id = typeof soundId === 'string' ? soundId : soundId.soundEventId;
    const passedDuration = typeof soundId === 'string' ? undefined : soundId.durationInfo?.duration;
    const regDef = this._driver.world.soundDefinitionRegistry._get(id);
    const instance = new SoundInstance(this._driver, id, undefined, {
      volume: soundOptions?.volume,
      pitch: soundOptions?.pitch,
      loopCount: soundOptions?.loopCount,
      duration: passedDuration ?? regDef?.durationInfo?.duration,
    });
    this._driver._recordSound({
      tick: this._driver.system.currentTick,
      id: instance.id,
      soundEventId: id,
      scope: 'dimension',
      location: { ...location },
      baseVolume: instance.baseVolume,
      pitch: instance.currentPitch,
      loopCount: instance.loopCount,
      instance,
    });
    return instance;
  }

  spawnParticle(effectName: string, location: Vector3, molangVariables?: MolangVariableMap): void {
    this._driver._recordParticle({
      tick: this._driver.system.currentTick,
      effectName,
      location: { ...location },
      scope: 'dimension',
      molang: molangVariables ? molangVariables.toRecord() : {},
    });
  }

  runCommand(commandString: string): CommandResult {
    return this._driver._executeCommand('dimension', this.id, commandString);
  }

  getBiome(_location: Vector3): BiomeType {
    return this._biome;
  }
  _setDefaultBiome(biome: BiomeType): void {
    this._biome = biome;
  }

  isChunkLoaded(_location: Vector3): boolean {
    return true;
  }

  getLightLevel(location: Vector3): number {
    const perm = this._getPermutationAt(Math.floor(location.x), Math.floor(location.y), Math.floor(location.z));
    const vis = perm.getState('spd:vis');
    if (vis === 2) return 10;
    if (vis === 1) return 3;
    return 0;
  }

  getSkyLightLevel(_location: Vector3): number {
    return 0;
  }

  setWeather(_weatherType: WeatherType, _duration?: number): void {
    // recorded no-op in dungeon void
  }

  /** Harness inspection helper: count non-air blocks set in dimension */
  getSetBlockCount(): number {
    return this._blocks.size;
  }
}

function matchesBlockFilter(perm: BlockPermutation, filter: BlockFilter): boolean {
  if (filter.includeTypes && !filter.includeTypes.includes(perm.type.id)) return false;
  if (filter.excludeTypes && filter.excludeTypes.includes(perm.type.id)) return false;
  if (filter.includeTags && !filter.includeTags.some((t) => perm.hasTag(t))) return false;
  if (filter.excludeTags && filter.excludeTags.some((t) => perm.hasTag(t))) return false;
  if (
    filter.includePermutations &&
    !filter.includePermutations.some((p) => perm.matches(p.type.id, p.getAllStates()))
  ) {
    return false;
  }
  if (
    filter.excludePermutations &&
    filter.excludePermutations.some((p) => perm.matches(p.type.id, p.getAllStates()))
  ) {
    return false;
  }
  return true;
}

function rayIntersectsAABB(origin: Vector3, dir: Vector3, aabb: AABB, maxDist: number): number | null {
  const minX = aabb.center.x - aabb.extent.x;
  const maxX = aabb.center.x + aabb.extent.x;
  const minY = aabb.center.y - aabb.extent.y;
  const maxY = aabb.center.y + aabb.extent.y;
  const minZ = aabb.center.z - aabb.extent.z;
  const maxZ = aabb.center.z + aabb.extent.z;

  let tMin = 0;
  let tMax = maxDist;

  for (const [o, d, bMin, bMax] of [
    [origin.x, dir.x, minX, maxX],
    [origin.y, dir.y, minY, maxY],
    [origin.z, dir.z, minZ, maxZ],
  ] as const) {
    if (Math.abs(d) < 1e-9) {
      if (o < bMin || o > bMax) return null;
    } else {
      let t1 = (bMin - o) / d;
      let t2 = (bMax - o) / d;
      if (t1 > t2) [t1, t2] = [t2, t1];
      tMin = Math.max(tMin, t1);
      tMax = Math.min(tMax, t2);
      if (tMin > tMax) return null;
    }
  }
  return tMin >= 0 && tMin <= maxDist ? tMin : null;
}

// --- Event Payloads & Containers ---

export interface PlayerSpawnAfterEvent {
  initialSpawn: boolean;
  player: Player;
}

export interface PlayerSwingEventOptions {
  heldItemOption?: HeldItemOption;
  swingSource?: EntitySwingSource;
}

export interface PlayerSwingStartAfterEvent {
  readonly heldItemStack: ItemStack | undefined;
  readonly player: Player;
  readonly swingSource: EntitySwingSource;
}

export interface EntityEventOptions {
  entities?: Entity[];
  entityTypes?: string[];
}

export interface EntityHitEntityAfterEvent {
  readonly damagingEntity: Entity;
  readonly hitEntity: Entity;
}

export interface EntityHitBlockAfterEvent {
  readonly blockFace: Direction;
  readonly damagingEntity: Entity;
  readonly hitBlock: Block;
  readonly hitBlockPermutation: BlockPermutation;
}

export interface PlayerInteractWithEntityAfterEvent {
  readonly beforeItemStack: ItemStack | undefined;
  readonly itemStack: ItemStack | undefined;
  readonly player: Player;
  readonly target: Entity;
}

export interface PlayerInteractWithEntityBeforeEvent {
  cancel: boolean;
  readonly itemStack: ItemStack | undefined;
  readonly player: Player;
  readonly target: Entity;
}

export interface PlayerInteractWithBlockAfterEvent {
  readonly beforeItemStack: ItemStack | undefined;
  readonly block: Block;
  readonly blockFace: Direction;
  readonly faceLocation: Vector3;
  readonly isFirstEvent: boolean;
  readonly itemStack: ItemStack | undefined;
  readonly player: Player;
}

export interface PlayerInteractWithBlockBeforeEvent {
  readonly block: Block;
  readonly blockFace: Direction;
  cancel: boolean;
  readonly faceLocation: Vector3;
  readonly isFirstEvent: boolean;
  readonly itemStack: ItemStack | undefined;
  readonly player: Player;
}

export interface InputEventOptions {
  buttons?: InputButton[];
  state?: ButtonState;
}

export interface PlayerButtonInputAfterEvent {
  readonly button: InputButton;
  readonly newButtonState: ButtonState;
  readonly player: Player;
}

export interface HotbarEventOptions {
  allowedSlots?: number[];
}

export interface PlayerHotbarSelectedSlotChangeAfterEvent {
  readonly itemStack: ItemStack | undefined;
  readonly newSlotSelected: number;
  readonly player: Player;
  readonly previousSlotSelected: number;
}

export interface SoundCompletedAfterEvent {
  readonly soundInstanceId: string;
}

export interface EntityHurtBeforeEventOptions {
  allowedDamageCauses?: EntityDamageCause[];
  entityFilter?: EntityFilter;
}

export interface EntityHurtBeforeEvent {
  cancel: boolean;
  damage: number;
  readonly damageSource: EntityDamageSource;
  readonly hurtEntity: Entity;
}

export interface EntityHurtAfterEventOptions extends EntityEventOptions {
  allowedDamageCauses?: EntityDamageCause[];
  entityFilter?: EntityFilter;
}

export interface EntityHurtAfterEvent {
  readonly damage: number;
  readonly damageSource: EntityDamageSource;
  readonly hurtEntity: Entity;
}

export interface EntityDieAfterEvent {
  readonly deadEntity: Entity;
  readonly damageSource: EntityDamageSource;
}

export interface PlayerLeaveBeforeEvent {
  readonly player: Player;
}

export interface PlayerLeaveAfterEvent {
  readonly playerId: string;
  readonly playerName: string;
}

export interface PlayerInputModeChangeAfterEvent {
  readonly newInputModeUsed: InputMode;
  readonly player: Player;
  readonly previousInputModeUsed: InputMode;
}

export class WorldAfterEvents {
  readonly worldLoad = new EventSignal<Record<string, never>>();
  readonly playerSpawn = new EventSignal<PlayerSpawnAfterEvent>();
  readonly playerJoin = new EventSignal<{ playerId: string; playerName: string }>();
  readonly playerLeave = new EventSignal<PlayerLeaveAfterEvent>();
  readonly playerInputModeChange = new EventSignal<PlayerInputModeChangeAfterEvent>();
  readonly playerSwingStart = new EventSignal<PlayerSwingStartAfterEvent, PlayerSwingEventOptions>(
    (ev, opts) => {
      if (opts.swingSource !== undefined && ev.swingSource !== opts.swingSource) return false;
      if (opts.heldItemOption === HeldItemOption.NoItem && ev.heldItemStack !== undefined) return false;
      return true;
    },
  );
  readonly entityHitEntity = new EventSignal<EntityHitEntityAfterEvent, EntityEventOptions>((ev, opts) => {
    if (opts.entities && !opts.entities.includes(ev.damagingEntity) && !opts.entities.includes(ev.hitEntity)) {
      return false;
    }
    if (
      opts.entityTypes &&
      !opts.entityTypes.includes(ev.damagingEntity.typeId) &&
      !opts.entityTypes.includes(ev.hitEntity.typeId)
    ) {
      return false;
    }
    return true;
  });
  readonly entityHitBlock = new EventSignal<EntityHitBlockAfterEvent, EntityEventOptions>((ev, opts) => {
    if (opts.entities && !opts.entities.includes(ev.damagingEntity)) return false;
    if (opts.entityTypes && !opts.entityTypes.includes(ev.damagingEntity.typeId)) return false;
    return true;
  });
  readonly playerInteractWithEntity = new EventSignal<PlayerInteractWithEntityAfterEvent>();
  readonly playerInteractWithBlock = new EventSignal<PlayerInteractWithBlockAfterEvent>();
  readonly playerButtonInput = new EventSignal<PlayerButtonInputAfterEvent, InputEventOptions>((ev, opts) => {
    if (opts.buttons && !opts.buttons.includes(ev.button)) return false;
    if (opts.state !== undefined && ev.newButtonState !== opts.state) return false;
    return true;
  });
  readonly playerHotbarSelectedSlotChange = new EventSignal<
    PlayerHotbarSelectedSlotChangeAfterEvent,
    HotbarEventOptions
  >((ev, opts) => {
    if (opts.allowedSlots && !opts.allowedSlots.includes(ev.newSlotSelected)) return false;
    return true;
  });
  readonly soundCompleted = new EventSignal<SoundCompletedAfterEvent>();
  readonly entityHurt = new EventSignal<EntityHurtAfterEvent, EntityHurtAfterEventOptions>((ev, opts) => {
    if (opts.allowedDamageCauses && !opts.allowedDamageCauses.includes(ev.damageSource.cause)) return false;
    if (opts.entities && !opts.entities.includes(ev.hurtEntity)) return false;
    if (opts.entityTypes && !opts.entityTypes.includes(ev.hurtEntity.typeId)) return false;
    if (opts.entityFilter && !matchesEntityFilter(ev.hurtEntity, opts.entityFilter)) return false;
    return true;
  });
  readonly entityDie = new EventSignal<EntityDieAfterEvent>();
  readonly playerInputPermissionCategoryChange = new EventSignal<{
    readonly category: InputPermissionCategory;
    readonly enabled: boolean;
    readonly player: Player;
  }>();
  readonly playerBreakBlock = new EventSignal<{
    readonly block: Block;
    readonly brokenBlockPermutation: BlockPermutation;
    readonly player: Player;
  }>();
  readonly playerPlaceBlock = new EventSignal<{
    readonly block: Block;
    readonly player: Player;
  }>();
  readonly gameRuleChange = new EventSignal<{
    readonly rule: string;
    readonly value: boolean | number;
  }>();
  readonly itemUse = new EventSignal<{ itemStack: ItemStack; source: Player }>();

  clearAll(): void {
    this.worldLoad.clear();
    this.playerSpawn.clear();
    this.playerJoin.clear();
    this.playerLeave.clear();
    this.playerInputModeChange.clear();
    this.playerInputPermissionCategoryChange.clear();
    this.playerSwingStart.clear();
    this.entityHitEntity.clear();
    this.entityHitBlock.clear();
    this.playerInteractWithEntity.clear();
    this.playerInteractWithBlock.clear();
    this.playerButtonInput.clear();
    this.playerHotbarSelectedSlotChange.clear();
    this.soundCompleted.clear();
    this.entityHurt.clear();
    this.entityDie.clear();
    this.playerBreakBlock.clear();
    this.playerPlaceBlock.clear();
    this.gameRuleChange.clear();
    this.itemUse.clear();
  }
}

export class WorldBeforeEvents {
  readonly entityHurt = new EventSignal<EntityHurtBeforeEvent, EntityHurtBeforeEventOptions>((ev, opts) => {
    if (opts.allowedDamageCauses && !opts.allowedDamageCauses.includes(ev.damageSource.cause)) return false;
    if (opts.entityFilter && !matchesEntityFilter(ev.hurtEntity, opts.entityFilter)) return false;
    return true;
  });
  readonly playerInteractWithEntity = new EventSignal<PlayerInteractWithEntityBeforeEvent>();
  readonly playerInteractWithBlock = new EventSignal<PlayerInteractWithBlockBeforeEvent>();
  readonly playerBreakBlock = new EventSignal<{ cancel: boolean; block: Block; player: Player }>();
  readonly playerGameModeChange = new EventSignal<{
    cancel: boolean;
    fromGameMode: GameMode;
    toGameMode: GameMode;
    player: Player;
  }>();
  readonly effectAdd = new EventSignal<{ cancel: boolean; effectType: string; entity: Entity }>();
  readonly entityRemove = new EventSignal<{ readonly removedEntity: Entity }>();
  readonly playerLeave = new EventSignal<PlayerLeaveBeforeEvent>();
  readonly itemUse = new EventSignal<{ cancel: boolean; itemStack: ItemStack; source: Player }>();

  clearAll(): void {
    this.entityHurt.clear();
    this.playerInteractWithEntity.clear();
    this.playerInteractWithBlock.clear();
    this.playerBreakBlock.clear();
    this.playerGameModeChange.clear();
    this.effectAdd.clear();
    this.entityRemove.clear();
    this.playerLeave.clear();
    this.itemUse.clear();
  }
}

export class World {
  readonly afterEvents = new WorldAfterEvents();
  readonly beforeEvents = new WorldBeforeEvents();
  readonly gameRules: Record<string, boolean | number> = {
    doDayLightCycle: false,
    doMobSpawning: false,
    doWeatherCycle: false,
    fallDamage: false,
    naturalRegeneration: false,
    playerWaypoints: true,
    showCoordinates: false,
  };
  readonly isHardcore = false;
  readonly primitiveShapesManager: PrimitiveShapesManager;
  readonly soundDefinitionRegistry = new SoundDefinitionRegistry();
  readonly tickingAreaManager: TickingAreaManager;
  readonly scoreboard: {
    readonly _objectives: Map<string, { id: string; displayName: string }>;
    getObjectives(): Array<{ id: string; displayName: string }>;
    getObjective(objectiveId: string): { id: string; displayName: string } | undefined;
    addObjective(objectiveId: string, displayName?: string): { id: string; displayName: string };
    removeObjective(objectiveId: string): boolean;
  };
  readonly structureManager = {
    get: (_identifier: string): undefined => undefined,
    getWorldStructureIds: (): string[] => [],
  };
  readonly seed = '123456789';
  private readonly _driver: BedrockRuntimeDriver;
  private readonly _dimensions = new Map<string, Dimension>();
  private _defaultSpawnLocation: Vector3 = { x: 0.5, y: 100.0, z: 0.5 };
  private _absoluteTime = TimeOfDay.Midnight;
  private _difficulty = Difficulty.Normal;
  private readonly _dynamicProperties = new Map<string, boolean | number | string | Vector3>();
  private readonly _messages: Array<{ tick: number; text: string }> = [];

  constructor(
    driver: BedrockRuntimeDriver,
    opts?: { maxShapes?: number; maxTickingChunks?: number; maxSideLengthChunks?: number },
  ) {
    this._driver = driver;
    this.primitiveShapesManager = new PrimitiveShapesManager(driver, opts?.maxShapes ?? 1000);
    const maxChunks = opts?.maxTickingChunks ?? 100;
    this.tickingAreaManager = new TickingAreaManager(
      maxChunks,
      10,
      opts?.maxSideLengthChunks ?? maxChunks,
    );
    const objectives = new Map<string, { id: string; displayName: string }>();
    this.scoreboard = {
      _objectives: objectives,
      getObjectives: () => [...objectives.values()],
      getObjective: (id: string) => objectives.get(id),
      addObjective: (id: string, displayName?: string) => {
        const obj = { id, displayName: displayName ?? id };
        objectives.set(id, obj);
        return obj;
      },
      removeObjective: (id: string) => objectives.delete(id),
    };
    for (const id of ['minecraft:overworld', 'minecraft:nether', 'minecraft:the_end']) {
      this._dimensions.set(id, new Dimension(driver, id));
    }
  }

  getDimension(dimensionId: string): Dimension {
    const norm = normalizeDimensionId(dimensionId);
    let dim = this._dimensions.get(norm);
    if (!dim) {
      dim = new Dimension(this._driver, norm);
      this._dimensions.set(norm, dim);
    }
    return dim;
  }

  getAllPlayers(): Player[] {
    const players: Player[] = [];
    for (const dim of this._dimensions.values()) {
      players.push(...dim.getPlayers());
    }
    return players;
  }

  getPlayers(options?: EntityQueryOptions): Player[] {
    const players: Player[] = [];
    for (const dim of this._dimensions.values()) {
      players.push(...dim.getPlayers(options));
    }
    return players;
  }

  getEntity(id: string): Entity | undefined {
    for (const dim of this._dimensions.values()) {
      const found = dim.getEntities().find((e) => e.id === id);
      if (found) return found;
    }
    return undefined;
  }

  getDefaultSpawnLocation(): Vector3 {
    return { ...this._defaultSpawnLocation };
  }
  setDefaultSpawnLocation(spawnLocation: Vector3): void {
    this._defaultSpawnLocation = { ...spawnLocation };
  }
  getAbsoluteTime(): number {
    return this._absoluteTime;
  }
  setAbsoluteTime(absoluteTime: number): void {
    this._absoluteTime = absoluteTime;
  }
  getDay(): number {
    return Math.floor(this._absoluteTime / TicksPerDay);
  }
  getTimeOfDay(): number {
    return this._absoluteTime % TicksPerDay;
  }
  setTimeOfDay(timeOfDay: number | TimeOfDay): void {
    const dayBase = Math.floor(this._absoluteTime / TicksPerDay) * TicksPerDay;
    this._absoluteTime = dayBase + timeOfDay;
  }
  getMoonPhase(): MoonPhase {
    return (this.getDay() % MoonPhaseCount) as MoonPhase;
  }
  getDifficulty(): Difficulty {
    return this._difficulty;
  }
  setDifficulty(difficulty: Difficulty): void {
    this._difficulty = difficulty;
  }

  getDynamicProperty(identifier: string): boolean | number | string | Vector3 | undefined {
    return this._dynamicProperties.get(identifier);
  }
  setDynamicProperty(identifier: string, value?: boolean | number | string | Vector3): void {
    if (value === undefined) this._dynamicProperties.delete(identifier);
    else this._dynamicProperties.set(identifier, value);
  }
  setDynamicProperties(values: Record<string, boolean | number | string | Vector3 | undefined>): void {
    for (const [k, v] of Object.entries(values)) this.setDynamicProperty(k, v);
  }
  getDynamicPropertyIds(): string[] {
    return [...this._dynamicProperties.keys()];
  }
  getDynamicPropertyTotalByteCount(): number {
    let bytes = 0;
    for (const [k, v] of this._dynamicProperties.entries()) {
      bytes += k.length + JSON.stringify(v).length;
    }
    return bytes;
  }
  clearDynamicProperties(): void {
    this._dynamicProperties.clear();
  }

  playMusic(trackId: string, musicOptions?: MusicOptions): void {
    for (const p of this.getAllPlayers()) p.playMusic(trackId, musicOptions);
  }
  queueMusic(trackId: string, musicOptions?: MusicOptions): void {
    for (const p of this.getAllPlayers()) p.queueMusic(trackId, musicOptions);
  }
  stopMusic(): void {
    for (const p of this.getAllPlayers()) p.stopMusic();
  }

  sendMessage(message: RawDisplayText): void {
    const text = rawDisplayTextToString(message);
    this._messages.push({ tick: this._driver.system.currentTick, text });
    for (const p of this.getAllPlayers()) p.sendMessage(message);
  }

  getPackSettings(): Record<string, string[] | boolean | number | string> {
    return {};
  }
}

export interface StartupEvent {
  readonly blockComponentRegistry: {
    registerCustomComponent(name: string, comp: unknown): void;
    registered: Map<string, unknown>;
  };
  readonly customCommandRegistry: {
    registerCommand(def: unknown, cb: unknown): void;
    registered: Array<{ def: unknown; cb: unknown }>;
  };
  readonly dimensionRegistry: Record<string, unknown>;
  readonly itemComponentRegistry: {
    registerCustomComponent(name: string, comp: unknown): void;
    registered: Map<string, unknown>;
  };
  readonly worldClockRegistry: Record<string, unknown>;
}

export class SystemBeforeEvents {
  readonly startup = new EventSignal<StartupEvent>();
  readonly shutdown = new EventSignal<Record<string, never>>();
  clearAll(): void {
    this.startup.clear();
    this.shutdown.clear();
  }
}

export class SystemAfterEvents {
  readonly scriptEventReceive = new EventSignal<{ id: string; message: string; sourceType: string }>();
  clearAll(): void {
    this.scriptEventReceive.clear();
  }
}

interface ScheduledTask {
  id: number;
  nextTick: number;
  interval: number | null;
  callback: () => void;
}

export class System {
  readonly beforeEvents = new SystemBeforeEvents();
  readonly afterEvents = new SystemAfterEvents();
  readonly isEditorWorld = false;
  readonly serverSystemInfo = { maxRenderDistance: 16, memoryTier: 4 };
  private _currentTick = 0;
  private _nextRunId = 1;
  private readonly _tasks = new Map<number, ScheduledTask>();
  private readonly _jobs = new Map<number, Generator<unknown>>();
  private readonly _waiters: Array<{ targetTick: number; resolve: () => void }> = [];

  get currentTick(): number {
    return this._currentTick;
  }

  run(callback: () => void): number {
    return this.runTimeout(callback, 1);
  }

  runTimeout(callback: () => void, tickDelay = 1): number {
    const id = this._nextRunId++;
    this._tasks.set(id, {
      id,
      nextTick: this._currentTick + Math.max(1, Math.floor(tickDelay)),
      interval: null,
      callback,
    });
    return id;
  }

  runInterval(callback: () => void, tickInterval = 1): number {
    const id = this._nextRunId++;
    const step = Math.max(1, Math.floor(tickInterval));
    this._tasks.set(id, {
      id,
      nextTick: this._currentTick + step,
      interval: step,
      callback,
    });
    return id;
  }

  clearRun(runId: number): void {
    this._tasks.delete(runId);
  }

  runJob(generator: Generator<unknown>): number {
    const id = this._nextRunId++;
    this._jobs.set(id, generator);
    return id;
  }

  clearJob(jobId: number): void {
    this._jobs.delete(jobId);
  }

  waitTicks(ticks: number): Promise<void> {
    if (ticks <= 0) return Promise.resolve();
    return new Promise<void>((resolve) => {
      this._waiters.push({ targetTick: this._currentTick + Math.floor(ticks), resolve });
    });
  }

  sendScriptEvent(id: string, message: string): void {
    this.afterEvents.scriptEventReceive.emit({ id, message, sourceType: 'Server' });
  }

  /** @internal advances by 1 tick */
  _stepOneTick(): void {
    this._currentTick++;

    // Run due scheduled tasks (snapshot IDs so callbacks can clear/schedule safely)
    const dueIds: number[] = [];
    for (const [id, task] of this._tasks.entries()) {
      if (task.nextTick <= this._currentTick) {
        dueIds.push(id);
      }
    }
    for (const id of dueIds) {
      const task = this._tasks.get(id);
      if (!task) continue;
      if (task.interval === null) {
        this._tasks.delete(id);
      } else {
        task.nextTick = this._currentTick + task.interval;
      }
      task.callback();
    }

    // Advance active generator jobs
    for (const [jobId, gen] of [...this._jobs.entries()]) {
      const res = gen.next();
      if (res.done) {
        this._jobs.delete(jobId);
      }
    }

    // Resolve due waitTicks promises
    for (let i = this._waiters.length - 1; i >= 0; i--) {
      const w = this._waiters[i]!;
      if (w.targetTick <= this._currentTick) {
        this._waiters.splice(i, 1);
        w.resolve();
      }
    }
  }

  clearAll(): void {
    this._tasks.clear();
    this._jobs.clear();
    this._waiters.length = 0;
    this.beforeEvents.clearAll();
    this.afterEvents.clearAll();
  }
}

// ============================================================================
// 7. @minecraft/server-graphics@1.0.0 Implementation (exact (biome, player) order)
// ============================================================================

function makeGraphicsRecorderProxy<T extends object>(
  driver: BedrockRuntimeDriver,
  domain: GraphicsCallRecord['domain'],
  biome: BiomeType,
  player: Player | undefined,
  methodNames: readonly string[],
): T {
  const obj: Record<string, (...args: unknown[]) => void> = {};
  for (const m of methodNames) {
    obj[m] = (...args: unknown[]) => {
      driver._recordGraphics({
        tick: driver.system.currentTick,
        scope: player ? 'player' : 'biome',
        domain,
        biomeId: biome.id,
        playerId: player?.id,
        method: m,
        args,
      });
    };
  }
  return obj as T;
}

const LIGHTING_METHODS = [
  'setAmbientColor', 'resetAmbientColor',
  'setAmbientIlluminance', 'resetAmbientIlluminance',
  'setEmissiveDesaturation', 'resetEmissiveDesaturation',
  'setFlashColor', 'resetFlashColor',
  'setFlashIlluminance', 'resetFlashIlluminance',
  'setMoonColor', 'resetMoonColor',
  'setMoonIlluminance', 'resetMoonIlluminance',
  'setOrbitalOffsetDegrees', 'resetOrbitalOffsetDegrees',
  'setSkyIntensity', 'resetSkyIntensity',
  'setSunColor', 'resetSunColor',
  'setSunIlluminance', 'resetSunIlluminance',
] as const;

const COLOR_GRADING_METHODS = [
  'setHighlightsContrast', 'resetHighlightsContrast',
  'setHighlightsGain', 'resetHighlightsGain',
  'setHighlightsGamma', 'resetHighlightsGamma',
  'setHighlightsMin', 'resetHighlightsMin',
  'setHighlightsOffset', 'resetHighlightsOffset',
  'setHighlightsSaturation', 'resetHighlightsSaturation',
  'setMidtonesContrast', 'resetMidtonesContrast',
  'setMidtonesGain', 'resetMidtonesGain',
  'setMidtonesGamma', 'resetMidtonesGamma',
  'setMidtonesOffset', 'resetMidtonesOffset',
  'setMidtonesSaturation', 'resetMidtonesSaturation',
  'setShadowsContrast', 'resetShadowsContrast',
  'setShadowsGain', 'resetShadowsGain',
  'setShadowsGamma', 'resetShadowsGamma',
  'setShadowsMax', 'resetShadowsMax',
  'setShadowsOffset', 'resetShadowsOffset',
  'setShadowsSaturation', 'resetShadowsSaturation',
  'setTemperature', 'resetTemperature',
] as const;

const ATMOSPHERICS_METHODS = [
  'setHorizonBlendMax', 'resetHorizonBlendMax',
  'setHorizonBlendMieStart', 'resetHorizonBlendMieStart',
  'setHorizonBlendMin', 'resetHorizonBlendMin',
  'setHorizonBlendStart', 'resetHorizonBlendStart',
  'setMoonMieStrength', 'resetMoonMieStrength',
  'setRayleighStrength', 'resetRayleighStrength',
  'setSkyHorizonColor', 'resetSkyHorizonColor',
  'setSkyZenithColor', 'resetSkyZenithColor',
  'setSunGlareShape', 'resetSunGlareShape',
  'setSunMieStrength', 'resetSunMieStrength',
] as const;

const WATER_METHODS = [
  'setCDOM', 'resetCDOM',
  'setChlorophyll', 'resetChlorophyll',
  'setSuspendedSediment', 'resetSuspendedSediment',
  'setWavesDepth', 'resetWavesDepth',
  'setWavesDirectionIncrement', 'resetWavesDirectionIncrement',
  'setWavesFrequency', 'resetWavesFrequency',
  'setWavesFrequencyScaling', 'resetWavesFrequencyScaling',
  'setWavesMix', 'resetWavesMix',
  'setWavesOctaves', 'resetWavesOctaves',
  'setWavesPull', 'resetWavesPull',
  'setWavesShape', 'resetWavesShape',
  'setWavesSpeed', 'resetWavesSpeed',
  'setWavesSpeedScaling', 'resetWavesSpeedScaling',
] as const;

export class BiomeLighting {
  readonly [key: string]: unknown;
  constructor(driver: BedrockRuntimeDriver, biome: BiomeType, player?: Player) {
    Object.assign(this, makeGraphicsRecorderProxy(driver, 'lighting', biome, player, LIGHTING_METHODS));
  }
}

export class BiomeColorGrading {
  readonly [key: string]: unknown;
  constructor(driver: BedrockRuntimeDriver, biome: BiomeType, player?: Player) {
    Object.assign(this, makeGraphicsRecorderProxy(driver, 'colorGrading', biome, player, COLOR_GRADING_METHODS));
  }
}

export class BiomeAtmospherics {
  readonly [key: string]: unknown;
  constructor(driver: BedrockRuntimeDriver, biome: BiomeType, player?: Player) {
    Object.assign(this, makeGraphicsRecorderProxy(driver, 'atmospherics', biome, player, ATMOSPHERICS_METHODS));
  }
}

export class BiomeWater {
  readonly [key: string]: unknown;
  constructor(driver: BedrockRuntimeDriver, biome: BiomeType, player?: Player) {
    Object.assign(this, makeGraphicsRecorderProxy(driver, 'water', biome, player, WATER_METHODS));
  }
}

// ============================================================================
// 8. @minecraft/server-ui@2.3.0 Implementation
// ============================================================================

export class FormResponse {
  readonly canceled: boolean;
  readonly cancelationReason: FormCancelationReason | undefined;
  constructor(canceled: boolean, cancelationReason?: FormCancelationReason) {
    this.canceled = canceled;
    this.cancelationReason = cancelationReason;
  }
}

export class ActionFormResponse extends FormResponse {
  readonly selection: number | undefined;
  constructor(selection?: number, cancelationReason?: FormCancelationReason) {
    super(selection === undefined, cancelationReason);
    this.selection = selection;
  }
}

export class MessageFormResponse extends FormResponse {
  readonly selection: number | undefined;
  constructor(selection?: number, cancelationReason?: FormCancelationReason) {
    super(selection === undefined, cancelationReason);
    this.selection = selection;
  }
}

export class ModalFormResponse extends FormResponse {
  readonly formValues: Array<boolean | number | string | undefined> | undefined;
  constructor(formValues?: Array<boolean | number | string | undefined>, cancelationReason?: FormCancelationReason) {
    super(formValues === undefined, cancelationReason);
    this.formValues = formValues;
  }
}

export class ActionFormData {
  _title: RawDisplayText = '';
  _body: RawDisplayText = '';
  readonly _buttons: Array<{ text: RawDisplayText; iconPath?: string }> = [];

  title(titleText: RawDisplayText): this {
    this._title = titleText;
    return this;
  }
  body(bodyText: RawDisplayText): this {
    this._body = bodyText;
    return this;
  }
  button(text: RawDisplayText, iconPath?: string): this {
    this._buttons.push({ text, iconPath });
    return this;
  }
  divider(): this {
    return this;
  }
  header(_text: RawDisplayText): this {
    return this;
  }
  label(_text: RawDisplayText): this {
    return this;
  }
  async show(_player: Player): Promise<ActionFormResponse> {
    return new ActionFormResponse(undefined, FormCancelationReason.UserClosed);
  }
}

export class MessageFormData {
  _title: RawDisplayText = '';
  _body: RawDisplayText = '';
  _button1: RawDisplayText = '';
  _button2: RawDisplayText = '';

  title(titleText: RawDisplayText): this {
    this._title = titleText;
    return this;
  }
  body(bodyText: RawDisplayText): this {
    this._body = bodyText;
    return this;
  }
  button1(text: RawDisplayText): this {
    this._button1 = text;
    return this;
  }
  button2(text: RawDisplayText): this {
    this._button2 = text;
    return this;
  }
  async show(_player: Player): Promise<MessageFormResponse> {
    return new MessageFormResponse(undefined, FormCancelationReason.UserClosed);
  }
}

export class ModalFormData {
  _title: RawDisplayText = '';
  readonly _controls: Array<{ kind: string; label: RawDisplayText; args: unknown[] }> = [];

  title(titleText: RawDisplayText): this {
    this._title = titleText;
    return this;
  }
  divider(): this {
    return this;
  }
  header(_text: RawDisplayText): this {
    return this;
  }
  label(_text: RawDisplayText): this {
    return this;
  }
  dropdown(label: RawDisplayText, items: RawDisplayText[], options?: unknown): this {
    this._controls.push({ kind: 'dropdown', label, args: [items, options] });
    return this;
  }
  slider(label: RawDisplayText, min: number, max: number, options?: unknown): this {
    this._controls.push({ kind: 'slider', label, args: [min, max, options] });
    return this;
  }
  textField(label: RawDisplayText, placeholder: RawDisplayText, options?: unknown): this {
    this._controls.push({ kind: 'textField', label, args: [placeholder, options] });
    return this;
  }
  toggle(label: RawDisplayText, options?: unknown): this {
    this._controls.push({ kind: 'toggle', label, args: [options] });
    return this;
  }
  submitButton(_text: RawDisplayText): this {
    return this;
  }
  async show(_player: Player): Promise<ModalFormResponse> {
    return new ModalFormResponse(undefined, FormCancelationReason.UserClosed);
  }
}

class ObservableBase<T> {
  private _data: T;
  readonly clientWritable: boolean;
  private readonly _subs = new Set<(val: T) => void>();

  constructor(data: T, options?: { clientWritable: boolean }) {
    this._data = data;
    this.clientWritable = options?.clientWritable ?? false;
  }
  getData(): T {
    return this._data;
  }
  setData(data: T): void {
    this._data = data;
    for (const cb of [...this._subs]) cb(data);
  }
  subscribe(cb: (val: T) => void): (val: T) => void {
    this._subs.add(cb);
    return cb;
  }
  unsubscribe(cb: (val: T) => void): boolean {
    return this._subs.delete(cb);
  }
}

export class ObservableBoolean extends ObservableBase<boolean> {}
export class ObservableNumber extends ObservableBase<number> {}
export class ObservableString extends ObservableBase<string> {
  async getFilteredText(_player: Player): Promise<TextFilteringError[] | string> {
    return this.getData();
  }
}
export class ObservableUIRawMessage extends ObservableBase<RawMessage> {}

export class CustomForm {
  private _showing = false;
  readonly player: Player;
  readonly title: RawDisplayText;
  constructor(player: Player, title: RawDisplayText) {
    this.player = player;
    this.title = title;
  }
  button(_label: RawDisplayText, _onClick: () => void, _options?: unknown): this {
    return this;
  }
  close(): void {
    this._showing = false;
  }
  closeButton(): this {
    return this;
  }
  divider(_options?: unknown): this {
    return this;
  }
  dropdown(_label: RawDisplayText, _value: ObservableNumber, _items: unknown[], _options?: unknown): this {
    return this;
  }
  header(_text: RawDisplayText, _options?: unknown): this {
    return this;
  }
  image(_src: string, _pack: unknown, _options?: unknown): this {
    return this;
  }
  isShowing(): boolean {
    return this._showing;
  }
  label(_text: RawDisplayText, _options?: unknown): this {
    return this;
  }
  async show(): Promise<DataDrivenScreenClosedReason> {
    this._showing = false;
    return DataDrivenScreenClosedReason.ClientClosed;
  }
  slider(_label: RawDisplayText, _value: ObservableNumber, _min: number, _max: number, _options?: unknown): this {
    return this;
  }
  spacer(_options?: unknown): this {
    return this;
  }
  textField(_label: RawDisplayText, _text: ObservableString, _options?: unknown): this {
    return this;
  }
  toggle(_label: RawDisplayText, _toggled: ObservableBoolean, _options?: unknown): this {
    return this;
  }
}

export class MessageBox {
  private _showing = false;
  readonly player: Player;
  readonly title: RawDisplayText;
  constructor(player: Player, title: RawDisplayText) {
    this.player = player;
    this.title = title;
  }
  body(_body: RawDisplayText): this {
    return this;
  }
  button1(_label: RawDisplayText, _tooltip?: RawDisplayText): this {
    return this;
  }
  button1WithOptions(_label: RawDisplayText, _options?: unknown): this {
    return this;
  }
  button2(_label: RawDisplayText, _tooltip?: RawDisplayText): this {
    return this;
  }
  button2WithOptions(_label: RawDisplayText, _options?: unknown): this {
    return this;
  }
  close(): void {
    this._showing = false;
  }
  isShowing(): boolean {
    return this._showing;
  }
  async show(): Promise<{ closeReason: DataDrivenScreenClosedReason; selection?: number }> {
    this._showing = false;
    return { closeReason: DataDrivenScreenClosedReason.ClientClosed };
  }
}

export class UIManager {
  readonly closedForPlayers: string[] = [];
  closeAllForms(player: Player): void {
    this.closedForPlayers.push(player.id);
  }
}

// ============================================================================
// 9. BedrockRuntimeDriver (100% Instance-Scoped Opaque-Box Simulator)
// ============================================================================

export interface BedrockRuntimeDriverOptions {
  maxShapes?: number;
  maxTickingChunks?: number;
  maxSideLengthChunks?: number;
}

export class BedrockRuntimeDriver {
  readonly world: World;
  readonly system: System;
  readonly uiManager: UIManager;
  readonly serverModule: Record<string, unknown>;
  readonly serverUiModule: Record<string, unknown>;
  readonly serverGraphicsModule: Record<string, unknown>;

  private _idSeq = 1;
  private _virtualTimeMs = 0;
  private readonly _sounds: RecordedSoundEvent[] = [];
  private readonly _particles: RecordedParticleEvent[] = [];
  private readonly _propertyOverrides = new Map<string, PropertyOverrideRecord>();
  private readonly _commands: ExecutedCommandRecord[] = [];
  private readonly _cameraHistory: CameraEventRecord[] = [];
  private readonly _fogHistory: FogEventRecord[] = [];
  private readonly _graphicsCalls: GraphicsCallRecord[] = [];

  constructor(options?: BedrockRuntimeDriverOptions) {
    this.system = new System();
    this.world = new World(this, {
      maxShapes: options?.maxShapes ?? 1000,
      maxTickingChunks: options?.maxTickingChunks ?? 100,
      maxSideLengthChunks: options?.maxSideLengthChunks,
    });
    this.uiManager = new UIManager();

    this.serverModule = {
      // Singletons
      world: this.world,
      system: this.system,
      // Constants
      HudElementsCount,
      HudVisibilityCount,
      MoonPhaseCount,
      TicksPerDay,
      TicksPerSecond,
      // Numeric Enums
      HudElement,
      HudVisibility,
      InputPermissionCategory,
      TimeOfDay,
      BlockVolumeIntersection,
      MoonPhase,
      PlayerPermissionLevel,
      CommandPermissionLevel,
      // String Enums
      InputMode,
      InputButton,
      ButtonState,
      EntitySwingSource,
      GraphicsMode,
      CameraShakeType,
      ControlScheme,
      Direction,
      EasingType,
      EntityDamageCause,
      GameMode,
      HeldItemOption,
      EntityAttachPoint,
      EquipmentSlot,
      WeatherType,
      Difficulty,
      TickingAreaErrorReason,
      LocatorBarErrorReason,
      EntityComponentTypes,
      // Error Classes
      TickingAreaError,
      LocatorBarError,
      PrimitiveShapeError,
      FogSettingsError,
      // Classes
      World,
      Dimension,
      Block,
      BlockType,
      BlockPermutation,
      BlockVolumeBase,
      BlockVolume,
      ListBlockVolume,
      Entity,
      Player,
      Camera,
      CatmullRomSpline,
      LinearSpline,
      PrimitiveShapesManager,
      PrimitiveShape,
      TextPrimitive,
      FogSettings,
      ScreenDisplay,
      LocatorBar,
      Waypoint,
      SoundDefinition,
      SoundDefinitionRegistry,
      SoundDurationInfo,
      SoundInstance,
      TickingAreaManager,
      InputInfo,
      PlayerInputPermissions,
      MolangVariableMap,
      WorldAfterEvents,
      WorldBeforeEvents,
      System,
      SystemBeforeEvents,
      SystemAfterEvents,
      BiomeType,
      BiomeTypes,
      ItemStack,
      Container,
      EntityHealthComponent,
      EntityInventoryComponent,
      EntityEquippableComponent,
    };

    this.serverUiModule = {
      uiManager: this.uiManager,
      UIManager,
      DataDrivenScreenClosedReason,
      FormCancelationReason,
      FormRejectReason,
      FormVisibilityErrorReason,
      TextFilteringError,
      FormRejectError,
      FormVisibilityError,
      InvalidFormError,
      InvalidFormModificationError,
      InvalidObservableError,
      PlayerLeftError,
      FormResponse,
      ActionFormResponse,
      MessageFormResponse,
      ModalFormResponse,
      ActionFormData,
      MessageFormData,
      ModalFormData,
      CustomForm,
      MessageBox,
      ObservableBoolean,
      ObservableNumber,
      ObservableString,
      ObservableUIRawMessage,
    };

    // Exact Bedrock 1.26.60 @minecraft/server-graphics@1.0.0 signature: (biome, player)!
    this.serverGraphicsModule = {
      BiomeLighting,
      BiomeColorGrading,
      BiomeAtmospherics,
      BiomeWater,
      getBiomeLighting: (biome: BiomeType): BiomeLighting => new BiomeLighting(this, biome),
      getBiomeColorGrading: (biome: BiomeType): BiomeColorGrading => new BiomeColorGrading(this, biome),
      getBiomeAtmospherics: (biome: BiomeType): BiomeAtmospherics => new BiomeAtmospherics(this, biome),
      getBiomeWater: (biome: BiomeType): BiomeWater => new BiomeWater(this, biome),
      getPlayerLighting: (biome: BiomeType, player: Player): BiomeLighting =>
        new BiomeLighting(this, biome, player),
      getPlayerColorGrading: (biome: BiomeType, player: Player): BiomeColorGrading =>
        new BiomeColorGrading(this, biome, player),
      getPlayerAtmospherics: (biome: BiomeType, player: Player): BiomeAtmospherics =>
        new BiomeAtmospherics(this, biome, player),
      getPlayerWater: (biome: BiomeType, player: Player): BiomeWater => new BiomeWater(this, biome, player),
    };
  }

  /** @internal */
  _nextId(): number {
    return this._idSeq++;
  }

  get virtualTimeMs(): number {
    return this._virtualTimeMs;
  }

  /** @internal */
  _recordSound(ev: RecordedSoundEvent): void {
    this._sounds.push(ev);
  }
  /** @internal */
  _recordParticle(ev: RecordedParticleEvent): void {
    this._particles.push(ev);
  }
  /** @internal */
  _recordCamera(ev: CameraEventRecord): void {
    this._cameraHistory.push(ev);
  }
  /** @internal */
  _recordFog(ev: FogEventRecord): void {
    this._fogHistory.push(ev);
  }
  /** @internal */
  _recordGraphics(ev: GraphicsCallRecord): void {
    this._graphicsCalls.push(ev);
  }

  /** @internal */
  _setPropertyOverride(
    playerId: string,
    targetEntityId: string,
    identifier: string,
    value: boolean | number | string,
  ): void {
    this._propertyOverrides.set(`${playerId}:${targetEntityId}:${identifier}`, {
      playerId,
      targetEntityId,
      identifier,
      value,
    });
  }
  /** @internal */
  _removePropertyOverride(playerId: string, targetEntityId: string, identifier: string): void {
    this._propertyOverrides.delete(`${playerId}:${targetEntityId}:${identifier}`);
  }
  /** @internal */
  _clearPropertyOverrides(playerId: string, targetEntityId: string): void {
    const prefix = `${playerId}:${targetEntityId}:`;
    for (const key of [...this._propertyOverrides.keys()]) {
      if (key.startsWith(prefix)) this._propertyOverrides.delete(key);
    }
  }

  /** @internal */
  _executeCommand(source: 'dimension' | 'entity', sourceId: string, command: string): CommandResult {
    this._commands.push({ tick: this.system.currentTick, source, sourceId, command });
    const trimmed = command.trim().replace(/^\//, '');
    const grMatch = trimmed.match(/^gamerule\s+(\S+)\s+(true|false|on|off|\d+)$/i);
    if (grMatch) {
      const ruleName = grMatch[1]!;
      const rawVal = grMatch[2]!.toLowerCase();
      const val: boolean | number =
        rawVal === 'true' || rawVal === 'on'
          ? true
          : rawVal === 'false' || rawVal === 'off'
            ? false
            : Number(rawVal);
      const lowerRule = ruleName.toLowerCase();
      const canonicalRule =
        Object.keys(this.world.gameRules).find((k) => k.toLowerCase() === lowerRule) ?? ruleName;
      this.world.gameRules[canonicalRule] = val;
      this.world.afterEvents.gameRuleChange.emit({ rule: canonicalRule, value: val });
    }
    return { successCount: 1 };
  }

  // --- Opaque-Box Lifecycle & Player Action Simulators ---

  createPlayer(opts?: {
    id?: string;
    name?: string;
    location?: Vector3;
    rotation?: Vector2;
    graphicsMode?: GraphicsMode;
    inputMode?: InputMode;
    dimensionId?: string;
  }): Player {
    const dim = this.world.getDimension(opts?.dimensionId ?? 'minecraft:overworld');
    const player = new Player(this, dim, opts);
    dim._registerEntity(player);
    return player;
  }

  fireStartup(): StartupEvent {
    const blockRegistered = new Map<string, unknown>();
    const itemRegistered = new Map<string, unknown>();
    const commandsRegistered: Array<{ def: unknown; cb: unknown }> = [];
    const startupEv: StartupEvent = {
      blockComponentRegistry: {
        registerCustomComponent: (name, comp) => blockRegistered.set(name, comp),
        registered: blockRegistered,
      },
      itemComponentRegistry: {
        registerCustomComponent: (name, comp) => itemRegistered.set(name, comp),
        registered: itemRegistered,
      },
      customCommandRegistry: {
        registerCommand: (def, cb) => commandsRegistered.push({ def, cb }),
        registered: commandsRegistered,
      },
      dimensionRegistry: {},
      worldClockRegistry: {},
    };
    this.system.beforeEvents.startup.emit(startupEv);
    return startupEv;
  }

  fireWorldLoad(): void {
    this.world.afterEvents.worldLoad.emit({});
  }

  spawnPlayer(player: Player, initialSpawn = true): void {
    if (initialSpawn) {
      this.world.afterEvents.playerJoin.emit({ playerId: player.id, playerName: player.name });
    }
    this.world.afterEvents.playerSpawn.emit({ initialSpawn, player });
  }

  /**
   * Simulates Bedrock 1.26.60 player disconnect + rejoin:
   * resets camera preset to default (`minecraft:first_person`) and emits
   * `world.afterEvents.playerSpawn({ initialSpawn: false, player })`.
   */
  rejoinPlayer(player: Player): void {
    this.world.beforeEvents.playerLeave.emit({ player });
    this.world.afterEvents.playerLeave.emit({ playerId: player.id, playerName: player.name });
    player.camera._resetOnRejoin();
    this.world.afterEvents.playerSpawn.emit({ initialSpawn: false, player });
  }

  setMoveVector(player: Player, x: number, y: number): void {
    player.inputInfo._setMovementVector(x, y);
  }

  /**
   * Drives an opaque-box 8-directional step input.
   * When `cameraYawDeg` is omitted, turns the player to face `dir` and applies pure
   * forward `{ x: 0, y: 1 }`. When `cameraYawDeg` is provided, rotates world direction
   * `(wx, wz)` into Bedrock `InputInfo.getMovementVector()` camera-relative `(x, y)`
   * where `y = +1` is Forward (`W`), `x = +1` is Left (`A`), and `x = -1` is Right (`D`).
   */
  stepDirection8(
    player: Player,
    dir: Direction8,
    cameraYawDeg?: number,
    opts?: { rightSign?: 1 | -1 },
  ): void {
    const vec = DIRECTION8_VECTORS[dir];
    if (cameraYawDeg === undefined) {
      player.setRotation({ x: 0, y: vec.bedrockYawDeg });
      player.inputInfo._setMovementVector(0, 1);
      return;
    }
    player.setRotation({ x: 0, y: cameraYawDeg });
    const yawRad = (cameraYawDeg * Math.PI) / 180;
    const fx = -Math.sin(yawRad);
    const fz = Math.cos(yawRad);
    // Right in XZ for forward (fx, fz) is (-fz, fx); Bedrock getMovementVector uses -1 for Right (D) and +1 for Left (A)
    const rx = -fz;
    const rz = fx;
    const forward = vec.wx * fx + vec.wz * fz;
    const right = vec.wx * rx + vec.wz * rz;
    const sign = opts?.rightSign ?? -1;
    player.inputInfo._setMovementVector(right * sign, forward);
  }

  setCameraRotation(player: Player, pitchDeg: number, yawDeg: number): void {
    player.setRotation({ x: pitchDeg, y: yawDeg });
  }

  aimAtWorldPoint(player: Player, target: Vector3): void {
    player.lookAt(target);
  }

  setInputMode(player: Player, mode: InputMode): void {
    const prev = player.inputInfo.lastInputModeUsed;
    player.inputInfo._setInputMode(mode);
    if (prev !== mode) {
      this.world.afterEvents.playerInputModeChange.emit({
        player,
        previousInputModeUsed: prev,
        newInputModeUsed: mode,
      });
    }
  }

  leftClick(player: Player, swingSource: EntitySwingSource = EntitySwingSource.Attack): void {
    const inv = player.getComponent(EntityComponentTypes.Inventory) as EntityInventoryComponent | undefined;
    const heldItemStack = inv?.container.getItem(player.selectedSlotIndex);
    this.world.afterEvents.playerSwingStart.emit({
      heldItemStack,
      player,
      swingSource,
    });
  }

  hitEntity(player: Player, targetEntity: Entity, alsoEmitSwingStart = true): void {
    const aabb = targetEntity.getAABB();
    player.lookAt(aabb.center);
    // Real Bedrock @minecraft/server@2.11.0 emits playerSwingStart BEFORE entityHitEntity.
    if (alsoEmitSwingStart) {
      this.leftClick(player, EntitySwingSource.Attack);
    }
    this.world.afterEvents.entityHitEntity.emit({
      damagingEntity: player,
      hitEntity: targetEntity,
    });
  }

  hitBlock(
    player: Player,
    block: Block,
    blockFace: Direction = Direction.Up,
    alsoEmitSwingStart = true,
  ): void {
    player.lookAt(block.center());
    // Real Bedrock @minecraft/server@2.11.0 emits playerSwingStart BEFORE entityHitBlock.
    if (alsoEmitSwingStart) {
      this.leftClick(player, EntitySwingSource.Mine);
    }
    this.world.afterEvents.entityHitBlock.emit({
      blockFace,
      damagingEntity: player,
      hitBlock: block,
      hitBlockPermutation: block.permutation,
    });
  }

  doubleClickEntity(
    player: Player,
    targetEntity: Entity,
    gapMs = 150,
    alsoEmitSwingStart = true,
  ): void {
    this.hitEntity(player, targetEntity, alsoEmitSwingStart);
    const fullTicks = Math.floor(gapMs / 50);
    const remainderMs = gapMs - fullTicks * 50;
    if (fullTicks > 0) {
      this.advanceTicks(fullTicks);
    }
    this._virtualTimeMs += remainderMs;
    this.hitEntity(player, targetEntity, alsoEmitSwingStart);
  }

  rightClickEntity(player: Player, targetEntity: Entity): { canceled: boolean } {
    const inv = player.getComponent(EntityComponentTypes.Inventory) as EntityInventoryComponent | undefined;
    const held = inv?.container.getItem(player.selectedSlotIndex);
    const beforeEv: PlayerInteractWithEntityBeforeEvent = {
      cancel: false,
      itemStack: held,
      player,
      target: targetEntity,
    };
    this.world.beforeEvents.playerInteractWithEntity.emit(beforeEv);
    if (beforeEv.cancel) {
      return { canceled: true };
    }
    this.world.afterEvents.playerInteractWithEntity.emit({
      beforeItemStack: held,
      itemStack: inv?.container.getItem(player.selectedSlotIndex),
      player,
      target: targetEntity,
    });
    return { canceled: false };
  }

  rightClickBlock(
    player: Player,
    block: Block,
    blockFace: Direction = Direction.Up,
    faceLocation: Vector3 = { x: 0.5, y: 1.0, z: 0.5 },
  ): { canceled: boolean } {
    const inv = player.getComponent(EntityComponentTypes.Inventory) as EntityInventoryComponent | undefined;
    const held = inv?.container.getItem(player.selectedSlotIndex);
    const beforeEv: PlayerInteractWithBlockBeforeEvent = {
      block,
      blockFace,
      cancel: false,
      faceLocation,
      isFirstEvent: true,
      itemStack: held,
      player,
    };
    this.world.beforeEvents.playerInteractWithBlock.emit(beforeEv);
    if (beforeEv.cancel) {
      return { canceled: true };
    }
    this.world.afterEvents.playerInteractWithBlock.emit({
      beforeItemStack: held,
      block,
      blockFace,
      faceLocation,
      isFirstEvent: true,
      itemStack: inv?.container.getItem(player.selectedSlotIndex),
      player,
    });
    return { canceled: false };
  }

  pressButton(
    player: Player,
    button: InputButton,
    state: ButtonState = ButtonState.Pressed,
  ): void {
    player.inputInfo._setButtonState(button, state);
    if (button === InputButton.Sneak) {
      player.isSneaking = state === ButtonState.Pressed;
    } else if (button === InputButton.Jump) {
      player.isJumping = state === ButtonState.Pressed;
    }
    this.world.afterEvents.playerButtonInput.emit({
      button,
      newButtonState: state,
      player,
    });
  }

  selectHotbarSlot(player: Player, slot: number): void {
    const prev = player.selectedSlotIndex;
    player.selectedSlotIndex = slot;
    const inv = player.getComponent(EntityComponentTypes.Inventory) as EntityInventoryComponent | undefined;
    this.world.afterEvents.playerHotbarSelectedSlotChange.emit({
      itemStack: inv?.container.getItem(slot),
      newSlotSelected: slot,
      player,
      previousSlotSelected: prev,
    });
  }

  hurtEntity(
    targetEntity: Entity,
    amount: number,
    damageSource?: Partial<EntityDamageSource>,
  ): { canceled: boolean; finalDamage: number } {
    const src: EntityDamageSource = {
      cause: damageSource?.cause ?? EntityDamageCause.entityAttack,
      damagingEntity: damageSource?.damagingEntity,
      damagingProjectile: damageSource?.damagingProjectile,
    };
    const beforeEv: EntityHurtBeforeEvent = {
      cancel: false,
      damage: amount,
      damageSource: src,
      hurtEntity: targetEntity,
    };
    this.world.beforeEvents.entityHurt.emit(beforeEv);
    if (beforeEv.cancel) {
      return { canceled: true, finalDamage: 0 };
    }
    const finalDamage = Math.max(0, beforeEv.damage);
    const health = targetEntity.getComponent(EntityComponentTypes.Health) as
      | EntityHealthComponent
      | undefined;
    const prevHp = health?.currentValue ?? 0;
    if (health) {
      health.setCurrentValue(health.currentValue - finalDamage);
    }
    this.world.afterEvents.entityHurt.emit({
      damage: finalDamage,
      damageSource: src,
      hurtEntity: targetEntity,
    });
    if (health && prevHp > 0 && health.currentValue <= 0) {
      this.world.afterEvents.entityDie.emit({
        deadEntity: targetEntity,
        damageSource: src,
      });
    }
    return { canceled: false, finalDamage };
  }

  advanceTicks(count: number): void {
    const dt = 1 / TicksPerSecond;
    const ticks = Math.max(0, Math.floor(count));
    for (let i = 0; i < ticks; i++) {
      this._virtualTimeMs += 1000 / TicksPerSecond;
      this.system._stepOneTick();
      this.world.primitiveShapesManager._tick(dt);
      for (const s of this._sounds) {
        s.instance._tick(dt);
      }
      for (const p of this.world.getAllPlayers()) {
        p.camera._tick();
      }
    }
  }

  /**
   * Async tick stepper that flushes microtasks after each tick so chained
   * `await system.waitTicks(...)` coroutines (e.g. cinematics) settle deterministically.
   */
  async advanceTicksAsync(count: number): Promise<void> {
    const ticks = Math.max(0, Math.floor(count));
    for (let i = 0; i < ticks; i++) {
      this.advanceTicks(1);
      await Promise.resolve();
      await Promise.resolve();
    }
  }

  dispose(): void {
    this.system.clearAll();
    this.world.afterEvents.clearAll();
    this.world.beforeEvents.clearAll();
    this.world.primitiveShapesManager.removeAll();
    for (const s of this._sounds) {
      s.instance.stop();
    }
  }

  // --- Inspection Getters ---

  getActiveShapes(): PrimitiveShape[] {
    return this.world.primitiveShapesManager.getShapes();
  }

  getRecordedSounds(): RecordedSoundEvent[] {
    return [...this._sounds];
  }

  getActiveLoopingSounds(): SoundInstance[] {
    return this._sounds.filter((s) => s.instance.isLooping && s.instance.isActive).map((s) => s.instance);
  }

  getRecordedParticles(): RecordedParticleEvent[] {
    return [...this._particles];
  }

  getPropertyOverrides(playerId?: string): PropertyOverrideRecord[] {
    const all = [...this._propertyOverrides.values()];
    return playerId ? all.filter((r) => r.playerId === playerId) : all;
  }

  getPropertyOverride(
    playerId: string,
    targetEntityId: string,
    identifier: string,
  ): boolean | number | string | undefined {
    return this._propertyOverrides.get(`${playerId}:${targetEntityId}:${identifier}`)?.value;
  }

  getExecutedCommands(): ExecutedCommandRecord[] {
    return [...this._commands];
  }

  getHudState(playerId?: string): HudStateSnapshot | undefined {
    const players = this.world.getAllPlayers();
    const target = playerId ? players.find((p) => p.id === playerId) : players[0];
    return target ? target.onScreenDisplay._getSnapshot() : undefined;
  }

  getCameraHistory(playerId?: string): CameraEventRecord[] {
    return playerId
      ? this._cameraHistory.filter((c) => c.playerId === playerId)
      : [...this._cameraHistory];
  }

  getFogHistory(playerId?: string): FogEventRecord[] {
    return playerId ? this._fogHistory.filter((f) => f.playerId === playerId) : [...this._fogHistory];
  }

  getGraphicsHistory(): GraphicsCallRecord[] {
    return [...this._graphicsCalls];
  }
}

// ============================================================================
// 10. Zero-Leak `bootBedrockAddon` (Bun 1.2.14 Isolated ESM Boot Architecture)
// ============================================================================

const MC_EXTERNAL_MODULES = [
  '@minecraft/server',
  '@minecraft/server-ui',
  '@minecraft/server-graphics',
] as const;

let bootRunSequence = 0;

/** Retained for compatibility; AST-level per-run isolation bundles directly without stale template caches. */
export function clearAddonBundleCache(): void {
  // No-op: each bootBedrockAddon invocation isolates via an AST-level Bun.build plugin.
}

/**
 * Bundles the Bedrock addon entrypoint via an AST-level `Bun.build` plugin (`onResolve` +
 * virtual `onLoad` bridge) so ONLY genuine ESM imports, re-exports, bare imports, and
 * dynamic `import()` specifiers targeting `@minecraft/(server|server-ui|server-graphics)`
 * are isolated to `${runId}/${pkg}` — preserving every string literal, template literal,
 * regex literal, comment, and operator sequence with 100% JS/ESM lexical fidelity.
 */
async function bundleIsolatedAddon(
  entryAbsPath: string,
  runId: string,
  driver: BedrockRuntimeDriver,
): Promise<string> {
  const moduleMap: Record<string, Record<string, unknown>> = {
    '@minecraft/server': driver.serverModule,
    '@minecraft/server-ui': driver.serverUiModule,
    '@minecraft/server-graphics': driver.serverGraphicsModule,
  };
  const externals = MC_EXTERNAL_MODULES.map((pkg) => `${runId}/${pkg}`);

  const built = await Bun.build({
    entrypoints: [entryAbsPath],
    target: 'bun',
    format: 'esm',
    external: externals,
    plugins: [
      {
        name: 'spd-minecraft-isolate',
        setup(build) {
          build.onResolve(
            { filter: /^@minecraft\/(server|server-ui|server-graphics)$/ },
            (args) => ({ path: args.path, namespace: 'spd-mc-bridge' }),
          );
          build.onLoad(
            { filter: /.*/, namespace: 'spd-mc-bridge' },
            (args) => {
              const mod = moduleMap[args.path];
              if (!mod) {
                throw new Error(`Unknown virtual Bedrock module '${args.path}'`);
              }
              const exportNames = Object.keys(mod).filter((k) =>
                /^[A-Za-z_$][A-Za-z0-9_$]*$/.test(k),
              );
              const targetSpec = JSON.stringify(`${runId}/${args.path}`);
              const contents =
                exportNames.length > 0
                  ? `export { ${exportNames.join(', ')} } from ${targetSpec};\n`
                  : `import ${targetSpec};\n`;
              return { contents, loader: 'js' };
            },
          );
        },
      },
    ],
  });

  if (!built.success || built.outputs.length === 0) {
    const logs = built.logs.map((l) => l.message).join('\n');
    throw new Error(`Failed to bundle Bedrock addon entrypoint '${entryAbsPath}':\n${logs}`);
  }

  return await built.outputs[0]!.text();
}

export interface BootBedrockAddonOptions {
  /** Override entrypoint path (defaults to packs/behavior_pack/scripts/main.js -> packages/bedrock-adapter/src/main.ts). */
  entryFile?: string;
  /** Whether to automatically fire startup -> worldLoad -> playerSpawn (default: true). */
  fireLifecycle?: boolean;
  /** Whether to automatically create & spawn an initial player when fireLifecycle is true (default: true). */
  autoSpawnPlayer?: boolean;
  /** Pre-created player instance to spawn instead of creating a default player. */
  player?: Player;
  /** Optional player creation overrides when auto-spawning. */
  playerOptions?: Parameters<BedrockRuntimeDriver['createPlayer']>[0];
  /** Optional ticks to advance immediately after boot lifecycle (default: 0). */
  initialTicks?: number;
}

export interface BootedAddonHandle {
  readonly driver: BedrockRuntimeDriver;
  readonly player: Player | null;
  readonly runId: string;
  readonly entryFile: string;
  readonly moduleExports: Record<string, unknown>;
  dispose(): void;
}

/**
 * Boots the compiled Bedrock addon (or TS adapter entrypoint) inside an isolated
 * per-run ESM namespace bound exclusively to `driver`, guaranteeing ZERO cross-test
 * or concurrent-driver module leakage in Bun 1.2.14.
 */
export async function bootBedrockAddon(
  driver: BedrockRuntimeDriver,
  options: BootBedrockAddonOptions = {},
): Promise<BootedAddonHandle> {
  let entryFile: string;
  if (options.entryFile) {
    entryFile = path.resolve(options.entryFile);
    if (!fs.existsSync(entryFile)) {
      throw new ContractNotReadyError({
        contract: 'bedrock-addon-entrypoint',
        expectedPath: entryFile,
        milestone: 'M4',
        detail: `Requested addon entrypoint '${options.entryFile}' does not exist`,
      });
    }
  } else {
    entryFile = resolveAddonEntrypoint();
  }

  const runId = `spd-run-${++bootRunSequence}-${crypto.randomUUID().slice(0, 8)}`;
  const isolatedCode = await bundleIsolatedAddon(entryFile, runId, driver);

  mock.module(`${runId}/@minecraft/server`, () => driver.serverModule);
  mock.module(`${runId}/@minecraft/server-ui`, () => driver.serverUiModule);
  mock.module(`${runId}/@minecraft/server-graphics`, () => driver.serverGraphicsModule);

  const tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), 'spd-addon-boot-'));
  let moduleExports: Record<string, unknown>;
  try {
    fs.chmodSync(tmpDir, 0o700);
    const tmpEntry = path.join(tmpDir, `${runId}.mjs`);
    fs.writeFileSync(tmpEntry, isolatedCode, 'utf8');
    moduleExports = (await import(pathToFileURL(tmpEntry).href)) as Record<string, unknown>;
  } catch (err) {
    for (const pkg of MC_EXTERNAL_MODULES) {
      mock.module(`${runId}/${pkg}`, () => ({}));
    }
    throw err;
  } finally {
    fs.rmSync(tmpDir, { recursive: true, force: true });
  }

  let player: Player | null = options.player ?? null;
  if (options.fireLifecycle !== false) {
    driver.fireStartup();
    driver.fireWorldLoad();
    if (options.autoSpawnPlayer !== false) {
      if (!player) {
        player = driver.createPlayer(options.playerOptions);
      }
      driver.spawnPlayer(player, true);
    }
    if (options.initialTicks && options.initialTicks > 0) {
      driver.advanceTicks(options.initialTicks);
    }
  }

  let disposed = false;
  const dispose = (): void => {
    if (disposed) return;
    disposed = true;
    driver.dispose();
    for (const pkg of MC_EXTERNAL_MODULES) {
      mock.module(`${runId}/${pkg}`, () => ({}));
    }
  };

  return {
    driver,
    player,
    runId,
    entryFile,
    moduleExports,
    dispose,
  };
}
