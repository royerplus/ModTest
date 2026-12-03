import { describe, expect, it } from 'bun:test';
import {
  ACTOR_PRIORITY,
  ActorScheduler,
  HUNGER_HUNGRY,
  HUNGER_STARVING,
  createHungerTracker,
  snapActorTime,
  tickHunger,
} from '../src/actors/index.ts';
import {
  Belongings,
  ItemStatusHandler,
  POTION_COLORS,
  POTION_TYPES,
  RING_GEMS,
  RING_TYPES,
  SCROLL_RUNES,
  SCROLL_TYPES,
  createItemInstance,
} from '../src/items/index.ts';
import { SeededRng } from '../src/rng/seeded-rng.ts';

describe('ActorScheduler, ItemStatusHandler, Belongings & Hunger', () => {
  it('enforces 6 priority tiers, 0.001 float snap, fractional speeds, and serialization', () => {
    expect(snapActorTime(1.0004)).toBe(1);
    expect(snapActorTime(2.9995)).toBe(3);

    const s = new ActorScheduler();
    s.add('def', ACTOR_PRIORITY.DEFAULT, 0);
    s.add('buff', ACTOR_PRIORITY.BUFF, 0);
    s.add('mob', ACTOR_PRIORITY.MOB, 0);
    s.add('blob', ACTOR_PRIORITY.BLOB, 0);
    s.add('hero', ACTOR_PRIORITY.HERO, 0);
    s.add('vfx', ACTOR_PRIORITY.VFX, 0);

    const order = s.listOrdered().map((e) => e.id);
    expect(order).toEqual(['vfx', 'hero', 'blob', 'mob', 'buff', 'def']);

    // Crab (2.0x speed = 0.5 delay) acts twice per 1.0 hero turn
    const s2 = new ActorScheduler();
    s2.add('hero', ACTOR_PRIORITY.HERO, 0);
    s2.add('crab', ACTOR_PRIORITY.MOB, 0);
    expect(s2.stepNext()!.id).toBe('hero');
    s2.spend('hero', 1.0);
    expect(s2.stepNext()!.id).toBe('crab');
    s2.spend('crab', 0.5);
    expect(s2.stepNext()!.id).toBe('crab');
    s2.spend('crab', 0.5);
    expect(s2.stepNext()!.id).toBe('hero');

    const restored = ActorScheduler.deserialize(s2.serialize());
    expect(restored.listOrdered()).toEqual(s2.listOrdered());
  });

  it('ItemStatusHandler creates bijective 12-color/12-rune/12-gem random ID pools per run', () => {
    const st = new ItemStatusHandler(new SeededRng(31415), 'warrior');
    const maps = st.getAllMappings();
    expect(Object.keys(maps.potions).length).toBe(POTION_TYPES.length);
    expect(new Set(Object.values(maps.potions)).size).toBe(POTION_COLORS.length);
    expect(Object.keys(maps.scrolls).length).toBe(SCROLL_TYPES.length);
    expect(new Set(Object.values(maps.scrolls)).size).toBe(SCROLL_RUNES.length);
    expect(Object.keys(maps.rings).length).toBe(RING_TYPES.length);
    expect(new Set(Object.values(maps.rings)).size).toBe(RING_GEMS.length);

    expect(st.isKnown('potion_healing')).toBe(true);
    expect(st.isKnown('scroll_rage')).toBe(true);
    expect(st.isKnown('scroll_identify')).toBe(true);
    expect(st.isKnown('potion_strength')).toBe(false);
    st.identify('potion_strength');
    expect(st.isKnown('potion_strength')).toBe(true);

    const restored = ItemStatusHandler.deserialize(st.serialize());
    expect(restored.getAllMappings()).toEqual(maps);
    expect(restored.isKnown('potion_strength')).toBe(true);
  });

  it('Belongings enforces 20+bags capacity, cursed unequip lock, and partial Waterskin drinking', () => {
    const b = new Belongings();
    expect(b.backpackCapacity).toBe(21); // 20 + VelvetPouch
    b.collect(createItemInstance('bag_sh', 'scroll_holder'));
    expect(b.backpackCapacity).toBe(22);

    // Cursed weapon cannot be unequipped!
    const cursed = createItemInstance('cw1', 'shortsword', { cursed: true, cursedKnown: false });
    b.collect(cursed);
    const eq = b.equip(cursed.id);
    expect(eq.ok).toBe(true);
    expect(eq.cursedTriggered).toBe(true);
    expect(cursed.cursedKnown).toBe(true);
    const uneq = b.unequip(cursed.id);
    expect(uneq.ok).toBe(false);

    // Waterskin: 20 drops max, 5% HT/drop, partial drink consumes ONLY drops needed!
    const ws = createItemInstance('ws1', 'waterskin', { volume: 10 });
    b.collect(ws);
    // MaxHP 40 -> 5% = 2 HP/drop; missing 5 HP -> needs ceil(5/2) = 3 drops, leaves 7 drops!
    const drink = b.drinkWaterskin(35, 40);
    expect(drink.dropsConsumed).toBe(3);
    expect(drink.healed).toBe(5);
    expect(ws.volume).toBe(7);
  });

  it('Hunger transitions at 300/450, deals HT/1000 starvation dmg, and pauses on locked boss floor', () => {
    const h = createHungerTracker();
    const r1 = tickHunger(h, { turns: HUNGER_HUNGRY, maxHp: 20, floorLocked: false, wellFed: false });
    expect(r1.newState).toBe('hungry');
    expect(r1.starvationDamage).toBe(0);

    // Paused while locked!
    const paused = tickHunger(h, { turns: 200, maxHp: 20, floorLocked: true, wellFed: false });
    expect(paused.newState).toBe('hungry');
    expect(h.level).toBe(HUNGER_HUNGRY);

    const r2 = tickHunger(h, { turns: HUNGER_STARVING - HUNGER_HUNGRY, maxHp: 20, floorLocked: false, wellFed: false });
    expect(r2.newState).toBe('starving');
    expect(r2.starvationDamage).toBe(1);

    // 50 turns * (20 / 1000) = 1 starvation damage
    const r3 = tickHunger(h, { turns: 50, maxHp: 20, floorLocked: false, wellFed: false });
    expect(r3.starvationDamage).toBe(1);
  });
});
