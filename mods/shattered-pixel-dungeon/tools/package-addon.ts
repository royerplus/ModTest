#!/usr/bin/env node
/**
 * Pure Node.js/TypeScript Deterministic `.mcpack` & `.mcaddon` Release Packager (`npm run pack`).
 *
 * ZERO external `zip` binary dependencies (works identically on Windows, Linux, and macOS).
 * Produces byte-deterministic ZIP archives (sorted POSIX paths, fixed DOS timestamp 2026-01-01):
 *   - dist/SPD_BP.mcpack
 *   - dist/SPD_RP.mcpack
 *   - dist/ShatteredPixelDungeon_Bedrock.mcaddon  (contains SPD_BP.mcpack + SPD_RP.mcpack)
 *
 * Self-verifies every generated archive via `testZipIntegrity` and `inspectMcaddonArchive`.
 */
import crypto from 'node:crypto';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import zlib from 'node:zlib';
import {
  inspectMcaddonArchive,
  listFilesRecursive,
  testZipIntegrity,
} from '../tests/e2e/harness/pack-inspector.ts';

const REPO_ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const BP_DIR = path.join(REPO_ROOT, 'packs', 'behavior_pack');
const RP_DIR = path.join(REPO_ROOT, 'packs', 'resource_pack');
const DIST_DIR = path.join(REPO_ROOT, 'dist');

// Fixed deterministic DOS timestamp: 2026-01-01 00:00:00
const FIXED_DOS_TIME = 0x0000;
const FIXED_DOS_DATE = ((2026 - 1980) << 9) | (1 << 5) | 1;

// Extensions already compressed (STORE method 0 for faster mobile import & smaller overhead)
const STORE_EXTS = new Set(['.ogg', '.png', '.mcpack', '.zip', '.jpg', '.jpeg']);

const CRC32_TABLE = (() => {
  const table = new Uint32Array(256);
  for (let i = 0; i < 256; i++) {
    let c = i;
    for (let k = 0; k < 8; k++) {
      c = (c & 1) !== 0 ? 0xedb88320 ^ (c >>> 1) : c >>> 1;
    }
    table[i] = c >>> 0;
  }
  return table;
})();

function crc32(buf: Uint8Array): number {
  let c = 0xffffffff;
  for (let i = 0; i < buf.length; i++) {
    c = CRC32_TABLE[(c ^ buf[i]!) & 0xff]! ^ (c >>> 8);
  }
  return (c ^ 0xffffffff) >>> 0;
}

interface ZipInputEntry {
  readonly name: string;
  readonly data: Buffer;
  readonly storeOnly?: boolean;
}

function buildDeterministicZip(entries: readonly ZipInputEntry[]): Buffer {
  const sorted = [...entries].sort((a, b) => (a.name < b.name ? -1 : a.name > b.name ? 1 : 0));
  const localParts: Buffer[] = [];
  const centralParts: Buffer[] = [];
  let offset = 0;

  for (const entry of sorted) {
    const nameBuf = Buffer.from(entry.name.replace(/\\/g, '/'), 'utf8');
    const raw = entry.data;
    const checksum = crc32(raw);
    const ext = path.extname(entry.name).toLowerCase();
    const shouldStore = entry.storeOnly === true || STORE_EXTS.has(ext) || raw.length < 32;

    let method = 0;
    let payload: Buffer = raw;
    if (!shouldStore) {
      const deflated = zlib.deflateRawSync(raw, { level: 9 });
      if (deflated.length < raw.length) {
        method = 8;
        payload = deflated;
      }
    }

    // Local file header (30 bytes + filename)
    const lh = Buffer.alloc(30);
    lh.writeUInt32LE(0x04034b50, 0);
    lh.writeUInt16LE(20, 4); // version needed: 2.0
    lh.writeUInt16LE(0x0800, 6); // UTF-8 filename flag
    lh.writeUInt16LE(method, 8);
    lh.writeUInt16LE(FIXED_DOS_TIME, 10);
    lh.writeUInt16LE(FIXED_DOS_DATE, 12);
    lh.writeUInt32LE(checksum, 14);
    lh.writeUInt32LE(payload.length, 18);
    lh.writeUInt32LE(raw.length, 22);
    lh.writeUInt16LE(nameBuf.length, 26);
    lh.writeUInt16LE(0, 28);

    localParts.push(lh, nameBuf, payload);

    // Central directory header (46 bytes + filename)
    const ch = Buffer.alloc(46);
    ch.writeUInt32LE(0x02014b50, 0);
    ch.writeUInt16LE(20, 4); // version made by
    ch.writeUInt16LE(20, 6); // version needed
    ch.writeUInt16LE(0x0800, 8); // UTF-8 flag
    ch.writeUInt16LE(method, 10);
    ch.writeUInt16LE(FIXED_DOS_TIME, 12);
    ch.writeUInt16LE(FIXED_DOS_DATE, 14);
    ch.writeUInt32LE(checksum, 16);
    ch.writeUInt32LE(payload.length, 20);
    ch.writeUInt32LE(raw.length, 24);
    ch.writeUInt16LE(nameBuf.length, 28);
    ch.writeUInt16LE(0, 30); // extra len
    ch.writeUInt16LE(0, 32); // comment len
    ch.writeUInt16LE(0, 34); // disk start
    ch.writeUInt16LE(0, 36); // internal attrs
    ch.writeUInt32LE(0, 38); // external attrs
    ch.writeUInt32LE(offset, 42);

    centralParts.push(ch, nameBuf);
    offset += lh.length + nameBuf.length + payload.length;
  }

  const centralDir = Buffer.concat(centralParts);
  const eocd = Buffer.alloc(22);
  eocd.writeUInt32LE(0x06054b50, 0);
  eocd.writeUInt16LE(0, 4);
  eocd.writeUInt16LE(0, 6);
  eocd.writeUInt16LE(sorted.length, 8);
  eocd.writeUInt16LE(sorted.length, 10);
  eocd.writeUInt32LE(centralDir.length, 12);
  eocd.writeUInt32LE(offset, 16);
  eocd.writeUInt16LE(0, 20);

  return Buffer.concat([...localParts, centralDir, eocd]);
}

function packDirectoryToZip(srcDir: string, outPath: string): Buffer {
  const relFiles = listFilesRecursive(srcDir);
  const entries: ZipInputEntry[] = relFiles.map((rel) => ({
    name: rel,
    data: fs.readFileSync(path.join(srcDir, rel)),
  }));
  const zipBuf = buildDeterministicZip(entries);
  fs.mkdirSync(path.dirname(outPath), { recursive: true });
  fs.writeFileSync(outPath, zipBuf);
  return zipBuf;
}

function sha256Hex(buf: Buffer): string {
  return crypto.createHash('sha256').update(buf).digest('hex');
}

function main(): void {
  if (!fs.existsSync(path.join(BP_DIR, 'manifest.json')) || !fs.existsSync(path.join(RP_DIR, 'manifest.json'))) {
    console.error('[package-addon] Missing BP or RP manifest.json under packs/');
    process.exit(1);
  }

  fs.mkdirSync(DIST_DIR, { recursive: true });
  const bpOut = path.join(DIST_DIR, 'SPD_BP.mcpack');
  const rpOut = path.join(DIST_DIR, 'SPD_RP.mcpack');
  const addonOut = path.join(DIST_DIR, 'ShatteredPixelDungeon_Bedrock.mcaddon');

  const bpBuf = packDirectoryToZip(BP_DIR, bpOut);
  const rpBuf = packDirectoryToZip(RP_DIR, rpOut);

  const addonBuf = buildDeterministicZip([
    { name: 'SPD_BP.mcpack', data: bpBuf, storeOnly: true },
    { name: 'SPD_RP.mcpack', data: rpBuf, storeOnly: true },
  ]);
  fs.writeFileSync(addonOut, addonBuf);

  // Self-verify all 3 ZIP archives via pack-inspector.ts
  for (const [label, filePath, buf] of [
    ['SPD_BP.mcpack', bpOut, bpBuf],
    ['SPD_RP.mcpack', rpOut, rpBuf],
    ['ShatteredPixelDungeon_Bedrock.mcaddon', addonOut, addonBuf],
  ] as const) {
    const integrity = testZipIntegrity(filePath);
    if (!integrity.ok) {
      console.error(`[package-addon] Archive integrity FAILED for ${label}: ${integrity.stderr}`);
      process.exit(1);
    }
    const mb = (buf.length / (1024 * 1024)).toFixed(2);
    console.log(`[package-addon] ${label}: ${mb} MiB | sha256=${sha256Hex(buf).slice(0, 16)}...`);
  }

  const report = inspectMcaddonArchive(addonOut);
  if (!report.ok || !report.bpPack || !report.rpPack) {
    console.error('[package-addon] inspectMcaddonArchive FAILED:', report.errors);
    process.exit(1);
  }
  console.log(
    `[package-addon] PASS — Verified .mcaddon (${report.layout}): BP=${report.bpPack.entries.length} files, RP=${report.rpPack.entries.length} files.`,
  );
}

main();
