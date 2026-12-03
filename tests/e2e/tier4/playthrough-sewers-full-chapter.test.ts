/**
 * E2E Tier 4 (Real-World Application Playthrough Scenarios): S07–S10
 *  - S07: Full Sewers Campaign (Depths 1–5 + Sad Ghost + Goo Boss)
 *  - S08: Chasm Fall & WeakFloor->PitRoom + 0.2s Guard + Feather Fall
 *  - S09: Depth 5 Rat King Secret Room Discovery
 *  - S10: Narrow-Corridor World-Space UI Stress & Disconnect/Rejoin Recovery
 */
import { describe, expect, it } from 'bun:test';
import {
  BLOCK_IDS,
  ENTITY_IDS,
  FOG_IDS,
  MUSIC_IDS,
  SOUND_IDS,
  SPATIAL_CONSTANTS,
  TERRAIN_IDS,
  decodeHudTitle,
  tileToWorldCenter,
} from '../../../packages/shared/src/index.ts';
import {
  Dungeon,
  SeededRng,
  computeChasmLanding,
  generateSewerBossLevel,
} from '../../../packages/spd-core/src/index.ts';
import {
  CHASM_FALL_TICKS,
  GameRuntimeController,
  HUD_ELEMENT,
  INPUT_PERMISSION_CATEGORY,
  createMockBedrockRuntime,
  openWindowDescriptor,
} from '../../../packages/bedrock-adapter/src/index.ts';

describe('E2E Tier 4 — Scenarios S07–S10: Sewers Chapter, Chasm, Rat King & UI/Rejoin Stress', () => {
  it('[S07] Full Sewers Chapter (Depths 1–5): guaranteed drops, Sad Ghost quest, Goo Boss & locale switch', async () => {
    const { runtime, player } = createMockBedrockRuntime();
    const ctrl = new GameRuntimeController(runtime);
    await ctrl.enterLobby(player);
    ctrl.setPlayerLocale(player, 'en');
    ctrl.setPlayerLocale(player, 'es');
    expect(ctrl.getPlayerLocale(player.id)).toBe('es');

    const dungeon = new Dungeon(7777);
    let posCount = 0;
    let souCount = 0;
    let stylusCount = 0;
    let foundSadGhost = false;
    for (let depth = 1; depth <= 4; depth++) {
      const fl = dungeon.getOrCreateFloor(depth);
      for (const h of fl.heaps.values()) {
        for (const it of h.items) {
          if (it.itemTypeId === 'potion_strength') posCount += it.quantity;
          if (it.itemTypeId === 'scroll_upgrade') souCount += it.quantity;
          if (it.itemTypeId === 'arcane_stylus') stylusCount += it.quantity;
        }
      }
      if (fl.mobs.some((m) => m.mobType === 'sad_ghost')) foundSadGhost = true;
    }
    expect(posCount).toBeGreaterThanOrEqual(2);
    expect(souCount).toBeGreaterThanOrEqual(3);
    expect(stylusCount).toBeGreaterThanOrEqual(1);
    expect(foundSadGhost).toBe(true);

    const floor5 = dungeon.getOrCreateFloor(5);
    expect(floor5.mobs.some((m) => m.mobType === 'goo' && m.isBoss)).toBe(true);
    expect(floor5.mobs.some((m) => m.mobType === 'rat_king')).toBe(true);
    expect(floor5.level.map.includes(TERRAIN_IDS.LOCKED_EXIT)).toBe(true);
    ctrl.shutdown();
  });

  it('[S08] Chasm Fall & WeakFloor->PitRoom: 0.2s guard, 64-tick cinematic, Bleeding/Cripple vs Feather Fall', async () => {
    const { runtime, system, player } = createMockBedrockRuntime();
    const ctrl = new GameRuntimeController(runtime);
    await ctrl.startNewRun(player, 'warrior', 8888);

    let confirmed = false;
    openWindowDescriptor(
      ctrl.ui,
      player,
      {
        kind: 'options',
        id: 'chasm_confirm',
        titleKey: 'levels.features.chasm.title',
        messageKey: 'levels.features.chasm.jump',
        guardSeconds: 0.2,
        options: [{ id: 'confirm', labelKey: 'levels.features.chasm.yes' }],
      },
      'es',
      {
        onCommand: () => { confirmed = true; },
        onSelectLocale: () => {},
        onOpenWindow: () => {},
      },
    );
    player.lookAt(ctrl.ui.getButtonWorldCenter(player.id, 'confirm')!);
    expect(ctrl.ui.handleLeftClick(player)).toBe(false);
    system.tickMany(4);
    expect(ctrl.ui.handleLeftClick(player)).toBe(true);
    expect(confirmed).toBe(true);

    const landing = computeChasmLanding({ hp: 20, maxHp: 20, hasFeatherFall: false, rng: new SeededRng(42) });
    expect(landing.upfrontDamage).toBeGreaterThan(0);
    expect(landing.bleedingAmount).toBeGreaterThan(0);
    expect(landing.crippleTurns).toBeGreaterThan(0);

    const fallPromise = ctrl.cinematics.playChasmFall(player, {
      startWorldCenter: tileToWorldCenter(SPATIAL_CONSTANTS.ARENA_A_ORIGIN, 3, 3),
      destWorldCenter: tileToWorldCenter(SPATIAL_CONSTANTS.ARENA_B_ORIGIN, 3, 3),
      featherFall: false,
    });
    await system.tickManyAsync(CHASM_FALL_TICKS);
    await fallPromise;
    expect(player.soundHistory.some((s) => s.soundEventId === SOUND_IDS.HIT_CRUSH)).toBe(true);

    const soft = computeChasmLanding({ hp: 20, maxHp: 20, hasFeatherFall: true, rng: new SeededRng(42) });
    expect(soft.upfrontDamage).toBe(0);
    expect(soft.bleedingAmount).toBe(0);
    ctrl.shutdown();
  });

  it('[S09] Depth 5 Rat King Secret Room Discovery: hidden SECRET_DOOR revealed & WndInfoMob inspect', () => {
    const { runtime, dimension, player } = createMockBedrockRuntime();
    const ctrl = new GameRuntimeController(runtime);
    const bossLvl = generateSewerBossLevel(9099);
    const secretIdx = bossLvl.map.findIndex((t) => t === TERRAIN_IDS.SECRET_DOOR);
    expect(secretIdx).toBeGreaterThanOrEqual(0);
    expect(bossLvl.ratKingRoom).not.toBeNull();
    const rkSpawn = bossLvl.plannedMobSpawns.find((m) => m.mobType === 'rat_king');
    expect(rkSpawn).toBeDefined();

    const origin = SPATIAL_CONSTANTS.ARENA_A_ORIGIN;
    const sp = bossLvl.cellToPos(secretIdx);
    ctrl.blockMapper.applyTileUpdate(origin, sp, TERRAIN_IDS.SECRET_DOOR, 2);
    expect(dimension.getBlockTypeAt(origin.x + sp.x * 2, 100, origin.z + sp.y * 2)).toBe(BLOCK_IDS.SEWER_WALL);

    ctrl.blockMapper.applyTileUpdate(origin, sp, TERRAIN_IDS.DOOR, 2);
    ctrl.doorSync.syncTile(origin, sp, TERRAIN_IDS.DOOR, true, undefined, [player]);
    expect(ctrl.doorSync.getDoorEntity(sp)?.typeId).toBe(ENTITY_IDS.DOOR_ENTITY);

    openWindowDescriptor(
      ctrl.ui,
      player,
      {
        kind: 'info_mob',
        mob: {
          id: 'rat_king_5',
          entityTypeId: ENTITY_IDS.RAT_KING,
          nameKey: 'actors.mobs.npcs.ratking.name',
          pos: bossLvl.cellToPos(rkSpawn!.pos),
          hp: 100,
          maxHp: 100,
          anim: 'sleep',
          aiState: 'sleeping',
          inFov: true,
          hostile: false,
          buffs: [],
        },
      },
      'es',
      { onCommand: () => {}, onSelectLocale: () => {}, onOpenWindow: () => {} },
    );
    expect(ctrl.ui.getActivePanelId(player.id)).toBe('wnd_info_mob_rat_king_5');
    expect(player.soundHistory.some((s) => s.soundEventId === SOUND_IDS.UI_OPEN)).toBe(true);
    ctrl.shutdown();
  });

  it('[S10] Narrow-Corridor World-Space UI Stress & Full Disconnect/Rejoin Recovery', async () => {
    const { runtime, world, player } = createMockBedrockRuntime();
    const ctrl = new GameRuntimeController(runtime);
    ctrl.attachWorldEvents();
    await ctrl.startNewRun(player, 'rogue', 1010);

    for (const act of ['open_bag', 'open_hero', 'open_quickbar', 'open_menu'] as const) {
      ctrl.handleShortcut(player, act);
      expect(ctrl.ui.hasOpenPanel(player.id)).toBe(true);
      ctrl.ui.closePanel(player, true);
      expect(world.primitiveShapesManager.getShapes().length).toBe(0);
    }

    ctrl.dispatchCommand(player, { type: 'wait' });
    ctrl.dispatchCommand(player, { type: 'search' });
    const savedTurn = ctrl.getPlayerSession(player.id)!.getSnapshot().turn;

    ctrl.handlePlayerLeave(player.id);
    await ctrl.handlePlayerSpawn(player, true);

    expect(ctrl.getPlayerMode(player.id)).toBe('dungeon');
    expect(ctrl.getPlayerSession(player.id)!.getSnapshot().turn).toBe(savedTurn);
    expect(player.onScreenDisplay.hiddenAllExcept).toEqual([HUD_ELEMENT.Crosshair]);
    expect(decodeHudTitle(player.onScreenDisplay.latestTitle!)?.depth).toBe(1);
    expect(player.fogSettings.getStack()[0]).not.toBe(FOG_IDS.TITLE_VOID);
    expect(player.camera.activePreset).toBeNull();
    expect(player.inputPermissions.isPermissionCategoryEnabled(INPUT_PERMISSION_CATEGORY.Movement)).toBe(false);
    expect(player.inputPermissions.isPermissionCategoryEnabled(INPUT_PERMISSION_CATEGORY.Camera)).toBe(true);
    expect(ctrl.audio.getActiveMusicTrack(player.id)).toBe(MUSIC_IDS.SEWERS_1);
    ctrl.shutdown();
  });
});
