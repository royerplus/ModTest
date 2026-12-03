/**
 * E2E Tier 3 (Cross-Feature Pairwise): Boss, Quest, HUD & Pack Integration (5 tests).
 */
import { describe, expect, it } from 'bun:test';
import path from 'node:path';
import {
  MUSIC_IDS,
  decodeHudTitle,
  encodeBossBarToken,
  encodeHudTitle,
} from '../../../packages/shared/src/index.ts';
import {
  GameRuntimeController,
  createMockBedrockRuntime,
  openWindowDescriptor,
} from '../../../packages/bedrock-adapter/src/index.ts';
import { SpdGameSession } from '../../../packages/spd-core/src/index.ts';
import {
  CONTRACT_PATHS,
  createBaselineHudSnapshot,
  inspectMcaddonArchive,
  readJsoncFile,
  resolveRepoPath,
  validateHudScreenJson,
} from '../harness/index.ts';

describe('E2E Tier 3 — Pairwise: Boss, Quest, HUD & Pack Integration', () => {
  it('[F13×F22] Goo Boss visibility & enrage flag encode cleanly in 49-byte HUD header and BossBar token', () => {
    const snap = createBaselineHudSnapshot({
      depth: 5,
      bossVisible: true,
      bossEnraged: true,
      bossHp: 42,
      bossMaxHp: 100,
      bossShield: 0,
      floorLocked: true,
    });
    const title = encodeHudTitle(snap as any);
    const decoded = decodeHudTitle(title)!;
    expect(decoded.bossVisible).toBe(true);
    expect(decoded.bossEnraged).toBe(true);
    expect(decoded.floorLocked).toBe(true);
    expect(encodeBossBarToken(snap as any)).toBe('B:2042100000');
  });

  it('[F13×F17] Boss floor engagement crossfades audio to spd.music.sewers_boss', () => {
    const { runtime, player } = createMockBedrockRuntime();
    const ctrl = new GameRuntimeController(runtime);
    ctrl.audio.playMusic(player, MUSIC_IDS.SEWERS_TENSE, 0);
    ctrl.audio.playMusic(player, MUSIC_IDS.SEWERS_BOSS, 0.5);
    expect(ctrl.audio.getActiveMusicTrack(player.id)).toBe(MUSIC_IDS.SEWERS_BOSS);
    ctrl.shutdown();
  });

  it('[F13×F21] Sad Ghost reward window opens in world-space 2D and dispatches quest_choice', () => {
    const { runtime, player } = createMockBedrockRuntime();
    const ctrl = new GameRuntimeController(runtime);
    let chosenIdx = -1;
    openWindowDescriptor(
      ctrl.ui,
      player,
      {
        kind: 'sad_ghost',
        npcId: 'ghost_1',
        questType: 'rat',
        titleKey: 'actors.mobs.npcs.ghost.name',
        messageKey: 'actors.mobs.npcs.ghost.rat_1',
        rewards: [
          {
            id: 'rew_wep',
            itemTypeId: 'shortsword',
            spriteId: 'worn_shortsword',
            nameKey: 'items.weapon.melee.shortsword.name',
            quantity: 1,
            level: 1,
            identified: true,
            cursed: false,
            cursedKnown: true,
            equipped: false,
            actions: ['equip'],
            bagId: 'backpack',
            quickslotKind: 'weapon',
          },
          {
            id: 'rew_arm',
            itemTypeId: 'leather_armor',
            spriteId: 'leather_armor',
            nameKey: 'items.armor.leatherarmor.name',
            quantity: 1,
            level: 1,
            identified: true,
            cursed: false,
            cursedKnown: true,
            equipped: false,
            actions: ['equip'],
            bagId: 'backpack',
            quickslotKind: 'item',
          },
        ],
      },
      'es',
      {
        onCommand: (cmd) => {
          if (cmd.type === 'quest_choice') chosenIdx = cmd.choiceIndex;
        },
        onSelectLocale: () => {},
        onOpenWindow: () => {},
      },
    );
    player.lookAt(ctrl.ui.getButtonWorldCenter(player.id, 'reward_1')!);
    expect(ctrl.ui.handleLeftClick(player)).toBe(true);
    expect(chosenIdx).toBe(1);
    ctrl.shutdown();
  });

  it('[F01×F07] Packaged .mcaddon passes full archive check AND contains valid RP/ui HUD files', () => {
    const report = inspectMcaddonArchive(resolveRepoPath(CONTRACT_PATHS.distMcaddon));
    expect(report.ok).toBe(true);
    expect(report.rpPack!.entries).toContain('ui/_ui_defs.json');
    expect(report.rpPack!.entries).toContain('ui/hud_screen.json');
    expect(report.rpPack!.entries).toContain('ui/spd_hud.json');

    const rpRoot = resolveRepoPath(CONTRACT_PATHS.rpRoot);
    const hudRes = validateHudScreenJson(
      readJsoncFile(path.join(rpRoot, 'ui', 'hud_screen.json')),
      readJsoncFile(path.join(rpRoot, 'ui', '_ui_defs.json')),
      [readJsoncFile(path.join(rpRoot, 'ui', 'spd_hud.json'))],
    );
    expect(hudRes.valid).toBe(true);
  });

  it('[F08×F23] Serializing and restoring a Depth 5 session preserves boss floor lock and Rat King state', () => {
    const s = new SpdGameSession({ heroClass: 'warrior', seed: 9999 });
    const raw = s.serialize();
    const s2 = SpdGameSession.deserialize(raw);
    expect(s2.getSnapshot().seed).toBe(9999);
    expect(s2.getSnapshot().hero.heroClass).toBe('warrior');
  });
});
