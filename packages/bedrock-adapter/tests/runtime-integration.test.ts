import { describe, expect, it } from 'bun:test';
import {
  DIRECTION8_DELTAS,
  FOG_IDS,
  MUSIC_IDS,
  TERRAIN_IDS,
  decodeHudTitle,
  type Direction8,
} from '@spd/shared';
import { PathFinder } from '@spd/spd-core';
import {
  ARENA_TICKING_AREA_IDS,
  GameRuntimeController,
  LOBBY_TICKING_AREA_ID,
  STAIR_DESCENT_TICKS,
  createMockBedrockRuntime,
} from '../src/index.ts';

describe('M4 F23 — GameRuntimeController End-to-End & Rejoin Recovery', () => {
  it('runs full Lobby -> Language -> HeroSelect -> Sewers play -> Rejoin recovery lifecycle', async () => {
    const { runtime, world, system, player } = createMockBedrockRuntime();
    const ctrl = new GameRuntimeController(runtime);
    ctrl.attachWorldEvents();

    // 1. Initial player spawn -> enters pitch-black void Lobby
    await ctrl.handlePlayerSpawn(player, true);
    expect(ctrl.getPlayerMode(player.id)).toBe('lobby');
    expect(player.fogSettings.getStack()).toEqual([FOG_IDS.TITLE_VOID]);
    expect(ctrl.audio.getActiveMusicTrack(player.id)).toBe(MUSIC_IDS.THEME_1);
    expect(ctrl.ui.getActivePanelId(player.id)).toBe('title_screen');
    expect(world.tickingAreaManager.hasTickingArea(LOBBY_TICKING_AREA_ID)).toBe(true);

    // 2. Left-click Language -> 'en' -> Enter Dungeon -> Select Huntress -> Start Game
    player.lookAt(ctrl.ui.getButtonWorldCenter(player.id, 'language')!);
    world.afterEvents.playerSwingStart.emit({ player, swingSource: 'Attack' });
    expect(ctrl.ui.getActivePanelId(player.id)).toBe('wnd_langs');

    system.tick();
    player.lookAt(ctrl.ui.getButtonWorldCenter(player.id, 'lang_en')!);
    world.afterEvents.playerSwingStart.emit({ player, swingSource: 'Attack' });
    expect(ctrl.getPlayerLocale(player.id)).toBe('en');

    system.tick();
    player.lookAt(ctrl.ui.getButtonWorldCenter(player.id, 'enter_dungeon')!);
    world.afterEvents.playerSwingStart.emit({ player, swingSource: 'Attack' });
    expect(ctrl.ui.getActivePanelId(player.id)).toBe('hero_select');

    system.tick();
    player.lookAt(ctrl.ui.getButtonWorldCenter(player.id, 'hero_huntress')!);
    world.afterEvents.playerSwingStart.emit({ player, swingSource: 'Attack' });

    system.tick();
    player.lookAt(ctrl.ui.getButtonWorldCenter(player.id, 'start_game')!);
    world.afterEvents.playerSwingStart.emit({ player, swingSource: 'Attack' });
    await Promise.resolve();
    await Promise.resolve();

    // Now inside Depth 1 Arena A with Huntress!
    expect(ctrl.getPlayerMode(player.id)).toBe('dungeon');
    const session = ctrl.getPlayerSession(player.id)!;
    expect(session.getSnapshot().hero.heroClass).toBe('huntress');
    expect(session.getSnapshot().depth).toBe(1);
    expect(world.tickingAreaManager.hasTickingArea(ARENA_TICKING_AREA_IDS.A)).toBe(true);
    expect(world.tickingAreaManager.hasTickingArea(LOBBY_TICKING_AREA_ID)).toBe(false);
    expect(ctrl.audio.getActiveMusicTrack(player.id)).toBe(MUSIC_IDS.SEWERS_1);
    expect(decodeHudTitle(player.onScreenDisplay.latestTitle!)?.depth).toBe(1);

    // 3. Wait & search turns advance & persist save dynamically
    const resWait = ctrl.dispatchCommand(player, { type: 'wait' });
    expect(resWait?.ok).toBe(true);
    const resSearch = ctrl.dispatchCommand(player, { type: 'search' });
    expect(resSearch?.ok).toBe(true);

    // Hotbar shortcut 6 opens WndBag
    world.afterEvents.playerHotbarSelectedSlotChange.emit({
      player,
      previousSlotSelected: 0,
      newSlotSelected: 6,
    });
    expect(ctrl.ui.getActivePanelId(player.id)).toBe('wnd_bag_backpack');

    // Sneak closes modal cleanly
    world.afterEvents.playerButtonInput.emit({
      player,
      button: 'Sneak',
      newButtonState: 'Pressed',
    });
    expect(ctrl.ui.hasOpenPanel(player.id)).toBe(false);

    // 4. Disconnect & Rejoin Recovery (`playerLeave` -> `playerSpawn`)
    const turnBeforeLeave = session.getSnapshot().turn;
    ctrl.handlePlayerLeave(player.id);
    expect(ctrl.getPlayerSession(player.id)).toBeNull();
    expect(ctrl.ui.hasOpenPanel(player.id)).toBe(false);

    await ctrl.handlePlayerSpawn(player, true);
    expect(ctrl.getPlayerMode(player.id)).toBe('dungeon');
    const restoredSession = ctrl.getPlayerSession(player.id)!;
    expect(restoredSession.getSnapshot().hero.heroClass).toBe('huntress');
    expect(restoredSession.getSnapshot().turn).toBe(turnBeforeLeave);
    expect(ctrl.getPlayerLocale(player.id)).toBe('en');

    // 5. Walk Huntress step-by-step to Depth 1 EXIT stairs & descend -> 57-tick cinematic + Ping-Pong Arena A -> B!
    const snap1 = restoredSession.getSnapshot();
    const exitTile = snap1.tiles.find((t) => t.terrain === TERRAIN_IDS.EXIT)!;
    const passable = new Uint8Array(snap1.width * snap1.height);
    for (const tile of snap1.tiles) {
      const idx = tile.pos.y * snap1.width + tile.pos.x;
      if (
        tile.terrain !== TERRAIN_IDS.WALL &&
        tile.terrain !== TERRAIN_IDS.WALL_DECO &&
        tile.terrain !== TERRAIN_IDS.CHASM &&
        tile.terrain !== TERRAIN_IDS.BOOKSHELF &&
        tile.terrain !== TERRAIN_IDS.BARRICADE &&
        tile.terrain !== TERRAIN_IDS.LOCKED_DOOR &&
        tile.terrain !== TERRAIN_IDS.CRYSTAL_DOOR &&
        tile.terrain !== TERRAIN_IDS.SECRET_DOOR &&
        tile.terrain !== TERRAIN_IDS.STATUE &&
        tile.terrain !== TERRAIN_IDS.STATUE_SP &&
        tile.terrain !== TERRAIN_IDS.ALCHEMY
      ) {
        passable[idx] = 1;
      }
    }
    const startCell = snap1.hero.pos.y * snap1.width + snap1.hero.pos.x;
    const exitCell = exitTile.pos.y * snap1.width + exitTile.pos.x;
    const route =
      PathFinder.findPath(
        { width: snap1.width, height: snap1.height },
        startCell,
        exitCell,
        passable,
      ) ?? [];
    expect(route.length).toBeGreaterThan(0);

    // Walk step-by-step along dynamic A* route, clearing any wandering Sewers mob in the way
    for (let guard = 0; guard < 180; guard++) {
      const curSnap = restoredSession.getSnapshot();
      const cur = curSnap.hero.pos;
      if (cur.x === exitTile.pos.x && cur.y === exitTile.pos.y) break;

      const stepRoute =
        PathFinder.findPath(
          { width: snap1.width, height: snap1.height },
          cur.y * snap1.width + cur.x,
          exitCell,
          passable,
        ) ?? [];
      expect(stepRoute.length).toBeGreaterThan(0);

      const nextCell = stepRoute[0]!;
      const nx = nextCell % snap1.width;
      const ny = Math.floor(nextCell / snap1.width);
      const blockingMob = curSnap.mobs.find((m) => m.pos.x === nx && m.pos.y === ny && m.hp > 0);
      if (blockingMob) {
        ctrl.dispatchCommand(player, { type: 'attack_mob', mobId: blockingMob.id });
      } else {
        const dx = nx - cur.x;
        const dy = ny - cur.y;
        const dir = (Object.entries(DIRECTION8_DELTAS).find(
          ([, d]) => d.x === dx && d.y === dy,
        )?.[0] ?? 'S') as Direction8;
        ctrl.dispatchCommand(player, { type: 'step', dir });
      }
      system.tickMany(4);
    }

    expect(restoredSession.getSnapshot().hero.pos).toEqual(exitTile.pos);
    expect(ctrl.arena.getActiveSlot()).toBe('A');

    const descRes = ctrl.dispatchCommand(player, { type: 'descend_stairs' });
    expect(descRes?.ok).toBe(true);
    expect(ctrl.cinematics.isPlaying(player.id)).toBe(true);

    await system.tickManyAsync(STAIR_DESCENT_TICKS + 2);
    expect(ctrl.cinematics.isPlaying(player.id)).toBe(false);
    expect(ctrl.arena.getActiveSlot()).toBe('B');
    expect(restoredSession.getSnapshot().depth).toBe(2);
    expect(world.tickingAreaManager.hasTickingArea(ARENA_TICKING_AREA_IDS.B)).toBe(true);
    expect(world.tickingAreaManager.hasTickingArea(ARENA_TICKING_AREA_IDS.A)).toBe(false);

    // Verify clean shutdown leaves zero leaked TextPrimitives or active sounds
    ctrl.shutdown();
    expect(world.primitiveShapesManager.getShapes().length).toBe(0);
    expect(ctrl.audio.getActiveMusicCount()).toBe(0);
  });

  it('never calls world.getDimension() synchronously during early execution boot', () => {
    const { runtime, world } = createMockBedrockRuntime();
    const earlyRuntime = {
      ...runtime,
      world: {
        primitiveShapesManager: world.primitiveShapesManager,
        tickingAreaManager: world.tickingAreaManager,
        afterEvents: world.afterEvents,
        getAllPlayers: () => world.getAllPlayers(),
        getEntity: (id: string) => world.getEntity(id),
        getDimension: () => {
          throw new ReferenceError('Native function [World::getDimension] cannot be used in early execution.');
        },
      },
    };
    const ctrl = new GameRuntimeController(earlyRuntime);
    ctrl.attachWorldEvents();
    ctrl.shutdown();
    expect(true).toBe(true);
  });
});
