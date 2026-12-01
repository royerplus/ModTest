import { describe, expect, test } from 'bun:test';
import { createHash } from 'node:crypto';
import { readFileSync, readdirSync, statSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import {
  DIRECTION8_DELTAS,
  DIRECTION8_LIST,
  HERO_CLASS_IDS,
  type CommandResult,
  type DomainEvent,
  type HudSnapshot,
  type PlayerCommand,
  type WindowDescriptor,
} from '../src/index.ts';

const REPO_ROOT = resolve(dirname(fileURLToPath(import.meta.url)), '../../..');

function collectTsFiles(dir: string): string[] {
  const out: string[] = [];
  for (const entry of readdirSync(dir)) {
    const full = join(dir, entry);
    const st = statSync(full);
    if (st.isDirectory()) {
      out.push(...collectTsFiles(full));
    } else if (entry.endsWith('.ts')) {
      out.push(full);
    }
  }
  return out;
}

describe('Shared contracts, purity & licensing compliance', () => {
  test('packages/shared/src has ZERO @minecraft/* imports', () => {
    const srcFiles = collectTsFiles(resolve(REPO_ROOT, 'packages/shared/src'));
    expect(srcFiles.length).toBeGreaterThanOrEqual(6);
    for (const file of srcFiles) {
      const content = readFileSync(file, 'utf8');
      expect(content).not.toMatch(/from\s+['"]@minecraft\//);
      expect(content).not.toMatch(/import\s+['"]@minecraft\//);
    }
  });

  test('HERO_CLASS_IDS covers all 6 playable classes and DIRECTION8_DELTAS is geometrically consistent', () => {
    expect(HERO_CLASS_IDS).toEqual(['warrior', 'mage', 'rogue', 'huntress', 'duelist', 'cleric']);
    expect(DIRECTION8_LIST.length).toBe(8);

    const opposites: ReadonlyArray<[typeof DIRECTION8_LIST[number], typeof DIRECTION8_LIST[number]]> = [
      ['N', 'S'],
      ['E', 'W'],
      ['NE', 'SW'],
      ['NW', 'SE'],
    ];
    for (const [a, b] of opposites) {
      expect(DIRECTION8_DELTAS[a].x + DIRECTION8_DELTAS[b].x).toBe(0);
      expect(DIRECTION8_DELTAS[a].y + DIRECTION8_DELTAS[b].y).toBe(0);
    }
  });

  test('all 18 DomainEvent variants, PlayerCommand union & WindowDescriptor typecheck and round-trip JSON', () => {
    const hud: HudSnapshot = {
      heroClass: 'cleric',
      hp: 20,
      maxHp: 20,
      shield: 0,
      exp: 0,
      maxExp: 10,
      level: 1,
      strength: 10,
      depth: 1,
      gold: 0,
      dangerCount: 0,
      keys: { iron: 0, golden: 0, crystal: 0, worn: 0 },
      feeling: 'none',
      hungerState: 'fed',
      hasTorch: false,
      isBlind: false,
      bossVisible: false,
      bossEnraged: false,
      floorLocked: false,
      buffs: [],
      quickslots: [],
    };

    const chasmWindow: WindowDescriptor = {
      kind: 'options',
      id: 'chasm_confirm',
      titleKey: 'levels.features.chasm.chasm',
      messageKey: 'levels.features.chasm.jump',
      options: [
        { id: 'yes', labelKey: 'levels.features.chasm.yes' },
        { id: 'no', labelKey: 'levels.features.chasm.no' },
      ],
      guardSeconds: 0.2,
      cancelable: true,
    };

    const events: DomainEvent[] = [
      {
        type: 'level_changed',
        depth: 1,
        region: 'sewers',
        mode: 'start',
        width: 32,
        height: 32,
        feeling: 'none',
      },
      { type: 'tile_updated', pos: { x: 1, y: 1 }, terrain: 1, vis: 2 },
      {
        type: 'fov_updated',
        viewDistance: 8,
        isDarkFloor: false,
        hasTorch: false,
        isBlind: false,
        changedTiles: [{ pos: { x: 1, y: 1 }, terrain: 1, vis: 2 }],
        visibleMobIds: ['mob_1'],
      },
      { type: 'hero_moved', from: { x: 1, y: 1 }, to: { x: 2, y: 2 }, durationTicks: 4, terrain: 1 },
      {
        type: 'mob_spawned',
        mob: {
          id: 'mob_1',
          entityTypeId: 'spd:rat',
          nameKey: 'actors.mobs.rat.name',
          pos: { x: 5, y: 5 },
          hp: 8,
          maxHp: 8,
          anim: 'sleep',
          aiState: 'sleeping',
          inFov: true,
          hostile: true,
          buffs: [],
        },
      },
      {
        type: 'mob_moved',
        mobId: 'mob_1',
        from: { x: 5, y: 5 },
        to: { x: 4, y: 5 },
        anim: 'run',
      },
      {
        type: 'mob_updated',
        mob: {
          id: 'mob_1',
          entityTypeId: 'spd:rat',
          nameKey: 'actors.mobs.rat.name',
          pos: { x: 4, y: 5 },
          hp: 3,
          maxHp: 8,
          anim: 'idle',
          aiState: 'hunting',
          inFov: true,
          hostile: true,
          buffs: [],
        },
      },
      { type: 'mob_died', mobId: 'mob_1', pos: { x: 4, y: 5 }, xp: 1 },
      { type: 'door_toggled', pos: { x: 3, y: 3 }, open: true },
      {
        type: 'item_heap_updated',
        pos: { x: 4, y: 5 },
        topItemSpriteId: 'dewdrop',
        count: 1,
        heapType: 'heap',
      },
      { type: 'floating_text', pos: { x: 4, y: 5 }, text: '5', color: 'negative', iconId: '0' },
      { type: 'sound', soundId: 'spd.hit_slash', pos: { x: 4, y: 5 }, pitch: 1, volume: 1 },
      { type: 'music', trackId: 'spd.music.sewers_1', fadeSeconds: 1.5 },
      { type: 'open_window', window: chasmWindow },
      { type: 'log', messageKey: 'actors.char.defeat', params: { name: 'rat' }, color: 'positive' },
      { type: 'boss_bar', visible: true, nameKey: 'actors.mobs.goo.name', hp: 100, maxHp: 100, enraged: false },
      { type: 'hero_died', causeKey: 'actors.mobs.rat.name', depth: 1, level: 1, gold: 0 },
      { type: 'hud_dirty', hud },
    ];

    const commands: PlayerCommand[] = [
      { type: 'step', dir: 'NE' },
      { type: 'wait', rest: false },
      { type: 'search' },
      { type: 'attack_mob', mobId: 'mob_1' },
      { type: 'approach_mob', mobId: 'mob_1' },
      { type: 'interact_tile', pos: { x: 2, y: 2 } },
      { type: 'use_item', itemId: 'item_1', action: 'drink' },
      { type: 'use_quickslot', slotIndex: 0 },
      { type: 'confirm_chasm_jump', confirmed: true },
      { type: 'descend_stairs' },
      { type: 'ascend_stairs' },
      { type: 'quest_choice', npcId: 'ghost_1', choiceIndex: 0 },
      { type: 'set_locale', locale: 'es' },
      { type: 'assign_quickslot', slotIndex: 1, itemId: 'item_2' },
      { type: 'cast_cleric_spell', spellId: 'guiding_light', targetCell: { x: 4, y: 5 } },
      { type: 'use_weapon_ability', targetCell: { x: 3, y: 2 } },
      { type: 'inspect_mob', mobId: 'mob_1' },
      { type: 'inspect_tile', pos: { x: 4, y: 5 } },
    ];

    const result: CommandResult = { ok: true, events, turnAdvanced: true };
    expect(new Set(events.map((e) => e.type)).size).toBe(18);
    expect(new Set(commands.map((c) => c.type)).size).toBe(18);
    expect(JSON.parse(JSON.stringify(result))).toEqual(result);
  });

  test('LICENSE matches upstream GPLv3 byte-for-byte and CREDITS.md retains all required attributions', () => {
    const licenseBytes = readFileSync(resolve(REPO_ROOT, 'LICENSE'));
    const upstreamBytes = readFileSync(resolve(REPO_ROOT, '.cache/spd-upstream/LICENSE.txt'));
    const licenseSha = createHash('sha256').update(licenseBytes).digest('hex');
    const upstreamSha = createHash('sha256').update(upstreamBytes).digest('hex');
    expect(licenseSha).toBe('d0495053051967ebe76fb1facd287d79d1ed800da1be75cf501a556bc39a0472');
    expect(licenseSha).toBe(upstreamSha);

    const credits = readFileSync(resolve(REPO_ROOT, 'CREDITS.md'), 'utf8');
    const requiredAttributions = [
      'Evan Debenham',
      'Aleksandar Komitov',
      'Lumine Haaristo',
      'PumpkinVolt',
      'Celesti',
      'Alastair Braun',
      'Watabou',
      'Oleg Dolya',
      'Brian Walker',
      'Brogue',
      'Cube Code',
      'libGDX',
      'Edu García',
      'Kevin MacMartin',
      'Transifex',
      // All 5 CC-BY Freesound credits
      'SFX ATTACK SWORD 001.wav',
      'JoelAudio',
      'Pack: Slingshots and Longbows',
      'saturdaysoundguy',
      'Cracking/Crunching, A.wav',
      'InspectorJ',
      'Extracting a sword.mp3',
      'Taira Komori',
      'Pack: Uni Sound Library',
      'timmy h123',
      // All 12 CC0 Freesound credits
      'Pack: Movie Foley: Swords',
      'Black Snow',
      'machine gun shot 2.flac',
      'm240h machine gun burst 4.flac',
      'qubodup',
      'Pack: Onomatopoeia',
      'Adam N',
      'Pack: Watermelon',
      'lolamadeus',
      'metal chain',
      'Mediapaja2009',
      'Pack: Sword Clashes Pack',
      'JohnBuhr',
      'Pack: Metal Clangs and Pings',
      'wilhellboy',
      'Pack: Stabbing Stomachs & Crushing Skulls',
      'TheFilmLook',
      'Sheep bleating',
      'zachrau',
      'Lemon,Juicy,Squeeze,Fruit.wav',
      'Lemon,Squeeze,Squishy,Fruit.wav',
      'Filipe Chagas',
    ];

    for (const marker of requiredAttributions) {
      expect(credits).toContain(marker);
    }
  });
});
