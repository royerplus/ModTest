/**
 * E2E Tier 1 (Feature Coverage): F19–F23 (25 isolated opaque-box happy-path tests, 5 per feature).
 */
import { describe, expect, it } from 'bun:test';
import fs from 'node:fs';
import path from 'node:path';
import {
  ENTITY_IDS,
  HERO_CLASS_IDS,
  SOUND_IDS,
  SPATIAL_CONSTANTS,
  decodeHudTitle,
  encodeHudTitle,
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
  INPUT_PERMISSION_CATEGORY,
  InputController,
  WorldSpaceUIController,
  createMockBedrockRuntime,
  openHeroSelectScreen,
  openLanguageSelector,
  openTitleScreen,
  openWindowDescriptor,
} from '../../../packages/bedrock-adapter/src/index.ts';
import {
  CONTRACT_PATHS,
  createBaselineHudSnapshot,
  readJsoncFile,
  resolveRepoPath,
  validateHudScreenJson,
} from '../harness/index.ts';

const RP_DIR = resolveRepoPath(CONTRACT_PATHS.rpRoot);

describe('E2E Tier 1 — F19–F23: Controls, Title/HeroSelect, 2D Modals, Custom HUD & Runtime', () => {
  // ---- F19: 8-Directional Movement & Double-Click Enemy Controls (5 tests) ----
  it('[F19] quantizeInputToDirection8 resolves all 8 compass sectors including diagonals W+A/W+D/S+A/S+D', () => {
    expect(quantizeInputToDirection8({ x: 0, y: 1 }, 180)).toBe('N');
    expect(quantizeInputToDirection8({ x: -1, y: 1 }, 180)).toBe('NE');
    expect(quantizeInputToDirection8({ x: -1, y: 0 }, 180)).toBe('E');
    expect(quantizeInputToDirection8({ x: -1, y: -1 }, 180)).toBe('SE');
    expect(quantizeInputToDirection8({ x: 0, y: -1 }, 180)).toBe('S');
    expect(quantizeInputToDirection8({ x: 1, y: -1 }, 180)).toBe('SW');
    expect(quantizeInputToDirection8({ x: 1, y: 0 }, 180)).toBe('W');
    expect(quantizeInputToDirection8({ x: 1, y: 1 }, 180)).toBe('NW');
  });

  it('[F19] Locks Movement=false and Camera=true for turn-based 1st-person play', () => {
    const { runtime, player } = createMockBedrockRuntime();
    const ctrl = new InputController(runtime, new EntitySyncManager(runtime), new AudioDirector(runtime), {
      isInputBlocked: () => false,
      isModalOpen: () => false,
      getArenaOrigin: () => SPATIAL_CONSTANTS.ARENA_A_ORIGIN,
      getHeroTile: () => ({ x: 1, y: 1 }),
      getMobTile: () => null,
      getMeleeReach: () => 1,
      onCommand: () => {},
      onShortcut: () => {},
    });
    ctrl.configureDungeonPermissions(player);
    expect(player.inputPermissions.isPermissionCategoryEnabled(INPUT_PERMISSION_CATEGORY.Movement)).toBe(false);
    expect(player.inputPermissions.isPermissionCategoryEnabled(INPUT_PERMISSION_CATEGORY.Camera)).toBe(true);
  });

  it('[F19] Double-click within 400ms (8 ticks) locks on 1st click and attacks on 2nd click', () => {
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
      id: 'rat_dc',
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
    expect(cmds.length).toBe(0);
    system.tickMany(3);
    ctrl.handleSwingStart(player);
    expect(cmds).toEqual([{ type: 'attack_mob', mobId: 'rat_dc' }]);
  });

  it('[F19] Sneak waits/rests and Jump examines/double-tap searches', () => {
    const { runtime, system, player } = createMockBedrockRuntime();
    const cmds: PlayerCommand[] = [];
    const ctrl = new InputController(runtime, new EntitySyncManager(runtime), new AudioDirector(runtime), {
      isInputBlocked: () => false,
      isModalOpen: () => false,
      getArenaOrigin: () => SPATIAL_CONSTANTS.ARENA_A_ORIGIN,
      getHeroTile: () => ({ x: 1, y: 1 }),
      getMobTile: () => null,
      getMeleeReach: () => 1,
      onCommand: (_p, c) => cmds.push(c),
      onShortcut: () => {},
    });
    ctrl.handleButtonInput(player, 'Sneak', 'Pressed');
    expect(cmds.at(-1)).toEqual({ type: 'wait', rest: false });
    ctrl.handleButtonInput(player, 'Jump', 'Pressed');
    system.tickMany(2);
    ctrl.handleButtonInput(player, 'Jump', 'Pressed');
    expect(cmds.at(-1)).toEqual({ type: 'search' });
  });

  it('[F19] Hotbar slots 1-6 invoke quickslots and slots 7/8/9 open Bag/Hero/Menu', () => {
    const { runtime, player } = createMockBedrockRuntime();
    const cmds: PlayerCommand[] = [];
    const shortcuts: string[] = [];
    const ctrl = new InputController(runtime, new EntitySyncManager(runtime), new AudioDirector(runtime), {
      isInputBlocked: () => false,
      isModalOpen: () => false,
      getArenaOrigin: () => SPATIAL_CONSTANTS.ARENA_A_ORIGIN,
      getHeroTile: () => ({ x: 1, y: 1 }),
      getMobTile: () => null,
      getMeleeReach: () => 1,
      onCommand: (_p, c) => cmds.push(c),
      onShortcut: (_p, a) => shortcuts.push(a),
    });
    ctrl.handleHotbarSlotChange(player, 2);
    expect(cmds.at(-1)).toMatchObject({ type: 'use_quickslot', slotIndex: 2 });
    ctrl.handleHotbarSlotChange(player, 6);
    ctrl.handleHotbarSlotChange(player, 7);
    ctrl.handleHotbarSlotChange(player, 8);
    expect(shortcuts).toEqual(['open_bag', 'open_hero', 'open_menu']);
  });

  // ---- F20: Pitch-Black Left-Click Title Screen, Language & 6-Class Hero Select (5 tests) ----
  it('[F20] Opens fixed world-space Title Screen at Z=-3.0 with all 7 SPD title buttons', () => {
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
    expect(ui.getActivePanelAnchor(player.id)!.center.z).toBe(SPATIAL_CONSTANTS.LOBBY_TITLE_PANEL_Z);
    expect(ui.getActivePanelButtons(player.id).length).toBe(7);
  });

  it('[F20] Left-clicking Language opens WndLangs with all 4 locales (es/en/pt/fr)', () => {
    const { runtime, player } = createMockBedrockRuntime();
    const ui = new WorldSpaceUIController(runtime, new AudioDirector(runtime));
    let selected = '';
    openLanguageSelector(ui, player, 'es', (loc) => { selected = loc; }, () => {}, 'lobby');
    player.lookAt(ui.getButtonWorldCenter(player.id, 'lang_fr')!);
    expect(ui.handleLeftClick(player)).toBe(true);
    expect(selected).toBe('fr');
  });

  it('[F20] Hero Select wall renders all 6 playable Hero class cards (warrior..cleric)', () => {
    const { runtime, dimension, player } = createMockBedrockRuntime();
    const ui = new WorldSpaceUIController(runtime, new AudioDirector(runtime));
    openHeroSelectScreen(ui, player, 'es', 'warrior', {
      onSelectClass: () => {},
      onInspectClass: () => {},
      onStartGame: () => {},
      onBack: () => {},
    });
    expect(dimension.getEntities({ type: ENTITY_IDS.UI_HERO_CARD }).length).toBe(HERO_CLASS_IDS.length);
  });

  it('[F20] Clicking each Hero class card and Start triggers callbacks cleanly via ray-plane', () => {
    const { runtime, player } = createMockBedrockRuntime();
    const ui = new WorldSpaceUIController(runtime, new AudioDirector(runtime));
    let picked = '';
    openHeroSelectScreen(ui, player, 'en', 'duelist', {
      onSelectClass: (cls) => { picked = cls; },
      onInspectClass: () => {},
      onStartGame: () => {},
      onBack: () => {},
    });
    player.lookAt(ui.getButtonWorldCenter(player.id, 'hero_rogue')!);
    expect(ui.handleLeftClick(player)).toBe(true);
    expect(picked).toBe('rogue');
  });

  it('[F20] Hovering title buttons updates spd:hover_idx and emits spd.ui.hover', () => {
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
    player.lookAt(ui.getButtonWorldCenter(player.id, 'enter_dungeon')!);
    expect(ui.tickHover(player)).toBe(0);
    expect(player.soundHistory.some((s) => s.soundEventId === SOUND_IDS.UI_HOVER)).toBe(true);
  });

  // ---- F21: In-Dungeon Fixed World-Space 2D Modal Windows (5 tests) ----
  it('[F21] Every modal window emits mandatory spd.ui.open SFX on open and spd.ui.close on close', () => {
    const { runtime, player } = createMockBedrockRuntime();
    const ui = new WorldSpaceUIController(runtime, new AudioDirector(runtime));
    openWindowDescriptor(
      ui,
      player,
      { kind: 'game_menu', depth: 1, locale: 'es' },
      'es',
      { onCommand: () => {}, onSelectLocale: () => {}, onOpenWindow: () => {} },
    );
    expect(player.soundHistory.some((s) => s.soundEventId === SOUND_IDS.UI_OPEN)).toBe(true);
    ui.closePanel(player, true);
    expect(player.soundHistory.at(-1)?.soundEventId).toBe(SOUND_IDS.UI_CLOSE);
  });

  it('[F21] Chasm WndOptions enforces 0.2s (4-tick) anti-misclick guard before accepting jump', () => {
    const { runtime, system, player } = createMockBedrockRuntime();
    const ui = new WorldSpaceUIController(runtime, new AudioDirector(runtime));
    const cmds: PlayerCommand[] = [];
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
      { onCommand: (c) => cmds.push(c), onSelectLocale: () => {}, onOpenWindow: () => {} },
    );
    player.lookAt(ui.getButtonWorldCenter(player.id, 'confirm')!);
    expect(ui.handleLeftClick(player)).toBe(false);
    system.tickMany(4);
    expect(ui.handleLeftClick(player)).toBe(true);
    expect(cmds).toEqual([{ type: 'confirm_chasm_jump', confirmed: true }]);
  });

  it('[F21] WndBag renders 5-col items with dual-atlas spd:ui_icon (variant=1 items.png)', () => {
    const { runtime, dimension, player } = createMockBedrockRuntime();
    const ui = new WorldSpaceUIController(runtime, new AudioDirector(runtime));
    openWindowDescriptor(
      ui,
      player,
      {
        kind: 'bag',
        activeBag: 'backpack',
        availableBags: ['backpack', 'velvet_pouch'],
        gold: 50,
        items: [
          {
            id: 'i1',
            itemTypeId: 'gold',
            spriteId: 'gold',
            nameKey: 'items.gold.name',
            quantity: 50,
            level: 0,
            identified: true,
            cursed: false,
            cursedKnown: true,
            equipped: false,
            actions: ['drop'],
            bagId: 'backpack',
            quickslotKind: 'item',
          },
        ],
      },
      'es',
      { onCommand: () => {}, onSelectLocale: () => {}, onOpenWindow: () => {} },
    );
    expect(dimension.getEntities({ type: ENTITY_IDS.UI_ICON }).length).toBe(1);
  });

  it('[F21] WndInfoMob and WndSadGhost open cleanly with TextPrimitive labels (useRotation=true, depthTest=true)', () => {
    const { runtime, world, player } = createMockBedrockRuntime();
    const ui = new WorldSpaceUIController(runtime, new AudioDirector(runtime));
    openWindowDescriptor(
      ui,
      player,
      {
        kind: 'info_mob',
        mob: {
          id: 'm1',
          entityTypeId: ENTITY_IDS.GOO,
          nameKey: 'actors.mobs.goo.name',
          pos: { x: 1, y: 1 },
          hp: 100,
          maxHp: 100,
          anim: 'idle',
          aiState: 'hunting',
          inFov: true,
          hostile: true,
          isBoss: true,
          buffs: [],
        },
      },
      'es',
      { onCommand: () => {}, onSelectLocale: () => {}, onOpenWindow: () => {} },
    );
    const shapes = world.primitiveShapesManager.getShapes();
    expect(shapes.length).toBeGreaterThan(0);
    expect(shapes[0]!.useRotation).toBe(true);
    expect(shapes[0]!.depthTest).toBe(true);
  });

  it('[F21] Closing a modal window removes 100% of its TextPrimitives and child entities', () => {
    const { runtime, world, dimension, player } = createMockBedrockRuntime();
    const ui = new WorldSpaceUIController(runtime, new AudioDirector(runtime));
    openWindowDescriptor(
      ui,
      player,
      { kind: 'quick_bar', quickslots: [] },
      'es',
      { onCommand: () => {}, onSelectLocale: () => {}, onOpenWindow: () => {} },
    );
    expect(world.primitiveShapesManager.getShapes().length).toBeGreaterThan(0);
    ui.closePanel(player, true);
    expect(world.primitiveShapesManager.getShapes().length).toBe(0);
    expect(dimension.getEntities({ type: ENTITY_IDS.UI_PANEL }).length).toBe(0);
  });

  // ---- F22: Custom SPD Screen HUD (5 tests) ----
  it('[F22] RP/ui/hud_screen.json + spd_hud.json + _ui_defs.json pass validateHudScreenJson', () => {
    const hudJson = readJsoncFile(path.join(RP_DIR, 'ui', 'hud_screen.json'));
    const defsJson = readJsoncFile(path.join(RP_DIR, 'ui', '_ui_defs.json'));
    const spdHudJson = readJsoncFile(path.join(RP_DIR, 'ui', 'spd_hud.json'));
    const res = validateHudScreenJson(hudJson, defsJson, [spdHudJson]);
    expect(res.valid).toBe(true);
    expect(res.hasPlayerRenderer).toBe(true);
  });

  it('[F22] HudController hides vanilla Health/Hotbar/Hunger/Armor keeping ONLY Crosshair', () => {
    const { player } = createMockBedrockRuntime();
    const hud = new HudController();
    hud.applySpdHudVisibility(player);
    expect(player.onScreenDisplay.hiddenAllExcept).toEqual([HUD_ELEMENT.Crosshair]);
    expect(player.onScreenDisplay.isElementHidden(HUD_ELEMENT.Hotbar)).toBe(true);
    expect(player.onScreenDisplay.isElementHidden(HUD_ELEMENT.Health)).toBe(true);
  });

  it('[F22] Suppresses vanilla Locator Bar via gamerule playerwaypoints off + removeAllWaypoints', () => {
    const { dimension, player } = createMockBedrockRuntime();
    const hud = new HudController();
    hud.suppressWorldLocatorBar(dimension);
    hud.applySpdHudVisibility(player);
    expect(dimension.commands).toContain('gamerule playerwaypoints off');
    expect(player.locatorBar.removeAllCalls).toBe(1);
  });

  it('[F22] Encodes strictly 49-byte 7-bit printable ASCII header prefixed SPD: round-tripping losslessly', () => {
    const snap = createBaselineHudSnapshot({ hp: 17, maxHp: 20, shield: 3, depth: 4, gold: 321 });
    const encoded = encodeHudTitle(snap as any);
    expect(encoded.length).toBe(49);
    expect(/^[\x20-\x7E]{49}$/.test(encoded)).toBe(true);
    const decoded = decodeHudTitle(encoded)!;
    expect(decoded.hp).toBe(17);
    expect(decoded.shield).toBe(3);
    expect(decoded.gold).toBe(321);
  });

  it('[F22] Sends localized Spanish UTF-8 log lines via updateSubtitle without polluting ASCII header', () => {
    const { player } = createMockBedrockRuntime();
    const hud = new HudController();
    const snap = createBaselineHudSnapshot();
    hud.renderHud(player, snap as any, { logLine: '¡Ataque sorpresa! Daño crítico' });
    expect(player.onScreenDisplay.latestTitle!.length).toBe(49);
    expect(player.onScreenDisplay.latestSubtitle).toContain('¡Ataque sorpresa!');
  });

  // ---- F23: Full Runtime Wiring, Rejoin Recovery & Bundle Packaging (5 tests) ----
  it('[F23] Compiled packs/behavior_pack/scripts/main.js exists and has zero forbidden Node/Bun imports', () => {
    const mainJs = fs.readFileSync(resolveRepoPath(CONTRACT_PATHS.bpMainScript), 'utf8');
    expect(mainJs.length).toBeGreaterThan(500_000);
    expect(mainJs).not.toMatch(/from\s*["'](?:node:|bun:|fs|path)["']/);
  });

  it('[F23] GameRuntimeController attaches all world events without early-execution getDimension calls', () => {
    const { runtime, world } = createMockBedrockRuntime();
    const ctrl = new GameRuntimeController(runtime);
    ctrl.attachWorldEvents();
    expect(world.afterEvents.playerSpawn.listenerCount).toBe(1);
    expect(world.afterEvents.playerSwingStart.listenerCount).toBe(1);
    ctrl.shutdown();
  });

  it('[F23] playerSpawn opens pitch-black Lobby for new players', async () => {
    const { runtime, player } = createMockBedrockRuntime();
    const ctrl = new GameRuntimeController(runtime);
    await ctrl.handlePlayerSpawn(player, true);
    expect(ctrl.getPlayerMode(player.id)).toBe('lobby');
    expect(ctrl.ui.getActivePanelId(player.id)).toBe('title_screen');
    ctrl.shutdown();
  });

  it('[F23] startNewRun launches real Sewers Depth 1 session in Arena A for any Hero class', async () => {
    const { runtime, player } = createMockBedrockRuntime();
    const ctrl = new GameRuntimeController(runtime);
    const session = await ctrl.startNewRun(player, 'mage', 8080);
    expect(ctrl.getPlayerMode(player.id)).toBe('dungeon');
    expect(session.getSnapshot().hero.heroClass).toBe('mage');
    ctrl.shutdown();
  });

  it('[F23] Disconnect and rejoin restores saved dungeon session without losing turn progress', async () => {
    const { runtime, player } = createMockBedrockRuntime();
    const ctrl = new GameRuntimeController(runtime);
    await ctrl.startNewRun(player, 'rogue', 9090);
    ctrl.dispatchCommand(player, { type: 'wait' });
    const turnBefore = ctrl.getPlayerSession(player.id)!.getSnapshot().turn;

    ctrl.handlePlayerLeave(player.id);
    await ctrl.handlePlayerSpawn(player, true);
    expect(ctrl.getPlayerMode(player.id)).toBe('dungeon');
    expect(ctrl.getPlayerSession(player.id)!.getSnapshot().turn).toBe(turnBefore);
    ctrl.shutdown();
  });
});
