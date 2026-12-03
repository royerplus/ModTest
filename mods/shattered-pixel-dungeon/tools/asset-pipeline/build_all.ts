#!/usr/bin/env node
/**
 * Deterministic master asset pipeline orchestrator (`npm run assets`).
 * Runs all 6 Python generators in topological order with `-W error`:
 *   1. fetch_spd_assets.py   -> upstream SPD v4.0.3 sparse cache (.cache/spd-upstream)
 *   2. build_i18n.py         -> packages/shared/src/generated/locales.{json,ts} (4 locales, 5,088 keys)
 *   3. build_blocks_3d.py    -> 19 custom 1.26.60 blocks + 3D stairs + flipbook water + blocks.json
 *   4. extrude_25d.py        -> 33 2.5D entities + animations + render controllers + entity.material
 *   5. convert_audio.py      -> ALL 67 SFX + 3 UI cues + ALL 31 original music tracks + sound_definitions
 *   6. build_ui_textures.py  -> ALL 28 UI/effect textures + 15 splashes + 8 particles + 5 fogs + lighting + camera + pack_icon
 *
 * Works natively on Windows, Linux, and macOS under both Node 24+ and Bun.
 */
import { spawnSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const SCRIPT_DIR = path.dirname(fileURLToPath(import.meta.url));
const REPO_ROOT = path.resolve(SCRIPT_DIR, '..', '..');

function resolvePythonBin(): string {
  const candidates = process.platform === 'win32' ? ['python', 'python3', 'py'] : ['python3', 'python'];
  for (const bin of candidates) {
    const probe = spawnSync(bin, ['--version'], { stdio: 'ignore', shell: false });
    if (probe.status === 0) {
      return bin;
    }
  }
  throw new Error('No Python 3 interpreter found in PATH (tried python, python3, py)');
}

interface StageSpec {
  readonly name: string;
  readonly script: string;
}

const STAGES: readonly StageSpec[] = [
  { name: 'upstream-fetch', script: 'tools/asset-pipeline/fetch_spd_assets.py' },
  { name: 'i18n-locales', script: 'tools/asset-pipeline/build_i18n.py' },
  { name: 'blocks-3d', script: 'tools/asset-pipeline/build_blocks_3d.py' },
  { name: 'entities-25d', script: 'tools/asset-pipeline/extrude_25d.py' },
  { name: 'audio-full', script: 'tools/asset-pipeline/convert_audio.py' },
  { name: 'ui-fx-fogs-cam', script: 'tools/asset-pipeline/build_ui_textures.py' },
];

function main(): void {
  const skipFetch = process.argv.includes('--skip-fetch');
  const pythonBin = resolvePythonBin();
  const startedAll = Date.now();
  console.log(`[build_all] Using Python interpreter: ${pythonBin}`);

  for (const stage of STAGES) {
    if (skipFetch && stage.name === 'upstream-fetch') {
      console.log('[build_all] Skipping upstream-fetch (--skip-fetch)');
      continue;
    }
    const scriptAbs = path.join(REPO_ROOT, stage.script);
    if (!fs.existsSync(scriptAbs)) {
      console.error(`[build_all] Missing pipeline stage script: ${stage.script}`);
      process.exit(1);
    }
    const t0 = Date.now();
    console.log(`[build_all] >>> Running stage '${stage.name}' (${stage.script})...`);
    const res = spawnSync(pythonBin, ['-W', 'error', scriptAbs], {
      cwd: REPO_ROOT,
      stdio: 'inherit',
      shell: false,
      env: { ...process.env, PYTHONUTF8: '1' },
    });
    if (res.error) {
      console.error(`[build_all] Stage '${stage.name}' failed to spawn: ${res.error.message}`);
      process.exit(1);
    }
    if (res.status !== 0) {
      console.error(`[build_all] Stage '${stage.name}' exited with status ${res.status ?? 1}`);
      process.exit(res.status ?? 1);
    }
    console.log(`[build_all] <<< Stage '${stage.name}' OK (${((Date.now() - t0) / 1000).toFixed(2)}s)`);
  }

  console.log(`[build_all] All ${STAGES.length} asset stages completed in ${((Date.now() - startedAll) / 1000).toFixed(2)}s.`);
}

main();
