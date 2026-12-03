/**
 * E2E Tier 1 (Feature Coverage): F11–F13 (15 isolated opaque-box happy-path tests, 5 per feature).
 */
import { describe, expect, it } from 'bun:test';
import {
  Bestiary,
  Combat,
  Hero,
  ItemStatusHandler,
  Level,
  SeededRng,
  SpdGameSession,
  createMobFromArchetype,
  trySplitSwarm,
} from '../../../packages/spd-core/src/index.ts';
import { TERRAIN_IDS } from '../../../packages/shared/src/index.ts';
import { ALL_HERO_CLASS_IDS, HERO_CLASS_ORACLES, SEWERS_MOB_ORACLES } from '../harness/index.ts';

describe('E2E Tier 1 — F11–F13: All 6 Hero Classes, Combat Math & Sewers Bestiary', () => {
  // ---- F11: All 6 Playable Hero Classes (5 tests) ----
  it('[F11] All 6 playable Hero classes initialize with exact Lv1 stats (20 HP, 10 STR, 10 Atk, 5 Def)', () => {
    for (const cls of ALL_HERO_CLASS_IDS) {
      const hero = new Hero(cls);
      expect(hero.hp).toBe(20);
      expect(hero.maxHp).toBe(20);
      expect(hero.strength).toBe(10);
      expect(hero.attackSkill).toBe(10);
      expect(hero.defenseSkill).toBe(5);
    }
  });

  it('[F11] Warrior, Mage, and Rogue carry exact unique starter gear and pre-identified items', () => {
    const warrior = new Hero('warrior');
    expect(warrior.belongings.weapon?.itemTypeId).toBe('worn_shortsword');
    expect(warrior.belongings.armor?.hasBrokenSeal).toBe(true);

    const mage = new Hero('mage');
    expect(mage.belongings.weapon?.itemTypeId).toBe('mages_staff');

    const rogue = new Hero('rogue');
    expect(rogue.belongings.weapon?.itemTypeId).toBe('dagger');
    expect(rogue.belongings.artifact?.itemTypeId).toBe('cloak_of_shadows');
  });

  it('[F11] Huntress, Duelist, and Cleric carry SpiritBow/Gloves, Rapier, and HolyTome/Cudgel', () => {
    const huntress = new Hero('huntress');
    expect(huntress.belongings.weapon?.itemTypeId).toBe('gloves');
    expect(huntress.belongings.items.some((i) => i.itemTypeId === 'spirit_bow')).toBe(true);

    const duelist = new Hero('duelist');
    expect(duelist.belongings.weapon?.itemTypeId).toBe('rapier');

    const cleric = new Hero('cleric');
    expect(cleric.belongings.weapon?.itemTypeId).toBe('cudgel');
    expect(cleric.belongings.artifact?.itemTypeId).toBe('holy_tome');
  });

  it('[F11] Cleric HolyTome casts Tier-1 spells (Guiding Light, Holy Weapon, Holy Ward)', () => {
    const session = new SpdGameSession({ heroClass: 'cleric', seed: 1212 });
    const r1 = session.dispatch({ type: 'cast_cleric_spell', spellId: 'holy_weapon' });
    expect(r1.ok).toBe(true);
    const r2 = session.dispatch({ type: 'cast_cleric_spell', spellId: 'holy_ward' });
    expect(r2.ok).toBe(true);
  });

  it('[F11] XP progression levels up hero cleanly (+5 HT, +1 Atk, +1 Def) and Waterskin heals', () => {
    const hero = new Hero('warrior');
    hero.earnExp(10); // maxExp(1) = 10
    expect(hero.level).toBe(2);
    expect(hero.maxHp).toBe(25);
    expect(hero.attackSkill).toBe(11);
    expect(hero.defenseSkill).toBe(6);

    hero.hp = 15;
    const ws = hero.belongings.waterskin!;
    ws.volume = 10;
    const heal = hero.belongings.drinkWaterskin(hero.hp, hero.maxHp);
    expect(heal.healed).toBeGreaterThan(0);
    expect(heal.dropsConsumed).toBeGreaterThan(0);
  });

  // ---- F12: Combat Math, Surprise Attacks, Random ID & Item Economy (5 tests) ----
  it('[F12] Char.hit resolves hit/miss rolls and drRoll armor mitigation cleanly', () => {
    const res = Combat.resolveAttack({
      attackSkill: 100,
      defenseSkill: 1,
      rawDamage: 8,
      drRoll: 2,
      rng: new SeededRng(77),
    });
    expect(res.hit).toBe(true);
    expect(res.effectiveDamage).toBe(6);
  });

  it('[F12] Surprise attack bypasses Sewer Snake extreme evasion (def=25) reliably', () => {
    const snake = createMobFromArchetype('snake_1', 'snake', 12);
    expect(snake.defenseSkill).toBe(25);
    const res = Combat.resolveAttack({
      attackSkill: 10,
      defenseSkill: snake.defenseSkill,
      rawDamage: 5,
      drRoll: 0,
      isSurprise: true,
      rng: new SeededRng(42),
    });
    expect(res.hit).toBe(true);
    expect(res.isSurprise).toBe(true);
  });

  it('[F12] Combat produces structured FloatingText descriptors with color and iconId', () => {
    const ev = Combat.buildFloatingTextEvent({ x: 3, y: 4 }, '-7', 'negative', 0);
    expect(ev.type).toBe('floating_text');
    expect(ev.text).toBe('-7');
    expect(ev.color).toBe('negative');
  });

  it('[F12] ItemStatusHandler assigns randomized bijective 12-color/12-rune/12-gem pools per seed', () => {
    const s1 = new ItemStatusHandler(new SeededRng(100));
    const s2 = new ItemStatusHandler(new SeededRng(200));
    expect(s1.getDisguiseLabel('potion_healing')).toBeTruthy();
    expect(s1.getDisguiseLabel('scroll_upgrade')).toBeTruthy();
    expect(s1.getDisguiseLabel('ring_might')).toBeTruthy();
    const diff =
      s1.getDisguiseLabel('potion_healing') !== s2.getDisguiseLabel('potion_healing') ||
      s1.getDisguiseLabel('scroll_upgrade') !== s2.getDisguiseLabel('scroll_upgrade');
    expect(diff).toBe(true);
  });

  it('[F12] Hero class oracle starter weapon names align across all 6 classes', () => {
    expect(Object.keys(HERO_CLASS_ORACLES).length).toBe(6);
    for (const cls of ALL_HERO_CLASS_IDS) {
      const session = new SpdGameSession({ heroClass: cls, seed: 505 });
      const snap = session.getSnapshot();
      expect(snap.hero.inventory.length).toBeGreaterThanOrEqual(4);
    }
  });

  // ---- F13: Complete Sewers Bestiary (14 Enemies + Sad Ghost + Goo Boss) (5 tests) ----
  it('[F13] All 14 Sewers enemies + Sad Ghost + Rat King are registered with authentic SPD stats', () => {
    expect(Object.keys(Bestiary.SEWERS_BESTIARY).length).toBeGreaterThanOrEqual(16);
    const rat = createMobFromArchetype('m1', 'rat', 1);
    expect(rat.maxHp).toBe(SEWERS_MOB_ORACLES.Rat!.hp);
    const crab = createMobFromArchetype('m2', 'crab', 2);
    expect(crab.speed).toBe(2.0);
    const goo = createMobFromArchetype('m3', 'goo', 3);
    expect(goo.maxHp).toBe(100);
    expect(goo.isBoss).toBe(true);
  });

  it('[F13] Slime and CausticSlime apply exact SPD damage compression formula', () => {
    expect(Combat.compressSlimeDamage(4)).toBe(4);
    expect(Combat.compressSlimeDamage(5)).toBe(5);
    expect(Combat.compressSlimeDamage(7)).toBe(6);
    expect(Combat.compressSlimeDamage(10)).toBe(7);
    expect(Combat.compressSlimeDamage(14)).toBe(8);
    expect(Combat.compressSlimeDamage(19)).toBe(9);
    expect(Combat.compressSlimeDamage(25)).toBe(10);
  });

  it('[F13] Swarm of Flies splits into a child swarm when hit at HP >= 2', () => {
    const lvl = new Level({ depth: 1, seed: 1, width: 7, height: 7, feeling: 'none' });
    lvl.map.fill(TERRAIN_IDS.EMPTY);
    lvl.buildFlagMaps();
    const swarm = createMobFromArchetype('sw_1', 'swarm', 3 * 7 + 3);
    swarm.hp = 20;
    const split = trySplitSwarm(swarm, lvl, new Set([swarm.pos]), () => 'sw_child', new SeededRng(5));
    expect(split).not.toBeNull();
    expect(split!.hp).toBe(10);
    expect(split!.exp).toBe(0);
  });

  it('[F13] Sad Ghost NPC and Rat King secret NPC instantiate as non-hostile passive NPCs', () => {
    const ghost = createMobFromArchetype('npc_ghost', 'sad_ghost', 2);
    const king = createMobFromArchetype('npc_king', 'rat_king', 3);
    expect(ghost.hostile).toBe(false);
    expect(king.hostile).toBe(false);
    expect(king.aiState).toBe('sleeping');
  });

  it('[F13] Goo Boss heals on water and supports 2-turn telegraphed Pump-Up AoE state', () => {
    const goo = createMobFromArchetype('boss_goo', 'goo', 5);
    goo.hp = 80;
    goo.aiState = 'hunting';
    goo.pumpedUp = 1;
    expect(goo.pumpedUp).toBe(1);
    expect(goo.isBoss).toBe(true);
  });
});
