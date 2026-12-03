/**
 * F21 — In-Dungeon Fixed World-Space 2D Modal Windows (`WndOptions`, `WndInfoMob`,
 * `WndInfoCell`, `WndBag`, `WndUseItem`, `WndHero`, `WndSadGhost`, `WndQuickBar`,
 * `WndGame`, `WndDeath`, `WndLangs`, `WndAbout`, `WndHeroInfo`).
 *
 * Every window:
 *  - Anchors cleanly in 3D world-space (`anchor: 'wall_safe'`, never drawn over face screen)
 *  - Plays mandatory `spd.ui.open` SFX on open via `WorldSpaceUIController`
 *  - Enforces `guardTicks` (e.g., `0.2s` = `4` ticks on Chasm jump `WndOptions`)
 *  - Uses dual-atlas `spd:ui_icon` (`atlasVariant = 1` → `items.png` `16×32`) for `WndBag`!
 */

import {
  ENTITY_IDS,
  SPATIAL_CONSTANTS,
  t,
  titleCase,
  type BagId,
  type ItemSnapshot,
  type LocaleCode,
  type PlayerCommand,
  type WindowDescriptor,
} from '@spd/shared';

const BAG_NAME_KEYS: Readonly<Record<BagId, string>> = {
  backpack: 'items.bags.bag.name',
  velvet_pouch: 'items.bags.velvetpouch.name',
  scroll_holder: 'items.bags.scrollholder.name',
  potion_bandolier: 'items.bags.potionbandolier.name',
  magical_holster: 'items.bags.magicalholster.name',
};

function getBagLabel(bagId: BagId, locale: LocaleCode): string {
  const key = BAG_NAME_KEYS[bagId] ?? 'items.bags.bag.name';
  return titleCase(t(key, undefined, locale), locale);
}

function getStrengthAbbr(locale: LocaleCode): string {
  return locale === 'es' ? 'FUE' : locale === 'en' ? 'STR' : 'FOR';
}

function wrapTwoLines(text: string, maxChars: number): [string, string] {
  const clean = text.trim();
  if (clean.length <= maxChars) return [clean, ''];
  const idx = clean.lastIndexOf(' ', maxChars);
  const split = idx > Math.floor(maxChars * 0.45) ? idx : maxChars;
  const line1 = clean.slice(0, split).trim();
  const rest = clean.slice(split).trim();
  if (rest.length <= maxChars) return [line1, rest];
  const cut = rest.lastIndexOf(' ', maxChars - 1);
  const line2 = cut > 8 ? `${rest.slice(0, cut).trim()}...` : `${rest.slice(0, maxChars - 1).trim()}...`;
  return [line1, line2];
}
import type { BedrockPlayerLike } from '../runtime/bedrock-types.ts';
import { resolveItemSpriteUv } from '../entities/entity-sync-manager.ts';
import { openAboutCreditsScreen, openLanguageSelector } from './lobby-menus.ts';
import type {
  UiButtonRect,
  UiIconPlacement,
  UiTextLabel,
  WorldSpaceUIController,
} from './world-space-ui-controller.ts';

export interface DungeonWindowCallbacks {
  onCommand(cmd: PlayerCommand): void;
  onSelectLocale(locale: LocaleCode): void;
  onOpenWindow(descriptor: WindowDescriptor): void;
  onSelectBagTab?(bagId: BagId): void;
  onOpenQuickBar?(): void;
  onOpenBag?(): void;
  onOpenHero?(): void;
  onOpenGameMenu?(): void;
  onReturnToTitle?(): void;
  onStartNewRun?(): void;
}

export function openWindowDescriptor(
  ui: WorldSpaceUIController,
  player: BedrockPlayerLike,
  descriptor: WindowDescriptor,
  locale: LocaleCode,
  cb: DungeonWindowCallbacks,
): void {
  switch (descriptor.kind) {
    case 'options': {
      const guardTicks =
        descriptor.guardSeconds !== undefined
          ? Math.ceil(descriptor.guardSeconds * SPATIAL_CONSTANTS.TICK_RATE_HZ)
          : 0;
      const buttons: UiButtonRect[] = descriptor.options.map((opt, idx) => {
        const v0 = 0.46 + idx * 0.22;
        return {
          id: opt.id,
          label: t(opt.labelKey, opt.params, locale),
          u0: 0.14,
          v0,
          u1: 0.86,
          v1: Math.min(0.94, v0 + 0.17),
          enabled: opt.enabled !== false,
          entityTypeId: ENTITY_IDS.UI_BUTTON,
          entityVariant: idx === 0 ? 0 : 1,
          onClick: () => {
            ui.closePanel(player, false);
            if (descriptor.id === 'chasm_confirm') {
              cb.onCommand({
                type: 'confirm_chasm_jump',
                confirmed: opt.id === 'confirm' || opt.id === 'yes' || idx === 0,
              });
            }
          },
        };
      });

      ui.openPanel(player, {
        id: `wnd_options_${descriptor.id}`,
        width: 1.6,
        height: 1.1,
        anchor: 'wall_safe',
        backdropEntityId: ENTITY_IDS.UI_PANEL,
        buttons,
        labels: [
          {
            text: t(descriptor.titleKey, undefined, locale),
            u: 0.5,
            v: 0.14,
            scale: 0.65,
            color: { red: 1.0, green: 0.86, blue: 0.35, alpha: 1 },
          },
          {
            text: t(descriptor.messageKey, descriptor.messageParams, locale),
            u: 0.5,
            v: 0.32,
            scale: 0.45,
          },
        ],
        guardTicks,
        cancelable: descriptor.cancelable !== false,
        playOpenSfx: true,
      });
      return;
    }

    case 'info_mob': {
      const mob = descriptor.mob;
      const buttons: UiButtonRect[] = [];
      if (mob.hostile) {
        buttons.push({
          id: 'attack',
          label: t('mod.window.attack', undefined, locale),
          u0: 0.1,
          v0: 0.76,
          u1: 0.48,
          v1: 0.92,
          entityTypeId: ENTITY_IDS.UI_BUTTON,
          entityVariant: 0,
          labelColor: { red: 1.0, green: 0.45, blue: 0.45, alpha: 1 },
          onClick: () => {
            ui.closePanel(player, false);
            cb.onCommand({ type: 'attack_mob', mobId: mob.id });
          },
        });
      }
      buttons.push({
        id: 'close',
        label: t('mod.window.close', undefined, locale),
        u0: mob.hostile ? 0.52 : 0.25,
        v0: 0.76,
        u1: mob.hostile ? 0.9 : 0.75,
        v1: 0.92,
        entityTypeId: ENTITY_IDS.UI_BUTTON,
        entityVariant: 1,
        onClick: () => ui.closePanel(player, true),
      });

      const buffsSummary =
        mob.buffs.length > 0
          ? mob.buffs.map((b) => t(b.nameKey, undefined, locale)).join(', ')
          : '-';

      ui.openPanel(player, {
        id: `wnd_info_mob_${mob.id}`,
        width: 1.6,
        height: 1.1,
        anchor: 'wall_safe',
        backdropEntityId: ENTITY_IDS.UI_PANEL,
        buttons,
        labels: [
          {
            text: t(mob.nameKey, undefined, locale),
            u: 0.5,
            v: 0.14,
            scale: 0.65,
            color: { red: 1.0, green: 0.85, blue: 0.35, alpha: 1 },
          },
          {
            text: `HP: ${mob.hp}/${mob.maxHp}  (${mob.aiState})`,
            u: 0.5,
            v: 0.32,
            scale: 0.5,
          },
          {
            text: mob.descKey ? t(mob.descKey, undefined, locale).slice(0, 72) : buffsSummary,
            u: 0.5,
            v: 0.54,
            scale: 0.42,
          },
        ],
        cancelable: true,
        playOpenSfx: true,
      });
      return;
    }

    case 'info_cell': {
      ui.openPanel(player, {
        id: `wnd_info_cell_${descriptor.pos.x}_${descriptor.pos.y}`,
        width: 1.6,
        height: 1.1,
        anchor: 'wall_safe',
        backdropEntityId: ENTITY_IDS.UI_PANEL,
        buttons: [
          {
            id: 'interact',
            label: t('mod.window.inspect', undefined, locale),
            u0: 0.1,
            v0: 0.76,
            u1: 0.48,
            v1: 0.92,
            entityTypeId: ENTITY_IDS.UI_BUTTON,
            entityVariant: 0,
            onClick: () => {
              ui.closePanel(player, false);
              cb.onCommand({ type: 'interact_tile', pos: descriptor.pos });
            },
          },
          {
            id: 'close',
            label: t('mod.window.close', undefined, locale),
            u0: 0.52,
            v0: 0.76,
            u1: 0.9,
            v1: 0.92,
            entityTypeId: ENTITY_IDS.UI_BUTTON,
            entityVariant: 1,
            onClick: () => ui.closePanel(player, true),
          },
        ],
        labels: [
          {
            text: t(descriptor.titleKey, undefined, locale),
            u: 0.5,
            v: 0.14,
            scale: 0.65,
            color: { red: 1.0, green: 0.88, blue: 0.4, alpha: 1 },
          },
          {
            text: t(descriptor.descKey, undefined, locale).slice(0, 80),
            u: 0.5,
            v: 0.42,
            scale: 0.44,
          },
        ],
        cancelable: true,
        playOpenSfx: true,
      });
      return;
    }

    case 'bag': {
      // 5-column × 4-row inventory grid (`20` slots) using dual-atlas `spd:ui_icon` (`variant=1` `items.png`!)
      const visibleItems = descriptor.items.filter((i) => i.bagId === descriptor.activeBag).slice(0, 20);
      const buttons: UiButtonRect[] = [];
      const icons: UiIconPlacement[] = [];

      const cols = 5;
      for (let i = 0; i < visibleItems.length; i++) {
        const item = visibleItems[i]!;
        const col = i % cols;
        const row = Math.floor(i / cols);
        const u0 = 0.11 + col * 0.158;
        const v0 = 0.22 + row * 0.14;
        const uv = resolveItemSpriteUv(item.spriteId);
        icons.push({
          u: u0 + 0.072,
          v: v0 + 0.064,
          atlasVariant: 1, // `items.png` (`16×32`)!
          iconU: uv.u,
          iconV: uv.v,
        });
        buttons.push({
          id: `item_${item.id}`,
          label: item.quantity > 1 ? `x${item.quantity}` : item.level > 0 ? `+${item.level}` : '',
          u0,
          v0,
          u1: u0 + 0.144,
          v1: v0 + 0.128,
          onClick: () => cb.onOpenWindow({ kind: 'use_item', item }),
        });
      }

      // Sub-bag tabs along bottom (`backpack`, `velvet_pouch`, etc.) + Close — strictly inside `[0.07..0.93]`!
      const bags = descriptor.availableBags;
      if (bags.length <= 2) {
        const slots = bags.length + 1; // 2 or 3 equal-width buttons
        const gap = 0.025;
        const totalW = 0.86;
        const slotW = (totalW - gap * (slots - 1)) / slots;
        for (let i = 0; i < bags.length; i++) {
          const bagId = bags[i]!;
          const active = bagId === descriptor.activeBag;
          const u0 = 0.07 + i * (slotW + gap);
          buttons.push({
            id: `bag_tab_${bagId}`,
            label: getBagLabel(bagId, locale),
            u0,
            v0: 0.79,
            u1: u0 + slotW,
            v1: 0.915,
            entityTypeId: ENTITY_IDS.UI_BUTTON,
            entityVariant: active ? 0 : 1,
            labelColor: active
              ? { red: 1.0, green: 0.92, blue: 0.4, alpha: 1 }
              : { red: 0.94, green: 0.94, blue: 0.94, alpha: 1 },
            onClick: () => cb.onSelectBagTab?.(bagId),
          });
        }
        const closeU0 = 0.07 + bags.length * (slotW + gap);
        buttons.push({
          id: 'close',
          label: t('mod.window.close', undefined, locale),
          u0: closeU0,
          v0: 0.79,
          u1: closeU0 + slotW,
          v1: 0.915,
          entityTypeId: ENTITY_IDS.UI_BUTTON,
          entityVariant: 1,
          onClick: () => ui.closePanel(player, true),
        });
      } else {
        const tabWidth = 0.66 / bags.length;
        for (let i = 0; i < bags.length; i++) {
          const bagId = bags[i]!;
          const active = bagId === descriptor.activeBag;
          buttons.push({
            id: `bag_tab_${bagId}`,
            label: getBagLabel(bagId, locale).split(' ')[0] ?? getBagLabel(bagId, locale),
            u0: 0.07 + i * tabWidth,
            v0: 0.79,
            u1: 0.07 + (i + 1) * tabWidth - 0.018,
            v1: 0.915,
            entityTypeId: ENTITY_IDS.UI_BUTTON,
            entityVariant: active ? 0 : 1,
            labelColor: active
              ? { red: 1.0, green: 0.92, blue: 0.4, alpha: 1 }
              : { red: 0.94, green: 0.94, blue: 0.94, alpha: 1 },
            onClick: () => cb.onSelectBagTab?.(bagId),
          });
        }
        buttons.push({
          id: 'close',
          label: 'X',
          u0: 0.75,
          v0: 0.79,
          u1: 0.93,
          v1: 0.915,
          entityTypeId: ENTITY_IDS.UI_BUTTON,
          entityVariant: 1,
          onClick: () => ui.closePanel(player, true),
        });
      }

      ui.openPanel(player, {
        id: `wnd_bag_${descriptor.activeBag}`,
        width: 1.65,
        height: 1.2,
        anchor: 'wall_safe',
        backdropEntityId: ENTITY_IDS.UI_PANEL,
        buttons,
        icons,
        labels: [
          {
            text: `${getBagLabel(descriptor.activeBag, locale)}  •  ${descriptor.gold}g`,
            u: 0.5,
            v: 0.13,
            scale: 0.54,
            color: { red: 1.0, green: 0.88, blue: 0.35, alpha: 1 },
          },
        ],
        cancelable: true,
        playOpenSfx: true,
      });
      return;
    }

    case 'use_item': {
      const item: ItemSnapshot = descriptor.item;
      const buttons: UiButtonRect[] = item.actions.slice(0, 4).map((action, idx) => {
        const col = idx % 2;
        const row = Math.floor(idx / 2);
        const u0 = 0.08 + col * 0.44;
        const v0 = 0.48 + row * 0.17;
        return {
          id: `act_${action}`,
          label: action.toUpperCase(),
          u0,
          v0,
          u1: u0 + 0.4,
          v1: v0 + 0.14,
          entityTypeId: ENTITY_IDS.UI_BUTTON,
          entityVariant: idx === 0 ? 0 : 1,
          onClick: () => {
            ui.closePanel(player, false);
            cb.onCommand({ type: 'use_item', itemId: item.id, action });
          },
        };
      });

      buttons.push({
        id: 'close',
        label: t('mod.lang.back', undefined, locale),
        u0: 0.3,
        v0: 0.83,
        u1: 0.7,
        v1: 0.95,
        entityTypeId: ENTITY_IDS.UI_BUTTON,
        entityVariant: 1,
        onClick: () => {
          if (cb.onOpenBag) cb.onOpenBag();
          else ui.closePanel(player, true);
        },
      });

      const uv = resolveItemSpriteUv(item.spriteId);
      ui.openPanel(player, {
        id: `wnd_use_item_${item.id}`,
        width: 1.6,
        height: 1.15,
        anchor: 'wall_safe',
        backdropEntityId: ENTITY_IDS.UI_PANEL,
        buttons,
        icons: [{ u: 0.16, v: 0.18, atlasVariant: 1, iconU: uv.u, iconV: uv.v }],
        labels: [
          {
            text: `${t(item.nameKey, undefined, locale)}${item.level > 0 ? ` +${item.level}` : ''}`,
            u: 0.56,
            v: 0.15,
            scale: 0.58,
            color: item.cursed && item.cursedKnown
              ? { red: 1.0, green: 0.35, blue: 0.35, alpha: 1 }
              : { red: 1.0, green: 0.92, blue: 0.45, alpha: 1 },
          },
          {
            text: item.descKey ? t(item.descKey, undefined, locale).slice(0, 72) : `x${item.quantity}`,
            u: 0.5,
            v: 0.34,
            scale: 0.42,
          },
        ],
        cancelable: true,
        playOpenSfx: true,
      });
      return;
    }

    case 'hero': {
      const h = descriptor.hero;
      const heroTitle = titleCase(t(`actors.hero.heroclass.${h.heroClass}`, undefined, locale), locale);
      const lvlTag = t('mod.hud.level', undefined, locale);
      const hpTag = t('mod.hud.hp', undefined, locale);
      const expTag = t('mod.hud.exp', undefined, locale);
      const depthTag = t('mod.hud.depth', undefined, locale);
      const buffsTag = t('windows.wndhero.buffs', undefined, locale);
      const labels: UiTextLabel[] = [
        {
          text: `${heroTitle}  •  ${lvlTag} ${h.level}`,
          u: 0.5,
          v: 0.145,
          scale: 0.58,
          color: { red: 1.0, green: 0.9, blue: 0.4, alpha: 1 },
        },
        {
          text: `${hpTag} ${h.hp}/${h.maxHp}${h.shield > 0 ? ` (+${h.shield})` : ''}  •  ${getStrengthAbbr(locale)} ${h.strength}`,
          u: 0.5,
          v: 0.315,
          scale: 0.48,
        },
        {
          text: `${expTag} ${h.exp}/${h.maxExp}  •  ${depthTag} ${descriptor.depth}  •  ${h.gold}g`,
          u: 0.5,
          v: 0.465,
          scale: 0.45,
        },
        {
          text: `${buffsTag}: ${h.buffs.map((b) => titleCase(t(b.nameKey, undefined, locale), locale)).join(', ') || '-'}`,
          u: 0.5,
          v: 0.615,
          scale: 0.42,
          color: { red: 0.82, green: 0.92, blue: 1.0, alpha: 1 },
        },
      ];

      ui.openPanel(player, {
        id: 'wnd_hero',
        width: 1.6,
        height: 1.15,
        anchor: 'wall_safe',
        backdropEntityId: ENTITY_IDS.UI_PANEL,
        buttons: [
          {
            id: 'close',
            label: t('mod.window.close', undefined, locale),
            u0: 0.28,
            v0: 0.77,
            u1: 0.72,
            v1: 0.91,
            entityTypeId: ENTITY_IDS.UI_BUTTON,
            entityVariant: 1,
            onClick: () => ui.closePanel(player, true),
          },
        ],
        labels,
        cancelable: true,
        playOpenSfx: true,
      });
      return;
    }

    case 'sad_ghost': {
      const buttons: UiButtonRect[] = descriptor.rewards.map((reward, idx) => ({
        id: `reward_${idx}`,
        label: t(reward.nameKey, undefined, locale),
        u0: 0.12,
        v0: 0.46 + idx * 0.2,
        u1: 0.88,
        v1: 0.62 + idx * 0.2,
        entityTypeId: ENTITY_IDS.UI_BUTTON,
        entityVariant: idx === 0 ? 0 : 1,
        onClick: () => {
          ui.closePanel(player, false);
          cb.onCommand({ type: 'quest_choice', npcId: descriptor.npcId, choiceIndex: idx });
        },
      }));
      if (buttons.length === 0) {
        buttons.push({
          id: 'close',
          label: t('mod.window.close', undefined, locale),
          u0: 0.28,
          v0: 0.78,
          u1: 0.72,
          v1: 0.92,
          entityTypeId: ENTITY_IDS.UI_BUTTON,
          entityVariant: 1,
          onClick: () => ui.closePanel(player, true),
        });
      }

      ui.openPanel(player, {
        id: `wnd_sad_ghost_${descriptor.npcId}`,
        width: 1.65,
        height: 1.15,
        anchor: 'wall_safe',
        backdropEntityId: ENTITY_IDS.UI_PANEL,
        buttons,
        labels: [
          {
            text: t(descriptor.titleKey, undefined, locale),
            u: 0.5,
            v: 0.14,
            scale: 0.62,
            color: { red: 0.7, green: 0.92, blue: 1.0, alpha: 1 },
          },
          {
            text: t(descriptor.messageKey, undefined, locale).slice(0, 76),
            u: 0.5,
            v: 0.3,
            scale: 0.42,
          },
        ],
        cancelable: true,
        playOpenSfx: true,
      });
      return;
    }

    case 'quick_bar': {
      // Touch & mouse 2D toolbar access: 6 quickslots (with real SPD item icons!) + Wait / Search / Bag / Hero / Close
      const icons: UiIconPlacement[] = [];
      const buttons: UiButtonRect[] = descriptor.quickslots.slice(0, 6).map((qs, idx) => {
        const col = idx % 3;
        const row = Math.floor(idx / 3);
        const u0 = 0.08 + col * 0.287;
        const v0 = 0.21 + row * 0.175;
        const hasSprite = qs.itemId !== null && qs.spriteId !== null;
        if (hasSprite && qs.spriteId) {
          const uv = resolveItemSpriteUv(qs.spriteId);
          icons.push({
            u: u0 + 0.052,
            v: v0 + 0.071,
            atlasVariant: 2,
            iconU: uv.u,
            iconV: uv.v,
          });
        }
        let slotLabel: string;
        if (!qs.itemId) {
          slotLabel = `#${qs.slotIndex + 1} -`;
        } else if (qs.charges !== undefined && qs.maxCharges !== undefined) {
          slotLabel = `#${qs.slotIndex + 1} ${qs.charges}/${qs.maxCharges}`;
        } else if (qs.count !== undefined && qs.count > 0) {
          slotLabel = `#${qs.slotIndex + 1} x${qs.count}`;
        } else if (qs.kind === 'depleted') {
          slotLabel = `#${qs.slotIndex + 1} (0)`;
        } else {
          slotLabel = `#${qs.slotIndex + 1}`;
        }
        return {
          id: `qs_${qs.slotIndex}`,
          label: slotLabel,
          u0,
          v0,
          u1: u0 + 0.265,
          v1: v0 + 0.142,
          enabled: qs.itemId !== null,
          entityTypeId: ENTITY_IDS.UI_BUTTON,
          entityVariant: qs.selected ? 0 : 1,
          labelOffsetU: hasSprite ? 0.052 : 0,
          onClick: () => {
            ui.closePanel(player, false);
            cb.onCommand({ type: 'use_quickslot', slotIndex: qs.slotIndex });
          },
        };
      });

      buttons.push(
        {
          id: 'wait',
          label: t('mod.hud.wait', undefined, locale),
          u0: 0.07,
          v0: 0.59,
          u1: 0.275,
          v1: 0.72,
          entityTypeId: ENTITY_IDS.UI_BUTTON,
          entityVariant: 1,
          onClick: () => {
            ui.closePanel(player, false);
            cb.onCommand({ type: 'wait' });
          },
        },
        {
          id: 'search',
          label: t('mod.hud.search', undefined, locale),
          u0: 0.295,
          v0: 0.59,
          u1: 0.5,
          v1: 0.72,
          entityTypeId: ENTITY_IDS.UI_BUTTON,
          entityVariant: 1,
          onClick: () => {
            ui.closePanel(player, false);
            cb.onCommand({ type: 'search' });
          },
        },
        {
          id: 'bag',
          label: t('mod.window.bag', undefined, locale),
          u0: 0.52,
          v0: 0.59,
          u1: 0.725,
          v1: 0.72,
          entityTypeId: ENTITY_IDS.UI_BUTTON,
          entityVariant: 0,
          onClick: () => cb.onOpenBag?.(),
        },
        {
          id: 'hero',
          label: t('windows.wndhero.stats', undefined, locale),
          u0: 0.745,
          v0: 0.59,
          u1: 0.95,
          v1: 0.72,
          entityTypeId: ENTITY_IDS.UI_BUTTON,
          entityVariant: 1,
          onClick: () => cb.onOpenHero?.(),
        },
        {
          id: 'close',
          label: t('mod.window.close', undefined, locale),
          u0: 0.3,
          v0: 0.78,
          u1: 0.7,
          v1: 0.91,
          entityTypeId: ENTITY_IDS.UI_BUTTON,
          entityVariant: 1,
          onClick: () => ui.closePanel(player, true),
        },
      );

      ui.openPanel(player, {
        id: 'wnd_quick_bar',
        width: 1.65,
        height: 1.2,
        anchor: 'wall_safe',
        backdropEntityId: ENTITY_IDS.UI_PANEL,
        buttons,
        icons,
        labels: [
          {
            text: t('mod.window.quick_bar', undefined, locale),
            u: 0.5,
            v: 0.125,
            scale: 0.54,
            color: { red: 1.0, green: 0.9, blue: 0.4, alpha: 1 },
          },
        ],
        cancelable: true,
        playOpenSfx: true,
      });
      return;
    }

    case 'game_menu': {
      ui.openPanel(player, {
        id: 'wnd_game_menu',
        width: 1.6,
        height: 1.15,
        anchor: 'wall_safe',
        backdropEntityId: ENTITY_IDS.UI_PANEL,
        buttons: [
          {
            id: 'resume',
            label: t('mod.window.resume', undefined, locale),
            u0: 0.14,
            v0: 0.23,
            u1: 0.86,
            v1: 0.365,
            entityTypeId: ENTITY_IDS.UI_BUTTON,
            entityVariant: 0,
            onClick: () => ui.closePanel(player, true),
          },
          {
            id: 'language',
            label: t('mod.title.language', undefined, locale),
            u0: 0.14,
            v0: 0.4,
            u1: 0.86,
            v1: 0.535,
            entityTypeId: ENTITY_IDS.UI_BUTTON,
            entityVariant: 1,
            onClick: () =>
              openLanguageSelector(
                ui,
                player,
                locale,
                (nextLoc) => {
                  cb.onSelectLocale(nextLoc);
                  openWindowDescriptor(ui, player, { ...descriptor, locale: nextLoc }, nextLoc, cb);
                },
                () => openWindowDescriptor(ui, player, descriptor, locale, cb),
                'wall_safe',
              ),
          },
          {
            id: 'quickbar',
            label: t('mod.window.quick_bar', undefined, locale),
            u0: 0.14,
            v0: 0.57,
            u1: 0.86,
            v1: 0.705,
            entityTypeId: ENTITY_IDS.UI_BUTTON,
            entityVariant: 1,
            onClick: () => cb.onOpenQuickBar?.(),
          },
          {
            id: 'main_menu',
            label: t('mod.window.main_menu', undefined, locale),
            u0: 0.14,
            v0: 0.74,
            u1: 0.86,
            v1: 0.875,
            entityTypeId: ENTITY_IDS.UI_BUTTON,
            entityVariant: 1,
            onClick: () => {
              ui.closePanel(player, false);
              cb.onReturnToTitle?.();
            },
          },
        ],
        labels: [
          {
            text: `${t('mod.window.game_menu', undefined, locale)} • ${t('mod.hud.depth', undefined, locale)} ${descriptor.depth}`,
            u: 0.5,
            v: 0.13,
            scale: 0.54,
            color: { red: 1.0, green: 0.9, blue: 0.4, alpha: 1 },
          },
        ],
        cancelable: true,
        playOpenSfx: true,
      });
      return;
    }

    case 'death': {
      ui.openPanel(player, {
        id: 'wnd_death',
        width: 1.65,
        height: 1.15,
        anchor: 'wall_safe',
        backdropEntityId: ENTITY_IDS.UI_PANEL,
        buttons: [
          {
            id: 'new_run',
            label: t('mod.window.new_run', undefined, locale),
            u0: 0.1,
            v0: 0.74,
            u1: 0.48,
            v1: 0.9,
            entityTypeId: ENTITY_IDS.UI_BUTTON,
            entityVariant: 0,
            onClick: () => {
              ui.closePanel(player, false);
              cb.onStartNewRun?.();
            },
          },
          {
            id: 'main_menu',
            label: t('mod.window.main_menu', undefined, locale),
            u0: 0.52,
            v0: 0.74,
            u1: 0.9,
            v1: 0.9,
            entityTypeId: ENTITY_IDS.UI_BUTTON,
            entityVariant: 1,
            onClick: () => {
              ui.closePanel(player, false);
              cb.onReturnToTitle?.();
            },
          },
        ],
        labels: [
          {
            text: t('mod.window.death', undefined, locale),
            u: 0.5,
            v: 0.14,
            scale: 0.62,
            color: { red: 1.0, green: 0.25, blue: 0.25, alpha: 1 },
          },
          {
            text: t(descriptor.causeKey, undefined, locale),
            u: 0.5,
            v: 0.36,
            scale: 0.44,
          },
          {
            text: `${t('mod.hud.depth', undefined, locale)} ${descriptor.depth} • ${t('mod.hud.level', undefined, locale)} ${descriptor.level} • ${descriptor.gold}g`,
            u: 0.5,
            v: 0.54,
            scale: 0.46,
          },
        ],
        cancelable: false,
        playOpenSfx: true,
      });
      return;
    }

    case 'langs': {
      openLanguageSelector(
        ui,
        player,
        descriptor.currentLocale,
        (next) => {
          cb.onSelectLocale(next);
          ui.closePanel(player, true);
        },
        () => ui.closePanel(player, true),
        'wall_safe',
      );
      return;
    }

    case 'about': {
      openAboutCreditsScreen(
        ui,
        player,
        locale,
        () => ui.closePanel(player, true),
        'wall_safe',
      );
      return;
    }

    case 'hero_info': {
      const cls = descriptor.heroClass;
      const [desc1, desc2] = wrapTwoLines(t(`mod.hero_select.${cls}.desc`, undefined, locale), 54);
      const gearText = `${t('mod.hero_select.starter_gear', undefined, locale)}: ${t(`mod.hero_select.${cls}.gear`, undefined, locale)}`;
      const labels: UiTextLabel[] = [
        {
          text: t(`mod.hero_select.${cls}.name`, undefined, locale),
          u: 0.5,
          v: 0.14,
          scale: 0.82,
          color: { red: 1.0, green: 0.9, blue: 0.4, alpha: 1 },
        },
        {
          text: desc1,
          u: 0.5,
          v: 0.36,
          scale: 0.58,
        },
      ];
      if (desc2) {
        labels.push({
          text: desc2,
          u: 0.5,
          v: 0.46,
          scale: 0.58,
        });
      }
      labels.push({
        text: gearText,
        u: 0.5,
        v: 0.62,
        scale: 0.54,
        color: { red: 0.78, green: 0.92, blue: 1.0, alpha: 1 },
      });
      ui.openPanel(player, {
        id: `wnd_hero_info_${cls}`,
        width: 4.5,
        height: 3.2,
        anchor: 'lobby',
        backdropEntityId: ENTITY_IDS.UI_TITLE_PANEL,
        backdropVariant: 1,
        buttons: [
          {
            id: 'close',
            label: t('mod.hero_select.back', undefined, locale),
            u0: 0.357,
            v0: 0.82,
            u1: 0.643,
            v1: 0.925,
            entityTypeId: ENTITY_IDS.UI_BUTTON,
            entityVariant: 1,
            onClick: () => ui.closePanel(player, true),
          },
        ],
        labels,
        cancelable: true,
        playOpenSfx: true,
      });
      return;
    }
  }
}
