/**
 * Pure 7-bit printable ASCII fixed-byte HUD protocol for Bedrock JSON UI (`hud_screen.json`).
 *
 * Bedrock JSON UI `'%.Ns'` format strings truncate by **UTF-8 byte count**. Keeping the
 * `#hud_title_text_string` header strictly 7-bit printable ASCII (`^[\x20-\x7E]{49}$`)
 * guarantees every byte offset is exact and immune to multi-byte `§` or Spanish/UTF-8 drift.
 * Localized strings travel separately via `encodeHudSubtitle` (`#hud_subtitle_text_string`).
 */

import type { HudSnapshot, KeyCounts, LevelFeeling, QuickslotKind } from './contracts.ts';

export const HUD_TITLE_PREFIX = 'SPD:' as const;
export const HUD_TITLE_LENGTH = 49 as const;

export interface HudFieldSpan {
  readonly offset: number;
  readonly length: number;
  readonly end: number;
}

/** Exact byte spans of all 14 fields in the 49-byte ASCII HUD header. */
export const HUD_TITLE_FIELD_OFFSETS = {
  prefix: { offset: 0, length: 4, end: 4 },
  hp: { offset: 4, length: 3, end: 7 },
  maxHp: { offset: 7, length: 3, end: 10 },
  shield: { offset: 10, length: 3, end: 13 },
  exp: { offset: 13, length: 3, end: 16 },
  maxExp: { offset: 16, length: 3, end: 19 },
  level: { offset: 19, length: 2, end: 21 },
  depth: { offset: 21, length: 2, end: 23 },
  gold: { offset: 23, length: 5, end: 28 },
  danger: { offset: 28, length: 2, end: 30 },
  keys: { offset: 30, length: 3, end: 33 },
  flags: { offset: 33, length: 2, end: 35 },
  buffs: { offset: 35, length: 8, end: 43 },
  quickslots: { offset: 43, length: 6, end: 49 },
} as const satisfies Record<string, HudFieldSpan>;

export const HUD_FLAG_BITS = {
  BOSS_VISIBLE: 0x1,
  BOSS_ENRAGED: 0x2,
  FLOOR_LOCKED: 0x4,
  WORN_KEY: 0x8,
} as const;

export const FEELING_TO_CHAR: Readonly<Record<LevelFeeling, string>> = {
  none: 'N',
  chasm: 'C',
  water: 'W',
  grass: 'G',
  dark: 'D',
  large: 'L',
  traps: 'T',
  secrets: 'S',
};

export const CHAR_TO_FEELING: Readonly<Record<string, LevelFeeling>> = {
  N: 'none',
  C: 'chasm',
  W: 'water',
  G: 'grass',
  D: 'dark',
  L: 'large',
  T: 'traps',
  S: 'secrets',
};

/** Bijective 26-letter buff code table (`A`-`Z`, plus `?` unknown fallback and `.` empty pad). */
export const BUFF_ID_TO_CHAR: Readonly<Record<string, string>> = {
  holy_weapon: 'A',
  bleeding: 'B',
  cripple: 'C',
  barrier: 'D',
  haste: 'E',
  burning: 'F',
  levitation: 'G',
  hungry: 'H',
  invisibility: 'I',
  holy_ward: 'J',
  blindness: 'K',
  light: 'L',
  mind_vision: 'M',
  feather_fall: 'N',
  ooze: 'O',
  poison: 'P',
  guiding_light: 'Q',
  bless: 'R',
  starving: 'S',
  terror: 'T',
  weakness: 'U',
  chill: 'V',
  well_fed: 'W',
  paralysis: 'X',
  recharging: 'Y',
  toxic_gas: 'Z',
};

export const CHAR_TO_BUFF_ID: Readonly<Record<string, string>> = Object.fromEntries(
  Object.entries(BUFF_ID_TO_CHAR).map(([buffId, code]) => [code, buffId]),
);

const QUICKSLOT_READY_CODES: Readonly<Record<Exclude<QuickslotKind, 'empty' | 'depleted'>, string>> = {
  weapon: 'W',
  missile: 'M',
  wand: 'Z',
  artifact: 'A',
  potion: 'P',
  scroll: 'S',
  seed: 'E',
  food: 'F',
  item: 'I',
};

const CHAR_TO_QUICKSLOT: Readonly<Record<string, DecodedQuickslotState>> = {
  '.': { kind: 'empty', selected: false },
  '0': { kind: 'depleted', selected: false },
  W: { kind: 'weapon', selected: false },
  w: { kind: 'weapon', selected: true },
  M: { kind: 'missile', selected: false },
  m: { kind: 'missile', selected: true },
  Z: { kind: 'wand', selected: false },
  z: { kind: 'wand', selected: true },
  A: { kind: 'artifact', selected: false },
  a: { kind: 'artifact', selected: true },
  P: { kind: 'potion', selected: false },
  p: { kind: 'potion', selected: true },
  S: { kind: 'scroll', selected: false },
  s: { kind: 'scroll', selected: true },
  E: { kind: 'seed', selected: false },
  e: { kind: 'seed', selected: true },
  F: { kind: 'food', selected: false },
  f: { kind: 'food', selected: true },
  I: { kind: 'item', selected: false },
  i: { kind: 'item', selected: true },
};

export interface DecodedQuickslotState {
  kind: QuickslotKind;
  selected: boolean;
}

export interface DecodedHudTitle {
  hp: number;
  maxHp: number;
  shield: number;
  exp: number;
  maxExp: number;
  level: number;
  depth: number;
  gold: number;
  dangerCount: number;
  keys: KeyCounts;
  feeling: LevelFeeling;
  bossVisible: boolean;
  bossEnraged: boolean;
  floorLocked: boolean;
  /** Active buff IDs decoded from `BUF8` (`'unknown'` for `'?'` fallback codes). */
  buffIds: string[];
  /** Always length 6, matching slots 0..5. */
  quickslots: DecodedQuickslotState[];
}

export interface HudSubtitleInput {
  bossName?: string;
  bossHp?: number;
  bossMaxHp?: number;
  bossEnraged?: boolean;
  statusText?: string;
  logLine?: string;
}

function ownGet<V>(table: Readonly<Record<string, V>>, key: string): V | undefined {
  return Object.prototype.hasOwnProperty.call(table, key) ? table[key] : undefined;
}

function clampInt(value: number, min: number, max: number): number {
  if (!Number.isFinite(value)) {
    return min;
  }
  const floored = Math.floor(value);
  if (floored < min) return min;
  if (floored > max) return max;
  return floored;
}

function padDigits(value: number, width: number, max: number): string {
  return String(clampInt(value, 0, max)).padStart(width, '0');
}

function encodeBuffs(hud: HudSnapshot): string {
  const orderedIds: string[] = [];
  const seen = new Set<string>();

  const pushUnique = (rawId: string): void => {
    if (typeof rawId !== 'string') return;
    const id = rawId.trim().toLowerCase();
    if (!id || seen.has(id)) return;
    seen.add(id);
    orderedIds.push(id);
  };

  for (const buff of hud.buffs) {
    pushUnique(buff.id);
  }

  // Ensure implicit HUD status flags are represented in BUF8 if not already listed,
  // and if total buffs exceed 8, guarantee critical implicit states (blindness/starving/hungry/light)
  // are never silently truncated off the end.
  const implicitIds: string[] = [];
  if (hud.hungerState === 'starving') {
    implicitIds.push('starving');
  } else if (hud.hungerState === 'hungry') {
    implicitIds.push('hungry');
  }
  if (hud.hasTorch) {
    implicitIds.push('light');
  }
  if (hud.isBlind) {
    implicitIds.push('blindness');
  }
  for (const imp of implicitIds) {
    pushUnique(imp);
  }
  if (orderedIds.length > 8) {
    const missingCritical = implicitIds.filter((imp) => orderedIds.indexOf(imp) >= 8);
    if (missingCritical.length > 0) {
      const kept = orderedIds.slice(0, 8 - missingCritical.length);
      orderedIds.length = 0;
      orderedIds.push(...kept, ...missingCritical);
    }
  }

  let encoded = '';
  for (let i = 0; i < 8; i++) {
    const id = orderedIds[i];
    if (id === undefined) {
      encoded += '.';
    } else {
      encoded += ownGet(BUFF_ID_TO_CHAR, id) ?? '?';
    }
  }
  return encoded;
}

function encodeQuickslots(hud: HudSnapshot): string {
  const slots: Array<{ kind: QuickslotKind; selected: boolean }> = Array.from(
    { length: 6 },
    () => ({ kind: 'empty', selected: false }),
  );

  for (const qs of hud.quickslots) {
    if (Number.isInteger(qs.slotIndex) && qs.slotIndex >= 0 && qs.slotIndex < 6) {
      slots[qs.slotIndex] = { kind: qs.kind, selected: Boolean(qs.selected) };
    }
  }

  let encoded = '';
  for (let i = 0; i < 6; i++) {
    const slot = slots[i]!;
    if (slot.kind === 'empty') {
      encoded += '.';
    } else if (slot.kind === 'depleted') {
      encoded += '0';
    } else {
      const upper = ownGet(QUICKSLOT_READY_CODES, slot.kind) ?? 'I';
      encoded += slot.selected ? upper.toLowerCase() : upper;
    }
  }
  return encoded;
}

/**
 * Encodes a `HudSnapshot` into the canonical 49-byte 7-bit printable ASCII header (`SPD:...`).
 * Guaranteed to match `/^[\x20-\x7E]{49}$/` with zero spaces, control characters, or UTF-8 bytes.
 */
export function encodeHudTitle(hud: HudSnapshot): string {
  const hp = padDigits(hud.hp, 3, 999);
  const maxHp = padDigits(hud.maxHp, 3, 999);
  const shield = padDigits(hud.shield, 3, 999);
  const exp = padDigits(hud.exp, 3, 999);
  const maxExp = padDigits(hud.maxExp, 3, 999);
  const level = padDigits(hud.level, 2, 99);
  const depth = padDigits(hud.depth, 2, 99);
  const gold = padDigits(hud.gold, 5, 99999);
  const danger = padDigits(hud.dangerCount, 2, 99);

  const ironKey = padDigits(hud.keys.iron, 1, 9);
  const goldenKey = padDigits(hud.keys.golden, 1, 9);
  const crystalKey = padDigits(hud.keys.crystal, 1, 9);
  const keys = `${ironKey}${goldenKey}${crystalKey}`;

  const feelingChar = ownGet(FEELING_TO_CHAR, hud.feeling) ?? 'N';
  let flagBits = 0;
  if (hud.bossVisible) flagBits |= HUD_FLAG_BITS.BOSS_VISIBLE;
  if (hud.bossEnraged) flagBits |= HUD_FLAG_BITS.BOSS_ENRAGED;
  if (hud.floorLocked) flagBits |= HUD_FLAG_BITS.FLOOR_LOCKED;
  if (clampInt(hud.keys.worn, 0, 9) > 0) flagBits |= HUD_FLAG_BITS.WORN_KEY;
  const flagHex = flagBits.toString(16).toUpperCase();

  const buffs = encodeBuffs(hud);
  const quickslots = encodeQuickslots(hud);

  return `${HUD_TITLE_PREFIX}${hp}${maxHp}${shield}${exp}${maxExp}${level}${depth}${gold}${danger}${keys}${feelingChar}${flagHex}${buffs}${quickslots}`;
}

function parseDigits(slice: string): number | null {
  if (!/^[0-9]+$/.test(slice)) {
    return null;
  }
  return Number.parseInt(slice, 10);
}

/**
 * Strictly validates and losslessly decodes a 49-byte ASCII HUD header back into fields.
 * Returns `null` on any malformed length, prefix, non-ASCII byte, or out-of-range code.
 */
export function decodeHudTitle(encoded: string): DecodedHudTitle | null {
  if (typeof encoded !== 'string' || encoded.length !== HUD_TITLE_LENGTH) {
    return null;
  }
  if (!/^[\x20-\x7E]{49}$/.test(encoded)) {
    return null;
  }
  if (!encoded.startsWith(HUD_TITLE_PREFIX)) {
    return null;
  }

  const O = HUD_TITLE_FIELD_OFFSETS;
  const hp = parseDigits(encoded.slice(O.hp.offset, O.hp.end));
  const maxHp = parseDigits(encoded.slice(O.maxHp.offset, O.maxHp.end));
  const shield = parseDigits(encoded.slice(O.shield.offset, O.shield.end));
  const exp = parseDigits(encoded.slice(O.exp.offset, O.exp.end));
  const maxExp = parseDigits(encoded.slice(O.maxExp.offset, O.maxExp.end));
  const level = parseDigits(encoded.slice(O.level.offset, O.level.end));
  const depth = parseDigits(encoded.slice(O.depth.offset, O.depth.end));
  const gold = parseDigits(encoded.slice(O.gold.offset, O.gold.end));
  const dangerCount = parseDigits(encoded.slice(O.danger.offset, O.danger.end));

  const keysRaw = encoded.slice(O.keys.offset, O.keys.end);
  const iron = parseDigits(keysRaw.slice(0, 1));
  const golden = parseDigits(keysRaw.slice(1, 2));
  const crystal = parseDigits(keysRaw.slice(2, 3));

  if (
    hp === null ||
    maxHp === null ||
    shield === null ||
    exp === null ||
    maxExp === null ||
    level === null ||
    depth === null ||
    gold === null ||
    dangerCount === null ||
    iron === null ||
    golden === null ||
    crystal === null
  ) {
    return null;
  }

  const flagsRaw = encoded.slice(O.flags.offset, O.flags.end);
  const feeling = ownGet(CHAR_TO_FEELING, flagsRaw.charAt(0));
  const flagHexChar = flagsRaw.charAt(1);
  if (feeling === undefined || !/^[0-9A-F]$/.test(flagHexChar)) {
    return null;
  }
  const flagBits = Number.parseInt(flagHexChar, 16);

  const buffsRaw = encoded.slice(O.buffs.offset, O.buffs.end);
  const buffIds: string[] = [];
  for (let i = 0; i < buffsRaw.length; i++) {
    const ch = buffsRaw.charAt(i);
    if (ch === '.') {
      continue;
    }
    if (ch === '?') {
      buffIds.push('unknown');
      continue;
    }
    const buffId = ownGet(CHAR_TO_BUFF_ID, ch);
    if (buffId === undefined) {
      return null;
    }
    buffIds.push(buffId);
  }

  const qsRaw = encoded.slice(O.quickslots.offset, O.quickslots.end);
  const quickslots: DecodedQuickslotState[] = [];
  for (let i = 0; i < qsRaw.length; i++) {
    const decodedSlot = ownGet(CHAR_TO_QUICKSLOT, qsRaw.charAt(i));
    if (decodedSlot === undefined) {
      return null;
    }
    quickslots.push({ kind: decodedSlot.kind, selected: decodedSlot.selected });
  }

  return {
    hp,
    maxHp,
    shield,
    exp,
    maxExp,
    level,
    depth,
    gold,
    dangerCount,
    keys: {
      iron,
      golden,
      crystal,
      worn: (flagBits & HUD_FLAG_BITS.WORN_KEY) !== 0 ? 1 : 0,
    },
    feeling,
    bossVisible: (flagBits & HUD_FLAG_BITS.BOSS_VISIBLE) !== 0,
    bossEnraged: (flagBits & HUD_FLAG_BITS.BOSS_ENRAGED) !== 0,
    floorLocked: (flagBits & HUD_FLAG_BITS.FLOOR_LOCKED) !== 0,
    buffIds,
    quickslots,
  };
}

function sanitizeSingleLine(text: string): string {
  return text
    .replace(/\r\n|\r|\n|\t/g, ' ')
    .replace(/[\x00-\x1F\x7F]/g, '')
    .replace(/ {2,}/g, ' ')
    .trim();
}

/**
 * Formats localized UTF-8 text (preserving accented Spanish/Portuguese/French characters
 * and Minecraft `§` color codes) for `#hud_subtitle_text_string`.
 * Replaces newlines/tabs with spaces, strips control characters, collapses repeated spaces,
 * trims, and truncates safely to `maxLength` without splitting UTF-16 surrogate pairs.
 */
export function encodeHudSubtitle(input: string | HudSubtitleInput, maxLength: number = 256): string {
  let raw: string;
  if (typeof input === 'string') {
    raw = input;
  } else {
    const parts: string[] = [];
    const bossName = input.bossName ? sanitizeSingleLine(input.bossName) : '';
    if (bossName) {
      const hpPart =
        input.bossHp !== undefined && input.bossMaxHp !== undefined
          ? ` (${clampInt(input.bossHp, 0, 99999)}/${clampInt(input.bossMaxHp, 0, 99999)})`
          : '';
      const ragePart = input.bossEnraged ? ' §c[!]§r' : '';
      parts.push(`${bossName}${hpPart}${ragePart}`);
    }
    const statusText = input.statusText ? sanitizeSingleLine(input.statusText) : '';
    if (statusText) {
      parts.push(statusText);
    }
    const logLine = input.logLine ? sanitizeSingleLine(input.logLine) : '';
    if (logLine) {
      parts.push(logLine);
    }
    raw = parts.join(' | ');
  }

  const sanitized = sanitizeSingleLine(raw);

  const limit = Number.isFinite(maxLength) ? Math.max(0, Math.floor(maxLength)) : 256;
  if (sanitized.length <= limit) {
    return sanitized;
  }

  // Never split a UTF-16 surrogate pair or leave a dangling Bedrock `§` formatting prefix.
  let end = limit;
  while (end > 0) {
    const code = sanitized.charCodeAt(end - 1);
    if (code >= 0xd800 && code <= 0xdbff) {
      end -= 1;
    } else if (code === 0x00a7) {
      end -= 1;
    } else {
      break;
    }
  }
  return sanitized.slice(0, end).trimEnd();
}

/**
 * Quantizes any `current / max` ratio into a fixed integer step `[0..steps]`
 * for Bedrock JSON UI bar fill textures (HP, Shield, EXP, BossHealthBar) without
 * requiring floating-point division inside `hud_screen.json`.
 */
export function quantizeBarSteps(current: number, max: number, steps: number = 20): number {
  if (!Number.isFinite(current) || !Number.isFinite(max) || !Number.isFinite(steps)) {
    return 0;
  }
  const maxSteps = Math.max(1, Math.floor(steps));
  if (max <= 0 || current <= 0) {
    return 0;
  }
  if (current >= max) {
    return maxSteps;
  }
  return Math.max(1, Math.min(maxSteps, Math.round((current / max) * maxSteps)));
}

/**
 * Encodes a compact 12-byte 7-bit ASCII BossHealthBar token (`B:HHHMMMSSS` + rage flag)
 * for graphical boss bar rendering alongside the 49-byte main HUD title.
 */
export function encodeBossBarToken(hud: Pick<HudSnapshot, 'bossVisible' | 'bossEnraged' | 'bossHp' | 'bossMaxHp' | 'bossShield'>): string {
  const flag = hud.bossVisible ? (hud.bossEnraged ? '2' : '1') : '0';
  const hp = padDigits(hud.bossHp ?? 0, 3, 999);
  const maxHp = padDigits(hud.bossMaxHp ?? 0, 3, 999);
  const sh = padDigits(hud.bossShield ?? 0, 3, 999);
  return `B:${flag}${hp}${maxHp}${sh}`;
}
