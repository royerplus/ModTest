/**
 * F23 — `GameRuntimeController`: Complete Session & Bedrock Runtime Orchestrator.
 *
 * Bridges pure deterministic `SpdGameSession` (`@spd/spd-core`) with all M3 + M4 Bedrock
 * controllers (`ArenaManager`, `BlockMapper`, `DoorSync`, `EntitySyncManager`,
 * `FloatingDamagePopups`, `FogAndVisionController`, `AudioDirector`, `CinematicDirector`,
 * `InputController`, `WorldSpaceUIController`, `HudController`), including:
 *  - Pitch-black void Lobby -> Title -> Language hot-swap -> 6-Class Hero Select -> Depth 1
 *  - Full DomainEvent processing (Ping-Pong Arena swaps coordinated with 3rd-person cinematics!)
 *  - Dynamic-property save persistence + full `playerSpawn` rejoin recovery
 *  - Clean `playerLeave` teardown (zero leaked `TextPrimitive`s or `SoundInstance`s).
 */

import {
  DEFAULT_LOCALE,
  DIRECTION8_DELTAS,
  DIRECTION8_LIST,
  MUSIC_IDS,
  TERRAIN_FLAGS,
  TERRAIN_IDS,
  direction8ToYawDeg,
  getTerrainFlags,
  isLocaleCode,
  quantizeInputToDirection8,
  t,
  tileToWorldCenter,
  titleCase,
  type BagId,
  type CommandResult,
  type DomainEvent,
  type GridPos,
  type HeroClassId,
  type LocaleCode,
  type PlayerCommand,
  type Vec3,
  type WindowDescriptor,
  type WorldStateSnapshot,
} from '@spd/shared';
import { SpdGameSession } from '@spd/spd-core';
import type {
  BedrockPlayerLike,
  BedrockRuntime,
  BedrockTextPrimitiveLike,
  RgbaColor,
} from '../runtime/bedrock-types.ts';
import { ArenaManager } from '../world/arena-manager.ts';
import { BlockMapper } from '../world/block-mapper.ts';
import { DoorSync } from '../world/door-sync.ts';
import { EntitySyncManager } from '../entities/entity-sync-manager.ts';
import { FloatingDamagePopups } from '../entities/floating-damage-popups.ts';
import { FogAndVisionController } from '../atmosphere/fog-and-vision-controller.ts';
import { AudioDirector } from '../audio/audio-director.ts';
import { CinematicDirector } from '../camera/cinematic-director.ts';
import { InputController, type InputShortcutAction } from '../input/input-controller.ts';
import { WorldSpaceUIController } from '../ui/world-space-ui-controller.ts';
import {
  openAboutCreditsScreen,
  openHeroSelectScreen,
  openLanguageSelector,
  openTitleScreen,
} from '../ui/lobby-menus.ts';
import { openWindowDescriptor } from '../ui/dungeon-windows.ts';
import { HudController } from '../ui/hud-controller.ts';

const SAVE_PROP_PREFIX = 'spd_save_v1_';
const LOCALE_PROP_PREFIX = 'spd_locale_v1_';

export type PlayerRuntimeMode = 'lobby' | 'dungeon';

interface OverlayPrimEntry {
  readonly prim: BedrockTextPrimitiveLike;
  text: string;
  colorKey: string;
  scale: number;
  loc: Vec3;
}

interface PlayerSessionState {
  mode: PlayerRuntimeMode;
  locale: LocaleCode;
  selectedHeroClass: HeroClassId;
  activeBag: BagId;
  session: SpdGameSession | null;
  lastLogLine: string;
  bossName: string | undefined;
  targetStatus: string | undefined;
  lastHeroPos: GridPos | null;
  overlays: Map<string, OverlayPrimEntry>;
}

export class GameRuntimeController {
  readonly runtime: BedrockRuntime;
  readonly arena: ArenaManager;
  readonly blockMapper: BlockMapper;
  readonly doorSync: DoorSync;
  readonly entitySync: EntitySyncManager;
  readonly popups: FloatingDamagePopups;
  readonly fog: FogAndVisionController;
  readonly audio: AudioDirector;
  readonly cinematics: CinematicDirector;
  readonly ui: WorldSpaceUIController;
  readonly hud: HudController;
  readonly input: InputController;

  private readonly players = new Map<string, PlayerSessionState>();
  private tickIntervalId: number | null = null;
  private attached = false;

  constructor(runtime: BedrockRuntime) {
    this.runtime = runtime;

    // Never call `world.getDimension()` here — Bedrock 1.26.60 forbids it in early execution!
    this.arena = new ArenaManager(runtime, 'overworld');
    this.blockMapper = new BlockMapper(runtime);
    this.doorSync = new DoorSync(runtime);
    this.entitySync = new EntitySyncManager(runtime);
    this.popups = new FloatingDamagePopups(runtime);
    this.fog = new FogAndVisionController();
    this.audio = new AudioDirector(runtime);
    this.cinematics = new CinematicDirector(runtime, this.audio);
    this.ui = new WorldSpaceUIController(runtime, this.audio);
    this.hud = new HudController();

    this.input = new InputController(
      runtime,
      this.entitySync,
      this.audio,
      {
        isInputBlocked: (playerId) => {
          const st = this.players.get(playerId);
          return !st || st.mode !== 'dungeon' || this.cinematics.isPlaying(playerId);
        },
        isModalOpen: (playerId) => this.ui.hasOpenPanel(playerId),
        getArenaOrigin: () => this.arena.getActiveOrigin(),
        getHeroTile: (playerId) => this.players.get(playerId)?.session?.getSnapshot().hero.pos ?? null,
        getMobTile: (playerId, mobId) => {
          const snap = this.players.get(playerId)?.session?.getSnapshot();
          return snap?.mobs.find((m) => m.id === mobId)?.pos ?? null;
        },
        getMeleeReach: () => 1,
        isDiagonalCornerBlocked: (playerId, from, to) => {
          const snap = this.players.get(playerId)?.session?.getSnapshot();
          if (!snap) return { cornerA: false, cornerB: false };
          const tileAt = (x: number, y: number): number => {
            const tile = snap.tiles.find((tt) => tt.pos.x === x && tt.pos.y === y);
            return tile ? tile.terrain : TERRAIN_IDS.WALL;
          };
          const blocksCorner = (terrain: number): boolean =>
            (getTerrainFlags(terrain) & TERRAIN_FLAGS.SOLID) !== 0 ||
            terrain === TERRAIN_IDS.DOOR ||
            terrain === TERRAIN_IDS.LOCKED_DOOR ||
            terrain === TERRAIN_IDS.CRYSTAL_DOOR ||
            terrain === TERRAIN_IDS.HERO_LKD_DR;
          return {
            cornerA: blocksCorner(tileAt(to.x, from.y)),
            cornerB: blocksCorner(tileAt(from.x, to.y)),
          };
        },
        onCommand: (player, cmd) => {
          this.dispatchCommand(player, cmd);
        },
        onShortcut: (player, action) => {
          this.handleShortcut(player, action);
        },
        onTargetLocked: (player, mobId) => {
          const st = this.players.get(player.id);
          if (!st || !st.session) return;
          this.refreshTargetStatus(st, mobId);
          this.pushHud(player, st);
        },
        onModalLeftClick: (player) => this.ui.handleLeftClick(player),
        onModalTouchInteract: (player, target) => this.ui.handleTouchInteract(player, target),
        onModalDismiss: (player) => {
          this.ui.dismissPanel(player);
        },
      },
    );
  }

  getPlayerMode(playerId: string): PlayerRuntimeMode | undefined {
    return this.players.get(playerId)?.mode;
  }

  getPlayerLocale(playerId: string): LocaleCode {
    return this.players.get(playerId)?.locale ?? DEFAULT_LOCALE;
  }

  getPlayerSession(playerId: string): SpdGameSession | null {
    return this.players.get(playerId)?.session ?? null;
  }

  /**
   * Subscribes to all Bedrock `world.afterEvents` and starts the `20 Hz` runtime tick loop.
   */
  attachWorldEvents(): void {
    if (this.attached) return;
    this.attached = true;

    // Defer world dimension commands past Bedrock early execution
    this.runtime.system.runTimeout(() => {
      try {
        this.hud.suppressWorldLocatorBar(this.arena.getDimension());
      } catch {
        // ignore if world not fully ready yet
      }
    }, 1);

    const after = this.runtime.world.afterEvents;
    if (after) {
      after.playerSpawn.subscribe((ev) => {
        void this.handlePlayerSpawn(ev.player, ev.initialSpawn);
      });
      after.playerLeave.subscribe((ev) => {
        this.handlePlayerLeave(ev.playerId);
      });
      after.playerSwingStart.subscribe((ev) => {
        this.input.handleSwingStart(ev.player);
      });
      after.entityHitEntity.subscribe((ev) => {
        const attacker = this.runtime.world
          .getAllPlayers()
          .find((p) => p.id === ev.damagingEntity.id);
        if (attacker) {
          this.input.handleEntityHit(attacker, ev.hitEntity);
        }
      });
      after.playerInteractWithEntity.subscribe((ev) => {
        this.input.handleInteractWithEntity(ev.player, ev.target);
      });
      after.playerInteractWithBlock.subscribe((ev) => {
        this.input.handleInteractWithBlock(ev.player, ev.block.location);
      });
      after.playerButtonInput.subscribe((ev) => {
        this.input.handleButtonInput(ev.player, ev.button, ev.newButtonState);
      });
      after.playerHotbarSelectedSlotChange.subscribe((ev) => {
        this.input.handleHotbarSlotChange(ev.player, ev.newSlotSelected);
      });
    }

    this.tickIntervalId = this.runtime.system.runInterval(() => {
      this.tick();
    }, 1);
  }

  /**
   * Stops the tick loop and cleans up all active entities, UI panels, popups, and music.
   */
  shutdown(): void {
    if (this.tickIntervalId !== null) {
      this.runtime.system.clearRun(this.tickIntervalId);
      this.tickIntervalId = null;
    }
    for (const playerId of Array.from(this.players.keys())) {
      this.handlePlayerLeave(playerId);
    }
    this.audio.stopAll();
    this.popups.clearAll();
    this.entitySync.clearAll();
    this.doorSync.clear();
  }

  /**
   * Per-tick (`20 Hz`) update:
   *  - Advances `FloatingDamagePopups` (`TextPrimitive` vertical rise & cleanup)
   *  - Advances `EntitySyncManager` smooth mob movement & damped turn-to-face yaw
   *  - Updates `WorldSpaceUIController` analytical ray-plane hover highlights
   *  - Polls 8-directional stick/WASD movement & hero step interpolation via `InputController`
   */
  tick(): void {
    this.popups.tick();

    const activePlayers = this.runtime.world.getAllPlayers();
    const primaryHeroPos = activePlayers[0]?.location;
    this.entitySync.tick(primaryHeroPos);

    for (const player of activePlayers) {
      if (!player.isValid) continue;
      if (this.ui.hasOpenPanel(player.id)) {
        this.ui.tickHover(player);
        const st = this.players.get(player.id);
        if (st && st.overlays.size > 0) this.clearPlayerOverlays(st);
      } else {
        const st = this.players.get(player.id);
        if (st && st.mode === 'dungeon' && st.session && !this.cinematics.isPlaying(player.id)) {
          this.syncDungeonOverlays(player, st);
        } else if (st && st.overlays.size > 0) {
          this.clearPlayerOverlays(st);
        }
      }
      this.input.tickPlayer(player);
    }
  }

  /**
   * Handles player join & rejoin recovery (`world.afterEvents.playerSpawn`):
   *  - Aborts any stale camera/cinematic
   *  - Suppresses vanilla HUD + locator bar
   *  - Restores persisted locale & saved `SpdGameSession` if present, else enters pitch-black Void Lobby!
   */
  async handlePlayerSpawn(player: BedrockPlayerLike, _initialSpawn = true): Promise<void> {
    this.cinematics.abortAndRestore(player, false);
    this.hud.suppressWorldLocatorBar(this.arena.getDimension());
    this.hud.applySpdHudVisibility(player);

    const state = this.getOrCreatePlayerState(player.id);
    const savedLocale = this.loadSavedLocale(player.id);
    if (savedLocale) state.locale = savedLocale;

    const savedJson = this.loadSavedRun(player.id);
    if (savedJson) {
      try {
        const restored = SpdGameSession.deserialize(savedJson);
        const snap = restored.getSnapshot();
        if (snap.hero.alive) {
          state.session = restored;
          state.locale = snap.locale;
          state.mode = 'dungeon';
          await this.mountSnapshotInActiveArena(player, state, snap);
          return;
        }
      } catch {
        this.clearSavedRun(player.id);
      }
    }

    await this.enterLobby(player);
  }

  handlePlayerLeave(playerId: string): void {
    const st = this.players.get(playerId);
    if (st) {
      this.clearPlayerOverlays(st);
    }
    const player = this.runtime.world.getAllPlayers().find((p) => p.id === playerId);
    if (player) {
      this.cinematics.abortAndRestore(player, false);
      this.audio.stopMusic(player, 0);
    }
    this.ui.closeAllForPlayerId(playerId);
    this.input.clearPlayer(playerId);
    this.hud.clearPlayer(playerId);
    this.players.delete(playerId);
  }

  /**
   * Transitions `player` into the pitch-black `spd:void_black` Lobby with Title Screen UI.
   */
  async enterLobby(player: BedrockPlayerLike): Promise<void> {
    const state = this.getOrCreatePlayerState(player.id);
    this.clearPlayerOverlays(state);
    state.mode = 'lobby';
    this.cinematics.abortAndRestore(player, false);
    this.input.clearTargetLock(player);

    await this.arena.buildVoidLobby();
    // Purge any stale persisted UI entities in the Lobby chunk from an abrupt prior exit
    try {
      const staleUi = this.arena.getDimension().getEntities({
        families: ['spd_ui'],
        location: { x: 0.5, y: 101.62, z: -3.0 },
        maxDistance: 12,
      });
      for (const ent of staleUi) {
        if (ent.isValid) ent.remove();
      }
    } catch {
      // ignore if dimension query unavailable
    }
    this.arena.lockPlayerInLobby(player);
    // Hide the player's 1st-person Steve arm on the Title Screen & Hero Select for clean authentic SPD presentation
    try {
      this.arena.getDimension().runCommand(`effect "${player.name}" invisibility 999999 0 true`);
    } catch {
      // ignore in mock runtime
    }
    this.fog.applyVisionState(player, { mode: 'lobby' }, true);
    this.hud.clearLobbyHud(player);
    this.audio.playMusic(player, MUSIC_IDS.THEME_1, 0.8);

    this.showLobbyTitleScreen(player, false);
  }

  /**
   * Starts a brand-new Phase 1 Sewers run for any of the **6 playable Hero classes**,
   * renders Depth 1 into Arena A, releases the lobby ticking area, and enters 1st-person play!
   */
  async startNewRun(
    player: BedrockPlayerLike,
    heroClass: HeroClassId,
    seed?: number,
  ): Promise<SpdGameSession> {
    const state = this.getOrCreatePlayerState(player.id);
    state.selectedHeroClass = heroClass;
    state.activeBag = 'backpack';
    state.lastLogLine = '';
    state.bossName = undefined;
    state.targetStatus = undefined;

    this.ui.closePanel(player, false);
    const runSeed = seed ?? ((this.runtime.system.currentTick * 2654435761) >>> 0) + 1337;
    const session = new SpdGameSession({
      heroClass,
      seed: runSeed,
      locale: state.locale,
    });
    state.session = session;
    state.mode = 'dungeon';

    const snap = session.getSnapshot();
    await this.mountSnapshotInActiveArena(player, state, snap);
    this.persistRun(player.id, session);
    return session;
  }

  /**
   * Dispatches any of the 18 `PlayerCommand` variants into `SpdGameSession` and applies all
   * resulting `DomainEvent`s across World, Entities, Popups, Fog, Audio, Cinematics, UI & HUD.
   */
  dispatchCommand(player: BedrockPlayerLike, command: PlayerCommand): CommandResult | null {
    const state = this.players.get(player.id);
    if (!state || !state.session) return null;

    const prevSnapshot = state.session.getSnapshot();
    const hadFeatherFall = prevSnapshot.hero.buffs.some((b) => b.id === 'feather_fall');
    const prevOrigin = this.arena.getActiveOrigin();
    const prevHeroPos = prevSnapshot.hero.pos;

    const result = state.session.dispatch(command);
    const nextSnapshot = state.session.getSnapshot();

    // Sync locale updates cleanly
    if (command.type === 'set_locale') {
      state.locale = command.locale;
      this.saveLocale(player.id, command.locale);
    }

    let levelChangedEvent: Extract<DomainEvent, { type: 'level_changed' }> | null = null;
    for (const ev of result.events) {
      if (ev.type === 'level_changed') {
        levelChangedEvent = ev;
        break;
      }
    }

    if (levelChangedEvent && levelChangedEvent.mode !== 'start') {
      // Trigger full 3rd-person staircase / chasm fall cinematic coordinated with Ping-Pong Arena swap!
      this.handleFloorTransitionCinematic(
        player,
        state,
        levelChangedEvent.mode,
        prevOrigin,
        prevHeroPos,
        nextSnapshot,
        hadFeatherFall,
      );
      this.persistRun(player.id, state.session);
      return result;
    }

    // Apply all same-floor DomainEvents synchronously in exact order (isolated so a visual hiccup never aborts turn sync)
    const origin = this.arena.getActiveOrigin();
    for (const ev of result.events) {
      try {
        this.applyDomainEvent(player, state, origin, ev, nextSnapshot);
      } catch (err) {
        console.warn(`[SPD_EVENT] ${ev.type} failed: ${String(err)}`);
      }
    }

    state.lastHeroPos = { ...nextSnapshot.hero.pos };
    if (result.turnAdvanced) {
      if (nextSnapshot.hero.alive) {
        this.persistRun(player.id, state.session);
      } else {
        this.clearSavedRun(player.id);
      }
    }

    return result;
  }

  handleShortcut(player: BedrockPlayerLike, action: InputShortcutAction): void {
    const state = this.players.get(player.id);
    if (!state || !state.session || state.mode !== 'dungeon') return;
    const snap = state.session.getSnapshot();

    if (action === 'open_bag') {
      this.openDungeonWindow(player, state, {
        kind: 'bag',
        activeBag: state.activeBag,
        availableBags: ['backpack', 'velvet_pouch'],
        items: snap.hero.inventory,
        gold: snap.hero.gold,
      });
    } else if (action === 'open_hero') {
      this.openDungeonWindow(player, state, {
        kind: 'hero',
        hero: snap.hero,
        depth: snap.depth,
        seed: snap.seed,
      });
    } else if (action === 'open_menu') {
      this.openDungeonWindow(player, state, {
        kind: 'game_menu',
        depth: snap.depth,
        locale: state.locale,
      });
    } else if (action === 'open_quickbar') {
      this.openDungeonWindow(player, state, {
        kind: 'quick_bar',
        quickslots: snap.hero.quickslots,
      });
    }
  }

  setPlayerLocale(player: BedrockPlayerLike, locale: LocaleCode): void {
    const state = this.getOrCreatePlayerState(player.id);
    state.locale = locale;
    this.saveLocale(player.id, locale);
    if (state.session) {
      state.session.dispatch({ type: 'set_locale', locale });
      this.pushHud(player, state);
    }
  }

  private async mountSnapshotInActiveArena(
    player: BedrockPlayerLike,
    state: PlayerSessionState,
    snap: WorldStateSnapshot,
  ): Promise<void> {
    const slot = this.arena.getActiveSlot();
    await this.arena.prepareArena(slot, snap.width, snap.height);
    this.arena.releaseLobbyTickingArea();
    const origin = this.arena.getActiveOrigin();

    this.blockMapper.renderFullLevel(origin, snap.width, snap.height, snap.tiles);
    this.doorSync.syncFullLevel(origin, snap.width, snap.height, snap.tiles, [player]);
    this.entitySync.syncFullLevel(origin, snap.mobs, snap.heaps, [player]);

    this.input.configureDungeonPermissions(player);
    this.input.snapHeroToTile(player, origin, snap.hero.pos);
    // Clear Lobby arm-invisibility so the user's real Minecraft skin renders in HUD & cinematics,
    // and orient the hero toward the open room instead of staring into a wall or staircase!
    try {
      this.arena.getDimension().runCommand(`effect "${player.name}" clear`);
    } catch {
      // ignore in mock runtime
    }
    const openYaw = this.computeOpenRoomYaw(snap);
    try {
      player.teleport(tileToWorldCenter(origin, snap.hero.pos.x, snap.hero.pos.y), {
        dimension: this.arena.getDimension(),
        checkForBlocks: false,
        rotation: { x: 0, y: openYaw },
      });
    } catch {
      // ignore
    }
    state.lastHeroPos = { ...snap.hero.pos };

    this.hud.applySpdHudVisibility(player);
    this.fog.applyVisionState(
      player,
      {
        mode: 'dungeon',
        isDarkFloor: snap.isDarkFloor,
        hasTorch: snap.hud.hasTorch,
        isBlind: snap.hud.isBlind,
      },
      true,
    );

    const track =
      snap.depth === 5
        ? snap.floorLocked
          ? MUSIC_IDS.SEWERS_BOSS
          : MUSIC_IDS.SEWERS_TENSE
        : snap.depth === 1
          ? MUSIC_IDS.SEWERS_1
          : snap.depth === 2 || snap.depth === 3
            ? MUSIC_IDS.SEWERS_2
            : MUSIC_IDS.SEWERS_3;
    this.audio.playMusic(player, track, 1.0);
    this.pushHud(player, state, true);
  }

  private handleFloorTransitionCinematic(
    player: BedrockPlayerLike,
    state: PlayerSessionState,
    mode: 'descend' | 'ascend' | 'fall',
    prevOrigin: Vec3,
    prevHeroPos: GridPos,
    nextSnap: WorldStateSnapshot,
    featherFall: boolean,
  ): void {
    const startWorld = tileToWorldCenter(prevOrigin, prevHeroPos.x, prevHeroPos.y);
    const targetSlot = this.arena.getInactiveSlot();
    const targetOrigin = this.arena.getInactiveOrigin();
    const destWorld = tileToWorldCenter(targetOrigin, nextSnap.hero.pos.x, nextSnap.hero.pos.y);

    this.ui.closePanel(player, false);
    this.clearPlayerOverlays(state);
    this.input.clearTargetLock(player);

    let prepared = false;
    const ensureTargetArenaBuilt = async (): Promise<void> => {
      if (prepared) return;
      prepared = true;
      await this.arena.prepareArena(targetSlot, nextSnap.width, nextSnap.height);
      this.blockMapper.renderFullLevel(
        targetOrigin,
        nextSnap.width,
        nextSnap.height,
        nextSnap.tiles,
      );
    };

    const swapAtBlack = async (): Promise<void> => {
      await ensureTargetArenaBuilt();
      this.arena.commitArenaSwap(targetSlot);
      this.doorSync.syncFullLevel(
        targetOrigin,
        nextSnap.width,
        nextSnap.height,
        nextSnap.tiles,
        [player],
      );
      this.entitySync.syncFullLevel(targetOrigin, nextSnap.mobs, nextSnap.heaps, [player]);
      this.fog.applyVisionState(
        player,
        {
          mode: 'dungeon',
          isDarkFloor: nextSnap.isDarkFloor,
          hasTorch: nextSnap.hud.hasTorch,
          isBlind: nextSnap.hud.isBlind,
        },
        true,
      );
      state.lastHeroPos = { ...nextSnap.hero.pos };
      this.pushHud(player, state, true);
    };

    if (mode === 'descend') {
      void this.cinematics.playStairDescent(player, {
        startWorldCenter: startWorld,
        destWorldCenter: destWorld,
        onBuildTargetArena: ensureTargetArenaBuilt,
        onSwapAtBlack: swapAtBlack,
      });
    } else if (mode === 'ascend') {
      void this.cinematics.playStairAscent(player, {
        startWorldCenter: startWorld,
        destWorldCenter: destWorld,
        onBuildTargetArena: ensureTargetArenaBuilt,
        onSwapAtBlack: swapAtBlack,
      });
    } else {
      void this.cinematics.playChasmFall(player, {
        startWorldCenter: startWorld,
        destWorldCenter: destWorld,
        featherFall,
        onBuildTargetArena: ensureTargetArenaBuilt,
        onSwapAtBlack: swapAtBlack,
        onLandingEffects: () => {
          if (!featherFall) {
            this.popups.spawnFloatingText(targetOrigin, {
              pos: nextSnap.hero.pos,
              text: t('mod.chasm.title', undefined, state.locale),
              color: 'negative',
              players: [player],
            });
          }
        },
      });
    }
  }

  private applyDomainEvent(
    player: BedrockPlayerLike,
    state: PlayerSessionState,
    origin: Vec3,
    event: DomainEvent,
    snap: WorldStateSnapshot,
  ): void {
    switch (event.type) {
      case 'tile_updated': {
        this.blockMapper.applyTileUpdate(origin, event.pos, event.terrain, event.vis);
        this.doorSync.syncTile(origin, event.pos, event.terrain, event.vis > 0, undefined, [player]);
        return;
      }
      case 'fov_updated': {
        this.fog.applyFovUpdate(player, origin, event, {
          blockMapper: this.blockMapper,
          entitySync: this.entitySync,
          doorSync: this.doorSync,
          players: [player],
        });
        return;
      }
      case 'hero_moved': {
        this.input.beginHeroStep(player, origin, event.from, event.to, event.durationTicks);
        return;
      }
      case 'mob_spawned':
      case 'mob_updated': {
        this.entitySync.spawnOrUpdateMob(origin, event.mob, [player]);
        return;
      }
      case 'mob_moved': {
        this.entitySync.handleMobMoved(origin, event.mobId, event.from, event.to, event.anim);
        return;
      }
      case 'mob_died': {
        this.entitySync.handleMobDied(event.mobId);
        if (this.input.getLockedMobId(player.id) === event.mobId) {
          this.input.clearTargetLock(player);
        }
        return;
      }
      case 'door_toggled': {
        this.doorSync.setDoorOpen(event.pos, event.open);
        return;
      }
      case 'item_heap_updated': {
        this.entitySync.syncHeap(
          origin,
          {
            pos: event.pos,
            heapType: event.heapType,
            topItemSpriteId: event.topItemSpriteId,
            count: event.count,
          },
          true,
          [player],
        );
        return;
      }
      case 'floating_text': {
        this.popups.spawnFloatingText(origin, {
          pos: event.pos,
          text: event.text,
          color: event.color,
          iconId: event.iconId,
          viewerPos: player.location,
          players: [player],
        });
        return;
      }
      case 'sound':
      case 'music': {
        this.audio.handleAudioEvent(player, event, origin);
        return;
      }
      case 'open_window': {
        this.openDungeonWindow(player, state, event.window);
        return;
      }
      case 'log': {
        state.lastLogLine = t(event.messageKey, event.params, state.locale);
        this.pushHud(player, state);
        return;
      }
      case 'boss_bar': {
        state.bossName =
          event.visible && event.nameKey ? t(event.nameKey, undefined, state.locale) : undefined;
        this.pushHud(player, state);
        return;
      }
      case 'hero_died': {
        this.clearSavedRun(player.id);
        this.openDungeonWindow(player, state, {
          kind: 'death',
          causeKey: event.causeKey,
          depth: event.depth,
          level: event.level,
          gold: event.gold,
          heroClass: snap.hero.heroClass,
        });
        return;
      }
      case 'hud_dirty': {
        this.pushHud(player, state);
        return;
      }
      case 'level_changed': {
        return;
      }
    }
  }

  private showLobbyTitleScreen(player: BedrockPlayerLike, playOpenSfx = true): void {
    const state = this.getOrCreatePlayerState(player.id);
    openTitleScreen(
      this.ui,
      player,
      state.locale,
      {
        onEnterDungeon: () => this.showLobbyHeroSelect(player),
        onOpenLanguage: () =>
          openLanguageSelector(
            this.ui,
            player,
            state.locale,
            (nextLocale) => {
              this.setPlayerLocale(player, nextLocale);
              this.showLobbyTitleScreen(player, true);
            },
            () => this.showLobbyTitleScreen(player, true),
            'lobby',
          ),
        onOpenJournal: () =>
          openAboutCreditsScreen(this.ui, player, state.locale, () => this.showLobbyTitleScreen(player, true), 'lobby'),
        onOpenRankings: () =>
          openAboutCreditsScreen(this.ui, player, state.locale, () => this.showLobbyTitleScreen(player, true), 'lobby'),
        onOpenBadges: () =>
          openAboutCreditsScreen(this.ui, player, state.locale, () => this.showLobbyTitleScreen(player, true), 'lobby'),
        onOpenSettings: () =>
          openLanguageSelector(
            this.ui,
            player,
            state.locale,
            (nextLocale) => {
              this.setPlayerLocale(player, nextLocale);
              this.showLobbyTitleScreen(player, true);
            },
            () => this.showLobbyTitleScreen(player, true),
            'lobby',
          ),
        onOpenAbout: () =>
          openAboutCreditsScreen(this.ui, player, state.locale, () => this.showLobbyTitleScreen(player, true), 'lobby'),
      },
      playOpenSfx,
    );
  }

  showLobbyHeroSelect(player: BedrockPlayerLike): void {
    const state = this.getOrCreatePlayerState(player.id);
    openHeroSelectScreen(this.ui, player, state.locale, state.selectedHeroClass, {
      onSelectClass: (heroClass) => {
        state.selectedHeroClass = heroClass;
        this.showLobbyHeroSelect(player);
      },
      onInspectClass: (heroClass) => {
        openWindowDescriptor(
          this.ui,
          player,
          { kind: 'hero_info', heroClass },
          state.locale,
          {
            onCommand: () => {},
            onSelectLocale: (loc) => this.setPlayerLocale(player, loc),
            onOpenWindow: () => {},
          },
        );
      },
      onStartGame: (heroClass) => {
        void this.startNewRun(player, heroClass);
      },
      onBack: () => this.showLobbyTitleScreen(player, true),
    });
  }

  showLobbyLanguageSelector(player: BedrockPlayerLike): void {
    const state = this.getOrCreatePlayerState(player.id);
    openLanguageSelector(
      this.ui,
      player,
      state.locale,
      (nextLocale) => {
        this.setPlayerLocale(player, nextLocale);
        this.showLobbyTitleScreen(player, true);
      },
      () => this.showLobbyTitleScreen(player, true),
      'lobby',
    );
  }

  showLobbyAbout(player: BedrockPlayerLike): void {
    const state = this.getOrCreatePlayerState(player.id);
    openAboutCreditsScreen(
      this.ui,
      player,
      state.locale,
      () => this.showLobbyTitleScreen(player, true),
      'lobby',
    );
  }

  private openDungeonWindow(
    player: BedrockPlayerLike,
    state: PlayerSessionState,
    descriptor: WindowDescriptor,
  ): void {
    this.clearPlayerOverlays(state);
    openWindowDescriptor(this.ui, player, descriptor, state.locale, {
      onCommand: (cmd) => {
        this.dispatchCommand(player, cmd);
      },
      onSelectLocale: (loc) => {
        this.setPlayerLocale(player, loc);
      },
      onOpenWindow: (nextDesc) => {
        this.openDungeonWindow(player, state, nextDesc);
      },
      onSelectBagTab: (bagId) => {
        state.activeBag = bagId;
        this.handleShortcut(player, 'open_bag');
      },
      onOpenQuickBar: () => this.handleShortcut(player, 'open_quickbar'),
      onOpenBag: () => this.handleShortcut(player, 'open_bag'),
      onOpenHero: () => this.handleShortcut(player, 'open_hero'),
      onOpenGameMenu: () => this.handleShortcut(player, 'open_menu'),
      onReturnToTitle: () => {
        void this.enterLobby(player);
      },
      onStartNewRun: () => {
        void this.startNewRun(player, state.selectedHeroClass);
      },
    });
  }

  private refreshTargetStatus(state: PlayerSessionState, mobId: string | null): void {
    if (!mobId || !state.session) {
      state.targetStatus = undefined;
      return;
    }
    const snap = state.session.getSnapshot();
    const mob = snap.mobs.find((m) => m.id === mobId && m.inFov && m.hp > 0);
    if (!mob) {
      state.targetStatus = undefined;
      return;
    }
    const dist = Math.max(
      Math.abs(snap.hero.pos.x - mob.pos.x),
      Math.abs(snap.hero.pos.y - mob.pos.y),
    );
    const mobName = titleCase(t(mob.nameKey, undefined, state.locale), state.locale);
    const reachTag =
      dist <= 1
        ? state.locale === 'es'
          ? 'A ALCANCE (Doble-Click)'
          : 'IN REACH (Double-Click)'
        : state.locale === 'es'
          ? `${dist} casillas`
          : `${dist} tiles`;
    state.targetStatus = `${mobName} ${mob.hp}/${mob.maxHp} • ${reachTag}`;
  }

  private pushHud(player: BedrockPlayerLike, state: PlayerSessionState, force = false): void {
    if (!state.session || state.mode !== 'dungeon') return;
    this.refreshTargetStatus(state, this.input.getLockedMobId(player.id));
    const hud = state.session.getHudSnapshot();
    this.hud.renderHud(
      player,
      hud,
      {
        bossName: hud.bossVisible ? state.bossName : undefined,
        bossHp: hud.bossHp,
        bossMaxHp: hud.bossMaxHp,
        bossEnraged: hud.bossEnraged,
        statusText: state.targetStatus,
        logLine: state.lastLogLine || undefined,
      },
      force,
    );
  }

  private getOrCreatePlayerState(playerId: string): PlayerSessionState {
    let state = this.players.get(playerId);
    if (!state) {
      state = {
        mode: 'lobby',
        locale: DEFAULT_LOCALE,
        selectedHeroClass: 'warrior',
        activeBag: 'backpack',
        session: null,
        lastLogLine: '',
        bossName: undefined,
        targetStatus: undefined,
        lastHeroPos: null,
        overlays: new Map(),
      };
      this.players.set(playerId, state);
    }
    return state;
  }

  private computeOpenRoomYaw(snap: WorldStateSnapshot): number {
    const tileMap = new Map<string, number>();
    for (const tile of snap.tiles) {
      tileMap.set(`${tile.pos.x},${tile.pos.y}`, tile.terrain);
    }
    const isPassable = (x: number, y: number): boolean => {
      const tr = tileMap.get(`${x},${y}`);
      return tr !== undefined && (getTerrainFlags(tr) & TERRAIN_FLAGS.PASSABLE) !== 0;
    };
    const hx = snap.hero.pos.x;
    const hy = snap.hero.pos.y;
    // Prefer cardinal direction with the longest open sightline into the room
    const cardinals: ReadonlyArray<{ dir: 'S' | 'N' | 'E' | 'W'; dx: number; dy: number }> = [
      { dir: 'S', dx: 0, dy: 1 },
      { dir: 'N', dx: 0, dy: -1 },
      { dir: 'E', dx: 1, dy: 0 },
      { dir: 'W', dx: -1, dy: 0 },
    ];
    let bestDir: 'S' | 'N' | 'E' | 'W' = 'S';
    let bestSpan = -1;
    for (const c of cardinals) {
      let span = 0;
      for (let d = 1; d <= 6; d++) {
        const nx = hx + c.dx * d;
        const ny = hy + c.dy * d;
        const tr = tileMap.get(`${nx},${ny}`);
        if (isPassable(nx, ny)) {
          span += 1;
        } else if (tr === TERRAIN_IDS.DOOR || tr === TERRAIN_IDS.OPEN_DOOR) {
          span += 3;
          break;
        } else {
          break;
        }
      }
      if (span > bestSpan) {
        bestSpan = span;
        bestDir = c.dir;
      }
    }
    return direction8ToYawDeg(bestDir);
  }

  private clearPlayerOverlays(state: PlayerSessionState): void {
    if (state.overlays.size === 0) return;
    const mgr = this.runtime.world.primitiveShapesManager;
    for (const entry of state.overlays.values()) {
      try {
        mgr.removeText(entry.prim);
      } catch {
        // ignore
      }
    }
    state.overlays.clear();
  }

  /**
   * Synchronizes real-time 1st-person world-space overlays while exploring the Sewers:
   *  1. Floating **Enemy HP Bar + Name + Melee Reach Badge** above every visible enemy in FOV
   *     (`████████ 8/8` + `[¡A ALCANCE!]` when `chebyshev <= 1` vs `(${dist} cas.)` when distant).
   *  2. Crisp **Walkable Floor Tile Guide (`◆`)** on adjacent passable tiles around the hero,
   *     highlighting the exact tile in front of the player's camera (`◆ [W]`, `▼ Escaleras`, `Puerta`, `[!] Atacar`).
   */
  private syncDungeonOverlays(player: BedrockPlayerLike, state: PlayerSessionState): void {
    const session = state.session;
    if (!session) return;
    const snap = session.getSnapshot();
    const origin = this.arena.getActiveOrigin();
    const heroPos = snap.hero.pos;
    const lockedMobId = this.input.getLockedMobId(player.id);
    const dim = this.arena.getDimension();
    const mgr = this.runtime.world.primitiveShapesManager;

    const desired = new Map<
      string,
      { loc: Vec3; text: string; scale: number; color: RgbaColor; colorKey: string }
    >();

    // 1. Floating Enemy HP Bars + Name + Melee Reach feedback for EVERY visible mob in FOV!
    const reach = 1;
    for (const mob of snap.mobs) {
      if (!mob.inFov) continue;
      const mobEnt = this.entitySync.getMobEntity(mob.id);
      const baseLoc =
        mobEnt && mobEnt.isValid
          ? mobEnt.location
          : tileToWorldCenter(origin, mob.pos.x, mob.pos.y);

      const dist = Math.max(Math.abs(heroPos.x - mob.pos.x), Math.abs(heroPos.y - mob.pos.y));
      const inReach = dist <= reach;
      const isLocked = lockedMobId === mob.id;
      const mobName = titleCase(t(mob.nameKey, undefined, state.locale), state.locale);

      // Name + Reach indicator line (`y + 1.72`)
      let nameLine: string;
      let nameColor: RgbaColor;
      let nameColorKey: string;
      if (!mob.hostile) {
        nameLine = isLocked ? `>> ${mobName} <<` : mobName;
        nameColor = { red: 0.65, green: 0.92, blue: 1.0, alpha: 1 };
        nameColorKey = 'npc';
      } else if (inReach) {
        const reachWord = state.locale === 'es' ? 'A ALCANCE' : 'IN REACH';
        nameLine = isLocked ? `>> ${mobName} [${reachWord}!] <<` : `${mobName} [${reachWord}]`;
        nameColor = isLocked
          ? { red: 1.0, green: 0.92, blue: 0.25, alpha: 1 }
          : { red: 1.0, green: 0.48, blue: 0.32, alpha: 1 };
        nameColorKey = isLocked ? 'reach_lock' : 'reach';
      } else {
        const distUnit = state.locale === 'es' ? 'cas.' : 't.';
        nameLine = isLocked ? `>> ${mobName} (${dist} ${distUnit}) <<` : `${mobName} (${dist} ${distUnit})`;
        nameColor = isLocked
          ? { red: 1.0, green: 0.88, blue: 0.35, alpha: 1 }
          : { red: 0.92, green: 0.92, blue: 0.95, alpha: 1 };
        nameColorKey = isLocked ? 'far_lock' : 'far';
      }

      desired.set(`mob_name_${mob.id}`, {
        loc: { x: baseLoc.x, y: baseLoc.y + 1.5, z: baseLoc.z },
        text: nameLine,
        scale: isLocked ? 0.42 : inReach ? 0.38 : 0.36,
        color: nameColor,
        colorKey: nameColorKey,
      });

      // Visual 8-segment ASCII Pixel HP Bar (`y + 1.26`) — uses crisp ASCII `#`/`.` guaranteed
      // to render razor-sharp in `pixel_font.ttf` (`default8.png`) on every Bedrock client!
      if (mob.hostile && mob.maxHp > 0) {
        const ratio = Math.max(0, Math.min(1, mob.hp / mob.maxHp));
        const segments = 8;
        const filled = mob.hp > 0 ? Math.max(1, Math.round(ratio * segments)) : 0;
        const bar = `${'#'.repeat(filled)}${'.'.repeat(segments - filled)}`;
        const shieldStr = mob.shield && mob.shield > 0 ? ` +${mob.shield}` : '';
        const hpColor: RgbaColor =
          ratio > 0.6
            ? { red: 0.32, green: 0.96, blue: 0.42, alpha: 1 }
            : ratio > 0.3
              ? { red: 1.0, green: 0.84, blue: 0.22, alpha: 1 }
              : { red: 1.0, green: 0.26, blue: 0.26, alpha: 1 };
        const hpKey = ratio > 0.6 ? 'hp_hi' : ratio > 0.3 ? 'hp_mid' : 'hp_lo';
        desired.set(`mob_hp_${mob.id}`, {
          loc: { x: baseLoc.x, y: baseLoc.y + 1.26, z: baseLoc.z },
          text: `[${bar}] ${mob.hp}/${mob.maxHp}${shieldStr}`,
          scale: isLocked ? 0.4 : inReach ? 0.36 : 0.34,
          color: hpColor,
          colorKey: hpKey,
        });
      }
    }

    // 2. Walkable Floor Tile Guide around the hero (`8` neighbor tiles, highlighting facing tile!)
    const yaw = player.getRotation().y;
    const facingDir = quantizeInputToDirection8({ x: 0, y: 1 }, yaw, 0.1);
    const tileMap = new Map<string, number>();
    for (const tile of snap.tiles) {
      if (
        Math.abs(tile.pos.x - heroPos.x) <= 1 &&
        Math.abs(tile.pos.y - heroPos.y) <= 1
      ) {
        tileMap.set(`${tile.pos.x},${tile.pos.y}`, tile.terrain);
      }
    }
    const isTerrainPassable = (tr: number | undefined): boolean =>
      tr !== undefined && (getTerrainFlags(tr) & TERRAIN_FLAGS.PASSABLE) !== 0;

    for (const dir of DIRECTION8_LIST) {
      const delta = DIRECTION8_DELTAS[dir];
      const tx = heroPos.x + delta.x;
      const ty = heroPos.y + delta.y;
      const terrain = tileMap.get(`${tx},${ty}`);
      if (terrain === undefined) continue;

      // Mirror diagonal solid-corner check so the guide NEVER suggests a blocked diagonal crack!
      if (delta.x !== 0 && delta.y !== 0) {
        const sideA = tileMap.get(`${heroPos.x + delta.x},${heroPos.y}`);
        const sideB = tileMap.get(`${heroPos.x},${heroPos.y + delta.y}`);
        if (!isTerrainPassable(sideA) && !isTerrainPassable(sideB)) continue;
      }

      const mobHere = snap.mobs.find((m) => m.pos.x === tx && m.pos.y === ty);
      const heapHere = snap.heaps.find((h) => h.pos.x === tx && h.pos.y === ty && h.count > 0);
      const isFacing = dir === facingDir;
      const center = tileToWorldCenter(origin, tx, ty);

      if (mobHere && mobHere.hostile) {
        if (isFacing) {
          desired.set(`step_${dir}`, {
            loc: { x: center.x, y: center.y + 0.28, z: center.z },
            text: state.locale === 'es' ? '[W] Atacar' : '[W] Attack',
            scale: 0.36,
            color: { red: 1.0, green: 0.35, blue: 0.3, alpha: 1 },
            colorKey: 'step_atk',
          });
        }
        continue;
      }

      const isDoor =
        terrain === TERRAIN_IDS.DOOR ||
        terrain === TERRAIN_IDS.OPEN_DOOR ||
        terrain === TERRAIN_IDS.LOCKED_DOOR ||
        terrain === TERRAIN_IDS.CRYSTAL_DOOR;
      const isStairsDown =
        terrain === TERRAIN_IDS.EXIT ||
        terrain === TERRAIN_IDS.UNLOCKED_EXIT ||
        terrain === TERRAIN_IDS.LOCKED_EXIT;
      const isChasm = terrain === TERRAIN_IDS.CHASM;
      const canStep = isTerrainPassable(terrain) || isDoor || isChasm;

      if (!canStep) continue;

      if (isFacing) {
        let label: string;
        let col: RgbaColor;
        let ck: string;
        if (isStairsDown) {
          label = state.locale === 'es' ? '[W] Escaleras' : '[W] Stairs';
          col = { red: 1.0, green: 0.88, blue: 0.32, alpha: 1 };
          ck = 'step_stairs';
        } else if (isDoor) {
          label =
            terrain === TERRAIN_IDS.LOCKED_DOOR || terrain === TERRAIN_IDS.CRYSTAL_DOOR
              ? state.locale === 'es'
                ? '[!] Puerta Cerrada'
                : '[!] Locked Door'
              : state.locale === 'es'
                ? '[W] Puerta'
                : '[W] Door';
          col = { red: 1.0, green: 0.78, blue: 0.38, alpha: 1 };
          ck = 'step_door';
        } else if (isChasm) {
          label = state.locale === 'es' ? '[!] Abismo' : '[!] Chasm';
          col = { red: 1.0, green: 0.45, blue: 0.45, alpha: 1 };
          ck = 'step_chasm';
        } else if (heapHere) {
          label = state.locale === 'es' ? '[W] Objeto' : '[W] Item';
          col = { red: 1.0, green: 0.92, blue: 0.45, alpha: 1 };
          ck = 'step_item';
        } else {
          label = state.locale === 'es' ? '[W] Avanzar' : '[W] Step';
          col = { red: 0.35, green: 1.0, blue: 0.62, alpha: 1 };
          ck = 'step_walk';
        }
        desired.set(`step_${dir}`, {
          loc: { x: center.x, y: center.y + 0.32, z: center.z },
          text: label,
          scale: 0.36,
          color: col,
          colorKey: ck,
        });
      } else if (!isChasm) {
        // Crisp ASCII floor pip on other adjacent walkable tiles so every valid step is unmistakable!
        desired.set(`step_${dir}`, {
          loc: { x: center.x, y: center.y + 0.24, z: center.z },
          text: '[+]',
          scale: 0.28,
          color: heapHere
            ? { red: 1.0, green: 0.88, blue: 0.35, alpha: 1 }
            : { red: 0.32, green: 0.88, blue: 0.56, alpha: 1 },
          colorKey: heapHere ? 'pip_item' : 'pip_walk',
        });
      }
    }

    // Reconcile smoothly in-place (ZERO flicker!)
    for (const [key, entry] of Array.from(state.overlays.entries())) {
      if (!desired.has(key)) {
        try {
          mgr.removeText(entry.prim);
        } catch {
          // ignore
        }
        state.overlays.delete(key);
      }
    }

    for (const [key, spec] of desired.entries()) {
      const existing = state.overlays.get(key);
      if (existing) {
        if (
          Math.abs(existing.loc.x - spec.loc.x) > 0.01 ||
          Math.abs(existing.loc.y - spec.loc.y) > 0.01 ||
          Math.abs(existing.loc.z - spec.loc.z) > 0.01
        ) {
          existing.prim.setLocation(spec.loc);
          existing.loc = { ...spec.loc };
        }
        if (existing.text !== spec.text) {
          existing.prim.setText(spec.text);
          existing.text = spec.text;
        }
        if (existing.colorKey !== spec.colorKey) {
          existing.prim.color = spec.color;
          existing.colorKey = spec.colorKey;
        }
        if (existing.scale !== spec.scale) {
          existing.prim.scale = spec.scale;
          existing.scale = spec.scale;
        }
        continue;
      }

      if (mgr.getShapes().length >= mgr.maxShapes - 60) continue;
      try {
        const prim = this.runtime.factories.createTextPrimitive(spec.loc, spec.text);
        prim.useRotation = false;
        prim.depthTest = true;
        prim.scale = spec.scale;
        prim.color = spec.color;
        prim.backgroundColorOverride = { red: 0, green: 0, blue: 0, alpha: 0 };
        prim.visibleTo = [player];
        mgr.addText(prim, dim);
        state.overlays.set(key, {
          prim,
          text: spec.text,
          colorKey: spec.colorKey,
          scale: spec.scale,
          loc: { ...spec.loc },
        });
      } catch {
        // ignore if primitive quota hit
      }
    }
  }

  private persistRun(playerId: string, session: SpdGameSession): void {
    try {
      const json = session.serialize();
      // Bedrock dynamic property string max is 32,767 chars; guard safely
      if (json.length <= 32_000) {
        this.runtime.world.setDynamicProperty?.(`${SAVE_PROP_PREFIX}${playerId}`, json);
      }
    } catch {
      // ignore if dynamic property quota exceeded
    }
  }

  private loadSavedRun(playerId: string): string | null {
    try {
      const val = this.runtime.world.getDynamicProperty?.(`${SAVE_PROP_PREFIX}${playerId}`);
      return typeof val === 'string' && val.length > 0 ? val : null;
    } catch {
      return null;
    }
  }

  private clearSavedRun(playerId: string): void {
    try {
      this.runtime.world.setDynamicProperty?.(`${SAVE_PROP_PREFIX}${playerId}`, undefined);
    } catch {
      // ignore
    }
  }

  private saveLocale(playerId: string, locale: LocaleCode): void {
    try {
      this.runtime.world.setDynamicProperty?.(`${LOCALE_PROP_PREFIX}${playerId}`, locale);
    } catch {
      // ignore
    }
  }

  private loadSavedLocale(playerId: string): LocaleCode | null {
    try {
      const val = this.runtime.world.getDynamicProperty?.(`${LOCALE_PROP_PREFIX}${playerId}`);
      return typeof val === 'string' && isLocaleCode(val) ? val : null;
    } catch {
      return null;
    }
  }
}
