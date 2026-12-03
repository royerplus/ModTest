/**
 * F16 — `FogAndVisionController`: Reduced-Vision Fog Stack & 3-State FOV Lighting Coordinator.
 *
 * Uses 100% STABLE `@minecraft/server@2.11.0` `player.fogSettings` (ZERO `@minecraft/server-graphics`
 * runtime imports so default BDS `1.26.60.5` permissions always allow execution without toggles!).
 *
 * All 5 generated fogs (`RP/fogs/spd_*.fog.json`) define BOTH fixed-distance air fog AND
 * volumetric media coefficients for Vibrant Visuals / Deferred lighting compatibility:
 *  - `spd:fog_title_void`    — Pitch-black void lobby
 *  - `spd:fog_sewers_normal` — Normal Sewers vision (`viewDistance = 8`)
 *  - `spd:fog_sewers_dark`   — Dark floor (`viewDistance = 5`)
 *  - `spd:fog_torch`         — Warm amber torch light (`viewDistance = 6`)
 *  - `spd:fog_blind`         — Near-black blindness debuff (`viewDistance = 2`)
 */

import {
  FOG_IDS,
  type DomainEvent,
  type FogId,
  type Vec3,
} from '@spd/shared';
import type { BedrockPlayerLike } from '../runtime/bedrock-types.ts';
import type { BlockMapper } from '../world/block-mapper.ts';
import type { DoorSync } from '../world/door-sync.ts';
import type { EntitySyncManager } from '../entities/entity-sync-manager.ts';

export const SPD_FOG_TAG = 'spd_vision';

export interface VisionState {
  mode: 'lobby' | 'dungeon';
  isDarkFloor?: boolean;
  hasTorch?: boolean;
  isBlind?: boolean;
}

export type FovUpdatedEvent = Extract<DomainEvent, { type: 'fov_updated' }>;

/**
 * Pure fog-preset resolver matching SPD `ShadowCaster` vision rules:
 *  1. Lobby mode always uses `spd:fog_title_void`.
 *  2. Blindness overrides everything in dungeon → `spd:fog_blind`.
 *  3. Torch buff illuminates even dark floors → `spd:fog_torch`.
 *  4. Dark floor without torch → `spd:fog_sewers_dark`.
 *  5. Default Sewers floor → `spd:fog_sewers_normal`.
 */
export function selectFogIdForVision(state: VisionState): FogId {
  if (state.mode === 'lobby') return FOG_IDS.TITLE_VOID;
  if (state.isBlind) return FOG_IDS.BLIND;
  if (state.hasTorch) return FOG_IDS.TORCH;
  if (state.isDarkFloor) return FOG_IDS.SEWERS_DARK;
  return FOG_IDS.SEWERS_NORMAL;
}

export class FogAndVisionController {
  private readonly activeFogByPlayer = new Map<string, FogId>();

  getActiveFog(playerId: string): FogId | undefined {
    return this.activeFogByPlayer.get(playerId);
  }

  /**
   * Applies the appropriate fog preset for `state` to `player`.
   * Deduplicates redundant writes unless `force = true` (e.g., on `playerSpawn` rejoin).
   * Returns `true` if `player.fogSettings` was updated.
   */
  applyVisionState(
    player: BedrockPlayerLike,
    state: VisionState,
    force = false,
  ): boolean {
    const desired = selectFogIdForVision(state);
    return this.applyFogId(player, desired, force);
  }

  applyFogId(player: BedrockPlayerLike, fogId: FogId, force = false): boolean {
    const prev = this.activeFogByPlayer.get(player.id);
    if (!force && prev === fogId) {
      return false;
    }
    try {
      player.fogSettings.remove(SPD_FOG_TAG);
      player.fogSettings.push(fogId, SPD_FOG_TAG);
      this.activeFogByPlayer.set(player.id, fogId);
      return true;
    } catch {
      return false;
    }
  }

  /**
   * Re-pushes the player's last known fog preset after disconnect/rejoin.
   */
  forceReapply(player: BedrockPlayerLike, fallbackState: VisionState = { mode: 'lobby' }): boolean {
    const existing = this.activeFogByPlayer.get(player.id);
    if (existing) {
      return this.applyFogId(player, existing, true);
    }
    return this.applyVisionState(player, fallbackState, true);
  }

  clearFog(player: BedrockPlayerLike): void {
    this.activeFogByPlayer.delete(player.id);
    try {
      player.fogSettings.remove(SPD_FOG_TAG);
    } catch {
      // ignore invalid player on disconnect
    }
  }

  /**
   * Atomically synchronizes an `fov_updated` domain event across:
   *  1. Player's reduced-vision fog stack (`player.fogSettings`),
   *  2. 3-state custom floor/wall `spd:vis` (`0/1/2` → `light_emission: 0/3/10`) via `BlockMapper`,
   *  3. Per-player mob & heap FOV masking (`spd:in_fov`) via `EntitySyncManager`,
   *  4. Door FOV visibility via `DoorSync`.
   */
  applyFovUpdate(
    player: BedrockPlayerLike,
    arenaOrigin: Vec3,
    event: FovUpdatedEvent,
    targets: {
      blockMapper?: BlockMapper;
      entitySync?: EntitySyncManager;
      doorSync?: DoorSync;
      players?: ReadonlyArray<BedrockPlayerLike>;
    } = {},
  ): { fogChanged: boolean; tilesUpdated: number } {
    const players = targets.players ?? [player];
    const fogChanged = this.applyVisionState(player, {
      mode: 'dungeon',
      isDarkFloor: event.isDarkFloor,
      hasTorch: event.hasTorch,
      isBlind: event.isBlind,
    });

    const tilesUpdated = targets.blockMapper
      ? targets.blockMapper.applyFovDiff(arenaOrigin, event.changedTiles)
      : 0;

    if (targets.entitySync) {
      targets.entitySync.applyFovVisibility(event.visibleMobIds, players);
      targets.entitySync.updateHeapVisibility(event.changedTiles, players);
    }

    if (targets.doorSync) {
      targets.doorSync.updateDoorVisibility(event.changedTiles, players);
    }

    return { fogChanged, tilesUpdated };
  }
}
