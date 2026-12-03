/**
 * F22 — `HudController`: Custom SPD Screen HUD Bridge (Zero Vanilla Hearts/Hotbar + User Skin).
 *
 * Responsibilities:
 *  - Hides ALL vanilla HUD clutter (`Health`, `Hunger`, `Armor`, `Hotbar`, `ProgressBar`,
 *    `AirBubbles`, `ItemText`, `PaperDoll`, `StatusEffects`, `ToolTips`) via
 *    `player.onScreenDisplay.hideAllExcept([Crosshair])` (preserving `TouchControls` on Touch).
 *  - Suppresses the 1.21.90+ Locator Bar (`player.locatorBar?.removeAllWaypoints()` +
 *    `gamerule playerwaypoints off`).
 *  - Pushes the **strictly 49-byte 7-bit printable ASCII** HUD header (`encodeHudTitle`) onto
 *    `#hud_title_text_string` (`fadeInDuration: 0, stayDuration: 999999, fadeOutDuration: 0`)
 *    and localized Spanish/English/Portuguese/French logs & boss status onto
 *    `#hud_subtitle_text_string` (`encodeHudSubtitle`) + compact actionbar readout.
 *  - Deduplicates identical packets per player to avoid redundant updates.
 */

import {
  encodeBossBarToken,
  encodeHudSubtitle,
  encodeHudTitle,
  quantizeBarSteps,
  type HudSnapshot,
  type HudSubtitleInput,
} from '@spd/shared';
import {
  HUD_ELEMENT,
  type BedrockDimensionLike,
  type BedrockPlayerLike,
  type HudElementCode,
} from '../runtime/bedrock-types.ts';

export interface HudRenderState {
  title: string;
  subtitle: string;
  actionBar: string;
}

export class HudController {
  private readonly lastRenderedByPlayer = new Map<string, HudRenderState>();
  private waypointsRuleDisabled = false;

  /**
   * Configures world gamerule `playerwaypoints off` once per server boot so the vanilla
   * waypoint locator bar never appears over the SPD HUD.
   */
  suppressWorldLocatorBar(dimension: BedrockDimensionLike): void {
    if (this.waypointsRuleDisabled) return;
    try {
      dimension.runCommand('gamerule playerwaypoints off');
      this.waypointsRuleDisabled = true;
    } catch {
      // ignore if gamerule unavailable
    }
  }

  /**
   * Hides all vanilla Bedrock HUD clutter (hearts, hunger, armor, hotbar, XP bar, paper doll)
   * leaving ONLY `Crosshair` (and `TouchControls` when the player is on Touch!).
   */
  applySpdHudVisibility(player: BedrockPlayerLike): void {
    const keep: HudElementCode[] = [HUD_ELEMENT.Crosshair];
    if (player.inputInfo.lastInputModeUsed === 'Touch') {
      keep.push(HUD_ELEMENT.TouchControls);
    }
    try {
      player.onScreenDisplay.hideAllExcept(keep);
    } catch {
      // ignore invalid player
    }
    try {
      player.locatorBar?.removeAllWaypoints();
    } catch {
      // ignore if locatorBar unavailable
    }
  }

  /**
   * Restores vanilla Bedrock HUD elements cleanly (e.g., on debug reset).
   */
  restoreVanillaHud(player: BedrockPlayerLike): void {
    this.lastRenderedByPlayer.delete(player.id);
    try {
      player.onScreenDisplay.resetHudElementsVisibility();
    } catch {
      // ignore
    }
  }

  /**
   * Clears the SPD HUD title packet when returning to the pitch-black Void Lobby so the
   * in-dungeon status pane hides cleanly on the Title Screen.
   */
  clearLobbyHud(player: BedrockPlayerLike): void {
    this.applySpdHudVisibility(player);
    this.lastRenderedByPlayer.delete(player.id);
    try {
      player.onScreenDisplay.setTitle(' ', {
        fadeInDuration: 0,
        stayDuration: 1,
        fadeOutDuration: 0,
        subtitle: '',
      });
    } catch {
      // ignore
    }
  }

  /**
   * Encodes and transmits a `HudSnapshot` + optional localized subtitle (`bossName`, `statusText`,
   * `logLine`) to `RP/ui/hud_screen.json` + `spd_hud.json`.
   * Returns `true` if a new HUD packet was pushed.
   */
  renderHud(
    player: BedrockPlayerLike,
    hud: HudSnapshot,
    subtitleInput?: HudSubtitleInput,
    force = false,
  ): boolean {
    const title = encodeHudTitle(hud);
    const subtitle = encodeHudSubtitle(
      subtitleInput ?? { statusText: hud.subtitleText ?? '' },
    );

    const hpSteps = quantizeBarSteps(hud.hp, hud.maxHp, 10);
    const bossTok = hud.bossVisible ? ` ${encodeBossBarToken(hud)}` : '';
    const shieldPart = hud.shield > 0 ? `+${hud.shield}` : '';
    const actionBar =
      `HP ${hud.hp}/${hud.maxHp}${shieldPart} [${'|'.repeat(hpSteps)}${'.'.repeat(10 - hpSteps)}] ` +
      `Lv.${hud.level} D${hud.depth} ${hud.gold}g${bossTok}`;

    const prev = this.lastRenderedByPlayer.get(player.id);
    const titleChanged = force || !prev || prev.title !== title;
    const subtitleChanged = force || !prev || prev.subtitle !== subtitle;
    const actionBarChanged = force || !prev || prev.actionBar !== actionBar;

    if (!titleChanged && !subtitleChanged && !actionBarChanged) {
      return false;
    }

    try {
      if (titleChanged) {
        player.onScreenDisplay.setTitle(title, {
          fadeInDuration: 0,
          stayDuration: 999999,
          fadeOutDuration: 0,
          subtitle,
        });
      } else if (subtitleChanged) {
        player.onScreenDisplay.updateSubtitle(subtitle);
      }

      if (actionBarChanged) {
        player.onScreenDisplay.setActionBar(actionBar);
      }
    } catch {
      return false;
    }

    this.lastRenderedByPlayer.set(player.id, { title, subtitle, actionBar });
    return true;
  }

  clearPlayer(playerId: string): void {
    this.lastRenderedByPlayer.delete(playerId);
  }
}
