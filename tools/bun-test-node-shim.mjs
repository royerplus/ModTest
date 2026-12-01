/**
 * Lightweight Node 24 loader hook that bridges `import { describe, expect, test, ... } from 'bun:test'`
 * to `node:test` + `node:assert/strict` so all unit tests run natively on Windows/Linux/macOS
 * with Node 24 even when Bun is not installed (while remaining 100% native under `bun test`).
 */
import { registerHooks } from 'node:module';
import { pathToFileURL } from 'node:url';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const SHIM_DIR = path.dirname(fileURLToPath(import.meta.url));
const IMPL_URL = pathToFileURL(path.join(SHIM_DIR, 'bun-test-node-impl.mjs')).href;

registerHooks({
  resolve(specifier, context, nextResolve) {
    if (specifier === 'bun:test') {
      return { url: IMPL_URL, shortCircuit: true };
    }
    return nextResolve(specifier, context);
  },
});
