import { describe, expect, test } from 'bun:test';
import { readdirSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import {
  BLOCK_IDS,
  BLOCK_SOUND_GROUPS,
  BLOCK_STATE_IDS,
  BLOCK_TAG_IDS,
  CAMERA_PRESET_IDS,
  ENTITY_IDS,
  ENTITY_PROPERTY_IDS,
  FLOATING_TEXT_ICON_IDS,
  FOG_IDS,
  HERO_CLASS_ENTITY_IDS,
  HERO_CLASS_IDS,
  MUSIC_IDS,
  PARTICLE_IDS,
  PHASE1_MUSIC_IDS,
  PHASE1_PARTICLE_IDS,
  PLAYER_ANIMATION_IDS,
  SOUND_IDS,
  SPATIAL_CONSTANTS,
  TERRAIN_FLAGS,
  TERRAIN_FLAG_TABLE,
  TERRAIN_IDS,
  UI_SOUND_IDS,
  UPSTREAM_SOUND_IDS,
  discoverTerrain,
  getTerrainFlags,
} from '../src/index.ts';

const REPO_ROOT = resolve(dirname(fileURLToPath(import.meta.url)), '../../..');

describe('Canonical ID registries', () => {
  test('BLOCK_IDS has 19 unique spd:* block identifiers plus states, tags, and sound group', () => {
    const vals = Object.values(BLOCK_IDS);
    expect(vals.length).toBe(19);
    expect(new Set(vals).size).toBe(19);
    for (const id of vals) {
      expect(id).toMatch(/^spd:[a-z0-9_]+$/);
    }
    expect(BLOCK_STATE_IDS.VIS).toBe('spd:vis');
    expect(BLOCK_TAG_IDS.SILENT).toBe('spd:silent');
    expect(BLOCK_SOUND_GROUPS.SILENT).toBe('spd_silent');
  });

  test('ENTITY_IDS has 33 unique spd:* identifiers and maps all 6 hero classes', () => {
    const vals = Object.values(ENTITY_IDS);
    expect(vals.length).toBe(33);
    expect(new Set(vals).size).toBe(33);
    for (const id of vals) {
      expect(id).toMatch(/^spd:[a-z0-9_]+$/);
    }
    for (const cls of HERO_CLASS_IDS) {
      expect(HERO_CLASS_ENTITY_IDS[cls]).toBe(`spd:hero_${cls}`);
    }
    expect(Object.values(ENTITY_PROPERTY_IDS).length).toBe(11);
    expect(new Set(Object.values(ENTITY_PROPERTY_IDS)).size).toBe(11);
  });

  test('SOUND_IDS (70) matches all 67 real upstream .mp3 SFX + 3 UI SFX 1-to-1', () => {
    const upstreamVals: readonly string[] = Object.values(UPSTREAM_SOUND_IDS);
    const uiVals = Object.values(UI_SOUND_IDS);
    const allVals = Object.values(SOUND_IDS);

    expect(upstreamVals.length).toBe(67);
    expect(uiVals.length).toBe(3);
    expect(allVals.length).toBe(70);
    expect(new Set(allVals).size).toBe(70);

    expect(SOUND_IDS.UI_OPEN).toBe('spd.ui.open');
    expect(SOUND_IDS.UI_CLOSE).toBe('spd.ui.close');
    expect(SOUND_IDS.UI_HOVER).toBe('spd.ui.hover');
    expect(SOUND_IDS.DOOR_OPEN).toBe('spd.door_open');

    // Cross-check directly against cached upstream SPD v4.0.3 sounds/*.mp3
    const soundsDir = resolve(REPO_ROOT, '.cache/spd-upstream/core/src/main/assets/sounds');
    const diskStems = readdirSync(soundsDir)
      .filter((f) => f.endsWith('.mp3'))
      .map((f) => `spd.${f.slice(0, -4)}`)
      .sort();
    expect([...upstreamVals].sort()).toEqual(diskStems);
  });

  test('MUSIC_IDS (31) matches all 31 real upstream .ogg tracks 1-to-1 with 8 Phase 1 tracks', () => {
    const allMusic: readonly string[] = Object.values(MUSIC_IDS);
    const phase1Music = Object.values(PHASE1_MUSIC_IDS);
    expect(allMusic.length).toBe(31);
    expect(new Set(allMusic).size).toBe(31);
    expect(phase1Music.length).toBe(8);

    const musicDir = resolve(REPO_ROOT, '.cache/spd-upstream/core/src/main/assets/music');
    const diskTracks = readdirSync(musicDir)
      .filter((f) => f.endsWith('.ogg'))
      .map((f) => `spd.music.${f.slice(0, -4)}`)
      .sort();
    expect([...allMusic].sort()).toEqual(diskTracks);
  });

  test('FOG_IDS, PARTICLE_IDS, CAMERA_PRESET_IDS & PLAYER_ANIMATION_IDS adhere to Bedrock 1.26.60 rules', () => {
    expect(Object.values(FOG_IDS).length).toBe(5);
    for (const id of Object.values(FOG_IDS)) {
      expect(id).toMatch(/^spd:fog_[a-z0-9_]+$/);
    }

    expect(Object.values(PHASE1_PARTICLE_IDS)).toEqual(['spd:damage_digit', 'spd:damage_icon']);
    expect(new Set(Object.values(PARTICLE_IDS)).size).toBe(Object.values(PARTICLE_IDS).length);

    // Custom camera preset MUST be namespace-qualified and NOT in minecraft: namespace
    expect(CAMERA_PRESET_IDS.CINEMATIC).toBe('spd:cinematic');
    expect(CAMERA_PRESET_IDS.CINEMATIC.startsWith('minecraft:')).toBe(false);
    expect(CAMERA_PRESET_IDS.CINEMATIC).toContain(':');

    expect(PLAYER_ANIMATION_IDS.STAIR_WALK).toMatch(/^animation\.spd\./);
    expect(PLAYER_ANIMATION_IDS.STAIR_CLIMB).toMatch(/^animation\.spd\./);
    expect(PLAYER_ANIMATION_IDS.CHASM_FALL).toMatch(/^animation\.spd\./);
  });

  test('TERRAIN_IDS (0..39), TERRAIN_FLAGS & discoverTerrain match upstream Terrain.java 1:1', () => {
    const ids = Object.values(TERRAIN_IDS).sort((a, b) => a - b);
    expect(ids.length).toBe(40);
    expect(ids[0]).toBe(0);
    expect(ids[39]).toBe(39);
    expect(new Set(ids).size).toBe(40);
    expect(TERRAIN_FLAG_TABLE.length).toBe(40);

    // Spot-check critical upstream Terrain.java invariants
    expect(getTerrainFlags(TERRAIN_IDS.CHASM)).toBe(TERRAIN_FLAGS.AVOID | TERRAIN_FLAGS.PIT);
    expect(getTerrainFlags(TERRAIN_IDS.WALL)).toBe(
      TERRAIN_FLAGS.LOS_BLOCKING | TERRAIN_FLAGS.SOLID,
    );
    expect(getTerrainFlags(TERRAIN_IDS.DOOR)).toBe(
      TERRAIN_FLAGS.PASSABLE |
        TERRAIN_FLAGS.LOS_BLOCKING |
        TERRAIN_FLAGS.FLAMABLE |
        TERRAIN_FLAGS.SOLID,
    );
    expect(getTerrainFlags(TERRAIN_IDS.OPEN_DOOR)).toBe(
      TERRAIN_FLAGS.PASSABLE | TERRAIN_FLAGS.FLAMABLE,
    );
    // CRYSTAL_DOOR is SOLID but NOT LOS_BLOCKING (transparent!)
    expect(getTerrainFlags(TERRAIN_IDS.CRYSTAL_DOOR)).toBe(TERRAIN_FLAGS.SOLID);
    expect((getTerrainFlags(TERRAIN_IDS.CRYSTAL_DOOR) & TERRAIN_FLAGS.LOS_BLOCKING) === 0).toBe(
      true,
    );
    expect(getTerrainFlags(TERRAIN_IDS.SECRET_DOOR)).toBe(
      TERRAIN_FLAGS.LOS_BLOCKING | TERRAIN_FLAGS.SOLID | TERRAIN_FLAGS.SECRET,
    );
    expect(getTerrainFlags(TERRAIN_IDS.SECRET_TRAP)).toBe(
      TERRAIN_FLAGS.PASSABLE | TERRAIN_FLAGS.SECRET,
    );
    expect(getTerrainFlags(TERRAIN_IDS.WATER)).toBe(TERRAIN_FLAGS.PASSABLE | TERRAIN_FLAGS.LIQUID);
    expect(getTerrainFlags(TERRAIN_IDS.HIGH_GRASS)).toBe(
      TERRAIN_FLAGS.PASSABLE | TERRAIN_FLAGS.LOS_BLOCKING | TERRAIN_FLAGS.FLAMABLE,
    );
    expect(getTerrainFlags(TERRAIN_IDS.FURROWED_GRASS)).toBe(
      getTerrainFlags(TERRAIN_IDS.HIGH_GRASS),
    );

    // Out-of-bounds / invalid IDs never throw and return 0
    expect(getTerrainFlags(-1)).toBe(0);
    expect(getTerrainFlags(40)).toBe(0);
    expect(getTerrainFlags(999)).toBe(0);
    expect(getTerrainFlags(1.5)).toBe(0);
    expect(getTerrainFlags(Number.NaN)).toBe(0);

    // discoverTerrain
    expect(discoverTerrain(TERRAIN_IDS.SECRET_DOOR)).toBe(TERRAIN_IDS.DOOR);
    expect(discoverTerrain(TERRAIN_IDS.SECRET_TRAP)).toBe(TERRAIN_IDS.TRAP);
    expect(discoverTerrain(TERRAIN_IDS.WALL)).toBe(TERRAIN_IDS.WALL);
  });

  test('FLOATING_TEXT_ICON_IDS and SPATIAL_CONSTANTS preserve exact upstream and Bedrock values', () => {
    expect(FLOATING_TEXT_ICON_IDS.NO_ICON).toBe(-1);
    expect(FLOATING_TEXT_ICON_IDS.PHYS_DMG).toBe(0);
    expect(FLOATING_TEXT_ICON_IDS.MAGIC_DMG).toBe(2);
    expect(FLOATING_TEXT_ICON_IDS.HEALING).toBe(18);
    expect(FLOATING_TEXT_ICON_IDS.GOLD).toBe(23);
    expect(FLOATING_TEXT_ICON_IDS.HIT_SUPR).toBe(45);
    expect(FLOATING_TEXT_ICON_IDS.MISS_RUN).toBe(82);

    expect(SPATIAL_CONSTANTS.TILE_SIZE_XZ).toBe(2);
    expect(SPATIAL_CONSTANTS.ROOM_HEIGHT_Y).toBe(4);
    expect(SPATIAL_CONSTANTS.FLOOR_WALK_Y).toBe(100);
    expect(SPATIAL_CONSTANTS.CEILING_Y).toBe(104);
    expect(SPATIAL_CONSTANTS.MAX_TICKING_AREA_CHUNKS).toBeLessThanOrEqual(100);
    expect(SPATIAL_CONSTANTS.LOBBY_PLAYER_YAW_DEG).toBe(180);
    expect(SPATIAL_CONSTANTS.LOBBY_TITLE_PANEL_Z).toBe(-3.0);
    expect(SPATIAL_CONSTANTS.DEFAULT_DEADZONE).toBe(0.35);
    expect(SPATIAL_CONSTANTS.CHASM_GUARD_SECONDS).toBe(0.2);
  });
});
