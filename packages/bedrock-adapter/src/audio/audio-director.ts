/**
 * F17 — `AudioDirector`: `SoundInstance` Audio Manager, Strong-Reference Music Map & Crossfade.
 *
 * Bedrock `1.26.60.5` critical lifetime rule:
 *  - Looping `SoundInstance` handles (`loopCount: -1`) returned by `player.playSound(...)`
 *    MUST be retained in a strong JS `Map`! If a `SoundInstance` is unreferenced and GC'd,
 *    Bedrock stops the looping music track prematurely.
 *  - Crossfades use `SoundInstance.setVolume(0.0)` + `SoundInstance.fade(duration, 1.0)` on
 *    incoming tracks and `SoundInstance.fade(duration, 0.0)` + scheduled `stop()` on outgoing
 *    tracks (keeping fading-out handles strongly referenced until `stop()` completes!).
 *  - Supports all 67 upstream SPD SFX + 3 explicit UI cues (`spd.ui.open`, `spd.ui.close`,
 *    `spd.ui.hover`) + all 31 upstream SPD music tracks (ZERO cuts!).
 */

import {
  SOUND_IDS,
  SPATIAL_CONSTANTS,
  tileToWorldCenter,
  type DomainEvent,
  type GridPos,
  type Vec3,
} from '@spd/shared';
import type {
  BedrockPlayerLike,
  BedrockPlayerSoundOptionsLike,
  BedrockRuntime,
  BedrockSoundInstanceLike,
} from '../runtime/bedrock-types.ts';

export const DEFAULT_MUSIC_FADE_SECONDS = 1.0;

interface ActiveMusicEntry {
  readonly trackId: string;
  readonly instance: BedrockSoundInstanceLike;
}

interface FadingMusicEntry {
  readonly id: string;
  readonly instance: BedrockSoundInstanceLike;
  readonly stopRunId: number;
}

export interface PlaySfxOptions {
  pos?: GridPos;
  arenaOrigin?: Vec3;
  worldLocation?: Vec3;
  pitch?: number;
  volume?: number;
}

function clampPitch(pitch?: number): number | undefined {
  if (pitch === undefined || !Number.isFinite(pitch)) return undefined;
  return Math.max(0.5, Math.min(2.0, pitch));
}

function clampVolume(volume?: number): number | undefined {
  if (volume === undefined || !Number.isFinite(volume)) return undefined;
  return Math.max(0.0, Math.min(2.0, volume));
}

export class AudioDirector {
  private readonly runtime: BedrockRuntime;
  /** Strong-reference map preventing Bedrock 1.26.60 GC cutoff of looping music tracks. */
  private readonly activeMusic = new Map<string, ActiveMusicEntry>();
  /** Strong-reference map keeping outgoing crossfade tracks alive until fade-out ends. */
  private readonly fadingOut = new Map<string, FadingMusicEntry>();
  private fadeSeq = 0;

  constructor(runtime: BedrockRuntime) {
    this.runtime = runtime;
  }

  getActiveMusicTrack(playerId: string): string | undefined {
    return this.activeMusic.get(playerId)?.trackId;
  }

  getActiveMusicHandle(playerId: string): BedrockSoundInstanceLike | undefined {
    return this.activeMusic.get(playerId)?.instance;
  }

  getActiveMusicCount(): number {
    return this.activeMusic.size;
  }

  getFadingOutCount(): number {
    return this.fadingOut.size;
  }

  /**
   * Plays a 2D UI or 3D spatial SPD SFX cue for `player`.
   */
  playSfx(
    player: BedrockPlayerLike,
    soundId: string,
    opts: PlaySfxOptions = {},
  ): BedrockSoundInstanceLike | null {
    const soundOptions: BedrockPlayerSoundOptionsLike = {};
    const pitch = clampPitch(opts.pitch);
    const volume = clampVolume(opts.volume);
    if (pitch !== undefined) soundOptions.pitch = pitch;
    if (volume !== undefined) soundOptions.volume = volume;

    if (opts.worldLocation) {
      soundOptions.location = { ...opts.worldLocation };
    } else if (opts.pos && opts.arenaOrigin) {
      const center = tileToWorldCenter(opts.arenaOrigin, opts.pos.x, opts.pos.y);
      soundOptions.location = { x: center.x, y: center.y + 1.0, z: center.z };
    }

    try {
      return player.playSound(soundId, soundOptions);
    } catch {
      return null;
    }
  }

  /** Mandatory UI window open chime (`spd.ui.open`). */
  playUiOpen(player: BedrockPlayerLike): BedrockSoundInstanceLike | null {
    return this.playSfx(player, SOUND_IDS.UI_OPEN, { volume: 0.9 });
  }

  /** UI window close cue (`spd.ui.close`). */
  playUiClose(player: BedrockPlayerLike): BedrockSoundInstanceLike | null {
    return this.playSfx(player, SOUND_IDS.UI_CLOSE, { volume: 0.85 });
  }

  /** UI button / target lock click (`spd.click`). */
  playUiClick(player: BedrockPlayerLike): BedrockSoundInstanceLike | null {
    return this.playSfx(player, SOUND_IDS.CLICK, { volume: 0.9 });
  }

  /** Subtle UI button hover cue (`spd.ui.hover`). */
  playUiHover(player: BedrockPlayerLike): BedrockSoundInstanceLike | null {
    return this.playSfx(player, SOUND_IDS.UI_HOVER, { volume: 0.45 });
  }

  /**
   * Starts or crossfades looping background music (`loopCount: -1`) for `player`,
   * storing the `SoundInstance` handle strongly in `activeMusic`.
   * If `trackId` is already playing for `player`, returns the existing handle without restarting!
   */
  playMusic(
    player: BedrockPlayerLike,
    trackId: string,
    fadeSeconds = DEFAULT_MUSIC_FADE_SECONDS,
  ): BedrockSoundInstanceLike | null {
    const existing = this.activeMusic.get(player.id);
    if (existing && existing.trackId === trackId) {
      return existing.instance;
    }

    const safeFade = Math.max(0, Number.isFinite(fadeSeconds) ? fadeSeconds : DEFAULT_MUSIC_FADE_SECONDS);

    // Gracefully fade out & schedule stop for the previous track.
    if (existing) {
      this.activeMusic.delete(player.id);
      this.retireWithFade(existing.instance, safeFade);
    }

    try {
      const next = player.playSound(trackId, {
        loopCount: -1,
        volume: 1.0,
      });
      if (safeFade > 0) {
        // Per `@minecraft/server@2.11.0` SoundInstance docs: call `setVolume(0.0)` then `fade(duration, targetVolume)`.
        next.setVolume(0.0);
        next.fade(safeFade, 1.0);
      }
      this.activeMusic.set(player.id, { trackId, instance: next });
      return next;
    } catch {
      return null;
    }
  }

  /**
   * Stops the active music track for `player`, fading out cleanly when `fadeSeconds > 0`.
   */
  stopMusic(player: BedrockPlayerLike, fadeSeconds = 0.5): void {
    const existing = this.activeMusic.get(player.id);
    if (!existing) return;
    this.activeMusic.delete(player.id);
    const safeFade = Math.max(0, Number.isFinite(fadeSeconds) ? fadeSeconds : 0);
    this.retireWithFade(existing.instance, safeFade);
  }

  /**
   * Immediately stops and releases all active and fading-out music handles & timers.
   */
  stopAll(): void {
    for (const entry of this.activeMusic.values()) {
      try {
        entry.instance.stop();
      } catch {
        // ignore already stopped
      }
    }
    this.activeMusic.clear();

    for (const entry of this.fadingOut.values()) {
      this.runtime.system.clearRun(entry.stopRunId);
      try {
        entry.instance.stop();
      } catch {
        // ignore already stopped
      }
    }
    this.fadingOut.clear();
  }

  /**
   * Dispatches `sound` and `music` domain events straight from `SpdGameSession`.
   */
  handleAudioEvent(
    player: BedrockPlayerLike,
    event: DomainEvent,
    arenaOrigin?: Vec3,
  ): boolean {
    if (event.type === 'sound') {
      this.playSfx(player, event.soundId, {
        pos: event.pos,
        arenaOrigin,
        pitch: event.pitch,
        volume: event.volume,
      });
      return true;
    }
    if (event.type === 'music') {
      this.playMusic(player, event.trackId, event.fadeSeconds);
      return true;
    }
    return false;
  }

  private retireWithFade(instance: BedrockSoundInstanceLike, fadeSeconds: number): void {
    if (fadeSeconds <= 0) {
      try {
        instance.stop();
      } catch {
        // ignore
      }
      return;
    }

    try {
      instance.fade(fadeSeconds, 0.0);
    } catch {
      try {
        instance.stop();
      } catch {
        // ignore
      }
      return;
    }

    this.fadeSeq += 1;
    const key = `fade_${this.fadeSeq}`;
    const stopDelayTicks = Math.max(1, Math.ceil(fadeSeconds * SPATIAL_CONSTANTS.TICK_RATE_HZ));
    const stopRunId = this.runtime.system.runTimeout(() => {
      this.fadingOut.delete(key);
      try {
        instance.stop();
      } catch {
        // ignore already stopped
      }
    }, stopDelayTicks);

    this.fadingOut.set(key, { id: key, instance, stopRunId });
  }
}
