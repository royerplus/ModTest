/**
 * E2E Tier 2 (Boundary & Corner Cases): F19–F23 (25 boundary/negative tests, 5 per feature).
 */
import { describe, expect, it } from 'bun:test';
import {
  ENTITY_IDS,
  SPATIAL_CONSTANTS,
  createPanelBasis,
  decodeHudTitle,
  encodeHudSubtitle,
  encodeHudTitle,
  intersectRayPlane,
  quantizeInputToDirection8,
  tileToWorldCenter,
  type PlayerCommand,
} from '../../../packages/shared/src/index.ts';
import {
  AudioDirector,
  EntitySyncManager,
  GameRuntimeController,
  HUD_ELEMENT,
  HudController,
  InputController,
  WorldSpaceUIController,
  createMockBedrockRuntime,
  openTitleScreen,
  openWindowDescriptor,
} from '../../../packages/bedrock-adapter/src/index.ts';
import { createBaselineHudSnapshot, isStrictAscii7 } from '../harness/index.ts';

describe('E2E Tier 2 — F19–F23: Input, UI, HUD & Runtime Boundaries', () => {
  // ---- F19 Boundaries (5) ----
  it('[F19] Deadzone boundary: 0.34 returns null while 0.36 triggers movement', () => {
    expect(quantizeInputToDirection8({ x: 0, y: 0.34 }, 180, 0.35)).toBeNull();
    expect(quantizeInputToDirection8({ x: 0, y: 0.36 }, 180, 0.35)).toBe('N');
  });

  it('[F19] Double-click timing: 9 ticks (>400ms) re-locks target instead of attacking', () => {
    const { runtime, system, player } = createMockBedrockRuntime();
    const origin = SPATIAL_CONSTANTS.ARENA_A_ORIGIN;
    const sync = new EntitySyncManager(runtime);
    const cmds: PlayerCommand[] = [];
    const ctrl = new InputController(runtime, sync, new AudioDirector(runtime), {
      isInputBlocked: () => false,
      isModalOpen: () => false,
      getArenaOrigin: () => origin,
      getHeroTile: () => ({ x: 4, y: 4 }),
      getMobTile: () => ({ x: 5, y: 4 }),
      getMeleeReach: () => 1,
      onCommand: (_p, c) => cmds.push(c),
      onShortcut: () => {},
    });
    player.teleport(tileToWorldCenter(origin, 4, 4));
    const rat = sync.spawnOrUpdateMob(origin, {
      id: 'rat_late',
      entityTypeId: ENTITY_IDS.RAT,
      nameKey: 'actors.mobs.rat.name',
      pos: { x: 5, y: 4 },
      hp: 8,
      maxHp: 8,
      anim: 'idle',
      aiState: 'wandering',
      inFov: true,
      hostile: true,
      buffs: [],
    });
    player.lookAt({ x: rat.location.x, y: rat.location.y + 0.85, z: rat.location.z });
    ctrl.handleSwingStart(player);
    system.tickMany(10); // > 8 ticks window
    ctrl.handleSwingStart(player);
    expect(cmds.length).toBe(0);
  });

  it('[F19] Same-tick entityHitEntity + playerSwingStart deduplicates cleanly (no phantom double-click)', () => {
    const { runtime, player } = createMockBedrockRuntime();
    const origin = SPATIAL_CONSTANTS.ARENA_A_ORIGIN;
    const sync = new EntitySyncManager(runtime);
    const cmds: PlayerCommand[] = [];
    const ctrl = new InputController(runtime, sync, new AudioDirector(runtime), {
      isInputBlocked: () => false,
      isModalOpen: () => false,
      getArenaOrigin: () => origin,
      getHeroTile: () => ({ x: 4, y: 4 }),
      getMobTile: () => ({ x: 5, y: 4 }),
      getMeleeReach: () => 1,
      onCommand: (_p, c) => cmds.push(c),
      onShortcut: () => {},
    });
    player.teleport(tileToWorldCenter(origin, 4, 4));
    const rat = sync.spawnOrUpdateMob(origin, {
      id: 'rat_dedup',
      entityTypeId: ENTITY_IDS.RAT,
      nameKey: 'actors.mobs.rat.name',
      pos: { x: 5, y: 4 },
      hp: 8,
      maxHp: 8,
      anim: 'idle',
      aiState: 'wandering',
      inFov: true,
      hostile: true,
      buffs: [],
    });
    player.lookAt({ x: rat.location.x, y: rat.location.y + 0.85, z: rat.location.z });
    ctrl.handleEntityHit(player, rat);
    ctrl.handleSwingStart(player); // same tick!
    expect(cmds.length).toBe(0);
  });

  it('[F19] Touch mode aliases playerInteractWithEntity into the enemy lock/attack state machine', () => {
    const { runtime, system, player } = createMockBedrockRuntime();
    player.inputInfo.lastInputModeUsed = 'Touch';
    const origin = SPATIAL_CONSTANTS.ARENA_A_ORIGIN;
    const sync = new EntitySyncManager(runtime);
    const cmds: PlayerCommand[] = [];
    const ctrl = new InputController(runtime, sync, new AudioDirector(runtime), {
      isInputBlocked: () => false,
      isModalOpen: () => false,
      getArenaOrigin: () => origin,
      getHeroTile: () => ({ x: 4, y: 4 }),
      getMobTile: () => ({ x: 5, y: 4 }),
      getMeleeReach: () => 1,
      onCommand: (_p, c) => cmds.push(c),
      onShortcut: () => {},
    });
    const rat = sync.spawnOrUpdateMob(origin, {
      id: 'rat_touch',
      entityTypeId: ENTITY_IDS.RAT,
      nameKey: 'actors.mobs.rat.name',
      pos: { x: 5, y: 4 },
      hp: 8,
      maxHp: 8,
      anim: 'idle',
      aiState: 'wandering',
      inFov: true,
      hostile: true,
      buffs: [],
    });
    ctrl.handleInteractWithEntity(player, rat);
    system.tickMany(2);
    ctrl.handleInteractWithEntity(player, rat);
    expect(cmds).toEqual([{ type: 'attack_mob', mobId: 'rat_touch' }]);
  });

  it('[F19] Non-finite movement vectors or yaw values return null safely', () => {
    expect(quantizeInputToDirection8({ x: Number.NaN, y: 1 }, 180)).toBeNull();
    expect(quantizeInputToDirection8({ x: 1, y: 0 }, Number.POSITIVE_INFINITY)).toBeNull();
  });

  // ---- F20 Boundaries (5) ----
  it('[F20] Looking away from the Title Screen panel returns hit:false and clicks nothing', () => {
    const { runtime, player } = createMockBedrockRuntime();
    const ui = new WorldSpaceUIController(runtime, new AudioDirector(runtime));
    let clicked = false;
    openTitleScreen(ui, player, 'es', {
      onEnterDungeon: () => { clicked = true; },
      onOpenLanguage: () => {},
      onOpenJournal: () => {},
      onOpenRankings: () => {},
      onOpenBadges: () => {},
      onOpenSettings: () => {},
      onOpenAbout: () => {},
    });
    player.setRotation({ x: 0, y: 0 }); // Facing South (away from Z=-3.0!)
    expect(ui.handleLeftClick(player)).toBe(false);
    expect(clicked).toBe(false);
  });

  it('[F20] Parallel and backward rays return hit:false in intersectRayPlane', () => {
    const basis = createPanelBasis({ x: 0, y: 0, z: -1 });
    const parallel = intersectRayPlane({ x: 0, y: 1, z: 0 }, { x: 1, y: 0, z: 0 }, { x: 0, y: 1, z: -3 }, basis.normal, basis.right, basis.up, 4, 2);
    const backward = intersectRayPlane({ x: 0, y: 1, z: 0 }, { x: 0, y: 0, z: 1 }, { x: 0, y: 1, z: -3 }, basis.normal, basis.right, basis.up, 4, 2);
    expect(parallel.hit).toBe(false);
    expect(backward.hit).toBe(false);
  });

  it('[F20] Switching Lobby panels cleans up all prior TextPrimitives (zero leaks)', () => {
    const { runtime, world, player } = createMockBedrockRuntime();
    const ui = new WorldSpaceUIController(runtime, new AudioDirector(runtime));
    openTitleScreen(ui, player, 'es', {
      onEnterDungeon: () => {},
      onOpenLanguage: () => {},
      onOpenJournal: () => {},
      onOpenRankings: () => {},
      onOpenBadges: () => {},
      onOpenSettings: () => {},
      onOpenAbout: () => {},
    });
    const firstCount = world.primitiveShapesManager.getShapes().length;
    openTitleScreen(ui, player, 'en', {
      onEnterDungeon: () => {},
      onOpenLanguage: () => {},
      onOpenJournal: () => {},
      onOpenRankings: () => {},
      onOpenBadges: () => {},
      onOpenSettings: () => {},
      onOpenAbout: () => {},
    });
    expect(world.primitiveShapesManager.getShapes().length).toBe(firstCount);
  });

  it('[F20] Non-cancelable Title Screen refuses outside-click or Sneak dismissal', () => {
    const { runtime, player } = createMockBedrockRuntime();
    const ui = new WorldSpaceUIController(runtime, new AudioDirector(runtime));
    openTitleScreen(ui, player, 'es', {
      onEnterDungeon: () => {},
      onOpenLanguage: () => {},
      onOpenJournal: () => {},
      onOpenRankings: () => {},
      onOpenBadges: () => {},
      onOpenSettings: () => {},
      onOpenAbout: () => {},
    });
    expect(ui.dismissPanel(player)).toBe(false);
    expect(ui.hasOpenPanel(player.id)).toBe(true);
  });

  it('[F20] Click on empty UV outside buttons inside Title Screen does not fire any callback', () => {
    const { runtime, player } = createMockBedrockRuntime();
    const ui = new WorldSpaceUIController(runtime, new AudioDirector(runtime));
    let fires = 0;
    openTitleScreen(ui, player, 'es', {
      onEnterDungeon: () => { fires += 1; },
      onOpenLanguage: () => { fires += 1; },
      onOpenJournal: () => { fires += 1; },
      onOpenRankings: () => { fires += 1; },
      onOpenBadges: () => { fires += 1; },
      onOpenSettings: () => { fires += 1; },
      onOpenAbout: () => { fires += 1; },
    });
    // Aim at top corner banner (above buttons)
    player.lookAt({ x: 0.5, y: 102.6, z: -3.0 });
    expect(ui.handleLeftClick(player)).toBe(false);
    expect(fires).toBe(0);
  });

  // ---- F21 Boundaries (5) ----
  it('[F21] Chasm guard blocks clicks on tick 3 (0.15s) and accepts on tick 4 (0.20s)', () => {
    const { runtime, system, player } = createMockBedrockRuntime();
    const ui = new WorldSpaceUIController(runtime, new AudioDirector(runtime));
    let confirmed = false;
    openWindowDescriptor(
      ui,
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
    player.lookAt(ui.getButtonWorldCenter(player.id, 'confirm')!);
    system.tickMany(3);
    expect(ui.handleLeftClick(player)).toBe(false);
    expect(confirmed).toBe(false);
    system.tick();
    expect(ui.handleLeftClick(player)).toBe(true);
    expect(confirmed).toBe(true);
  });

  it('[F21] Opening a 2nd dungeon modal replaces the 1st cleanly with zero leaked TextPrimitives', () => {
    const { runtime, world, player } = createMockBedrockRuntime();
    const ui = new WorldSpaceUIController(runtime, new AudioDirector(runtime));
    openWindowDescriptor(ui, player, { kind: 'game_menu', depth: 1, locale: 'es' }, 'es', {
      onCommand: () => {},
      onSelectLocale: () => {},
      onOpenWindow: () => {},
    });
    openWindowDescriptor(ui, player, { kind: 'quick_bar', quickslots: [] }, 'es', {
      onCommand: () => {},
      onSelectLocale: () => {},
      onOpenWindow: () => {},
    });
    ui.closePanel(player, false);
    expect(world.primitiveShapesManager.getShapes().length).toBe(0);
  });

  it('[F21] WndBag handles both empty 0-item bag and full 20-item bag cleanly', () => {
    const { runtime, dimension, player } = createMockBedrockRuntime();
    const ui = new WorldSpaceUIController(runtime, new AudioDirector(runtime));
    openWindowDescriptor(
      ui,
      player,
      { kind: 'bag', activeBag: 'backpack', availableBags: ['backpack'], items: [], gold: 0 },
      'es',
      { onCommand: () => {}, onSelectLocale: () => {}, onOpenWindow: () => {} },
    );
    expect(dimension.getEntities({ type: ENTITY_IDS.UI_ICON }).length).toBe(0);

    const fullItems = Array.from({ length: 20 }, (_, i) => ({
      id: `item_${i}`,
      itemTypeId: 'ration',
      spriteId: 'ration',
      nameKey: 'items.food.food.name',
      quantity: 1,
      level: 0,
      identified: true,
      cursed: false,
      cursedKnown: true,
      equipped: false,
      actions: ['eat'],
      bagId: 'backpack' as const,
      quickslotKind: 'food' as const,
    }));
    openWindowDescriptor(
      ui,
      player,
      { kind: 'bag', activeBag: 'backpack', availableBags: ['backpack'], items: fullItems, gold: 999 },
      'es',
      { onCommand: () => {}, onSelectLocale: () => {}, onOpenWindow: () => {} },
    );
    expect(dimension.getEntities({ type: ENTITY_IDS.UI_ICON }).length).toBe(20);
    ui.closePanel(player, false);
  });

  it('[F21] Clicking outside a cancelable modal dismisses it cleanly', () => {
    const { runtime, player } = createMockBedrockRuntime();
    const ui = new WorldSpaceUIController(runtime, new AudioDirector(runtime));
    openWindowDescriptor(ui, player, { kind: 'game_menu', depth: 1, locale: 'es' }, 'es', {
      onCommand: () => {},
      onSelectLocale: () => {},
      onOpenWindow: () => {},
    });
    player.setRotation({ x: 80, y: 0 }); // looking straight down at feet
    expect(ui.handleLeftClick(player)).toBe(true);
    expect(ui.hasOpenPanel(player.id)).toBe(false);
  });

  it('[F21] WndDeath is non-cancelable so dead players must choose New Run or Main Menu', () => {
    const { runtime, player } = createMockBedrockRuntime();
    const ui = new WorldSpaceUIController(runtime, new AudioDirector(runtime));
    openWindowDescriptor(
      ui,
      player,
      { kind: 'death', causeKey: 'actors.mobs.rat.name', depth: 1, level: 1, gold: 10, heroClass: 'warrior' },
      'es',
      { onCommand: () => {}, onSelectLocale: () => {}, onOpenWindow: () => {} },
    );
    expect(ui.dismissPanel(player)).toBe(false);
    expect(ui.hasOpenPanel(player.id)).toBe(true);
  });

  // ---- F22 Boundaries (5) ----
  it('[F22] Extreme HUD values (HP=0, HP=999, Gold=99999, Level=30, Depth=26) stay exact 49-byte ASCII', () => {
    const extreme = createBaselineHudSnapshot({ hp: 0, maxHp: 999, shield: 999, gold: 99999, level: 30, depth: 26 });
    const enc = encodeHudTitle(extreme as any);
    expect(enc.length).toBe(49);
    expect(isStrictAscii7(enc)).toBe(true);
    const dec = decodeHudTitle(enc)!;
    expect(dec.hp).toBe(0);
    expect(dec.maxHp).toBe(999);
    expect(dec.gold).toBe(99999);
  });

  it('[F22] decodeHudTitle returns null safely for malformed/non-ASCII/wrong-length titles', () => {
    expect(decodeHudTitle('')).toBeNull();
    expect(decodeHudTitle('SPD:short')).toBeNull();
    expect(decodeHudTitle('SPD:' + 'á'.repeat(45))).toBeNull();
  });

  it('[F22] Touch players retain TouchControls alongside Crosshair when vanilla HUD is hidden', () => {
    const { player } = createMockBedrockRuntime();
    player.inputInfo.lastInputModeUsed = 'Touch';
    const hud = new HudController();
    hud.applySpdHudVisibility(player);
    expect(player.onScreenDisplay.hiddenAllExcept).toEqual([HUD_ELEMENT.Crosshair, HUD_ELEMENT.TouchControls]);
  });

  it('[F22] encodeHudSubtitle strips control characters and never leaves dangling § code on truncation', () => {
    const sub = encodeHudSubtitle('§c¡Alerta!\n\t' + 'x'.repeat(20), 12);
    expect(sub.endsWith('§')).toBe(false);
    expect(sub).not.toContain('\n');
  });

  it('[F22] clearLobbyHud sends blank title so SPD in-dungeon overlay hides on Title Screen', () => {
    const { player } = createMockBedrockRuntime();
    const hud = new HudController();
    hud.clearLobbyHud(player);
    expect(player.onScreenDisplay.latestTitle?.startsWith('SPD:')).toBe(false);
  });

  // ---- F23 Boundaries (5) ----
  it('[F23] Corrupted dynamic-property save falls back cleanly to Lobby without crashing', async () => {
    const { runtime, world, player } = createMockBedrockRuntime();
    world.setDynamicProperty(`spd_save_v1_${player.id}`, '{corrupt json!!!');
    const ctrl = new GameRuntimeController(runtime);
    await ctrl.handlePlayerSpawn(player, true);
    expect(ctrl.getPlayerMode(player.id)).toBe('lobby');
    ctrl.shutdown();
  });

  it('[F23] Mid-cinematic rejoin aborts active cinematic safely back to first-person camera', async () => {
    const { runtime, system, player } = createMockBedrockRuntime();
    const ctrl = new GameRuntimeController(runtime);
    await ctrl.startNewRun(player, 'warrior', 1234);
    void ctrl.cinematics.playStairDescent(player, {
      startWorldCenter: tileToWorldCenter(SPATIAL_CONSTANTS.ARENA_A_ORIGIN, 2, 2),
      destWorldCenter: tileToWorldCenter(SPATIAL_CONSTANTS.ARENA_B_ORIGIN, 2, 2),
    });
    await system.tickManyAsync(5);
    expect(ctrl.cinematics.isPlaying(player.id)).toBe(true);
    await ctrl.handlePlayerSpawn(player, false);
    expect(ctrl.cinematics.isPlaying(player.id)).toBe(false);
    expect(player.camera.activePreset).toBeNull();
    ctrl.shutdown();
  });

  it('[F23] 200 consecutive mixed ticks produce zero uncaught exceptions or leaked shapes', async () => {
    const { runtime, world, system, player } = createMockBedrockRuntime();
    const ctrl = new GameRuntimeController(runtime);
    ctrl.attachWorldEvents();
    await ctrl.startNewRun(player, 'duelist', 5555);
    for (let i = 0; i < 200; i++) {
      if (i % 40 === 0) ctrl.dispatchCommand(player, { type: 'wait' });
      system.tick();
    }
    ctrl.shutdown();
    expect(world.primitiveShapesManager.getShapes().length).toBe(0);
  });

  it('[F23] dispatchCommand before any active session returns null defensively', () => {
    const { runtime, player } = createMockBedrockRuntime();
    const ctrl = new GameRuntimeController(runtime);
    expect(ctrl.dispatchCommand(player, { type: 'wait' })).toBeNull();
  });

  it('[F23] Early-execution construction never invokes world.getDimension synchronously', () => {
    const { runtime, world } = createMockBedrockRuntime();
    const guardedRuntime = {
      ...runtime,
      world: {
        primitiveShapesManager: world.primitiveShapesManager,
        tickingAreaManager: world.tickingAreaManager,
        afterEvents: world.afterEvents,
        getAllPlayers: () => world.getAllPlayers(),
        getEntity: (id: string) => world.getEntity(id),
        getDimension: () => {
          throw new ReferenceError('Early execution violation');
        },
      },
    };
    const ctrl = new GameRuntimeController(guardedRuntime);
    ctrl.attachWorldEvents();
    ctrl.shutdown();
    expect(true).toBe(true);
  });
});
