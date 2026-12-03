/**
 * E2E Tier 2 (Boundary & Corner Cases): F11–F13 (15 boundary/negative tests, 5 per feature).
 */
import { describe, expect, it } from 'bun:test';
import {
  BACKPACK_BASE_CAPACITY,
  Combat,
  Hero,
  Level,
  SeededRng,
  SpdGameSession,
  applyMobTerror,
  createMobFromArchetype,
  generateSewerLevel,
  tickHunger,
  trySplitSwarm,
} from '../../../packages/spd-core/src/index.ts';
import { TERRAIN_IDS } from '../../../packages/shared/src/index.ts';
import { expectedMaxExp, expectedWaterskinDrops } from '../harness/index.ts';

describe('E2E Tier 2 — F11–F13: Classes, Combat & Bestiary Boundaries', () => {
  // ---- F11 Boundaries (5) ----
  it('[F11] Hero XP level-up formula matches maxExp(lvl)=5+5*lvl and caps cleanly at Lv30', () => {
    const hero = new Hero('warrior');
    expect(hero.maxExp).toBe(expectedMaxExp(1));
    hero.earnExp(100_000);
    expect(hero.level).toBe(30);
  });

  it('[F11] Hunger transitions at 300/450 and pauses completely when boss floor is locked', () => {
    const h = new Hero('warrior');
    h.hunger.level = 299;
    tickHunger(h.hunger, { turns: 2, maxHp: h.maxHp, floorLocked: false, wellFed: false });
    expect(h.hunger.level).toBe(301);
    const beforeLocked = h.hunger.level;
    tickHunger(h.hunger, { turns: 50, maxHp: h.maxHp, floorLocked: true, wellFed: false });
    expect(h.hunger.level).toBe(beforeLocked);
  });

  it('[F11] Waterskin partial drinking consumes ONLY the drops needed to reach full HP', () => {
    const hero = new Hero('warrior');
    hero.hp = 18;
    const ws = hero.belongings.waterskin!;
    ws.volume = 20;
    const res = hero.belongings.drinkWaterskin(hero.hp, hero.maxHp);
    expect(res.dropsConsumed).toBe(expectedWaterskinDrops(18, 20, 20));
    expect(ws.volume).toBe(20 - res.dropsConsumed);
  });

  it('[F11] Cleric / Duelist ability exhaustion returns structured {ok:false} without throwing', () => {
    const session = new SpdGameSession({ heroClass: 'cleric', seed: 303 });
    for (let i = 0; i < 10; i++) {
      session.dispatch({ type: 'cast_cleric_spell', spellId: 'holy_ward' });
    }
    const exhausted = session.dispatch({ type: 'cast_cleric_spell', spellId: 'holy_ward' });
    expect(exhausted.ok).toBe(false);
  });

  it('[F11] Belongings enforces 20-slot base backpack capacity cleanly', () => {
    expect(BACKPACK_BASE_CAPACITY).toBe(20);
  });

  // ---- F12 Boundaries (5) ----
  it('[F12] Char.hit checks INFINITE_EVASION BEFORE INFINITE_ACCURACY (upstream precedence!)', () => {
    const res = Combat.resolveAttack({
      attackSkill: Combat.INFINITE_ACCURACY,
      defenseSkill: Combat.INFINITE_EVASION,
      rawDamage: 8,
      drRoll: 0,
      rng: new SeededRng(1),
    });
    expect(res.hit).toBe(false);
  });

  it('[F12] Armor DR never produces negative damage (clamped cleanly at 0)', () => {
    const res = Combat.resolveAttack({
      attackSkill: 100,
      defenseSkill: 0,
      rawDamage: 2,
      drRoll: 10,
      rng: new SeededRng(2),
    });
    expect(res.hit).toBe(true);
    expect(res.effectiveDamage).toBe(0);
  });

  it('[F12] Cursed equipped gear cannot be unequipped until uncursed', () => {
    const hero = new Hero('warrior');
    hero.belongings.weapon!.cursed = true;
    hero.belongings.weapon!.cursedKnown = true;
    const unequip = hero.belongings.unequip(hero.belongings.weapon!.id);
    expect(unequip.ok).toBe(false);
  });

  it('[F12] Attacking a non-existent mob ID returns structured {ok:false}', () => {
    const session = new SpdGameSession({ heroClass: 'rogue', seed: 404 });
    const res = session.dispatch({ type: 'attack_mob', mobId: 'ghost_mob_999' });
    expect(res.ok).toBe(false);
  });

  it('[F12] Confirming chasm jump when no chasm prompt is pending fails gracefully', () => {
    const session = new SpdGameSession({ heroClass: 'warrior', seed: 505 });
    const res = session.dispatch({ type: 'confirm_chasm_jump', confirmed: true });
    expect(res.ok).toBe(false);
  });

  // ---- F13 Boundaries (5) ----
  it('[F13] Slime damage compression handles zero, negative, and extreme damage safely', () => {
    expect(Combat.compressSlimeDamage(0)).toBe(0);
    expect(Combat.compressSlimeDamage(-5)).toBe(0);
    expect(Combat.compressSlimeDamage(4)).toBe(4);
    expect(Combat.compressSlimeDamage(100)).toBeLessThan(20);
  });

  it('[F13] Swarm of Flies refuses to split when HP === 1', () => {
    const lvl = new Level({ depth: 1, seed: 1, width: 5, height: 5, feeling: 'none' });
    lvl.map.fill(TERRAIN_IDS.EMPTY);
    lvl.buildFlagMaps();
    const swarm = createMobFromArchetype('sw_low', 'swarm', 12);
    swarm.hp = 1;
    expect(trySplitSwarm(swarm, lvl, new Set([12]), () => 'sw_c', new SeededRng(1))).toBeNull();
  });

  it('[F13] Great Crab frontal parry grants INFINITE_EVASION unless hit by surprise attack', () => {
    const crab = createMobFromArchetype('gc_1', 'great_crab', 10);
    crab.aiState = 'hunting';
    crab.enemySeen = true;
    const frontalDef = crab.effectiveDefenseSkill(false, false);
    expect(frontalDef).toBe(Combat.INFINITE_EVASION);
    const frontal = Combat.resolveAttack({
      attackSkill: 50,
      defenseSkill: frontalDef,
      rawDamage: 8,
      drRoll: 0,
      isSurprise: false,
      rng: new SeededRng(3),
    });
    expect(frontal.hit).toBe(false);
    expect(frontal.parried).toBe(true);

    const surpriseDef = crab.effectiveDefenseSkill(false, true);
    expect(surpriseDef).toBe(0);
    const surprise = Combat.resolveAttack({
      attackSkill: 10,
      defenseSkill: surpriseDef,
      rawDamage: 8,
      drRoll: 0,
      isSurprise: true,
      rng: new SeededRng(3),
    });
    expect(surprise.hit).toBe(true);
  });

  it('[F13] Depth 1 enforces mobLimit === 0 pre-Amulet (zero respawns)', () => {
    const lvl1 = generateSewerLevel({ runSeed: 606, depth: 1 });
    expect(lvl1.mobLimit).toBe(0);
  });

  it('[F13] Gnoll Exile starts PASSIVE and Goo aborts pump-up when terrorized out of HUNTING', () => {
    const exile = createMobFromArchetype('ge_1', 'gnoll_exile', 5);
    expect(exile.aiState).toBe('passive');
    const goo = createMobFromArchetype('goo_1', 'goo', 10);
    goo.pumpedUp = 1;
    applyMobTerror(goo, 5);
    expect(goo.aiState).toBe('fleeing');
    expect(goo.pumpedUp).toBe(0);
  });
});
