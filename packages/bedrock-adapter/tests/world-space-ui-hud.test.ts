import { describe, expect, it } from 'bun:test';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import {
  ENTITY_IDS,
  ENTITY_PROPERTY_IDS,
  HERO_CLASS_IDS,
  SOUND_IDS,
  SPATIAL_CONSTANTS,
  decodeHudTitle,
  type HeroClassId,
  type HudSnapshot,
  type LocaleCode,
  type PlayerCommand,
} from '@spd/shared';
import {
  AudioDirector,
  HUD_ELEMENT,
  HudController,
  WorldSpaceUIController,
  computeWallSafeAnchor,
  createMockBedrockRuntime,
  openHeroSelectScreen,
  openLanguageSelector,
  openTitleScreen,
  openWindowDescriptor,
} from '../src/index.ts';

describe('M4 F20–F22 — World-Space 2D UI, Lobby Menus, Dungeon Windows & Custom HUD', () => {
  it('computes wall-safe corridor anchor avoiding front and side walls', () => {
    const { dimension, player } = createMockBedrockRuntime();
    player.teleport({ x: 261.0, y: 100.0, z: 261.0 }, { checkForBlocks: false, rotation: { x: 0, y: 180 } });

    // Place a solid wall 1.5m ahead (at Z=259) and close wall on left (X=260)
    for (let x = 259; x <= 263; x++) {
      for (let y = 100; y <= 103; y++) {
        dimension.getBlock({ x, y, z: 259 }).setType('spd:sewer_wall');
      }
    }
    for (let z = 259; z <= 262; z++) {
      for (let y = 100; y <= 103; y++) {
        dimension.getBlock({ x: 259, y, z }).setType('spd:sewer_wall');
      }
    }

    const anchor = computeWallSafeAnchor(dimension, player, 1.6, 1.1);
    expect(anchor.distance).toBeGreaterThanOrEqual(0.95);
    expect(anchor.distance).toBeLessThanOrEqual(1.45);
    // Must stay strictly in front of the Z=259 wall (`z > 259.95`)!
    expect(anchor.center.z).toBeGreaterThan(259.95);
  });

  it('drives Title Screen -> Language hot-swap -> 6-Class Hero Select 100% via left-clicks', () => {
    const { runtime, dimension, world, player } = createMockBedrockRuntime();
    const audio = new AudioDirector(runtime);
    const ui = new WorldSpaceUIController(runtime, audio);

    player.teleport(SPATIAL_CONSTANTS.LOBBY_PLAYER_POS, {
      checkForBlocks: false,
      rotation: { x: 0, y: SPATIAL_CONSTANTS.LOBBY_PLAYER_YAW_DEG },
    });

    let activeLocale = 'es' as LocaleCode;
    let selectedHero = 'warrior' as HeroClassId;
    let startedHero = null as HeroClassId | null;

    const showTitle = () =>
      openTitleScreen(ui, player, activeLocale, {
        onEnterDungeon: showHeroSelect,
        onOpenLanguage: () =>
          openLanguageSelector(
            ui,
            player,
            activeLocale,
            (loc) => {
              activeLocale = loc;
              showTitle();
            },
            showTitle,
            'lobby',
          ),
        onOpenJournal: () => {},
        onOpenRankings: () => {},
        onOpenBadges: () => {},
        onOpenSettings: () => {},
        onOpenAbout: () => {},
      });

    const showHeroSelect = () =>
      openHeroSelectScreen(ui, player, activeLocale, selectedHero, {
        onSelectClass: (cls) => {
          selectedHero = cls;
          showHeroSelect();
        },
        onInspectClass: () => {},
        onStartGame: (cls) => {
          startedHero = cls;
          ui.closePanel(player, false);
        },
        onBack: showTitle,
      });

    showTitle();
    expect(ui.getActivePanelId(player.id)).toBe('title_screen');
    expect(player.soundHistory.some((s) => s.soundEventId === SOUND_IDS.UI_OPEN)).toBe(true);

    // 1. Aim at Language button and left-click -> opens WndLangs
    player.lookAt(ui.getButtonWorldCenter(player.id, 'language')!);
    expect(ui.tickHover(player)).toBeGreaterThanOrEqual(0);
    expect(player.soundHistory.some((s) => s.soundEventId === SOUND_IDS.UI_HOVER)).toBe(true);
    expect(ui.handleLeftClick(player)).toBe(true);
    expect(ui.getActivePanelId(player.id)).toBe('wnd_langs');

    // 2. Left-click English -> live hot-swap to 'en' & returns to Title
    player.lookAt(ui.getButtonWorldCenter(player.id, 'lang_en')!);
    expect(ui.handleLeftClick(player)).toBe(true);
    expect(activeLocale).toBe('en');
    expect(ui.getActivePanelId(player.id)).toBe('title_screen');

    // 3. Left-click Enter Dungeon -> opens 6-Class Hero Select Wall (all 6 cards!)
    player.lookAt(ui.getButtonWorldCenter(player.id, 'enter_dungeon')!);
    expect(ui.handleLeftClick(player)).toBe(true);
    expect(ui.getActivePanelId(player.id)).toBe('hero_select');
    const heroCards = dimension.getEntities({ type: ENTITY_IDS.UI_HERO_CARD });
    expect(heroCards.length).toBe(HERO_CLASS_IDS.length);

    // 4. Select Cleric & click Start Game
    player.lookAt(ui.getButtonWorldCenter(player.id, 'hero_cleric')!);
    expect(ui.handleLeftClick(player)).toBe(true);
    expect(selectedHero).toBe('cleric');

    player.lookAt(ui.getButtonWorldCenter(player.id, 'start_game')!);
    expect(ui.handleLeftClick(player)).toBe(true);
    expect(startedHero).toBe('cleric');

    // Zero leaked UI entities or TextPrimitives after closing!
    expect(ui.hasOpenPanel(player.id)).toBe(false);
    expect(world.primitiveShapesManager.getShapes().length).toBe(0);
    expect(dimension.getEntities({ type: ENTITY_IDS.UI_HERO_CARD }).length).toBe(0);
  });

  it('enforces 0.2s (4-tick) anti-misclick guard on Chasm WndOptions and dual-atlas icons on WndBag', () => {
    const { runtime, dimension, system, player } = createMockBedrockRuntime();
    const audio = new AudioDirector(runtime);
    const ui = new WorldSpaceUIController(runtime, audio);

    const commands: PlayerCommand[] = [];
    const openCountBefore = player.soundHistory.filter((s) => s.soundEventId === SOUND_IDS.UI_OPEN).length;

    // 1. Chasm confirmation window with 0.2s (4-tick) anti-misclick guard
    openWindowDescriptor(
      ui,
      player,
      {
        kind: 'options',
        id: 'chasm_confirm',
        titleKey: 'levels.features.chasm.title',
        messageKey: 'levels.features.chasm.jump',
        guardSeconds: 0.2,
        options: [
          { id: 'confirm', labelKey: 'levels.features.chasm.yes' },
          { id: 'cancel', labelKey: 'levels.features.chasm.no' },
        ],
      },
      'es',
      {
        onCommand: (cmd) => commands.push(cmd),
        onSelectLocale: () => {},
        onOpenWindow: () => {},
      },
    );

    // Mandatory `spd.ui.open` played!
    const openCountAfter = player.soundHistory.filter((s) => s.soundEventId === SOUND_IDS.UI_OPEN).length;
    expect(openCountAfter).toBe(openCountBefore + 1);

    // Aim at Confirm button -> clicks during ticks 0..3 MUST be blocked by 0.2s guard!
    player.lookAt(ui.getButtonWorldCenter(player.id, 'confirm')!);
    expect(ui.handleLeftClick(player)).toBe(false);
    system.tickMany(3);
    expect(ui.handleLeftClick(player)).toBe(false);
    expect(commands.length).toBe(0);

    // On tick 4 (>= 0.2s), click succeeds!
    system.tick();
    expect(ui.handleLeftClick(player)).toBe(true);
    expect(commands).toEqual([{ type: 'confirm_chasm_jump', confirmed: true }]);

    // 2. WndBag uses dual-atlas `spd:ui_icon` (`variant = 1` -> `items.png` 16×32!)
    openWindowDescriptor(
      ui,
      player,
      {
        kind: 'bag',
        activeBag: 'backpack',
        availableBags: ['backpack', 'velvet_pouch'],
        gold: 120,
        items: [
          {
            id: 'item_1',
            itemTypeId: 'ration',
            spriteId: 'ration',
            nameKey: 'items.food.food.name',
            quantity: 2,
            level: 0,
            identified: true,
            cursed: false,
            cursedKnown: true,
            equipped: false,
            actions: ['eat', 'drop'],
            bagId: 'backpack',
            quickslotKind: 'food',
          },
        ],
      },
      'es',
      {
        onCommand: () => {},
        onSelectLocale: () => {},
        onOpenWindow: () => {},
      },
    );

    const icons = dimension.getEntities({ type: ENTITY_IDS.UI_ICON });
    expect(icons.length).toBe(1);
    expect(icons[0]!.getProperty(ENTITY_PROPERTY_IDS.VARIANT)).toBe(1);
    ui.closePanel(player, true);
    expect(player.soundHistory.at(-1)?.soundEventId).toBe(SOUND_IDS.UI_CLOSE);
  });

  it('hides vanilla HUD clutter, pushes 49-byte ASCII HUD title, and verifies RP/ui JSON UI assets', () => {
    const { dimension, player } = createMockBedrockRuntime();
    const hudCtrl = new HudController();

    hudCtrl.suppressWorldLocatorBar(dimension);
    expect(dimension.commands).toContain('gamerule playerwaypoints off');

    hudCtrl.applySpdHudVisibility(player);
    expect(player.onScreenDisplay.hiddenAllExcept).toEqual([HUD_ELEMENT.Crosshair]);
    expect(player.onScreenDisplay.isElementHidden(HUD_ELEMENT.Health)).toBe(true);
    expect(player.onScreenDisplay.isElementHidden(HUD_ELEMENT.Hotbar)).toBe(true);
    expect(player.locatorBar.removeAllCalls).toBe(1);

    const snap: HudSnapshot = {
      heroClass: 'mage',
      hp: 18,
      maxHp: 20,
      shield: 4,
      exp: 3,
      maxExp: 10,
      level: 1,
      strength: 10,
      depth: 2,
      gold: 85,
      dangerCount: 2,
      keys: { iron: 1, golden: 0, crystal: 1, worn: 0 },
      feeling: 'water',
      hungerState: 'fed',
      hasTorch: false,
      isBlind: false,
      bossVisible: false,
      bossEnraged: false,
      floorLocked: false,
      buffs: [],
      quickslots: [{ slotIndex: 0, itemId: 'staff', spriteId: 'mages_staff', kind: 'wand', selected: true }],
    };

    expect(hudCtrl.renderHud(player, snap, { logLine: '¡Golpe sorpresa!' })).toBe(true);
    // Deduplication: identical push returns false
    expect(hudCtrl.renderHud(player, snap, { logLine: '¡Golpe sorpresa!' })).toBe(false);

    const title = player.onScreenDisplay.latestTitle!;
    expect(title.length).toBe(49);
    const decoded = decodeHudTitle(title)!;
    expect(decoded.hp).toBe(18);
    expect(decoded.shield).toBe(4);
    expect(decoded.gold).toBe(85);
    expect(decoded.depth).toBe(2);
    expect(player.onScreenDisplay.latestSubtitle).toBe('¡Golpe sorpresa!');

    // Verify RP/ui JSON UI files on disk
    const uiDir = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../../../packs/resource_pack/ui');
    const defs = JSON.parse(fs.readFileSync(path.join(uiDir, '_ui_defs.json'), 'utf8'));
    const screen = JSON.parse(fs.readFileSync(path.join(uiDir, 'hud_screen.json'), 'utf8'));
    const spdHudRaw = fs.readFileSync(path.join(uiDir, 'spd_hud.json'), 'utf8');
    expect(defs.ui_defs).toContain('ui/spd_hud.json');
    expect(screen.locator_bar.ignored).toBe(true);
    expect(spdHudRaw).toContain('"hud_player_renderer"');
  });
});
