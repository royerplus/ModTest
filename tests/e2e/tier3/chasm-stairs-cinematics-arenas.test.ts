/**
 * E2E Tier 3 (Cross-Feature Pairwise): Chasm, Stairs, Cinematics & Ping-Pong Arenas (5 tests).
 */
import { describe, expect, it } from 'bun:test';
import {
  BLOCK_IDS,
  PLAYER_ANIMATION_IDS,
  SOUND_IDS,
  SPATIAL_CONSTANTS,
  TERRAIN_IDS,
  tileToWorldCenter,
} from '../../../packages/shared/src/index.ts';
import {
  ARENA_TICKING_AREA_IDS,
  CHASM_FALL_TICKS,
  GameRuntimeController,
  STAIR_ASCENT_TICKS,
  STAIR_DESCENT_TICKS,
  createMockBedrockRuntime,
  openWindowDescriptor,
} from '../../../packages/bedrock-adapter/src/index.ts';

describe('E2E Tier 3 — Pairwise: Chasm, Stairs, Cinematics & Arenas', () => {
  it('[F04×F14] Recessed stairs_down & vaulted stairs_up render cleanly inside Ping-Pong Arena A', async () => {
    const { runtime, dimension } = createMockBedrockRuntime();
    const ctrl = new GameRuntimeController(runtime);
    await ctrl.arena.prepareArena('A', 12, 12);
    const o = ctrl.arena.getActiveOrigin();
    ctrl.blockMapper.renderFullLevel(o, 2, 1, [
      { pos: { x: 0, y: 0 }, terrain: TERRAIN_IDS.ENTRANCE, vis: 2 },
      { pos: { x: 1, y: 0 }, terrain: TERRAIN_IDS.EXIT, vis: 2 },
    ]);
    expect(dimension.getBlockTypeAt(o.x, 100, o.z)).toBe(BLOCK_IDS.STAIRS_UP);
    expect(dimension.getBlockTypeAt(o.x + 2, 99, o.z)).toBe(BLOCK_IDS.STAIRS_DOWN);
    ctrl.shutdown();
  });

  it('[F18×F14] Stair Descent cinematic coordinates async Arena B build and Ping-Pong swap at peak black', async () => {
    const { runtime, world, system, player } = createMockBedrockRuntime();
    const ctrl = new GameRuntimeController(runtime);
    await ctrl.arena.prepareArena('A', 20, 20);
    const p = ctrl.cinematics.playStairDescent(player, {
      startWorldCenter: tileToWorldCenter(SPATIAL_CONSTANTS.ARENA_A_ORIGIN, 4, 4),
      destWorldCenter: tileToWorldCenter(SPATIAL_CONSTANTS.ARENA_B_ORIGIN, 2, 2),
      onBuildTargetArena: async () => {
        await ctrl.arena.prepareInactiveArena(20, 20);
      },
      onSwapAtBlack: () => {
        ctrl.arena.commitArenaSwap('B');
      },
    });
    await system.tickManyAsync(STAIR_DESCENT_TICKS + 2);
    await p;
    expect(ctrl.arena.getActiveSlot()).toBe('B');
    expect(world.tickingAreaManager.hasTickingArea(ARENA_TICKING_AREA_IDS.A)).toBe(false);
    expect(world.tickingAreaManager.hasTickingArea(ARENA_TICKING_AREA_IDS.B)).toBe(true);
    ctrl.shutdown();
  });

  it('[F18×F14] Stair Ascent swaps Arena B -> Arena A while playing stair_climb animation', async () => {
    const { runtime, system, player } = createMockBedrockRuntime();
    const ctrl = new GameRuntimeController(runtime);
    await ctrl.arena.prepareArena('B', 16, 16);
    ctrl.arena.commitArenaSwap('B');
    const p = ctrl.cinematics.playStairAscent(player, {
      startWorldCenter: tileToWorldCenter(SPATIAL_CONSTANTS.ARENA_B_ORIGIN, 2, 2),
      destWorldCenter: tileToWorldCenter(SPATIAL_CONSTANTS.ARENA_A_ORIGIN, 4, 4),
      onBuildTargetArena: async () => {
        await ctrl.arena.prepareArena('A', 16, 16);
      },
      onSwapAtBlack: () => {
        ctrl.arena.commitArenaSwap('A');
      },
    });
    await system.tickManyAsync(STAIR_ASCENT_TICKS + 2);
    await p;
    expect(ctrl.arena.getActiveSlot()).toBe('A');
    expect(player.playedAnimations.some((a) => a.name === PLAYER_ANIMATION_IDS.STAIR_CLIMB)).toBe(true);
    ctrl.shutdown();
  });

  it('[F21×F18] Chasm WndOptions 0.2s guard transitions directly into 64-tick Chasm Fall cinematic on confirm', async () => {
    const { runtime, system, player } = createMockBedrockRuntime();
    const ctrl = new GameRuntimeController(runtime);
    let fallStarted = false;
    openWindowDescriptor(
      ctrl.ui,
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
        onCommand: (cmd) => {
          if (cmd.type === 'confirm_chasm_jump' && cmd.confirmed) {
            fallStarted = true;
            void ctrl.cinematics.playChasmFall(player, {
              startWorldCenter: tileToWorldCenter(SPATIAL_CONSTANTS.ARENA_A_ORIGIN, 3, 3),
              destWorldCenter: tileToWorldCenter(SPATIAL_CONSTANTS.ARENA_B_ORIGIN, 3, 3),
            });
          }
        },
        onSelectLocale: () => {},
        onOpenWindow: () => {},
      },
    );
    player.lookAt(ctrl.ui.getButtonWorldCenter(player.id, 'confirm')!);
    expect(ctrl.ui.handleLeftClick(player)).toBe(false); // guarded
    system.tickMany(4);
    expect(ctrl.ui.handleLeftClick(player)).toBe(true);
    expect(fallStarted).toBe(true);
    await system.tickManyAsync(CHASM_FALL_TICKS + 2);
    expect(player.soundHistory.some((s) => s.soundEventId === SOUND_IDS.FALLING)).toBe(true);
    ctrl.shutdown();
  });

  it('[F10×F18] Normal chasm landing shakes camera while Feather Fall landing skips shake completely', async () => {
    const { runtime, system, player } = createMockBedrockRuntime();
    const ctrl = new GameRuntimeController(runtime);
    const p1 = ctrl.cinematics.playChasmFall(player, {
      startWorldCenter: tileToWorldCenter(SPATIAL_CONSTANTS.ARENA_A_ORIGIN, 2, 2),
      destWorldCenter: tileToWorldCenter(SPATIAL_CONSTANTS.ARENA_B_ORIGIN, 2, 2),
      featherFall: false,
    });
    await system.tickManyAsync(CHASM_FALL_TICKS);
    await p1;
    const shakesAfterNormal = player.camera.events.filter((e) => e.kind === 'addShake').length;
    expect(shakesAfterNormal).toBeGreaterThanOrEqual(2);

    const p2 = ctrl.cinematics.playChasmFall(player, {
      startWorldCenter: tileToWorldCenter(SPATIAL_CONSTANTS.ARENA_B_ORIGIN, 2, 2),
      destWorldCenter: tileToWorldCenter(SPATIAL_CONSTANTS.ARENA_A_ORIGIN, 2, 2),
      featherFall: true,
    });
    await system.tickManyAsync(CHASM_FALL_TICKS);
    await p2;
    expect(player.camera.events.filter((e) => e.kind === 'addShake').length).toBe(shakesAfterNormal);
    ctrl.shutdown();
  });
});
