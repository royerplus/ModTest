/**
 * F20 — Pitch-Black Void Title Screen, Live Language Selector (`WndLangs`),
 * About/Credits (GPLv3 + Evan + Freesound), and 6-Class Hero Select Wall.
 *
 * 100% controlled by left-clicks (`playerSwingStart` + analytical ray-plane)
 * inside the pitch-black `spd:void_black` Lobby (`Z = -3.0`), preserving ALL
 * 6 Hero classes (`warrior`, `mage`, `rogue`, `huntress`, `duelist`, `cleric`)
 * and live hot-swap across all 4 locales (`es`, `en`, `pt`, `fr`).
 */

import {
  AVAILABLE_LOCALES,
  ENTITY_IDS,
  HERO_CLASS_IDS,
  LOCALE_NATIVE_NAMES,
  t,
  type HeroClassId,
  type LocaleCode,
} from '@spd/shared';
import type { BedrockPlayerLike } from '../runtime/bedrock-types.ts';
import type {
  UiButtonRect,
  UiTextLabel,
  WorldSpacePanelSpec,
  WorldSpaceUIController,
} from './world-space-ui-controller.ts';

export interface TitleScreenCallbacks {
  onEnterDungeon(): void;
  onOpenLanguage(): void;
  onOpenJournal(): void;
  onOpenRankings(): void;
  onOpenBadges(): void;
  onOpenSettings(): void;
  onOpenAbout(): void;
}

export interface HeroSelectCallbacks {
  onSelectClass(heroClass: HeroClassId): void;
  onInspectClass(heroClass: HeroClassId): void;
  onStartGame(heroClass: HeroClassId): void;
  onBack(): void;
}

export function buildTitleScreenSpec(
  locale: LocaleCode,
  callbacks: TitleScreenCallbacks,
  playOpenSfx = true,
): WorldSpacePanelSpec {
  const buttons: UiButtonRect[] = [
    {
      id: 'enter_dungeon',
      label: t('scenes.titlescene.enter', undefined, locale),
      u0: 0.2,
      v0: 0.34,
      u1: 0.8,
      v1: 0.48,
      entityTypeId: ENTITY_IDS.UI_BUTTON,
      entityVariant: 0,
      labelColor: { red: 1.0, green: 0.9, blue: 0.4, alpha: 1 },
      onClick: callbacks.onEnterDungeon,
    },
    {
      id: 'language',
      label: `${t('mod.ui.language', undefined, locale)}: ${LOCALE_NATIVE_NAMES[locale]}`,
      u0: 0.12,
      v0: 0.51,
      u1: 0.48,
      v1: 0.62,
      entityTypeId: ENTITY_IDS.UI_BUTTON,
      entityVariant: 1,
      onClick: callbacks.onOpenLanguage,
    },
    {
      id: 'journal',
      label: t('scenes.titlescene.journal', undefined, locale),
      u0: 0.52,
      v0: 0.51,
      u1: 0.88,
      v1: 0.62,
      entityTypeId: ENTITY_IDS.UI_BUTTON,
      entityVariant: 1,
      onClick: callbacks.onOpenJournal,
    },
    {
      id: 'rankings',
      label: t('scenes.titlescene.rankings', undefined, locale),
      u0: 0.12,
      v0: 0.65,
      u1: 0.48,
      v1: 0.76,
      entityTypeId: ENTITY_IDS.UI_BUTTON,
      entityVariant: 1,
      onClick: callbacks.onOpenRankings,
    },
    {
      id: 'badges',
      label: t('scenes.titlescene.badges', undefined, locale),
      u0: 0.52,
      v0: 0.65,
      u1: 0.88,
      v1: 0.76,
      entityTypeId: ENTITY_IDS.UI_BUTTON,
      entityVariant: 1,
      onClick: callbacks.onOpenBadges,
    },
    {
      id: 'settings',
      label: t('scenes.titlescene.settings', undefined, locale),
      u0: 0.12,
      v0: 0.79,
      u1: 0.48,
      v1: 0.9,
      entityTypeId: ENTITY_IDS.UI_BUTTON,
      entityVariant: 1,
      onClick: callbacks.onOpenSettings,
    },
    {
      id: 'about',
      label: t('scenes.titlescene.about', undefined, locale),
      u0: 0.52,
      v0: 0.79,
      u1: 0.88,
      v1: 0.9,
      entityTypeId: ENTITY_IDS.UI_BUTTON,
      entityVariant: 1,
      onClick: callbacks.onOpenAbout,
    },
  ];

  const labels: UiTextLabel[] = [
    {
      text: 'SHATTERED PIXEL DUNGEON',
      u: 0.5,
      v: 0.14,
      scale: 0.85,
      color: { red: 1.0, green: 0.88, blue: 0.35, alpha: 1 },
    },
    {
      text: 'Bedrock 2.5D • v4.0.3 (GPLv3)',
      u: 0.5,
      v: 0.24,
      scale: 0.45,
      color: { red: 0.78, green: 0.82, blue: 0.9, alpha: 1 },
    },
  ];

  return {
    id: 'title_screen',
    width: 4.0,
    height: 2.4,
    anchor: 'lobby',
    backdropEntityId: ENTITY_IDS.UI_TITLE_PANEL,
    backdropVariant: 0,
    buttons,
    labels,
    cancelable: false,
    playOpenSfx,
  };
}

export function openTitleScreen(
  ui: WorldSpaceUIController,
  player: BedrockPlayerLike,
  locale: LocaleCode,
  callbacks: TitleScreenCallbacks,
  playOpenSfx = true,
): void {
  ui.openPanel(player, buildTitleScreenSpec(locale, callbacks, playOpenSfx));
}

export function buildHeroSelectSpec(
  locale: LocaleCode,
  selectedClass: HeroClassId,
  callbacks: HeroSelectCallbacks,
): WorldSpacePanelSpec {
  const buttons: UiButtonRect[] = [];

  // 6-class 3×2 card grid (`spd:ui_hero_card`, `spd:variant = 0..5`)
  for (let i = 0; i < HERO_CLASS_IDS.length; i++) {
    const cls = HERO_CLASS_IDS[i]!;
    const col = i % 3;
    const row = Math.floor(i / 3);
    const u0 = 0.08 + col * 0.29;
    const v0 = 0.18 + row * 0.27;
    const isSelected = cls === selectedClass;
    buttons.push({
      id: `hero_${cls}`,
      label: t(`actors.hero.heroclass.${cls}`, undefined, locale),
      u0,
      v0,
      u1: u0 + 0.26,
      v1: v0 + 0.22,
      entityTypeId: ENTITY_IDS.UI_HERO_CARD,
      entityVariant: i,
      labelColor: isSelected
        ? { red: 1.0, green: 0.92, blue: 0.3, alpha: 1 }
        : { red: 0.92, green: 0.92, blue: 0.92, alpha: 1 },
      onClick: () => callbacks.onSelectClass(cls),
    });
  }

  // Bottom action row: Back | Class Info | Start Game
  buttons.push(
    {
      id: 'back',
      label: t('mod.ui.back', undefined, locale),
      u0: 0.08,
      v0: 0.8,
      u1: 0.28,
      v1: 0.93,
      entityTypeId: ENTITY_IDS.UI_BUTTON,
      entityVariant: 1,
      onClick: callbacks.onBack,
    },
    {
      id: 'hero_info',
      label: t('mod.ui.hero_info', undefined, locale),
      u0: 0.31,
      v0: 0.8,
      u1: 0.56,
      v1: 0.93,
      entityTypeId: ENTITY_IDS.UI_BUTTON,
      entityVariant: 1,
      onClick: () => callbacks.onInspectClass(selectedClass),
    },
    {
      id: 'start_game',
      label: t('scenes.heroselectscene.start', undefined, locale),
      u0: 0.59,
      v0: 0.8,
      u1: 0.92,
      v1: 0.93,
      entityTypeId: ENTITY_IDS.UI_BUTTON,
      entityVariant: 0,
      labelColor: { red: 0.4, green: 1.0, blue: 0.5, alpha: 1 },
      onClick: () => callbacks.onStartGame(selectedClass),
    },
  );

  const selectedName = t(`actors.hero.heroclass.${selectedClass}`, undefined, locale);
  const selectedDesc = t(`actors.hero.heroclass.${selectedClass}_desc`, undefined, locale);

  const labels: UiTextLabel[] = [
    {
      text: t('scenes.heroselectscene.title', undefined, locale),
      u: 0.5,
      v: 0.08,
      scale: 0.72,
      color: { red: 1.0, green: 0.9, blue: 0.4, alpha: 1 },
    },
    {
      text: `${selectedName}: ${selectedDesc.slice(0, 72)}`,
      u: 0.5,
      v: 0.73,
      scale: 0.42,
      color: { red: 0.88, green: 0.92, blue: 1.0, alpha: 1 },
    },
  ];

  return {
    id: 'hero_select',
    width: 4.2,
    height: 2.5,
    anchor: 'lobby',
    backdropEntityId: ENTITY_IDS.UI_TITLE_PANEL,
    backdropVariant: 1,
    buttons,
    labels,
    cancelable: false,
    playOpenSfx: true,
  };
}

export function openHeroSelectScreen(
  ui: WorldSpaceUIController,
  player: BedrockPlayerLike,
  locale: LocaleCode,
  selectedClass: HeroClassId,
  callbacks: HeroSelectCallbacks,
): void {
  ui.openPanel(player, buildHeroSelectSpec(locale, selectedClass, callbacks));
}

export function openLanguageSelector(
  ui: WorldSpaceUIController,
  player: BedrockPlayerLike,
  currentLocale: LocaleCode,
  onSelectLocale: (locale: LocaleCode) => void,
  onClose: () => void,
  anchor: 'lobby' | 'wall_safe' = 'lobby',
): void {
  const buttons: UiButtonRect[] = AVAILABLE_LOCALES.map((loc, idx) => {
    const v0 = 0.22 + idx * 0.14;
    const active = loc === currentLocale;
    return {
      id: `lang_${loc}`,
      label: active ? `> ${LOCALE_NATIVE_NAMES[loc]} <` : LOCALE_NATIVE_NAMES[loc],
      u0: 0.18,
      v0,
      u1: 0.82,
      v1: v0 + 0.11,
      entityTypeId: ENTITY_IDS.UI_BUTTON,
      entityVariant: active ? 0 : 1,
      labelColor: active
        ? { red: 1.0, green: 0.9, blue: 0.35, alpha: 1 }
        : { red: 0.95, green: 0.95, blue: 0.95, alpha: 1 },
      onClick: () => onSelectLocale(loc),
    };
  });

  buttons.push({
    id: 'close',
    label: t('mod.ui.back', undefined, currentLocale),
    u0: 0.3,
    v0: 0.82,
    u1: 0.7,
    v1: 0.93,
    entityTypeId: ENTITY_IDS.UI_BUTTON,
    entityVariant: 1,
    onClick: onClose,
  });

  ui.openPanel(player, {
    id: 'wnd_langs',
    width: anchor === 'lobby' ? 3.2 : 1.5,
    height: anchor === 'lobby' ? 2.1 : 1.1,
    anchor,
    backdropEntityId: ENTITY_IDS.UI_PANEL,
    buttons,
    labels: [
      {
        text: t('mod.ui.language', undefined, currentLocale),
        u: 0.5,
        v: 0.1,
        scale: 0.7,
        color: { red: 1.0, green: 0.9, blue: 0.4, alpha: 1 },
      },
    ],
    cancelable: anchor === 'wall_safe',
    onDismiss: onClose,
    playOpenSfx: true,
  });
}

export function openAboutCreditsScreen(
  ui: WorldSpaceUIController,
  player: BedrockPlayerLike,
  locale: LocaleCode,
  onClose: () => void,
  anchor: 'lobby' | 'wall_safe' = 'lobby',
): void {
  ui.openPanel(player, {
    id: 'wnd_about',
    width: anchor === 'lobby' ? 3.8 : 1.6,
    height: anchor === 'lobby' ? 2.3 : 1.15,
    anchor,
    backdropEntityId: ENTITY_IDS.UI_PANEL,
    buttons: [
      {
        id: 'close',
        label: t('mod.ui.back', undefined, locale),
        u0: 0.32,
        v0: 0.82,
        u1: 0.68,
        v1: 0.93,
        entityTypeId: ENTITY_IDS.UI_BUTTON,
        entityVariant: 1,
        onClick: onClose,
      },
    ],
    labels: [
      {
        text: t('scenes.aboutscene.title', undefined, locale),
        u: 0.5,
        v: 0.1,
        scale: 0.7,
        color: { red: 1.0, green: 0.9, blue: 0.4, alpha: 1 },
      },
      {
        text: 'Shattered Pixel Dungeon v4.0.3 (GPLv3)',
        u: 0.5,
        v: 0.28,
        scale: 0.5,
      },
      {
        text: 'Original: Evan Debenham / Watabou',
        u: 0.5,
        v: 0.42,
        scale: 0.46,
      },
      {
        text: 'Audio: Kristjan Thomas Haaristo + Freesound CC-BY/CC0',
        u: 0.5,
        v: 0.56,
        scale: 0.42,
      },
      {
        text: t('mod.credits.bedrock_port', undefined, locale),
        u: 0.5,
        v: 0.68,
        scale: 0.42,
      },
    ],
    cancelable: anchor === 'wall_safe',
    onDismiss: onClose,
    playOpenSfx: true,
  });
}
