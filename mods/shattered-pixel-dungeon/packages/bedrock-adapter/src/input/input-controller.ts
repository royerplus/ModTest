/**
 * F19 — `InputController`: 8-Directional Turn-Based Movement & Double-Click Enemy Controls.
 *
 * Implements:
 *  - `InputPermissionCategory.Movement = false` + `Camera = true` (1st-person grid lock).
 *  - Reads `inputInfo.getMovementVector()` into 8 compass sectors (`N/NE/E/SE/S/SW/W/NW` —
 *    full `W+A`, `W+D`, `S+A`, `S+D` diagonal stepping!) via `quantizeInputToDirection8`
 *    with `0.35` deadzone, step-completion debounce, and smooth 4-tick `computeStepWaypoints`
 *    interpolation.
 *  - **Double-click enemy state machine** (`entityHitEntity` + `playerSwingStart` +
 *    `getEntitiesFromViewDirection`, 1st click locks target + spawns `spd:target_reticle` +
 *    `spd.click`, 2nd click within `8` ticks / `400ms` attacks if in melee reach or approaches).
 *  - Right-click (`playerInteractWithEntity` / `playerInteractWithBlock`) inspect/interact &
 *    Touch input fallback.
 *  - `Sneak` (`Shift`) = wait / double-tap rest; `Jump` (`Space`) = examine / double-tap search;
 *    Hotbar slots `1–6` (`0..5`) = quickslots, `7` = `WndBag`, `8` = `WndHero`, `9` = `WndGame`.
 */

import {
  DEFAULT_STRAFE_LEFT_SIGN,
  ENTITY_IDS,
  ENTITY_PROPERTY_IDS,
  SPATIAL_CONSTANTS,
  computeStepWaypoints,
  quantizeInputToDirection8,
  tileToWorldCenter,
  worldToTile,
  type Direction8,
  type GridPos,
  type PlayerCommand,
  type Vec3,
} from '@spd/shared';
import {
  INPUT_PERMISSION_CATEGORY,
  type BedrockDimensionLike,
  type BedrockEntityLike,
  type BedrockPlayerLike,
  type BedrockRuntime,
  type ButtonStateKind,
  type InputButtonKind,
} from '../runtime/bedrock-types.ts';
import type { AudioDirector } from '../audio/audio-director.ts';
import type { EntitySyncManager } from '../entities/entity-sync-manager.ts';

export type InputShortcutAction = 'open_bag' | 'open_hero' | 'open_menu' | 'open_quickbar';

export interface HeroStepInterpolation {
  readonly waypoints: Vec3[];
  elapsed: number;
  readonly duration: number;
  readonly continuous: boolean;
}

export interface InputContextProvider {
  isInputBlocked(playerId: string): boolean;
  isModalOpen(playerId: string): boolean;
  getArenaOrigin(playerId: string): Vec3;
  getHeroTile(playerId: string): GridPos | null;
  getMobTile(playerId: string, mobId: string): GridPos | null;
  getMeleeReach(playerId: string): number;
  isDiagonalCornerBlocked?(playerId: string, from: GridPos, to: GridPos): { cornerA: boolean; cornerB: boolean };
  onCommand(player: BedrockPlayerLike, command: PlayerCommand): void;
  onShortcut(player: BedrockPlayerLike, action: InputShortcutAction): void;
  onTargetLocked?(player: BedrockPlayerLike, mobId: string | null): void;
  onModalLeftClick?(player: BedrockPlayerLike): boolean;
  onModalTouchInteract?(player: BedrockPlayerLike, targetEntity: BedrockEntityLike): boolean;
  onModalDismiss?(player: BedrockPlayerLike): void;
}

interface PlayerInputState {
  lastClickMobId: string | null;
  lastClickTick: number;
  lockedMobId: string | null;
  reticleEntity: BedrockEntityLike | null;
  lastJumpTick: number;
  lastSneakTick: number;
  lastSwingTick: number;
  stepCooldownUntilTick: number;
  stepInterp: HeroStepInterpolation | null;
  wasContinuousStep: boolean;
}

export class InputController {
  private readonly runtime: BedrockRuntime;
  private _dimension?: BedrockDimensionLike;
  private readonly entitySync: EntitySyncManager;
  private readonly audio: AudioDirector;
  private readonly provider: InputContextProvider;
  private readonly strafeLeftSign: 1 | -1;
  private readonly playerStates = new Map<string, PlayerInputState>();

  constructor(
    runtime: BedrockRuntime,
    entitySync: EntitySyncManager,
    audio: AudioDirector,
    provider: InputContextProvider,
    strafeLeftSign: 1 | -1 = DEFAULT_STRAFE_LEFT_SIGN,
    dimension?: BedrockDimensionLike,
  ) {
    this.runtime = runtime;
    this.entitySync = entitySync;
    this.audio = audio;
    this.provider = provider;
    this.strafeLeftSign = strafeLeftSign;
    this._dimension = dimension;
  }

  private get dimension(): BedrockDimensionLike {
    this._dimension ??= this.runtime.world.getDimension('overworld');
    return this._dimension;
  }

  /**
   * Configures turn-based 1st-person input permissions (`Movement=false`, `Camera=true`).
   */
  configureDungeonPermissions(player: BedrockPlayerLike): void {
    player.inputPermissions.setPermissionCategory(INPUT_PERMISSION_CATEGORY.Movement, false);
    player.inputPermissions.setPermissionCategory(INPUT_PERMISSION_CATEGORY.Jump, false);
    player.inputPermissions.setPermissionCategory(INPUT_PERMISSION_CATEGORY.Sneak, false);
    player.inputPermissions.setPermissionCategory(INPUT_PERMISSION_CATEGORY.Camera, true);
  }

  getLockedMobId(playerId: string): string | null {
    return this.playerStates.get(playerId)?.lockedMobId ?? null;
  }

  isStepping(playerId: string): boolean {
    return this.playerStates.get(playerId)?.stepInterp !== null && this.playerStates.get(playerId)?.stepInterp !== undefined;
  }

  /**
   * Starts smooth 4-tick hero movement interpolation between `from` and `to` using
   * `computeStepWaypoints` (gently bowing around solid corners on diagonal moves).
   */
  beginHeroStep(
    player: BedrockPlayerLike,
    arenaOrigin: Vec3,
    from: GridPos,
    to: GridPos,
    durationTicks: number = SPATIAL_CONSTANTS.STEP_INTERP_TICKS,
  ): void {
    const state = this.getOrCreateState(player.id);
    const corners = this.provider.isDiagonalCornerBlocked?.(player.id, from, to) ?? {
      cornerA: false,
      cornerB: false,
    };
    const waypoints = computeStepWaypoints(
      arenaOrigin,
      from,
      to,
      corners.cornerA,
      corners.cornerB,
    );
    const safeDur = Math.max(1, Math.floor(durationTicks));
    state.stepInterp = {
      waypoints,
      elapsed: 0,
      duration: safeDur,
      continuous: state.wasContinuousStep,
    };
    state.stepCooldownUntilTick = this.runtime.system.currentTick + safeDur;
  }

  /**
   * Snaps the hero cleanly to a tile center without interpolation (e.g., after floor change).
   */
  snapHeroToTile(player: BedrockPlayerLike, arenaOrigin: Vec3, tile: GridPos): void {
    const state = this.getOrCreateState(player.id);
    state.stepInterp = null;
    const center = tileToWorldCenter(arenaOrigin, tile.x, tile.y);
    player.teleport(center, {
      dimension: this.dimension,
      checkForBlocks: false,
      rotation: player.getRotation(),
    });
  }

  clearTargetLock(player: BedrockPlayerLike): void {
    const state = this.playerStates.get(player.id);
    if (!state) return;
    state.lockedMobId = null;
    state.lastClickMobId = null;
    this.removeReticle(state);
    this.entitySync.setHoveredMob(null);
    this.provider.onTargetLocked?.(player, null);
  }

  clearPlayer(playerId: string): void {
    const state = this.playerStates.get(playerId);
    if (state) {
      this.removeReticle(state);
      this.playerStates.delete(playerId);
    }
  }

  /**
   * Per-tick (`20 Hz`) movement poll and smooth hero step interpolation.
   * Chains consecutive held steps with ZERO dead-tick pause and smooth easing on single taps.
   */
  tickPlayer(player: BedrockPlayerLike): void {
    const state = this.getOrCreateState(player.id);

    // 1. Advance active smooth hero step interpolation
    if (state.stepInterp) {
      state.stepInterp.elapsed += 1;
      const rawT = Math.min(1, state.stepInterp.elapsed / state.stepInterp.duration);
      // Smooth ease-in-out for discrete single steps; steady continuous velocity when holding WASD!
      const t = state.stepInterp.continuous ? rawT : rawT * rawT * (3 - 2 * rawT);
      const pos = samplePolyline(state.stepInterp.waypoints, t);
      player.teleport(pos, {
        dimension: this.dimension,
        checkForBlocks: false,
        rotation: player.getRotation(),
      });
      if (rawT >= 1) {
        state.stepInterp = null;
        // Seamless chaining: if player is still holding a direction, queue next step immediately
        // on this exact arrival tick (eliminates the choppy 2-tick freeze between consecutive tiles!)
        if (!this.provider.isInputBlocked(player.id) && !this.provider.isModalOpen(player.id)) {
          const heldVec = player.inputInfo.getMovementVector();
          const heldDir = quantizeInputToDirection8(
            heldVec,
            player.getRotation().y,
            SPATIAL_CONSTANTS.DEFAULT_DEADZONE,
            this.strafeLeftSign,
          );
          if (heldDir !== null) {
            state.wasContinuousStep = true;
            state.stepCooldownUntilTick =
              this.runtime.system.currentTick + SPATIAL_CONSTANTS.STEP_INTERP_TICKS;
            this.provider.onCommand(player, { type: 'step', dir: heldDir });
          } else {
            state.wasContinuousStep = false;
          }
        } else {
          state.wasContinuousStep = false;
        }
      }
      return;
    }

    // Keep reticle anchored to locked mob if still alive
    if (state.lockedMobId && state.reticleEntity && state.reticleEntity.isValid) {
      const mobEnt = this.entitySync.getMobEntity(state.lockedMobId);
      if (mobEnt && mobEnt.isValid) {
        state.reticleEntity.teleport(mobEnt.location, { checkForBlocks: false });
      } else {
        this.clearTargetLock(player);
      }
    }

    if (this.provider.isInputBlocked(player.id) || this.provider.isModalOpen(player.id)) {
      return;
    }

    // Re-anchor idle player cleanly if pushed off authoritative SPD tile center (zero drift/clipping!)
    const heroTile = this.provider.getHeroTile(player.id);
    if (heroTile) {
      const expected = tileToWorldCenter(this.provider.getArenaOrigin(player.id), heroTile.x, heroTile.y);
      const loc = player.location;
      if (Math.hypot(loc.x - expected.x, loc.z - expected.z) > 0.22) {
        player.teleport(expected, {
          dimension: this.dimension,
          checkForBlocks: false,
          rotation: player.getRotation(),
        });
      }
    }

    if (this.runtime.system.currentTick < state.stepCooldownUntilTick) {
      return;
    }

    // 2. Poll 8-directional stick/WASD movement vector (`W+A`, `W+D`, `S+A`, `S+D` diagonals!)
    const moveVec = player.inputInfo.getMovementVector();
    const yaw = player.getRotation().y;
    const dir: Direction8 | null = quantizeInputToDirection8(
      moveVec,
      yaw,
      SPATIAL_CONSTANTS.DEFAULT_DEADZONE,
      this.strafeLeftSign,
    );
    if (dir !== null) {
      state.wasContinuousStep = false;
      state.stepCooldownUntilTick =
        this.runtime.system.currentTick + SPATIAL_CONSTANTS.STEP_INTERP_TICKS;
      this.provider.onCommand(player, { type: 'step', dir });
    }
  }

  /**
   * Handles left-click / punch (`world.afterEvents.playerSwingStart`).
   * Routes to active world-space 2D modal first; otherwise runs enemy raycast for double-click!
   */
  handleSwingStart(player: BedrockPlayerLike): void {
    const state = this.getOrCreateState(player.id);
    const now = this.runtime.system.currentTick;
    // Deduplicate same-tick `entityHitEntity` + `playerSwingStart` double fires.
    if (state.lastSwingTick === now) return;

    if (this.provider.isModalOpen(player.id)) {
      state.lastSwingTick = now;
      this.provider.onModalLeftClick?.(player);
      return;
    }

    if (this.provider.isInputBlocked(player.id)) return;

    // Look for an SPD mob along the player's crosshair ray up to FOV range (16m)
    const hits = player.getEntitiesFromViewDirection({ maxDistance: 16 });
    for (const hit of hits) {
      const mobId = this.entitySync.getMobIdByEntityId(hit.entity.id);
      if (mobId) {
        state.lastSwingTick = now;
        this.handleEnemyLeftClick(player, mobId, hit.entity);
        return;
      }
    }
  }

  /**
   * Handles direct left-click melee hit (`world.afterEvents.entityHitEntity`).
   */
  handleEntityHit(player: BedrockPlayerLike, hitEntity: BedrockEntityLike): void {
    const state = this.getOrCreateState(player.id);
    const now = this.runtime.system.currentTick;
    if (state.lastSwingTick === now) return;

    if (this.provider.isModalOpen(player.id)) {
      state.lastSwingTick = now;
      this.provider.onModalLeftClick?.(player);
      return;
    }

    if (this.provider.isInputBlocked(player.id)) return;

    const mobId = this.entitySync.getMobIdByEntityId(hitEntity.id);
    if (mobId) {
      state.lastSwingTick = now;
      this.handleEnemyLeftClick(player, mobId, hitEntity);
    }
  }

  /**
   * Handles right-click / Touch tap on an entity (`world.afterEvents.playerInteractWithEntity`).
   */
  handleInteractWithEntity(player: BedrockPlayerLike, targetEntity: BedrockEntityLike): void {
    if (this.provider.isModalOpen(player.id)) {
      this.provider.onModalTouchInteract?.(player, targetEntity);
      return;
    }
    if (this.provider.isInputBlocked(player.id)) return;

    const mobId = this.entitySync.getMobIdByEntityId(targetEntity.id);
    if (mobId) {
      if (player.inputInfo.lastInputModeUsed === 'Touch') {
        // Touch fallback: tapping an enemy executes the same double-tap lock/attack state machine!
        this.handleEnemyLeftClick(player, mobId, targetEntity);
      } else {
        this.provider.onCommand(player, { type: 'inspect_mob', mobId });
      }
      return;
    }

    const heapPos = this.entitySync.getHeapPosByEntityId(targetEntity.id);
    if (heapPos) {
      this.provider.onCommand(player, { type: 'interact_tile', pos: heapPos });
    }
  }

  /**
   * Handles right-click on a block (`world.afterEvents.playerInteractWithBlock`).
   */
  handleInteractWithBlock(player: BedrockPlayerLike, blockLocation: Vec3): void {
    if (this.provider.isModalOpen(player.id) || this.provider.isInputBlocked(player.id)) return;
    const origin = this.provider.getArenaOrigin(player.id);
    const tile = worldToTile(origin, blockLocation);
    this.provider.onCommand(player, { type: 'interact_tile', pos: tile });
  }

  /**
   * Handles `Sneak` (wait/rest or dismiss modal) and `Jump` (examine / double-tap search).
   */
  handleButtonInput(
    player: BedrockPlayerLike,
    button: InputButtonKind,
    stateKind: ButtonStateKind,
  ): void {
    if (stateKind !== 'Pressed') return;
    const state = this.getOrCreateState(player.id);
    const now = this.runtime.system.currentTick;

    if (this.provider.isModalOpen(player.id)) {
      if (button === 'Sneak') {
        this.provider.onModalDismiss?.(player);
      }
      return;
    }

    if (this.provider.isInputBlocked(player.id)) return;

    if (button === 'Sneak') {
      const isDoubleTap =
        state.lastSneakTick >= 0 &&
        now - state.lastSneakTick <= SPATIAL_CONSTANTS.DOUBLE_CLICK_WINDOW_TICKS;
      state.lastSneakTick = now;
      this.provider.onCommand(player, { type: 'wait', rest: isDoubleTap });
      return;
    }

    if (button === 'Jump') {
      const isDoubleTap =
        state.lastJumpTick >= 0 &&
        now - state.lastJumpTick <= SPATIAL_CONSTANTS.DOUBLE_CLICK_WINDOW_TICKS;
      state.lastJumpTick = now;
      if (isDoubleTap) {
        this.provider.onCommand(player, { type: 'search' });
      } else {
        const lookedTile = this.resolveLookedTile(player);
        if (lookedTile) {
          this.provider.onCommand(player, { type: 'inspect_tile', pos: lookedTile });
        } else {
          this.provider.onCommand(player, { type: 'search' });
        }
      }
    }
  }

  /**
   * Handles hotbar keys `1–9` (`slot 0..8`) via `playerHotbarSelectedSlotChange`:
   *  - `0..5` → SPD Quickslots 1..6
   *  - `6` → Open `WndBag`
   *  - `7` → Open `WndHero`
   *  - `8` → Open `WndGame` (Pause/Settings/Language)
   */
  handleHotbarSlotChange(player: BedrockPlayerLike, newSlot: number): void {
    if (this.provider.isInputBlocked(player.id) || this.provider.isModalOpen(player.id)) return;

    if (newSlot >= 0 && newSlot <= 5) {
      const lockedMob = this.getLockedMobId(player.id);
      const targetCell = lockedMob
        ? this.provider.getMobTile(player.id, lockedMob) ?? undefined
        : this.resolveLookedTile(player) ?? undefined;
      this.provider.onCommand(player, {
        type: 'use_quickslot',
        slotIndex: newSlot,
        targetCell,
      });
      return;
    }
    if (newSlot === 6) {
      this.provider.onShortcut(player, 'open_bag');
    } else if (newSlot === 7) {
      this.provider.onShortcut(player, 'open_hero');
    } else if (newSlot === 8) {
      this.provider.onShortcut(player, 'open_menu');
    }
  }

  private handleEnemyLeftClick(
    player: BedrockPlayerLike,
    mobId: string,
    mobEntity: BedrockEntityLike,
  ): void {
    const state = this.getOrCreateState(player.id);
    const now = this.runtime.system.currentTick;
    const withinWindow =
      state.lastClickMobId === mobId &&
      now - state.lastClickTick <= SPATIAL_CONSTANTS.DOUBLE_CLICK_WINDOW_TICKS;

    if (!withinWindow) {
      // 1st click: lock target, spawn/move reticle, play `spd.click`
      state.lastClickMobId = mobId;
      state.lastClickTick = now;
      state.lockedMobId = mobId;
      this.audio.playUiClick(player);
      this.entitySync.setHoveredMob(mobId);
      this.attachReticle(state, mobEntity.location, player);
      this.provider.onTargetLocked?.(player, mobId);
      return;
    }

    // 2nd click within 400ms (8 ticks) on same enemy: attack if in melee reach, else approach!
    state.lastClickMobId = null;
    state.lastClickTick = -100;

    const heroPos = this.provider.getHeroTile(player.id);
    const mobPos = this.provider.getMobTile(player.id, mobId);
    const reach = Math.max(1, this.provider.getMeleeReach(player.id));

    if (heroPos && mobPos) {
      const chebyshev = Math.max(Math.abs(heroPos.x - mobPos.x), Math.abs(heroPos.y - mobPos.y));
      if (chebyshev <= reach) {
        this.provider.onCommand(player, { type: 'attack_mob', mobId });
        return;
      }
    }
    this.provider.onCommand(player, { type: 'approach_mob', mobId });
  }

  private resolveLookedTile(player: BedrockPlayerLike): GridPos | null {
    const hit = this.dimension.getBlockFromRay(
      player.getHeadLocation(),
      player.getViewDirection(),
      { maxDistance: 12, includeLiquidBlocks: true, includePassableBlocks: true },
    );
    if (!hit) return null;
    return worldToTile(this.provider.getArenaOrigin(player.id), hit.block.location);
  }

  private attachReticle(
    state: PlayerInputState,
    location: Vec3,
    player: BedrockPlayerLike,
  ): void {
    if (!state.reticleEntity || !state.reticleEntity.isValid) {
      state.reticleEntity = this.dimension.spawnEntity(ENTITY_IDS.TARGET_RETICLE, location);
    } else {
      state.reticleEntity.teleport(location, { checkForBlocks: false });
    }
    state.reticleEntity.setProperty(ENTITY_PROPERTY_IDS.HOVERED, true);
    state.reticleEntity.setProperty(ENTITY_PROPERTY_IDS.IN_FOV, true);
    try {
      player.setPropertyOverrideForEntity(state.reticleEntity, ENTITY_PROPERTY_IDS.IN_FOV, true);
    } catch {
      // ignore
    }
  }

  private removeReticle(state: PlayerInputState): void {
    if (state.reticleEntity) {
      try {
        if (state.reticleEntity.isValid) state.reticleEntity.remove();
      } catch {
        // ignore
      }
      state.reticleEntity = null;
    }
  }

  private getOrCreateState(playerId: string): PlayerInputState {
    let state = this.playerStates.get(playerId);
    if (!state) {
      state = {
        lastClickMobId: null,
        lastClickTick: -100,
        lockedMobId: null,
        reticleEntity: null,
        lastJumpTick: -100,
        lastSneakTick: -100,
        lastSwingTick: -100,
        stepCooldownUntilTick: 0,
        stepInterp: null,
        wasContinuousStep: false,
      };
      this.playerStates.set(playerId, state);
    }
    return state;
  }
}

function samplePolyline(points: ReadonlyArray<Vec3>, t: number): Vec3 {
  if (points.length === 0) return { x: 0, y: 100, z: 0 };
  if (points.length === 1 || t <= 0) return { ...points[0]! };
  if (t >= 1) return { ...points[points.length - 1]! };

  const scaled = t * (points.length - 1);
  const idx = Math.min(points.length - 2, Math.floor(scaled));
  const localT = scaled - idx;
  const a = points[idx]!;
  const b = points[idx + 1]!;
  return {
    x: a.x + (b.x - a.x) * localT,
    y: a.y + (b.y - a.y) * localT,
    z: a.z + (b.z - a.z) * localT,
  };
}
