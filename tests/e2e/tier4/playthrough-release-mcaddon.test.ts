/**
 * E2E Tier 4 (Real-World Application Playthrough Scenarios): S11–S12
 *  - S11: Complete .mcaddon Release Archive & GPLv3 / ZERO-Cuts Compliance Audit
 *  - S12: 100% Cross-Pack Referential Integrity & Bedrock 1.26.60.5 Schema Walkthrough
 */
import { describe, expect, it } from 'bun:test';
import crypto from 'node:crypto';
import fs from 'node:fs';
import path from 'node:path';
import {
  BLOCK_IDS,
  CAMERA_PRESET_IDS,
  ENTITY_IDS,
  FOG_IDS,
  MUSIC_IDS,
  PARTICLE_IDS,
  SOUND_IDS,
} from '../../../packages/shared/src/index.ts';
import {
  CONTRACT_PATHS,
  FREESOUND_CC_BY_ATTRIBUTIONS,
  inspectAudioBuffer,
  inspectMcaddonArchive,
  listFilesRecursive,
  readJsoncFile,
  resolveRepoPath,
  resolveRpSoundFile,
  validateBlock12660,
  validateCameraPreset,
  validateCustomBlockGeoBounds,
  validateEntity12660,
  validateExtruded25DGeo,
  validateFog12660,
  validateHudScreenJson,
  validateManifestV2,
  validateParticle12660,
  validateRenderController,
  validateSoundDefinitionsBP,
  validateSoundDefinitionsRP,
  validateUniqueUuids,
} from '../harness/index.ts';

const BP_DIR = resolveRepoPath(CONTRACT_PATHS.bpRoot);
const RP_DIR = resolveRepoPath(CONTRACT_PATHS.rpRoot);

describe('E2E Tier 4 — Scenarios S11–S12: .mcaddon Release Archive & Cross-Pack Integrity', () => {
  it('[S11] Complete dist/ShatteredPixelDungeon_Bedrock.mcaddon archive, GPLv3, CREDITS & audio audit', () => {
    const mcaddonPath = resolveRepoPath(CONTRACT_PATHS.distMcaddon);
    const report = inspectMcaddonArchive(mcaddonPath);
    expect(report.ok).toBe(true);
    expect(report.errors).toEqual([]);
    const bpEntries = report.bpPack!.entries;
    const rpEntries = report.rpPack!.entries;
    expect(bpEntries).toContain('manifest.json');
    expect(bpEntries).toContain('scripts/main.js');
    expect(bpEntries).toContain('cameras/presets/spd_cinematic.json');
    expect(bpEntries).toContain('sounds/sound_definitions.json');
    expect(rpEntries).toContain('manifest.json');
    expect(rpEntries).toContain('ui/_ui_defs.json');
    expect(rpEntries).toContain('ui/hud_screen.json');
    expect(rpEntries).toContain('ui/spd_hud.json');
    expect(rpEntries).not.toContain('entity/player.entity.json');

    // Exact GPLv3 LICENSE SHA-256 + all 5 Freesound CC-BY attributions in CREDITS.md
    const licHash = crypto.createHash('sha256').update(fs.readFileSync(resolveRepoPath(CONTRACT_PATHS.license))).digest('hex');
    expect(licHash).toBe('d0495053051967ebe76fb1facd287d79d1ed800da1be75cf501a556bc39a0472');
    const credits = fs.readFileSync(resolveRepoPath(CONTRACT_PATHS.credits), 'utf8');
    for (const a of FREESOUND_CC_BY_ATTRIBUTIONS) {
      expect(credits).toContain(a.author);
    }

    // ZERO content cuts: all 102 Ogg Vorbis I files intact inside packaged RP
    const oggsInArchive = rpEntries.filter((f) => f.startsWith('sounds/') && f.endsWith('.ogg'));
    expect(oggsInArchive.length).toBe(102);
  });

  it('[S12] Walks EVERY block, entity, geo, render controller, particle, fog, camera, sound & HUD in packs', () => {
    // 1. Manifests + unique UUIDs
    const bpMan = readJsoncFile<Record<string, any>>(path.join(BP_DIR, 'manifest.json'));
    const rpMan = readJsoncFile<Record<string, any>>(path.join(RP_DIR, 'manifest.json'));
    expect(validateManifestV2(bpMan, 'bp').valid).toBe(true);
    expect(validateManifestV2(rpMan, 'rp').valid).toBe(true);
    expect(validateUniqueUuids([{ label: 'BP', manifest: bpMan }, { label: 'RP', manifest: rpMan }]).valid).toBe(true);

    // 2. All 19 blocks + 14 block geos
    const blockFiles = listFilesRecursive(path.join(BP_DIR, 'blocks')).filter((f) => f.endsWith('.json'));
    expect(blockFiles.length).toBe(Object.keys(BLOCK_IDS).length);
    for (const rel of blockFiles) {
      expect(validateBlock12660(readJsoncFile(path.join(BP_DIR, 'blocks', rel))).valid).toBe(true);
    }
    for (const rel of listFilesRecursive(path.join(RP_DIR, 'models', 'blocks')).filter((f) => f.endsWith('.geo.json'))) {
      expect(validateCustomBlockGeoBounds(readJsoncFile(path.join(RP_DIR, 'models', 'blocks', rel))).valid).toBe(true);
    }

    // 3. All 33 entities + 33 extruded 2.5D geos + 33 render controllers
    const entFiles = listFilesRecursive(path.join(BP_DIR, 'entities')).filter((f) => f.endsWith('.json'));
    expect(entFiles.length).toBe(Object.keys(ENTITY_IDS).length);
    for (const rel of entFiles) {
      expect(validateEntity12660(readJsoncFile(path.join(BP_DIR, 'entities', rel))).valid).toBe(true);
    }
    for (const rel of listFilesRecursive(path.join(RP_DIR, 'models', 'entity')).filter((f) => f.endsWith('.geo.json'))) {
      expect(validateExtruded25DGeo(readJsoncFile(path.join(RP_DIR, 'models', 'entity', rel)), { requirePerFaceUvAll: true }).valid).toBe(true);
    }
    for (const rel of listFilesRecursive(path.join(RP_DIR, 'render_controllers')).filter((f) => f.endsWith('.json'))) {
      expect(validateRenderController(readJsoncFile(path.join(RP_DIR, 'render_controllers', rel))).valid).toBe(true);
    }

    // 4. All 8 particles, 5 fogs, 1 camera preset
    const partFiles = listFilesRecursive(path.join(RP_DIR, 'particles')).filter((f) => f.endsWith('.json'));
    expect(partFiles.length).toBe(Object.keys(PARTICLE_IDS).length);
    for (const rel of partFiles) {
      expect(validateParticle12660(readJsoncFile(path.join(RP_DIR, 'particles', rel))).valid).toBe(true);
    }
    const fogFiles = listFilesRecursive(path.join(RP_DIR, 'fogs')).filter((f) => f.endsWith('.json'));
    expect(fogFiles.length).toBe(Object.keys(FOG_IDS).length);
    for (const rel of fogFiles) {
      expect(validateFog12660(readJsoncFile(path.join(RP_DIR, 'fogs', rel))).valid).toBe(true);
    }
    const camRes = validateCameraPreset(readJsoncFile(path.join(BP_DIR, 'cameras', 'presets', 'spd_cinematic.json')));
    expect(camRes.valid).toBe(true);
    expect(camRes.identifier).toBe(CAMERA_PRESET_IDS.CINEMATIC);

    // 5. All RP + BP sound definitions + binary Ogg verification
    const rpDefs = readJsoncFile<Record<string, any>>(path.join(RP_DIR, 'sounds', 'sound_definitions.json'));
    const bpDefs = readJsoncFile<Record<string, any>>(path.join(BP_DIR, 'sounds', 'sound_definitions.json'));
    expect(validateSoundDefinitionsRP(rpDefs).valid).toBe(true);
    expect(validateSoundDefinitionsBP(bpDefs, { allowBareArray: false }).valid).toBe(true);
    for (const id of [...Object.values(SOUND_IDS), ...Object.values(MUSIC_IDS)]) {
      const def = rpDefs.sound_definitions[id];
      expect(def).toBeDefined();
      const resolved = resolveRpSoundFile(RP_DIR, def.sounds[0].name);
      expect(resolved).not.toBeNull();
      expect(inspectAudioBuffer(new Uint8Array(fs.readFileSync(resolved!.absPath)), resolved!.ext).valid).toBe(true);
    }

    // 6. Custom HUD JSON UI embedding hud_player_renderer
    const hudRes = validateHudScreenJson(
      readJsoncFile(path.join(RP_DIR, 'ui', 'hud_screen.json')),
      readJsoncFile(path.join(RP_DIR, 'ui', '_ui_defs.json')),
      [readJsoncFile(path.join(RP_DIR, 'ui', 'spd_hud.json'))],
    );
    expect(hudRes.valid).toBe(true);
    expect(hudRes.hasPlayerRenderer).toBe(true);
  });
});
