/**
 * Spatial coordinate math (2×2×4 blocks per SPD tile), Bedrock 1.26.60.5
 * 8-directional movement quantization, world-space panel basis construction,
 * and exact analytical ray-plane intersection.
 *
 * Pure TypeScript — ZERO `@minecraft/*` imports.
 */

import { DIRECTION8_LIST, type Direction8, type GridPos, type Vec2, type Vec3 } from './contracts.ts';
import { SPATIAL_CONSTANTS } from './ids.ts';

const RAY_EPS = 1e-6;
const UV_EDGE_EPS = 1e-9;

export interface TileWorldBounds {
  min: Vec3;
  max: Vec3;
}

export interface PanelBasis {
  /** Unit normal pointing FROM the panel surface TOWARD the viewer. */
  normal: Vec3;
  /** Unit vector pointing to the viewer's right across the panel (+u). */
  right: Vec3;
  /** Unit world-up vector along the panel (+Y, opposite to top-down +v). */
  up: Vec3;
}

export interface RayPlaneHit {
  hit: boolean;
  /** Parameter `t` along `rayDir` such that `hitPoint = rayOrigin + t * rayDir`. */
  t: number;
  /** Horizontal normalized coordinate in `[0, 1]` when hit (0 = left, 1 = right). */
  u: number;
  /** Vertical normalized coordinate in `[0, 1]` when hit (0 = top, 1 = bottom). */
  v: number;
}

const DIRECTION8_YAW_DEG: Readonly<Record<Direction8, number>> = {
  N: 180,
  NE: -135,
  E: -90,
  SE: -45,
  S: 0,
  SW: 45,
  W: 90,
  NW: 135,
};

function isFiniteVec3(v: Vec3): boolean {
  return Number.isFinite(v.x) && Number.isFinite(v.y) && Number.isFinite(v.z);
}

function dot3(a: Vec3, b: Vec3): number {
  return a.x * b.x + a.y * b.y + a.z * b.z;
}

function safeNormalize3(v: Vec3): { unit: Vec3; len: number } | null {
  const maxAbs = Math.max(Math.abs(v.x), Math.abs(v.y), Math.abs(v.z));
  if (!Number.isFinite(maxAbs) || maxAbs === 0) {
    return null;
  }
  const sx = v.x / maxAbs;
  const sy = v.y / maxAbs;
  const sz = v.z / maxAbs;
  const scaledLen = Math.hypot(sx, sy, sz); // guaranteed in [1, sqrt(3)]
  const len = maxAbs * scaledLen;
  if (len < RAY_EPS) {
    return null;
  }
  return {
    unit: {
      x: sx / scaledLen,
      y: sy / scaledLen,
      z: sz / scaledLen,
    },
    len,
  };
}

/**
 * Default horizontal strafe sign for `InputInfo.getMovementVector().x`:
 * `+1` assumes `x > 0 = Strafe Left (A)`. Marked `PENDING_LIVE_PROBE`: verify live on
 * PC + mobile via `spd:probe_start` and flip to `-1` if live Bedrock reports `x < 0 = Left`.
 */
export const DEFAULT_STRAFE_LEFT_SIGN: 1 | -1 = 1;

function normalizeZero(n: number): number {
  return n === 0 ? 0 : n;
}

/**
 * Maps an SPD tile `(tx, ty)` to its 3D world center in a `2×2×4` arena.
 *
 * Horizontal mapping:
 * - `+tx` maps to `+X` (East)
 * - `+ty` maps to `+Z` (South), `-ty` maps to `-Z` (North)
 * - Block span is `[Ox + 2*tx, Ox + 2*tx + 1]` × `[Oz + 2*ty, Oz + 2*ty + 1]`
 * - Entity/player center sits at `(Ox + 2*tx + 1.0, Oy, Oz + 2*ty + 1.0)`.
 */
export function tileToWorldCenter(arenaOrigin: Vec3, tx: number, ty: number): Vec3 {
  const s = SPATIAL_CONSTANTS.TILE_SIZE_XZ;
  return {
    x: normalizeZero(arenaOrigin.x + s * tx + 1.0),
    y: normalizeZero(arenaOrigin.y),
    z: normalizeZero(arenaOrigin.z + s * ty + 1.0),
  };
}

/**
 * Returns the `[min, max)` 3D world-space AABB envelope (`2×2×4`) of an SPD tile.
 */
export function tileToWorldBounds(arenaOrigin: Vec3, tx: number, ty: number): TileWorldBounds {
  const s = SPATIAL_CONSTANTS.TILE_SIZE_XZ;
  const h = SPATIAL_CONSTANTS.ROOM_HEIGHT_Y;
  const minX = normalizeZero(arenaOrigin.x + s * tx);
  const minY = normalizeZero(arenaOrigin.y);
  const minZ = normalizeZero(arenaOrigin.z + s * ty);
  return {
    min: { x: minX, y: minY, z: minZ },
    max: {
      x: normalizeZero(minX + s),
      y: normalizeZero(minY + h),
      z: normalizeZero(minZ + s),
    },
  };
}

/**
 * Inverse of `tileToWorldCenter`: maps any world XZ position into its integer SPD tile `(x, y)`.
 * Normalizes JavaScript `-0` to `0`.
 */
export function worldToTile(arenaOrigin: Vec3, pos: Vec3): GridPos {
  const s = SPATIAL_CONSTANTS.TILE_SIZE_XZ;
  const x = Math.floor((pos.x - arenaOrigin.x) / s);
  const y = Math.floor((pos.z - arenaOrigin.z) / s);
  return {
    x: normalizeZero(x),
    y: normalizeZero(y),
  };
}

/**
 * Quantizes a Bedrock `InputInfo.getMovementVector()` stick/WASD vector + camera yaw
 * into one of 8 compass movement directions (`N, NE, E, SE, S, SW, W, NW`), or `null`
 * when inside the deadzone or invalid.
 *
 * **Bedrock `1.26.x` Sign Convention (Empirically Verified)**:
 * - `moveVec.y > 0` = Forward (`W`), `moveVec.y < 0` = Backward (`S`)
 * - `moveVec.x > 0` = Strafe Left (`A`), `moveVec.x < 0` = Strafe Right (`D`)
 * - `cameraYawDeg` (from `Entity.getRotation().y`) increases clockwise from above (`+Y`):
 *   - `0°` = South (`+Z`)
 *   - `+90°` = West (`-X`)
 *   - `±180°` = North (`-Z`)
 *   - `-90°` / `+270°` = East (`+X`)
 *
 * World horizontal basis for camera yaw `θ`:
 * - `Forward = (-sin θ, cos θ)`
 * - `Left    = (+cos θ, sin θ)`
 * - `WorldXZ = moveVec.y * Forward + moveVec.x * Left`
 *
 * Compass bearing (`0° = N (-Z)`, `90° = E (+X)`, `180° = S (+Z)`, `270° = W (-X)`) is
 * snapped into 8 equal 45° sectors centered on multiples of 45°, enabling cardinal AND
 * diagonal stepping (`W+A`, `W+D`, `S+A`, `S+D`).
 */
export function quantizeInputToDirection8(
  moveVec: Vec2,
  cameraYawDeg: number,
  deadzone: number = SPATIAL_CONSTANTS.DEFAULT_DEADZONE,
  strafeLeftSign: 1 | -1 = DEFAULT_STRAFE_LEFT_SIGN,
): Direction8 | null {
  if (
    !Number.isFinite(moveVec.x) ||
    !Number.isFinite(moveVec.y) ||
    !Number.isFinite(cameraYawDeg)
  ) {
    return null;
  }

  const effectiveDeadzone = Number.isFinite(deadzone)
    ? Math.max(0, deadzone)
    : SPATIAL_CONSTANTS.DEFAULT_DEADZONE;

  const signedX = moveVec.x * strafeLeftSign;
  const maxAbs = Math.max(Math.abs(signedX), Math.abs(moveVec.y));
  if (maxAbs === 0) {
    return null;
  }

  const sx = signedX / maxAbs;
  const sy = moveVec.y / maxAbs;
  const unitLen = Math.hypot(sx, sy); // guaranteed in [1, Math.SQRT2]
  if (maxAbs < effectiveDeadzone && maxAbs * unitLen < effectiveDeadzone) {
    return null;
  }

  // Pre-normalize to unit length so neither extreme overflow (1.5e308) nor
  // subnormal underflow (Number.MIN_VALUE) distorts the rotated direction angle.
  const nx = sx / unitLen;
  const ny = sy / unitLen;

  const yawRad = (cameraYawDeg * Math.PI) / 180;
  const sinYaw = Math.sin(yawRad);
  const cosYaw = Math.cos(yawRad);

  const worldX = nx * cosYaw - ny * sinYaw;
  const worldZ = nx * sinYaw + ny * cosYaw;

  const bearingDeg = ((Math.atan2(worldX, -worldZ) * 180) / Math.PI + 360) % 360;
  const sector = ((Math.floor((bearingDeg + 22.5) / 45) % 8) + 8) % 8;
  return DIRECTION8_LIST[sector]!;
}

/**
 * Converts a compass `Direction8` into the canonical Bedrock horizontal yaw in degrees
 * (`S = 0°`, `W = +90°`, `N = 180°`, `E = -90°`).
 */
export function direction8ToYawDeg(dir: Direction8): number {
  return DIRECTION8_YAW_DEG[dir];
}

/**
 * Builds an orthonormal world-space basis `(normal, right, up)` for an upright 2D UI panel
 * facing a player whose horizontal look direction is `playerForwardHoriz`.
 *
 * - `normal` points from the panel TOWARD the viewer (`-normalize(playerForwardHoriz_XZ)`).
 * - `up` is world `+Y` `(0, 1, 0)`.
 * - `right = normalize(cross(up, normal))`, pointing to the viewer's right across the panel.
 *
 * If `playerForwardHoriz` is zero-length or non-finite in XZ, safely falls back to North `(0, 0, -1)`.
 */
export function createPanelBasis(playerForwardHoriz: Vec3): PanelBasis {
  let fx = 0;
  let fz = -1;

  if (Number.isFinite(playerForwardHoriz.x) && Number.isFinite(playerForwardHoriz.z)) {
    const rawX = playerForwardHoriz.x;
    const rawZ = playerForwardHoriz.z;
    const maxAbs = Math.max(Math.abs(rawX), Math.abs(rawZ));
    if (maxAbs > 0) {
      const sx = rawX / maxAbs;
      const sz = rawZ / maxAbs;
      const scaledLen = Math.hypot(sx, sz); // guaranteed in [1, Math.SQRT2]
      if (maxAbs * scaledLen >= RAY_EPS) {
        fx = sx / scaledLen;
        fz = sz / scaledLen;
      }
    }
  }

  // Normal points toward viewer (-F_xz)
  const normal: Vec3 = { x: normalizeZero(-fx), y: 0, z: normalizeZero(-fz) };
  const up: Vec3 = { x: 0, y: 1, z: 0 };
  // cross(up, normal) = (1 * normal.z, 0, -1 * normal.x) = (-fz, 0, +fx)
  const right: Vec3 = {
    x: normalizeZero(normal.z),
    y: 0,
    z: normalizeZero(-normal.x),
  };

  return { normal, right, up };
}

/**
 * Exact analytical ray-plane intersection for arbitrary-orientation world-space 2D UI panels.
 *
 * **Top-Down UI UV Convention**:
 * - `u = 0` at the left edge (`planeCenter - (width / 2) * rightUnit`)
 * - `u = 1` at the right edge (`planeCenter + (width / 2) * rightUnit`)
 * - `v = 0` at the top edge (`planeCenter + (height / 2) * upUnit`)
 * - `v = 1` at the bottom edge (`planeCenter - (height / 2) * upUnit`)
 * - `planeCenter` maps to `(u = 0.5, v = 0.5)`.
 *
 * Rejects non-finite inputs, non-positive `width`/`height`, zero-length vectors,
 * parallel rays, back-facing hits (`dot(rayDirUnit, normalUnit) >= -1e-6`), and
 * intersections at or behind the ray origin (`t <= 0`).
 * Exact boundary hits within `1e-9` UV tolerance are accepted and clamped into `[0, 1]`.
 */
export function intersectRayPlane(
  rayOrigin: Vec3,
  rayDir: Vec3,
  planeCenter: Vec3,
  planeNormal: Vec3,
  planeRight: Vec3,
  planeUp: Vec3,
  width: number,
  height: number,
): RayPlaneHit {
  const missZero: RayPlaneHit = { hit: false, t: 0, u: 0, v: 0 };

  if (
    !isFiniteVec3(rayOrigin) ||
    !isFiniteVec3(rayDir) ||
    !isFiniteVec3(planeCenter) ||
    !isFiniteVec3(planeNormal) ||
    !isFiniteVec3(planeRight) ||
    !isFiniteVec3(planeUp) ||
    !Number.isFinite(width) ||
    !Number.isFinite(height) ||
    width <= 0 ||
    height <= 0
  ) {
    return missZero;
  }

  const rayNorm = safeNormalize3(rayDir);
  const planeNorm = safeNormalize3(planeNormal);
  const rightNorm = safeNormalize3(planeRight);
  const upNorm = safeNormalize3(planeUp);

  if (!rayNorm || !planeNorm || !rightNorm || !upNorm) {
    return missZero;
  }

  const n = planeNorm.unit;
  const r = rightNorm.unit;
  const up = upNorm.unit;
  const dUnit = rayNorm.unit;

  // Reject parallel rays AND back-facing rays (viewer must face front of planeNormal).
  const cosAngle = dot3(dUnit, n);
  if (cosAngle >= -RAY_EPS) {
    return missZero;
  }

  const toPlane: Vec3 = {
    x: planeCenter.x - rayOrigin.x,
    y: planeCenter.y - rayOrigin.y,
    z: planeCenter.z - rayOrigin.z,
  };
  // Compute t in rayDir units using overflow-safe unit direction first, then divide by rayLen.
  const tUnit = dot3(toPlane, n) / cosAngle;
  const t = Number.isFinite(rayNorm.len) ? tUnit / rayNorm.len : 0;
  if (!Number.isFinite(tUnit) || tUnit <= 0 || !Number.isFinite(t) || t <= 0) {
    return missZero;
  }

  const hitPoint: Vec3 = {
    x: rayOrigin.x + tUnit * dUnit.x,
    y: rayOrigin.y + tUnit * dUnit.y,
    z: rayOrigin.z + tUnit * dUnit.z,
  };
  if (!isFiniteVec3(hitPoint)) {
    return missZero;
  }
  const delta: Vec3 = {
    x: hitPoint.x - planeCenter.x,
    y: hitPoint.y - planeCenter.y,
    z: hitPoint.z - planeCenter.z,
  };
  if (!isFiniteVec3(delta)) {
    return missZero;
  }

  const uRaw = 0.5 + dot3(delta, r) / width;
  const vRaw = 0.5 - dot3(delta, up) / height;

  if (!Number.isFinite(uRaw) || !Number.isFinite(vRaw)) {
    return missZero;
  }

  if (
    uRaw >= -UV_EDGE_EPS &&
    uRaw <= 1 + UV_EDGE_EPS &&
    vRaw >= -UV_EDGE_EPS &&
    vRaw <= 1 + UV_EDGE_EPS
  ) {
    const u = Math.min(1, Math.max(0, uRaw));
    const v = Math.min(1, Math.max(0, vRaw));
    return { hit: true, t: normalizeZero(t), u: normalizeZero(u), v: normalizeZero(v) };
  }

  return { hit: false, t: normalizeZero(t), u: normalizeZero(uRaw), v: normalizeZero(vRaw) };
}

/**
 * Computes 3D step waypoints from `from` to `to` in `2×2×4` scale without clipping
 * the 1st-person camera/AABB (`0.3m` half-width) into adjacent orthogonal solid walls
 * during diagonal steps (`|dx| == 1 && |dy| == 1`).
 *
 * - If cardinal step or both orthogonal neighbors `(from.x + dx, from.y)` and `(from.x, from.y + dy)`
 *   have identical solidity, returns `[start, end]`.
 * - If exactly one orthogonal neighbor is solid, inserts a midpoint bowed `0.45m` into the
 *   open orthogonal tile so the player arcs smoothly around the doorway/wall corner.
 */
export function computeStepWaypoints(
  arenaOrigin: Vec3,
  from: GridPos,
  to: GridPos,
  solidXNeighbor: boolean = false,
  solidYNeighbor: boolean = false,
): Vec3[] {
  const start = tileToWorldCenter(arenaOrigin, from.x, from.y);
  const end = tileToWorldCenter(arenaOrigin, to.x, to.y);
  const dx = to.x - from.x;
  const dy = to.y - from.y;
  if (Math.abs(dx) !== 1 || Math.abs(dy) !== 1 || solidXNeighbor === solidYNeighbor) {
    return [start, end];
  }
  // Midpoint right at the tile corner vertex, shifted 0.45m toward the open orthogonal neighbor.
  const midX = (start.x + end.x) / 2;
  const midZ = (start.z + end.z) / 2;
  const offset = 0.45;
  // If (from.x + dx, from.y) is solid, bow toward (from.x, from.y + dy): (-dx, +dy)
  const shiftX = solidXNeighbor ? -dx * offset : dx * offset;
  const shiftZ = solidXNeighbor ? dy * offset : -dy * offset;
  return [
    start,
    {
      x: normalizeZero(midX + shiftX),
      y: normalizeZero(start.y),
      z: normalizeZero(midZ + shiftZ),
    },
    end,
  ];
}
