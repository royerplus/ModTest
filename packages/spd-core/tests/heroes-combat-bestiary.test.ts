import { describe, expect, it } from 'bun:test';
import { HERO_CLASS_IDS, TERRAIN_IDS } from '@spd/shared';
import {
  GasGrid,
  HERO_MAX_LEVEL,
  Hero,
  SEWERS_BESTIARY,
  applyMobTerror,
  createMobFromArchetype,
  executeMobTurn,
  heroMaxExp,
  triggerMobDefenseProc,
  trySplitSwarm,
} from '../src/actors/index.ts';
import {
  INFINITE_ACCURACY,
  INFINITE_EVASION,
  compressSlimeDamage,
  resolveHitCheck,
} from '../src/combat/combat.ts';
import { Level } from '../src/level/level.ts';
import { SeededRng } from '../src/rng/seeded-rng.ts';

describe('All 6 Hero Classes, Combat Math & Complete Sewers Bestiary', () => {
  it('initializes all 6 Hero classes with exact Lv1 stats, unique gear, and XP/level-up scaling', () => {
    for (const cls of HERO_CLASS_IDS) {
      const hero = new Hero(cls);
      expect(hero.hp).toBe(20);
      expect(hero.maxHp).toBe(20);
      expect(hero.strength).toBe(10);
      expect(hero.attackSkill).toBe(10);
      expect(hero.defenseSkill).toBe(5);
      expect(hero.maxExp).toBe(10); // 5 + 5*1
      expect(hero.belongings.armor?.itemTypeId).toBe('cloth_armor');
      expect(hero.belongings.waterskin).not.toBeNull();
    }

    const warrior = new Hero('warrior');
    expect(warrior.belongings.weapon?.itemTypeId).toBe('worn_shortsword');
    expect(warrior.belongings.armor?.hasBrokenSeal).toBe(true);
    expect(warrior.shield).toBeGreaterThan(0);
    expect(warrior.belongings.getItemByType('throwing_stone')?.quantity).toBe(3);

    const mage = new Hero('mage');
    expect(mage.belongings.weapon?.itemTypeId).toBe('mages_staff');
    expect(mage.belongings.weapon?.imbuedWandType).toBe('wand_magic_missile');

    const rogue = new Hero('rogue');
    expect(rogue.belongings.weapon?.itemTypeId).toBe('dagger');
    expect(rogue.belongings.artifact?.itemTypeId).toBe('cloak_of_shadows');
    expect(rogue.belongings.getItemByType('throwing_knife')?.quantity).toBe(3);

    const huntress = new Hero('huntress');
    expect(huntress.belongings.weapon?.itemTypeId).toBe('gloves');
    expect(huntress.attackDelay).toBe(0.5);
    expect(huntress.belongings.getItemByType('spirit_bow')).not.toBeNull();

    const duelist = new Hero('duelist');
    expect(duelist.belongings.weapon?.itemTypeId).toBe('rapier');
    expect(duelist.belongings.getItemByType('throwing_spike')?.quantity).toBe(3);

    const cleric = new Hero('cleric');
    expect(cleric.belongings.weapon?.itemTypeId).toBe('cudgel');
    expect(cleric.belongings.artifact?.itemTypeId).toBe('holy_tome');

    // XP & level cap Lv30
    expect(heroMaxExp(1)).toBe(10);
    expect(heroMaxExp(5)).toBe(30);
    const res = warrior.earnExp(100_000);
    expect(warrior.level).toBe(HERO_MAX_LEVEL);
    expect(res.leveledUp).toBe(29);
    expect(warrior.maxHp).toBe(20 + 29 * 5);
  });

  it('Char.hit checks INFINITE_EVASION BEFORE INFINITE_ACCURACY and Slime compresses damage exactly', () => {
    const rng = new SeededRng(42);
    const tie = resolveHitCheck({
      attackSkill: INFINITE_ACCURACY,
      defenseSkill: INFINITE_EVASION,
      isSurprise: true,
      rng,
    });
    expect(tie.hit).toBe(false);
    expect(tie.reason).toBe('parried');

    // Exact SPD v4.0.3 Slime damage compression points
    expect(compressSlimeDamage(4)).toBe(4);
    expect(compressSlimeDamage(5)).toBe(5);
    expect(compressSlimeDamage(7)).toBe(6);
    expect(compressSlimeDamage(10)).toBe(7);
    expect(compressSlimeDamage(14)).toBe(8);
    expect(compressSlimeDamage(19)).toBe(9);
    expect(compressSlimeDamage(25)).toBe(10);
  });

  it('covers all 14 Sewers enemies + 2 NPCs with exact stats and unique mechanics', () => {
    const expectedTypes = [
      'rat',
      'albino_rat',
      'snake',
      'gnoll',
      'gnoll_exile',
      'crab',
      'hermit_crab',
      'swarm',
      'slime',
      'caustic_slime',
      'fetid_rat',
      'gnoll_trickster',
      'great_crab',
      'goo',
      'sad_ghost',
      'rat_king',
    ];
    for (const t of expectedTypes) {
      expect(SEWERS_BESTIARY[t]).toBeDefined();
    }

    expect(SEWERS_BESTIARY.snake!.defenseSkill).toBe(25);
    expect(SEWERS_BESTIARY.crab!.baseSpeed).toBe(2.0);
    expect(SEWERS_BESTIARY.gnoll_exile!.initialAiState).toBe('passive');
    expect(SEWERS_BESTIARY.goo!.maxHp).toBe(100);

    const lvl = new Level({ depth: 4, seed: 1, width: 9, height: 9 });
    for (let y = 1; y < 8; y++) {
      for (let x = 1; x < 8; x++) lvl.setTerrain(lvl.cellIndex(x, y), TERRAIN_IDS.EMPTY);
    }

    // Swarm splits at HP >= 2 with EXP = 0 child, and does NOT split at HP = 1
    let seq = 1;
    const swarm = createMobFromArchetype('sw_0', 'swarm', lvl.cellIndex(4, 4));
    swarm.hp = 10;
    const child = trySplitSwarm(swarm, lvl, new Set([swarm.pos]), () => `sw_${seq++}`, new SeededRng(7));
    expect(child).not.toBeNull();
    expect(child!.exp).toBe(0);
    expect(child!.hp).toBe(5);
    expect(swarm.hp).toBe(5);

    const swarm1 = createMobFromArchetype('sw_low', 'swarm', lvl.cellIndex(4, 4));
    swarm1.hp = 1;
    expect(trySplitSwarm(swarm1, lvl, new Set([swarm1.pos]), () => `sw_${seq++}`, new SeededRng(7))).toBeNull();

    // Great Crab frontal parry vs surprise/invisible bypass
    const gc = createMobFromArchetype('gc_1', 'great_crab', lvl.cellIndex(4, 4));
    gc.aiState = 'hunting';
    gc.enemySeen = true;
    expect(gc.effectiveDefenseSkill(false, false)).toBe(INFINITE_EVASION);
    expect(gc.effectiveDefenseSkill(false, true)).toBe(0);
    expect(gc.effectiveDefenseSkill(true, false)).toBe(0);

    // Fetid Rat emits StenchGas when damaged
    const fetid = createMobFromArchetype('fr_1', 'fetid_rat', lvl.cellIndex(3, 3));
    const stench = new GasGrid('stench_gas');
    expect(triggerMobDefenseProc(fetid, stench)).toBe(true);
    expect(stench.volumeAt(fetid.pos)).toBe(20);

    // Goo Boss: water healing +1/turn, enrage <= 50%, Pump-Up aborted when !hunting (Terror)
    const goo = createMobFromArchetype('goo_1', 'goo', lvl.cellIndex(4, 4));
    lvl.setTerrain(goo.pos, TERRAIN_IDS.WATER);
    goo.aiState = 'hunting';
    goo.hp = 45;
    goo.takeDamage(1);
    expect(goo.enraged).toBe(true);
    goo.pumpedUp = 1;
    // Standing on water heals +1 HP/turn
    const pumpStep = executeMobTurn({
      mob: goo,
      level: lvl,
      heroPos: lvl.cellIndex(4, 5),
      heroDefenseSkill: 5,
      heroDrRoll: 0,
      heroInvisible: false,
      heroBlessed: false,
      occupiedCells: new Set([goo.pos, lvl.cellIndex(4, 5)]),
      rng: new SeededRng(99),
    });
    expect(pumpStep.gooHealed).toBe(1);
    expect(goo.hp).toBe(45);
    expect(goo.pumpedUp).toBe(2);

    // Applying Terror forces fleeing and aborts Pump-Up!
    applyMobTerror(goo, 10);
    expect(String(goo.aiState)).toBe('fleeing');
    expect(goo.pumpedUp).toBe(0);
  });
});
