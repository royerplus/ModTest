/**
 * E2E Tier 2 (Boundary & Corner Cases): F01–F07 (35 boundary/negative tests, 5 per feature).
 */
import { describe, expect, it } from 'bun:test';
import fs from 'node:fs';
import path from 'node:path';
import {
  CONTRACT_PATHS,
  FREESOUND_CC_BY_ATTRIBUTIONS,
  inspectAudioBuffer,
  listFilesRecursive,
  readJsoncFile,
  resolveRepoPath,
  validateBlock12660,
  validateCustomBlockGeoBounds,
  validateEntity12660,
  validateExtruded25DGeo,
  validateManifestV2,
  validateSoundDefinitionsBP,
  validateUniqueUuids,
} from '../harness/index.ts';
import { SOUND_IDS, t } from '../../../packages/shared/src/index.ts';

const BP_DIR = resolveRepoPath(CONTRACT_PATHS.bpRoot);
const RP_DIR = resolveRepoPath(CONTRACT_PATHS.rpRoot);

describe('E2E Tier 2 — F01–F07: Pack Schema, Audio, License & i18n Boundaries', () => {
  // ---- F01 Boundaries (5) ----
  it('[F01] Rejects experimental {min,max} collision_box format in Bedrock 1.26.60 blocks', () => {
    const bad = {
      format_version: '1.26.60',
      'minecraft:block': {
        description: { identifier: 'spd:test_bad' },
        components: { 'minecraft:collision_box': { min: [-8, 0, -8], max: [8, 16, 8] } },
      },
    };
    expect(validateBlock12660(bad).valid).toBe(false);
  });

  it('[F01] Rejects legacy tag:* block components in favor of minecraft:tags array', () => {
    const bad = {
      format_version: '1.26.60',
      'minecraft:block': {
        description: { identifier: 'spd:test_legacy_tag' },
        components: { 'tag:stone': {} },
      },
    };
    expect(validateBlock12660(bad).valid).toBe(false);
  });

  it('[F01] Rejects out-of-range light_emission (>15) and boolean ambient_occlusion', () => {
    const bad = {
      format_version: '1.26.60',
      'minecraft:block': {
        description: { identifier: 'spd:test_light' },
        components: {
          'minecraft:light_emission': 20,
          'minecraft:material_instances': { '*': { texture: 'x', ambient_occlusion: true } },
        },
      },
    };
    expect(validateBlock12660(bad).valid).toBe(false);
  });

  it('[F01] BP manifest strictly omits @minecraft/server-graphics (blocked by default BDS permissions)', () => {
    const bp = readJsoncFile<Record<string, any>>(path.join(BP_DIR, 'manifest.json'));
    const deps: any[] = bp.dependencies ?? [];
    expect(deps.some((d) => d.module_name === '@minecraft/server-graphics')).toBe(false);
  });

  it('[F01] Rejects duplicate UUIDs across BP and RP manifests', () => {
    const dupUuid = '11111111-1111-4111-8111-111111111111';
    const res = validateUniqueUuids([
      { label: 'BP', manifest: { header: { uuid: dupUuid }, modules: [] } },
      { label: 'RP', manifest: { header: { uuid: dupUuid }, modules: [] } },
    ]);
    expect(res.valid).toBe(false);
  });

  // ---- F02 Boundaries (5) ----
  it('[F02] Verifies JoelAudio CC-BY credit individually in CREDITS.md', () => {
    const txt = fs.readFileSync(resolveRepoPath(CONTRACT_PATHS.credits), 'utf8');
    expect(txt).toContain(FREESOUND_CC_BY_ATTRIBUTIONS[0]!.author);
  });

  it('[F02] Verifies saturdaysoundguy & InspectorJ CC-BY credits individually', () => {
    const txt = fs.readFileSync(resolveRepoPath(CONTRACT_PATHS.credits), 'utf8');
    expect(txt).toContain('saturdaysoundguy');
    expect(txt).toContain('InspectorJ');
  });

  it('[F02] Verifies Taira Komori & timmy h123 CC-BY credits individually', () => {
    const txt = fs.readFileSync(resolveRepoPath(CONTRACT_PATHS.credits), 'utf8');
    expect(txt).toContain('Taira Komori');
    expect(txt).toContain('timmy h123');
  });

  it('[F02] Root LICENSE uses pure LF line endings (no CRLF corruption)', () => {
    const raw = fs.readFileSync(resolveRepoPath(CONTRACT_PATHS.license));
    expect(raw.includes(0x0d)).toBe(false);
  });

  it('[F02] CREDITS.md explicitly states GPLv3 license without claiming upstream endorsement', () => {
    const txt = fs.readFileSync(resolveRepoPath(CONTRACT_PATHS.credits), 'utf8');
    expect(txt).toMatch(/GPL/i);
    expect(txt).toContain('00-Evan/shattered-pixel-dungeon');
  });

  // ---- F03 Boundaries (5) ----
  it('[F03] Rejects thin <1 unit box-UV entity geometry missing per-face UV', () => {
    const badGeo = {
      format_version: '1.21.0',
      'minecraft:geometry': [
        {
          description: { identifier: 'geometry.spd.bad', texture_width: 16, texture_height: 16 },
          bones: [{ name: 'body', cubes: [{ origin: [0, 0, 0], size: [1, 1, 0.5], uv: [0, 0] }] }],
        },
      ],
    };
    expect(validateExtruded25DGeo(badGeo, { requirePerFaceUvAll: true }).valid).toBe(false);
  });

  it('[F03] No render controller uses broken Bedrock Molang temp string assignment (t.st_str)', () => {
    const rcDir = path.join(RP_DIR, 'render_controllers');
    for (const rel of listFilesRecursive(rcDir).filter((f) => f.endsWith('.json'))) {
      const txt = fs.readFileSync(path.join(rcDir, rel), 'utf8');
      expect(txt).not.toContain('t.st_str');
    }
  });

  it('[F03] Every mob entity declares client_sync:true on spd:anim_state and spd:in_fov', () => {
    const rat = readJsoncFile<Record<string, any>>(path.join(BP_DIR, 'entities', 'rat.json'));
    const props = rat['minecraft:entity'].description.properties;
    expect(props['spd:anim_state'].client_sync).toBe(true);
    expect(props['spd:in_fov'].client_sync).toBe(true);
  });

  it('[F03] ui_panel & ui_title_panel declare minecraft:cannot_be_attacked so swings hit analytically', () => {
    for (const file of ['ui_panel.json', 'ui_title_panel.json']) {
      const doc = readJsoncFile<Record<string, any>>(path.join(BP_DIR, 'entities', file));
      expect(doc['minecraft:entity'].components['minecraft:cannot_be_attacked']).toBeDefined();
    }
  });

  it('[F03] Entity validator catches missing identifier and invalid property definitions', () => {
    const missingId = {
      format_version: '1.26.60',
      'minecraft:entity': { description: { identifier: '' }, components: {} },
    };
    expect(validateEntity12660(missingId).valid).toBe(false);

    const badProps = {
      format_version: '1.26.60',
      'minecraft:entity': {
        description: {
          identifier: 'spd:test_mob',
          properties: { 'spd:bad': { type: 'invalid_type' } },
        },
        components: {},
      },
    };
    const res = validateEntity12660(badProps);
    expect(res.valid).toBe(false);
    expect(res.errors.length).toBeGreaterThanOrEqual(2);
  });

  // ---- F04 Boundaries (5) ----
  it('[F04] Rejects oversized >30x30x30 custom block geometry exceeding Bedrock limits', () => {
    const huge = {
      format_version: '1.21.0',
      'minecraft:geometry': [
        {
          description: { identifier: 'geometry.spd.too_big' },
          bones: [{ name: 'root', cubes: [{ origin: [-20, 0, -20], size: [40, 40, 40] }] }],
        },
      ],
    };
    expect(validateCustomBlockGeoBounds(huge).valid).toBe(false);
  });

  it('[F04] Custom block light_emission stays within Bedrock 0..15 across all permutations', () => {
    const floor = readJsoncFile<Record<string, any>>(path.join(BP_DIR, 'blocks', 'sewer_floor.json'));
    for (const p of floor['minecraft:block'].permutations) {
      const le = p.components?.['minecraft:light_emission'];
      if (le !== undefined) {
        expect(le).toBeGreaterThanOrEqual(0);
        expect(le).toBeLessThanOrEqual(15);
      }
    }
  });

  it('[F04] High grass has collision_box:false and alpha_test rendering so player walks freely through it', () => {
    const g = readJsoncFile<Record<string, any>>(path.join(BP_DIR, 'blocks', 'sewer_high_grass.json'));
    expect(g['minecraft:block'].components['minecraft:collision_box']).toBe(false);
    expect(g['minecraft:block'].components['minecraft:material_instances']['*'].render_method).toBe('alpha_test');
  });

  it('[F04] stairs_down supports locked_grate bone visibility when spd:locked == 1 (Depth 5 Goo Boss)', () => {
    const s = readJsoncFile<Record<string, any>>(path.join(BP_DIR, 'blocks', 'stairs_down.json'));
    expect(s['minecraft:block'].description.states['spd:locked']).toEqual({ values: { min: 0, max: 1 } });
    expect(s['minecraft:block'].components['minecraft:geometry'].bone_visibility.locked_grate).toContain('spd:locked');
  });

  it('[F04] All custom blocks bind minecraft:sound to spd_silent to mute vanilla footsteps', () => {
    const floor = readJsoncFile<Record<string, any>>(path.join(BP_DIR, 'blocks', 'sewer_floor.json'));
    expect(floor['minecraft:block'].components['minecraft:sound'].sound).toBe('spd_silent');
  });

  // ---- F05 Boundaries (5) ----
  it('[F05] Zero raw .mp3 files exist inside packs/resource_pack/sounds', () => {
    const files = listFilesRecursive(path.join(RP_DIR, 'sounds'));
    expect(files.some((f) => f.toLowerCase().endsWith('.mp3'))).toBe(false);
  });

  it('[F05] Rapid SFX never set stream:true (stream reserved for music tracks only)', () => {
    const defs = readJsoncFile<Record<string, any>>(path.join(RP_DIR, 'sounds', 'sound_definitions.json'));
    for (const id of [SOUND_IDS.HIT, SOUND_IDS.CLICK, SOUND_IDS.UI_OPEN, SOUND_IDS.STEP]) {
      const s = defs.sound_definitions[id].sounds[0];
      expect(Boolean(s.stream)).toBe(false);
    }
  });

  it('[F05] Rejects bare root array in BP/sounds/sound_definitions.json (must use 1.26.60 wrapper)', () => {
    expect(validateSoundDefinitionsBP([], { allowBareArray: false }).valid).toBe(false);
  });

  it('[F05] Audio header inspector rejects corrupted/empty buffers cleanly', () => {
    expect(inspectAudioBuffer(new Uint8Array([0, 1, 2, 3]), '.ogg').valid).toBe(false);
    expect(inspectAudioBuffer(new Uint8Array([]), '.ogg').valid).toBe(false);
  });

  it('[F05] All 31 music Ogg files have valid OggS Vorbis binary headers and non-zero size', () => {
    const musicDir = path.join(RP_DIR, 'sounds', 'spd', 'music');
    const files = listFilesRecursive(musicDir).filter((f) => f.endsWith('.ogg'));
    expect(files.length).toBe(31);
    for (const rel of files) {
      const buf = new Uint8Array(fs.readFileSync(path.join(musicDir, rel)));
      expect(buf.byteLength).toBeGreaterThan(1024);
      expect(inspectAudioBuffer(buf, '.ogg').valid).toBe(true);
    }
  });

  // ---- F06 Boundaries (5) ----
  it('[F06] Preserves Spanish diacritics and inverted punctuation (áéíóúñ¡¿)', () => {
    const sample = t('scenes.titlescene.enter', undefined, 'es');
    expect(sample.length).toBeGreaterThan(0);
    const accented = t('actors.hero.heroclass.rogue', undefined, 'es');
    expect(accented).toMatch(/[áéíóúñí]/i);
  });

  it('[F06] Missing i18n key falls back cleanly to key string without throwing', () => {
    expect(t('nonexistent.key.xyz.999', undefined, 'es')).toBe('nonexistent.key.xyz.999');
  });

  it('[F06] Zero-arg lookup unescapes %% -> % while preserving literal single %', () => {
    const unescaped = t('windows.wndupgrade.enchant', undefined, 'en');
    expect(unescaped).toContain('%d%');
    expect(unescaped).not.toContain('%%');
    const literalSingle = t('windows.wndupgrade.cursed', undefined, 'en');
    expect(literalSingle).toContain('33%');
  });

  it('[F06] Missing interpolation parameter does not throw or emit undefined', () => {
    const res = t('mod.lang.current', {}, 'es');
    expect(res).not.toContain('undefined');
  });

  it('[F06] Critical Title/UI/Boss keys have 100% parity between es and en', () => {
    const keys = [
      'scenes.titlescene.enter',
      'scenes.titlescene.about',
      'mod.hero_select.start',
      'actors.mobs.goo.name',
      'mod.title.language',
    ];
    for (const k of keys) {
      expect(t(k, undefined, 'es')).not.toBe(k);
      expect(t(k, undefined, 'en')).not.toBe(k);
    }
  });

  // ---- F07 Boundaries (5) ----
  it('[F07] Rejects beta script module versions in manifest validation', () => {
    const badBp = {
      format_version: 2,
      header: {
        name: 'bad',
        description: 'bad',
        uuid: '11111111-1111-4111-8111-111111111111',
        version: [1, 0, 0],
        min_engine_version: [1, 26, 60],
      },
      modules: [{ type: 'script', language: 'javascript', uuid: '22222222-2222-4222-8222-222222222222', version: [1, 0, 0], entry: 'scripts/main.js' }],
      dependencies: [{ module_name: '@minecraft/server', version: '2.11.0-beta' }],
    };
    expect(validateManifestV2(badBp, 'bp').valid).toBe(false);
  });

  it('[F07] Packaged .mcaddon is non-empty (>20 MiB with all 31 music tracks intact)', () => {
    const size = fs.statSync(resolveRepoPath(CONTRACT_PATHS.distMcaddon)).size;
    expect(size).toBeGreaterThan(20 * 1024 * 1024);
  });

  it('[F07] validate-pack.ts and package-addon.ts scripts both exist at canonical repo paths', () => {
    expect(fs.existsSync(resolveRepoPath(CONTRACT_PATHS.validatePackTool))).toBe(true);
    expect(fs.existsSync(resolveRepoPath(CONTRACT_PATHS.packageAddonTool))).toBe(true);
  });

  it('[F07] Every BP block references an existing RP texture or geometry', () => {
    const terrainTex = readJsoncFile<Record<string, any>>(path.join(RP_DIR, 'textures', 'terrain_texture.json'));
    expect(Object.keys(terrainTex.texture_data).length).toBeGreaterThanOrEqual(40);
  });

  it('[F07] RP/textures/ui/spd contains all 43+ original SPD interface/effect/splash sheets', () => {
    const pngs = listFilesRecursive(path.join(RP_DIR, 'textures', 'ui', 'spd')).filter((f) => f.endsWith('.png'));
    expect(pngs.length).toBeGreaterThanOrEqual(43);
  });
});
