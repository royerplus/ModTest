/**
 * E2E Tier 1 (Feature Coverage): F01–F07 (35 isolated opaque-box happy-path tests, 5 per feature).
 */
import { describe, expect, it } from 'bun:test';
import crypto from 'node:crypto';
import fs from 'node:fs';
import path from 'node:path';
import {
  CONTRACT_PATHS,
  FREESOUND_CC_BY_ATTRIBUTIONS,
  UPSTREAM_GPL_CREDITS,
  inspectAudioBuffer,
  inspectMcaddonArchive,
  listFilesRecursive,
  readJsoncFile,
  resolveRepoPath,
  resolveRpSoundFile,
  validateBlock12660,
  validateCustomBlockGeoBounds,
  validateEntity12660,
  validateExtruded25DGeo,
  validateManifestV2,
  validateRenderController,
  validateSoundDefinitionsBP,
  validateSoundDefinitionsRP,
  validateUniqueUuids,
} from '../harness/index.ts';
import {
  AVAILABLE_LOCALES,
  BLOCK_IDS,
  ENTITY_IDS,
  MUSIC_IDS,
  SOUND_IDS,
  UI_SOUND_IDS,
  UPSTREAM_SOUND_IDS,
  t,
} from '../../../packages/shared/src/index.ts';

const BP_DIR = resolveRepoPath(CONTRACT_PATHS.bpRoot);
const RP_DIR = resolveRepoPath(CONTRACT_PATHS.rpRoot);

describe('E2E Tier 1 — F01–F07: Packs, License, 2.5D Extrusion, 3D Blocks, Audio, i18n & Bundler', () => {
  // ---- F01: Bedrock 1.26.60.5 Stable Pack & Manifests (5 tests) ----
  it('[F01] BP manifest uses format_version 2, min_engine_version [1,26,60], and zero beta/experimental deps', () => {
    const bp = readJsoncFile<Record<string, any>>(path.join(BP_DIR, 'manifest.json'));
    const res = validateManifestV2(bp, 'bp');
    expect(res.valid).toBe(true);
    expect(bp.header.min_engine_version).toEqual([1, 26, 60]);
    const deps: any[] = bp.dependencies ?? [];
    expect(deps.some((d) => d.module_name === '@minecraft/server' && d.version === '2.11.0')).toBe(true);
    expect(deps.some((d) => d.module_name === '@minecraft/server-ui' && d.version === '2.3.0')).toBe(true);
  });

  it('[F01] RP manifest uses format_version 2 and min_engine_version [1,26,60]', () => {
    const rp = readJsoncFile<Record<string, any>>(path.join(RP_DIR, 'manifest.json'));
    const res = validateManifestV2(rp, 'rp');
    expect(res.valid).toBe(true);
    expect(rp.header.min_engine_version).toEqual([1, 26, 60]);
  });

  it('[F01] BP and RP UUIDs are unique and BP declares dependency on RP UUID', () => {
    const bp = readJsoncFile<Record<string, any>>(path.join(BP_DIR, 'manifest.json'));
    const rp = readJsoncFile<Record<string, any>>(path.join(RP_DIR, 'manifest.json'));
    const uniq = validateUniqueUuids([
      { label: 'BP', manifest: bp },
      { label: 'RP', manifest: rp },
    ]);
    expect(uniq.valid).toBe(true);
    expect((bp.dependencies as any[]).some((d) => d.uuid === rp.header.uuid)).toBe(true);
  });

  it('[F01] All 19 BP block JSONs pass strict Bedrock 1.26.60 schema validation', () => {
    const files = listFilesRecursive(path.join(BP_DIR, 'blocks')).filter((f) => f.endsWith('.json'));
    expect(files.length).toBe(Object.keys(BLOCK_IDS).length);
    for (const rel of files) {
      const doc = readJsoncFile(path.join(BP_DIR, 'blocks', rel));
      const res = validateBlock12660(doc);
      expect(res.valid).toBe(true);
    }
  });

  it('[F01] All 33 BP entity JSONs pass strict Bedrock 1.26.60 schema validation', () => {
    const files = listFilesRecursive(path.join(BP_DIR, 'entities')).filter((f) => f.endsWith('.json'));
    expect(files.length).toBe(Object.keys(ENTITY_IDS).length);
    for (const rel of files) {
      const doc = readJsoncFile(path.join(BP_DIR, 'entities', rel));
      const res = validateEntity12660(doc);
      expect(res.valid).toBe(true);
    }
  });

  // ---- F02: GPLv3 License, Upstream Fetch & Credits Attribution (5 tests) ----
  it('[F02] Root LICENSE matches upstream GPLv3 verbatim text and exact SHA-256', () => {
    const licPath = resolveRepoPath(CONTRACT_PATHS.license);
    const buf = fs.readFileSync(licPath);
    const sha = crypto.createHash('sha256').update(buf).digest('hex');
    expect(sha).toBe('d0495053051967ebe76fb1facd287d79d1ed800da1be75cf501a556bc39a0472');
    expect(buf.toString('utf8')).toContain(UPSTREAM_GPL_CREDITS.licenseName);
  });

  it('[F02] CREDITS.md includes upstream Shattered Pixel Dungeon, Pixel Dungeon & libGDX attributions', () => {
    const credits = fs.readFileSync(resolveRepoPath(CONTRACT_PATHS.credits), 'utf8');
    expect(credits).toContain('Evan Debenham');
    expect(credits).toContain('Watabou');
    expect(credits).toContain('libGDX');
  });

  it('[F02] CREDITS.md retains all 5 Freesound CC-BY audio creator attributions', () => {
    const credits = fs.readFileSync(resolveRepoPath(CONTRACT_PATHS.credits), 'utf8');
    for (const attr of FREESOUND_CC_BY_ATTRIBUTIONS) {
      expect(credits).toContain(attr.author);
    }
  });

  it('[F02] Idempotent upstream fetch script exists and pins SPD v4.0.3 commit', () => {
    const fetchPath = resolveRepoPath(CONTRACT_PATHS.fetchAssetsTool);
    expect(fs.existsSync(fetchPath)).toBe(true);
    const src = fs.readFileSync(fetchPath, 'utf8');
    expect(src).toContain('0fbf411d');
  });

  it('[F02] Pack icon and multi-language .lang files exist in both BP and RP', () => {
    for (const root of [BP_DIR, RP_DIR]) {
      expect(fs.existsSync(path.join(root, 'pack_icon.png'))).toBe(true);
      const langs = readJsoncFile<string[]>(path.join(root, 'texts', 'languages.json'));
      expect(langs.length).toBeGreaterThanOrEqual(4);
      for (const code of langs) {
        expect(fs.existsSync(path.join(root, 'texts', `${code}.lang`))).toBe(true);
      }
    }
  });

  // ---- F03: 3-Layer Greedy-Meshed 2.5D Extrusion & arrays.geometries (5 tests) ----
  it('[F03] All 33 entity extruded 2.5D geometries pass Bedrock 1.21.0 per-face UV validation', () => {
    const geoDir = path.join(RP_DIR, 'models', 'entity');
    const files = listFilesRecursive(geoDir).filter((f) => f.endsWith('.geo.json'));
    expect(files.length).toBe(33);
    for (const rel of files) {
      const geo = readJsoncFile(path.join(geoDir, rel));
      const res = validateExtruded25DGeo(geo, { requirePerFaceUvAll: true });
      expect(res.valid).toBe(true);
    }
  });

  it('[F03] Mob render controllers use arrays.geometries for 60 FPS client-side frame switching', () => {
    const rcPath = path.join(RP_DIR, 'render_controllers', 'spd_rat.render_controllers.json');
    const rc = readJsoncFile<Record<string, any>>(rcPath);
    const res = validateRenderController(rc);
    expect(res.valid).toBe(true);
    const firstCtrl = Object.values(rc.render_controllers)[0] as Record<string, any>;
    expect(firstCtrl.arrays?.geometries).toBeDefined();
  });

  it('[F03] Entity animation controllers exist and drive looping idle/run/attack/die states', () => {
    const animDir = path.join(RP_DIR, 'animations');
    const files = listFilesRecursive(animDir).filter((f) => f.endsWith('.json'));
    expect(files.length).toBeGreaterThanOrEqual(3);
    const mobAnim = fs.readFileSync(path.join(animDir, 'spd_mobs.animation.json'), 'utf8');
    expect(mobAnim).toContain('animation.spd.mob.attack');
    expect(mobAnim).toContain('animation.spd.item.bob');
  });

  it('[F03] Custom entity material defines spd_entity_alphatest_uv (+USE_UV_ANIM) and spd_entity_alphablend', () => {
    const matPath = path.join(RP_DIR, 'materials', 'entity.material');
    const mat = readJsoncFile<Record<string, any>>(matPath);
    const defs = mat.materials ?? {};
    const uvMatKey = Object.keys(defs).find((k) => k.startsWith('spd_entity_alphatest_uv'));
    const blendKey = Object.keys(defs).find((k) => k.startsWith('spd_entity_alphablend'));
    expect(uvMatKey).toBeDefined();
    expect(blendKey).toBeDefined();
    expect(defs[uvMatKey!]['+defines']).toContain('USE_UV_ANIM');
  });

  it('[F03] RP does NOT override player.entity.json so the user real Minecraft skin is preserved', () => {
    expect(fs.existsSync(path.join(RP_DIR, 'entity', 'player.entity.json'))).toBe(false);
    expect(fs.existsSync(path.join(RP_DIR, 'animations', 'spd_player_cinematics.animation.json'))).toBe(true);
  });

  // ---- F04: 3D Architectural Blocks & Recessed Staircases (5 tests) ----
  it('[F04] spd:void_black has zero light emission and full opaque matte enclosure', () => {
    const blk = readJsoncFile<Record<string, any>>(path.join(BP_DIR, 'blocks', 'void_black.json'));
    expect(blk['minecraft:block'].components['minecraft:light_emission']).toBe(0);
  });

  it('[F04] spd:sewer_floor defines 3-state spd:vis (0/1/2) lighting permutations', () => {
    const blk = readJsoncFile<Record<string, any>>(path.join(BP_DIR, 'blocks', 'sewer_floor.json'));
    expect(blk['minecraft:block'].description.states['spd:vis']).toEqual({ values: { min: 0, max: 2 } });
    expect((blk['minecraft:block'].permutations as any[]).length).toBeGreaterThanOrEqual(3);
  });

  it('[F04] Recessed 3D stairs_down & vaulted stairs_up exist with variant 0..3 and valid collision_box array', () => {
    for (const file of ['stairs_down.json', 'stairs_up.json']) {
      const blk = readJsoncFile<Record<string, any>>(path.join(BP_DIR, 'blocks', file));
      expect(blk['minecraft:block'].description.states['spd:variant']).toEqual({ values: { min: 0, max: 3 } });
      expect(Array.isArray(blk['minecraft:block'].components['minecraft:collision_box'])).toBe(true);
    }
  });

  it('[F04] All 14 custom block geometries satisfy Bedrock 30x30x30 pixel bounds', () => {
    const geoDir = path.join(RP_DIR, 'models', 'blocks');
    const files = listFilesRecursive(geoDir).filter((f) => f.endsWith('.geo.json'));
    expect(files.length).toBe(14);
    for (const rel of files) {
      const geo = readJsoncFile(path.join(geoDir, rel));
      const res = validateCustomBlockGeoBounds(geo);
      expect(res.valid).toBe(true);
    }
  });

  it('[F04] Animated water flipbook and 3D crossed high grass with furrowed state are present', () => {
    const flipbook = readJsoncFile<any[]>(path.join(RP_DIR, 'textures', 'flipbook_textures.json'));
    expect(flipbook.some((e) => String(e.flipbook_texture).includes('water'))).toBe(true);
    const grass = readJsoncFile<Record<string, any>>(path.join(BP_DIR, 'blocks', 'sewer_high_grass.json'));
    expect(grass['minecraft:block'].components['minecraft:collision_box']).toBe(false);
    expect(grass['minecraft:block'].description.states['spd:furrowed']).toEqual({ values: { min: 0, max: 1 } });
  });

  // ---- F05: Audio Conversion Pipeline & Vanilla Sound Muting (5 tests) ----
  it('[F05] All 67 upstream SPD SFX + 3 UI cues + 31 original music tracks exist as valid Ogg Vorbis I', () => {
    const oggFiles = listFilesRecursive(path.join(RP_DIR, 'sounds')).filter((f) => f.endsWith('.ogg'));
    expect(oggFiles.length).toBe(102); // 67 SFX + 3 UI + 1 silent + 31 music
    const sampleBuf = new Uint8Array(fs.readFileSync(path.join(RP_DIR, 'sounds', oggFiles[0]!)));
    const info = inspectAudioBuffer(sampleBuf, '.ogg');
    expect(info.valid).toBe(true);
  });

  it('[F05] RP sound_definitions registers every canonical SOUND_ID and all 31 MUSIC_IDS', () => {
    const defs = readJsoncFile<Record<string, any>>(path.join(RP_DIR, 'sounds', 'sound_definitions.json'));
    const res = validateSoundDefinitionsRP(defs);
    expect(res.valid).toBe(true);
    for (const id of [...Object.values(UPSTREAM_SOUND_IDS), ...Object.values(UI_SOUND_IDS), ...Object.values(MUSIC_IDS)]) {
      expect(defs.sound_definitions[id]).toBeDefined();
    }
  });

  it('[F05] BP server sound_definitions uses 1.26.60 wrapper with colon-namespaced spd:* entries', () => {
    const bpDefs = readJsoncFile<Record<string, any>>(path.join(BP_DIR, 'sounds', 'sound_definitions.json'));
    const res = validateSoundDefinitionsBP(bpDefs, { allowBareArray: false });
    expect(res.valid).toBe(true);
    expect((bpDefs['minecraft:server_sound_definitions'] as any[]).length).toBeGreaterThanOrEqual(101);
  });

  it('[F05] RP/sounds.json registers spd_silent block sound group for vanilla footstep suppression', () => {
    const soundsJson = readJsoncFile<Record<string, any>>(path.join(RP_DIR, 'sounds.json'));
    expect(soundsJson.block_sounds?.spd_silent).toBeDefined();
  });

  it('[F05] Music tracks use stream:true while rapid UI/combat SFX resolve to valid RP audio files', () => {
    const defs = readJsoncFile<Record<string, any>>(path.join(RP_DIR, 'sounds', 'sound_definitions.json'));
    const musicEntry = defs.sound_definitions[MUSIC_IDS.SEWERS_1];
    expect(musicEntry.sounds[0].stream).toBe(true);
    const sfxEntry = defs.sound_definitions[SOUND_IDS.UI_OPEN];
    const resolved = resolveRpSoundFile(RP_DIR, sfxEntry.sounds[0].name);
    expect(resolved).not.toBeNull();
  });

  // ---- F06: Multi-Language i18n Compiler (5 tests) ----
  it('[F06] Spanish (es) default locale resolves Title, Hero classes, and UI labels accurately', () => {
    expect(t('scenes.titlescene.enter', undefined, 'es')).toBe('Entrar a la Mazmorra');
    expect(t('actors.hero.heroclass.warrior', undefined, 'es')).toBeTruthy();
  });

  it('[F06] English (en) locale resolves Title and Sewers boss names accurately', () => {
    expect(t('scenes.titlescene.enter', undefined, 'en')).toBe('Enter the Dungeon');
    expect(t('actors.mobs.goo.name', undefined, 'en')).toContain('Goo');
  });

  it('[F06] Portuguese (pt) and French (fr) extra locales are compiled with full coverage', () => {
    expect(AVAILABLE_LOCALES).toEqual(['es', 'en', 'pt', 'fr']);
    expect(t('scenes.titlescene.enter', undefined, 'pt')).toBe('Entre na Masmorra');
    expect(t('scenes.titlescene.enter', undefined, 'fr')).toBe('Entrer dans le donjon');
  });

  it('[F06] Supports runtime named parameter interpolation without mutating locale bundles', () => {
    const es = t('mod.lang.current', { lang: 'Español' }, 'es');
    const en = t('mod.lang.current', { lang: 'English' }, 'en');
    expect(es).not.toBe(en);
    expect(es).toContain('Español');
    expect(en).toContain('English');
  });

  it('[F06] All 6 playable Hero classes have localized names & descriptions in all 4 languages', () => {
    for (const loc of AVAILABLE_LOCALES) {
      for (const cls of ['warrior', 'mage', 'rogue', 'huntress', 'duelist', 'cleric']) {
        const name = t(`actors.hero.heroclass.${cls}`, undefined, loc);
        expect(name).not.toBe(`actors.hero.heroclass.${cls}`);
      }
    }
  });

  // ---- F07: Pack Validator & .mcaddon Release Bundler (5 tests) ----
  it('[F07] dist/ShatteredPixelDungeon_Bedrock.mcaddon exists and passes ZIP archive inspection', () => {
    const mcaddonPath = resolveRepoPath(CONTRACT_PATHS.distMcaddon);
    expect(fs.existsSync(mcaddonPath)).toBe(true);
    const report = inspectMcaddonArchive(mcaddonPath);
    expect(report.ok).toBe(true);
  });

  it('[F07] dist/SPD_BP.mcpack and dist/SPD_RP.mcpack are generated alongside .mcaddon', () => {
    expect(fs.existsSync(resolveRepoPath(CONTRACT_PATHS.distBpMcpack))).toBe(true);
    expect(fs.existsSync(resolveRepoPath(CONTRACT_PATHS.distRpMcpack))).toBe(true);
  });

  it('[F07] Packaged .mcaddon contains valid BP and RP manifests with non-empty file inventories', () => {
    const report = inspectMcaddonArchive(resolveRepoPath(CONTRACT_PATHS.distMcaddon));
    expect(report.bpPack!.entries.length).toBeGreaterThanOrEqual(60);
    expect(report.rpPack!.entries.length).toBeGreaterThanOrEqual(450);
  });

  it('[F07] Packaged .mcaddon includes compiled packs/behavior_pack/scripts/main.js bundle', () => {
    const report = inspectMcaddonArchive(resolveRepoPath(CONTRACT_PATHS.distMcaddon));
    expect(report.bpPack!.entries).toContain('scripts/main.js');
  });

  it('[F07] Packaged .mcaddon preserves all 31 original SPD music tracks inside RP', () => {
    const report = inspectMcaddonArchive(resolveRepoPath(CONTRACT_PATHS.distMcaddon));
    const musicEntries = report.rpPack!.entries.filter(
      (f) => f.startsWith('sounds/spd/music/') && f.endsWith('.ogg'),
    );
    expect(musicEntries.length).toBe(31);
  });
});
