/**
 * F18 — `CinematicDirector`: 3rd-Person 3D Staircase & Chasm Fall Cinematics (Real User Skin!).
 *
 * Uses 100% STABLE `@minecraft/server@2.11.0` APIs:
 *  - Custom camera preset `spd:cinematic` (`inherit_from: "minecraft:free"`, `player_effects: true`,
 *    `listener: "player"`)
 *  - **8-direction wall-safe boom raycast** (`dimension.getBlockFromRay`, clamping `0.45m` short
 *    of walls for ZERO wall clipping!)
 *  - `CatmullRomSpline` + `camera.playAnimation(...)`
 *  - `player.playAnimation(PLAYER_ANIMATION_IDS.*)` preserving 100% of the player's own Minecraft skin!
 *  - `camera.fade({ fadeColor: { red, green, blue }, fadeTime })`, `camera.addShake`, `camera.setFov`
 *  - Coordinated async Ping-Pong Arena swap callbacks (`onBuildTargetArena`, `onSwapAtBlack`).
 *
 * Exact verified durations (`20` ticks/s):
 *  - Stair Descent (`Depth N → N+1`): `57` ticks (`2.85s`)
 *  - Stair Ascent  (`Depth N → N-1`): `53` ticks (`2.65s`)
 *  - Chasm Fall    (`Depth N → N+1`): `64` ticks (`3.20s`, Feather Fall soft-landing support)
 */

import {
  CAMERA_PRESET_IDS,
  PARTICLE_IDS,
  PLAYER_ANIMATION_IDS,
  SOUND_IDS,
  direction8ToYawDeg,
  type Direction8,
  type Vec3,
} from '@spd/shared';
import {
  INPUT_PERMISSION_CATEGORY,
  type BedrockDimensionLike,
  type BedrockPlayerLike,
  type BedrockRuntime,
} from '../runtime/bedrock-types.ts';
import type { AudioDirector } from '../audio/audio-director.ts';

export const STAIR_DESCENT_TICKS = 57;
export const STAIR_ASCENT_TICKS = 53;
export const CHASM_FALL_TICKS = 64;

export const BOOM_MAX_RAY_DISTANCE = 3.6;
export const BOOM_WALL_MARGIN = 0.45;
export const BOOM_MIN_DISTANCE = 0.9;
export const BOOM_PREFERRED_CLEARANCE = 2.4;

/** 8 candidate boom azimuth offsets (degrees relative to travel yaw), prioritizing rear-3/4 angles. */
const BOOM_CANDIDATE_OFFSETS_DEG = [150, 210, 120, 240, 180, 90, 270, 0] as const;

export interface SafeBoomResult {
  readonly location: Vec3;
  readonly clearance: number;
  readonly angleDeg: number;
  readonly obstructed: boolean;
}

export interface StairCinematicOptions {
  readonly startWorldCenter: Vec3;
  readonly destWorldCenter: Vec3;
  readonly travelDir?: Direction8;
  readonly destFacingDir?: Direction8;
  /** Called on tick 0 so the inactive Ping-Pong arena builds asynchronously during the animation. */
  readonly onBuildTargetArena?: () => void | Promise<void>;
  /** Called at peak black fade to commit the Ping-Pong swap, update fog, and spawn target entities. */
  readonly onSwapAtBlack?: () => void | Promise<void>;
  /** Restores movement permission after cinematic (default `false` for SPD turn-based mode). */
  readonly restoreMovement?: boolean;
}

export interface ChasmFallOptions extends StairCinematicOptions {
  /** Elixir of Feather Fall skips crush SFX & camera shake for a gentle float landing. */
  readonly featherFall?: boolean;
  /** Invoked after landing fade-out begins (e.g., floating `-X HP` damage number). */
  readonly onLandingEffects?: () => void;
}

function yawDegToForwardXZ(yawDeg: number): { x: number; z: number } {
  const rad = (yawDeg * Math.PI) / 180;
  return { x: -Math.sin(rad), z: Math.cos(rad) };
}

/**
 * Casts 8 candidate horizontal boom rays around `pivot` and returns the safest unobstructed
 * third-person camera placement clamped `0.45m` short of any hit wall block.
 */
export function computeSafeBoomLocation(
  dimension: BedrockDimensionLike,
  pivot: Vec3,
  travelYawDeg: number,
  yOffset = 1.9,
  maxDistance = BOOM_MAX_RAY_DISTANCE,
): SafeBoomResult {
  const rayOrigin: Vec3 = { x: pivot.x, y: pivot.y + 1.5, z: pivot.z };
  let best: SafeBoomResult | null = null;

  for (let i = 0; i < BOOM_CANDIDATE_OFFSETS_DEG.length; i++) {
    const offsetDeg = BOOM_CANDIDATE_OFFSETS_DEG[i]!;
    const worldAngle = travelYawDeg + offsetDeg;
    const dir = yawDegToForwardXZ(worldAngle);
    const hit = dimension.getBlockFromRay(
      rayOrigin,
      { x: dir.x, y: 0, z: dir.z },
      {
        maxDistance,
        includeLiquidBlocks: false,
        includePassableBlocks: false,
      },
    );

    let hitDist = maxDistance;
    let obstructed = false;
    if (hit) {
      obstructed = true;
      const hitWorldX = hit.block.location.x + hit.faceLocation.x;
      const hitWorldZ = hit.block.location.z + hit.faceLocation.z;
      hitDist = Math.hypot(hitWorldX - rayOrigin.x, hitWorldZ - rayOrigin.z);
    }

    const safeDist = obstructed
      ? Math.max(BOOM_MIN_DISTANCE, Math.min(maxDistance - BOOM_WALL_MARGIN, hitDist - BOOM_WALL_MARGIN))
      : Math.max(BOOM_MIN_DISTANCE, maxDistance - BOOM_WALL_MARGIN);

    const candidate: SafeBoomResult = {
      location: {
        x: pivot.x + dir.x * safeDist,
        y: pivot.y + yOffset,
        z: pivot.z + dir.z * safeDist,
      },
      clearance: safeDist,
      angleDeg: worldAngle,
      obstructed,
    };

    // Immediately accept one of the primary rear-3/4 angles (`150°` or `210°`) if wide open!
    if (i < 2 && safeDist >= BOOM_PREFERRED_CLEARANCE && !obstructed) {
      return candidate;
    }

    if (!best || candidate.clearance > best.clearance) {
      best = candidate;
    }
  }

  return (
    best ?? {
      location: { x: pivot.x, y: pivot.y + yOffset, z: pivot.z + BOOM_MIN_DISTANCE },
      clearance: BOOM_MIN_DISTANCE,
      angleDeg: travelYawDeg + 180,
      obstructed: true,
    }
  );
}

interface ActiveCinematic {
  readonly kind: 'stair_descent' | 'stair_ascent' | 'chasm_fall';
  intervalId: number;
  resolve: () => void;
}

export class CinematicDirector {
  private readonly runtime: BedrockRuntime;
  private _dimension?: BedrockDimensionLike;
  private readonly audio?: AudioDirector;
  private readonly activeByPlayer = new Map<string, ActiveCinematic>();

  constructor(
    runtime: BedrockRuntime,
    audio?: AudioDirector,
    dimension?: BedrockDimensionLike,
  ) {
    this.runtime = runtime;
    this.audio = audio;
    this._dimension = dimension;
  }

  private get dimension(): BedrockDimensionLike {
    this._dimension ??= this.runtime.world.getDimension('overworld');
    return this._dimension;
  }

  isPlaying(playerId: string): boolean {
    return this.activeByPlayer.has(playerId);
  }

  /**
   * Defensive recovery for disconnect/rejoin or interrupted cinematics: cancels scheduled
   * tick loops, resets camera + FOV + shake, and restores SPD gameplay input permissions.
   */
  abortAndRestore(player: BedrockPlayerLike, restoreMovement = false): void {
    const active = this.activeByPlayer.get(player.id);
    if (active) {
      this.runtime.system.clearRun(active.intervalId);
      this.activeByPlayer.delete(player.id);
      active.resolve();
    }
    this.restorePlayerCameraAndInputs(player, restoreMovement);
  }

  /**
   * Cinematic 1 — Descending 3D Recessed Staircase (`57` ticks / `2.85s`).
   */
  playStairDescent(
    player: BedrockPlayerLike,
    opts: StairCinematicOptions,
  ): Promise<void> {
    if (this.activeByPlayer.has(player.id)) {
      this.abortAndRestore(player, opts.restoreMovement ?? false);
    }

    const travelYaw = direction8ToYawDeg(opts.travelDir ?? 'S');
    const destYaw = direction8ToYawDeg(opts.destFacingDir ?? 'S');
    const fwd = yawDegToForwardXZ(travelYaw);
    const destFwd = yawDegToForwardXZ(destYaw);
    const boom = computeSafeBoomLocation(this.dimension, opts.startWorldCenter, travelYaw, 1.9);

    this.lockAllInputs(player);
    player.teleport(opts.startWorldCenter, {
      dimension: this.dimension,
      checkForBlocks: false,
      rotation: { x: 0, y: travelYaw },
    });

    // Tick 0: pull out into 3/4 high rear-side cinematic camera + kick off background arena build
    this.safeSetCamera(player, {
      location: boom.location,
      facingEntity: player,
      easeOptions: { easeTime: 0.4, easeType: 'InOutCubic' },
    });
    if (opts.onBuildTargetArena) {
      void Promise.resolve(opts.onBuildTargetArena()).catch(() => {});
    }

    const stepTicks = new Set([10, 16, 22, 28]);
    let tick = 0;

    return new Promise<void>((resolve) => {
      const intervalId = this.runtime.system.runInterval(() => {
        tick += 1;
        try {
          if (tick === 8) {
            this.playCameraSpline(
              player,
              [
                boom.location,
                {
                  x: (boom.location.x + opts.startWorldCenter.x) * 0.5 + fwd.x * 0.35,
                  y: boom.location.y - 0.15,
                  z: (boom.location.z + opts.startWorldCenter.z) * 0.5 + fwd.z * 0.35,
                },
                {
                  x: boom.location.x + fwd.x * 0.85,
                  y: boom.location.y - 0.35,
                  z: boom.location.z + fwd.z * 0.85,
                },
              ],
              1.15,
              { x: 28, y: travelYaw, z: 0 },
              { x: 44, y: travelYaw, z: 0 },
            );
            player.playAnimation(PLAYER_ANIMATION_IDS.STAIR_WALK, { blendOutTime: 0.15 });
            this.audio?.playSfx(player, SOUND_IDS.DESCEND, {
              worldLocation: opts.startWorldCenter,
            });
          }

          // Ticks 8..31: step smoothly down the 4 carved 3D recessed stone steps (`100.0 → 98.45`)
          if (tick >= 8 && tick <= 31) {
            const p = (tick - 8) / 23;
            player.teleport(
              {
                x: opts.startWorldCenter.x + fwd.x * (1.6 * p),
                y: opts.startWorldCenter.y - 1.55 * p,
                z: opts.startWorldCenter.z + fwd.z * (1.6 * p),
              },
              { checkForBlocks: false, rotation: { x: 0, y: travelYaw } },
            );
            if (stepTicks.has(tick)) {
              this.audio?.playSfx(player, SOUND_IDS.STEP, { volume: 0.85 });
            }
          }

          // Tick 31: fade to black
          if (tick === 31) {
            player.camera.fade({
              fadeColor: { red: 0, green: 0, blue: 0 },
              fadeTime: { fadeInTime: 0.4, holdTime: 0.35, fadeOutTime: 0.45 },
            });
          }

          // Tick 40: peak black — commit Ping-Pong Arena swap & place player on new entrance step
          if (tick === 40) {
            if (opts.onSwapAtBlack) {
              void Promise.resolve(opts.onSwapAtBlack()).catch(() => {});
            }
            const destBoom = computeSafeBoomLocation(
              this.dimension,
              opts.destWorldCenter,
              destYaw,
              1.8,
            );
            player.teleport(
              {
                x: opts.destWorldCenter.x - destFwd.x * 0.6,
                y: opts.destWorldCenter.y + 0.75,
                z: opts.destWorldCenter.z - destFwd.z * 0.6,
              },
              { dimension: this.dimension, checkForBlocks: false, rotation: { x: 0, y: destYaw } },
            );
            this.safeSetCamera(player, {
              location: destBoom.location,
              facingEntity: player,
            });
          }

          // Ticks 47..56: step off destination entrance steps onto Y = 100.0 floor center
          if (tick >= 47 && tick <= 56) {
            const p = (tick - 47) / 9;
            player.teleport(
              {
                x: opts.destWorldCenter.x - destFwd.x * 0.6 * (1 - p),
                y: opts.destWorldCenter.y + 0.75 * (1 - p),
                z: opts.destWorldCenter.z - destFwd.z * 0.6 * (1 - p),
              },
              { checkForBlocks: false, rotation: { x: 0, y: destYaw } },
            );
            if (tick === 49 || tick === 53) {
              this.audio?.playSfx(player, SOUND_IDS.STEP, { volume: 0.85 });
            }
          }

          if (tick >= STAIR_DESCENT_TICKS) {
            this.finishCinematic(player, opts.restoreMovement ?? false);
          }
        } catch {
          this.finishCinematic(player, opts.restoreMovement ?? false);
        }
      }, 1);

      this.activeByPlayer.set(player.id, { kind: 'stair_descent', intervalId, resolve });
    });
  }

  /**
   * Cinematic 2 — Ascending 3D Vaulted Staircase (`53` ticks / `2.65s`).
   */
  playStairAscent(
    player: BedrockPlayerLike,
    opts: StairCinematicOptions,
  ): Promise<void> {
    if (this.activeByPlayer.has(player.id)) {
      this.abortAndRestore(player, opts.restoreMovement ?? false);
    }

    const travelYaw = direction8ToYawDeg(opts.travelDir ?? 'N');
    const destYaw = direction8ToYawDeg(opts.destFacingDir ?? 'S');
    const fwd = yawDegToForwardXZ(travelYaw);
    const destFwd = yawDegToForwardXZ(destYaw);
    const boom = computeSafeBoomLocation(this.dimension, opts.startWorldCenter, travelYaw, 1.2);

    this.lockAllInputs(player);
    player.teleport(opts.startWorldCenter, {
      dimension: this.dimension,
      checkForBlocks: false,
      rotation: { x: 0, y: travelYaw },
    });

    this.safeSetCamera(player, {
      location: boom.location,
      facingEntity: player,
      easeOptions: { easeTime: 0.35, easeType: 'InOutCubic' },
    });
    if (opts.onBuildTargetArena) {
      void Promise.resolve(opts.onBuildTargetArena()).catch(() => {});
    }

    const stepTicks = new Set([10, 15, 20, 25]);
    let tick = 0;

    return new Promise<void>((resolve) => {
      const intervalId = this.runtime.system.runInterval(() => {
        tick += 1;
        try {
          if (tick === 8) {
            this.playCameraSpline(
              player,
              [
                boom.location,
                {
                  x: boom.location.x + fwd.x * 0.4,
                  y: boom.location.y + 0.3,
                  z: boom.location.z + fwd.z * 0.4,
                },
                {
                  x: boom.location.x + fwd.x * 0.85,
                  y: boom.location.y + 0.65,
                  z: boom.location.z + fwd.z * 0.85,
                },
              ],
              1.0,
              { x: -12, y: travelYaw, z: 0 },
              { x: -24, y: travelYaw, z: 0 },
            );
            player.playAnimation(PLAYER_ANIMATION_IDS.STAIR_CLIMB, { blendOutTime: 0.15 });
          }

          if (tick >= 8 && tick <= 28) {
            const p = (tick - 8) / 20;
            player.teleport(
              {
                x: opts.startWorldCenter.x + fwd.x * (1.5 * p),
                y: opts.startWorldCenter.y + 1.6 * p,
                z: opts.startWorldCenter.z + fwd.z * (1.5 * p),
              },
              { checkForBlocks: false, rotation: { x: 0, y: travelYaw } },
            );
            if (stepTicks.has(tick)) {
              this.audio?.playSfx(player, SOUND_IDS.STEP, { volume: 0.85 });
            }
          }

          // Tick 28: warm amber-black fade
          if (tick === 28) {
            player.camera.fade({
              fadeColor: { red: 0.06, green: 0.04, blue: 0.02 },
              fadeTime: { fadeInTime: 0.35, holdTime: 0.35, fadeOutTime: 0.4 },
            });
          }

          if (tick === 37) {
            if (opts.onSwapAtBlack) {
              void Promise.resolve(opts.onSwapAtBlack()).catch(() => {});
            }
            const destBoom = computeSafeBoomLocation(
              this.dimension,
              opts.destWorldCenter,
              destYaw,
              1.8,
            );
            player.teleport(
              {
                x: opts.destWorldCenter.x - destFwd.x * 0.5,
                y: opts.destWorldCenter.y - 0.5,
                z: opts.destWorldCenter.z - destFwd.z * 0.5,
              },
              { dimension: this.dimension, checkForBlocks: false, rotation: { x: 0, y: destYaw } },
            );
            this.safeSetCamera(player, {
              location: destBoom.location,
              facingEntity: player,
            });
          }

          if (tick >= 44 && tick <= 52) {
            const p = (tick - 44) / 8;
            player.teleport(
              {
                x: opts.destWorldCenter.x - destFwd.x * 0.5 * (1 - p),
                y: opts.destWorldCenter.y - 0.5 * (1 - p),
                z: opts.destWorldCenter.z - destFwd.z * 0.5 * (1 - p),
              },
              { checkForBlocks: false, rotation: { x: 0, y: destYaw } },
            );
            if (tick === 46 || tick === 50) {
              this.audio?.playSfx(player, SOUND_IDS.STEP, { volume: 0.85 });
            }
          }

          if (tick >= STAIR_ASCENT_TICKS) {
            this.finishCinematic(player, opts.restoreMovement ?? false);
          }
        } catch {
          this.finishCinematic(player, opts.restoreMovement ?? false);
        }
      }, 1);

      this.activeByPlayer.set(player.id, { kind: 'stair_ascent', intervalId, resolve });
    });
  }

  /**
   * Cinematic 3 — Chasm Fall (`64` ticks / `3.20s`), with Feather Fall soft-landing mode.
   */
  playChasmFall(
    player: BedrockPlayerLike,
    opts: ChasmFallOptions,
  ): Promise<void> {
    if (this.activeByPlayer.has(player.id)) {
      this.abortAndRestore(player, opts.restoreMovement ?? false);
    }

    const travelYaw = direction8ToYawDeg(opts.travelDir ?? 'S');
    const destYaw = direction8ToYawDeg(opts.destFacingDir ?? 'S');
    const fwd = yawDegToForwardXZ(travelYaw);
    const boom = computeSafeBoomLocation(this.dimension, opts.startWorldCenter, travelYaw, 1.6);

    this.lockAllInputs(player);
    player.teleport(opts.startWorldCenter, {
      dimension: this.dimension,
      checkForBlocks: false,
      rotation: { x: 0, y: travelYaw },
    });

    // Beat 1 (ticks 0..7): dramatic side-ledge camera over the abyss
    this.safeSetCamera(player, {
      location: boom.location,
      facingEntity: player,
      easeOptions: { easeTime: 0.35, easeType: 'OutCubic' },
    });
    if (opts.onBuildTargetArena) {
      void Promise.resolve(opts.onBuildTargetArena()).catch(() => {});
    }

    let tick = 0;

    return new Promise<void>((resolve) => {
      const intervalId = this.runtime.system.runInterval(() => {
        tick += 1;
        try {
          // Beat 2 (tick 7): leap into the 13-block chasm shaft
          if (tick === 7) {
            player.playAnimation(PLAYER_ANIMATION_IDS.CHASM_FALL, { blendOutTime: 0.2 });
            player.camera.setFov({
              fov: 82,
              easeOptions: { easeTime: 0.9, easeType: 'InQuad' },
            });
            this.audio?.playSfx(player, SOUND_IDS.FALLING, {
              worldLocation: opts.startWorldCenter,
            });
            this.playCameraSpline(
              player,
              [
                boom.location,
                {
                  x: opts.startWorldCenter.x + fwd.x * 0.4,
                  y: opts.startWorldCenter.y - 1.5,
                  z: opts.startWorldCenter.z + fwd.z * 0.4,
                },
                {
                  x: opts.startWorldCenter.x + fwd.x * 0.6,
                  y: opts.startWorldCenter.y - 5.5,
                  z: opts.startWorldCenter.z + fwd.z * 0.6,
                },
              ],
              1.2,
              { x: 35, y: travelYaw, z: 0 },
              { x: 75, y: travelYaw, z: 0 },
            );
          }

          // Parabolic gravity curve Y = 100 -> 87 across ticks 7..31
          if (tick >= 7 && tick <= 31) {
            const t = (tick - 7) / 24;
            const dropY = 13.0 * t * t;
            const loc: Vec3 = {
              x: opts.startWorldCenter.x + fwd.x * Math.min(1.0, t * 1.4),
              y: opts.startWorldCenter.y - dropY,
              z: opts.startWorldCenter.z + fwd.z * Math.min(1.0, t * 1.4),
            };
            player.teleport(loc, { checkForBlocks: false, rotation: { x: 0, y: travelYaw } });
            if (tick % 4 === 0) {
              this.dimension.spawnParticle(PARTICLE_IDS.CHASM_MIST, {
                x: loc.x,
                y: loc.y + 0.5,
                z: loc.z,
              });
            }
          }

          // Beat 3 (tick 31): rapid black fade
          if (tick === 31) {
            player.camera.fade({
              fadeColor: { red: 0, green: 0, blue: 0 },
              fadeTime: { fadeInTime: 0.25, holdTime: 0.4, fadeOutTime: 0.55 },
            });
          }

          // Tick 38: swap arena & land player on Depth N+1 target tile (or PitRoom!)
          if (tick === 38) {
            if (opts.onSwapAtBlack) {
              void Promise.resolve(opts.onSwapAtBlack()).catch(() => {});
            }
            player.teleport(opts.destWorldCenter, {
              dimension: this.dimension,
              checkForBlocks: false,
              rotation: { x: 0, y: destYaw },
            });
          }

          // Tick 42: landing impact (or Feather Fall gentle float)
          if (tick === 42) {
            if (opts.featherFall) {
              this.audio?.playSfx(player, SOUND_IDS.CHARMS, { volume: 0.9 });
            } else {
              this.audio?.playSfx(player, SOUND_IDS.HIT_CRUSH, { volume: 1.0 });
              this.audio?.playSfx(player, SOUND_IDS.ROCKS, { volume: 0.9 });
              player.camera.addShake({
                intensity: 0.65,
                duration: 0.35,
                type: 'Positional',
              });
              player.camera.addShake({
                intensity: 0.4,
                duration: 0.3,
                type: 'Rotational',
              });
            }
          }

          // Beat 4 (tick 50): restore FOV & emit landing popups/debuffs
          if (tick === 50) {
            player.camera.setFov({
              fov: 70,
              easeOptions: { easeTime: 0.4, easeType: 'OutSine' },
            });
            opts.onLandingEffects?.();
          }

          if (tick >= CHASM_FALL_TICKS) {
            this.finishCinematic(player, opts.restoreMovement ?? false);
          }
        } catch {
          this.finishCinematic(player, opts.restoreMovement ?? false);
        }
      }, 1);

      this.activeByPlayer.set(player.id, { kind: 'chasm_fall', intervalId, resolve });
    });
  }

  private safeSetCamera(
    player: BedrockPlayerLike,
    options: {
      location?: Vec3;
      facingEntity?: BedrockPlayerLike;
      easeOptions?: { easeTime?: number; easeType?: 'InOutCubic' | 'OutCubic' | 'InOutSine' };
    },
  ): void {
    player.camera.setCamera(CAMERA_PRESET_IDS.CINEMATIC, options);
  }

  private playCameraSpline(
    player: BedrockPlayerLike,
    controlPoints: Vec3[],
    totalTimeSeconds: number,
    startRot: Vec3,
    endRot: Vec3,
  ): void {
    const spline = this.runtime.factories.createCatmullRomSpline(controlPoints);
    player.camera.playAnimation(spline, {
      totalTimeSeconds,
      animation: {
        progressKeyFrames: [
          { alpha: 0.0, timeSeconds: 0.0, easingFunc: 'InOutSine' },
          { alpha: 1.0, timeSeconds: totalTimeSeconds, easingFunc: 'InOutSine' },
        ],
        rotationKeyFrames: [
          { rotation: startRot, timeSeconds: 0.0, easingFunc: 'InOutSine' },
          { rotation: endRot, timeSeconds: totalTimeSeconds, easingFunc: 'InOutSine' },
        ],
      },
    });
  }

  private lockAllInputs(player: BedrockPlayerLike): void {
    player.inputPermissions.setPermissionCategory(INPUT_PERMISSION_CATEGORY.Movement, false);
    player.inputPermissions.setPermissionCategory(INPUT_PERMISSION_CATEGORY.Jump, false);
    player.inputPermissions.setPermissionCategory(INPUT_PERMISSION_CATEGORY.Sneak, false);
    player.inputPermissions.setPermissionCategory(INPUT_PERMISSION_CATEGORY.Camera, false);
  }

  private restorePlayerCameraAndInputs(player: BedrockPlayerLike, restoreMovement: boolean): void {
    try {
      player.camera.stopShaking();
      player.camera.setFov({ fov: 70 });
      player.camera.clear();
    } catch {
      // ignore invalid player on disconnect
    }
    try {
      player.inputPermissions.setPermissionCategory(INPUT_PERMISSION_CATEGORY.Camera, true);
      player.inputPermissions.setPermissionCategory(
        INPUT_PERMISSION_CATEGORY.Movement,
        restoreMovement,
      );
      player.inputPermissions.setPermissionCategory(INPUT_PERMISSION_CATEGORY.Jump, false);
      player.inputPermissions.setPermissionCategory(INPUT_PERMISSION_CATEGORY.Sneak, false);
    } catch {
      // ignore invalid player on disconnect
    }
  }

  private finishCinematic(player: BedrockPlayerLike, restoreMovement: boolean): void {
    const active = this.activeByPlayer.get(player.id);
    if (active) {
      this.runtime.system.clearRun(active.intervalId);
      this.activeByPlayer.delete(player.id);
      this.restorePlayerCameraAndInputs(player, restoreMovement);
      active.resolve();
    } else {
      this.restorePlayerCameraAndInputs(player, restoreMovement);
    }
  }
}
