import { describe, expect, test } from 'bun:test';
import {
  BUFF_ID_TO_CHAR,
  FEELING_TO_CHAR,
  HUD_TITLE_FIELD_OFFSETS,
  HUD_TITLE_LENGTH,
  HUD_TITLE_PREFIX,
  decodeHudTitle,
  encodeHudSubtitle,
  encodeHudTitle,
  type HudFieldSpan,
  type HudSnapshot,
  type LevelFeeling,
  type QuickslotKind,
} from '../src/index.ts';

function makeHud(overrides: Partial<HudSnapshot> = {}): HudSnapshot {
  return {
    heroClass: 'warrior',
    hp: 20,
    maxHp: 20,
    shield: 4,
    exp: 3,
    maxExp: 10,
    level: 1,
    strength: 10,
    depth: 1,
    gold: 125,
    dangerCount: 2,
    keys: { iron: 1, golden: 0, crystal: 0, worn: 0 },
    feeling: 'none',
    hungerState: 'fed',
    hasTorch: false,
    isBlind: false,
    bossVisible: false,
    bossEnraged: false,
    floorLocked: false,
    buffs: [],
    quickslots: [],
    ...overrides,
  };
}

describe('HUD 49-byte 7-bit ASCII protocol', () => {
  test('field offsets partition bytes 0..49 contiguously with zero gaps or overlaps', () => {
    const spans: readonly HudFieldSpan[] = Object.values(HUD_TITLE_FIELD_OFFSETS);
    let cursor = 0;
    for (const span of spans) {
      expect(span.offset).toBe(cursor);
      expect(span.end).toBe(span.offset + span.length);
      cursor = span.end;
    }
    expect(cursor).toBe(HUD_TITLE_LENGTH);
    expect(HUD_TITLE_LENGTH).toBe(49);
  });

  test('encodes strictly 49 single-byte 7-bit printable ASCII characters and round-trips losslessly', () => {
    const hud = makeHud({
      hp: 47,
      maxHp: 65,
      shield: 12,
      exp: 18,
      maxExp: 35,
      level: 6,
      depth: 5,
      gold: 4321,
      dangerCount: 3,
      keys: { iron: 2, golden: 1, crystal: 3, worn: 1 },
      feeling: 'dark',
      hungerState: 'hungry',
      hasTorch: true,
      isBlind: false,
      bossVisible: true,
      bossEnraged: true,
      floorLocked: true,
      buffs: [
        { id: 'ooze', nameKey: 'actors.buffs.ooze.name' },
        { id: 'bleeding', nameKey: 'actors.buffs.bleeding.name' },
      ],
      quickslots: [
        { slotIndex: 0, itemId: 'w1', spriteId: 'wand', kind: 'wand', selected: true },
        { slotIndex: 1, itemId: 'p1', spriteId: 'pot', kind: 'potion', selected: false },
        { slotIndex: 2, itemId: 'm1', spriteId: 'knf', kind: 'missile', selected: false },
        { slotIndex: 3, itemId: 'a1', spriteId: 'clk', kind: 'artifact', selected: true },
        { slotIndex: 4, itemId: 'd1', spriteId: 'dep', kind: 'depleted', selected: false },
        { slotIndex: 5, itemId: null, spriteId: null, kind: 'empty', selected: false },
      ],
    });

    const encoded = encodeHudTitle(hud);
    expect(encoded.length).toBe(49);
    expect(Buffer.byteLength(encoded, 'utf8')).toBe(49);
    expect(encoded).toMatch(/^[\x20-\x7E]{49}$/);
    expect(encoded.startsWith(HUD_TITLE_PREFIX)).toBe(true);

    // Simulate JSON UI '%.Ns' byte-offset slicing
    const O = HUD_TITLE_FIELD_OFFSETS;
    expect(encoded.slice(O.prefix.offset, O.prefix.end)).toBe('SPD:');
    expect(encoded.slice(O.hp.offset, O.hp.end)).toBe('047');
    expect(encoded.slice(O.maxHp.offset, O.maxHp.end)).toBe('065');
    expect(encoded.slice(O.shield.offset, O.shield.end)).toBe('012');
    expect(encoded.slice(O.exp.offset, O.exp.end)).toBe('018');
    expect(encoded.slice(O.maxExp.offset, O.maxExp.end)).toBe('035');
    expect(encoded.slice(O.level.offset, O.level.end)).toBe('06');
    expect(encoded.slice(O.depth.offset, O.depth.end)).toBe('05');
    expect(encoded.slice(O.gold.offset, O.gold.end)).toBe('04321');
    expect(encoded.slice(O.danger.offset, O.danger.end)).toBe('03');
    expect(encoded.slice(O.keys.offset, O.keys.end)).toBe('213');
    expect(encoded.slice(O.flags.offset, O.flags.end)).toBe('DF');
    expect(encoded.slice(O.buffs.offset, O.buffs.end)).toBe('OBHL....');
    expect(encoded.slice(O.quickslots.offset, O.quickslots.end)).toBe('zPMa0.');

    const decoded = decodeHudTitle(encoded);
    expect(decoded).toEqual({
      hp: 47,
      maxHp: 65,
      shield: 12,
      exp: 18,
      maxExp: 35,
      level: 6,
      depth: 5,
      gold: 4321,
      dangerCount: 3,
      keys: { iron: 2, golden: 1, crystal: 3, worn: 1 },
      feeling: 'dark',
      bossVisible: true,
      bossEnraged: true,
      floorLocked: true,
      buffIds: ['ooze', 'bleeding', 'hungry', 'light'],
      quickslots: [
        { kind: 'wand', selected: true },
        { kind: 'potion', selected: false },
        { kind: 'missile', selected: false },
        { kind: 'artifact', selected: true },
        { kind: 'depleted', selected: false },
        { kind: 'empty', selected: false },
      ],
    });
  });

  test('does not duplicate implicit status buffs when already present in hud.buffs', () => {
    const encoded = encodeHudTitle(
      makeHud({
        hungerState: 'starving',
        hasTorch: true,
        isBlind: true,
        buffs: [
          { id: 'light', nameKey: 'actors.buffs.light.name' },
          { id: 'starving', nameKey: 'actors.buffs.hunger.starving' },
        ],
      }),
    );
    const decoded = decodeHudTitle(encoded);
    expect(decoded?.buffIds).toEqual(['light', 'starving', 'blindness']);
  });

  test('round-trips all 8 feelings, all 16 flag bitmasks, all 26 known buffs, and all quickslot kinds', () => {
    for (const feeling of Object.keys(FEELING_TO_CHAR) as LevelFeeling[]) {
      const decoded = decodeHudTitle(encodeHudTitle(makeHud({ feeling })));
      expect(decoded?.feeling).toBe(feeling);
    }

    for (let bits = 0; bits < 16; bits++) {
      const bossVisible = (bits & 0x1) !== 0;
      const bossEnraged = (bits & 0x2) !== 0;
      const floorLocked = (bits & 0x4) !== 0;
      const worn = (bits & 0x8) !== 0 ? 1 : 0;
      const decoded = decodeHudTitle(
        encodeHudTitle(
          makeHud({
            bossVisible,
            bossEnraged,
            floorLocked,
            keys: { iron: 0, golden: 0, crystal: 0, worn },
          }),
        ),
      );
      expect(decoded?.bossVisible).toBe(bossVisible);
      expect(decoded?.bossEnraged).toBe(bossEnraged);
      expect(decoded?.floorLocked).toBe(floorLocked);
      expect(decoded?.keys.worn).toBe(worn);
    }

    const allBuffIds = Object.keys(BUFF_ID_TO_CHAR);
    expect(allBuffIds.length).toBe(26);
    for (let i = 0; i < allBuffIds.length; i += 8) {
      const slice = allBuffIds.slice(i, i + 8);
      const decoded = decodeHudTitle(
        encodeHudTitle(makeHud({ buffs: slice.map((id) => ({ id, nameKey: id })) })),
      );
      expect(decoded?.buffIds).toEqual(slice);
    }

    // Unknown buff encodes to '?' -> decodes to 'unknown', and >8 buffs truncate safely
    const manyBuffs = [
      ...allBuffIds.slice(0, 7).map((id) => ({ id, nameKey: id })),
      { id: 'custom_mystery_buff', nameKey: 'x' },
      { id: 'ninth_buff_dropped', nameKey: 'y' },
    ];
    const encodedMany = encodeHudTitle(makeHud({ buffs: manyBuffs }));
    expect(encodedMany.length).toBe(49);
    const decodedMany = decodeHudTitle(encodedMany);
    expect(decodedMany?.buffIds).toEqual([...allBuffIds.slice(0, 7), 'unknown']);

    const kinds: QuickslotKind[] = [
      'weapon',
      'missile',
      'wand',
      'artifact',
      'potion',
      'scroll',
      'seed',
      'food',
      'item',
    ];
    for (const kind of kinds) {
      for (const selected of [false, true]) {
        const decoded = decodeHudTitle(
          encodeHudTitle(
            makeHud({
              quickslots: [{ slotIndex: 2, itemId: 'x', spriteId: 'x', kind, selected }],
            }),
          ),
        );
        expect(decoded?.quickslots[2]).toEqual({ kind, selected });
      }
    }
  });

  test('safely clamps negative, overflow, fractional, and non-finite numeric fields', () => {
    const encoded = encodeHudTitle(
      makeHud({
        hp: -50,
        maxHp: 12345,
        shield: Number.NaN,
        exp: 19.9,
        maxExp: Number.POSITIVE_INFINITY,
        level: 250,
        depth: -4,
        gold: 9999999,
        dangerCount: Number.NEGATIVE_INFINITY,
        keys: { iron: 15, golden: -2, crystal: Number.NaN, worn: 5 },
      }),
    );
    expect(encoded.length).toBe(49);
    expect(encoded).toMatch(/^[\x20-\x7E]{49}$/);
    const decoded = decodeHudTitle(encoded);
    expect(decoded).toMatchObject({
      hp: 0,
      maxHp: 999,
      shield: 0,
      exp: 19,
      maxExp: 0,
      level: 99,
      depth: 0,
      gold: 99999,
      dangerCount: 0,
      keys: { iron: 9, golden: 0, crystal: 0, worn: 1 },
    });
  });

  test('decodeHudTitle returns null on every malformed input without throwing', () => {
    const valid = encodeHudTitle(makeHud());
    expect(decodeHudTitle(valid)).not.toBeNull();
    expect(decodeHudTitle('')).toBeNull();
    expect(decodeHudTitle(valid.slice(0, 48))).toBeNull();
    expect(decodeHudTitle(valid + '0')).toBeNull();
    expect(decodeHudTitle('BAD:' + valid.slice(4))).toBeNull();
    // Non-ASCII UTF-8 char (same code-unit length 49)
    expect(decodeHudTitle(valid.slice(0, 48) + '§')).toBeNull();
    expect(decodeHudTitle(valid.slice(0, 48) + 'ñ')).toBeNull();
    // Control char
    expect(decodeHudTitle(valid.slice(0, 48) + '\n')).toBeNull();
    // Non-digit in HP field
    expect(decodeHudTitle(valid.slice(0, 4) + 'abc' + valid.slice(7))).toBeNull();
    // Invalid feeling char
    expect(decodeHudTitle(valid.slice(0, 33) + 'Z' + valid.slice(34))).toBeNull();
    // Lowercase hex flag nibble rejected
    expect(decodeHudTitle(valid.slice(0, 34) + 'f' + valid.slice(35))).toBeNull();
    // Invalid buff char
    expect(decodeHudTitle(valid.slice(0, 35) + '!' + valid.slice(36))).toBeNull();
    // Invalid quickslot char
    expect(decodeHudTitle(valid.slice(0, 43) + '!' + valid.slice(44))).toBeNull();
  });

  test('encodeHudSubtitle preserves localized UTF-8 and § codes while stripping control chars', () => {
    const raw = '§6¡Has encontrado una\n\tpoción\x07 de curación!§r   ';
    expect(encodeHudSubtitle(raw)).toBe('§6¡Has encontrado una poción de curación!§r');

    const bossSub = encodeHudSubtitle({
      bossName: 'Goo',
      bossHp: 45,
      bossMaxHp: 100,
      bossEnraged: true,
      logLine: '¡Goo está cargando su ataque!',
    });
    expect(bossSub).toBe('Goo (45/100) §c[!]§r | ¡Goo está cargando su ataque!');

    expect(encodeHudSubtitle('abcdefghij', 5)).toBe('abcde');
    expect(encodeHudSubtitle('abc', 0)).toBe('');
  });

  test('guards all lookup tables against Object.prototype property injection without throwing or breaking 49-byte ASCII', () => {
    const protoKeys = ['constructor', '__proto__', 'toString', 'valueOf', 'hasOwnProperty'] as const;

    for (const key of protoKeys) {
      // Buff ID injection (no cast required: BuffSnapshot.id is string)
      const buffEncoded = encodeHudTitle(makeHud({ buffs: [{ id: key, nameKey: 'x' }] }));
      expect(buffEncoded.length).toBe(49);
      expect(Buffer.byteLength(buffEncoded, 'utf8')).toBe(49);
      expect(buffEncoded).toMatch(/^[\x20-\x7E]{49}$/);
      expect(decodeHudTitle(buffEncoded)?.buffIds).toEqual(['unknown']);

      // Feeling injection
      const feelingEncoded = encodeHudTitle(makeHud({ feeling: key as LevelFeeling }));
      expect(feelingEncoded.length).toBe(49);
      expect(feelingEncoded).toMatch(/^[\x20-\x7E]{49}$/);
      expect(decodeHudTitle(feelingEncoded)?.feeling).toBe('none');

      // Quickslot kind injection (unselected & selected — must never throw TypeError)
      for (const selected of [false, true]) {
        const qsEncoded = encodeHudTitle(
          makeHud({
            quickslots: [
              {
                slotIndex: 0,
                itemId: 'x',
                spriteId: 'x',
                kind: key as QuickslotKind,
                selected,
              },
            ],
          }),
        );
        expect(qsEncoded.length).toBe(49);
        expect(qsEncoded).toMatch(/^[\x20-\x7E]{49}$/);
        expect(decodeHudTitle(qsEncoded)?.quickslots[0]).toEqual({ kind: 'item', selected });
      }
    }

    // Combined hostile snapshot with all prototype keys at once
    const combined = encodeHudTitle(
      makeHud({
        feeling: 'constructor' as LevelFeeling,
        buffs: protoKeys.map((key) => ({ id: key, nameKey: key })),
        quickslots: [
          { slotIndex: 0, itemId: 'a', spriteId: 'a', kind: 'constructor' as QuickslotKind, selected: true },
          { slotIndex: 1, itemId: 'b', spriteId: 'b', kind: '__proto__' as QuickslotKind, selected: false },
          { slotIndex: 2, itemId: 'c', spriteId: 'c', kind: 'toString' as QuickslotKind, selected: true },
        ],
      }),
    );
    expect(combined.length).toBe(49);
    expect(combined).toMatch(/^[\x20-\x7E]{49}$/);
    const decoded = decodeHudTitle(combined);
    expect(decoded).not.toBeNull();
    expect(decoded?.feeling).toBe('none');
    expect(decoded?.buffIds).toEqual(['unknown', 'unknown', 'unknown', 'unknown', 'unknown']);
    expect(decoded?.quickslots.slice(0, 3)).toEqual([
      { kind: 'item', selected: true },
      { kind: 'item', selected: false },
      { kind: 'item', selected: true },
    ]);
  });

  test('encodeHudSubtitle never splits UTF-16 surrogate pairs on truncation and trims whitespace-only bossName', () => {
    const hasLoneSurrogate = (s: string): boolean => {
      for (let i = 0; i < s.length; i++) {
        const c = s.charCodeAt(i);
        if (c >= 0xd800 && c <= 0xdbff) {
          const next = i + 1 < s.length ? s.charCodeAt(i + 1) : 0;
          if (next < 0xdc00 || next > 0xdfff) return true;
          i++;
        } else if (c >= 0xdc00 && c <= 0xdfff) {
          return true;
        }
      }
      return false;
    };

    // Surrogate pair '🔥' straddling the 256-code-unit boundary (index 255..256)
    const straddling = 'a'.repeat(255) + '🔥';
    const truncated = encodeHudSubtitle(straddling, 256);
    expect(truncated).toBe('a'.repeat(255));
    expect(hasLoneSurrogate(truncated)).toBe(false);

    // Exact fit keeps the complete surrogate pair intact
    const exactFit = 'a'.repeat(254) + '🔥';
    expect(encodeHudSubtitle(exactFit, 256)).toBe(exactFit);
    expect(hasLoneSurrogate(encodeHudSubtitle(exactFit, 256))).toBe(false);

    // maxLength = 1 on a 2-unit emoji produces '' rather than a lone high surrogate
    expect(encodeHudSubtitle('🔥', 1)).toBe('');
    expect(hasLoneSurrogate(encodeHudSubtitle('🔥', 1))).toBe(false);

    // Trailing space exposed after stepping back before a high surrogate is trimmed
    expect(encodeHudSubtitle('a'.repeat(254) + ' 🔥', 256)).toBe('a'.repeat(254));

    // Whitespace-only bossName does not emit bare '(50/100)'
    expect(encodeHudSubtitle({ bossName: '   ', bossHp: 50, bossMaxHp: 100 })).toBe('');
    expect(
      encodeHudSubtitle({
        bossName: '\t\n  ',
        bossHp: 50,
        bossMaxHp: 100,
        bossEnraged: true,
        logLine: '¡Golpe crítico!',
      }),
    ).toBe('¡Golpe crítico!');
    expect(
      encodeHudSubtitle({
        bossName: '  Goo  ',
        bossHp: 50,
        bossMaxHp: 100,
        statusText: '   ',
        logLine: '  ¡Cargando!  ',
      }),
    ).toBe('Goo (50/100) | ¡Cargando!');
  });
});
