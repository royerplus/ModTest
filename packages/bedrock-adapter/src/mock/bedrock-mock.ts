/**
 * Deterministic headless `@minecraft/server@2.11.0` test doubles for M3/M4 unit
 * & subsystem integration testing (Node 24 + Bun compatible, zero native bindings).
 *
 * Enforces real Bedrock `1.26.60.5` engine limits verified on BDS `1.26.65.1`:
 *  - `fillBlocks`: max `32,768` blocks per call
 *  - `primitiveShapesManager`: `maxShapes = 1000`
 *  - `tickingAreaManager`: `maxChunkCount = 100`
 *  - `setProperty`: optional 1-tick deferred read visibility (matching BDS `1.26.65.1`)
 */

import type { Vec2, Vec3 } from '@spd/shared';
import type {
  BedrockBlockLike,
  BedrockBlockPermutationLike,
  BedrockBlockRaycastHitLike,
  BedrockBlockRaycastOptionsLike,
  BedrockBlockVolumeLike,
  BedrockCameraAnimationOptionsLike,
  BedrockCameraFadeOptionsLike,
  BedrockCameraFovOptionsLike,
  BedrockCameraLike,
  BedrockCameraSetOptionsLike,
  BedrockCameraShakeOptionsLike,
  BedrockCatmullRomSplineLike,
  BedrockDimensionLike,
  BedrockEntityLike,
  BedrockEntityQueryOptionsLike,
  BedrockEntityRaycastHitLike,
  BedrockEntityRaycastOptionsLike,
  BedrockFactories,
  BedrockFogSettingsLike,
  BedrockInputInfoLike,
  BedrockInputPermissionsLike,
  BedrockLocatorBarLike,
  BedrockMolangVariableMapLike,
  BedrockPlayAnimationOptionsLike,
  BedrockPlayerLike,
  BedrockPlayerSoundOptionsLike,
  BedrockPrimitiveShapesManagerLike,
  BedrockRuntime,
  BedrockScreenDisplayLike,
  BedrockSoundInstanceLike,
  BedrockSystemAfterEventsLike,
  BedrockSystemLike,
  BedrockTeleportOptionsLike,
  BedrockTextPrimitiveLike,
  BedrockTickingAreaManagerLike,
  BedrockTickingAreaOptionsLike,
  BedrockTitleDisplayOptionsLike,
  BedrockWorldAfterEventsLike,
  BedrockWorldLike,
  BlockStateMap,
  ButtonStateKind,
  EntityHitEntityEventLike,
  EventSignalLike,
  HudElementCode,
  HudVisibilityCode,
  InputButtonKind,
  InputModeKind,
  InputPermissionCategoryCode,
  PlayerButtonInputEventLike,
  PlayerHotbarSlotChangeEventLike,
  PlayerInteractWithBlockEventLike,
  PlayerInteractWithEntityEventLike,
  PlayerLeaveEventLike,
  PlayerSpawnEventLike,
  PlayerSwingStartEventLike,
  RgbColor,
  RgbaColor,
  ScriptEventReceiveEventLike,
} from '../runtime/bedrock-types.ts';

export const BEDROCK_MAX_FILL_BLOCKS = 32_768;
export const BEDROCK_MAX_PRIMITIVE_SHAPES = 1000;
export const BEDROCK_MAX_TICKING_CHUNKS = 100;

export function blockKey(x: number, y: number, z: number): string {
  return `${Math.floor(x)},${Math.floor(y)},${Math.floor(z)}`;
}

export class MockEventSignal<TEvent> implements EventSignalLike<TEvent> {
  private readonly listeners = new Set<(event: TEvent) => void>();

  subscribe(callback: (event: TEvent) => void): (event: TEvent) => void {
    this.listeners.add(callback);
    return callback;
  }

  unsubscribe(callback: (event: TEvent) => void): void {
    this.listeners.delete(callback);
  }

  emit(event: TEvent): void {
    for (const cb of Array.from(this.listeners)) {
      cb(event);
    }
  }

  get listenerCount(): number {
    return this.listeners.size;
  }
}

export class MockBlockPermutation implements BedrockBlockPermutationLike {
  readonly type: { readonly id: string };
  private readonly states: BlockStateMap;

  constructor(blockId: string, states: BlockStateMap = {}) {
    this.type = { id: blockId };
    this.states = { ...states };
  }

  getAllStates(): BlockStateMap {
    return { ...this.states };
  }

  getState(stateName: string): string | number | boolean | undefined {
    return this.states[stateName];
  }
}

export class MockBlockVolume implements BedrockBlockVolumeLike {
  readonly from: Vec3;
  readonly to: Vec3;

  constructor(from: Vec3, to: Vec3) {
    this.from = { x: Math.floor(from.x), y: Math.floor(from.y), z: Math.floor(from.z) };
    this.to = { x: Math.floor(to.x), y: Math.floor(to.y), z: Math.floor(to.z) };
  }
}

export class MockBlock implements BedrockBlockLike {
  readonly location: Vec3;
  private readonly dimension: MockDimension;
  private _permutation: BedrockBlockPermutationLike;

  constructor(dimension: MockDimension, location: Vec3, permutation: BedrockBlockPermutationLike) {
    this.dimension = dimension;
    this.location = {
      x: Math.floor(location.x),
      y: Math.floor(location.y),
      z: Math.floor(location.z),
    };
    this._permutation = permutation;
  }

  get typeId(): string {
    return this._permutation.type.id;
  }

  get permutation(): BedrockBlockPermutationLike {
    return this._permutation;
  }

  get isAir(): boolean {
    return this._permutation.type.id === 'minecraft:air';
  }

  get isLiquid(): boolean {
    return (
      this._permutation.type.id === 'minecraft:water' ||
      this._permutation.type.id === 'spd:sewer_water'
    );
  }

  setPermutation(permutation: BedrockBlockPermutationLike): void {
    this._permutation = permutation;
    this.dimension.recordBlockWrite(this.location, permutation);
  }

  setType(blockType: string): void {
    this.setPermutation(new MockBlockPermutation(blockType));
  }
}

export class MockMolangVariableMap implements BedrockMolangVariableMapLike {
  readonly floats = new Map<string, number>();
  readonly colors = new Map<string, RgbaColor>();
  readonly vectors = new Map<string, Vec3>();

  private assertValidName(variableName: string): void {
    if (variableName.includes('.') && !variableName.startsWith('variable.')) {
      throw new Error("Variable name cannot contain '.' unless it is preceded by 'variable'.");
    }
  }

  setFloat(variableName: string, number: number): void {
    this.assertValidName(variableName);
    this.floats.set(variableName, number);
  }

  setColorRGB(variableName: string, color: RgbColor): void {
    this.assertValidName(variableName);
    this.colors.set(variableName, { ...color, alpha: 1 });
  }

  setColorRGBA(variableName: string, color: RgbaColor): void {
    this.assertValidName(variableName);
    this.colors.set(variableName, { ...color });
  }

  setVector3(variableName: string, vector: Vec3): void {
    this.assertValidName(variableName);
    this.vectors.set(variableName, { ...vector });
  }
}

export class MockTextPrimitive implements BedrockTextPrimitiveLike {
  private _location: Vec3;
  rotation: Vec3 = { x: 0, y: 0, z: 0 };
  scale = 1;
  private _text: string | { text?: string; translate?: string };
  useRotation = false;
  /** Matches empirical BDS `1.26.65.1` default (`false`). */
  depthTest = false;
  backfaceVisible = true;
  textBackfaceVisible = false;
  color: RgbaColor = { red: 1, green: 1, blue: 1, alpha: 1 };
  backgroundColorOverride?: RgbaColor;
  attachedTo?: BedrockEntityLike;
  visibleTo?: BedrockPlayerLike[];
  maximumRenderDistance?: number;

  constructor(location: Vec3, text: string) {
    this._location = { ...location };
    this._text = text;
  }

  get location(): Vec3 {
    return this._location;
  }

  get text(): string | { text?: string; translate?: string } {
    return this._text;
  }

  setLocation(location: Vec3): void {
    this._location = { x: location.x, y: location.y, z: location.z };
  }

  setText(text: string | { text?: string; translate?: string }): void {
    this._text = text;
  }
}

export class MockPrimitiveShapesManager implements BedrockPrimitiveShapesManagerLike {
  readonly maxShapes: number;
  private readonly shapes = new Set<BedrockTextPrimitiveLike>();
  readonly addHistory: BedrockTextPrimitiveLike[] = [];
  readonly removeHistory: BedrockTextPrimitiveLike[] = [];

  constructor(maxShapes = BEDROCK_MAX_PRIMITIVE_SHAPES) {
    this.maxShapes = maxShapes;
  }

  addText(text: BedrockTextPrimitiveLike): void {
    if (this.shapes.size >= this.maxShapes && !this.shapes.has(text)) {
      throw new Error(`PrimitiveShapeError: maxShapes (${this.maxShapes}) exceeded`);
    }
    this.shapes.add(text);
    this.addHistory.push(text);
  }

  removeText(text: BedrockTextPrimitiveLike): void {
    if (this.shapes.delete(text)) {
      this.removeHistory.push(text);
    }
  }

  removeAll(): void {
    for (const s of this.shapes) {
      this.removeHistory.push(s);
    }
    this.shapes.clear();
  }

  getShapes(): ReadonlyArray<BedrockTextPrimitiveLike> {
    return Array.from(this.shapes);
  }
}

export interface MockSoundFadeRecord {
  duration: number;
  targetVolume: number;
  tick: number;
}

export class MockSoundInstance implements BedrockSoundInstanceLike {
  readonly id: string;
  readonly soundEventId: string;
  readonly options: BedrockPlayerSoundOptionsLike;
  readonly fades: MockSoundFadeRecord[] = [];
  volume: number;
  pitch: number;
  paused = false;
  stopped = false;
  private readonly getTick: () => number;

  constructor(
    id: string,
    soundEventId: string,
    options: BedrockPlayerSoundOptionsLike,
    getTick: () => number,
  ) {
    this.id = id;
    this.soundEventId = soundEventId;
    this.options = { ...options };
    this.volume = options.volume ?? 1.0;
    this.pitch = options.pitch ?? 1.0;
    this.getTick = getTick;
  }

  fade(duration: number, targetVolume: number): void {
    if (duration < 0 || targetVolume < 0) {
      throw new Error('ArgumentOutOfBoundsError: fade args must be non-negative');
    }
    this.fades.push({ duration, targetVolume, tick: this.getTick() });
    this.volume = targetVolume;
  }

  setVolume(volume: number): void {
    if (volume < 0 || volume > 10) {
      throw new Error(`ArgumentOutOfBoundsError: volume ${volume}`);
    }
    this.volume = volume;
  }

  setPitch(pitch: number): void {
    if (pitch < 0.01 || pitch > 10) {
      throw new Error(`ArgumentOutOfBoundsError: pitch ${pitch}`);
    }
    this.pitch = pitch;
  }

  pause(): void {
    this.paused = true;
  }

  resume(): void {
    this.paused = false;
  }

  stop(): void {
    this.stopped = true;
  }
}

interface FogEntry {
  fogId: string;
  tag?: string;
}

export class MockFogSettings implements BedrockFogSettingsLike {
  private entries: FogEntry[] = [];
  readonly pushLog: Array<{ fogId: string; tag?: string }> = [];
  readonly removeLog: Array<string | undefined> = [];

  getStack(): string[] {
    return this.entries.map((e) => e.fogId);
  }

  getTags(): string[] {
    return this.entries.filter((e) => e.tag !== undefined).map((e) => e.tag!);
  }

  push(fogId: string, tag?: string): number {
    this.entries.push({ fogId, tag });
    this.pushLog.push({ fogId, tag });
    return this.entries.length;
  }

  pop(): string | undefined {
    return this.entries.pop()?.fogId;
  }

  remove(tag?: string): boolean {
    this.removeLog.push(tag);
    const before = this.entries.length;
    if (tag === undefined) {
      this.entries = [];
    } else {
      this.entries = this.entries.filter((e) => e.tag !== tag);
    }
    return this.entries.length !== before;
  }

  setStack(fogIds: string[]): void {
    this.entries = fogIds.map((fogId) => ({ fogId }));
  }
}

export class MockInputPermissions implements BedrockInputPermissionsLike {
  private readonly permissions = new Map<InputPermissionCategoryCode, boolean>();

  setPermissionCategory(
    permissionCategory: InputPermissionCategoryCode,
    isEnabled: boolean,
  ): void {
    this.permissions.set(permissionCategory, isEnabled);
  }

  isPermissionCategoryEnabled(permissionCategory: InputPermissionCategoryCode): boolean {
    return this.permissions.get(permissionCategory) ?? true;
  }
}

export class MockInputInfo implements BedrockInputInfoLike {
  lastInputModeUsed: InputModeKind = 'KeyboardAndMouse';
  private movementVec: Vec2 = { x: 0, y: 0 };
  private readonly buttons = new Map<InputButtonKind, ButtonStateKind>();

  setMovementVector(vec: Vec2): void {
    this.movementVec = { x: vec.x, y: vec.y };
  }

  getMovementVector(): Vec2 {
    return { ...this.movementVec };
  }

  setButtonState(button: InputButtonKind, state: ButtonStateKind): void {
    this.buttons.set(button, state);
  }

  getButtonState(button: InputButtonKind): ButtonStateKind {
    return this.buttons.get(button) ?? 'Released';
  }
}

export class MockScreenDisplay implements BedrockScreenDisplayLike {
  hiddenAllExcept: HudElementCode[] | null = null;
  hudResetCount = 0;
  readonly titles: Array<{ title: string; options?: BedrockTitleDisplayOptionsLike }> = [];
  readonly subtitles: string[] = [];
  readonly actionBars: string[] = [];
  private readonly hiddenElements = new Set<HudElementCode>();

  hideAllExcept(hudElements: HudElementCode[] = []): void {
    this.hiddenAllExcept = [...hudElements];
    this.hiddenElements.clear();
    for (let code = 0; code <= 12; code++) {
      if (!hudElements.includes(code as HudElementCode)) {
        this.hiddenElements.add(code as HudElementCode);
      }
    }
  }

  resetHudElementsVisibility(): void {
    this.hiddenAllExcept = null;
    this.hiddenElements.clear();
    this.hudResetCount += 1;
  }

  setHudVisibility(visible: HudVisibilityCode, hudElements: HudElementCode[] = []): void {
    for (const el of hudElements) {
      if (visible === 0) this.hiddenElements.add(el);
      else this.hiddenElements.delete(el);
    }
  }

  isElementHidden(el: HudElementCode): boolean {
    return this.hiddenElements.has(el);
  }

  setTitle(title: string, options?: BedrockTitleDisplayOptionsLike): void {
    this.titles.push({ title, options });
    if (options?.subtitle !== undefined) {
      this.subtitles.push(options.subtitle);
    }
  }

  updateSubtitle(subtitle: string): void {
    this.subtitles.push(subtitle);
  }

  setActionBar(text: string): void {
    this.actionBars.push(text);
  }

  get latestTitle(): string | undefined {
    return this.titles.at(-1)?.title;
  }

  get latestSubtitle(): string | undefined {
    return this.subtitles.at(-1);
  }

  get latestActionBar(): string | undefined {
    return this.actionBars.at(-1);
  }
}

export class MockLocatorBar implements BedrockLocatorBarLike {
  removeAllCalls = 0;

  removeAllWaypoints(): void {
    this.removeAllCalls += 1;
  }
}

export type MockCameraEvent =
  | { kind: 'setCamera'; preset: string; options?: BedrockCameraSetOptionsLike; tick: number }
  | { kind: 'clear'; tick: number }
  | { kind: 'fade'; options?: BedrockCameraFadeOptionsLike; tick: number }
  | { kind: 'addShake'; options: BedrockCameraShakeOptionsLike; tick: number }
  | { kind: 'stopShaking'; tick: number }
  | { kind: 'setFov'; options?: BedrockCameraFovOptionsLike; tick: number }
  | {
      kind: 'playAnimation';
      controlPoints: Vec3[];
      options: BedrockCameraAnimationOptionsLike;
      tick: number;
    };

export class MockCatmullRomSpline implements BedrockCatmullRomSplineLike {
  controlPoints: Vec3[] = [];
}

export class MockCamera implements BedrockCameraLike {
  readonly events: MockCameraEvent[] = [];
  activePreset: string | null = null;
  currentFov = 70;
  private readonly getTick: () => number;

  constructor(getTick: () => number) {
    this.getTick = getTick;
  }

  setCamera(cameraPreset: string, setOptions?: BedrockCameraSetOptionsLike): void {
    this.activePreset = cameraPreset;
    this.events.push({
      kind: 'setCamera',
      preset: cameraPreset,
      options: setOptions,
      tick: this.getTick(),
    });
  }

  clear(): void {
    this.activePreset = null;
    this.events.push({ kind: 'clear', tick: this.getTick() });
  }

  fade(fadeCameraOptions?: BedrockCameraFadeOptionsLike): void {
    this.events.push({ kind: 'fade', options: fadeCameraOptions, tick: this.getTick() });
  }

  addShake(shakeOptions: BedrockCameraShakeOptionsLike): void {
    this.events.push({ kind: 'addShake', options: shakeOptions, tick: this.getTick() });
  }

  stopShaking(): void {
    this.events.push({ kind: 'stopShaking', tick: this.getTick() });
  }

  setFov(fovCameraOptions?: BedrockCameraFovOptionsLike): void {
    if (fovCameraOptions?.fov !== undefined) {
      this.currentFov = fovCameraOptions.fov;
    } else {
      this.currentFov = 70;
    }
    this.events.push({ kind: 'setFov', options: fovCameraOptions, tick: this.getTick() });
  }

  playAnimation(
    splineType: BedrockCatmullRomSplineLike,
    cameraAnimationOptions: BedrockCameraAnimationOptionsLike,
  ): void {
    this.events.push({
      kind: 'playAnimation',
      controlPoints: splineType.controlPoints.map((p) => ({ ...p })),
      options: cameraAnimationOptions,
      tick: this.getTick(),
    });
  }
}

export class MockEntity implements BedrockEntityLike {
  readonly id: string;
  readonly typeId: string;
  readonly dimension: MockDimension;
  private _valid = true;
  private _location: Vec3;
  private _rotation: Vec2 = { x: 0, y: 0 };
  private readonly committedProps = new Map<string, boolean | number | string>();
  private readonly pendingProps = new Map<string, boolean | number | string>();
  readonly triggeredEvents: string[] = [];
  readonly playedAnimations: Array<{ name: string; options?: BedrockPlayAnimationOptionsLike }> = [];
  readonly deferPropertyReads: boolean;

  constructor(
    id: string,
    typeId: string,
    dimension: MockDimension,
    location: Vec3,
    deferPropertyReads = false,
  ) {
    this.id = id;
    this.typeId = typeId;
    this.dimension = dimension;
    this._location = { ...location };
    this.deferPropertyReads = deferPropertyReads;
  }

  get isValid(): boolean {
    return this._valid;
  }

  get location(): Vec3 {
    return { ...this._location };
  }

  getRotation(): Vec2 {
    return { ...this._rotation };
  }

  setRotation(rotation: Vec2): void {
    this._rotation = { x: rotation.x, y: rotation.y };
  }

  teleport(location: Vec3, teleportOptions?: BedrockTeleportOptionsLike): void {
    this._location = { ...location };
    if (teleportOptions?.rotation) {
      this._rotation = { ...teleportOptions.rotation };
    } else if (teleportOptions?.facingLocation) {
      const dx = teleportOptions.facingLocation.x - location.x;
      const dz = teleportOptions.facingLocation.z - location.z;
      const yaw = (Math.atan2(-dx, dz) * 180) / Math.PI;
      this._rotation = { x: this._rotation.x, y: yaw };
    }
  }

  setProperty(identifier: string, value: boolean | number | string): void {
    if (this.deferPropertyReads) {
      this.pendingProps.set(identifier, value);
    } else {
      this.committedProps.set(identifier, value);
    }
  }

  getProperty(identifier: string): boolean | number | string | undefined {
    return this.committedProps.get(identifier);
  }

  getLatestWrittenProperty(identifier: string): boolean | number | string | undefined {
    if (this.pendingProps.has(identifier)) return this.pendingProps.get(identifier);
    return this.committedProps.get(identifier);
  }

  flushPendingProperties(): void {
    for (const [k, v] of this.pendingProps.entries()) {
      this.committedProps.set(k, v);
    }
    this.pendingProps.clear();
  }

  triggerEvent(eventName: string): void {
    this.triggeredEvents.push(eventName);
  }

  playAnimation(animationName: string, options?: BedrockPlayAnimationOptionsLike): void {
    this.playedAnimations.push({ name: animationName, options });
  }

  remove(): void {
    this._valid = false;
    this.dimension.removeEntityInternal(this.id);
  }
}

export class MockPlayer extends MockEntity implements BedrockPlayerLike {
  readonly name: string;
  readonly camera: MockCamera;
  readonly fogSettings = new MockFogSettings();
  readonly inputPermissions = new MockInputPermissions();
  readonly inputInfo = new MockInputInfo();
  readonly onScreenDisplay = new MockScreenDisplay();
  readonly locatorBar = new MockLocatorBar();
  readonly soundHistory: MockSoundInstance[] = [];
  readonly propertyOverrides = new Map<string, Map<string, boolean | number | string>>();
  private soundSeq = 0;
  private readonly getTick: () => number;

  constructor(
    id: string,
    name: string,
    dimension: MockDimension,
    location: Vec3,
    getTick: () => number,
  ) {
    super(id, 'minecraft:player', dimension, location, false);
    this.name = name;
    this.getTick = getTick;
    this.camera = new MockCamera(getTick);
  }

  getHeadLocation(): Vec3 {
    const loc = this.location;
    return { x: loc.x, y: loc.y + 1.62, z: loc.z };
  }

  getViewDirection(): Vec3 {
    const rot = this.getRotation();
    const pitchRad = (rot.x * Math.PI) / 180;
    const yawRad = (rot.y * Math.PI) / 180;
    const cosPitch = Math.cos(pitchRad);
    return {
      x: -Math.sin(yawRad) * cosPitch,
      y: -Math.sin(pitchRad),
      z: Math.cos(yawRad) * cosPitch,
    };
  }

  /** Helper for tests: aims the player's camera directly at a 3D world point. */
  lookAt(target: Vec3): void {
    const head = this.getHeadLocation();
    const dx = target.x - head.x;
    const dy = target.y - head.y;
    const dz = target.z - head.z;
    const horiz = Math.hypot(dx, dz);
    const yaw = (Math.atan2(-dx, dz) * 180) / Math.PI;
    const pitch = (-Math.atan2(dy, horiz) * 180) / Math.PI;
    this.setRotation({ x: pitch, y: yaw });
  }

  getEntitiesFromViewDirection(
    options: BedrockEntityRaycastOptionsLike = {},
  ): BedrockEntityRaycastHitLike[] {
    const maxDist = options.maxDistance ?? 16;
    const origin = this.getHeadLocation();
    const dir = this.getViewDirection();
    const hits: BedrockEntityRaycastHitLike[] = [];

    for (const ent of this.dimension.getEntities()) {
      if (ent.id === this.id || !ent.isValid) continue;
      if (options.type && ent.typeId !== options.type) continue;
      // Sphere hit test around entity torso `(x, y + 0.85, z)` with radius `0.75m`
      const cx = ent.location.x - origin.x;
      const cy = ent.location.y + 0.85 - origin.y;
      const cz = ent.location.z - origin.z;
      const proj = cx * dir.x + cy * dir.y + cz * dir.z;
      if (proj <= 0 || proj > maxDist) continue;
      const perpSq = cx * cx + cy * cy + cz * cz - proj * proj;
      if (perpSq <= 0.75 * 0.75) {
        hits.push({ entity: ent, distance: proj });
      }
    }
    return hits.sort((a, b) => a.distance - b.distance);
  }

  playSound(
    soundId: string,
    soundOptions: BedrockPlayerSoundOptionsLike = {},
  ): MockSoundInstance {
    this.soundSeq += 1;
    const inst = new MockSoundInstance(
      `snd_${this.id}_${this.soundSeq}`,
      soundId,
      soundOptions,
      this.getTick,
    );
    this.soundHistory.push(inst);
    return inst;
  }

  setPropertyOverrideForEntity(
    targetEntity: BedrockEntityLike,
    identifier: string,
    value: boolean | number | string,
  ): void {
    let entityMap = this.propertyOverrides.get(targetEntity.id);
    if (!entityMap) {
      entityMap = new Map();
      this.propertyOverrides.set(targetEntity.id, entityMap);
    }
    entityMap.set(identifier, value);
  }

  getPropertyOverrideForEntity(
    entityId: string,
    identifier: string,
  ): boolean | number | string | undefined {
    return this.propertyOverrides.get(entityId)?.get(identifier);
  }
}

export interface MockParticleRecord {
  effectName: string;
  location: Vec3;
  floats: Record<string, number>;
  colors: Record<string, RgbaColor>;
  vectors: Record<string, Vec3>;
}

export interface MockFillCall {
  from: Vec3;
  to: Vec3;
  blockId: string;
  blockCount: number;
}

export class MockDimension implements BedrockDimensionLike {
  readonly id: string;
  private readonly blocks = new Map<string, BedrockBlockPermutationLike>();
  private readonly entities = new Map<string, MockEntity>();
  readonly particles: MockParticleRecord[] = [];
  readonly fillCalls: MockFillCall[] = [];
  readonly commands: string[] = [];
  private entitySeq = 0;
  deferEntityPropertyReads = false;

  constructor(id: string) {
    this.id = id;
  }

  recordBlockWrite(location: Vec3, permutation: BedrockBlockPermutationLike): void {
    const key = blockKey(location.x, location.y, location.z);
    if (permutation.type.id === 'minecraft:air') {
      this.blocks.delete(key);
    } else {
      this.blocks.set(key, permutation);
    }
  }

  getBlock(location: Vec3): MockBlock {
    const key = blockKey(location.x, location.y, location.z);
    const perm = this.blocks.get(key) ?? new MockBlockPermutation('minecraft:air');
    return new MockBlock(this, location, perm);
  }

  getBlockTypeAt(x: number, y: number, z: number): string {
    return this.blocks.get(blockKey(x, y, z))?.type.id ?? 'minecraft:air';
  }

  getBlockPermutationAt(x: number, y: number, z: number): BedrockBlockPermutationLike {
    return this.blocks.get(blockKey(x, y, z)) ?? new MockBlockPermutation('minecraft:air');
  }

  getNonAirBlockCount(): number {
    return this.blocks.size;
  }

  fillBlocks(
    volume: BedrockBlockVolumeLike,
    block: BedrockBlockPermutationLike | string,
  ): { blockCount: number } {
    const minX = Math.min(Math.floor(volume.from.x), Math.floor(volume.to.x));
    const maxX = Math.max(Math.floor(volume.from.x), Math.floor(volume.to.x));
    const minY = Math.min(Math.floor(volume.from.y), Math.floor(volume.to.y));
    const maxY = Math.max(Math.floor(volume.from.y), Math.floor(volume.to.y));
    const minZ = Math.min(Math.floor(volume.from.z), Math.floor(volume.to.z));
    const maxZ = Math.max(Math.floor(volume.from.z), Math.floor(volume.to.z));

    const count = (maxX - minX + 1) * (maxY - minY + 1) * (maxZ - minZ + 1);
    if (count > BEDROCK_MAX_FILL_BLOCKS) {
      throw new Error(
        `fillBlocks volume ${count} exceeds Bedrock 1.26.60 limit of ${BEDROCK_MAX_FILL_BLOCKS}`,
      );
    }

    const perm =
      typeof block === 'string' ? new MockBlockPermutation(block) : block;

    for (let x = minX; x <= maxX; x++) {
      for (let y = minY; y <= maxY; y++) {
        for (let z = minZ; z <= maxZ; z++) {
          this.recordBlockWrite({ x, y, z }, perm);
        }
      }
    }

    this.fillCalls.push({
      from: { x: minX, y: minY, z: minZ },
      to: { x: maxX, y: maxY, z: maxZ },
      blockId: perm.type.id,
      blockCount: count,
    });
    return { blockCount: count };
  }

  spawnEntity(identifier: string, location: Vec3): MockEntity {
    this.entitySeq += 1;
    const ent = new MockEntity(
      `ent_${this.entitySeq}`,
      identifier,
      this,
      location,
      this.deferEntityPropertyReads,
    );
    this.entities.set(ent.id, ent);
    return ent;
  }

  registerPlayer(player: MockPlayer): void {
    this.entities.set(player.id, player);
  }

  removeEntityInternal(id: string): void {
    this.entities.delete(id);
  }

  getEntityById(id: string): MockEntity | undefined {
    return this.entities.get(id);
  }

  flushAllEntityProperties(): void {
    for (const ent of this.entities.values()) {
      ent.flushPendingProperties();
    }
  }

  spawnParticle(
    effectName: string,
    location: Vec3,
    molangVariables?: BedrockMolangVariableMapLike,
  ): void {
    const mockVars = molangVariables instanceof MockMolangVariableMap ? molangVariables : null;
    this.particles.push({
      effectName,
      location: { ...location },
      floats: mockVars ? Object.fromEntries(mockVars.floats.entries()) : {},
      colors: mockVars ? Object.fromEntries(mockVars.colors.entries()) : {},
      vectors: mockVars ? Object.fromEntries(mockVars.vectors.entries()) : {},
    });
  }

  getBlockFromRay(
    location: Vec3,
    direction: Vec3,
    options: BedrockBlockRaycastOptionsLike = {},
  ): BedrockBlockRaycastHitLike | undefined {
    const maxDist = options.maxDistance ?? 16;
    const len = Math.hypot(direction.x, direction.y, direction.z);
    if (len < 1e-6 || maxDist <= 0) return undefined;
    const dx = direction.x / len;
    const dy = direction.y / len;
    const dz = direction.z / len;

    const step = 0.05;
    for (let t = step; t <= maxDist; t += step) {
      const px = location.x + dx * t;
      const py = location.y + dy * t;
      const pz = location.z + dz * t;
      const bx = Math.floor(px);
      const by = Math.floor(py);
      const bz = Math.floor(pz);
      const perm = this.blocks.get(blockKey(bx, by, bz));
      if (!perm || perm.type.id === 'minecraft:air') continue;
      const isLiquid =
        perm.type.id === 'minecraft:water' || perm.type.id === 'spd:sewer_water';
      if (isLiquid && !options.includeLiquidBlocks) continue;
      const isPassable = perm.type.id === 'spd:sewer_high_grass';
      if (isPassable && !options.includePassableBlocks) continue;

      return {
        block: new MockBlock(this, { x: bx, y: by, z: bz }, perm),
        face: 'North',
        faceLocation: { x: px - bx, y: py - by, z: pz - bz },
      };
    }
    return undefined;
  }

  getEntities(options?: BedrockEntityQueryOptionsLike): MockEntity[] {
    const out: MockEntity[] = [];
    for (const ent of this.entities.values()) {
      if (!ent.isValid) continue;
      if (options?.type && ent.typeId !== options.type) continue;
      if (options?.location && options.maxDistance !== undefined) {
        const d = Math.hypot(
          ent.location.x - options.location.x,
          ent.location.y - options.location.y,
          ent.location.z - options.location.z,
        );
        if (d > options.maxDistance) continue;
      }
      if (options?.location && options.volume) {
        const minX = Math.min(options.location.x, options.location.x + options.volume.x);
        const maxX = Math.max(options.location.x, options.location.x + options.volume.x);
        const minY = Math.min(options.location.y, options.location.y + options.volume.y);
        const maxY = Math.max(options.location.y, options.location.y + options.volume.y);
        const minZ = Math.min(options.location.z, options.location.z + options.volume.z);
        const maxZ = Math.max(options.location.z, options.location.z + options.volume.z);
        const loc = ent.location;
        if (
          loc.x < minX ||
          loc.x > maxX ||
          loc.y < minY ||
          loc.y > maxY ||
          loc.z < minZ ||
          loc.z > maxZ
        ) {
          continue;
        }
      }
      out.push(ent);
    }
    return out;
  }

  runCommand(commandString: string): { successCount: number } {
    this.commands.push(commandString);
    return { successCount: 1 };
  }
}

interface MockTickingAreaEntry {
  identifier: string;
  options: BedrockTickingAreaOptionsLike;
  chunkCount: number;
}

export class MockTickingAreaManager implements BedrockTickingAreaManagerLike {
  readonly maxChunkCount: number;
  private readonly areas = new Map<string, MockTickingAreaEntry>();

  constructor(maxChunkCount = BEDROCK_MAX_TICKING_CHUNKS) {
    this.maxChunkCount = maxChunkCount;
  }

  get chunkCount(): number {
    let total = 0;
    for (const area of this.areas.values()) {
      total += area.chunkCount;
    }
    return total;
  }

  hasTickingArea(identifier: string): boolean {
    return this.areas.has(identifier);
  }

  getActiveIds(): string[] {
    return Array.from(this.areas.keys());
  }

  async createTickingArea(
    identifier: string,
    options: BedrockTickingAreaOptionsLike,
  ): Promise<void> {
    const minChunkX = Math.floor(Math.min(options.from.x, options.to.x) / 16);
    const maxChunkX = Math.floor(Math.max(options.from.x, options.to.x) / 16);
    const minChunkZ = Math.floor(Math.min(options.from.z, options.to.z) / 16);
    const maxChunkZ = Math.floor(Math.max(options.from.z, options.to.z) / 16);
    const chunks = (maxChunkX - minChunkX + 1) * (maxChunkZ - minChunkZ + 1);

    const existingChunks = this.areas.get(identifier)?.chunkCount ?? 0;
    if (this.chunkCount - existingChunks + chunks > this.maxChunkCount) {
      throw new Error(
        `TickingAreaError: chunk count ${this.chunkCount - existingChunks + chunks} exceeds max ${this.maxChunkCount}`,
      );
    }

    this.areas.set(identifier, {
      identifier,
      options: {
        dimension: options.dimension,
        from: { ...options.from },
        to: { ...options.to },
      },
      chunkCount: chunks,
    });
  }

  removeTickingArea(identifier: string): void {
    this.areas.delete(identifier);
  }
}

interface ScheduledTask {
  id: number;
  nextTick: number;
  interval: number | null;
  callback: () => void;
}

export class MockSystemAfterEvents implements BedrockSystemAfterEventsLike {
  readonly scriptEventReceive = new MockEventSignal<ScriptEventReceiveEventLike>();
}

export class MockSystem implements BedrockSystemLike {
  readonly afterEvents = new MockSystemAfterEvents();
  private _tick = 0;
  private taskSeq = 0;
  private readonly tasks = new Map<number, ScheduledTask>();
  private readonly onTickHooks: Array<() => void> = [];

  get currentTick(): number {
    return this._tick;
  }

  addOnTickHook(hook: () => void): void {
    this.onTickHooks.push(hook);
  }

  runTimeout(callback: () => void, tickDelay = 1): number {
    this.taskSeq += 1;
    const delay = Math.max(1, Math.floor(tickDelay));
    this.tasks.set(this.taskSeq, {
      id: this.taskSeq,
      nextTick: this._tick + delay,
      interval: null,
      callback,
    });
    return this.taskSeq;
  }

  runInterval(callback: () => void, tickInterval = 1): number {
    this.taskSeq += 1;
    const interval = Math.max(1, Math.floor(tickInterval));
    this.tasks.set(this.taskSeq, {
      id: this.taskSeq,
      nextTick: this._tick + interval,
      interval,
      callback,
    });
    return this.taskSeq;
  }

  clearRun(runId: number): void {
    this.tasks.delete(runId);
  }

  get pendingTaskCount(): number {
    return this.tasks.size;
  }

  tick(): void {
    this._tick += 1;
    for (const hook of this.onTickHooks) {
      hook();
    }
    const due = Array.from(this.tasks.values())
      .filter((t) => t.nextTick <= this._tick)
      .sort((a, b) => a.id - b.id);

    for (const task of due) {
      if (!this.tasks.has(task.id)) continue;
      if (task.interval === null) {
        this.tasks.delete(task.id);
      } else {
        task.nextTick = this._tick + task.interval;
      }
      task.callback();
    }
  }

  tickMany(ticks: number): void {
    for (let i = 0; i < ticks; i++) {
      this.tick();
    }
  }

  async tickManyAsync(ticks: number): Promise<void> {
    for (let i = 0; i < ticks; i++) {
      this.tick();
      await Promise.resolve();
    }
  }
}

export class MockWorldAfterEvents implements BedrockWorldAfterEventsLike {
  readonly playerSwingStart = new MockEventSignal<PlayerSwingStartEventLike>();
  readonly entityHitEntity = new MockEventSignal<EntityHitEntityEventLike>();
  readonly playerInteractWithEntity = new MockEventSignal<PlayerInteractWithEntityEventLike>();
  readonly playerInteractWithBlock = new MockEventSignal<PlayerInteractWithBlockEventLike>();
  readonly playerButtonInput = new MockEventSignal<PlayerButtonInputEventLike>();
  readonly playerHotbarSelectedSlotChange = new MockEventSignal<PlayerHotbarSlotChangeEventLike>();
  readonly playerSpawn = new MockEventSignal<PlayerSpawnEventLike>();
  readonly playerLeave = new MockEventSignal<PlayerLeaveEventLike>();
}

export class MockWorld implements BedrockWorldLike {
  readonly primitiveShapesManager = new MockPrimitiveShapesManager();
  readonly tickingAreaManager = new MockTickingAreaManager();
  readonly afterEvents = new MockWorldAfterEvents();
  private readonly dimensions = new Map<string, MockDimension>();
  private readonly players = new Map<string, MockPlayer>();
  private readonly dynamicProps = new Map<string, boolean | number | string | Vec3>();

  constructor() {
    this.dimensions.set('overworld', new MockDimension('minecraft:overworld'));
  }

  getDimension(dimensionId: string): MockDimension {
    const normalized = dimensionId.replace(/^minecraft:/, '');
    let dim = this.dimensions.get(normalized);
    if (!dim) {
      dim = new MockDimension(`minecraft:${normalized}`);
      this.dimensions.set(normalized, dim);
    }
    return dim;
  }

  addPlayer(player: MockPlayer): void {
    this.players.set(player.id, player);
    player.dimension.registerPlayer(player);
  }

  removePlayer(playerId: string): void {
    const p = this.players.get(playerId);
    if (p) {
      this.players.delete(playerId);
      p.dimension.removeEntityInternal(playerId);
    }
  }

  getAllPlayers(): MockPlayer[] {
    return Array.from(this.players.values());
  }

  getEntity(id: string): MockEntity | undefined {
    for (const dim of this.dimensions.values()) {
      const found = dim.getEntityById(id);
      if (found) return found;
    }
    return undefined;
  }

  getDynamicProperty(identifier: string): boolean | number | string | Vec3 | undefined {
    return this.dynamicProps.get(identifier);
  }

  setDynamicProperty(identifier: string, value?: boolean | number | string | Vec3): void {
    if (value === undefined) {
      this.dynamicProps.delete(identifier);
    } else {
      this.dynamicProps.set(identifier, value);
    }
  }
}

export function createMockFactories(): BedrockFactories {
  return {
    createBlockVolume(from: Vec3, to: Vec3): MockBlockVolume {
      return new MockBlockVolume(from, to);
    },
    resolvePermutation(blockId: string, states?: BlockStateMap): MockBlockPermutation {
      return new MockBlockPermutation(blockId, states);
    },
    createMolangVariableMap(): MockMolangVariableMap {
      return new MockMolangVariableMap();
    },
    createTextPrimitive(location: Vec3, text: string): MockTextPrimitive {
      return new MockTextPrimitive(location, text);
    },
    createCatmullRomSpline(controlPoints?: Vec3[]): MockCatmullRomSpline {
      const spline = new MockCatmullRomSpline();
      if (controlPoints) {
        spline.controlPoints = controlPoints.map((p) => ({ ...p }));
      }
      return spline;
    },
  };
}

export interface MockRuntimeBundle {
  runtime: BedrockRuntime;
  world: MockWorld;
  dimension: MockDimension;
  system: MockSystem;
  player: MockPlayer;
  spawnMockPlayer(id: string, name: string, location?: Vec3): MockPlayer;
}

export function createMockBedrockRuntime(): MockRuntimeBundle {
  const world = new MockWorld();
  const dimension = world.getDimension('overworld');
  const system = new MockSystem();
  system.addOnTickHook(() => {
    dimension.flushAllEntityProperties();
  });
  const factories = createMockFactories();

  const spawnMockPlayer = (
    id: string,
    name: string,
    location: Vec3 = { x: 0.5, y: 100.0, z: 0.5 },
  ): MockPlayer => {
    const p = new MockPlayer(id, name, dimension, location, () => system.currentTick);
    world.addPlayer(p);
    return p;
  };

  const player = spawnMockPlayer('player_1', 'Hero');

  return {
    runtime: { world, system, factories },
    world,
    dimension,
    system,
    player,
    spawnMockPlayer,
  };
}
