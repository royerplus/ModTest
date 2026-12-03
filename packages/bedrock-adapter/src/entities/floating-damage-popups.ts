/**
 * F15 — `FloatingDamagePopups`: 1st-Person Perspective Floating Combat Numbers & Status Popups.
 *
 * Dual-channel world-space renderer anchored at the struck torso `(x, y + 1.15, z)`:
 *  1. **GPU Billboard Particle Channel (`spd:damage_digit` + `spd:damage_icon`)**:
 *     - Used for numeric/signed damage, healing, gold, and icon-tagged numbers (`"-7"`, `"+5"`, `"12"`).
 *     - Populates exact `MolangVariableMap` variables verified in `spd_damage_digit.particle.json`
 *       (`v.digit` matching `DIGIT_ORDER = "0123456789-+!?M "`, `v.color_r`, `v.color_g`, `v.color_b`)
 *       and `spd_damage_icon.particle.json` (`v.icon_id`, `v.icon_u`, `v.icon_v` on the 18×8 grid of
 *       `effects/text_icons.png`).
 *  2. **Camera-Facing `TextPrimitive` Billboard Channel**:
 *     - Used for localized status/combat words (`"¡SORPRESA!"`, `"ESQUIVADO"`, `"BLOQUEADO"`, `"LV UP!"`).
 *     - Explicitly sets `useRotation = false`, `depthTest = true` (overriding BDS `false` default!),
 *       transparent `backgroundColorOverride`, steps upward `+0.035m/tick` over `16` ticks (`0.8s`),
 *       and auto-removes cleanly while strictly guarding `world.primitiveShapesManager.maxShapes` (`1000`).
 */

import {
  FLOATING_TEXT_ICON_IDS,
  PARTICLE_IDS,
  tileToWorldCenter,
  type FloatingTextColor,
  type GridPos,
  type ParticleId,
  type Vec3,
} from '@spd/shared';
import type {
  BedrockDimensionLike,
  BedrockPlayerLike,
  BedrockRuntime,
  BedrockTextPrimitiveLike,
  RgbColor,
  RgbaColor,
} from '../runtime/bedrock-types.ts';

/** Matches `DIGIT_ORDER = "0123456789-+!?M "` in `tools/asset-pipeline/build_ui_textures.py`. */
export const DAMAGE_DIGIT_ORDER = '0123456789-+!?M ';
export const DAMAGE_POPUP_TORSO_Y = 1.38;
export const DAMAGE_DIGIT_SPACING = 0.28;
export const TEXT_POPUP_LIFETIME_TICKS = 16;
export const TEXT_POPUP_RISE_PER_TICK = 0.035;
/** Reserve headroom in `maxShapes = 1000` so World-Space 2D UI windows never starve. */
export const POPUP_SHAPES_HEADROOM = 120;

const FLOATING_COLORS: Readonly<Record<FloatingTextColor, RgbColor>> = {
  default: { red: 1.0, green: 1.0, blue: 1.0 },
  negative: { red: 1.0, green: 0.22, blue: 0.22 },
  positive: { red: 0.25, green: 0.95, blue: 0.35 },
  warning: { red: 1.0, green: 0.82, blue: 0.18 },
  neutral: { red: 0.78, green: 0.62, blue: 1.0 },
};

const ICON_NAME_MAP: Readonly<Record<string, number>> = {
  phys_dmg: FLOATING_TEXT_ICON_IDS.PHYS_DMG,
  phys_dmg_no_block: FLOATING_TEXT_ICON_IDS.PHYS_DMG_NO_BLOCK,
  magic_dmg: FLOATING_TEXT_ICON_IDS.MAGIC_DMG,
  pick_dmg: FLOATING_TEXT_ICON_IDS.PICK_DMG,
  hunger: FLOATING_TEXT_ICON_IDS.HUNGER,
  burning: FLOATING_TEXT_ICON_IDS.BURNING,
  shocking: FLOATING_TEXT_ICON_IDS.SHOCKING,
  frost: FLOATING_TEXT_ICON_IDS.FROST,
  water: FLOATING_TEXT_ICON_IDS.WATER,
  bleeding: FLOATING_TEXT_ICON_IDS.BLEEDING,
  toxic: FLOATING_TEXT_ICON_IDS.TOXIC,
  corrosion: FLOATING_TEXT_ICON_IDS.CORROSION,
  poison: FLOATING_TEXT_ICON_IDS.POISON,
  ooze: FLOATING_TEXT_ICON_IDS.OOZE,
  healing: FLOATING_TEXT_ICON_IDS.HEALING,
  shielding: FLOATING_TEXT_ICON_IDS.SHIELDING,
  experience: FLOATING_TEXT_ICON_IDS.EXPERIENCE,
  strength: FLOATING_TEXT_ICON_IDS.STRENGTH,
  gold: FLOATING_TEXT_ICON_IDS.GOLD,
  energy: FLOATING_TEXT_ICON_IDS.ENERGY,
  hit_supr: FLOATING_TEXT_ICON_IDS.HIT_SUPR,
};

export function resolveFloatingIconId(iconId?: number | string): number {
  if (iconId === undefined) return FLOATING_TEXT_ICON_IDS.NO_ICON;
  if (typeof iconId === 'number') {
    return Number.isInteger(iconId) && iconId >= 0 ? iconId : FLOATING_TEXT_ICON_IDS.NO_ICON;
  }
  const normalized = iconId.trim().toLowerCase();
  if (normalized in ICON_NAME_MAP) {
    return ICON_NAME_MAP[normalized]!;
  }
  const upperKey = iconId.trim().toUpperCase() as keyof typeof FLOATING_TEXT_ICON_IDS;
  if (upperKey in FLOATING_TEXT_ICON_IDS) {
    return FLOATING_TEXT_ICON_IDS[upperKey];
  }
  const parsed = Number.parseInt(normalized, 10);
  return Number.isInteger(parsed) && parsed >= 0 ? parsed : FLOATING_TEXT_ICON_IDS.NO_ICON;
}

/**
 * Returns `true` when `text` can be rendered strictly via the `spd:damage_digit` GPU particle atlas
 * (`0-9`, `-`, `+`, `!`, `?`, `M`, space — non-empty, <= 8 chars).
 */
export function isParticleDigitText(text: string): boolean {
  const trimmed = text.trim();
  if (trimmed.length === 0 || trimmed.length > 8) return false;
  for (let i = 0; i < trimmed.length; i++) {
    if (!DAMAGE_DIGIT_ORDER.includes(trimmed[i]!)) return false;
  }
  return true;
}

interface ActiveTextPopup {
  primitive: BedrockTextPrimitiveLike;
  ageTicks: number;
  maxTicks: number;
}

export interface SpawnFloatingTextOptions {
  pos: GridPos;
  text: string;
  color: FloatingTextColor;
  iconId?: number | string;
  viewerPos?: Vec3;
  players?: ReadonlyArray<BedrockPlayerLike>;
}

export class FloatingDamagePopups {
  private readonly runtime: BedrockRuntime;
  private _dimension?: BedrockDimensionLike;
  private readonly activeTextPopups: ActiveTextPopup[] = [];

  constructor(runtime: BedrockRuntime, dimension?: BedrockDimensionLike) {
    this.runtime = runtime;
    this._dimension = dimension;
  }

  private get dimension(): BedrockDimensionLike {
    this._dimension ??= this.runtime.world.getDimension('overworld');
    return this._dimension;
  }

  getActiveTextPopupCount(): number {
    return this.activeTextPopups.length;
  }

  /**
   * Renders a floating combat/status popup in 3D world-space at the struck tile's upper torso.
   * Returns `'particle'` if rendered via GPU billboard particles, or `'text_primitive'` if
   * rendered via `TextPrimitive`.
   */
  spawnFloatingText(
    arenaOrigin: Vec3,
    opts: SpawnFloatingTextOptions,
  ): 'particle' | 'text_primitive' {
    const center = tileToWorldCenter(arenaOrigin, opts.pos.x, opts.pos.y);
    const anchor: Vec3 = {
      x: center.x,
      y: center.y + DAMAGE_POPUP_TORSO_Y,
      z: center.z,
    };
    const rgb = FLOATING_COLORS[opts.color] ?? FLOATING_COLORS.default;
    const resolvedIcon = resolveFloatingIconId(opts.iconId);

    // CRITICAL 1st-person camera guard: if the popup is on the viewer's OWN tile (`distXZ < 0.9m`,
    // e.g. hero taking damage, earning XP, picking up gold, healing), NEVER spawn giant billboard
    // particles (`spd:damage_digit`/`spd:damage_icon`) inside the player's eyeballs! Instead show
    // a small peripheral `TextPrimitive` cleanly offset in front & to the right of the camera.
    const distXZ = opts.viewerPos
      ? Math.hypot(anchor.x - opts.viewerPos.x, anchor.z - opts.viewerPos.z)
      : Infinity;
    if (distXZ < 0.9) {
      const players = opts.players ?? this.runtime.world.getAllPlayers();
      const primary = players[0];
      if (primary && opts.viewerPos) {
        const view = primary.getViewDirection();
        const fLen = Math.hypot(view.x, view.z);
        const fx = fLen > 1e-4 ? view.x / fLen : 0;
        const fz = fLen > 1e-4 ? view.z / fLen : -1;
        // right = cross(forward, up) = (-fz, 0, fx)
        const rx = -fz;
        const rz = fx;
        this.spawnTextPrimitivePopup(
          {
            x: opts.viewerPos.x + fx * 1.65 + rx * 0.48,
            y: opts.viewerPos.y + 1.08,
            z: opts.viewerPos.z + fz * 1.65 + rz * 0.48,
          },
          opts.text.trim(),
          { ...rgb, alpha: 1.0 },
          players,
          0.22,
        );
      }
      return 'text_primitive';
    }

    if (isParticleDigitText(opts.text)) {
      this.spawnParticleDigits(anchor, opts.text.trim(), rgb, resolvedIcon, opts.viewerPos);
      return 'particle';
    }

    // If an icon was also attached to a localized word popup, spawn the icon particle beside it.
    if (resolvedIcon >= 0) {
      this.spawnIconParticle(
        { x: anchor.x, y: anchor.y + 0.24, z: anchor.z },
        resolvedIcon,
      );
    }

    this.spawnTextPrimitivePopup(
      anchor,
      opts.text,
      { ...rgb, alpha: 1.0 },
      opts.players ?? this.runtime.world.getAllPlayers(),
    );
    return 'text_primitive';
  }

  /**
   * Emits any of the 6 non-digit custom elemental/combat particles
   * (`BLOOD_BURST`, `GOO_WARN`, `WATER_SPLASH`, `GRASS_LEAF`, `SECRET_GLINT`, `CHASM_MIST`).
   */
  spawnEffectParticle(
    arenaOrigin: Vec3,
    pos: GridPos,
    particleId: ParticleId,
    yOffset?: number,
    viewerPos?: Vec3,
  ): void {
    const center = tileToWorldCenter(arenaOrigin, pos.x, pos.y);
    const distXZ = viewerPos
      ? Math.hypot(center.x - viewerPos.x, center.z - viewerPos.z)
      : Infinity;
    if (distXZ < 0.9 && particleId === PARTICLE_IDS.BLOOD_BURST) {
      return;
    }
    const defaultY =
      particleId === PARTICLE_IDS.WATER_SPLASH
        ? 0.12
        : particleId === PARTICLE_IDS.GRASS_LEAF
          ? 0.24
          : 0.85;
    try {
      this.dimension.spawnParticle(particleId, {
        x: center.x,
        y: center.y + (yOffset ?? defaultY),
        z: center.z,
      });
    } catch {
      // ignore if chunk unloaded
    }
  }

  /**
   * Advances active `TextPrimitive` popups upward by `TEXT_POPUP_RISE_PER_TICK` and
   * automatically removes expired popups cleanly from `primitiveShapesManager`.
   */
  tick(): void {
    const mgr = this.runtime.world.primitiveShapesManager;
    for (let i = this.activeTextPopups.length - 1; i >= 0; i--) {
      const entry = this.activeTextPopups[i]!;
      entry.ageTicks += 1;
      if (entry.ageTicks >= entry.maxTicks) {
        this.activeTextPopups.splice(i, 1);
        try {
          mgr.removeText(entry.primitive);
        } catch {
          // ignore already removed
        }
        continue;
      }
      entry.primitive.setLocation({
        x: entry.primitive.location.x,
        y: entry.primitive.location.y + TEXT_POPUP_RISE_PER_TICK,
        z: entry.primitive.location.z,
      });
    }
  }

  clearAll(): void {
    const mgr = this.runtime.world.primitiveShapesManager;
    while (this.activeTextPopups.length > 0) {
      const entry = this.activeTextPopups.pop()!;
      try {
        mgr.removeText(entry.primitive);
      } catch {
        // ignore already removed
      }
    }
  }

  private spawnParticleDigits(
    anchor: Vec3,
    text: string,
    rgb: RgbColor,
    iconId: number,
    viewerPos?: Vec3,
  ): void {
    // Compute horizontal right vector orthogonal to viewer -> anchor so digits read left-to-right,
    // and nudge 0.45m toward the viewer so the struck mob's 2.5D body never occludes damage numbers!
    let rightX = 1;
    let rightZ = 0;
    let towardX = 0;
    let towardZ = 0;
    if (viewerPos) {
      const dx = anchor.x - viewerPos.x;
      const dz = anchor.z - viewerPos.z;
      const len = Math.hypot(dx, dz);
      if (len > 1e-4) {
        // forward = (dx/len, 0, dz/len); right = cross(forward, up) = (-dz/len, 0, dx/len)
        rightX = -dz / len;
        rightZ = dx / len;
        towardX = -(dx / len) * Math.min(0.45, len * 0.35);
        towardZ = -(dz / len) * Math.min(0.45, len * 0.35);
      }
    }

    const totalSlots = text.length + (iconId >= 0 ? 1 : 0);
    const startOffset = -((totalSlots - 1) * DAMAGE_DIGIT_SPACING) / 2;

    for (let i = 0; i < text.length; i++) {
      const digitIndex = DAMAGE_DIGIT_ORDER.indexOf(text[i]!);
      if (digitIndex < 0) continue;
      const offset = startOffset + i * DAMAGE_DIGIT_SPACING;
      const vars = this.runtime.factories.createMolangVariableMap();
      vars.setFloat('variable.digit', digitIndex);
      vars.setFloat('variable.color_r', rgb.red);
      vars.setFloat('variable.color_g', rgb.green);
      vars.setFloat('variable.color_b', rgb.blue);
      try {
        this.dimension.spawnParticle(
          PARTICLE_IDS.DAMAGE_DIGIT,
          {
            x: anchor.x + towardX + rightX * offset,
            y: anchor.y,
            z: anchor.z + towardZ + rightZ * offset,
          },
          vars,
        );
      } catch {
        // ignore if particle out of loaded chunk
      }
    }

    if (iconId >= 0) {
      const iconOffset = startOffset + text.length * DAMAGE_DIGIT_SPACING;
      this.spawnIconParticle(
        {
          x: anchor.x + towardX + rightX * iconOffset,
          y: anchor.y,
          z: anchor.z + towardZ + rightZ * iconOffset,
        },
        iconId,
      );
    }
  }

  private spawnIconParticle(location: Vec3, iconId: number): void {
    const vars = this.runtime.factories.createMolangVariableMap();
    vars.setFloat('variable.icon_id', iconId);
    vars.setFloat('variable.icon_u', iconId % 18);
    vars.setFloat('variable.icon_v', Math.floor(iconId / 18));
    try {
      this.dimension.spawnParticle(PARTICLE_IDS.DAMAGE_ICON, location, vars);
    } catch {
      // ignore if particle out of loaded chunk
    }
  }

  private spawnTextPrimitivePopup(
    anchor: Vec3,
    text: string,
    color: RgbaColor,
    players: ReadonlyArray<BedrockPlayerLike>,
    scale = 0.42,
  ): void {
    const mgr = this.runtime.world.primitiveShapesManager;
    const allowedMax = Math.max(1, mgr.maxShapes - POPUP_SHAPES_HEADROOM);

    // Evict oldest popup(s) if approaching `maxShapes` cap so we never throw `PrimitiveShapeError`.
    while (mgr.getShapes().length >= allowedMax && this.activeTextPopups.length > 0) {
      const oldest = this.activeTextPopups.shift()!;
      try {
        mgr.removeText(oldest.primitive);
      } catch {
        // ignore
      }
    }
    if (mgr.getShapes().length >= mgr.maxShapes) {
      return;
    }

    const prim = this.runtime.factories.createTextPrimitive(anchor, text);
    prim.useRotation = false; // camera-facing 1st-person billboard
    prim.depthTest = true; // MUST explicitly set `true` (BDS default is `false`!)
    prim.scale = scale;
    prim.color = color;
    prim.backgroundColorOverride = { red: 0, green: 0, blue: 0, alpha: 0 };
    if (players.length > 0) {
      prim.visibleTo = [...players];
    }

    mgr.addText(prim, this.dimension);
    this.activeTextPopups.push({
      primitive: prim,
      ageTicks: 0,
      maxTicks: TEXT_POPUP_LIFETIME_TICKS,
    });
  }
}
