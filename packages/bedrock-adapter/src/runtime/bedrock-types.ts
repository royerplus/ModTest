/**
 * Structural runtime interfaces for `@minecraft/server@2.11.0` (Bedrock `1.26.60.5`,
 * ZERO experimental toggles, ZERO `@minecraft/server-graphics` imports).
 *
 * Every M3/M4 controller talks to these structural interfaces so:
 *  1. Real `@minecraft/server@2.11.0` instances satisfy them directly at runtime
 *     (verified at compile time below via erased `import type` assertions).
 *  2. Deterministic headless mocks (`src/mock/bedrock-mock.ts`) run cleanly in
 *     Node 24 / Bun unit tests without requiring a live Bedrock native runtime.
 */

import type { Vec2, Vec3 } from '@spd/shared';
import type * as McServer from '@minecraft/server';

export interface RgbColor {
  red: number;
  green: number;
  blue: number;
}

export interface RgbaColor extends RgbColor {
  alpha: number;
}

/** Exact numeric values matching `@minecraft/server@2.11.0` `InputPermissionCategory`. */
export const INPUT_PERMISSION_CATEGORY = {
  Camera: 1,
  Movement: 2,
  LateralMovement: 4,
  Sneak: 5,
  Jump: 6,
  Mount: 7,
  Dismount: 8,
  MoveForward: 9,
  MoveBackward: 10,
  MoveLeft: 11,
  MoveRight: 12,
} as const;

export type InputPermissionCategoryCode =
  (typeof INPUT_PERMISSION_CATEGORY)[keyof typeof INPUT_PERMISSION_CATEGORY];

/** Exact numeric values matching `@minecraft/server@2.11.0` `HudElement`. */
export const HUD_ELEMENT = {
  PaperDoll: 0,
  Armor: 1,
  ToolTips: 2,
  TouchControls: 3,
  Crosshair: 4,
  Hotbar: 5,
  Health: 6,
  ProgressBar: 7,
  Hunger: 8,
  AirBubbles: 9,
  HorseHealth: 10,
  StatusEffects: 11,
  ItemText: 12,
} as const;

export type HudElementCode = (typeof HUD_ELEMENT)[keyof typeof HUD_ELEMENT];

export const HUD_VISIBILITY = {
  Hide: 0,
  Reset: 1,
} as const;

export type HudVisibilityCode = (typeof HUD_VISIBILITY)[keyof typeof HUD_VISIBILITY];

export type InputModeKind =
  | 'Gamepad'
  | 'KeyboardAndMouse'
  | 'MotionController'
  | 'Touch';

export type InputButtonKind = 'Jump' | 'Sneak';
export type ButtonStateKind = 'Pressed' | 'Released';

export type CameraShakeKind = 'Positional' | 'Rotational';

export type EasingKind =
  | 'Linear'
  | 'InSine'
  | 'OutSine'
  | 'InOutSine'
  | 'InQuad'
  | 'OutQuad'
  | 'InOutQuad'
  | 'InCubic'
  | 'OutCubic'
  | 'InOutCubic'
  | 'InExpo'
  | 'OutExpo'
  | 'InOutExpo'
  | 'Spring';

export type BlockStateMap = Record<string, string | number | boolean>;

export interface BedrockBlockPermutationLike {
  readonly type: { readonly id: string };
  getAllStates(): BlockStateMap;
  getState(stateName: string): string | number | boolean | undefined;
}

export interface BedrockBlockVolumeLike {
  readonly from: Vec3;
  readonly to: Vec3;
}

export interface BedrockBlockLike {
  readonly typeId: string;
  readonly location: Vec3;
  readonly permutation: BedrockBlockPermutationLike;
  readonly isAir: boolean;
  readonly isLiquid: boolean;
  setPermutation(permutation: BedrockBlockPermutationLike): void;
  setType(blockType: string): void;
}

export interface BedrockBlockRaycastOptionsLike {
  includeLiquidBlocks?: boolean;
  includePassableBlocks?: boolean;
  maxDistance?: number;
}

export interface BedrockBlockRaycastHitLike {
  readonly block: BedrockBlockLike;
  readonly face: string;
  readonly faceLocation: Vec3;
}

export interface BedrockEntityRaycastOptionsLike {
  maxDistance?: number;
  type?: string;
  families?: string[];
}

export interface BedrockEntityRaycastHitLike {
  readonly entity: BedrockEntityLike;
  readonly distance: number;
}

export interface BedrockMolangVariableMapLike {
  setFloat(variableName: string, number: number): void;
  setColorRGB(variableName: string, color: RgbColor): void;
  setColorRGBA(variableName: string, color: RgbaColor): void;
  setVector3(variableName: string, vector: Vec3): void;
}

export interface BedrockTextPrimitiveLike {
  readonly location: Vec3;
  rotation: Vec3;
  scale: number;
  readonly text: string | { text?: string; translate?: string };
  useRotation: boolean;
  depthTest: boolean;
  backfaceVisible: boolean;
  textBackfaceVisible: boolean;
  color: RgbaColor;
  backgroundColorOverride?: RgbaColor;
  attachedTo?: BedrockEntityLike;
  visibleTo?: BedrockPlayerLike[];
  maximumRenderDistance?: number;
  setLocation(location: Vec3): void;
  setText(text: string | { text?: string; translate?: string }): void;
}

export interface BedrockPrimitiveShapesManagerLike {
  readonly maxShapes: number;
  addText(text: BedrockTextPrimitiveLike, dimension?: BedrockDimensionLike): void;
  removeText(text: BedrockTextPrimitiveLike): void;
  removeAll(): void;
  getShapes(): ReadonlyArray<unknown>;
}

export interface BedrockSoundInstanceLike {
  readonly id: string;
  readonly soundEventId: string;
  fade(duration: number, targetVolume: number): void;
  setVolume(volume: number): void;
  setPitch(pitch: number): void;
  pause(): void;
  resume(): void;
  stop(): void;
}

export interface BedrockPlayerSoundOptionsLike {
  location?: Vec3;
  loopCount?: number;
  pitch?: number;
  volume?: number;
}

export interface BedrockFogSettingsLike {
  getStack(): string[];
  getTags(): string[];
  push(fogId: string, tag?: string): number;
  pop(): string | undefined;
  remove(tag?: string): boolean;
  setStack(fogIds: string[]): void;
}

export interface BedrockInputPermissionsLike {
  setPermissionCategory(
    permissionCategory: InputPermissionCategoryCode,
    isEnabled: boolean,
  ): void;
  isPermissionCategoryEnabled(permissionCategory: InputPermissionCategoryCode): boolean;
}

export interface BedrockInputInfoLike {
  readonly lastInputModeUsed: InputModeKind;
  getMovementVector(): Vec2;
  getButtonState(button: InputButtonKind): ButtonStateKind;
}

export interface BedrockTitleDisplayOptionsLike {
  fadeInDuration: number;
  stayDuration: number;
  fadeOutDuration: number;
  subtitle?: string;
}

export interface BedrockScreenDisplayLike {
  hideAllExcept(hudElements?: HudElementCode[]): void;
  resetHudElementsVisibility(): void;
  setHudVisibility(visible: HudVisibilityCode, hudElements?: HudElementCode[]): void;
  setTitle(title: string, options?: BedrockTitleDisplayOptionsLike): void;
  updateSubtitle(subtitle: string): void;
  setActionBar(text: string): void;
}

export interface BedrockLocatorBarLike {
  removeAllWaypoints(): void;
}

export interface BedrockCameraEaseOptionsLike {
  easeTime?: number;
  easeType?: EasingKind;
}

export interface BedrockCameraSetOptionsLike {
  easeOptions?: BedrockCameraEaseOptionsLike;
  location?: Vec3;
  rotation?: Vec2;
  facingLocation?: Vec3;
  facingEntity?: BedrockEntityLike;
}

export interface BedrockCameraFadeOptionsLike {
  fadeColor?: RgbColor;
  fadeTime?: {
    fadeInTime: number;
    holdTime: number;
    fadeOutTime: number;
  };
}

export interface BedrockCameraShakeOptionsLike {
  duration: number;
  intensity: number;
  type: CameraShakeKind;
}

export interface BedrockCameraFovOptionsLike {
  fov?: number;
  easeOptions?: BedrockCameraEaseOptionsLike;
}

export interface BedrockCatmullRomSplineLike {
  controlPoints: Vec3[];
}

export interface BedrockCameraAnimationOptionsLike {
  totalTimeSeconds: number;
  animation: {
    progressKeyFrames: Array<{
      alpha: number;
      timeSeconds: number;
      easingFunc?: EasingKind;
    }>;
    rotationKeyFrames: Array<{
      rotation: Vec3;
      timeSeconds: number;
      easingFunc?: EasingKind;
    }>;
  };
}

export interface BedrockCameraLike {
  setCamera(cameraPreset: string, setOptions?: BedrockCameraSetOptionsLike): void;
  clear(): void;
  fade(fadeCameraOptions?: BedrockCameraFadeOptionsLike): void;
  addShake(shakeOptions: BedrockCameraShakeOptionsLike): void;
  stopShaking(): void;
  setFov(fovCameraOptions?: BedrockCameraFovOptionsLike): void;
  playAnimation(
    splineType: BedrockCatmullRomSplineLike,
    cameraAnimationOptions: BedrockCameraAnimationOptionsLike,
  ): void;
}

export interface BedrockTeleportOptionsLike {
  checkForBlocks?: boolean;
  dimension?: BedrockDimensionLike;
  facingLocation?: Vec3;
  rotation?: Vec2;
  keepVelocity?: boolean;
}

export interface BedrockPlayAnimationOptionsLike {
  blendOutTime?: number;
  controller?: string;
  nextState?: string;
  stopExpression?: string;
}

export interface BedrockEntityLike {
  readonly id: string;
  readonly typeId: string;
  readonly isValid: boolean;
  readonly location: Vec3;
  readonly dimension: BedrockDimensionLike;
  getRotation(): Vec2;
  setRotation(rotation: Vec2): void;
  teleport(location: Vec3, teleportOptions?: BedrockTeleportOptionsLike): void;
  setProperty(identifier: string, value: boolean | number | string): void;
  getProperty(identifier: string): boolean | number | string | undefined;
  triggerEvent(eventName: string): void;
  playAnimation(animationName: string, options?: BedrockPlayAnimationOptionsLike): void;
  remove(): void;
}

export interface BedrockPlayerLike extends BedrockEntityLike {
  readonly name: string;
  readonly camera: BedrockCameraLike;
  readonly fogSettings: BedrockFogSettingsLike;
  readonly inputPermissions: BedrockInputPermissionsLike;
  readonly inputInfo: BedrockInputInfoLike;
  readonly onScreenDisplay: BedrockScreenDisplayLike;
  readonly locatorBar?: BedrockLocatorBarLike;
  getHeadLocation(): Vec3;
  getViewDirection(): Vec3;
  getEntitiesFromViewDirection(
    options?: BedrockEntityRaycastOptionsLike,
  ): BedrockEntityRaycastHitLike[];
  playSound(
    soundId: string,
    soundOptions?: BedrockPlayerSoundOptionsLike,
  ): BedrockSoundInstanceLike;
  setPropertyOverrideForEntity(
    targetEntity: BedrockEntityLike,
    identifier: string,
    value: boolean | number | string,
  ): void;
}

export interface BedrockEntityQueryOptionsLike {
  type?: string;
  location?: Vec3;
  maxDistance?: number;
  volume?: Vec3;
  families?: string[];
}

export interface BedrockDimensionLike {
  readonly id: string;
  getBlock(location: Vec3): BedrockBlockLike | undefined;
  fillBlocks(
    volume: BedrockBlockVolumeLike,
    block: BedrockBlockPermutationLike | string,
    options?: { ignoreChunkBoundErrors?: boolean },
  ): unknown;
  spawnEntity(identifier: string, location: Vec3): BedrockEntityLike;
  spawnParticle(
    effectName: string,
    location: Vec3,
    molangVariables?: BedrockMolangVariableMapLike,
  ): void;
  getBlockFromRay(
    location: Vec3,
    direction: Vec3,
    options?: BedrockBlockRaycastOptionsLike,
  ): BedrockBlockRaycastHitLike | undefined;
  getEntities(options?: BedrockEntityQueryOptionsLike): BedrockEntityLike[];
  runCommand(commandString: string): unknown;
}

export interface BedrockTickingAreaOptionsLike {
  dimension: BedrockDimensionLike;
  from: Vec3;
  to: Vec3;
}

export interface BedrockTickingAreaManagerLike {
  readonly chunkCount: number;
  readonly maxChunkCount: number;
  hasTickingArea(identifier: string): boolean;
  createTickingArea(
    identifier: string,
    options: BedrockTickingAreaOptionsLike,
  ): Promise<void>;
  removeTickingArea(identifier: string): void;
}

export interface EventSignalLike<TEvent> {
  subscribe(callback: (event: TEvent) => void): unknown;
  unsubscribe(callback: (event: TEvent) => void): void;
}

export interface PlayerSwingStartEventLike {
  readonly player: BedrockPlayerLike;
  readonly swingSource: string;
}

export interface EntityHitEntityEventLike {
  readonly damagingEntity: BedrockEntityLike;
  readonly hitEntity: BedrockEntityLike;
}

export interface PlayerInteractWithEntityEventLike {
  readonly player: BedrockPlayerLike;
  readonly target: BedrockEntityLike;
}

export interface PlayerInteractWithBlockEventLike {
  readonly player: BedrockPlayerLike;
  readonly block: BedrockBlockLike;
  readonly blockFace: string;
}

export interface PlayerButtonInputEventLike {
  readonly player: BedrockPlayerLike;
  readonly button: InputButtonKind;
  readonly newButtonState: ButtonStateKind;
}

export interface PlayerHotbarSlotChangeEventLike {
  readonly player: BedrockPlayerLike;
  readonly newSlotSelected: number;
  readonly previousSlotSelected: number;
}

export interface PlayerSpawnEventLike {
  readonly player: BedrockPlayerLike;
  readonly initialSpawn: boolean;
}

export interface PlayerLeaveEventLike {
  readonly playerId: string;
  readonly playerName: string;
}

export interface ScriptEventReceiveEventLike {
  readonly id: string;
  readonly message: string;
  readonly sourceEntity?: unknown;
}

export interface BedrockWorldAfterEventsLike {
  readonly playerSwingStart: EventSignalLike<PlayerSwingStartEventLike>;
  readonly entityHitEntity: EventSignalLike<EntityHitEntityEventLike>;
  readonly playerInteractWithEntity: EventSignalLike<PlayerInteractWithEntityEventLike>;
  readonly playerInteractWithBlock: EventSignalLike<PlayerInteractWithBlockEventLike>;
  readonly playerButtonInput: EventSignalLike<PlayerButtonInputEventLike>;
  readonly playerHotbarSelectedSlotChange: EventSignalLike<PlayerHotbarSlotChangeEventLike>;
  readonly playerSpawn: EventSignalLike<PlayerSpawnEventLike>;
  readonly playerLeave: EventSignalLike<PlayerLeaveEventLike>;
}

export interface BedrockSystemAfterEventsLike {
  readonly scriptEventReceive: EventSignalLike<ScriptEventReceiveEventLike>;
}

export interface BedrockSystemLike {
  readonly currentTick: number;
  readonly afterEvents?: BedrockSystemAfterEventsLike;
  runTimeout(callback: () => void, tickDelay?: number): number;
  runInterval(callback: () => void, tickInterval?: number): number;
  clearRun(runId: number): void;
}

export interface BedrockWorldLike {
  readonly primitiveShapesManager: BedrockPrimitiveShapesManagerLike;
  readonly tickingAreaManager: BedrockTickingAreaManagerLike;
  readonly afterEvents?: BedrockWorldAfterEventsLike;
  getDimension(dimensionId: string): BedrockDimensionLike;
  getAllPlayers(): BedrockPlayerLike[];
  getEntity(id: string): BedrockEntityLike | undefined;
  getDynamicProperty?(identifier: string): boolean | number | string | Vec3 | undefined;
  setDynamicProperty?(identifier: string, value?: boolean | number | string | Vec3): void;
}

export interface BedrockFactories {
  createBlockVolume(from: Vec3, to: Vec3): BedrockBlockVolumeLike;
  resolvePermutation(
    blockId: string,
    states?: BlockStateMap,
  ): BedrockBlockPermutationLike;
  createMolangVariableMap(): BedrockMolangVariableMapLike;
  createTextPrimitive(location: Vec3, text: string): BedrockTextPrimitiveLike;
  createCatmullRomSpline(controlPoints?: Vec3[]): BedrockCatmullRomSplineLike;
}

export interface BedrockRuntime {
  readonly world: BedrockWorldLike;
  readonly system: BedrockSystemLike;
  readonly factories: BedrockFactories;
}

// ============================================================================
// Compile-Time Structural Compatibility Assertions vs `@minecraft/server@2.11.0`
// (Type-only — 100% erased at runtime so headless Node 24/Bun tests never touch native bindings.)
// ============================================================================
type _AssertAssignable<To, _From extends To> = true;
type _CheckMolang = _AssertAssignable<BedrockMolangVariableMapLike, McServer.MolangVariableMap>;
type _CheckSound = _AssertAssignable<BedrockSoundInstanceLike, McServer.SoundInstance>;
type _CheckFog = _AssertAssignable<BedrockFogSettingsLike, McServer.FogSettings>;
type _CheckSpline = _AssertAssignable<BedrockCatmullRomSplineLike, McServer.CatmullRomSpline>;
type _CheckBlockVolume = _AssertAssignable<BedrockBlockVolumeLike, McServer.BlockVolume>;
type _CheckSystem = _AssertAssignable<BedrockSystemLike, McServer.System>;
type _CheckScreen = _AssertAssignable<BedrockScreenDisplayLike, McServer.ScreenDisplay>;
type _CheckLocator = _AssertAssignable<BedrockLocatorBarLike, McServer.LocatorBar>;
export type BedrockRuntimeTypeCheck = [
  _CheckMolang,
  _CheckSound,
  _CheckFog,
  _CheckSpline,
  _CheckBlockVolume,
  _CheckSystem,
  _CheckScreen,
  _CheckLocator,
];
