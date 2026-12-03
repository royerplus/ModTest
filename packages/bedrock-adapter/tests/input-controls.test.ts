import { describe, expect, it } from 'bun:test';
import {
  ENTITY_IDS,
  ENTITY_PROPERTY_IDS,
  SOUND_IDS,
  SPATIAL_CONSTANTS,
  tileToWorldCenter,
  type GridPos,
  type PlayerCommand,
} from '@spd/shared';
import {
  AudioDirector,
  EntitySyncManager,
  INPUT_PERMISSION_CATEGORY,
  InputController,
  type InputShortcutAction,
  createMockBedrockRuntime,
} from '../src/index.ts';

describe('M4 F19 — InputController (8-Dir Movement & Double-Click Enemies)', () => {
  it('reads 8-directional stick/WASD diagonals and interpolates hero across 4 ticks', () => {
    const { runtime, system, player } = createMockBedrockRuntime();
    const origin = SPATIAL_CONSTANTS.ARENA_A_ORIGIN;
    const entitySync = new EntitySyncManager(runtime);
    const audio = new AudioDirector(runtime);

    const commands: PlayerCommand[] = [];
    const input = new InputController(runtime, entitySync, audio, {
      isInputBlocked: () => false,
      isModalOpen: () => false,
      getArenaOrigin: () => origin,
      getHeroTile: () => ({ x: 5, y: 5 }),
      getMobTile: () => null,
      getMeleeReach: () => 1,
      onCommand: (_p, cmd) => commands.push(cmd),
      onShortcut: () => {},
    });

    input.configureDungeonPermissions(player);
    expect(player.inputPermissions.isPermissionCategoryEnabled(INPUT_PERMISSION_CATEGORY.Movement)).toBe(false);
    expect(player.inputPermissions.isPermissionCategoryEnabled(INPUT_PERMISSION_CATEGORY.Camera)).toBe(true);

    // Facing North (180°): W+D (x=-1, y=+1) -> diagonal NE!
    player.setRotation({ x: 0, y: 180 });
    player.inputInfo.setMovementVector({ x: -1, y: 1 });
    input.tickPlayer(player);
    expect(commands).toEqual([{ type: 'step', dir: 'NE' }]);

    // Inside deadzone (0.2) -> ignored after cooldown
    system.tickMany(5);
    player.inputInfo.setMovementVector({ x: 0.1, y: 0.15 });
    input.tickPlayer(player);
    expect(commands.length).toBe(1);

    // Smooth 4-tick hero step interpolation from (5,5) to (6,4)
    input.beginHeroStep(player, origin, { x: 5, y: 5 }, { x: 6, y: 4 }, 4);
    expect(input.isStepping(player.id)).toBe(true);
    input.tickPlayer(player);
    input.tickPlayer(player);
    const mid = player.location;
    const target = tileToWorldCenter(origin, 6, 4);
    expect(mid.x).toBeGreaterThan(tileToWorldCenter(origin, 5, 5).x);
    expect(mid.x).toBeLessThan(target.x);
    input.tickPlayer(player);
    input.tickPlayer(player);
    expect(input.isStepping(player.id)).toBe(false);
    expect(player.location).toEqual(target);
  });

  it('implements double-click enemy lock + reticle + attack (melee/diagonal) vs approach (distant)', () => {
    const { runtime, system, player } = createMockBedrockRuntime();
    const origin = SPATIAL_CONSTANTS.ARENA_A_ORIGIN;
    const entitySync = new EntitySyncManager(runtime);
    const audio = new AudioDirector(runtime);

    const commands: PlayerCommand[] = [];
    const shortcuts: InputShortcutAction[] = [];
    let mobTile: GridPos = { x: 6, y: 4 }; // diagonal 1 tile from hero (5,5)

    const input = new InputController(runtime, entitySync, audio, {
      isInputBlocked: () => false,
      isModalOpen: () => false,
      getArenaOrigin: () => origin,
      getHeroTile: () => ({ x: 5, y: 5 }),
      getMobTile: () => mobTile,
      getMeleeReach: () => 1,
      onCommand: (_p, cmd) => commands.push(cmd),
      onShortcut: (_p, act) => shortcuts.push(act),
    });

    const heroPos = tileToWorldCenter(origin, 5, 5);
    player.teleport(heroPos, { checkForBlocks: false });

    const ratEnt = entitySync.spawnOrUpdateMob(
      origin,
      {
        id: 'rat_1',
        entityTypeId: ENTITY_IDS.RAT,
        nameKey: 'actors.mobs.rat.name',
        pos: mobTile,
        hp: 8,
        maxHp: 8,
        anim: 'idle',
        aiState: 'wandering',
        inFov: true,
        hostile: true,
        buffs: [],
      },
      [player],
    );

    // Aim at diagonal rat
    player.lookAt({ x: ratEnt.location.x, y: ratEnt.location.y + 0.85, z: ratEnt.location.z });

    // 1st left-click -> lock target + spawn reticle + play spd.click (NO attack yet!)
    input.handleSwingStart(player);
    expect(input.getLockedMobId(player.id)).toBe('rat_1');
    expect(commands.length).toBe(0);
    expect(player.soundHistory.at(-1)?.soundEventId).toBe(SOUND_IDS.CLICK);
    expect(ratEnt.getProperty(ENTITY_PROPERTY_IDS.HOVERED)).toBe(true);

    // 2nd left-click 3 ticks later (within 8-tick / 400ms window) -> diagonal melee ATTACK!
    system.tickMany(3);
    input.handleSwingStart(player);
    expect(commands).toEqual([{ type: 'attack_mob', mobId: 'rat_1' }]);

    // Distant mob (3 tiles away): double-click dispatches APPROACH!
    mobTile = { x: 8, y: 5 };
    ratEnt.teleport(tileToWorldCenter(origin, 8, 5), { checkForBlocks: false });
    player.lookAt({ x: ratEnt.location.x, y: ratEnt.location.y + 0.85, z: ratEnt.location.z });
    system.tickMany(10);
    input.handleSwingStart(player); // 1st click lock
    system.tickMany(2);
    input.handleSwingStart(player); // 2nd click approach
    expect(commands.at(-1)).toEqual({ type: 'approach_mob', mobId: 'rat_1' });

    // Right-click on desktop inspects mob; Touch tap falls back to lock/attack
    player.inputInfo.lastInputModeUsed = 'KeyboardAndMouse';
    input.handleInteractWithEntity(player, ratEnt);
    expect(commands.at(-1)).toEqual({ type: 'inspect_mob', mobId: 'rat_1' });

    // Sneak = wait / double-tap rest; Jump double-tap = search; Hotbar 1-6 + 7/8/9
    input.handleButtonInput(player, 'Sneak', 'Pressed');
    expect(commands.at(-1)).toEqual({ type: 'wait', rest: false });
    system.tickMany(2);
    input.handleButtonInput(player, 'Sneak', 'Pressed');
    expect(commands.at(-1)).toEqual({ type: 'wait', rest: true });

    input.handleButtonInput(player, 'Jump', 'Pressed');
    system.tickMany(2);
    input.handleButtonInput(player, 'Jump', 'Pressed');
    expect(commands.at(-1)).toEqual({ type: 'search' });

    input.handleHotbarSlotChange(player, 0);
    expect(commands.at(-1)?.type).toBe('use_quickslot');
    input.handleHotbarSlotChange(player, 6);
    input.handleHotbarSlotChange(player, 7);
    input.handleHotbarSlotChange(player, 8);
    expect(shortcuts).toEqual(['open_bag', 'open_hero', 'open_menu']);
  });
});
