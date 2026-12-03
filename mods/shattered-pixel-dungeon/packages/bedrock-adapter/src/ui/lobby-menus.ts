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
  titleCase,
  type HeroClassId,
  type LocaleCode,
} from '@spd/shared';

function wrapTwoLines(text: string, maxCharsPerLine: number): [string, string] {
  const clean = text.trim();
  if (clean.length <= maxCharsPerLine) return [clean, ''];
  const splitAt = clean.lastIndexOf(' ', maxCharsPerLine);
  const idx = splitAt > Math.floor(maxCharsPerLine * 0.45) ? splitAt : maxCharsPerLine;
  const line1 = clean.slice(0, idx).trim();
  const rest = clean.slice(idx).trim();
  if (rest.length <= maxCharsPerLine) return [line1, rest];
  const cut2 = rest.lastIndexOf(' ', maxCharsPerLine - 1);
  const line2 = cut2 > 8 ? `${rest.slice(0, cut2).trim()}...` : `${rest.slice(0, maxCharsPerLine - 1).trim()}...`;
  return [line1, line2];
}
import type { BedrockPlayerLike } from '../runtime/bedrock-types.ts';
import type {
  UiButtonRect,
  UiIconPlacement,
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
  // Full-bleed 16:9 `spd:ui_title_panel` (`10.0m × 5.625m` filling 100% of viewport edge-to-edge!),
  // 1:1 pixel-exact `SHATTERED PIXEL DUNGEON` logo + green runes in upper half (`v=0.12..0.38`),
  // wide main button (`variant=3`, `1.90m × 0.3875m` -> `Δu=0.190, Δv=0.069`), and 2-col dark-slate
  // SPD buttons (`variant=1`, `1.275m × 0.3375m` -> `Δu=0.1275, Δv=0.060`) centered below!
  const buttons: UiButtonRect[] = [
    {
      id: 'enter_dungeon',
      label: t('scenes.titlescene.enter', undefined, locale),
      u0: 0.405,
      v0: 0.465,
      u1: 0.595,
      v1: 0.534,
      entityTypeId: ENTITY_IDS.UI_BUTTON,
      entityVariant: 3,
      labelOffsetU: 0.017,
      labelColor: { red: 1.0, green: 0.92, blue: 0.45, alpha: 1 },
      onClick: callbacks.onEnterDungeon,
    },
    {
      id: 'journal',
      label: t('scenes.titlescene.journal', undefined, locale),
      u0: 0.3625,
      v0: 0.556,
      u1: 0.49,
      v1: 0.616,
      entityTypeId: ENTITY_IDS.UI_BUTTON,
      entityVariant: 1,
      labelOffsetU: 0.014,
      onClick: callbacks.onOpenJournal,
    },
    {
      id: 'rankings',
      label: t('scenes.titlescene.rankings', undefined, locale),
      u0: 0.51,
      v0: 0.556,
      u1: 0.6375,
      v1: 0.616,
      entityTypeId: ENTITY_IDS.UI_BUTTON,
      entityVariant: 1,
      labelOffsetU: 0.014,
      onClick: callbacks.onOpenRankings,
    },
    {
      id: 'badges',
      label: t('scenes.titlescene.changes', undefined, locale),
      u0: 0.3625,
      v0: 0.636,
      u1: 0.49,
      v1: 0.696,
      entityTypeId: ENTITY_IDS.UI_BUTTON,
      entityVariant: 1,
      labelOffsetU: 0.014,
      onClick: callbacks.onOpenBadges,
    },
    {
      id: 'about',
      label: t('scenes.titlescene.about', undefined, locale),
      u0: 0.51,
      v0: 0.636,
      u1: 0.6375,
      v1: 0.696,
      entityTypeId: ENTITY_IDS.UI_BUTTON,
      entityVariant: 1,
      labelOffsetU: 0.014,
      onClick: callbacks.onOpenAbout,
    },
    {
      id: 'language',
      label: LOCALE_NATIVE_NAMES[locale],
      u0: 0.3625,
      v0: 0.716,
      u1: 0.49,
      v1: 0.776,
      entityTypeId: ENTITY_IDS.UI_BUTTON,
      entityVariant: 1,
      labelOffsetU: 0.014,
      onClick: callbacks.onOpenLanguage,
    },
    {
      id: 'settings',
      label: t('scenes.titlescene.settings', undefined, locale),
      u0: 0.51,
      v0: 0.716,
      u1: 0.6375,
      v1: 0.776,
      entityTypeId: ENTITY_IDS.UI_BUTTON,
      entityVariant: 1,
      labelOffsetU: 0.014,
      onClick: callbacks.onOpenSettings,
    },
  ];

  // Authentic upstream SPD `interfaces/icons.png` sprites (`16×8` grid) inside every Title button
  const icons: UiIconPlacement[] = [
    { u: 0.427, v: 0.5, atlasVariant: 0, iconU: 0, iconV: 0 }, // Icons.ENTER (stairs)
    { u: 0.384, v: 0.586, atlasVariant: 0, iconU: 8, iconV: 0 }, // Icons.JOURNAL
    { u: 0.5315, v: 0.586, atlasVariant: 0, iconU: 2, iconV: 0 }, // Icons.RANKINGS
    { u: 0.384, v: 0.666, atlasVariant: 0, iconU: 5, iconV: 0 }, // Icons.CHANGES
    { u: 0.5315, v: 0.666, atlasVariant: 0, iconU: 3, iconV: 0 }, // Icons.SHPX
    { u: 0.384, v: 0.746, atlasVariant: 0, iconU: 5, iconV: 1 }, // Icons.LANGS
    { u: 0.5315, v: 0.746, atlasVariant: 0, iconU: 6, iconV: 0 }, // Icons.PREFS
  ];

  // Authentic bottom-right corner version tag (just like original SPD TitleScene.java!)
  const labels: UiTextLabel[] = [
    {
      text: 'v4.0.3 • Bedrock 2.5D',
      u: 0.79,
      v: 0.84,
      scale: 0.44,
      color: { red: 0.74, green: 0.8, blue: 0.86, alpha: 1 },
    },
  ];

  return {
    id: 'title_screen',
    width: 10.0,
    height: 5.625,
    anchor: 'lobby',
    backdropEntityId: ENTITY_IDS.UI_TITLE_PANEL,
    backdropVariant: 0,
    buttons,
    icons,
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

  // 6-class 3×2 card grid (`spd:ui_hero_card`, `0.85m × 0.6375m` -> `Δu=0.243, Δv=0.255`)
  const colCenters = [0.21, 0.5, 0.79];
  const rowCenters = [0.265, 0.54];
  const halfU = 0.1215;
  const halfV = 0.1275;
  for (let i = 0; i < HERO_CLASS_IDS.length; i++) {
    const cls = HERO_CLASS_IDS[i]!;
    const col = i % 3;
    const row = Math.floor(i / 3);
    const uMid = colCenters[col]!;
    const vMid = rowCenters[row]!;
    const isSelected = cls === selectedClass;
    buttons.push({
      id: `hero_${cls}`,
      label: titleCase(t(`actors.hero.heroclass.${cls}`, undefined, locale), locale),
      u0: uMid - halfU,
      v0: vMid - halfV,
      u1: uMid + halfU,
      v1: vMid + halfV,
      entityTypeId: ENTITY_IDS.UI_HERO_CARD,
      entityVariant: i,
      labelColor: isSelected
        ? { red: 1.0, green: 0.92, blue: 0.3, alpha: 1 }
        : { red: 0.95, green: 0.95, blue: 0.95, alpha: 1 },
      onClick: () => callbacks.onSelectClass(cls),
    });
  }

  // Bottom action row: Back | Class Info | Start Game (full-size Lobby buttons: `1.275m × 0.3375m`)
  buttons.push(
    {
      id: 'back',
      label: t('mod.hero_select.back', undefined, locale),
      u0: 0.052,
      v0: 0.84,
      u1: 0.338,
      v1: 0.945,
      entityTypeId: ENTITY_IDS.UI_BUTTON,
      entityVariant: 1,
      onClick: callbacks.onBack,
    },
    {
      id: 'hero_info',
      label: t('mod.window.inspect', undefined, locale),
      u0: 0.357,
      v0: 0.84,
      u1: 0.643,
      v1: 0.945,
      entityTypeId: ENTITY_IDS.UI_BUTTON,
      entityVariant: 1,
      onClick: () => callbacks.onInspectClass(selectedClass),
    },
    {
      id: 'start_game',
      label: t('mod.hero_select.start', undefined, locale),
      u0: 0.662,
      v0: 0.84,
      u1: 0.948,
      v1: 0.945,
      entityTypeId: ENTITY_IDS.UI_BUTTON,
      entityVariant: 0,
      labelColor: { red: 0.45, green: 1.0, blue: 0.55, alpha: 1 },
      onClick: () => callbacks.onStartGame(selectedClass),
    },
  );

  const selectedName = t(`mod.hero_select.${selectedClass}.name`, undefined, locale);
  const selectedDesc = t(`mod.hero_select.${selectedClass}.desc`, undefined, locale);
  const [descLine1, descLine2] = wrapTwoLines(`${selectedName}: ${selectedDesc}`, 56);

  const labels: UiTextLabel[] = [
    {
      text: t('mod.hero_select.title', undefined, locale),
      u: 0.5,
      v: 0.08,
      scale: 0.95,
      color: { red: 1.0, green: 0.9, blue: 0.4, alpha: 1 },
    },
    {
      text: descLine1,
      u: 0.5,
      v: descLine2 ? 0.725 : 0.75,
      scale: 0.6,
      color: { red: 0.92, green: 0.95, blue: 1.0, alpha: 1 },
    },
  ];
  if (descLine2) {
    labels.push({
      text: descLine2,
      u: 0.5,
      v: 0.778,
      scale: 0.6,
      color: { red: 0.84, green: 0.88, blue: 0.96, alpha: 1 },
    });
  }

  return {
    id: 'hero_select',
    width: 4.5,
    height: 3.2,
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
  const isLobby = anchor === 'lobby';
  const buttons: UiButtonRect[] = AVAILABLE_LOCALES.map((loc, idx) => {
    const v0 = 0.22 + idx * 0.14;
    const active = loc === currentLocale;
    return {
      id: `lang_${loc}`,
      label: active ? `> ${LOCALE_NATIVE_NAMES[loc]} <` : LOCALE_NATIVE_NAMES[loc],
      u0: isLobby ? 0.357 : 0.18,
      v0,
      u1: isLobby ? 0.643 : 0.82,
      v1: v0 + 0.105,
      entityTypeId: ENTITY_IDS.UI_BUTTON,
      entityVariant: isLobby ? (active ? 0 : 1) : 2,
      labelColor: active
        ? { red: 1.0, green: 0.9, blue: 0.35, alpha: 1 }
        : { red: 0.95, green: 0.95, blue: 0.95, alpha: 1 },
      onClick: () => onSelectLocale(loc),
    };
  });

  buttons.push({
    id: 'close',
    label: t('mod.lang.back', undefined, currentLocale),
    u0: isLobby ? 0.357 : 0.25,
    v0: 0.82,
    u1: isLobby ? 0.643 : 0.75,
    v1: 0.925,
    entityTypeId: ENTITY_IDS.UI_BUTTON,
    entityVariant: isLobby ? 1 : 2,
    onClick: onClose,
  });

  ui.openPanel(player, {
    id: 'wnd_langs',
    width: isLobby ? 4.5 : 1.6,
    height: isLobby ? 3.2 : 1.1,
    anchor,
    backdropEntityId: isLobby ? ENTITY_IDS.UI_TITLE_PANEL : ENTITY_IDS.UI_PANEL,
    backdropVariant: isLobby ? 1 : 0,
    buttons,
    labels: [
      {
        text: t('mod.lang.title', undefined, currentLocale),
        u: 0.5,
        v: 0.1,
        scale: isLobby ? 0.95 : 0.7,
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
  const isLobby = anchor === 'lobby';
  ui.openPanel(player, {
    id: 'wnd_about',
    width: isLobby ? 4.5 : 1.6,
    height: isLobby ? 3.2 : 1.1,
    anchor,
    backdropEntityId: isLobby ? ENTITY_IDS.UI_TITLE_PANEL : ENTITY_IDS.UI_PANEL,
    backdropVariant: isLobby ? 1 : 0,
    buttons: [
      {
        id: 'close',
        label: t('mod.about.back', undefined, locale),
        u0: isLobby ? 0.357 : 0.25,
        v0: 0.82,
        u1: isLobby ? 0.643 : 0.75,
        v1: 0.925,
        entityTypeId: ENTITY_IDS.UI_BUTTON,
        entityVariant: isLobby ? 1 : 2,
        onClick: onClose,
      },
    ],
    labels: [
      {
        text: t('mod.about.title', undefined, locale),
        u: 0.5,
        v: 0.1,
        scale: isLobby ? 0.95 : 0.7,
        color: { red: 1.0, green: 0.9, blue: 0.4, alpha: 1 },
      },
      {
        text: t('mod.about.license', undefined, locale),
        u: 0.5,
        v: 0.28,
        scale: isLobby ? 0.72 : 0.5,
      },
      {
        text: t('mod.about.spd_credit', undefined, locale),
        u: 0.5,
        v: 0.42,
        scale: isLobby ? 0.66 : 0.46,
      },
      {
        text: t('mod.about.freesound_credit', undefined, locale),
        u: 0.5,
        v: 0.56,
        scale: isLobby ? 0.6 : 0.42,
      },
      {
        text: t('mod.about.derivative_notice', undefined, locale),
        u: 0.5,
        v: 0.68,
        scale: isLobby ? 0.6 : 0.42,
      },
    ],
    cancelable: anchor === 'wall_safe',
    onDismiss: onClose,
    playOpenSfx: true,
  });
}
