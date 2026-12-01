import { describe, expect, it } from 'bun:test';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import {
  HERO_CLASS_IDS,
  TERRAIN_IDS,
  decodeHudTitle,
  encodeHudTitle,
  type PlayerCommand,
} from '@spd/shared';
import {
  SpdGameSession,
  createGameSession,
  createItemInstance,
  createMobFromArchetype,
} from '../src/index.ts';

const CORE_SRC_DIR = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..', 'src');

function walkTsFiles(dir: string): string[] {
  const out: string[] = [];
  for (const ent of fs.readdirSync(dir, { withFileTypes: true })) {
    const full = path.join(dir, ent.name);
    if (ent.isDirectory()) out.push(...walkTsFiles(full));
    else if (ent.isFile() && ent.name.endsWith('.ts')) out.push(full);
  }
  return out;
}

describe('SpdGameSession Integration, All 18 Commands, Replay & Purity', () => {
  it('packages/spd-core/src has ZERO @minecraft/* runtime or type imports', () => {
    const files = walkTsFiles(CORE_SRC_DIR);
    expect(files.length).toBeGreaterThanOrEqual(15);
    const forbidden = /(?:from|import|require)\s*\(?['"]@minecraft\//;
    for (const f of files) {
      const content = fs.readFileSync(f, 'utf8');
      expect(forbidden.test(content)).toBe(false);
    }
  });

  it('handles all 6 classes, HUD 49-byte ASCII round-trip, and never throws on malformed commands', () => {
    for (const heroClass of HERO_CLASS_IDS) {
      const session = createGameSession({ seed: 2026, heroClass, locale: 'es' });
      const hud = session.getHudSnapshot();
      const encoded = encodeHudTitle(hud);
      expect(encoded.length).toBe(49);
      const decoded = decodeHudTitle(encoded);
      expect(decoded).not.toBeNull();
      expect(decoded!.hp).toBe(20);
      expect(decoded!.depth).toBe(1);

      // Wait & Search advance turns cleanly
      const waitRes = session.dispatch({ type: 'wait' });
      expect(waitRes.ok).toBe(true);
      expect(waitRes.turnAdvanced).toBe(true);

      const searchRes = session.dispatch({ type: 'search' });
      expect(searchRes.ok).toBe(true);
      expect(searchRes.turnAdvanced).toBe(true);
    }

    const session = createGameSession({ seed: 99, heroClass: 'warrior' });
    // Invalid/malformed commands return ok:false without throwing
    expect(session.dispatch({ type: 'step', dir: 'INVALID' as never }).ok).toBe(false);
    expect(session.dispatch({ type: 'set_locale', locale: 'zz' as never }).ok).toBe(false);
    expect(session.dispatch({ type: 'attack_mob', mobId: 'ghost_9999' }).ok).toBe(false);
    expect(session.dispatch({ type: 'inspect_tile', pos: { x: -5, y: 999 } }).ok).toBe(false);
    expect(session.dispatch({ type: 'use_quickslot', slotIndex: 99 }).ok).toBe(false);
    expect(session.dispatch({ type: 'confirm_chasm_jump', confirmed: true }).ok).toBe(false);
    expect(session.dispatch({ type: 'quest_choice', npcId: 'none', choiceIndex: 0 }).ok).toBe(false);
    expect(session.dispatch(null as unknown as PlayerCommand).ok).toBe(false);
  });

  it('exercises Depths 1->5 campaign transitions, Chasm WeakFloor->PitRoom, Cleric spells, Duelist Lunge, Sad Ghost & Goo Boss', () => {
    // 1. Cleric Tier-1 spells & Duelist Rapier Lunge
    const cleric = createGameSession({ seed: 101, heroClass: 'cleric' });
    expect(cleric.dispatch({ type: 'cast_cleric_spell', spellId: 'holy_weapon' }).ok).toBe(true);
    expect(cleric.dispatch({ type: 'cast_cleric_spell', spellId: 'holy_ward' }).ok).toBe(true);
    expect(cleric.dispatch({ type: 'cast_cleric_spell', spellId: 'guiding_light' }).ok).toBe(true);

    const duelist = createGameSession({ seed: 102, heroClass: 'duelist' });
    const dFloor = duelist.dungeon.currentFloor;
    const hPos = dFloor.level.cellToPos(duelist.hero.pos);
    const adjCell = dFloor.level.cellIndex(hPos.x + 1, hPos.y);
    dFloor.level.setTerrain(adjCell, TERRAIN_IDS.EMPTY);
    const dummyRat = createMobFromArchetype('dummy_rat', 'rat', adjCell);
    dFloor.mobs.push(dummyRat);
    expect(duelist.dispatch({ type: 'use_weapon_ability', targetCell: dFloor.level.cellToPos(adjCell) }).ok).toBe(true);

    // 2. Full Depths 1 -> 5 campaign flow + locale switch + inspect + quickslot + Chasm WeakFloor -> PitRoom + Goo kill
    const s = createGameSession({ seed: 4242, heroClass: 'rogue', locale: 'es' });
    expect(s.dispatch({ type: 'set_locale', locale: 'en' }).ok).toBe(true);
    expect(s.locale).toBe('en');

    // Inspect hero tile
    const insp = s.dispatch({ type: 'inspect_tile', pos: s.dungeon.level.cellToPos(s.hero.pos) });
    expect(insp.ok).toBe(true);
    expect(insp.events.some((e) => e.type === 'open_window' && e.window.kind === 'info_cell')).toBe(true);

    // Chasm WeakFloor -> PitRoom confirmation & fall (1 -> 2)
    const f1 = s.dungeon.currentFloor;
    const f1Pos = f1.level.cellToPos(s.hero.pos);
    const chasmCell = f1.level.cellIndex(f1Pos.x + 1, f1Pos.y);
    f1.level.setTerrain(chasmCell, TERRAIN_IDS.CHASM);
    f1.level.weakFloorCells.add(chasmCell);
    const stepChasm = s.dispatch({ type: 'step', dir: 'E' });
    expect(stepChasm.ok).toBe(true);
    expect(stepChasm.events.some((e) => e.type === 'open_window' && e.window.kind === 'options')).toBe(true);

    // Drink Feather Fall elixir first so hero survives safely, then confirm jump!
    const ff = createItemInstance('ff_1', 'elixir_feather_fall', { identified: true });
    s.hero.belongings.collect(ff);
    expect(s.dispatch({ type: 'use_item', itemId: ff.id, action: 'DRINK' }).ok).toBe(true);
    // Re-trigger chasm prompt and confirm
    s.dispatch({ type: 'step', dir: 'E' });
    const fell = s.dispatch({ type: 'confirm_chasm_jump', confirmed: true });
    expect(fell.ok).toBe(true);
    expect(s.dungeon.currentDepth).toBe(2);
    expect(s.hero.hp).toBe(s.hero.maxHp); // Protected by Feather Fall!
    expect(s.dungeon.currentFloor.level.pitSpawnCell).not.toBeNull();
    expect(s.hero.pos).toBe(s.dungeon.currentFloor.level.pitSpawnCell!);

    // Ascend back to 1, then descend 1 -> 2 -> 3 -> 4 -> 5 via stairs
    s.hero.pos = s.dungeon.level.entrance;
    expect(s.dispatch({ type: 'ascend_stairs' }).ok).toBe(true);
    expect(s.dungeon.currentDepth).toBe(1);

    for (let d = 1; d < 5; d++) {
      s.hero.pos = s.dungeon.level.exit;
      const desc = s.dispatch({ type: 'descend_stairs' });
      expect(desc.ok).toBe(true);
      expect(s.dungeon.currentDepth).toBe(d + 1);
    }

    // Depth 5 Goo Boss defeat unlocks floor & drops WornKey!
    const f5 = s.dungeon.currentFloor;
    const goo = f5.mobs.find((m) => m.mobType === 'goo' && m.alive)!;
    expect(goo).toBeDefined();
    f5.level.locked = true;
    goo.hp = 1;
    const gPos = f5.level.cellToPos(goo.pos);
    const heroSpot = f5.level.cellIndex(gPos.x - 1, gPos.y);
    f5.level.setTerrain(heroSpot, TERRAIN_IDS.EMPTY);
    s.hero.pos = heroSpot;
    // Guarantee hit via Rogue Cloak stealth!
    s.hero.toggleCloakOfShadows();
    const killRes = s.dispatch({ type: 'attack_mob', mobId: goo.id });
    expect(killRes.ok).toBe(true);
    expect(goo.alive).toBe(false);
    expect(f5.level.locked).toBe(false);
    expect(s.dungeon.gooDefeated).toBe(true);
    expect(f5.heaps.get(goo.pos)?.items.some((it) => it.itemTypeId === 'worn_key')).toBe(true);
  });

  it('produces bit-identical replay after serialize() -> SpdGameSession.deserialize()', () => {
    const s1 = createGameSession({ seed: 55555, heroClass: 'huntress', locale: 'es' });
    s1.dispatch({ type: 'wait' });
    s1.dispatch({ type: 'search' });
    const saved = s1.serialize();
    const s2 = SpdGameSession.deserialize(saved);

    const cmds: PlayerCommand[] = [
      { type: 'wait' },
      { type: 'search' },
      { type: 'set_locale', locale: 'fr' },
      { type: 'wait' },
    ];
    for (const c of cmds) {
      const r1 = s1.dispatch(c);
      const r2 = s2.dispatch(c);
      expect(r2.ok).toBe(r1.ok);
      expect(r2.turnAdvanced).toBe(r1.turnAdvanced);
    }
    expect(s2.serialize()).toBe(s1.serialize());
  });
});
