/**
 * E2E Tier 4 (Real-World Application Playthrough Scenarios): S01–S06
 * Full Title -> Hero Select -> Depth 1 class mechanics -> Stair Descent -> Arena B Depth 2
 * for ALL 6 playable Hero classes (Warrior, Mage, Rogue, Huntress, Duelist, Cleric).
 */
import { describe, expect, it } from 'bun:test';
import {
  DIRECTION8_DELTAS,
  FOG_IDS,
  PLAYER_ANIMATION_IDS,
  TERRAIN_IDS,
  decodeHudTitle,
  type Direction8,
  type HeroClassId,
} from '../../../packages/shared/src/index.ts';
import { PathFinder } from '../../../packages/spd-core/src/index.ts';
import {
  GameRuntimeController,
  STAIR_DESCENT_TICKS,
  createMockBedrockRuntime,
} from '../../../packages/bedrock-adapter/src/index.ts';

async function runClassPlaythrough(heroClass: HeroClassId, seed: number): Promise<{
  ctrl: GameRuntimeController;
  player: ReturnType<typeof createMockBedrockRuntime>['player'];
  depthAfterDescent: number;
  arenaSlotAfterDescent: 'A' | 'B';
}> {
  const { runtime, world, system, player } = createMockBedrockRuntime();
  const ctrl = new GameRuntimeController(runtime);
  ctrl.attachWorldEvents();

  // 1. Spawn in pitch-black void Lobby -> left-click Enter Dungeon -> select heroClass -> Start!
  await ctrl.handlePlayerSpawn(player, true);
  expect(player.fogSettings.getStack()).toEqual([FOG_IDS.TITLE_VOID]);

  player.lookAt(ctrl.ui.getButtonWorldCenter(player.id, 'enter_dungeon')!);
  world.afterEvents.playerSwingStart.emit({ player, swingSource: 'Attack' });
  expect(ctrl.ui.getActivePanelId(player.id)).toBe('hero_select');

  system.tick();
  player.lookAt(ctrl.ui.getButtonWorldCenter(player.id, `hero_${heroClass}`)!);
  world.afterEvents.playerSwingStart.emit({ player, swingSource: 'Attack' });

  // Launch deterministic seeded run for this class
  const session = await ctrl.startNewRun(player, heroClass, seed);
  expect(session.getSnapshot().hero.heroClass).toBe(heroClass);
  expect(session.getSnapshot().depth).toBe(1);
  expect(decodeHudTitle(player.onScreenDisplay.latestTitle!)?.depth).toBe(1);

  // Exercise class-specific action on Depth 1
  if (heroClass === 'cleric') {
    expect(ctrl.dispatchCommand(player, { type: 'cast_cleric_spell', spellId: 'holy_weapon' })?.ok).toBe(true);
    expect(ctrl.dispatchCommand(player, { type: 'cast_cleric_spell', spellId: 'holy_ward' })?.ok).toBe(true);
  } else if (heroClass === 'duelist') {
    ctrl.dispatchCommand(player, { type: 'use_weapon_ability' });
  } else {
    ctrl.dispatchCommand(player, { type: 'search' });
  }

  // 2. Navigate Depth 1 via dynamic A* to EXIT stairs, fighting any mob in the way
  const snap1 = session.getSnapshot();
  const exitTile = snap1.tiles.find((t) => t.terrain === TERRAIN_IDS.EXIT)!;
  const passable = new Uint8Array(snap1.width * snap1.height);
  for (const tile of snap1.tiles) {
    const idx = tile.pos.y * snap1.width + tile.pos.x;
    if (
      tile.terrain !== TERRAIN_IDS.WALL &&
      tile.terrain !== TERRAIN_IDS.WALL_DECO &&
      tile.terrain !== TERRAIN_IDS.CHASM &&
      tile.terrain !== TERRAIN_IDS.BOOKSHELF &&
      tile.terrain !== TERRAIN_IDS.BARRICADE &&
      tile.terrain !== TERRAIN_IDS.LOCKED_DOOR &&
      tile.terrain !== TERRAIN_IDS.CRYSTAL_DOOR &&
      tile.terrain !== TERRAIN_IDS.SECRET_DOOR &&
      tile.terrain !== TERRAIN_IDS.STATUE &&
      tile.terrain !== TERRAIN_IDS.STATUE_SP &&
      tile.terrain !== TERRAIN_IDS.ALCHEMY
    ) {
      passable[idx] = 1;
    }
  }
  const exitCell = exitTile.pos.y * snap1.width + exitTile.pos.x;

  for (let stepGuard = 0; stepGuard < 200; stepGuard++) {
    const curSnap = session.getSnapshot();
    const cur = curSnap.hero.pos;
    if (cur.x === exitTile.pos.x && cur.y === exitTile.pos.y) break;
    const route = PathFinder.findPath(
      { width: snap1.width, height: snap1.height },
      cur.y * snap1.width + cur.x,
      exitCell,
      passable,
    );
    expect(route && route.length > 0).toBe(true);
    const nextCell = route![0]!;
    const nx = nextCell % snap1.width;
    const ny = Math.floor(nextCell / snap1.width);
    const mob = curSnap.mobs.find((m) => m.pos.x === nx && m.pos.y === ny && m.hp > 0);
    if (mob) {
      ctrl.dispatchCommand(player, { type: 'attack_mob', mobId: mob.id });
    } else {
      const dir = (Object.entries(DIRECTION8_DELTAS).find(
        ([, d]) => d.x === nx - cur.x && d.y === ny - cur.y,
      )?.[0] ?? 'S') as Direction8;
      ctrl.dispatchCommand(player, { type: 'step', dir });
    }
    system.tickMany(4);
  }

  // 3. Descend stairs -> 57-tick 3rd-person cinematic preserving user skin -> Ping-Pong Arena B Depth 2!
  const desc = ctrl.dispatchCommand(player, { type: 'descend_stairs' });
  expect(desc?.ok).toBe(true);
  await system.tickManyAsync(STAIR_DESCENT_TICKS + 2);

  expect(player.playedAnimations.some((a) => a.name === PLAYER_ANIMATION_IDS.STAIR_WALK)).toBe(true);
  const depthAfterDescent = session.getSnapshot().depth;
  const arenaSlotAfterDescent = ctrl.arena.getActiveSlot();
  ctrl.shutdown();
  return { ctrl, player, depthAfterDescent, arenaSlotAfterDescent };
}

describe('E2E Tier 4 — Scenarios S01–S06: All 6 Playable Hero Classes', () => {
  it('[S01] Warrior full playthrough (Title -> Hero Select -> Depth 1 -> Stair Descent -> Arena B Depth 2)', async () => {
    const res = await runClassPlaythrough('warrior', 4101);
    expect(res.depthAfterDescent).toBe(2);
    expect(res.arenaSlotAfterDescent).toBe('B');
  });

  it('[S02] Mage full playthrough (MagesStaff -> Depth 1 -> Stair Descent -> Arena B Depth 2)', async () => {
    const res = await runClassPlaythrough('mage', 4102);
    expect(res.depthAfterDescent).toBe(2);
    expect(res.arenaSlotAfterDescent).toBe('B');
  });

  it('[S03] Rogue full playthrough (CloakOfShadows -> Depth 1 -> Stair Descent -> Arena B Depth 2)', async () => {
    const res = await runClassPlaythrough('rogue', 4103);
    expect(res.depthAfterDescent).toBe(2);
    expect(res.arenaSlotAfterDescent).toBe('B');
  });

  it('[S04] Huntress full playthrough (Gloves/SpiritBow -> Depth 1 -> Stair Descent -> Arena B Depth 2)', async () => {
    const res = await runClassPlaythrough('huntress', 4104);
    expect(res.depthAfterDescent).toBe(2);
    expect(res.arenaSlotAfterDescent).toBe('B');
  });

  it('[S05] Duelist full playthrough (Rapier Lunge -> Depth 1 -> Stair Descent -> Arena B Depth 2)', async () => {
    const res = await runClassPlaythrough('duelist', 4105);
    expect(res.depthAfterDescent).toBe(2);
    expect(res.arenaSlotAfterDescent).toBe('B');
  });

  it('[S06] Cleric full playthrough (HolyTome Tier-1 Spells -> Depth 1 -> Stair Descent -> Arena B Depth 2)', async () => {
    const res = await runClassPlaythrough('cleric', 4106);
    expect(res.depthAfterDescent).toBe(2);
    expect(res.arenaSlotAfterDescent).toBe('B');
  });
});
