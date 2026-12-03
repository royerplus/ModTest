#!/usr/bin/env node
/**
 * Strict Bedrock 1.26.60.5 Non-Experimental Pack Validator (`npm run validate`).
 *
 * Audits BOTH Behavior Pack and Resource Pack against:
 *   - All structural validators in `tests/e2e/harness/pack-inspector.ts`
 *   - 100% ID parity with `packages/shared/src/ids.ts` (19 blocks, 33 entities, 70 SFX,
 *     31 original SPD music tracks, 5 fogs, 8 particles, `spd:cinematic` camera preset)
 *   - Empirical Bedrock 1.26.65.1 rules (zero experimental toggles, array `collision_box`
 *     with `{origin,size}`, no `@minecraft/server-graphics` in manifest, no `t.st_str` Molang
 *     bug, `+USE_UV_ANIM` material on `uv_anim` entities, no `player.entity.json` override)
 *   - GPLv3 `LICENSE` SHA-256 integrity & `CREDITS.md` presence.
 */
import crypto from 'node:crypto';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import {
  BLOCK_IDS,
  CAMERA_PRESET_IDS,
  ENTITY_IDS,
  FOG_IDS,
  MUSIC_IDS,
  PARTICLE_IDS,
  SOUND_IDS,
} from '../packages/shared/src/ids.ts';
import {
  inspectAudioBuffer,
  listFilesRecursive,
  readJsoncFile,
  resolveRpSoundFile,
  validateBlock12660,
  validateCameraPreset,
  validateCustomBlockGeoBounds,
  validateEntity12660,
  validateExtruded25DGeo,
  validateFog12660,
  validateManifestV2,
  validateParticle12660,
  validateRenderController,
  validateSoundDefinitionsBP,
  validateSoundDefinitionsRP,
  validateUniqueUuids,
} from '../tests/e2e/harness/pack-inspector.ts';

const REPO_ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const BP_DIR = path.join(REPO_ROOT, 'packs', 'behavior_pack');
const RP_DIR = path.join(REPO_ROOT, 'packs', 'resource_pack');
const EXPECTED_GPLV3_SHA256 = 'd0495053051967ebe76fb1facd287d79d1ed800da1be75cf501a556bc39a0472';

const errors: string[] = [];
const warnings: string[] = [];
const stats: Record<string, number> = {};

function fail(msg: string): void {
  errors.push(msg);
}

function warn(msg: string): void {
  warnings.push(msg);
}

function readJsonSafe(absPath: string, label: string): unknown | null {
  if (!fs.existsSync(absPath)) {
    fail(`Missing required file: ${label}`);
    return null;
  }
  try {
    return readJsoncFile(absPath);
  } catch (err) {
    fail(`Invalid JSON in ${label}: ${err instanceof Error ? err.message : String(err)}`);
    return null;
  }
}

function checkLicenseAndCredits(): void {
  const licPath = path.join(REPO_ROOT, 'LICENSE');
  if (!fs.existsSync(licPath)) {
    fail('Missing GPLv3 LICENSE file at repo root');
  } else {
    const hash = crypto.createHash('sha256').update(fs.readFileSync(licPath)).digest('hex');
    if (hash !== EXPECTED_GPLV3_SHA256) {
      fail(`LICENSE SHA-256 mismatch: got ${hash}, expected ${EXPECTED_GPLV3_SHA256}`);
    }
  }
  if (!fs.existsSync(path.join(REPO_ROOT, 'CREDITS.md'))) {
    fail('Missing CREDITS.md at repo root');
  }
}

function checkManifestsAndTexts(): void {
  const bpManifest = readJsonSafe(path.join(BP_DIR, 'manifest.json'), 'BP/manifest.json') as Record<string, any> | null;
  const rpManifest = readJsonSafe(path.join(RP_DIR, 'manifest.json'), 'RP/manifest.json') as Record<string, any> | null;

  if (bpManifest) {
    const res = validateManifestV2(bpManifest, 'bp');
    for (const e of res.errors) fail(`BP/manifest.json: ${e}`);
    // Empirical BDS 1.26.65.1 rule: @minecraft/server-graphics is blocked by default permissions.json
    const deps = Array.isArray(bpManifest.dependencies) ? bpManifest.dependencies : [];
    for (const dep of deps) {
      if (dep && dep.module_name === '@minecraft/server-graphics') {
        fail('BP/manifest.json must NOT depend on @minecraft/server-graphics (blocked by default BDS 1.26.65.1 permissions.json)');
      }
    }
  }
  if (rpManifest) {
    const res = validateManifestV2(rpManifest, 'rp');
    for (const e of res.errors) fail(`RP/manifest.json: ${e}`);
  }
  if (bpManifest && rpManifest) {
    const uniq = validateUniqueUuids([
      { label: 'BP', manifest: bpManifest },
      { label: 'RP', manifest: rpManifest },
    ]);
    for (const e of uniq.errors) fail(`UUID uniqueness: ${e}`);

    const rpUuid = rpManifest.header?.uuid;
    const deps = Array.isArray(bpManifest.dependencies) ? bpManifest.dependencies : [];
    const hasRpDep = deps.some((d: any) => d && d.uuid === rpUuid);
    if (!hasRpDep) {
      fail(`BP/manifest.json dependencies missing RP header UUID '${String(rpUuid)}'`);
    }
  }

  for (const [label, dir] of [
    ['BP', BP_DIR],
    ['RP', RP_DIR],
  ] as const) {
    if (!fs.existsSync(path.join(dir, 'pack_icon.png'))) {
      fail(`Missing ${label}/pack_icon.png`);
    }
    const langsJson = readJsonSafe(path.join(dir, 'texts', 'languages.json'), `${label}/texts/languages.json`);
    if (Array.isArray(langsJson)) {
      for (const code of langsJson) {
        if (typeof code !== 'string' || !fs.existsSync(path.join(dir, 'texts', `${code}.lang`))) {
          fail(`Missing ${label}/texts/${String(code)}.lang declared in languages.json`);
        }
      }
    }
  }

  // Must NOT override vanilla player.entity.json (preserves user's real Minecraft skin)
  if (fs.existsSync(path.join(RP_DIR, 'entity', 'player.entity.json'))) {
    fail('FORBIDDEN: RP/entity/player.entity.json exists (would break user skin preservation)');
  }
}

function checkBlocks(): void {
  const blocksDir = path.join(BP_DIR, 'blocks');
  const seenBlockIds = new Set<string>();
  const referencedGeos = new Set<string>();
  const referencedTextures = new Set<string>();

  if (!fs.existsSync(blocksDir)) {
    fail('Missing BP/blocks directory');
    return;
  }

  const blockFiles = listFilesRecursive(blocksDir).filter((f) => f.endsWith('.json'));
  stats.bpBlocks = blockFiles.length;

  for (const rel of blockFiles) {
    const doc = readJsonSafe(path.join(blocksDir, rel), `BP/blocks/${rel}`) as Record<string, any> | null;
    if (!doc) continue;
    const res = validateBlock12660(doc);
    for (const e of res.errors) fail(`BP/blocks/${rel}: ${e}`);

    const blk = doc['minecraft:block'];
    const id = blk?.description?.identifier;
    if (typeof id === 'string') seenBlockIds.add(id);

    const inspectBag = (bag: Record<string, any> | undefined): void => {
      if (!bag || typeof bag !== 'object') return;
      const geo = bag['minecraft:geometry'];
      if (typeof geo === 'string' && geo.startsWith('geometry.')) {
        referencedGeos.add(geo);
      } else if (geo && typeof geo === 'object' && typeof geo.identifier === 'string' && geo.identifier.startsWith('geometry.')) {
        referencedGeos.add(geo.identifier);
      }
      const mats = bag['minecraft:material_instances'];
      if (mats && typeof mats === 'object') {
        for (const v of Object.values(mats)) {
          if (v && typeof v === 'object' && typeof (v as any).texture === 'string') {
            referencedTextures.add((v as any).texture);
          }
        }
      }
    };
    inspectBag(blk?.components);
    if (Array.isArray(blk?.permutations)) {
      for (const perm of blk.permutations) inspectBag(perm?.components);
    }
  }

  for (const expectedId of Object.values(BLOCK_IDS)) {
    if (!seenBlockIds.has(expectedId)) {
      fail(`Missing BP block definition for canonical BLOCK_IDS entry '${expectedId}'`);
    }
  }

  // Validate block geometries (30x30x30 bounds + base overlap + rotated cube AABB)
  const blockGeoDir = path.join(RP_DIR, 'models', 'blocks');
  const availableBlockGeos = new Set<string>();
  if (fs.existsSync(blockGeoDir)) {
    const geoFiles = listFilesRecursive(blockGeoDir).filter((f) => f.endsWith('.geo.json'));
    stats.blockGeos = geoFiles.length;
    for (const rel of geoFiles) {
      const geo = readJsonSafe(path.join(blockGeoDir, rel), `RP/models/blocks/${rel}`) as Record<string, any> | null;
      if (!geo) continue;
      const res = validateCustomBlockGeoBounds(geo);
      for (const e of res.errors) fail(`RP/models/blocks/${rel}: ${e}`);
      const arr = geo['minecraft:geometry'];
      if (Array.isArray(arr)) {
        for (const g of arr) {
          if (typeof g?.description?.identifier === 'string') {
            availableBlockGeos.add(g.description.identifier);
          }
        }
      }
    }
  }
  for (const geoId of referencedGeos) {
    if (!availableBlockGeos.has(geoId)) {
      fail(`Block references missing geometry '${geoId}'`);
    }
  }

  // Check RP/blocks.json, terrain_texture.json, flipbook_textures.json
  const blocksJson = readJsonSafe(path.join(RP_DIR, 'blocks.json'), 'RP/blocks.json') as Record<string, any> | null;
  if (blocksJson) {
    for (const expectedId of Object.values(BLOCK_IDS)) {
      const entry = blocksJson[expectedId];
      if (!entry || entry.sound !== 'spd_silent') {
        fail(`RP/blocks.json['${expectedId}'] missing sound: 'spd_silent'`);
      }
    }
  }

  const terrainTex = readJsonSafe(
    path.join(RP_DIR, 'textures', 'terrain_texture.json'),
    'RP/textures/terrain_texture.json',
  ) as Record<string, any> | null;
  if (terrainTex?.texture_data && typeof terrainTex.texture_data === 'object') {
    const data = terrainTex.texture_data as Record<string, any>;
    for (const texKey of referencedTextures) {
      if (!(texKey in data)) {
        fail(`Block references terrain_texture key '${texKey}' not found in RP/textures/terrain_texture.json`);
      }
    }
    for (const [k, v] of Object.entries(data)) {
      const texRel = typeof v?.textures === 'string' ? v.textures : Array.isArray(v?.textures) ? v.textures[0] : null;
      if (typeof texRel !== 'string' || !fs.existsSync(path.join(RP_DIR, `${texRel}.png`))) {
        fail(`RP/textures/terrain_texture.json['${k}'] points to missing PNG '${String(texRel)}.png'`);
      }
    }
  }

  const flipbooks = readJsonSafe(
    path.join(RP_DIR, 'textures', 'flipbook_textures.json'),
    'RP/textures/flipbook_textures.json',
  );
  if (Array.isArray(flipbooks)) {
    for (let i = 0; i < flipbooks.length; i++) {
      const fb = flipbooks[i];
      const texRel = fb?.flipbook_texture;
      if (typeof texRel !== 'string' || !fs.existsSync(path.join(RP_DIR, `${texRel}.png`))) {
        fail(`RP/textures/flipbook_textures.json[${i}] points to missing PNG '${String(texRel)}.png'`);
      }
    }
  }
}

function checkEntitiesAndMaterials(): void {
  const bpEntDir = path.join(BP_DIR, 'entities');
  const rpEntDir = path.join(RP_DIR, 'entity');
  const rpGeoDir = path.join(RP_DIR, 'models', 'entity');
  const rpRcDir = path.join(RP_DIR, 'render_controllers');
  const rpAnimDir = path.join(RP_DIR, 'animations');
  const rpAcDir = path.join(RP_DIR, 'animation_controllers');

  // 1. Check BP entities
  const seenBpEnts = new Set<string>();
  const bpFiles = fs.existsSync(bpEntDir) ? listFilesRecursive(bpEntDir).filter((f) => f.endsWith('.json')) : [];
  stats.bpEntities = bpFiles.length;
  for (const rel of bpFiles) {
    const doc = readJsonSafe(path.join(bpEntDir, rel), `BP/entities/${rel}`);
    if (!doc) continue;
    const res = validateEntity12660(doc);
    for (const e of res.errors) fail(`BP/entities/${rel}: ${e}`);
    if (res.identifier) seenBpEnts.add(res.identifier);
  }
  for (const expectedId of Object.values(ENTITY_IDS)) {
    if (!seenBpEnts.has(expectedId)) {
      fail(`Missing BP entity definition for canonical ENTITY_IDS entry '${expectedId}'`);
    }
  }

  // 2. Check custom entity.material (+USE_UV_ANIM for uv_anim entities)
  const matDoc = readJsonSafe(path.join(RP_DIR, 'materials', 'entity.material'), 'RP/materials/entity.material') as Record<string, any> | null;
  const definedMaterials = new Set<string>();
  if (matDoc?.materials && typeof matDoc.materials === 'object') {
    for (const k of Object.keys(matDoc.materials)) {
      const base = k.split(':')[0]!;
      definedMaterials.add(base);
    }
    const uvMatKey = Object.keys(matDoc.materials).find((k) => k.startsWith('spd_entity_alphatest_uv:'));
    if (!uvMatKey) {
      fail('RP/materials/entity.material missing spd_entity_alphatest_uv material');
    } else {
      const defs = matDoc.materials[uvMatKey]?.['+defines'];
      if (!Array.isArray(defs) || !defs.includes('USE_UV_ANIM')) {
        fail('RP/materials/entity.material spd_entity_alphatest_uv missing +defines: ["USE_UV_ANIM"]');
      }
    }
  }

  // 3. Check RP entity geometries
  const availableGeoIds = new Set<string>();
  const geoFiles = fs.existsSync(rpGeoDir) ? listFilesRecursive(rpGeoDir).filter((f) => f.endsWith('.geo.json')) : [];
  stats.entityGeos = geoFiles.length;
  for (const rel of geoFiles) {
    const geo = readJsonSafe(path.join(rpGeoDir, rel), `RP/models/entity/${rel}`);
    if (!geo) continue;
    const res = validateExtruded25DGeo(geo, { maxCubesPerGeo: 384 });
    for (const e of res.errors) fail(`RP/models/entity/${rel}: ${e}`);
    for (const id of res.identifiers) availableGeoIds.add(id);
  }

  // 4. Check RP render controllers
  const availableRcs = new Set<string>();
  const uvAnimRcs = new Set<string>();
  const rcFiles = fs.existsSync(rpRcDir) ? listFilesRecursive(rpRcDir).filter((f) => f.endsWith('.json')) : [];
  stats.renderControllers = rcFiles.length;
  for (const rel of rcFiles) {
    const rc = readJsonSafe(path.join(rpRcDir, rel), `RP/render_controllers/${rel}`);
    if (!rc) continue;
    const res = validateRenderController(rc);
    for (const e of res.errors) fail(`RP/render_controllers/${rel}: ${e}`);
    for (const id of res.controllerIds) {
      availableRcs.add(id);
      if (res.hasUvAnim) uvAnimRcs.add(id);
    }
  }

  // 5. Check RP client entities + cross-references + Molang t.st_str guard
  const seenRpEnts = new Set<string>();
  const rpEntFiles = fs.existsSync(rpEntDir) ? listFilesRecursive(rpEntDir).filter((f) => f.endsWith('.json')) : [];
  stats.rpEntities = rpEntFiles.length;
  for (const rel of rpEntFiles) {
    const abs = path.join(rpEntDir, rel);
    const rawText = fs.readFileSync(abs, 'utf8');
    if (rawText.includes('t.st_str')) {
      fail(`RP/entity/${rel} contains forbidden Molang string-temp pattern 't.st_str'`);
    }
    const doc = readJsonSafe(abs, `RP/entity/${rel}`) as Record<string, any> | null;
    if (!doc) continue;
    const desc = doc['minecraft:client_entity']?.description;
    if (!desc || typeof desc.identifier !== 'string') {
      fail(`RP/entity/${rel} missing minecraft:client_entity.description.identifier`);
      continue;
    }
    seenRpEnts.add(desc.identifier);

    // Textures exist
    if (desc.textures && typeof desc.textures === 'object') {
      for (const [tk, tv] of Object.entries(desc.textures)) {
        if (typeof tv !== 'string' || !fs.existsSync(path.join(RP_DIR, `${tv}.png`))) {
          fail(`RP/entity/${rel} texture '${tk}' points to missing PNG '${String(tv)}.png'`);
        }
      }
    }
    // Geometries exist
    if (desc.geometry && typeof desc.geometry === 'object') {
      for (const [gk, gv] of Object.entries(desc.geometry)) {
        if (typeof gv !== 'string' || !availableGeoIds.has(gv)) {
          fail(`RP/entity/${rel} geometry '${gk}' references unknown geo '${String(gv)}'`);
        }
      }
    }
    // Render controllers exist & uv_anim uses spd_entity_alphatest_uv
    let usesUvAnimRc = false;
    if (Array.isArray(desc.render_controllers)) {
      for (const rcRef of desc.render_controllers) {
        const rcName = typeof rcRef === 'string' ? rcRef : typeof rcRef === 'object' && rcRef ? Object.keys(rcRef)[0] : '';
        if (!rcName || !availableRcs.has(rcName)) {
          fail(`RP/entity/${rel} references unknown render_controller '${rcName ?? ''}'`);
        } else if (uvAnimRcs.has(rcName)) {
          usesUvAnimRc = true;
        }
      }
    }
    if (usesUvAnimRc) {
      const matDefault = desc.materials?.default;
      if (matDefault !== 'spd_entity_alphatest_uv') {
        fail(`RP/entity/${rel} uses uv_anim render controller but materials.default is '${String(matDefault)}' instead of 'spd_entity_alphatest_uv'`);
      }
    }
  }
  for (const expectedId of Object.values(ENTITY_IDS)) {
    if (!seenRpEnts.has(expectedId)) {
      fail(`Missing RP client_entity definition for canonical ENTITY_IDS entry '${expectedId}'`);
    }
  }

  // Scan all animation & animation_controller files for forbidden Molang t.st_str
  for (const [label, dir] of [
    ['RP/animations', rpAnimDir],
    ['RP/animation_controllers', rpAcDir],
  ] as const) {
    if (!fs.existsSync(dir)) continue;
    for (const rel of listFilesRecursive(dir).filter((f) => f.endsWith('.json'))) {
      const abs = path.join(dir, rel);
      const raw = fs.readFileSync(abs, 'utf8');
      if (raw.includes('t.st_str')) {
        fail(`${label}/${rel} contains forbidden Molang string-temp pattern 't.st_str'`);
      }
      readJsonSafe(abs, `${label}/${rel}`);
    }
  }
}

function checkAudio(): void {
  const rpDefsDoc = readJsonSafe(path.join(RP_DIR, 'sounds', 'sound_definitions.json'), 'RP/sounds/sound_definitions.json');
  const bpDefsDoc = readJsonSafe(path.join(BP_DIR, 'sounds', 'sound_definitions.json'), 'BP/sounds/sound_definitions.json');
  const rpSoundsJson = readJsonSafe(path.join(RP_DIR, 'sounds.json'), 'RP/sounds.json') as Record<string, any> | null;

  const expectedDotEvents = new Set<string>([
    ...Object.values(SOUND_IDS),
    ...Object.values(MUSIC_IDS),
    'spd.silent',
  ]);
  const expectedColonEvents = new Set<string>(
    [...expectedDotEvents].map((id) => id.replace(/^spd\./, 'spd:')),
  );

  if (rpDefsDoc) {
    const res = validateSoundDefinitionsRP(rpDefsDoc);
    for (const e of res.errors) fail(`RP/sounds/sound_definitions.json: ${e}`);
    const eventSet = new Set(res.eventIds);
    for (const id of expectedDotEvents) {
      if (!eventSet.has(id)) {
        fail(`RP/sounds/sound_definitions.json missing expected dot sound event '${id}'`);
      }
    }
    for (const id of expectedColonEvents) {
      if (!eventSet.has(id)) {
        fail(`RP/sounds/sound_definitions.json missing expected namespaced sound event '${id}'`);
      }
    }
    let verifiedOgg = 0;
    const checkedPaths = new Set<string>();
    for (const ref of res.soundRefs) {
      const resolved = resolveRpSoundFile(RP_DIR, ref.name);
      if (!resolved) {
        fail(`RP sound '${ref.eventId}' references missing file '${ref.name}.ogg/.wav'`);
        continue;
      }
      if (!checkedPaths.has(resolved.absPath)) {
        checkedPaths.add(resolved.absPath);
        const buf = new Uint8Array(fs.readFileSync(resolved.absPath));
        const audioRes = inspectAudioBuffer(buf, resolved.ext);
        if (!audioRes.valid) {
          fail(`Invalid audio file '${path.relative(REPO_ROOT, resolved.absPath)}': ${audioRes.reason}`);
        } else {
          verifiedOgg++;
        }
      }
    }
    stats.audioOggFiles = verifiedOgg;
  }

  if (bpDefsDoc) {
    const res = validateSoundDefinitionsBP(bpDefsDoc, { allowBareArray: false });
    for (const e of res.errors) fail(`BP/sounds/sound_definitions.json: ${e}`);
    const defsArr =
      bpDefsDoc && typeof bpDefsDoc === 'object' && Array.isArray((bpDefsDoc as any)['minecraft:server_sound_definitions'])
        ? ((bpDefsDoc as any)['minecraft:server_sound_definitions'] as any[])
        : [];
    const bpSet = new Set(defsArr.map((d: any) => d?.sound_event_name));
    for (const id of expectedColonEvents) {
      if (!bpSet.has(id)) {
        fail(`BP/sounds/sound_definitions.json missing server sound entry '${id}'`);
      }
    }
    stats.bpSoundDefs = defsArr.length;
  }

  if (!rpSoundsJson?.block_sounds?.spd_silent) {
    fail('RP/sounds.json missing block_sounds.spd_silent');
  }
}

function checkParticlesFogsCameraAndUiTextures(): void {
  // Particles
  const partDir = path.join(RP_DIR, 'particles');
  const seenParticles = new Set<string>();
  const partFiles = fs.existsSync(partDir) ? listFilesRecursive(partDir).filter((f) => f.endsWith('.json')) : [];
  stats.particles = partFiles.length;
  for (const rel of partFiles) {
    const doc = readJsonSafe(path.join(partDir, rel), `RP/particles/${rel}`);
    if (!doc) continue;
    const res = validateParticle12660(doc);
    for (const e of res.errors) fail(`RP/particles/${rel}: ${e}`);
    if (res.identifier) seenParticles.add(res.identifier);
    if (res.texture && !fs.existsSync(path.join(RP_DIR, `${res.texture}.png`))) {
      fail(`RP/particles/${rel} references missing texture '${res.texture}.png'`);
    }
  }
  for (const expectedId of Object.values(PARTICLE_IDS)) {
    if (!seenParticles.has(expectedId)) {
      fail(`Missing RP particle definition for canonical PARTICLE_IDS entry '${expectedId}'`);
    }
  }

  // Fogs
  const fogDir = path.join(RP_DIR, 'fogs');
  const seenFogs = new Set<string>();
  const fogFiles = fs.existsSync(fogDir) ? listFilesRecursive(fogDir).filter((f) => f.endsWith('.json')) : [];
  stats.fogs = fogFiles.length;
  for (const rel of fogFiles) {
    const doc = readJsonSafe(path.join(fogDir, rel), `RP/fogs/${rel}`) as Record<string, any> | null;
    if (!doc) continue;
    const res = validateFog12660(doc);
    for (const e of res.errors) fail(`RP/fogs/${rel}: ${e}`);
    const id = doc['minecraft:fog_settings']?.description?.identifier;
    if (typeof id === 'string') seenFogs.add(id);
  }
  for (const expectedId of Object.values(FOG_IDS)) {
    if (!seenFogs.has(expectedId)) {
      fail(`Missing RP fog definition for canonical FOG_IDS entry '${expectedId}'`);
    }
  }

  // Lighting global.json
  readJsonSafe(path.join(RP_DIR, 'lighting', 'global.json'), 'RP/lighting/global.json');

  // Camera preset spd:cinematic
  const camDoc = readJsonSafe(
    path.join(BP_DIR, 'cameras', 'presets', 'spd_cinematic.json'),
    'BP/cameras/presets/spd_cinematic.json',
  );
  if (camDoc) {
    const res = validateCameraPreset(camDoc);
    for (const e of res.errors) fail(`BP/cameras/presets/spd_cinematic.json: ${e}`);
    if (res.identifier !== CAMERA_PRESET_IDS.CINEMATIC) {
      fail(`Camera preset identifier mismatch: got '${String(res.identifier)}', expected '${CAMERA_PRESET_IDS.CINEMATIC}'`);
    }
    if (res.inheritFrom !== 'minecraft:free') {
      fail(`Camera preset must inherit_from 'minecraft:free', got '${String(res.inheritFrom)}'`);
    }
    if (res.playerEffects !== true || res.listener !== 'player') {
      fail('Camera preset spd:cinematic must set player_effects:true and listener:"player"');
    }
    if (res.extendPlayerRendering !== undefined) {
      fail('Camera preset spd:cinematic must NOT declare extend_player_rendering (rejected by non-experimental BDS 1.26.65.1; inherited from minecraft:free)');
    }
  }

  // UI & Splash textures inventory
  const uiSpdDir = path.join(RP_DIR, 'textures', 'ui', 'spd');
  if (!fs.existsSync(uiSpdDir)) {
    fail('Missing RP/textures/ui/spd directory');
  } else {
    const uiPngs = listFilesRecursive(uiSpdDir).filter((f) => f.endsWith('.png'));
    stats.uiAndSplashPngs = uiPngs.length;
    if (uiPngs.length < 43) {
      fail(`Expected >= 43 UI/effect/splash PNGs under RP/textures/ui/spd (21 interfaces + 6 effects + items + 15 splashes), found ${uiPngs.length}`);
    }
    for (const req of ['chrome.png', 'icons.png', 'items.png', 'banners.png', 'effects/text_icons.png']) {
      if (!fs.existsSync(path.join(uiSpdDir, req))) {
        fail(`Missing required SPD UI texture RP/textures/ui/spd/${req}`);
      }
    }
  }

  // Custom SPD JSON UI (`RP/ui/_ui_defs.json`, `hud_screen.json`, `spd_hud.json`)
  const uiDefsDoc = readJsonSafe(path.join(RP_DIR, 'ui', '_ui_defs.json'), 'RP/ui/_ui_defs.json') as Record<string, any> | null;
  if (uiDefsDoc) {
    const defs = Array.isArray(uiDefsDoc.ui_defs) ? uiDefsDoc.ui_defs : [];
    if (!defs.includes('ui/spd_hud.json')) {
      fail('RP/ui/_ui_defs.json must register "ui/spd_hud.json"');
    }
  }
  const hudScreenDoc = readJsonSafe(path.join(RP_DIR, 'ui', 'hud_screen.json'), 'RP/ui/hud_screen.json') as Record<string, any> | null;
  if (hudScreenDoc && hudScreenDoc.namespace !== 'hud') {
    fail(`RP/ui/hud_screen.json must declare namespace "hud", got "${String(hudScreenDoc.namespace)}"`);
  }
  const spdHudPath = path.join(RP_DIR, 'ui', 'spd_hud.json');
  const spdHudDoc = readJsonSafe(spdHudPath, 'RP/ui/spd_hud.json') as Record<string, any> | null;
  if (spdHudDoc) {
    if (spdHudDoc.namespace !== 'spd_hud') {
      fail(`RP/ui/spd_hud.json must declare namespace "spd_hud", got "${String(spdHudDoc.namespace)}"`);
    }
    const rawSpdHud = fs.readFileSync(spdHudPath, 'utf8');
    if (!rawSpdHud.includes('"hud_player_renderer"')) {
      fail('RP/ui/spd_hud.json must embed "hud_player_renderer" to preserve the user skin portrait');
    }
    for (const match of rawSpdHud.matchAll(/"texture"\s*:\s*"([^"]+)"/g)) {
      const texRel = match[1]!;
      if (!fs.existsSync(path.join(RP_DIR, `${texRel}.png`))) {
        fail(`RP/ui/spd_hud.json references missing texture '${texRel}.png'`);
      }
    }
    // Empirically verified on Bedrock 1.26.60.5 ContentLog: reject invalid JSON UI binding expressions
    // (`'' +`, suffix-only `((...) + 'g')`, or multi-subtraction label text expressions that fail silently!).
    const walkBindings = (node: unknown, trail: string): void => {
      if (!node || typeof node !== 'object') return;
      if (Array.isArray(node)) {
        node.forEach((v, i) => walkBindings(v, `${trail}[${i}]`));
        return;
      }
      const obj = node as Record<string, unknown>;
      if (typeof obj.source_property_name === 'string' && typeof obj.target_property_name === 'string') {
        const expr = obj.source_property_name;
        const target = obj.target_property_name;
        if (expr.includes("('' +")) {
          fail(`RP/ui/spd_hud.json ${trail}: empty-string prefix "('' +" fails Bedrock JSON UI parser (${expr})`);
        }
        if (target !== '#visible') {
          const minusCount = (expr.match(/\s-\s/g) ?? []).length;
          if (minusCount > 1) {
            fail(`RP/ui/spd_hud.json ${trail}: label binding has ${minusCount} slice subtractions (max 1 in Bedrock JSON UI): ${expr}`);
          }
          if (/\+\s*'[^']+'\)\)?$/.test(expr) && !/^\('[^']+'\s*\+/.test(expr)) {
            fail(`RP/ui/spd_hud.json ${trail}: suffix-only string concatenation without leading literal fails Bedrock JSON UI parser: ${expr}`);
          }
        }
      }
      for (const [k, v] of Object.entries(obj)) {
        walkBindings(v, `${trail}.${k}`);
      }
    };
    walkBindings(spdHudDoc, 'spd_hud');
    stats.customUiFiles = 3;
  }
}

function checkScriptBundle(): void {
  const mainJs = path.join(BP_DIR, 'scripts', 'main.js');
  if (!fs.existsSync(mainJs)) {
    fail('Missing BP/scripts/main.js (run `npm run build` first)');
    return;
  }
  const content = fs.readFileSync(mainJs, 'utf8');
  stats.mainJsBytes = Buffer.byteLength(content, 'utf8');
  if (stats.mainJsBytes < 100) {
    fail('BP/scripts/main.js appears empty or truncated');
  }
  const forbiddenImportRe = /(?:from|import)\s*["'](?:node:|bun:|fs|path|child_process)["']/g;
  if (forbiddenImportRe.test(content)) {
    fail('BP/scripts/main.js contains forbidden Node/Bun runtime import (incompatible with Bedrock QuickJS)');
  }
}

function main(): void {
  checkLicenseAndCredits();
  checkManifestsAndTexts();
  checkBlocks();
  checkEntitiesAndMaterials();
  checkAudio();
  checkParticlesFogsCameraAndUiTextures();
  checkScriptBundle();

  console.log('[validate-pack] Audit Summary:', JSON.stringify(stats));
  if (warnings.length > 0) {
    console.warn(`[validate-pack] ${warnings.length} warning(s):`);
    for (const w of warnings) console.warn(`  WARN: ${w}`);
  }
  if (errors.length > 0) {
    console.error(`[validate-pack] FAILED with ${errors.length} error(s):`);
    for (const e of errors) console.error(`  ERR: ${e}`);
    process.exit(1);
  }
  console.log('[validate-pack] PASS — 0 errors (100% Bedrock 1.26.60.5 non-experimental compliant, ZERO SPD content cut).');
}

main();
