#!/usr/bin/env node
/**
 * Cross-platform (Windows PowerShell / Linux / macOS) script runner for ModTest.
 * Replaces POSIX-only `sh -c` and works with either Bun or Node 24+ natively.
 */
import { spawnSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const REPO_ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const IS_WIN = process.platform === 'win32';

function hasBinary(cmd) {
  const res = spawnSync(cmd, ['--version'], { stdio: 'ignore', shell: false });
  return res.status === 0;
}

function run(bin, args, opts = {}) {
  const res = spawnSync(bin, args, {
    cwd: REPO_ROOT,
    stdio: 'inherit',
    shell: false,
    ...opts,
  });
  if (res.error) {
    console.error(`[run-scripts] Failed to execute ${bin}: ${res.error.message}`);
    process.exit(1);
  }
  if (res.status !== 0) {
    process.exit(res.status ?? 1);
  }
}

function runNodeTool(jsRelPath, args) {
  const full = path.join(REPO_ROOT, jsRelPath);
  run(process.execPath, [full, ...args]);
}

function collectTestFiles(dir) {
  const out = [];
  if (!fs.existsSync(dir)) return out;
  for (const ent of fs.readdirSync(dir, { withFileTypes: true })) {
    const full = path.join(dir, ent.name);
    if (ent.isDirectory()) out.push(...collectTestFiles(full));
    else if (ent.isFile() && ent.name.endsWith('.test.ts')) out.push(full);
  }
  return out.sort();
}

function runTsScript(relPath, extraArgs = []) {
  const full = path.join(REPO_ROOT, relPath);
  if (!fs.existsSync(full)) {
    console.error(`[run-scripts] Missing script: ${relPath}`);
    process.exit(1);
  }
  if (hasBinary('bun')) {
    run('bun', [full, ...extraArgs]);
  } else {
    run(process.execPath, ['--experimental-transform-types', '--disable-warning=ExperimentalWarning', full, ...extraArgs]);
  }
}

const cmd = process.argv[2];
const extra = process.argv.slice(3);

if (cmd === 'build') {
  const packagesDir = path.join(REPO_ROOT, 'packages');
  if (fs.existsSync(packagesDir)) {
    for (const pkg of fs.readdirSync(packagesDir).sort()) {
      const cfg = path.join(packagesDir, pkg, 'tsconfig.json');
      if (fs.existsSync(cfg)) {
        runNodeTool('node_modules/typescript/bin/tsc', ['--noEmit', '-p', cfg]);
      }
    }
  }
  // Typecheck E2E harness too
  const e2eTs = path.join(REPO_ROOT, 'tests', 'e2e', 'harness', 'index.ts');
  if (fs.existsSync(e2eTs)) {
    runNodeTool('node_modules/typescript/bin/tsc', [
      '--noEmit',
      '--target', 'ES2022',
      '--module', 'ESNext',
      '--moduleResolution', 'bundler',
      '--lib', 'ES2022',
      '--strict',
      '--skipLibCheck',
      '--allowImportingTsExtensions',
      '--resolveJsonModule',
      e2eTs,
    ]);
  }

  // Typecheck tools & live probe
  const extraTsTargets = [
    path.join(REPO_ROOT, 'tools', 'live-probe', 'probe_main.ts'),
    path.join(REPO_ROOT, 'tools', 'validate-pack.ts'),
    path.join(REPO_ROOT, 'tools', 'package-addon.ts'),
    path.join(REPO_ROOT, 'tools', 'asset-pipeline', 'build_all.ts'),
  ].filter((p) => fs.existsSync(p));
  if (extraTsTargets.length > 0) {
    runNodeTool('node_modules/typescript/bin/tsc', [
      '--noEmit',
      '--target', 'ES2022',
      '--module', 'ESNext',
      '--moduleResolution', 'bundler',
      '--lib', 'ES2022',
      '--strict',
      '--skipLibCheck',
      '--allowImportingTsExtensions',
      '--resolveJsonModule',
      ...extraTsTargets,
    ]);
  }

  // Bundle BP script: prefer packages/bedrock-adapter/src/main.ts, else tools/live-probe/probe_main.ts
  const adapterEntry = path.join(REPO_ROOT, 'packages', 'bedrock-adapter', 'src', 'main.ts');
  const probeEntry = path.join(REPO_ROOT, 'tools', 'live-probe', 'probe_main.ts');
  const entry = fs.existsSync(adapterEntry) ? adapterEntry : fs.existsSync(probeEntry) ? probeEntry : null;
  if (entry) {
    runNodeTool('node_modules/esbuild/bin/esbuild', [
      entry,
      '--bundle',
      '--minify',
      '--format=esm',
      '--platform=neutral',
      '--main-fields=module,main',
      '--target=es2022',
      '--external:@minecraft/server',
      '--external:@minecraft/server-ui',
      '--external:@minecraft/server-graphics',
      '--outfile=packs/behavior_pack/scripts/main.js',
    ]);
  }
} else if (cmd === 'test:unit') {
  const packagesDir = path.join(REPO_ROOT, 'packages');
  const testDirs = [];
  const testFiles = [];
  if (fs.existsSync(packagesDir)) {
    for (const pkg of fs.readdirSync(packagesDir).sort()) {
      const d = path.join(packagesDir, pkg, 'tests');
      if (fs.existsSync(d)) {
        testDirs.push(d);
        testFiles.push(...collectTestFiles(d));
      }
    }
  }
  if (testFiles.length === 0) {
    console.error('[run-scripts] No unit test files found under packages/*/tests');
    process.exit(1);
  }
  if (hasBinary('bun')) {
    run('bun', ['test', ...testDirs, ...extra]);
  } else {
    const shimUrl = pathToFileURL(path.join(REPO_ROOT, 'tools', 'bun-test-node-shim.mjs')).href;
    run(process.execPath, [
      '--experimental-transform-types',
      '--disable-warning=ExperimentalWarning',
      '--import',
      shimUrl,
      '--test',
      ...testFiles,
      ...extra,
    ]);
  }
} else if (cmd === 'test:e2e') {
  const e2eDir = path.join(REPO_ROOT, 'tests', 'e2e');
  const testFiles = collectTestFiles(e2eDir);
  if (hasBinary('bun')) {
    run('bun', ['test', e2eDir, ...extra]);
  } else if (testFiles.length === 0) {
    console.log('[run-scripts] No tests/e2e/**/*.test.ts suites yet (harness only).');
  } else {
    const shimUrl = pathToFileURL(path.join(REPO_ROOT, 'tools', 'bun-test-node-shim.mjs')).href;
    run(process.execPath, [
      '--experimental-transform-types',
      '--disable-warning=ExperimentalWarning',
      '--import',
      shimUrl,
      '--test',
      ...testFiles,
      ...extra,
    ]);
  }
} else if (cmd === 'assets') {
  runTsScript('tools/asset-pipeline/build_all.ts', extra);
} else if (cmd === 'validate') {
  runTsScript('tools/validate-pack.ts', extra);
} else if (cmd === 'pack') {
  runTsScript('tools/package-addon.ts', extra);
} else {
  console.error(`Unknown command: ${cmd}`);
  process.exit(1);
}
