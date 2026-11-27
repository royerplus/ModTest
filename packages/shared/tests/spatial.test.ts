import { describe, expect, test } from 'bun:test';
import {
  DIRECTION8_LIST,
  SPATIAL_CONSTANTS,
  createPanelBasis,
  direction8ToYawDeg,
  intersectRayPlane,
  quantizeInputToDirection8,
  tileToWorldBounds,
  tileToWorldCenter,
  worldToTile,
  type Direction8,
  type Vec2,
  type Vec3,
} from '../src/index.ts';

const SQRT_HALF = Math.SQRT1_2;

describe('tileToWorldCenter, tileToWorldBounds & worldToTile', () => {
  const arenaA = SPATIAL_CONSTANTS.ARENA_A_ORIGIN;

  test('maps tile (0, 0) and positive/negative tiles to exact 2x2x4 world centers', () => {
    expect(tileToWorldCenter(arenaA, 0, 0)).toEqual({ x: 257, y: 100, z: 257 });
    expect(tileToWorldCenter(arenaA, 5, 12)).toEqual({ x: 267, y: 100, z: 281 });
    expect(tileToWorldCenter(arenaA, -1, -2)).toEqual({ x: 255, y: 100, z: 253 });
    expect(tileToWorldCenter(SPATIAL_CONSTANTS.ARENA_B_ORIGIN, 3, 4)).toEqual({
      x: 519,
      y: 100,
      z: 265,
    });
  });

  test('computes exact 2x2x4 world bounds containing the tile center', () => {
    const bounds = tileToWorldBounds(arenaA, 3, 7);
    expect(bounds).toEqual({
      min: { x: 262, y: 100, z: 270 },
      max: { x: 264, y: 104, z: 272 },
    });
    const center = tileToWorldCenter(arenaA, 3, 7);
    expect(center.x).toBe((bounds.min.x + bounds.max.x) / 2);
    expect(center.y).toBe(bounds.min.y);
    expect(center.z).toBe((bounds.min.z + bounds.max.z) / 2);
  });

  test('worldToTile inverts tileToWorldCenter across edges and negative coordinates', () => {
    for (let tx = -5; tx <= 10; tx++) {
      for (let ty = -5; ty <= 10; ty++) {
        const center = tileToWorldCenter(arenaA, tx, ty);
        expect(worldToTile(arenaA, center)).toEqual({ x: tx, y: ty });
      }
    }

    // Exact block boundary transitions
    expect(worldToTile(arenaA, { x: 256.0, y: 100, z: 256.0 })).toEqual({ x: 0, y: 0 });
    expect(worldToTile(arenaA, { x: 257.999, y: 100, z: 257.999 })).toEqual({ x: 0, y: 0 });
    expect(worldToTile(arenaA, { x: 258.0, y: 100, z: 258.0 })).toEqual({ x: 1, y: 1 });
    expect(worldToTile(arenaA, { x: 255.999, y: 100, z: 255.999 })).toEqual({ x: -1, y: -1 });
    expect(worldToTile(arenaA, { x: 254.0, y: 100, z: 254.0 })).toEqual({ x: -1, y: -1 });
    expect(worldToTile(arenaA, { x: 253.999, y: 100, z: 253.999 })).toEqual({ x: -2, y: -2 });
  });

  test('worldToTile, tileToWorldCenter, and tileToWorldBounds normalize -0 to +0', () => {
    const pos = worldToTile({ x: 0, y: 100, z: 0 }, { x: -0, y: 100, z: -0 });
    expect(Object.is(pos.x, 0)).toBe(true);
    expect(Object.is(pos.y, 0)).toBe(true);

    const negZeroOrigin: Vec3 = { x: -0, y: -0, z: -0 };
    const center = tileToWorldCenter(negZeroOrigin, 0, 0);
    expect(Object.is(center.x, 1)).toBe(true);
    expect(Object.is(center.y, 0)).toBe(true);
    expect(Object.is(center.z, 1)).toBe(true);

    const bounds = tileToWorldBounds(negZeroOrigin, 0, 0);
    expect(Object.is(bounds.min.x, 0)).toBe(true);
    expect(Object.is(bounds.min.y, 0)).toBe(true);
    expect(Object.is(bounds.min.z, 0)).toBe(true);
    expect(Object.is(bounds.max.x, 2)).toBe(true);
    expect(Object.is(bounds.max.y, 4)).toBe(true);
    expect(Object.is(bounds.max.z, 2)).toBe(true);

    const cancelOrigin: Vec3 = { x: -2, y: -4, z: -2 };
    const cancelBounds = tileToWorldBounds(cancelOrigin, 0, 0);
    expect(Object.is(cancelBounds.max.x, 0)).toBe(true);
    expect(Object.is(cancelBounds.max.y, 0)).toBe(true);
    expect(Object.is(cancelBounds.max.z, 0)).toBe(true);
  });
});

describe('quantizeInputToDirection8 (Bedrock 1.26.60.5 sign convention)', () => {
  // Bedrock InputInfo.getMovementVector():
  //   W (Forward) = (0, +1), S (Back) = (0, -1)
  //   A (Left)    = (+1, 0), D (Right) = (-1, 0)
  const inputs: ReadonlyArray<{ label: string; vec: Vec2 }> = [
    { label: 'W', vec: { x: 0, y: 1 } },
    { label: 'W+D', vec: { x: -SQRT_HALF, y: SQRT_HALF } },
    { label: 'D', vec: { x: -1, y: 0 } },
    { label: 'S+D', vec: { x: -SQRT_HALF, y: -SQRT_HALF } },
    { label: 'S', vec: { x: 0, y: -1 } },
    { label: 'S+A', vec: { x: SQRT_HALF, y: -SQRT_HALF } },
    { label: 'A', vec: { x: 1, y: 0 } },
    { label: 'W+A', vec: { x: SQRT_HALF, y: SQRT_HALF } },
  ];

  const cameraCases: ReadonlyArray<{ label: string; yaw: number; expected: readonly Direction8[] }> = [
    { label: 'North (+180°)', yaw: 180, expected: ['N', 'NE', 'E', 'SE', 'S', 'SW', 'W', 'NW'] },
    { label: 'North (-180°)', yaw: -180, expected: ['N', 'NE', 'E', 'SE', 'S', 'SW', 'W', 'NW'] },
    { label: 'South (0°)', yaw: 0, expected: ['S', 'SW', 'W', 'NW', 'N', 'NE', 'E', 'SE'] },
    { label: 'East (-90°)', yaw: -90, expected: ['E', 'SE', 'S', 'SW', 'W', 'NW', 'N', 'NE'] },
    { label: 'East (+270°)', yaw: 270, expected: ['E', 'SE', 'S', 'SW', 'W', 'NW', 'N', 'NE'] },
    { label: 'West (+90°)', yaw: 90, expected: ['W', 'NW', 'N', 'NE', 'E', 'SE', 'S', 'SW'] },
    { label: 'NE (-135°)', yaw: -135, expected: ['NE', 'E', 'SE', 'S', 'SW', 'W', 'NW', 'N'] },
    { label: 'NE (+225°)', yaw: 225, expected: ['NE', 'E', 'SE', 'S', 'SW', 'W', 'NW', 'N'] },
  ];

  for (const cam of cameraCases) {
    test(`maps all 8 inputs accurately when facing ${cam.label}`, () => {
      inputs.forEach((inp, idx) => {
        expect(quantizeInputToDirection8(inp.vec, cam.yaw)).toBe(cam.expected[idx]!);
      });
    });
  }

  test('square-stick unnormalized (±1, ±1) diagonals match normalized (±√½, ±√½)', () => {
    expect(quantizeInputToDirection8({ x: -1, y: 1 }, 180)).toBe('NE');
    expect(quantizeInputToDirection8({ x: -1, y: -1 }, 180)).toBe('SE');
    expect(quantizeInputToDirection8({ x: 1, y: -1 }, 180)).toBe('SW');
    expect(quantizeInputToDirection8({ x: 1, y: 1 }, 180)).toBe('NW');
  });

  test('exact 45-degree sector boundaries snap cleanly', () => {
    const forward: Vec2 = { x: 0, y: 1 };
    expect(quantizeInputToDirection8(forward, 180 + 22.4)).toBe('N');
    expect(quantizeInputToDirection8(forward, 180 + 22.6)).toBe('NE');
    expect(quantizeInputToDirection8(forward, 180 + 67.4)).toBe('NE');
    expect(quantizeInputToDirection8(forward, 180 + 67.6)).toBe('E');
    expect(quantizeInputToDirection8(forward, 180 + 337.4)).toBe('NW');
    expect(quantizeInputToDirection8(forward, 180 + 337.6)).toBe('N');
  });

  test('handles wrapped yaw angles beyond ±360°', () => {
    expect(quantizeInputToDirection8({ x: 0, y: 1 }, 540)).toBe('N');
    expect(quantizeInputToDirection8({ x: 0, y: 1 }, -540)).toBe('N');
    expect(quantizeInputToDirection8({ x: 0, y: 1 }, 720)).toBe('S');
    expect(quantizeInputToDirection8({ x: 0, y: 1 }, -450)).toBe('E');
  });

  test('enforces deadzone, zero vector, and non-finite guards', () => {
    expect(quantizeInputToDirection8({ x: 0, y: 0 }, 180)).toBeNull();
    expect(quantizeInputToDirection8({ x: 0, y: 0 }, 180, 0)).toBeNull();
    expect(quantizeInputToDirection8({ x: 0.34, y: 0 }, 180)).toBeNull();
    expect(quantizeInputToDirection8({ x: 0.35, y: 0 }, 180)).toBe('W');
    expect(quantizeInputToDirection8({ x: 0.24, y: 0.24 }, 180)).toBeNull(); // hypot ≈ 0.339
    expect(quantizeInputToDirection8({ x: 0.25, y: 0.25 }, 180)).toBe('NW'); // hypot ≈ 0.354
    expect(quantizeInputToDirection8({ x: 0.1, y: 0 }, 180, 0.05)).toBe('W');
    expect(quantizeInputToDirection8({ x: 0.01, y: 0 }, 180, -1)).toBe('W');
    expect(quantizeInputToDirection8({ x: Number.NaN, y: 1 }, 180)).toBeNull();
    expect(quantizeInputToDirection8({ x: 0, y: Number.POSITIVE_INFINITY }, 180)).toBeNull();
    expect(quantizeInputToDirection8({ x: 0, y: 1 }, Number.NaN)).toBeNull();
  });

  test('direction8ToYawDeg round-trips with forward W input for all 8 directions', () => {
    for (const dir of DIRECTION8_LIST) {
      const yaw = direction8ToYawDeg(dir);
      expect(quantizeInputToDirection8({ x: 0, y: 1 }, yaw)).toBe(dir);
    }
  });

  test('preserves exact direction across 72-yaw sweeps under extreme overflow (1.5e308) and subnormal underflow (Number.MIN_VALUE)', () => {
    for (let deg = 0; deg < 360; deg += 5) {
      // Extreme overflow diagonal (1.5e308, 1.5e308) must match unit (1, 1) across every yaw
      expect(quantizeInputToDirection8({ x: 1.5e308, y: 1.5e308 }, deg)).toBe(
        quantizeInputToDirection8({ x: 1, y: 1 }, deg),
      );

      // Subnormal vector (Number.MIN_VALUE, 0) with deadzone = 0 must match (1, 0) across every yaw
      expect(quantizeInputToDirection8({ x: Number.MIN_VALUE, y: 0 }, deg, 0)).toBe(
        quantizeInputToDirection8({ x: 1, y: 0 }, deg, 0),
      );
    }

    for (let deg = 0; deg < 360; deg += 15) {
      expect(quantizeInputToDirection8({ x: Number.MIN_VALUE, y: Number.MIN_VALUE }, deg, 0)).toBe(
        quantizeInputToDirection8({ x: 1, y: 1 }, deg, 0),
      );
    }
  });
});

describe('createPanelBasis & intersectRayPlane', () => {
  test('createPanelBasis builds right-handed orthonormal panel axes for cardinal & diagonal headings', () => {
    const north = createPanelBasis({ x: 0, y: 0, z: -1 });
    expect(north.normal).toEqual({ x: 0, y: 0, z: 1 });
    expect(north.right).toEqual({ x: 1, y: 0, z: 0 });
    expect(north.up).toEqual({ x: 0, y: 1, z: 0 });

    const east = createPanelBasis({ x: 1, y: 0, z: 0 });
    expect(east.normal).toEqual({ x: -1, y: 0, z: 0 });
    expect(east.right).toEqual({ x: 0, y: 0, z: 1 });
    expect(east.up).toEqual({ x: 0, y: 1, z: 0 });

    const diag = createPanelBasis({ x: 3, y: 99, z: -3 });
    expect(diag.normal.y).toBe(0);
    expect(Math.hypot(diag.normal.x, diag.normal.z)).toBeCloseTo(1, 9);
    expect(Math.hypot(diag.right.x, diag.right.z)).toBeCloseTo(1, 9);
    // Orthogonal check
    expect(diag.normal.x * diag.right.x + diag.normal.z * diag.right.z).toBeCloseTo(0, 9);

    // Zero-vector and full/partial non-finite XZ inputs safely fall back to North-facing panel
    expect(createPanelBasis({ x: 0, y: 1, z: 0 })).toEqual(north);
    expect(createPanelBasis({ x: Number.NaN, y: 0, z: Number.NaN })).toEqual(north);
    expect(createPanelBasis({ x: Number.NaN, y: 0, z: 1 })).toEqual(north);
    expect(createPanelBasis({ x: 1, y: 0, z: Number.NaN })).toEqual(north);
    expect(createPanelBasis({ x: Number.POSITIVE_INFINITY, y: 0, z: 1 })).toEqual(north);
    expect(createPanelBasis({ x: 1, y: 0, z: Number.NEGATIVE_INFINITY })).toEqual(north);
    // Non-finite Y is ignored when XZ is valid
    expect(createPanelBasis({ x: 0, y: Number.NaN, z: -1 })).toEqual(north);

    // Extreme finite vectors normalize cleanly without Math.hypot overflow to {0, 0, 0}
    const huge = createPanelBasis({ x: 1.5e308, y: 0, z: 1.5e308 });
    const refDiag = createPanelBasis({ x: 1, y: 0, z: 1 });
    expect(Math.hypot(huge.normal.x, huge.normal.z)).toBeCloseTo(1, 9);
    expect(Math.hypot(huge.right.x, huge.right.z)).toBeCloseTo(1, 9);
    expect(huge.normal.x * huge.right.x + huge.normal.z * huge.right.z).toBeCloseTo(0, 9);
    expect(huge.normal.x).toBeCloseTo(refDiag.normal.x, 9);
    expect(huge.normal.z).toBeCloseTo(refDiag.normal.z, 9);
    expect(huge.right.x).toBeCloseTo(refDiag.right.x, 9);
    expect(huge.right.z).toBeCloseTo(refDiag.right.z, 9);
  });

  test('hits center and exact corners of a North-facing Lobby panel', () => {
    const basis = createPanelBasis({ x: 0, y: 0, z: -1 });
    const origin: Vec3 = { x: 0.5, y: 101.62, z: 0.5 };
    const center: Vec3 = { x: 0.5, y: 101.62, z: -3.0 };
    const width = 4.0;
    const height = 2.0;

    // Straight at center
    const centerHit = intersectRayPlane(
      origin,
      { x: 0, y: 0, z: -1 },
      center,
      basis.normal,
      basis.right,
      basis.up,
      width,
      height,
    );
    expect(centerHit.hit).toBe(true);
    expect(centerHit.t).toBeCloseTo(3.5, 9);
    expect(centerHit.u).toBeCloseTo(0.5, 9);
    expect(centerHit.v).toBeCloseTo(0.5, 9);

    // Exact 4 corners (top-left = (0,0), top-right = (1,0), bottom-left = (0,1), bottom-right = (1,1))
    const corners: ReadonlyArray<{ target: Vec3; u: number; v: number }> = [
      { target: { x: center.x - 2.0, y: center.y + 1.0, z: center.z }, u: 0, v: 0 },
      { target: { x: center.x + 2.0, y: center.y + 1.0, z: center.z }, u: 1, v: 0 },
      { target: { x: center.x - 2.0, y: center.y - 1.0, z: center.z }, u: 0, v: 1 },
      { target: { x: center.x + 2.0, y: center.y - 1.0, z: center.z }, u: 1, v: 1 },
    ];

    for (const c of corners) {
      const dir: Vec3 = {
        x: c.target.x - origin.x,
        y: c.target.y - origin.y,
        z: c.target.z - origin.z,
      };
      const hit = intersectRayPlane(
        origin,
        dir,
        center,
        basis.normal,
        basis.right,
        basis.up,
        width,
        height,
      );
      expect(hit.hit).toBe(true);
      expect(hit.t).toBeCloseTo(1.0, 9); // non-unit rayDir reaches target at t=1
      expect(hit.u).toBeCloseTo(c.u, 9);
      expect(hit.v).toBeCloseTo(c.v, 9);
    }
  });

  test('hits arbitrary 45-degree rotated world-space panel with exact UV', () => {
    const forward: Vec3 = { x: SQRT_HALF, y: 0, z: -SQRT_HALF }; // facing NE
    const basis = createPanelBasis(forward);
    const origin: Vec3 = { x: 10, y: 101.62, z: 20 };
    const distance = 2.5;
    const center: Vec3 = {
      x: origin.x + forward.x * distance,
      y: origin.y,
      z: origin.z + forward.z * distance,
    };
    const width = 3.0;
    const height = 2.0;

    // Aim at (u = 0.75, v = 0.25) -> +0.25*width along right, +0.25*height along up
    const target: Vec3 = {
      x: center.x + 0.25 * width * basis.right.x,
      y: center.y + 0.25 * height * basis.up.y,
      z: center.z + 0.25 * width * basis.right.z,
    };
    const rawDir: Vec3 = {
      x: target.x - origin.x,
      y: target.y - origin.y,
      z: target.z - origin.z,
    };
    const len = Math.hypot(rawDir.x, rawDir.y, rawDir.z);
    const unitDir: Vec3 = { x: rawDir.x / len, y: rawDir.y / len, z: rawDir.z / len };

    const res = intersectRayPlane(
      origin,
      unitDir,
      center,
      basis.normal,
      basis.right,
      basis.up,
      width,
      height,
    );
    expect(res.hit).toBe(true);
    expect(res.t).toBeCloseTo(len, 9);
    expect(res.u).toBeCloseTo(0.75, 9);
    expect(res.v).toBeCloseTo(0.25, 9);
  });

  test('reports miss with out-of-bounds UV when ray intersects infinite plane outside panel', () => {
    const basis = createPanelBasis({ x: 0, y: 0, z: -1 });
    const origin: Vec3 = { x: 0, y: 0, z: 2 };
    const center: Vec3 = { x: 0, y: 0, z: 0 };
    // Aim to x = 2.0 on a width=2 panel -> uRaw = 0.5 + 2/2 = 1.5
    const res = intersectRayPlane(
      origin,
      { x: 2, y: 0, z: -2 },
      center,
      basis.normal,
      basis.right,
      basis.up,
      2,
      2,
    );
    expect(res.hit).toBe(false);
    expect(res.t).toBeCloseTo(1, 9);
    expect(res.u).toBeCloseTo(1.5, 9);
    expect(res.v).toBeCloseTo(0.5, 9);
  });

  test('rejects parallel, back-facing, behind-origin, zero-vector, and invalid-dimension inputs', () => {
    const basis = createPanelBasis({ x: 0, y: 0, z: -1 });
    const center: Vec3 = { x: 0, y: 0, z: -3 };

    // Parallel ray
    expect(
      intersectRayPlane({ x: 0, y: 0, z: 0 }, { x: 1, y: 0, z: 0 }, center, basis.normal, basis.right, basis.up, 2, 2).hit,
    ).toBe(false);

    // Back-facing ray (viewer standing behind panel looking at its back face)
    expect(
      intersectRayPlane({ x: 0, y: 0, z: -6 }, { x: 0, y: 0, z: 1 }, center, basis.normal, basis.right, basis.up, 2, 2).hit,
    ).toBe(false);

    // Panel behind origin (ray pointing away while facing front normal)
    expect(
      intersectRayPlane({ x: 0, y: 0, z: -5 }, { x: 0, y: 0, z: -1 }, center, basis.normal, basis.right, basis.up, 2, 2).hit,
    ).toBe(false);

    // Origin directly on plane (t === 0)
    expect(
      intersectRayPlane(center, { x: 0, y: 0, z: -1 }, center, basis.normal, basis.right, basis.up, 2, 2).hit,
    ).toBe(false);

    // Zero vectors & non-positive dimensions & NaN
    expect(
      intersectRayPlane({ x: 0, y: 0, z: 0 }, { x: 0, y: 0, z: 0 }, center, basis.normal, basis.right, basis.up, 2, 2).hit,
    ).toBe(false);
    expect(
      intersectRayPlane({ x: 0, y: 0, z: 0 }, { x: 0, y: 0, z: -1 }, center, { x: 0, y: 0, z: 0 }, basis.right, basis.up, 2, 2).hit,
    ).toBe(false);
    expect(
      intersectRayPlane({ x: 0, y: 0, z: 0 }, { x: 0, y: 0, z: -1 }, center, basis.normal, basis.right, basis.up, 0, 2).hit,
    ).toBe(false);
    expect(
      intersectRayPlane({ x: 0, y: 0, z: 0 }, { x: 0, y: 0, z: -1 }, center, basis.normal, basis.right, basis.up, 2, -1).hit,
    ).toBe(false);
    expect(
      intersectRayPlane({ x: Number.NaN, y: 0, z: 0 }, { x: 0, y: 0, z: -1 }, center, basis.normal, basis.right, basis.up, 2, 2).hit,
    ).toBe(false);

    // Subnormal width/height miss must return strictly finite t, u, v (never Infinity/NaN)
    const subnormalWidthMiss = intersectRayPlane(
      { x: 0, y: 0, z: 1 },
      { x: 1, y: 0, z: -1 },
      center,
      basis.normal,
      basis.right,
      basis.up,
      1e-320,
      2,
    );
    expect(subnormalWidthMiss).toEqual({ hit: false, t: 0, u: 0, v: 0 });
    expect(Number.isFinite(subnormalWidthMiss.t)).toBe(true);
    expect(Number.isFinite(subnormalWidthMiss.u)).toBe(true);
    expect(Number.isFinite(subnormalWidthMiss.v)).toBe(true);

    const subnormalHeightMiss = intersectRayPlane(
      { x: 0, y: 0, z: 1 },
      { x: 0, y: 1, z: -1 },
      center,
      basis.normal,
      basis.right,
      basis.up,
      2,
      1e-320,
    );
    expect(subnormalHeightMiss).toEqual({ hit: false, t: 0, u: 0, v: 0 });
  });
});
