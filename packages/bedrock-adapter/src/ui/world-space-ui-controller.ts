/**
 * F20 / F21 — `WorldSpaceUIController`: Fixed World-Space 2D Panel Engine.
 *
 * Renders authentic 2D SPD menus & modal windows FIXED IN 3D WORLD SPACE (never blocking
 * the player's face screen!):
 *  - Wall-safe corridor anchoring (`computeWallSafeAnchor`) prevents panels from clipping
 *    into adjacent stone walls in 2×2×4 corridors.
 *  - Exact analytical ray-plane hover & left-click hit testing (`intersectRayPlane` from
 *    `@spd/shared`) + Touch fallback via `playerInteractWithEntity`.
 *  - Mandatory `spd.ui.open` SFX on window open, `spd.ui.hover` on hover transition,
 *    `spd.click` on activation, and `spd.ui.close` on dismiss.
 *  - Anti-misclick guard (`guardTicks`, e.g. `4` ticks / `0.2s` for Chasm jump confirmation).
 *  - Hybrid rendering: 2.5D backdrop (`spd:ui_panel` / `spd:ui_title_panel`) + child
 *    `spd:ui_button` / `spd:ui_hero_card` / dual-atlas `spd:ui_icon` (`variant=0` `icons.png`
 *    or `variant=1` `items.png`) + `TextPrimitive` (`useRotation=true`, `depthTest=true`,
 *    transparent `backgroundColorOverride`).
 */

import {
  ENTITY_IDS,
  ENTITY_PROPERTY_IDS,
  SPATIAL_CONSTANTS,
  createPanelBasis,
  intersectRayPlane,
  type PanelBasis,
  type Vec3,
} from '@spd/shared';
import type {
  BedrockDimensionLike,
  BedrockEntityLike,
  BedrockPlayerLike,
  BedrockRuntime,
  BedrockTextPrimitiveLike,
  RgbaColor,
} from '../runtime/bedrock-types.ts';
import type { AudioDirector } from '../audio/audio-director.ts';

export interface UiButtonRect {
  readonly id: string;
  readonly label: string;
  /** Normalized panel UV bounds (`u ∈ [0,1]` left→right, `v ∈ [0,1]` top→bottom). */
  readonly u0: number;
  readonly v0: number;
  readonly u1: number;
  readonly v1: number;
  readonly enabled?: boolean;
  /** Optional spawned interactive child entity (e.g., `spd:ui_button`, `spd:ui_hero_card`, `spd:ui_icon`). */
  readonly entityTypeId?: string;
  readonly entityVariant?: number;
  readonly iconU?: number;
  readonly iconV?: number;
  readonly labelColor?: RgbaColor;
  readonly onClick: () => void;
}

export interface UiTextLabel {
  readonly text: string;
  readonly u: number;
  readonly v: number;
  readonly scale?: number;
  readonly color?: RgbaColor;
}

export interface UiIconPlacement {
  readonly u: number;
  readonly v: number;
  /** `0` = `icons.png` (`16×8`), `1` = `items.png` (`16×32` for `WndBag`). */
  readonly atlasVariant: 0 | 1;
  readonly iconU: number;
  readonly iconV: number;
}

export interface WorldSpacePanelSpec {
  readonly id: string;
  readonly width: number;
  readonly height: number;
  readonly anchor: 'lobby' | 'wall_safe';
  readonly backdropEntityId?: string;
  readonly backdropVariant?: number;
  readonly buttons: UiButtonRect[];
  readonly labels?: UiTextLabel[];
  readonly icons?: UiIconPlacement[];
  /** Anti-misclick delay in ticks (e.g., `4` ticks = `0.2s` for Chasm confirm). */
  readonly guardTicks?: number;
  readonly cancelable?: boolean;
  readonly playOpenSfx?: boolean;
  readonly onDismiss?: () => void;
}

export interface PanelAnchorPlacement {
  readonly center: Vec3;
  readonly basis: PanelBasis;
  readonly yawDeg: number;
  readonly distance: number;
}

/**
 * Computes a wall-safe upright world-space anchor directly in front of `player`
 * so a `width × height` panel NEVER clips into `2×2×4` corridor walls.
 */
export function computeWallSafeAnchor(
  dimension: BedrockDimensionLike,
  player: BedrockPlayerLike,
  width: number,
  height: number,
): PanelAnchorPlacement {
  const eye = player.getHeadLocation();
  const view = player.getViewDirection();
  const horizLen = Math.hypot(view.x, view.z);
  const fx = horizLen > 1e-4 ? view.x / horizLen : 0;
  const fz = horizLen > 1e-4 ? view.z / horizLen : -1;

  const basis = createPanelBasis({ x: fx, y: 0, z: fz });

  // Forward wall clearance check (`maxDistance = 2.0m`, clamp `d ∈ [0.95, 1.45]`)
  const fwdHit = dimension.getBlockFromRay(
    eye,
    { x: fx, y: 0, z: fz },
    { maxDistance: 2.0, includeLiquidBlocks: false, includePassableBlocks: false },
  );
  let distance = 1.45;
  if (fwdHit) {
    const hitX = fwdHit.block.location.x + fwdHit.faceLocation.x;
    const hitZ = fwdHit.block.location.z + fwdHit.faceLocation.z;
    const wallDist = Math.hypot(hitX - eye.x, hitZ - eye.z);
    distance = Math.min(1.45, Math.max(0.95, wallDist - 0.35));
  }

  let cx = eye.x + fx * distance;
  const cy = Math.max(SPATIAL_CONSTANTS.FLOOR_WALK_Y + height * 0.5 + 0.1, eye.y - 0.05);
  let cz = eye.z + fz * distance;

  // Lateral wall-clearance check (`-right` and `+right` by `width/2 + 0.15m`)
  const halfSpan = width * 0.5 + 0.15;
  const leftHit = dimension.getBlockFromRay(
    { x: cx, y: cy, z: cz },
    { x: -basis.right.x, y: 0, z: -basis.right.z },
    { maxDistance: halfSpan, includeLiquidBlocks: false, includePassableBlocks: false },
  );
  const rightHit = dimension.getBlockFromRay(
    { x: cx, y: cy, z: cz },
    { x: basis.right.x, y: 0, z: basis.right.z },
    { maxDistance: halfSpan, includeLiquidBlocks: false, includePassableBlocks: false },
  );

  let nudge = 0;
  if (leftHit && !rightHit) {
    const hx = leftHit.block.location.x + leftHit.faceLocation.x;
    const hz = leftHit.block.location.z + leftHit.faceLocation.z;
    const dLeft = Math.hypot(hx - cx, hz - cz);
    nudge = Math.max(0, halfSpan - dLeft);
  } else if (rightHit && !leftHit) {
    const hx = rightHit.block.location.x + rightHit.faceLocation.x;
    const hz = rightHit.block.location.z + rightHit.faceLocation.z;
    const dRight = Math.hypot(hx - cx, hz - cz);
    nudge = -Math.max(0, halfSpan - dRight);
  }

  cx += basis.right.x * nudge;
  cz += basis.right.z * nudge;

  const yawDeg = (Math.atan2(-basis.normal.x, basis.normal.z) * 180) / Math.PI;
  return {
    center: { x: cx, y: cy, z: cz },
    basis,
    yawDeg,
    distance,
  };
}

/**
 * Fixed anchor in the pitch-black void Lobby (`Z = -3.0`, facing South toward player at `(0.5, 100, 0.5)`).
 */
export function getLobbyPanelAnchor(): PanelAnchorPlacement {
  const basis = createPanelBasis({ x: 0, y: 0, z: -1 });
  return {
    center: {
      x: SPATIAL_CONSTANTS.LOBBY_PLAYER_POS.x,
      y: SPATIAL_CONSTANTS.PLAYER_EYE_Y,
      z: SPATIAL_CONSTANTS.LOBBY_TITLE_PANEL_Z,
    },
    basis,
    yawDeg: 0,
    distance: Math.abs(SPATIAL_CONSTANTS.LOBBY_TITLE_PANEL_Z - SPATIAL_CONSTANTS.LOBBY_PLAYER_POS.z),
  };
}

/** Maps panel normalized UV `(u ∈ [0,1], v ∈ [0,1])` onto exact 3D world position slightly in front of panel plane. */
export function panelUvToWorld(
  anchor: PanelAnchorPlacement,
  width: number,
  height: number,
  u: number,
  v: number,
  frontOffset = 0.02,
): Vec3 {
  const localX = (u - 0.5) * width;
  const localY = (0.5 - v) * height;
  return {
    x:
      anchor.center.x +
      anchor.basis.right.x * localX +
      anchor.basis.up.x * localY +
      anchor.basis.normal.x * frontOffset,
    y:
      anchor.center.y +
      anchor.basis.right.y * localX +
      anchor.basis.up.y * localY +
      anchor.basis.normal.y * frontOffset,
    z:
      anchor.center.z +
      anchor.basis.right.z * localX +
      anchor.basis.up.z * localY +
      anchor.basis.normal.z * frontOffset,
  };
}

interface ActivePanelInstance {
  readonly spec: WorldSpacePanelSpec;
  readonly anchor: PanelAnchorPlacement;
  readonly backdropEntity: BedrockEntityLike;
  readonly childEntities: BedrockEntityLike[];
  readonly buttonEntities: Map<number, BedrockEntityLike>;
  readonly entityIdToButtonIdx: Map<string, number>;
  readonly textPrimitives: BedrockTextPrimitiveLike[];
  readonly openedAtTick: number;
  readonly guardUntilTick: number;
  hoveredIndex: number;
}

export class WorldSpaceUIController {
  private readonly runtime: BedrockRuntime;
  private _dimension?: BedrockDimensionLike;
  private readonly audio: AudioDirector;
  private readonly panelsByPlayer = new Map<string, ActivePanelInstance>();

  constructor(
    runtime: BedrockRuntime,
    audio: AudioDirector,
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

  hasOpenPanel(playerId: string): boolean {
    return this.panelsByPlayer.has(playerId);
  }

  getActivePanelId(playerId: string): string | undefined {
    return this.panelsByPlayer.get(playerId)?.spec.id;
  }

  getActivePanelAnchor(playerId: string): PanelAnchorPlacement | undefined {
    return this.panelsByPlayer.get(playerId)?.anchor;
  }

  getActivePanelButtons(playerId: string): ReadonlyArray<UiButtonRect> {
    return this.panelsByPlayer.get(playerId)?.spec.buttons ?? [];
  }

  getHoveredButtonIndex(playerId: string): number {
    return this.panelsByPlayer.get(playerId)?.hoveredIndex ?? -1;
  }

  /**
   * Computes the exact 3D world center of a button on the player's currently open panel
   * (useful for aim helpers & deterministic tests).
   */
  getButtonWorldCenter(playerId: string, buttonId: string): Vec3 | null {
    const active = this.panelsByPlayer.get(playerId);
    if (!active) return null;
    const btn = active.spec.buttons.find((b) => b.id === buttonId);
    if (!btn) return null;
    return panelUvToWorld(
      active.anchor,
      active.spec.width,
      active.spec.height,
      (btn.u0 + btn.u1) * 0.5,
      (btn.v0 + btn.v1) * 0.5,
      0.02,
    );
  }

  /**
   * Opens a fixed world-space 2D panel for `player`, replacing any previously open panel
   * and playing mandatory `spd.ui.open` SFX unless explicitly muted.
   */
  openPanel(player: BedrockPlayerLike, spec: WorldSpacePanelSpec): PanelAnchorPlacement {
    if (this.panelsByPlayer.has(player.id)) {
      this.closePanel(player, false);
    }

    const anchor =
      spec.anchor === 'lobby'
        ? getLobbyPanelAnchor()
        : computeWallSafeAnchor(this.dimension, player, spec.width, spec.height);

    const backdropId = spec.backdropEntityId ?? ENTITY_IDS.UI_PANEL;
    const backdrop = this.dimension.spawnEntity(backdropId, anchor.center);
    backdrop.setRotation({ x: 0, y: anchor.yawDeg });
    backdrop.setProperty(ENTITY_PROPERTY_IDS.VARIANT, spec.backdropVariant ?? 0);
    backdrop.setProperty(ENTITY_PROPERTY_IDS.HOVER_IDX, -1);
    backdrop.setProperty(ENTITY_PROPERTY_IDS.IN_FOV, true);

    const childEntities: BedrockEntityLike[] = [];
    const buttonEntities = new Map<number, BedrockEntityLike>();
    const entityIdToButtonIdx = new Map<string, number>();
    const textPrimitives: BedrockTextPrimitiveLike[] = [];

    // Spawn interactive button/card entities + button labels
    for (let i = 0; i < spec.buttons.length; i++) {
      const btn = spec.buttons[i]!;
      const uMid = (btn.u0 + btn.u1) * 0.5;
      const vMid = (btn.v0 + btn.v1) * 0.5;
      const btnWorld = panelUvToWorld(anchor, spec.width, spec.height, uMid, vMid, 0.03);

      if (btn.entityTypeId) {
        const child = this.dimension.spawnEntity(btn.entityTypeId, btnWorld);
        child.setRotation({ x: 0, y: anchor.yawDeg });
        child.setProperty(ENTITY_PROPERTY_IDS.HOVERED, false);
        child.setProperty(ENTITY_PROPERTY_IDS.IN_FOV, true);
        if (btn.entityVariant !== undefined) {
          child.setProperty(ENTITY_PROPERTY_IDS.VARIANT, btn.entityVariant);
        }
        if (btn.iconU !== undefined) {
          child.setProperty(ENTITY_PROPERTY_IDS.ICON_U, btn.iconU);
        }
        if (btn.iconV !== undefined) {
          child.setProperty(ENTITY_PROPERTY_IDS.ICON_V, btn.iconV);
        }
        childEntities.push(child);
        buttonEntities.set(i, child);
        entityIdToButtonIdx.set(child.id, i);
      }

      if (btn.label) {
        const prim = this.addPanelText(
          player,
          panelUvToWorld(anchor, spec.width, spec.height, uMid, vMid, 0.045),
          anchor.yawDeg,
          btn.label,
          0.55,
          btn.labelColor ??
            (btn.enabled === false
              ? { red: 0.55, green: 0.55, blue: 0.55, alpha: 1 }
              : { red: 1, green: 0.96, blue: 0.85, alpha: 1 }),
        );
        if (prim) textPrimitives.push(prim);
      }
    }

    // Spawn decorative / inventory icons (supports dual-atlas `variant=0` `icons.png` & `variant=1` `items.png`!)
    for (const icon of spec.icons ?? []) {
      const iconPos = panelUvToWorld(anchor, spec.width, spec.height, icon.u, icon.v, 0.035);
      const iconEnt = this.dimension.spawnEntity(ENTITY_IDS.UI_ICON, iconPos);
      iconEnt.setRotation({ x: 0, y: anchor.yawDeg });
      iconEnt.setProperty(ENTITY_PROPERTY_IDS.VARIANT, icon.atlasVariant);
      iconEnt.setProperty(ENTITY_PROPERTY_IDS.ICON_U, icon.iconU);
      iconEnt.setProperty(ENTITY_PROPERTY_IDS.ICON_V, icon.iconV);
      iconEnt.setProperty(ENTITY_PROPERTY_IDS.IN_FOV, true);
      childEntities.push(iconEnt);
    }

    // Spawn static/dynamic TextPrimitive labels
    for (const lbl of spec.labels ?? []) {
      const pos = panelUvToWorld(anchor, spec.width, spec.height, lbl.u, lbl.v, 0.04);
      const prim = this.addPanelText(
        player,
        pos,
        anchor.yawDeg,
        lbl.text,
        lbl.scale ?? 0.6,
        lbl.color ?? { red: 1, green: 1, blue: 1, alpha: 1 },
      );
      if (prim) textPrimitives.push(prim);
    }

    const now = this.runtime.system.currentTick;
    const guardTicks = Math.max(0, Math.floor(spec.guardTicks ?? 0));

    this.panelsByPlayer.set(player.id, {
      spec,
      anchor,
      backdropEntity: backdrop,
      childEntities,
      buttonEntities,
      entityIdToButtonIdx,
      textPrimitives,
      openedAtTick: now,
      guardUntilTick: now + guardTicks,
      hoveredIndex: -1,
    });

    if (spec.playOpenSfx !== false) {
      this.audio.playUiOpen(player);
    }

    return anchor;
  }

  /**
   * Evaluates analytical ray-plane intersection every tick (`20 Hz`) to update hover highlights
   * (`spd:hover_idx`, `spd:hovered`) and play `spd.ui.hover` on button entry.
   */
  tickHover(player: BedrockPlayerLike): number {
    const active = this.panelsByPlayer.get(player.id);
    if (!active) return -1;

    const hitIdx = this.raycastPanelButtonIndex(player, active);
    if (hitIdx !== active.hoveredIndex) {
      const prevIdx = active.hoveredIndex;
      active.hoveredIndex = hitIdx;

      if (active.backdropEntity.isValid) {
        active.backdropEntity.setProperty(ENTITY_PROPERTY_IDS.HOVER_IDX, hitIdx);
      }
      if (prevIdx >= 0) {
        const prevEnt = active.buttonEntities.get(prevIdx);
        if (prevEnt && prevEnt.isValid) {
          prevEnt.setProperty(ENTITY_PROPERTY_IDS.HOVERED, false);
        }
      }
      if (hitIdx >= 0) {
        const nextEnt = active.buttonEntities.get(hitIdx);
        if (nextEnt && nextEnt.isValid) {
          nextEnt.setProperty(ENTITY_PROPERTY_IDS.HOVERED, true);
        }
        this.audio.playUiHover(player);
      }
    }
    return hitIdx;
  }

  /**
   * Handles left-click punch (`playerSwingStart`) against the open world-space 2D panel.
   * Respects `guardUntilTick` (anti-misclick guard, e.g. 0.2s on Chasm confirmation).
   */
  handleLeftClick(player: BedrockPlayerLike): boolean {
    const active = this.panelsByPlayer.get(player.id);
    if (!active) return false;

    if (this.runtime.system.currentTick < active.guardUntilTick) {
      return false;
    }

    const idx = this.raycastPanelButtonIndex(player, active);
    if (idx < 0) {
      if (active.spec.cancelable) {
        this.dismissPanel(player);
        return true;
      }
      return false;
    }

    return this.activateButton(player, active, idx);
  }

  /**
   * Touch fallback (`playerInteractWithEntity`) activating tapped child UI buttons directly.
   */
  handleTouchInteract(player: BedrockPlayerLike, targetEntity: BedrockEntityLike): boolean {
    const active = this.panelsByPlayer.get(player.id);
    if (!active) return false;
    if (this.runtime.system.currentTick < active.guardUntilTick) return false;

    const idx = active.entityIdToButtonIdx.get(targetEntity.id);
    if (idx === undefined) {
      return this.handleLeftClick(player);
    }
    return this.activateButton(player, active, idx);
  }

  dismissPanel(player: BedrockPlayerLike): boolean {
    const active = this.panelsByPlayer.get(player.id);
    if (!active) return false;
    if (active.spec.cancelable === false) return false;
    const onDismiss = active.spec.onDismiss;
    this.closePanel(player, true);
    onDismiss?.();
    return true;
  }

  closePanel(player: BedrockPlayerLike, playCloseSfx = true): void {
    const active = this.panelsByPlayer.get(player.id);
    if (!active) return;
    this.panelsByPlayer.delete(player.id);

    const mgr = this.runtime.world.primitiveShapesManager;
    for (const prim of active.textPrimitives) {
      try {
        mgr.removeText(prim);
      } catch {
        // ignore
      }
    }
    for (const child of active.childEntities) {
      try {
        if (child.isValid) child.remove();
      } catch {
        // ignore
      }
    }
    try {
      if (active.backdropEntity.isValid) active.backdropEntity.remove();
    } catch {
      // ignore
    }

    if (playCloseSfx) {
      this.audio.playUiClose(player);
    }
  }

  closeAllForPlayerId(playerId: string): void {
    const active = this.panelsByPlayer.get(playerId);
    if (!active) return;
    this.panelsByPlayer.delete(playerId);
    const mgr = this.runtime.world.primitiveShapesManager;
    for (const prim of active.textPrimitives) {
      try {
        mgr.removeText(prim);
      } catch {
        // ignore
      }
    }
    for (const child of active.childEntities) {
      try {
        if (child.isValid) child.remove();
      } catch {
        // ignore
      }
    }
    try {
      if (active.backdropEntity.isValid) active.backdropEntity.remove();
    } catch {
      // ignore
    }
  }

  private activateButton(
    player: BedrockPlayerLike,
    active: ActivePanelInstance,
    idx: number,
  ): boolean {
    const btn = active.spec.buttons[idx];
    if (!btn || btn.enabled === false) return false;
    this.audio.playUiClick(player);
    btn.onClick();
    return true;
  }

  private raycastPanelButtonIndex(
    player: BedrockPlayerLike,
    active: ActivePanelInstance,
  ): number {
    const hit = intersectRayPlane(
      player.getHeadLocation(),
      player.getViewDirection(),
      active.anchor.center,
      active.anchor.basis.normal,
      active.anchor.basis.right,
      active.anchor.basis.up,
      active.spec.width,
      active.spec.height,
    );
    if (!hit.hit) return -1;

    for (let i = 0; i < active.spec.buttons.length; i++) {
      const b = active.spec.buttons[i]!;
      if (hit.u >= b.u0 && hit.u <= b.u1 && hit.v >= b.v0 && hit.v <= b.v1) {
        return i;
      }
    }
    return -1;
  }

  private addPanelText(
    player: BedrockPlayerLike,
    location: Vec3,
    yawDeg: number,
    text: string,
    scale: number,
    color: RgbaColor,
  ): BedrockTextPrimitiveLike | null {
    const mgr = this.runtime.world.primitiveShapesManager;
    if (mgr.getShapes().length >= mgr.maxShapes) return null;

    const prim = this.runtime.factories.createTextPrimitive(location, text);
    prim.useRotation = true;
    prim.rotation = { x: 0, y: yawDeg, z: 0 };
    prim.depthTest = true;
    prim.scale = scale;
    prim.color = color;
    prim.backgroundColorOverride = { red: 0, green: 0, blue: 0, alpha: 0 };
    prim.visibleTo = [player];
    mgr.addText(prim, this.dimension);
    return prim;
  }
}
