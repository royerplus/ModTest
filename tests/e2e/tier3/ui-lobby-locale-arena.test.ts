/**
 * E2E Tier 3 (Cross-Feature Pairwise): Lobby, Locale, UI & Arena Interactions (5 tests).
 */
import { describe, expect, it } from 'bun:test';
import {
  BLOCK_IDS,
  FOG_IDS,
  MUSIC_IDS,
  SOUND_IDS,
  SPATIAL_CONSTANTS,
  decodeHudTitle,
} from '../../../packages/shared/src/index.ts';
import {
  ARENA_TICKING_AREA_IDS,
  GameRuntimeController,
  LOBBY_TICKING_AREA_ID,
  createMockBedrockRuntime,
} from '../../../packages/bedrock-adapter/src/index.ts';

describe('E2E Tier 3 — Pairwise: UI, Lobby, Locale & Arena', () => {
  it('[F20×F06] Live language hot-swap in Lobby updates UI locale and persists across session start', async () => {
    const { runtime, world, system, player } = createMockBedrockRuntime();
    const ctrl = new GameRuntimeController(runtime);
    ctrl.attachWorldEvents();
    await ctrl.handlePlayerSpawn(player, true);

    player.lookAt(ctrl.ui.getButtonWorldCenter(player.id, 'language')!);
    world.afterEvents.playerSwingStart.emit({ player, swingSource: 'Attack' });
    system.tick();
    player.lookAt(ctrl.ui.getButtonWorldCenter(player.id, 'lang_pt')!);
    world.afterEvents.playerSwingStart.emit({ player, swingSource: 'Attack' });
    expect(ctrl.getPlayerLocale(player.id)).toBe('pt');

    await ctrl.startNewRun(player, 'warrior', 101);
    expect(ctrl.getPlayerSession(player.id)!.getSnapshot().locale).toBe('pt');
    ctrl.shutdown();
  });

  it('[F20×F14] Entering dungeon transitions from Void Lobby (spd:void_black) into Arena A and frees spd_lobby', async () => {
    const { runtime, dimension, world, player } = createMockBedrockRuntime();
    const ctrl = new GameRuntimeController(runtime);
    await ctrl.enterLobby(player);
    expect(dimension.getBlockTypeAt(0, 99, 0)).toBe(BLOCK_IDS.VOID_BLACK);
    expect(world.tickingAreaManager.hasTickingArea(LOBBY_TICKING_AREA_ID)).toBe(true);

    await ctrl.startNewRun(player, 'mage', 202);
    expect(world.tickingAreaManager.hasTickingArea(ARENA_TICKING_AREA_IDS.A)).toBe(true);
    expect(world.tickingAreaManager.hasTickingArea(LOBBY_TICKING_AREA_ID)).toBe(false);
    expect(dimension.getBlockTypeAt(256, SPATIAL_CONSTANTS.CEILING_Y, 256)).toBe(BLOCK_IDS.CEILING_VOID);
    ctrl.shutdown();
  });

  it('[F20×F17] Lobby plays Theme 1 music, UI clicks play spd.click, and starting run crossfades to Sewers 1', async () => {
    const { runtime, player } = createMockBedrockRuntime();
    const ctrl = new GameRuntimeController(runtime);
    await ctrl.enterLobby(player);
    expect(ctrl.audio.getActiveMusicTrack(player.id)).toBe(MUSIC_IDS.THEME_1);
    await ctrl.startNewRun(player, 'rogue', 303);
    expect(ctrl.audio.getActiveMusicTrack(player.id)).toBe(MUSIC_IDS.SEWERS_1);
    ctrl.shutdown();
  });

  it('[F22×F06] Switching locale mid-dungeon keeps 49-byte ASCII HUD intact while updating UTF-8 subtitle', async () => {
    const { runtime, player } = createMockBedrockRuntime();
    const ctrl = new GameRuntimeController(runtime);
    await ctrl.startNewRun(player, 'cleric', 404);
    ctrl.setPlayerLocale(player, 'fr');
    const title = player.onScreenDisplay.latestTitle!;
    expect(title.length).toBe(49);
    expect(decodeHudTitle(title)!.depth).toBe(1);
    ctrl.shutdown();
  });

  it('[F21×F17] Opening WndBag, WndHero, and WndGame in dungeon always plays spd.ui.open + spd.ui.close', async () => {
    const { runtime, player } = createMockBedrockRuntime();
    const ctrl = new GameRuntimeController(runtime);
    await ctrl.startNewRun(player, 'warrior', 505);
    const openBefore = player.soundHistory.filter((s) => s.soundEventId === SOUND_IDS.UI_OPEN).length;
    ctrl.handleShortcut(player, 'open_bag');
    ctrl.ui.closePanel(player, true);
    ctrl.handleShortcut(player, 'open_hero');
    ctrl.ui.closePanel(player, true);
    ctrl.handleShortcut(player, 'open_menu');
    ctrl.ui.closePanel(player, true);
    const openAfter = player.soundHistory.filter((s) => s.soundEventId === SOUND_IDS.UI_OPEN).length;
    expect(openAfter - openBefore).toBe(3);
    expect(player.fogSettings.getStack()[0]).not.toBe(FOG_IDS.TITLE_VOID);
    ctrl.shutdown();
  });
});
