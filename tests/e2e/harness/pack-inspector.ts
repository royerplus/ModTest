import * as fs from 'node:fs';
import * as os from 'node:os';
import * as path from 'node:path';
import * as zlib from 'node:zlib';

// ============================================================================
// 1. JSONC Parser & Filesystem Utilities (ZERO node_modules dependencies)
// ============================================================================

/**
 * Strips // line comments, /* block comments * /, and trailing commas outside
 * double-quoted string literals, then parses via JSON.parse. Throws SyntaxError
 * on genuinely malformed JSON or unterminated comments.
 */
export function parseJsonc(text: string): unknown {
  const input = text.charCodeAt(0) === 0xfeff ? text.slice(1) : text;
  const noComments: string[] = [];
  let inString = false;
  let i = 0;
  const n = input.length;

  while (i < n) {
    const ch = input[i]!;
    const next = i + 1 < n ? input[i + 1] : '';

    if (inString) {
      noComments.push(ch);
      if (ch === '\\' && i + 1 < n) {
        noComments.push(input[i + 1]!);
        i += 2;
        continue;
      }
      if (ch === '"') {
        inString = false;
      }
      i++;
      continue;
    }

    if (ch === '"') {
      inString = true;
      noComments.push(ch);
      i++;
      continue;
    }

    if (ch === '/' && next === '/') {
      i += 2;
      while (i < n && input[i] !== '\n' && input[i] !== '\r') {
        i++;
      }
      continue;
    }

    if (ch === '/' && next === '*') {
      i += 2;
      let closed = false;
      let hadNewline = false;
      while (i < n) {
        if (input[i] === '*' && i + 1 < n && input[i + 1] === '/') {
          i += 2;
          closed = true;
          break;
        }
        if (input[i] === '\n') {
          noComments.push('\n');
          hadNewline = true;
        }
        i++;
      }
      if (!closed) {
        throw new SyntaxError('Unterminated block comment in JSONC');
      }
      if (!hadNewline) {
        noComments.push(' ');
      }
      continue;
    }

    noComments.push(ch);
    i++;
  }

  // Strip genuine trailing commas before '}' or ']' outside string literals.
  const stripped = noComments.join('');
  const out: string[] = [];
  inString = false;
  let lastNonWs = '';
  for (let j = 0; j < stripped.length; j++) {
    const ch = stripped[j]!;
    if (inString) {
      out.push(ch);
      if (ch === '\\' && j + 1 < stripped.length) {
        out.push(stripped[j + 1]!);
        j++;
        continue;
      }
      if (ch === '"') {
        inString = false;
        lastNonWs = '"';
      }
      continue;
    }

    if (ch === '"') {
      inString = true;
      out.push(ch);
      continue;
    }

    if (ch === ',') {
      let k = j + 1;
      while (k < stripped.length && /\s/.test(stripped[k]!)) {
        k++;
      }
      const isTrailing =
        k < stripped.length &&
        (stripped[k] === '}' || stripped[k] === ']') &&
        lastNonWs !== '' &&
        lastNonWs !== '[' &&
        lastNonWs !== '{' &&
        lastNonWs !== ',';
      if (isTrailing) {
        continue;
      }
    }

    out.push(ch);
    if (!/\s/.test(ch)) {
      lastNonWs = ch;
    }
  }

  return JSON.parse(out.join(''));
}

export function readJsoncFile<T = unknown>(absPath: string): T {
  const raw = fs.readFileSync(absPath, 'utf8');
  return parseJsonc(raw) as T;
}

/**
 * Recursively lists all files under `dirAbs`, returning sorted POSIX relative paths.
 */
export function listFilesRecursive(dirAbs: string): string[] {
  const results: string[] = [];
  const walk = (currentAbs: string, relPrefix: string): void => {
    const entries = fs.readdirSync(currentAbs, { withFileTypes: true });
    for (const entry of entries) {
      const nextAbs = path.join(currentAbs, entry.name);
      const nextRel = relPrefix ? `${relPrefix}/${entry.name}` : entry.name;
      if (entry.isDirectory()) {
        walk(nextAbs, nextRel);
      } else if (entry.isFile()) {
        results.push(nextRel);
      }
    }
  };
  walk(dirAbs, '');
  results.sort();
  return results;
}

// ============================================================================
// 2. Info-ZIP Archive Helpers (`unzip` CLI via Bun.spawnSync)
// ============================================================================

/**
 * Escapes Info-ZIP glob metacharacters (`[`, `]`, `*`, `?`, `\`) in an entry path.
 */
export function escapeUnzipGlob(entryPath: string): string {
  return entryPath.replace(/([[\]*?\\])/g, '\\$1');
}

interface ParsedZipEntry {
  name: string;
  compressionMethod: number;
  crc32: number;
  compressedSize: number;
  uncompressedSize: number;
  localHeaderOffset: number;
}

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

function computeCrc32(buf: Uint8Array): number {
  let crc = 0xffffffff;
  for (let i = 0; i < buf.length; i++) {
    crc = CRC32_TABLE[(crc ^ buf[i]!) & 0xff]! ^ (crc >>> 8);
  }
  return (crc ^ 0xffffffff) >>> 0;
}

function parseZipCentralDirectory(buf: Buffer): ParsedZipEntry[] {
  // Locate End of Central Directory (EOCD) signature 0x06054b50
  const minEocd = Math.max(0, buf.length - 65557);
  let eocdOffset = -1;
  for (let i = buf.length - 22; i >= minEocd; i--) {
    if (buf.readUInt32LE(i) === 0x06054b50) {
      eocdOffset = i;
      break;
    }
  }
  if (eocdOffset < 0) {
    throw new Error('Invalid ZIP archive: EOCD signature not found');
  }

  const totalEntries = buf.readUInt16LE(eocdOffset + 10);
  const cdSize = buf.readUInt32LE(eocdOffset + 12);
  const cdOffset = buf.readUInt32LE(eocdOffset + 16);
  if (cdOffset + cdSize > buf.length) {
    throw new Error('Invalid ZIP archive: central directory out of bounds');
  }

  const entries: ParsedZipEntry[] = [];
  let cursor = cdOffset;
  for (let i = 0; i < totalEntries; i++) {
    if (cursor + 46 > buf.length || buf.readUInt32LE(cursor) !== 0x02014b50) {
      throw new Error(`Invalid ZIP central directory header at offset ${cursor}`);
    }
    const compressionMethod = buf.readUInt16LE(cursor + 10);
    const crc32 = buf.readUInt32LE(cursor + 16);
    const compressedSize = buf.readUInt32LE(cursor + 20);
    const uncompressedSize = buf.readUInt32LE(cursor + 24);
    const nameLen = buf.readUInt16LE(cursor + 28);
    const extraLen = buf.readUInt16LE(cursor + 30);
    const commentLen = buf.readUInt16LE(cursor + 32);
    const localHeaderOffset = buf.readUInt32LE(cursor + 42);
    const name = buf.subarray(cursor + 46, cursor + 46 + nameLen).toString('utf8');
    entries.push({
      name,
      compressionMethod,
      crc32,
      compressedSize,
      uncompressedSize,
      localHeaderOffset,
    });
    cursor += 46 + nameLen + extraLen + commentLen;
  }
  return entries;
}

function extractZipEntryData(buf: Buffer, entry: ParsedZipEntry): Uint8Array {
  const lh = entry.localHeaderOffset;
  if (lh + 30 > buf.length || buf.readUInt32LE(lh) !== 0x04034b50) {
    throw new Error(`Invalid ZIP local file header for '${entry.name}'`);
  }
  const nameLen = buf.readUInt16LE(lh + 26);
  const extraLen = buf.readUInt16LE(lh + 28);
  const dataStart = lh + 30 + nameLen + extraLen;
  const dataEnd = dataStart + entry.compressedSize;
  if (dataEnd > buf.length) {
    throw new Error(`Truncated ZIP entry '${entry.name}'`);
  }
  const raw = buf.subarray(dataStart, dataEnd);
  let out: Uint8Array;
  if (entry.compressionMethod === 0) {
    out = new Uint8Array(raw.length);
    out.set(raw);
  } else if (entry.compressionMethod === 8) {
    const inflated = zlib.inflateRawSync(raw);
    out = new Uint8Array(inflated.length);
    out.set(inflated);
  } else {
    throw new Error(`Unsupported ZIP compression method ${entry.compressionMethod} for '${entry.name}'`);
  }
  if (out.length !== entry.uncompressedSize) {
    throw new Error(
      `ZIP size mismatch for '${entry.name}': got ${out.length}, expected ${entry.uncompressedSize}`,
    );
  }
  const actualCrc = computeCrc32(out);
  if (actualCrc !== entry.crc32) {
    throw new Error(
      `ZIP CRC-32 mismatch for '${entry.name}': got 0x${actualCrc.toString(16)}, expected 0x${entry.crc32.toString(16)}`,
    );
  }
  return out;
}

export function testZipIntegrity(zipPath: string): { ok: boolean; stderr: string } {
  try {
    const buf = fs.readFileSync(zipPath);
    const entries = parseZipCentralDirectory(buf);
    for (const entry of entries) {
      extractZipEntryData(buf, entry);
    }
    return { ok: true, stderr: '' };
  } catch (err) {
    return { ok: false, stderr: err instanceof Error ? err.message : String(err) };
  }
}

export function listZipEntries(zipPath: string): string[] {
  const buf = fs.readFileSync(zipPath);
  return parseZipCentralDirectory(buf).map((e) => e.name);
}

export function readZipEntryBuffer(zipPath: string, entryPath: string): Uint8Array {
  const buf = fs.readFileSync(zipPath);
  const entries = parseZipCentralDirectory(buf);
  const target = entries.find((e) => e.name === entryPath);
  if (!target) {
    throw new Error(`ZIP entry '${entryPath}' not found in '${zipPath}'`);
  }
  return extractZipEntryData(buf, target);
}

export function readZipEntryText(zipPath: string, entryPath: string): string {
  return Buffer.from(readZipEntryBuffer(zipPath, entryPath)).toString('utf8');
}

/**
 * Extracts a nested `.mcpack` inside a `.mcaddon` to a temporary directory,
 * invokes `fn(extractedZipPath)`, and ALWAYS removes the temp directory in `finally`.
 */
export function inspectNestedMcpack<T>(
  mcaddonPath: string,
  mcpackEntry: string,
  fn: (extractedZipPath: string) => T,
): T {
  const tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), 'spd-e2e-zip-'));
  try {
    const rawBytes = readZipEntryBuffer(mcaddonPath, mcpackEntry);
    const safeName = path.basename(mcpackEntry).replace(/[^a-zA-Z0-9._-]/g, '_') || 'nested.mcpack';
    const extractedPath = path.join(tmpDir, safeName);
    fs.writeFileSync(extractedPath, rawBytes);
    return fn(extractedPath);
  } finally {
    fs.rmSync(tmpDir, { recursive: true, force: true });
  }
}

export interface InspectedSubPack {
  readonly name: string;
  readonly kind: 'bp' | 'rp' | 'unknown';
  readonly source: 'mcpack' | 'dir';
  readonly entryPrefix: string;
  readonly integrityOk: boolean;
  readonly entries: readonly string[];
  readonly manifest: unknown | null;
  readonly manifestError?: string;
}

export interface McaddonInspectionReport {
  readonly ok: boolean;
  readonly integrityOk: boolean;
  readonly layout: 'nested_mcpack' | 'unpacked_dirs' | 'mixed' | 'unknown';
  readonly entries: readonly string[];
  readonly nestedMcpacks: readonly string[];
  readonly packs: readonly InspectedSubPack[];
  readonly bpPack?: InspectedSubPack;
  readonly rpPack?: InspectedSubPack;
  readonly errors: readonly string[];
}

function classifyManifestKind(manifest: unknown): 'bp' | 'rp' | 'unknown' {
  if (!manifest || typeof manifest !== 'object') return 'unknown';
  const modules = (manifest as { modules?: unknown }).modules;
  if (!Array.isArray(modules)) return 'unknown';
  const types = new Set(
    modules
      .map((m) => (m && typeof m === 'object' ? (m as { type?: unknown }).type : null))
      .filter((t): t is string => typeof t === 'string'),
  );
  if (types.has('data') || types.has('script')) return 'bp';
  if (types.has('resources')) return 'rp';
  return 'unknown';
}

/**
 * Inspects a `.mcaddon` archive supporting BOTH nested `.mcpack` entries AND
 * unpacked top-level BP/RP directories.
 */
export function inspectMcaddonArchive(mcaddonPath: string): McaddonInspectionReport {
  const errors: string[] = [];
  const integrity = testZipIntegrity(mcaddonPath);
  if (!integrity.ok) {
    return {
      ok: false,
      integrityOk: false,
      layout: 'unknown',
      entries: [],
      nestedMcpacks: [],
      packs: [],
      errors: [`Archive integrity check failed: ${integrity.stderr || 'unzip -tqq returned non-zero'}`],
    };
  }

  const entries = listZipEntries(mcaddonPath);
  const nestedMcpacks = entries.filter((e) => !e.endsWith('/') && e.toLowerCase().endsWith('.mcpack'));
  const directManifestEntries = entries.filter(
    (e) => !e.endsWith('/') && (e === 'manifest.json' || e.endsWith('/manifest.json')),
  );

  const packs: InspectedSubPack[] = [];

  for (const mcpackEntry of nestedMcpacks) {
    const sub = inspectNestedMcpack<InspectedSubPack>(mcaddonPath, mcpackEntry, (extractedPath) => {
      const subIntegrity = testZipIntegrity(extractedPath);
      if (!subIntegrity.ok) {
        errors.push(`Nested mcpack '${mcpackEntry}' failed integrity test: ${subIntegrity.stderr}`);
        return {
          name: mcpackEntry,
          kind: 'unknown',
          source: 'mcpack',
          entryPrefix: '',
          integrityOk: false,
          entries: [],
          manifest: null,
          manifestError: subIntegrity.stderr,
        };
      }
      const subEntries = listZipEntries(extractedPath);
      const manifestEntry =
        subEntries.find((e) => e === 'manifest.json') ??
        subEntries.find((e) => e.endsWith('/manifest.json'));
      let manifest: unknown = null;
      let manifestError: string | undefined;
      let prefix = '';
      if (manifestEntry) {
        prefix = manifestEntry === 'manifest.json' ? '' : manifestEntry.slice(0, -'manifest.json'.length);
        try {
          manifest = parseJsonc(readZipEntryText(extractedPath, manifestEntry));
        } catch (err) {
          manifestError = err instanceof Error ? err.message : String(err);
          errors.push(`Invalid manifest in '${mcpackEntry}': ${manifestError}`);
        }
      } else {
        manifestError = 'Missing manifest.json';
        errors.push(`Nested mcpack '${mcpackEntry}' is missing manifest.json`);
      }

      return {
        name: mcpackEntry,
        kind: classifyManifestKind(manifest),
        source: 'mcpack',
        entryPrefix: prefix,
        integrityOk: true,
        entries: subEntries,
        manifest,
        manifestError,
      };
    });
    packs.push(sub);
  }

  for (const manifestEntry of directManifestEntries) {
    const prefix = manifestEntry === 'manifest.json' ? '' : manifestEntry.slice(0, -'manifest.json'.length);
    const dirName = prefix ? prefix.replace(/\/$/, '') : '.';
    const subEntries = entries
      .filter((e) => e.startsWith(prefix) && !e.endsWith('/'))
      .map((e) => e.slice(prefix.length));
    let manifest: unknown = null;
    let manifestError: string | undefined;
    try {
      manifest = parseJsonc(readZipEntryText(mcaddonPath, manifestEntry));
    } catch (err) {
      manifestError = err instanceof Error ? err.message : String(err);
      errors.push(`Invalid manifest at '${manifestEntry}': ${manifestError}`);
    }
    packs.push({
      name: dirName,
      kind: classifyManifestKind(manifest),
      source: 'dir',
      entryPrefix: prefix,
      integrityOk: true,
      entries: subEntries,
      manifest,
      manifestError,
    });
  }

  const hasMcpack = nestedMcpacks.length > 0;
  const hasDirs = directManifestEntries.length > 0;
  const layout: McaddonInspectionReport['layout'] =
    hasMcpack && hasDirs ? 'mixed' : hasMcpack ? 'nested_mcpack' : hasDirs ? 'unpacked_dirs' : 'unknown';

  const bpPack = packs.find((p) => p.kind === 'bp');
  const rpPack = packs.find((p) => p.kind === 'rp');
  if (!bpPack) errors.push('No Behavior Pack (BP) detected inside .mcaddon');
  if (!rpPack) errors.push('No Resource Pack (RP) detected inside .mcaddon');

  return {
    ok: errors.length === 0,
    integrityOk: true,
    layout,
    entries,
    nestedMcpacks,
    packs,
    bpPack,
    rpPack,
    errors,
  };
}

// ============================================================================
// 3. Binary Audio Header Parsers (.ogg Vorbis & .wav PCM; strict MP3/Opus reject)
// ============================================================================

function readAscii(buf: Uint8Array, offset: number, length: number): string {
  if (offset < 0 || offset + length > buf.byteLength) return '';
  let s = '';
  for (let i = 0; i < length; i++) {
    s += String.fromCharCode(buf[offset + i]!);
  }
  return s;
}

export interface OggVorbisHeader {
  readonly format: 'ogg';
  readonly channels: number;
  readonly sampleRate: number;
  readonly vorbisVersion: number;
  readonly bitrateMax: number;
  readonly bitrateNominal: number;
  readonly bitrateMin: number;
  readonly pageSegments: number;
  readonly framingBit: number;
}

export type OggParseResult =
  | { readonly valid: true; readonly header: OggVorbisHeader }
  | { readonly valid: false; readonly reason: string };

/**
 * Parses an Ogg Vorbis I identification header (RFC 3533 + Vorbis I spec).
 * Uses `new DataView(buf.buffer, buf.byteOffset, buf.byteLength)` and computes
 * `pktOffset = 27 + buf[26]`. Explicitly rejects Ogg Opus (`OpusHead`).
 */
export function parseOggVorbisHeader(buf: Uint8Array): OggParseResult {
  if (buf.byteLength < 28) {
    return { valid: false, reason: `OGG buffer too small (${buf.byteLength} bytes; need >= 58)` };
  }
  if (readAscii(buf, 0, 4) !== 'OggS') {
    return { valid: false, reason: 'Missing OggS capture pattern' };
  }
  if (buf[4] !== 0x00) {
    return { valid: false, reason: `Unsupported Ogg stream_structure_version: ${buf[4]}` };
  }
  if ((buf[5]! & 0x02) === 0) {
    return { valid: false, reason: 'First Ogg page missing BOS (0x02) header_type_flag' };
  }

  const pageSegments = buf[26]!;
  if (pageSegments < 1) {
    return { valid: false, reason: 'Ogg page_segments must be >= 1' };
  }
  const pktOffset = 27 + pageSegments;
  if (buf.byteLength >= pktOffset + 8 && readAscii(buf, pktOffset, 8) === 'OpusHead') {
    return { valid: false, reason: 'Ogg Opus (OpusHead) is rejected; Bedrock requires Ogg Vorbis' };
  }
  if (buf.byteLength < 58 || buf.byteLength < pktOffset + 30) {
    return {
      valid: false,
      reason: `Truncated Ogg Vorbis identification packet (need >= ${Math.max(58, pktOffset + 30)} bytes, got ${buf.byteLength})`,
    };
  }
  if (buf[pktOffset] !== 0x01 || readAscii(buf, pktOffset + 1, 6) !== 'vorbis') {
    return { valid: false, reason: 'Missing \\x01vorbis identification header' };
  }

  const view = new DataView(buf.buffer, buf.byteOffset, buf.byteLength);
  const vorbisVersion = view.getUint32(pktOffset + 7, true);
  if (vorbisVersion !== 0) {
    return { valid: false, reason: `Invalid vorbis_version: ${vorbisVersion} (expected 0)` };
  }

  const channels = buf[pktOffset + 11]!;
  if (channels < 1) {
    return { valid: false, reason: `Invalid Vorbis channel count: ${channels}` };
  }
  const sampleRate = view.getUint32(pktOffset + 12, true);
  if (sampleRate === 0) {
    return { valid: false, reason: 'Invalid Vorbis sampleRate: 0' };
  }
  const bitrateMax = view.getInt32(pktOffset + 16, true);
  const bitrateNominal = view.getInt32(pktOffset + 20, true);
  const bitrateMin = view.getInt32(pktOffset + 24, true);
  const framingBit = buf[pktOffset + 29]! & 1;
  if (framingBit !== 1) {
    return { valid: false, reason: 'Invalid Vorbis framing bit (expected 1)' };
  }

  return {
    valid: true,
    header: {
      format: 'ogg',
      channels,
      sampleRate,
      vorbisVersion,
      bitrateMax,
      bitrateNominal,
      bitrateMin,
      pageSegments,
      framingBit,
    },
  };
}

export interface WavHeader {
  readonly format: 'wav';
  readonly audioFormat: number;
  readonly channels: number;
  readonly sampleRate: number;
  readonly byteRate: number;
  readonly blockAlign: number;
  readonly bitsPerSample: number;
  readonly hasDataChunk: boolean;
  readonly dataSize: number;
}

export type WavParseResult =
  | { readonly valid: true; readonly header: WavHeader }
  | { readonly valid: false; readonly reason: string };

/**
 * Parses a RIFF/WAVE binary header, scanning subchunks past JUNK/LIST/etc.
 * with proper RIFF odd-byte alignment (`bodyOffset + chunkSize + (chunkSize & 1)`).
 */
export function parseWavHeader(buf: Uint8Array): WavParseResult {
  if (buf.byteLength < 44) {
    return { valid: false, reason: `WAV buffer too small (${buf.byteLength} bytes; need >= 44)` };
  }
  if (readAscii(buf, 0, 4) !== 'RIFF' || readAscii(buf, 8, 4) !== 'WAVE') {
    return { valid: false, reason: 'Missing RIFF/WAVE magic header' };
  }

  const view = new DataView(buf.buffer, buf.byteOffset, buf.byteLength);
  let offset = 12;
  let fmt: {
    audioFormat: number;
    channels: number;
    sampleRate: number;
    byteRate: number;
    blockAlign: number;
    bitsPerSample: number;
  } | null = null;
  let hasDataChunk = false;
  let dataSize = 0;

  while (offset + 8 <= buf.byteLength) {
    const chunkId = readAscii(buf, offset, 4);
    const chunkSize = view.getUint32(offset + 4, true);
    const bodyOffset = offset + 8;

    if (chunkId === 'fmt ') {
      if (chunkSize < 16 || bodyOffset + 16 > buf.byteLength) {
        return { valid: false, reason: `Truncated WAV 'fmt ' subchunk (size=${chunkSize})` };
      }
      fmt = {
        audioFormat: view.getUint16(bodyOffset, true),
        channels: view.getUint16(bodyOffset + 2, true),
        sampleRate: view.getUint32(bodyOffset + 4, true),
        byteRate: view.getUint32(bodyOffset + 8, true),
        blockAlign: view.getUint16(bodyOffset + 12, true),
        bitsPerSample: view.getUint16(bodyOffset + 14, true),
      };
    } else if (chunkId === 'data') {
      if (bodyOffset + chunkSize > buf.byteLength) {
        return {
          valid: false,
          reason: `Truncated WAV 'data' subchunk (declared ${chunkSize} bytes, only ${buf.byteLength - bodyOffset} available)`,
        };
      }
      hasDataChunk = true;
      dataSize = chunkSize;
    }

    const paddedSize = chunkSize + (chunkSize & 1);
    if (bodyOffset + paddedSize < bodyOffset) {
      break;
    }
    offset = bodyOffset + paddedSize;
  }

  if (!fmt) {
    return { valid: false, reason: "WAV missing 'fmt ' subchunk" };
  }
  if (!hasDataChunk) {
    return { valid: false, reason: "WAV missing 'data' subchunk" };
  }
  if (fmt.audioFormat !== 1 && fmt.audioFormat !== 3 && fmt.audioFormat !== 0xfffe) {
    return { valid: false, reason: `Unsupported WAV audioFormat: ${fmt.audioFormat}` };
  }
  if (fmt.channels < 1) {
    return { valid: false, reason: `Invalid WAV channel count: ${fmt.channels}` };
  }
  if (fmt.sampleRate === 0) {
    return { valid: false, reason: 'Invalid WAV sampleRate: 0' };
  }
  if (fmt.bitsPerSample === 0) {
    return { valid: false, reason: 'Invalid WAV bitsPerSample: 0' };
  }

  return {
    valid: true,
    header: {
      format: 'wav',
      ...fmt,
      hasDataChunk,
      dataSize,
    },
  };
}

/**
 * Detects MP3 buffers via ID3 tag (`"ID3"`) or MPEG audio frame sync (`0xFF 0xE0` mask).
 */
export function isMp3Buffer(buf: Uint8Array): boolean {
  if (buf.byteLength < 3) return false;
  if (buf[0] === 0x49 && buf[1] === 0x44 && buf[2] === 0x33) {
    return true;
  }
  if (buf[0] === 0xff && (buf[1]! & 0xe0) === 0xe0) {
    return true;
  }
  return false;
}

export type AudioInspectionResult =
  | {
      readonly valid: true;
      readonly format: 'ogg' | 'wav';
      readonly channels: number;
      readonly sampleRate: number;
      readonly bitsPerSample?: number;
    }
  | { readonly valid: false; readonly reason: string };

/**
 * Inspects a Bedrock audio buffer (.ogg Vorbis or .wav PCM).
 * Strictly rejects empty, truncated, .mp3, and Ogg Opus buffers.
 */
export function inspectAudioBuffer(buf: Uint8Array, extHint?: string): AudioInspectionResult {
  if (!buf || buf.byteLength === 0) {
    return { valid: false, reason: 'Empty audio buffer' };
  }
  const normalizedExt = extHint ? extHint.toLowerCase().replace(/^\./, '') : undefined;
  if (normalizedExt === 'mp3') {
    return { valid: false, reason: 'MP3 files are not supported by Bedrock audio; convert to .ogg or .wav' };
  }
  if (isMp3Buffer(buf)) {
    return { valid: false, reason: 'MP3 binary signature detected (ID3 or MPEG sync); must be .ogg Vorbis or .wav' };
  }

  const magic4 = readAscii(buf, 0, 4);
  if (normalizedExt === 'ogg' || (!normalizedExt && magic4 === 'OggS')) {
    const parsed = parseOggVorbisHeader(buf);
    if (!parsed.valid) return parsed;
    return {
      valid: true,
      format: 'ogg',
      channels: parsed.header.channels,
      sampleRate: parsed.header.sampleRate,
    };
  }

  if (normalizedExt === 'wav' || (!normalizedExt && magic4 === 'RIFF')) {
    const parsed = parseWavHeader(buf);
    if (!parsed.valid) return parsed;
    return {
      valid: true,
      format: 'wav',
      channels: parsed.header.channels,
      sampleRate: parsed.header.sampleRate,
      bitsPerSample: parsed.header.bitsPerSample,
    };
  }

  return { valid: false, reason: `Unrecognized audio container header (magic='${magic4}', extHint='${extHint ?? ''}')` };
}

// ============================================================================
// 4. Bedrock 1.26.60.5 Structural Validators
// ============================================================================

export interface ValidationResult {
  readonly valid: boolean;
  readonly errors: string[];
  readonly warnings?: string[];
}

export const UUID_REGEX =
  /^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$/;

export const EXPECTED_BEDROCK_ENGINE_VERSION = [1, 26, 60] as const;

export const EXPECTED_STABLE_SCRIPT_DEPS: Readonly<Record<string, string>> = {
  '@minecraft/server': '2.11.0',
  '@minecraft/server-ui': '2.3.0',
  '@minecraft/server-graphics': '1.0.0',
};

export const DEPRECATED_BLOCK_COMPONENTS_12660 = [
  'minecraft:unit_cube',
  'minecraft:breathability',
  'minecraft:on_interact',
  'minecraft:on_placed',
  'minecraft:on_step_on',
  'minecraft:on_step_off',
  'minecraft:on_fall_on',
  'minecraft:on_player_destroyed',
  'minecraft:on_player_placing',
  'minecraft:queued_ticking',
  'minecraft:random_ticking',
] as const;

const DEPRECATED_BLOCK_SET = new Set<string>(DEPRECATED_BLOCK_COMPONENTS_12660);

const VALID_RP_SOUND_CATEGORIES = new Set([
  'ambient',
  'block',
  'bottle',
  'hostile',
  'music',
  'neutral',
  'player',
  'record',
  'ui',
  'weather',
]);

function isRecord(v: unknown): v is Record<string, unknown> {
  return typeof v === 'object' && v !== null && !Array.isArray(v);
}

function isVec3Tuple(v: unknown): v is [number, number, number] {
  return (
    Array.isArray(v) &&
    v.length === 3 &&
    typeof v[0] === 'number' &&
    typeof v[1] === 'number' &&
    typeof v[2] === 'number' &&
    Number.isFinite(v[0]) &&
    Number.isFinite(v[1]) &&
    Number.isFinite(v[2])
  );
}

function isSemverTriple(v: unknown): v is [number, number, number] {
  return (
    Array.isArray(v) &&
    v.length === 3 &&
    v.every((n) => typeof n === 'number' && Number.isInteger(n) && n >= 0)
  );
}

function compareSemverStrings(a: string, b: string): number {
  const pa = a.split('.').map((s) => Number.parseInt(s, 10) || 0);
  const pb = b.split('.').map((s) => Number.parseInt(s, 10) || 0);
  for (let i = 0; i < 3; i++) {
    const diff = (pa[i] ?? 0) - (pb[i] ?? 0);
    if (diff !== 0) return diff;
  }
  return 0;
}

/**
 * Validates a Bedrock 1.26.60.5 `format_version: 2` pack manifest (BP or RP).
 */
export function validateManifestV2(manifest: unknown, kind: 'bp' | 'rp'): ValidationResult {
  const errors: string[] = [];
  if (!isRecord(manifest)) {
    return { valid: false, errors: ['Manifest must be a JSON object'] };
  }

  if (manifest.format_version !== 2) {
    errors.push(`Expected manifest format_version === 2, got ${JSON.stringify(manifest.format_version)}`);
  }

  if (!isRecord(manifest.header)) {
    errors.push('Manifest missing header object');
  } else {
    const h = manifest.header;
    if (typeof h.name !== 'string' || h.name.trim().length === 0) {
      errors.push('header.name must be a non-empty string');
    }
    if (typeof h.description !== 'string') {
      errors.push('header.description must be a string');
    }
    if (typeof h.uuid !== 'string' || !UUID_REGEX.test(h.uuid)) {
      errors.push(`header.uuid is not a valid UUID: ${String(h.uuid)}`);
    }
    if (!isSemverTriple(h.version)) {
      errors.push(`header.version must be [major, minor, patch] integer tuple`);
    }
    if (!isSemverTriple(h.min_engine_version)) {
      errors.push(`header.min_engine_version must be [1, 26, 60] integer tuple`);
    } else if (
      h.min_engine_version[0] !== EXPECTED_BEDROCK_ENGINE_VERSION[0] ||
      h.min_engine_version[1] !== EXPECTED_BEDROCK_ENGINE_VERSION[1] ||
      h.min_engine_version[2] !== EXPECTED_BEDROCK_ENGINE_VERSION[2]
    ) {
      errors.push(
        `header.min_engine_version must be [1, 26, 60], got ${JSON.stringify(h.min_engine_version)}`,
      );
    }
  }

  if (manifest.capabilities !== undefined) {
    if (!Array.isArray(manifest.capabilities)) {
      errors.push('Manifest capabilities must be an array when defined');
    } else {
      for (let i = 0; i < manifest.capabilities.length; i++) {
        const cap = manifest.capabilities[i];
        if (typeof cap !== 'string' || cap.trim().length === 0) {
          errors.push(`Manifest capabilities[${i}] must be a non-empty string`);
        } else if (/experimental|beta|script_eval/i.test(cap)) {
          errors.push(`Disallowed experimental/beta capability '${cap}' in manifest`);
        }
      }
    }
  }

  if (!Array.isArray(manifest.modules) || manifest.modules.length === 0) {
    errors.push('Manifest must declare a non-empty modules array');
  } else {
    const moduleTypes = new Set<string>();
    for (let i = 0; i < manifest.modules.length; i++) {
      const m = manifest.modules[i];
      if (!isRecord(m)) {
        errors.push(`modules[${i}] must be an object`);
        continue;
      }
      if (typeof m.uuid !== 'string' || !UUID_REGEX.test(m.uuid)) {
        errors.push(`modules[${i}].uuid is invalid: ${String(m.uuid)}`);
      }
      if (!isSemverTriple(m.version)) {
        errors.push(`modules[${i}].version must be [major, minor, patch] integer tuple`);
      }
      if (typeof m.type !== 'string') {
        errors.push(`modules[${i}].type must be a string`);
        continue;
      }
      moduleTypes.add(m.type);
      if (kind === 'bp') {
        if (m.type !== 'data' && m.type !== 'script') {
          errors.push(`Unexpected BP modules[${i}].type '${m.type}' (expected 'data' or 'script')`);
        }
        if (m.type === 'script') {
          if (m.language !== 'javascript') {
            errors.push(`BP script module must have language 'javascript', got ${JSON.stringify(m.language)}`);
          }
          if (typeof m.entry !== 'string' || m.entry.trim().length === 0) {
            errors.push(`BP script module must define non-empty entry path`);
          }
        }
      } else {
        if (m.type !== 'resources') {
          errors.push(`Unexpected RP modules[${i}].type '${m.type}' (expected 'resources')`);
        }
      }
    }
    if (kind === 'rp' && !moduleTypes.has('resources')) {
      errors.push("RP manifest missing module with type 'resources'");
    }
    if (kind === 'bp' && !moduleTypes.has('data') && !moduleTypes.has('script')) {
      errors.push("BP manifest missing 'data' or 'script' module");
    }
  }

  if (manifest.dependencies !== undefined) {
    if (!Array.isArray(manifest.dependencies)) {
      errors.push('dependencies must be an array');
    } else {
      for (let i = 0; i < manifest.dependencies.length; i++) {
        const dep = manifest.dependencies[i];
        if (!isRecord(dep)) {
          errors.push(`dependencies[${i}] must be an object`);
          continue;
        }
        if ('module_name' in dep) {
          const modName = dep.module_name;
          const ver = dep.version;
          if (typeof modName !== 'string' || modName.length === 0) {
            errors.push(`dependencies[${i}].module_name must be a non-empty string`);
            continue;
          }
          if (typeof ver !== 'string' || ver.length === 0) {
            errors.push(`dependencies[${i}].version for '${modName}' must be a semver string`);
            continue;
          }
          if (/-(beta|alpha|rc|preview|internal)/i.test(ver) || /experimental/i.test(modName)) {
            errors.push(`Experimental/beta dependency forbidden: ${modName}@${ver}`);
          }
          const expectedStable = EXPECTED_STABLE_SCRIPT_DEPS[modName];
          if (expectedStable && ver !== expectedStable) {
            errors.push(`Expected stable ${modName}@${expectedStable}, got ${ver}`);
          }
        } else if ('uuid' in dep) {
          if (typeof dep.uuid !== 'string' || !UUID_REGEX.test(dep.uuid)) {
            errors.push(`dependencies[${i}].uuid is invalid: ${String(dep.uuid)}`);
          }
          if (!isSemverTriple(dep.version)) {
            errors.push(`dependencies[${i}].version must be [major, minor, patch] integer tuple`);
          }
        } else {
          errors.push(`dependencies[${i}] must specify either 'module_name' or 'uuid'`);
        }
      }
    }
  }

  // Intra-manifest UUID uniqueness check (header.uuid vs modules[*].uuid)
  const seenIntra = new Map<string, string>();
  const checkIntraUuid = (uuid: unknown, loc: string): void => {
    if (typeof uuid !== 'string' || !UUID_REGEX.test(uuid)) return;
    const norm = uuid.toLowerCase();
    const prev = seenIntra.get(norm);
    if (prev) {
      errors.push(`Duplicate UUID '${uuid}' shared by ${prev} and ${loc}`);
    } else {
      seenIntra.set(norm, loc);
    }
  };
  if (isRecord(manifest.header)) {
    checkIntraUuid(manifest.header.uuid, 'header.uuid');
  }
  if (Array.isArray(manifest.modules)) {
    manifest.modules.forEach((m, idx) => {
      if (isRecord(m)) checkIntraUuid(m.uuid, `modules[${idx}].uuid`);
    });
  }

  return { valid: errors.length === 0, errors };
}

/**
 * Validates that every header and module UUID across all provided manifests is
 * syntactically valid and globally unique.
 */
export function validateUniqueUuids(
  manifests: ReadonlyArray<{ label: string; manifest: unknown }>,
): ValidationResult {
  const errors: string[] = [];
  const seen = new Map<string, string>();

  const recordUuid = (uuid: unknown, source: string): void => {
    if (typeof uuid !== 'string' || !UUID_REGEX.test(uuid)) {
      errors.push(`Invalid UUID at ${source}: ${String(uuid)}`);
      return;
    }
    const norm = uuid.toLowerCase();
    const prev = seen.get(norm);
    if (prev) {
      errors.push(`Duplicate UUID '${uuid}' shared by ${prev} and ${source}`);
    } else {
      seen.set(norm, source);
    }
  };

  for (const { label, manifest } of manifests) {
    if (!isRecord(manifest)) {
      errors.push(`Manifest '${label}' is not an object`);
      continue;
    }
    if (isRecord(manifest.header)) {
      recordUuid(manifest.header.uuid, `${label}.header.uuid`);
    }
    if (Array.isArray(manifest.modules)) {
      manifest.modules.forEach((m, idx) => {
        if (isRecord(m)) {
          recordUuid(m.uuid, `${label}.modules[${idx}].uuid`);
        }
      });
    }
  }

  return { valid: errors.length === 0, errors };
}

function validateBoundingBoxData(
  box: unknown,
  pathLabel: string,
  maxY: number,
  errors: string[],
): void {
  if (!isRecord(box)) {
    errors.push(`${pathLabel} must be an object`);
    return;
  }
  const hasMinMax = 'min' in box || 'max' in box;
  const hasOriginSize = 'origin' in box || 'size' in box;

  if (!hasMinMax && !hasOriginSize) {
    errors.push(`${pathLabel} must define { min, max } or { origin, size }`);
    return;
  }
  if (hasMinMax && hasOriginSize) {
    errors.push(`${pathLabel} cannot mix { min, max } and { origin, size } in the same box`);
    return;
  }

  if (hasMinMax) {
    if (!isVec3Tuple(box.min) || !isVec3Tuple(box.max)) {
      errors.push(`${pathLabel}.min and .max must be 3-number tuples`);
      return;
    }
    const [minX, minY, minZ] = box.min;
    const [maxX, maxYVal, maxZ] = box.max;
    if (minX > maxX || minY > maxYVal || minZ > maxZ) {
      errors.push(`${pathLabel} has min > max`);
    }
    if (minX < 0 || maxX > 16 || minY < 0 || maxYVal > maxY || minZ < 0 || maxZ > 16) {
      errors.push(
        `${pathLabel} {min,max} exceeds [0,0,0]..[16,${maxY},16]: min=${JSON.stringify(box.min)} max=${JSON.stringify(box.max)}`,
      );
    }
  }

  if (hasOriginSize) {
    if (!isVec3Tuple(box.origin) || !isVec3Tuple(box.size)) {
      errors.push(`${pathLabel}.origin and .size must be 3-number tuples`);
      return;
    }
    const [ox, oy, oz] = box.origin;
    const [sx, sy, sz] = box.size;
    if (sx < 0 || sy < 0 || sz < 0) {
      errors.push(`${pathLabel}.size components must be >= 0`);
    }
    if (ox < -8 || ox + sx > 8 || oy < 0 || oy + sy > maxY || oz < -8 || oz + sz > 8) {
      errors.push(
        `${pathLabel} {origin,size} exceeds [-8,0,-8]..[8,${maxY},8]: origin=${JSON.stringify(box.origin)} size=${JSON.stringify(box.size)}`,
      );
    }
  }
}

function validateBlockComponentsMap(
  components: Record<string, unknown>,
  scope: string,
  errors: string[],
): void {
  for (const [key, val] of Object.entries(components)) {
    if (key.startsWith('tag:')) {
      errors.push(`${scope}: legacy '${key}' is forbidden in 1.26.60; use 'minecraft:tags' string array`);
    }
    if (DEPRECATED_BLOCK_SET.has(key)) {
      errors.push(`${scope}: deprecated 1.26.60 block component '${key}' is forbidden`);
    }

    if (key === 'minecraft:collision_box') {
      if (typeof val === 'boolean') {
        // valid
      } else if (Array.isArray(val)) {
        if (val.length === 0) {
          errors.push(`${scope}.minecraft:collision_box array must not be empty (use false to disable collision)`);
        }
        if (val.length > 16) {
          errors.push(`${scope}.minecraft:collision_box has ${val.length} boxes (max 16 in 1.26.60)`);
        }
        val.forEach((box, idx) => {
          if (isRecord(box) && ('min' in box || 'max' in box)) {
            errors.push(
              `${scope}.minecraft:collision_box[${idx}] uses experimental {min,max} (requires Upcoming Creator Features in Bedrock 1.26.60+); use {origin,size} instead`,
            );
          }
          validateBoundingBoxData(box, `${scope}.minecraft:collision_box[${idx}]`, 24, errors);
        });
      } else {
        errors.push(
          `${scope}.minecraft:collision_box MUST be boolean or array of boxes in 1.26.60 (single object is rejected)`,
        );
      }
    }

    if (key === 'minecraft:selection_box') {
      if (typeof val === 'boolean') {
        // valid
      } else if (isRecord(val)) {
        validateBoundingBoxData(val, `${scope}.minecraft:selection_box`, 16, errors);
      } else {
        errors.push(`${scope}.minecraft:selection_box must be boolean or bounding box object`);
      }
    }

    if (key === 'minecraft:tags') {
      if (
        !Array.isArray(val) ||
        val.length === 0 ||
        val.some((t) => typeof t !== 'string' || t.trim().length === 0)
      ) {
        errors.push(`${scope}.minecraft:tags must be a non-empty array of strings`);
      }
    }

    if (key === 'minecraft:light_emission' || key === 'minecraft:light_dampening') {
      if (typeof val !== 'number' || !Number.isInteger(val) || val < 0 || val > 15) {
        errors.push(`${scope}.${key} must be an integer in 0..15, got ${JSON.stringify(val)}`);
      }
    }

    if (key === 'minecraft:material_instances') {
      if (!isRecord(val)) {
        errors.push(`${scope}.minecraft:material_instances must be an object`);
      } else {
        const entries = Object.entries(val);
        if (entries.length > 64) {
          errors.push(`${scope}.minecraft:material_instances has ${entries.length} entries (max 64)`);
        }
        for (const [matKey, matVal] of entries) {
          if (typeof matVal === 'string') continue; // reference alias allowed
          if (!isRecord(matVal)) {
            errors.push(`${scope}.minecraft:material_instances['${matKey}'] must be an object or alias string`);
            continue;
          }
          if ('ambient_occlusion' in matVal) {
            const ao = matVal.ambient_occlusion;
            if (typeof ao !== 'number' || !Number.isFinite(ao) || ao < 0 || ao > 10) {
              errors.push(
                `${scope}.minecraft:material_instances['${matKey}'].ambient_occlusion must be a float in [0, 10] (boolean rejected), got ${JSON.stringify(ao)}`,
              );
            }
          }
        }
      }
    }
  }
}

/**
 * Validates a Bedrock 1.26.60.5 BP block JSON file.
 */
export function validateBlock12660(blockJson: unknown): ValidationResult {
  const errors: string[] = [];
  if (!isRecord(blockJson)) {
    return { valid: false, errors: ['Block document must be a JSON object'] };
  }
  if (typeof blockJson.format_version !== 'string') {
    errors.push('Block document missing string format_version');
  }
  const block = blockJson['minecraft:block'];
  if (!isRecord(block)) {
    errors.push("Block document missing 'minecraft:block' object");
    return { valid: false, errors };
  }
  if (!isRecord(block.description) || typeof block.description.identifier !== 'string' || !block.description.identifier) {
    errors.push("minecraft:block.description.identifier must be a non-empty string");
  } else {
    if (block.description.states !== undefined && !isRecord(block.description.states)) {
      errors.push('minecraft:block.description.states must be an object');
    }
    if (block.description.traits !== undefined && !isRecord(block.description.traits)) {
      errors.push('minecraft:block.description.traits must be an object');
    }
  }
  if (block.components !== undefined) {
    if (!isRecord(block.components)) {
      errors.push('minecraft:block.components must be an object');
    } else {
      validateBlockComponentsMap(block.components, 'components', errors);
    }
  }
  if (block.permutations !== undefined) {
    if (!Array.isArray(block.permutations)) {
      errors.push('minecraft:block.permutations must be an array');
    } else {
      block.permutations.forEach((perm, idx) => {
        if (!isRecord(perm)) {
          errors.push(`permutations[${idx}] must be an object`);
          return;
        }
        if (typeof perm.condition !== 'string' || perm.condition.trim().length === 0) {
          errors.push(`permutations[${idx}].condition must be a non-empty string`);
        }
        if (!isRecord(perm.components)) {
          errors.push(`permutations[${idx}].components must be an object`);
        } else {
          validateBlockComponentsMap(perm.components, `permutations[${idx}].components`, errors);
        }
      });
    }
  }

  return { valid: errors.length === 0, errors };
}

function validateNestedFloatRanges(node: unknown, pathLabel: string, errors: string[]): void {
  if (Array.isArray(node)) {
    node.forEach((item, idx) => validateNestedFloatRanges(item, `${pathLabel}[${idx}]`, errors));
    return;
  }
  if (!isRecord(node)) return;

  if ('range_min' in node || 'range_max' in node) {
    errors.push(`${pathLabel} uses legacy range_min/range_max; 1.26.60 FloatRange uses { min, max }`);
  }

  const hasMin = 'min' in node;
  const hasMax = 'max' in node;
  if (hasMin || hasMax) {
    const keys = Object.keys(node);
    const isPureRangeObject = keys.every((k) => k === 'min' || k === 'max');
    if (isPureRangeObject || (hasMin && hasMax)) {
      // Pure FloatRange ({ min, max } or incomplete single-bound { min } / { max }),
      // or any object declaring both min and max bounds.
      const minV = node.min;
      const maxV = node.max;
      if (
        typeof minV !== 'number' ||
        typeof maxV !== 'number' ||
        !Number.isFinite(minV) ||
        !Number.isFinite(maxV)
      ) {
        errors.push(`${pathLabel} FloatRange must have finite numeric { min, max }`);
      } else if (minV > maxV) {
        errors.push(`${pathLabel} FloatRange has min (${minV}) > max (${maxV})`);
      }
    } else {
      // Non-FloatRange Bedrock component/config object with other schema keys alongside min/max
      // (e.g., attribute components such as minecraft:health / minecraft:movement / minecraft:strength: { value, max }).
      if (hasMin && (typeof node.min !== 'number' || !Number.isFinite(node.min))) {
        errors.push(`${pathLabel}.min must be a finite number`);
      }
      if (hasMax && (typeof node.max !== 'number' || !Number.isFinite(node.max))) {
        errors.push(`${pathLabel}.max must be a finite number`);
      }
    }

    if ('value' in node) {
      const val = node.value;
      const isFiniteNum = typeof val === 'number' && Number.isFinite(val);
      const isRangeObj =
        isRecord(val) && ('min' in val || 'max' in val || 'range_min' in val || 'range_max' in val);
      if (!isFiniteNum && !isRangeObj) {
        errors.push(`${pathLabel}.value must be a finite number or FloatRange object`);
      }
    }
  }

  for (const [k, v] of Object.entries(node)) {
    if (k === 'filters') continue;
    if (Array.isArray(v) || isRecord(v)) {
      validateNestedFloatRanges(v, `${pathLabel}.${k}`, errors);
    }
  }
}

function validateEntityComponentBag(
  bag: Record<string, unknown>,
  scope: string,
  errors: string[],
): void {
  for (const [compKey, compVal] of Object.entries(bag)) {
    if (compKey === 'minecraft:rideable') {
      if (!isRecord(compVal)) {
        errors.push(`${scope}.minecraft:rideable must be an object`);
        continue;
      }
      if ('seats' in compVal && !Array.isArray(compVal.seats)) {
        errors.push(`${scope}.minecraft:rideable.seats must be an array in 1.26.60`);
      }
    }

    if (isRecord(compVal) || Array.isArray(compVal)) {
      validateNestedFloatRanges(compVal, `${scope}.${compKey}`, errors);
    }
  }
}

export interface EntityValidationResult extends ValidationResult {
  readonly identifier?: string;
  readonly syncedProperties: string[];
}

/**
 * Validates a Bedrock 1.26.60.5 BP entity JSON file.
 */
export function validateEntity12660(entityJson: unknown): EntityValidationResult {
  const errors: string[] = [];
  const syncedProperties: string[] = [];
  if (!isRecord(entityJson)) {
    return { valid: false, errors: ['Entity document must be a JSON object'], syncedProperties };
  }
  if (typeof entityJson.format_version !== 'string') {
    errors.push('Entity document missing string format_version');
  }
  const ent = entityJson['minecraft:entity'];
  if (!isRecord(ent)) {
    return { valid: false, errors: ["Entity document missing 'minecraft:entity' object"], syncedProperties };
  }

  let identifier: string | undefined;
  if (!isRecord(ent.description) || typeof ent.description.identifier !== 'string' || !ent.description.identifier) {
    errors.push('minecraft:entity.description.identifier must be a non-empty string');
  } else {
    identifier = ent.description.identifier;
    if (ent.description.properties !== undefined) {
      if (!isRecord(ent.description.properties)) {
        errors.push('minecraft:entity.description.properties must be an object');
      } else {
        for (const [propName, propDef] of Object.entries(ent.description.properties)) {
          if (!isRecord(propDef)) {
            errors.push(`description.properties['${propName}'] must be an object`);
            continue;
          }
          if (typeof propDef.type !== 'string' || !['bool', 'int', 'float', 'enum'].includes(propDef.type)) {
            errors.push(`description.properties['${propName}'].type is invalid: ${String(propDef.type)}`);
          }
          if (!('default' in propDef)) {
            errors.push(`description.properties['${propName}'] missing required 'default' value`);
          }
          if (propDef.type === 'enum' && (!Array.isArray(propDef.values) || propDef.values.length === 0)) {
            errors.push(`description.properties['${propName}'] enum property requires non-empty values array`);
          }
          if ((propDef.type === 'int' || propDef.type === 'float') && 'range' in propDef) {
            const r = propDef.range;
            if (
              !Array.isArray(r) ||
              r.length !== 2 ||
              typeof r[0] !== 'number' ||
              typeof r[1] !== 'number' ||
              !Number.isFinite(r[0]) ||
              !Number.isFinite(r[1]) ||
              r[0] > r[1]
            ) {
              errors.push(`description.properties['${propName}'].range must be [min, max] with min <= max`);
            }
          }
          if ('client_sync' in propDef) {
            if (typeof propDef.client_sync !== 'boolean') {
              errors.push(`description.properties['${propName}'].client_sync must be boolean`);
            } else if (propDef.client_sync) {
              syncedProperties.push(propName);
            }
          }
        }
      }
    }
  }

  if (ent.components !== undefined) {
    if (!isRecord(ent.components)) {
      errors.push('minecraft:entity.components must be an object');
    } else {
      validateEntityComponentBag(ent.components, 'components', errors);
    }
  }

  if (ent.component_groups !== undefined) {
    if (!isRecord(ent.component_groups)) {
      errors.push('minecraft:entity.component_groups must be an object');
    } else {
      for (const [grpName, grpBag] of Object.entries(ent.component_groups)) {
        if (!isRecord(grpBag)) {
          errors.push(`component_groups['${grpName}'] must be an object`);
        } else {
          validateEntityComponentBag(grpBag, `component_groups.${grpName}`, errors);
        }
      }
    }
  }

  if (ent.events !== undefined && ent.events !== null && !isRecord(ent.events)) {
    errors.push('minecraft:entity.events must be an object or null');
  }

  return { valid: errors.length === 0, errors, identifier, syncedProperties };
}

export interface BlockGeoBoundsResult extends ValidationResult {
  readonly bounds?: {
    readonly min: readonly [number, number, number];
    readonly max: readonly [number, number, number];
    readonly span: readonly [number, number, number];
  };
  readonly cubeCount: number;
}

/**
 * Verifies Bedrock custom block `.geo.json` 30×30×30 pixel-cube constraints per geometry:
 *  - Every cube vertex within [-30, 30] on X, Y, Z
 *  - Total span <= 30 on X, Y, Z
 *  - Bounding box overlaps base block [-8, 0, -8]..[8, 16, 8] on all 3 axes
 *    (supporting centered zero-thickness crossed planes while rejecting exterior face-touching cubes)
 */
export function validateCustomBlockGeoBounds(geoJson: unknown): BlockGeoBoundsResult {
  const errors: string[] = [];
  if (!isRecord(geoJson) || !Array.isArray(geoJson['minecraft:geometry']) || geoJson['minecraft:geometry'].length === 0) {
    return { valid: false, errors: ["Missing non-empty 'minecraft:geometry' array"], cubeCount: 0 };
  }

  const overlapsBaseAxis = (lo: number, hi: number, bMin: number, bMax: number): boolean =>
    lo === hi ? lo >= bMin && hi <= bMax : Math.min(hi, bMax) - Math.max(lo, bMin) > 0;

  let totalCubes = 0;
  let reportedBounds: BlockGeoBoundsResult['bounds'];

  for (let gIdx = 0; gIdx < geoJson['minecraft:geometry'].length; gIdx++) {
    const geo = geoJson['minecraft:geometry'][gIdx];
    if (!isRecord(geo) || !Array.isArray(geo.bones)) {
      errors.push(`minecraft:geometry[${gIdx}] missing bones array`);
      continue;
    }

    let minX = Infinity;
    let minY = Infinity;
    let minZ = Infinity;
    let maxX = -Infinity;
    let maxY = -Infinity;
    let maxZ = -Infinity;
    let geoCubes = 0;

    for (const bone of geo.bones) {
      if (!isRecord(bone) || !Array.isArray(bone.cubes)) continue;
      for (let cIdx = 0; cIdx < bone.cubes.length; cIdx++) {
        const cube = bone.cubes[cIdx];
        if (!isRecord(cube) || !isVec3Tuple(cube.origin) || !isVec3Tuple(cube.size)) {
          errors.push(`geometry[${gIdx}].bone('${String(bone.name)}').cubes[${cIdx}] missing valid origin/size`);
          continue;
        }
        const inflate = typeof cube.inflate === 'number' && Number.isFinite(cube.inflate) ? cube.inflate : 0;
        const x0 = cube.origin[0] - inflate;
        const y0 = cube.origin[1] - inflate;
        const z0 = cube.origin[2] - inflate;
        const x1 = cube.origin[0] + cube.size[0] + inflate;
        const y1 = cube.origin[1] + cube.size[1] + inflate;
        const z1 = cube.origin[2] + cube.size[2] + inflate;

        let loX = Math.min(x0, x1);
        let hiX = Math.max(x0, x1);
        let loY = Math.min(y0, y1);
        let hiY = Math.max(y0, y1);
        let loZ = Math.min(z0, z1);
        let hiZ = Math.max(z0, z1);

        if (isVec3Tuple(cube.rotation) && (cube.rotation[0] !== 0 || cube.rotation[1] !== 0 || cube.rotation[2] !== 0)) {
          const [pivX, pivY, pivZ]: [number, number, number] = isVec3Tuple(cube.pivot) ? cube.pivot : [0, 0, 0];
          const [rx, ry, rz] = cube.rotation.map((d) => (d * Math.PI) / 180) as [number, number, number];
          const cx = Math.cos(rx), sx = Math.sin(rx);
          const cy = Math.cos(ry), sy = Math.sin(ry);
          const cz = Math.cos(rz), sz = Math.sin(rz);
          loX = loY = loZ = Infinity;
          hiX = hiY = hiZ = -Infinity;
          for (const px of [x0, x1]) {
            for (const py of [y0, y1]) {
              for (const pz of [z0, z1]) {
                let vx = px - pivX, vy = py - pivY, vz = pz - pivZ;
                // Bedrock XYZ Euler rotation around cube pivot
                const vy1 = vy * cx - vz * sx;
                const vz1 = vy * sx + vz * cx;
                vy = vy1; vz = vz1;
                const vx2 = vx * cy + vz * sy;
                const vz2 = -vx * sy + vz * cy;
                vx = vx2; vz = vz2;
                const vx3 = vx * cz - vy * sz;
                const vy3 = vx * sz + vy * cz;
                vx = vx3 + pivX; vy = vy3 + pivY; vz = vz + pivZ;
                loX = Math.min(loX, vx); hiX = Math.max(hiX, vx);
                loY = Math.min(loY, vy); hiY = Math.max(hiY, vy);
                loZ = Math.min(loZ, vz); hiZ = Math.max(hiZ, vz);
              }
            }
          }
        }

        if (loX < -30 || hiX > 30 || loY < -30 || hiY > 30 || loZ < -30 || hiZ > 30) {
          errors.push(
            `Cube in bone '${String(bone.name)}'[${cIdx}] exceeds [-30, 30] range: X[${loX},${hiX}] Y[${loY},${hiY}] Z[${loZ},${hiZ}]`,
          );
        }

        minX = Math.min(minX, loX);
        maxX = Math.max(maxX, hiX);
        minY = Math.min(minY, loY);
        maxY = Math.max(maxY, hiY);
        minZ = Math.min(minZ, loZ);
        maxZ = Math.max(maxZ, hiZ);
        geoCubes++;
        totalCubes++;
      }
    }

    if (geoCubes === 0) {
      errors.push(`Custom block geometry[${gIdx}] contains zero cubes`);
      continue;
    }

    const spanX = maxX - minX;
    const spanY = maxY - minY;
    const spanZ = maxZ - minZ;

    if (spanX > 30 || spanY > 30 || spanZ > 30) {
      errors.push(
        `Custom block geometry[${gIdx}] span [${spanX}, ${spanY}, ${spanZ}] exceeds 30x30x30 limit`,
      );
    }

    if (
      !overlapsBaseAxis(minX, maxX, -8, 8) ||
      !overlapsBaseAxis(minY, maxY, 0, 16) ||
      !overlapsBaseAxis(minZ, maxZ, -8, 8)
    ) {
      errors.push(
        `Custom block geometry[${gIdx}] bounds [${minX},${minY},${minZ}]..[${maxX},${maxY},${maxZ}] do not overlap base block [-8,0,-8]..[8,16,8] on all 3 axes`,
      );
    }

    if (!reportedBounds) {
      reportedBounds = {
        min: [minX, minY, minZ],
        max: [maxX, maxY, maxZ],
        span: [spanX, spanY, spanZ],
      };
    }
  }

  if (totalCubes === 0 && errors.length === 0) {
    errors.push('Custom block geometry contains zero cubes');
  }

  return {
    valid: errors.length === 0,
    errors,
    cubeCount: totalCubes,
    bounds: reportedBounds,
  };
}

export interface Extruded25DGeoResult extends ValidationResult {
  readonly cubeCount: number;
  readonly boneNames: string[];
  readonly identifiers: string[];
}

/**
 * Validates a 2.5D extruded entity `.geo.json`:
 *  - `format_version >= 1.21.0`
 *  - Rejects legacy box-UV `[u, v]` array on thin cubes (`size < 1`) or all cubes if required
 *  - Validates greedy-meshed cube count budget (`maxCubesPerGeo`, default `192`)
 */
export function validateExtruded25DGeo(
  geoJson: unknown,
  opts: { maxCubesPerGeo?: number; requirePerFaceUvAll?: boolean } = {},
): Extruded25DGeoResult {
  const errors: string[] = [];
  const boneNames: string[] = [];
  const identifiers: string[] = [];
  let totalCubes = 0;

  if (!isRecord(geoJson)) {
    return { valid: false, errors: ['Geometry must be a JSON object'], cubeCount: 0, boneNames, identifiers };
  }
  if (typeof geoJson.format_version !== 'string') {
    errors.push('Geometry missing string format_version');
  } else if (compareSemverStrings(geoJson.format_version, '1.21.0') < 0) {
    errors.push(`2.5D geometry format_version must be >= 1.21.0, got '${geoJson.format_version}'`);
  }

  const geos = geoJson['minecraft:geometry'];
  if (!Array.isArray(geos) || geos.length === 0) {
    errors.push("Missing non-empty 'minecraft:geometry' array");
    return { valid: false, errors, cubeCount: 0, boneNames, identifiers };
  }

  const maxCubesPerGeo = opts.maxCubesPerGeo ?? 192;
  const validFaces = ['north', 'south', 'east', 'west', 'up', 'down'] as const;

  for (let gIdx = 0; gIdx < geos.length; gIdx++) {
    const geo = geos[gIdx];
    if (!isRecord(geo)) {
      errors.push(`minecraft:geometry[${gIdx}] must be an object`);
      continue;
    }
    if (!isRecord(geo.description) || typeof geo.description.identifier !== 'string' || !geo.description.identifier) {
      errors.push(`minecraft:geometry[${gIdx}].description.identifier missing`);
    } else {
      identifiers.push(geo.description.identifier);
      if (
        typeof geo.description.texture_width !== 'number' ||
        !Number.isFinite(geo.description.texture_width) ||
        geo.description.texture_width <= 0 ||
        typeof geo.description.texture_height !== 'number' ||
        !Number.isFinite(geo.description.texture_height) ||
        geo.description.texture_height <= 0
      ) {
        errors.push(`minecraft:geometry[${gIdx}] requires finite positive texture_width and texture_height`);
      }
    }

    if (!Array.isArray(geo.bones) || geo.bones.length === 0) {
      errors.push(`minecraft:geometry[${gIdx}] requires non-empty bones array`);
      continue;
    }

    let geoCubeCount = 0;
    for (const bone of geo.bones) {
      if (!isRecord(bone) || typeof bone.name !== 'string') {
        errors.push(`minecraft:geometry[${gIdx}] contains bone without name`);
        continue;
      }
      boneNames.push(bone.name);
      if (!Array.isArray(bone.cubes)) continue;
      for (let cIdx = 0; cIdx < bone.cubes.length; cIdx++) {
        const cube = bone.cubes[cIdx];
        if (!isRecord(cube) || !isVec3Tuple(cube.origin) || !isVec3Tuple(cube.size)) {
          errors.push(`bone '${bone.name}' cube[${cIdx}] missing valid origin/size`);
          continue;
        }
        geoCubeCount++;
        totalCubes++;

        const isThin = cube.size[0] < 1 || cube.size[1] < 1 || cube.size[2] < 1;
        if (Array.isArray(cube.uv)) {
          if (isThin || opts.requirePerFaceUvAll) {
            errors.push(
              `bone '${bone.name}' cube[${cIdx}] uses legacy box-UV array [u,v] on ${isThin ? 'sub-pixel thin' : ''} cube (size=${JSON.stringify(cube.size)}); per-face UV object required`,
            );
          } else if (
            cube.uv.length !== 2 ||
            typeof cube.uv[0] !== 'number' ||
            typeof cube.uv[1] !== 'number' ||
            !Number.isFinite(cube.uv[0]) ||
            !Number.isFinite(cube.uv[1])
          ) {
            errors.push(`bone '${bone.name}' cube[${cIdx}].uv box-UV array must be a 2-finite-number [u, v] tuple`);
          }
        } else if (isRecord(cube.uv)) {
          let faceCount = 0;
          for (const face of validFaces) {
            if (!(face in cube.uv)) continue;
            faceCount++;
            const fObj = cube.uv[face];
            const isNumPair = (pair: unknown): boolean =>
              Array.isArray(pair) &&
              pair.length === 2 &&
              typeof pair[0] === 'number' &&
              typeof pair[1] === 'number' &&
              Number.isFinite(pair[0]) &&
              Number.isFinite(pair[1]);
            if (!isRecord(fObj) || !isNumPair(fObj.uv) || !isNumPair(fObj.uv_size)) {
              errors.push(`bone '${bone.name}' cube[${cIdx}].uv.${face} must contain numeric { uv: [u,v], uv_size: [w,h] }`);
            }
          }
          if (faceCount === 0) {
            errors.push(`bone '${bone.name}' cube[${cIdx}].uv object has no valid face entries`);
          }
        } else {
          errors.push(`bone '${bone.name}' cube[${cIdx}] missing uv definition`);
        }
      }
    }

    if (geoCubeCount > maxCubesPerGeo) {
      errors.push(
        `minecraft:geometry[${gIdx}] (${String((geo.description as Record<string, unknown>)?.identifier ?? '')}) has ${geoCubeCount} cubes, exceeding greedy-meshing budget (${maxCubesPerGeo})`,
      );
    }
  }

  return { valid: errors.length === 0, errors, cubeCount: totalCubes, boneNames, identifiers };
}

export interface RenderControllerValidationResult extends ValidationResult {
  readonly controllerIds: string[];
  readonly hasArraysGeometries: boolean;
  readonly ignoreLighting: boolean;
  readonly hasUvAnim: boolean;
  readonly hasPartVisibility: boolean;
  readonly materialsUsed: string[];
}

export function validateRenderController(
  rcJson: unknown,
  opts: { disallowMaterials?: readonly string[] } = {},
): RenderControllerValidationResult {
  const errors: string[] = [];
  const warnings: string[] = [];
  const controllerIds: string[] = [];
  const materialsUsed: string[] = [];
  let hasArraysGeometries = false;
  let ignoreLighting = false;
  let hasUvAnim = false;
  let hasPartVisibility = false;

  if (!isRecord(rcJson)) {
    return {
      valid: false,
      errors: ['Render controller must be a JSON object'],
      warnings,
      controllerIds,
      hasArraysGeometries,
      ignoreLighting,
      hasUvAnim,
      hasPartVisibility,
      materialsUsed,
    };
  }
  if (typeof rcJson.format_version !== 'string') {
    errors.push('Render controller missing string format_version');
  }
  const rcs = rcJson.render_controllers;
  if (!isRecord(rcs) || Object.keys(rcs).length === 0) {
    errors.push("Missing non-empty 'render_controllers' object");
    return {
      valid: false,
      errors,
      warnings,
      controllerIds,
      hasArraysGeometries,
      ignoreLighting,
      hasUvAnim,
      hasPartVisibility,
      materialsUsed,
    };
  }

  const disallowed = new Set(opts.disallowMaterials ?? []);

  for (const [id, ctrl] of Object.entries(rcs)) {
    controllerIds.push(id);
    if (!isRecord(ctrl)) {
      errors.push(`render_controllers['${id}'] must be an object`);
      continue;
    }
    if (typeof ctrl.geometry !== 'string' || ctrl.geometry.trim().length === 0) {
      errors.push(`render_controllers['${id}'].geometry must be a non-empty Molang string`);
    }
    if (!Array.isArray(ctrl.materials) || ctrl.materials.length === 0) {
      errors.push(`render_controllers['${id}'].materials must be a non-empty array`);
    } else {
      for (let mIdx = 0; mIdx < ctrl.materials.length; mIdx++) {
        const mEntry = ctrl.materials[mIdx];
        if (!isRecord(mEntry) || Object.keys(mEntry).length === 0) {
          errors.push(`render_controllers['${id}'].materials[${mIdx}] must be a non-empty object`);
          continue;
        }
        for (const [bonePattern, matRef] of Object.entries(mEntry)) {
          if (typeof matRef !== 'string' || matRef.trim().length === 0) {
            errors.push(
              `render_controllers['${id}'].materials[${mIdx}]['${bonePattern}'] must be a non-empty material string`,
            );
            continue;
          }
          materialsUsed.push(matRef);
          for (const bad of disallowed) {
            if (matRef.includes(bad)) {
              errors.push(`render_controllers['${id}'] uses disallowed material '${matRef}'`);
            }
          }
        }
      }
    }
    if (!Array.isArray(ctrl.textures) || ctrl.textures.length === 0) {
      errors.push(`render_controllers['${id}'].textures must be a non-empty array`);
    } else {
      for (let tIdx = 0; tIdx < ctrl.textures.length; tIdx++) {
        const tEntry = ctrl.textures[tIdx];
        if (typeof tEntry !== 'string' || tEntry.trim().length === 0) {
          errors.push(`render_controllers['${id}'].textures[${tIdx}] must be a non-empty string`);
        }
      }
    }

    if (isRecord(ctrl.arrays) && isRecord(ctrl.arrays.geometries)) {
      const geoArrays = Object.values(ctrl.arrays.geometries);
      if (geoArrays.some((a) => Array.isArray(a) && a.length > 0)) {
        hasArraysGeometries = true;
      }
    }
    if (ctrl.ignore_lighting === true) {
      ignoreLighting = true;
    }
    if (isRecord(ctrl.uv_anim)) {
      hasUvAnim = true;
    }
    if (Array.isArray(ctrl.part_visibility) && ctrl.part_visibility.length > 0) {
      hasPartVisibility = true;
    }
  }

  return {
    valid: errors.length === 0,
    errors,
    warnings,
    controllerIds,
    hasArraysGeometries,
    ignoreLighting,
    hasUvAnim,
    hasPartVisibility,
    materialsUsed,
  };
}

/**
 * Validates a Bedrock 1.26.60.5 RP fog JSON (`distance.air` + `volumetric`).
 */
export function validateFog12660(fogJson: unknown): ValidationResult {
  const errors: string[] = [];
  if (!isRecord(fogJson)) {
    return { valid: false, errors: ['Fog document must be a JSON object'] };
  }
  if (typeof fogJson.format_version !== 'string') {
    errors.push('Fog document missing format_version');
  }
  const settings = fogJson['minecraft:fog_settings'];
  if (!isRecord(settings)) {
    return { valid: false, errors: ["Fog document missing 'minecraft:fog_settings'"] };
  }
  if (!isRecord(settings.description) || typeof settings.description.identifier !== 'string' || !settings.description.identifier) {
    errors.push('minecraft:fog_settings.description.identifier must be a non-empty string');
  }

  if (!isRecord(settings.distance) || !isRecord(settings.distance.air)) {
    errors.push('minecraft:fog_settings.distance.air is required');
  } else {
    const air = settings.distance.air;
    if (
      typeof air.fog_start !== 'number' ||
      typeof air.fog_end !== 'number' ||
      !Number.isFinite(air.fog_start) ||
      !Number.isFinite(air.fog_end)
    ) {
      errors.push('distance.air.fog_start and fog_end must be finite numbers');
    } else if (air.fog_start < 0 || air.fog_end < 0) {
      errors.push(`distance.air.fog_start (${air.fog_start}) and fog_end (${air.fog_end}) must be >= 0`);
    } else if (air.fog_start > air.fog_end) {
      errors.push(`distance.air.fog_start (${air.fog_start}) must be <= fog_end (${air.fog_end})`);
    }
    if (air.render_distance_type !== 'fixed' && air.render_distance_type !== 'render') {
      errors.push(
        `distance.air.render_distance_type must be 'fixed' or 'render', got ${JSON.stringify(air.render_distance_type)}`,
      );
    }
    if (typeof air.fog_color !== 'string' || !/^#[0-9a-fA-F]{6}([0-9a-fA-F]{2})?$/.test(air.fog_color)) {
      errors.push(`distance.air.fog_color must be hex color string, got ${JSON.stringify(air.fog_color)}`);
    }
  }

  if (!isRecord(settings.volumetric)) {
    errors.push('minecraft:fog_settings.volumetric section is required for Vibrant Visuals / Deferred lighting');
  } else if (!isRecord(settings.volumetric.density) && !isRecord(settings.volumetric.media_coefficients)) {
    errors.push('minecraft:fog_settings.volumetric must define density and/or media_coefficients');
  }

  return { valid: errors.length === 0, errors };
}

export interface CameraPresetValidationResult extends ValidationResult {
  readonly identifier?: string;
  readonly inheritFrom?: string;
  readonly playerEffects?: boolean;
  readonly listener?: string;
  readonly extendPlayerRendering?: boolean;
}

/**
 * Validates a Bedrock 1.26.60.5 BP camera preset JSON.
 */
export function validateCameraPreset(presetJson: unknown): CameraPresetValidationResult {
  const errors: string[] = [];
  if (!isRecord(presetJson)) {
    return { valid: false, errors: ['Camera preset must be a JSON object'] };
  }
  if (typeof presetJson.format_version !== 'string') {
    errors.push('Camera preset missing format_version');
  }
  const preset = presetJson['minecraft:camera_preset'];
  if (!isRecord(preset)) {
    return { valid: false, errors: ["Camera preset missing 'minecraft:camera_preset'"] };
  }

  const identifier = typeof preset.identifier === 'string' ? preset.identifier : undefined;
  const inheritFrom = typeof preset.inherit_from === 'string' ? preset.inherit_from : undefined;

  if (!identifier) {
    errors.push('minecraft:camera_preset.identifier must be a non-empty string');
  }
  if (!inheritFrom) {
    errors.push('minecraft:camera_preset.inherit_from must be a non-empty string');
  }
  if ('player_effects' in preset && typeof preset.player_effects !== 'boolean') {
    errors.push('minecraft:camera_preset.player_effects must be a boolean');
  }
  if ('listener' in preset && preset.listener !== 'player' && preset.listener !== 'camera') {
    errors.push(`minecraft:camera_preset.listener must be 'player' or 'camera', got ${JSON.stringify(preset.listener)}`);
  }
  if ('extend_player_rendering' in preset && typeof preset.extend_player_rendering !== 'boolean') {
    errors.push('minecraft:camera_preset.extend_player_rendering must be a boolean');
  }

  return {
    valid: errors.length === 0,
    errors,
    identifier,
    inheritFrom,
    playerEffects: typeof preset.player_effects === 'boolean' ? preset.player_effects : undefined,
    listener: typeof preset.listener === 'string' ? preset.listener : undefined,
    extendPlayerRendering:
      typeof preset.extend_player_rendering === 'boolean' ? preset.extend_player_rendering : undefined,
  };
}

export interface ParticleValidationResult extends ValidationResult {
  readonly identifier?: string;
  readonly material?: string;
  readonly texture?: string;
  readonly facingCameraMode?: string;
}

export function validateParticle12660(particleJson: unknown): ParticleValidationResult {
  const errors: string[] = [];
  if (!isRecord(particleJson)) {
    return { valid: false, errors: ['Particle document must be a JSON object'] };
  }
  if (typeof particleJson.format_version !== 'string') {
    errors.push('Particle document missing format_version');
  }
  const effect = particleJson.particle_effect;
  if (!isRecord(effect)) {
    return { valid: false, errors: ["Particle document missing 'particle_effect'"] };
  }
  const desc = effect.description;
  let identifier: string | undefined;
  let material: string | undefined;
  let texture: string | undefined;
  if (!isRecord(desc) || typeof desc.identifier !== 'string' || !desc.identifier) {
    errors.push('particle_effect.description.identifier missing');
  } else {
    identifier = desc.identifier;
    if (!isRecord(desc.basic_render_parameters)) {
      errors.push('particle_effect.description.basic_render_parameters missing');
    } else {
      if (typeof desc.basic_render_parameters.material !== 'string' || !desc.basic_render_parameters.material) {
        errors.push('basic_render_parameters.material missing');
      } else {
        material = desc.basic_render_parameters.material;
      }
      if (typeof desc.basic_render_parameters.texture !== 'string' || !desc.basic_render_parameters.texture) {
        errors.push('basic_render_parameters.texture missing');
      } else {
        texture = desc.basic_render_parameters.texture;
      }
    }
  }
  let facingCameraMode: string | undefined;
  if (!isRecord(effect.components)) {
    errors.push('particle_effect.components missing');
  } else {
    const billboard = effect.components['minecraft:particle_appearance_billboard'];
    if (isRecord(billboard) && typeof billboard.facing_camera_mode === 'string') {
      facingCameraMode = billboard.facing_camera_mode;
    }
  }

  return {
    valid: errors.length === 0,
    errors,
    identifier,
    material,
    texture,
    facingCameraMode,
  };
}

export interface SoundReferenceEntry {
  readonly eventId: string;
  readonly category: string;
  readonly name: string;
  readonly stream: boolean;
  readonly is3D?: boolean;
  readonly volume?: number;
  readonly pitch?: number;
}

export interface SoundDefinitionsRPResult extends ValidationResult {
  readonly soundRefs: SoundReferenceEntry[];
  readonly eventIds: string[];
}

/**
 * Validates RP `sounds/sound_definitions.json`.
 * Enforces `stream: true` ONLY on `'music'` / `'ambient'` categories and rejects
 * `stream: true` on non-music SFX!
 */
export function validateSoundDefinitionsRP(soundDefsJson: unknown): SoundDefinitionsRPResult {
  const errors: string[] = [];
  const soundRefs: SoundReferenceEntry[] = [];
  const eventIds: string[] = [];

  if (!isRecord(soundDefsJson)) {
    return { valid: false, errors: ['RP sound_definitions.json must be a JSON object'], soundRefs, eventIds };
  }
  if (typeof soundDefsJson.format_version !== 'string') {
    errors.push('RP sound_definitions.json missing format_version');
  }
  const defs = soundDefsJson.sound_definitions;
  if (!isRecord(defs)) {
    errors.push("RP sound_definitions.json missing 'sound_definitions' object");
    return { valid: false, errors, soundRefs, eventIds };
  }

  for (const [eventId, entry] of Object.entries(defs)) {
    eventIds.push(eventId);
    if (!isRecord(entry)) {
      errors.push(`sound_definitions['${eventId}'] must be an object`);
      continue;
    }
    let category = 'neutral';
    if ('category' in entry) {
      if (typeof entry.category !== 'string' || !VALID_RP_SOUND_CATEGORIES.has(entry.category)) {
        errors.push(
          `sound_definitions['${eventId}'].category ${JSON.stringify(entry.category)} is not a valid Bedrock category`,
        );
      } else {
        category = entry.category;
      }
    }
    if (!Array.isArray(entry.sounds)) {
      errors.push(`sound_definitions['${eventId}'].sounds must be an array`);
      continue;
    }
    const isStreamAllowed = category === 'music' || category === 'ambient' || category === 'record';
    for (let i = 0; i < entry.sounds.length; i++) {
      const s = entry.sounds[i];
      if (typeof s === 'string') {
        if (s.trim().length === 0) {
          errors.push(`sound_definitions['${eventId}'].sounds[${i}] is empty`);
        } else {
          if (s.toLowerCase().endsWith('.mp3')) {
            errors.push(`sound_definitions['${eventId}'].sounds[${i}] references forbidden .mp3 '${s}'`);
          }
          soundRefs.push({ eventId, category, name: s, stream: false });
        }
      } else if (isRecord(s)) {
        if (typeof s.name !== 'string' || s.name.trim().length === 0) {
          errors.push(`sound_definitions['${eventId}'].sounds[${i}].name must be a non-empty string`);
          continue;
        }
        if (s.name.toLowerCase().endsWith('.mp3')) {
          errors.push(`sound_definitions['${eventId}'].sounds[${i}].name references forbidden .mp3 '${s.name}'`);
        }
        const stream = s.stream === true;
        if (stream && !isStreamAllowed) {
          errors.push(
            `sound_definitions['${eventId}'].sounds[${i}] sets stream:true on non-music SFX category '${category}'`,
          );
        }
        soundRefs.push({
          eventId,
          category,
          name: s.name,
          stream,
          is3D: typeof s.is3D === 'boolean' ? s.is3D : undefined,
          volume: typeof s.volume === 'number' ? s.volume : undefined,
          pitch: typeof s.pitch === 'number' ? s.pitch : undefined,
        });
      } else {
        errors.push(`sound_definitions['${eventId}'].sounds[${i}] must be a string or sound object`);
      }
    }
  }

  return { valid: errors.length === 0, errors, soundRefs, eventIds };
}

/**
 * Resolves an extensionless Bedrock RP sound path (e.g. `sounds/spd/hit`) against
 * an RP directory on disk, preferring `.ogg` then `.wav` (never `.mp3`).
 */
export function resolveRpSoundFile(
  rpRootAbs: string,
  soundName: string,
): { absPath: string; ext: '.ogg' | '.wav' } | null {
  const clean = soundName.replace(/\.(ogg|wav)$/i, '');
  const oggPath = path.join(rpRootAbs, `${clean}.ogg`);
  if (fs.existsSync(oggPath)) return { absPath: oggPath, ext: '.ogg' };
  const wavPath = path.join(rpRootAbs, `${clean}.wav`);
  if (fs.existsSync(wavPath)) return { absPath: wavPath, ext: '.wav' };
  return null;
}

/**
 * Validates BP `sounds/sound_definitions.json` against Bedrock 1.26.60.5.
 * Empirically verified on BDS 1.26.65.1: requires `{ format_version, "minecraft:server_sound_definitions": [...] }`
 * with colon-namespaced `sound_event_name` (`namespace:value`). Also tolerates legacy bare-array inputs
 * in synthetic schema tests if `allowBareArray` is enabled.
 */
export function validateSoundDefinitionsBP(
  serverSoundDefsJson: unknown,
  opts: { allowBareArray?: boolean } = {},
): ValidationResult {
  const errors: string[] = [];
  let entries: unknown[];
  let requireNamespaceColon = false;

  if (Array.isArray(serverSoundDefsJson)) {
    if (opts.allowBareArray === false) {
      return {
        valid: false,
        errors: [
          'BP sounds/sound_definitions.json must wrap entries in { format_version, "minecraft:server_sound_definitions": [...] } for BDS 1.26.60+',
        ],
      };
    }
    entries = serverSoundDefsJson;
  } else if (isRecord(serverSoundDefsJson)) {
    if (typeof serverSoundDefsJson.format_version !== 'string' || !serverSoundDefsJson.format_version.trim()) {
      errors.push('BP sounds/sound_definitions.json missing string format_version');
    }
    const defs = serverSoundDefsJson['minecraft:server_sound_definitions'];
    if (!Array.isArray(defs)) {
      return {
        valid: false,
        errors: [
          ...errors,
          'BP sounds/sound_definitions.json missing "minecraft:server_sound_definitions" array',
        ],
      };
    }
    entries = defs;
    requireNamespaceColon = true;
  } else {
    return {
      valid: false,
      errors: [
        'BP sounds/sound_definitions.json must be a { format_version, "minecraft:server_sound_definitions": [...] } document',
      ],
    };
  }

  entries.forEach((item, idx) => {
    if (!isRecord(item)) {
      errors.push(`BP sound_definitions[${idx}] must be an object`);
      return;
    }
    if (typeof item.sound_event_name !== 'string' || !/^\S+$/.test(item.sound_event_name)) {
      errors.push(`BP sound_definitions[${idx}].sound_event_name must be a non-whitespace string`);
    } else if (requireNamespaceColon && !/^[a-z0-9_.-]+:\S+$/.test(item.sound_event_name)) {
      errors.push(
        `BP sound_definitions[${idx}].sound_event_name '${item.sound_event_name}' must be prefixed with a namespace (eg. namespace:value)`,
      );
    }
    if (item.duration_info !== undefined) {
      if (!isRecord(item.duration_info)) {
        errors.push(`BP sound_definitions[${idx}].duration_info must be an object`);
      } else {
        const mode = item.duration_info.mode;
        if (mode !== 'game_time' && mode !== 'real_time') {
          errors.push(
            `BP sound_definitions[${idx}].duration_info.mode must be 'game_time' or 'real_time', got ${JSON.stringify(mode)}`,
          );
        }
        const seconds = item.duration_info.seconds;
        if (typeof seconds !== 'number' || !Number.isFinite(seconds) || seconds < 0) {
          errors.push(`BP sound_definitions[${idx}].duration_info.seconds must be a finite non-negative number`);
        }
      }
    }
    if (
      item.broadcast_range !== undefined &&
      (typeof item.broadcast_range !== 'number' || !Number.isFinite(item.broadcast_range) || item.broadcast_range < 0)
    ) {
      errors.push(`BP sound_definitions[${idx}].broadcast_range must be a non-negative number`);
    }
  });

  return { valid: errors.length === 0, errors };
}

export interface HudScreenValidationResult extends ValidationResult {
  readonly namespace?: string;
  readonly hasPlayerRenderer: boolean;
  readonly hasTitleBinding: boolean;
  readonly hasSubtitleBinding: boolean;
  readonly hasSpdNamespaceOrPrefix: boolean;
  readonly byteSliceExpressions: string[];
  readonly uiDefsPaths?: string[];
}

/**
 * Validates RP `ui/hud_screen.json` (and optional `_ui_defs.json`) for SPD custom HUD:
 *  - `hud_player_renderer` (user's live skin portrait)
 *  - `#hud_title_text_string` and `#hud_subtitle_text_string` bindings
 *  - custom SPD namespace or SPD controls
 *  - `'%.Ns'` fixed-byte slicing expressions
 */
export function validateHudScreenJson(
  hudJson: unknown,
  uiDefsJson?: unknown,
  extraUiJsons: readonly unknown[] = [],
): HudScreenValidationResult {
  const errors: string[] = [];
  const byteSliceExpressions: string[] = [];
  let hasPlayerRenderer = false;
  let hasTitleBinding = false;
  let hasSubtitleBinding = false;
  let hasSpdNamespaceOrPrefix = false;
  let namespace: string | undefined;

  if (!isRecord(hudJson)) {
    return {
      valid: false,
      errors: ['hud_screen.json must be a JSON object'],
      hasPlayerRenderer,
      hasTitleBinding,
      hasSubtitleBinding,
      hasSpdNamespaceOrPrefix,
      byteSliceExpressions,
    };
  }

  if (typeof hudJson.namespace !== 'string' || hudJson.namespace.trim().length === 0) {
    errors.push('hud_screen.json missing string namespace');
  } else {
    namespace = hudJson.namespace;
    if (/spd/i.test(namespace)) {
      hasSpdNamespaceOrPrefix = true;
    }
  }

  const walk = (node: unknown, keyName?: string): void => {
    if (keyName && /spd/i.test(keyName)) {
      hasSpdNamespaceOrPrefix = true;
    }
    if (typeof node === 'string') {
      if (node === 'hud_player_renderer') hasPlayerRenderer = true;
      if (node === '#hud_title_text_string' || node.includes('#hud_title_text_string')) hasTitleBinding = true;
      if (node === '#hud_subtitle_text_string' || node.includes('#hud_subtitle_text_string')) {
        hasSubtitleBinding = true;
      }
      if (/spd[_:.@]/i.test(node)) hasSpdNamespaceOrPrefix = true;
      const matches = node.match(/%\.\d+s/g);
      if (matches) {
        for (const m of matches) {
          byteSliceExpressions.push(m);
        }
      }
      return;
    }
    if (Array.isArray(node)) {
      for (const item of node) walk(item);
      return;
    }
    if (isRecord(node)) {
      if (node.renderer === 'hud_player_renderer') {
        hasPlayerRenderer = true;
      }
      for (const [k, v] of Object.entries(node)) {
        walk(v, k);
      }
    }
  };

  walk(hudJson);
  for (const extra of extraUiJsons) {
    walk(extra);
  }

  if (!hasPlayerRenderer) {
    errors.push("HUD UI missing 'hud_player_renderer' for user's live skin portrait");
  }
  if (!hasTitleBinding) {
    errors.push("HUD UI missing '#hud_title_text_string' binding");
  }
  if (!hasSubtitleBinding) {
    errors.push("HUD UI missing '#hud_subtitle_text_string' binding");
  }
  if (!hasSpdNamespaceOrPrefix) {
    errors.push('HUD UI missing custom SPD namespace or SPD-prefixed controls');
  }
  if (byteSliceExpressions.length === 0) {
    errors.push("HUD UI missing '%.Ns' fixed-byte slicing format expressions");
  }

  let uiDefsPaths: string[] | undefined;
  if (uiDefsJson !== undefined) {
    if (!isRecord(uiDefsJson) || !Array.isArray(uiDefsJson.ui_defs)) {
      errors.push('_ui_defs.json must contain a ui_defs array');
    } else {
      uiDefsPaths = [];
      for (const p of uiDefsJson.ui_defs) {
        if (typeof p !== 'string' || !p.endsWith('.json')) {
          errors.push(`_ui_defs.json entry '${String(p)}' must be a .json path string`);
        } else {
          uiDefsPaths.push(p);
        }
      }
    }
  }

  return {
    valid: errors.length === 0,
    errors,
    namespace,
    hasPlayerRenderer,
    hasTitleBinding,
    hasSubtitleBinding,
    hasSpdNamespaceOrPrefix,
    byteSliceExpressions,
    uiDefsPaths,
  };
}
