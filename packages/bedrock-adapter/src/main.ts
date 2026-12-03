/**
 * Shattered Pixel Dungeon v4.0.3 (GPLv3) — Bedrock `1.26.60.5` Live Entry Point.
 *
 * Bundled via `esbuild` into `packs/behavior_pack/scripts/main.js` (ZERO experimental toggles,
 * `@minecraft/server@2.11.0`, `@minecraft/server-ui@2.3.0`, ZERO `@minecraft/server-graphics`).
 *
 * Boots `GameRuntimeController` for real gameplay AND preserves automated headless BDS
 * verification (`scriptevent spd:probe_smoke`) + live playtest helper scriptevents:
 *   /scriptevent spd:lobby    — Return to pitch-black void Title Screen
 *   /scriptevent spd:bag      — Open World-Space 2D WndBag
 *   /scriptevent spd:hero     — Open World-Space 2D WndHero
 *   /scriptevent spd:menu     — Open World-Space 2D WndGame
 *   /scriptevent spd:quickbar — Open World-Space 2D WndQuickBar (Touch/Mouse)
 *   /scriptevent spd:lang es|en|pt|fr — Live hot-swap language
 */

import {
  BlockPermutation,
  CatmullRomSpline,
  Player,
  TextPrimitive,
  system,
  world,
} from '@minecraft/server';
import {
  AVAILABLE_LOCALES,
  BLOCK_IDS,
  CAMERA_PRESET_IDS,
  ENTITY_IDS,
  ENTITY_PROPERTY_IDS,
  FOG_IDS,
  HERO_CLASS_IDS,
  MUSIC_IDS,
  PARTICLE_IDS,
  SOUND_IDS,
  isLocaleCode,
  t,
  type HeroClassId,
} from '@spd/shared';
import { SpdGameSession } from '@spd/spd-core';
import { createLiveBedrockRuntime } from './runtime/live-runtime.ts';
import { GameRuntimeController } from './session/game-runtime-controller.ts';

const PROBE_PREFIX = '[SPD_PROBE]';
let smokeRunning = false;

function logProbe(tag: string, payload: Record<string, unknown>): void {
  console.warn(`${PROBE_PREFIX}[${tag}] ${JSON.stringify(payload)}`);
}

const liveRuntime = createLiveBedrockRuntime();
const controller = new GameRuntimeController(liveRuntime);
controller.attachWorldEvents();

function runBootSelfCheck(): void {
  const localeSamples: Record<string, string> = {};
  for (const loc of AVAILABLE_LOCALES) {
    localeSamples[loc] = t('scenes.titlescene.enter', undefined, loc);
  }

  let soundDefsLoaded = 0;
  let musicDefsLoaded = 0;
  let soundRegistryError: string | null = null;
  try {
    const allDefs = world.soundDefinitionRegistry.getDefinitions();
    soundDefsLoaded = allDefs.length;
    const musicDefs = world.soundDefinitionRegistry.getDefinitions({
      tags: { kind: ['music'] },
    });
    musicDefsLoaded = musicDefs.length;
  } catch (err) {
    soundRegistryError = err instanceof Error ? err.message : String(err);
  }

  let splineOk = false;
  try {
    const spline = new CatmullRomSpline();
    spline.controlPoints = [
      { x: 0, y: 100, z: 0 },
      { x: 1, y: 101, z: 1 },
      { x: 2, y: 102, z: 2 },
    ];
    splineOk = spline.controlPoints.length === 3;
  } catch {
    splineOk = false;
  }

  // Verify SpdGameSession initializes cleanly inside live Bedrock QuickJS
  let coreSessionOk = false;
  try {
    const probeSession = new SpdGameSession({ heroClass: 'warrior', seed: 12345, locale: 'es' });
    const snap = probeSession.getSnapshot();
    coreSessionOk = snap.depth === 1 && snap.width > 0 && snap.tiles.length > 0;
  } catch {
    coreSessionOk = false;
  }

  logProbe('BOOT', {
    mode: 'GAME_RUNTIME_M4',
    blockIds: Object.keys(BLOCK_IDS).length,
    entityIds: Object.keys(ENTITY_IDS).length,
    soundIds: Object.keys(SOUND_IDS).length,
    musicIds: Object.keys(MUSIC_IDS).length,
    fogIds: Object.keys(FOG_IDS).length,
    particleIds: Object.keys(PARTICLE_IDS).length,
    heroClasses: HERO_CLASS_IDS.length,
    cinematicPreset: CAMERA_PRESET_IDS.CINEMATIC,
    maxShapes: world.primitiveShapesManager.maxShapes,
    splineOk,
    coreSessionOk,
    soundDefsLoaded,
    musicDefsLoaded,
    soundRegistryError,
    localeSamples,
  });
}

function runHeadlessSmokeTest(): void {
  if (smokeRunning) return;
  smokeRunning = true;

  const dim = world.getDimension('overworld');
  const baseX = 0;
  const baseY = 100;
  const baseZ = 0;

  try {
    dim.runCommand(
      `tickingarea add ${baseX - 16} ${baseY - 4} ${baseZ - 16} ${baseX + 64} ${baseY + 8} ${baseZ + 32} spd_smoke true`,
    );
  } catch (err) {
    logProbe('SMOKE_WARN', { step: 'tickingarea_add', error: String(err) });
  }

  system.runTimeout(() => {
    const blockIds = Object.values(BLOCK_IDS);
    const entityIds = Object.values(ENTITY_IDS);
    const blockFailures: string[] = [];
    const entityFailures: string[] = [];
    const extraFailures: string[] = [];
    const spawnedIds: string[] = [];

    for (let i = 0; i < blockIds.length; i++) {
      const id = blockIds[i]!;
      try {
        const blk = dim.getBlock({ x: baseX + i * 2, y: baseY, z: baseZ });
        if (!blk) {
          blockFailures.push(`${id}: unloaded`);
          continue;
        }
        blk.setPermutation(BlockPermutation.resolve(id));
      } catch (err) {
        blockFailures.push(`${id}: ${err instanceof Error ? err.message : String(err)}`);
      }
    }

    for (const vis of [0, 1, 2]) {
      try {
        const b = dim.getBlock({ x: baseX + vis, y: baseY, z: baseZ + 2 });
        b?.setPermutation(BlockPermutation.resolve(BLOCK_IDS.SEWER_FLOOR, { 'spd:vis': vis }));
      } catch (err) {
        extraFailures.push(`sewer_floor[vis=${vis}]: ${String(err)}`);
      }
    }
    for (const variant of [0, 1, 2, 3]) {
      try {
        const b1 = dim.getBlock({ x: baseX + variant, y: baseY, z: baseZ + 4 });
        b1?.setPermutation(BlockPermutation.resolve(BLOCK_IDS.STAIRS_DOWN, { 'spd:variant': variant }));
        const b2 = dim.getBlock({ x: baseX + variant, y: baseY, z: baseZ + 6 });
        b2?.setPermutation(BlockPermutation.resolve(BLOCK_IDS.STAIRS_UP, { 'spd:variant': variant }));
      } catch (err) {
        extraFailures.push(`stairs[variant=${variant}]: ${String(err)}`);
      }
    }

    for (let i = 0; i < entityIds.length; i++) {
      const id = entityIds[i]!;
      try {
        const ent = dim.spawnEntity(id, {
          x: baseX + (i % 11) * 2 + 0.5,
          y: baseY + 1,
          z: baseZ + 10 + Math.floor(i / 11) * 3 + 0.5,
        });
        spawnedIds.push(ent.id);
        if (id === ENTITY_IDS.RAT) {
          ent.setProperty(ENTITY_PROPERTY_IDS.ANIM_STATE, 'attack');
          ent.setProperty(ENTITY_PROPERTY_IDS.FLASH_STATE, 'hit');
        }
        if (id === ENTITY_IDS.DOOR_ENTITY) {
          ent.triggerEvent('spd:open_door');
          ent.setProperty(ENTITY_PROPERTY_IDS.DOOR_OPEN, true);
        }
        if (id === ENTITY_IDS.UI_ICON) {
          ent.setProperty(ENTITY_PROPERTY_IDS.VARIANT, 1);
          ent.setProperty(ENTITY_PROPERTY_IDS.ICON_U, 2);
          ent.setProperty(ENTITY_PROPERTY_IDS.ICON_V, 3);
        }
      } catch (err) {
        entityFailures.push(`${id}: ${err instanceof Error ? err.message : String(err)}`);
      }
    }

    let textPrimitiveOk = false;
    try {
      const tp = new TextPrimitive(
        { x: baseX + 0.5, y: baseY + 2.5, z: baseZ + 0.5 },
        '§aSPD M4 RUNTIME OK',
      );
      tp.useRotation = false;
      tp.depthTest = true;
      world.primitiveShapesManager.addText(tp, dim);
      const countAfterAdd = world.primitiveShapesManager.getShapes().length;
      world.primitiveShapesManager.removeText(tp);
      textPrimitiveOk = countAfterAdd >= 1;
    } catch (err) {
      extraFailures.push(`TextPrimitive: ${String(err)}`);
    }

    // Verify full 6-class SpdGameSession + BlockMapper live execution in BDS QuickJS
    let sessionRoundTripOk = false;
    try {
      for (const cls of HERO_CLASS_IDS) {
        const s = new SpdGameSession({ heroClass: cls, seed: 777, locale: 'es' });
        s.dispatch({ type: 'wait' });
        const serialized = s.serialize();
        const restored = SpdGameSession.deserialize(serialized);
        if (restored.getSnapshot().hero.heroClass !== cls) {
          throw new Error(`class mismatch for ${cls}`);
        }
      }
      sessionRoundTripOk = true;
    } catch (err) {
      extraFailures.push(`SpdGameSession: ${String(err)}`);
    }

    let soundDefsCount = 0;
    let musicDefsCount = 0;
    try {
      soundDefsCount = world.soundDefinitionRegistry.getDefinitions().length;
      musicDefsCount = world.soundDefinitionRegistry.getDefinitions({
        tags: { kind: ['music'] },
      }).length;
    } catch (err) {
      extraFailures.push(`soundDefinitionRegistry: ${String(err)}`);
    }

    system.runTimeout(() => {
      for (const eid of spawnedIds) {
        try {
          const e = world.getEntity(eid);
          if (e && e.isValid) e.remove();
        } catch {
          // ignore
        }
      }
      try {
        dim.runCommand('tickingarea remove spd_smoke');
      } catch {
        // ignore
      }

      const ok =
        blockFailures.length === 0 &&
        entityFailures.length === 0 &&
        extraFailures.length === 0 &&
        textPrimitiveOk &&
        sessionRoundTripOk &&
        soundDefsCount >= 101 &&
        musicDefsCount === 31;

      logProbe('SMOKE_RESULT', {
        ok,
        blocksOk: blockIds.length - blockFailures.length,
        blocksTotal: blockIds.length,
        entitiesOk: entityIds.length - entityFailures.length,
        entitiesTotal: entityIds.length,
        textPrimitiveOk,
        sessionRoundTripOk,
        soundDefsCount,
        musicDefsCount,
        blockFailures,
        entityFailures,
        extraFailures,
      });
      smokeRunning = false;
    }, 4);
  }, 10);
}

function resolveCommandPlayer(sourceEntity: unknown): Player | null {
  if (sourceEntity instanceof Player) return sourceEntity;
  const all = world.getAllPlayers();
  return all.length > 0 ? all[0]! : null;
}

system.afterEvents.scriptEventReceive.subscribe((ev) => {
  const id = ev.id.toLowerCase();
  if (id === 'spd:probe_smoke') {
    runHeadlessSmokeTest();
    return;
  }

  const player = resolveCommandPlayer(ev.sourceEntity);
  if (!player) return;
  const adaptedPlayer = player as unknown as Parameters<typeof controller.enterLobby>[0];

  if (id === 'spd:lobby') {
    void controller.enterLobby(adaptedPlayer);
  } else if (id === 'spd:heroselect') {
    controller.showLobbyHeroSelect(adaptedPlayer);
  } else if (id === 'spd:langs') {
    controller.showLobbyLanguageSelector(adaptedPlayer);
  } else if (id === 'spd:about') {
    controller.showLobbyAbout(adaptedPlayer);
  } else if (id === 'spd:start') {
    const raw = ev.message.trim().toLowerCase() as HeroClassId;
    const heroClass: HeroClassId = (HERO_CLASS_IDS as readonly string[]).includes(raw)
      ? raw
      : 'warrior';
    void controller.startNewRun(adaptedPlayer, heroClass);
  } else if (id === 'spd:bag') {
    controller.handleShortcut(adaptedPlayer, 'open_bag');
  } else if (id === 'spd:hero') {
    controller.handleShortcut(adaptedPlayer, 'open_hero');
  } else if (id === 'spd:menu') {
    controller.handleShortcut(adaptedPlayer, 'open_menu');
  } else if (id === 'spd:quickbar') {
    controller.handleShortcut(adaptedPlayer, 'open_quickbar');
  } else if (id === 'spd:lang') {
    const next = ev.message.trim().toLowerCase();
    if (isLocaleCode(next)) {
      controller.setPlayerLocale(adaptedPlayer, next);
    }
  } else if (id === 'spd:qa_ping') {
    logProbe('PONG', {
      version: '0.3.0',
      tick: system.currentTick,
      mode: controller.getPlayerMode(adaptedPlayer.id),
      player: player.name,
    });
  } else if (id === 'spd:qa_hud_mut') {
    // Live QA Checkpoint 4: mutates hero HP/EXP/LVL/Gold/Shield/Keys/Buff to verify EVERY HUD number updates live!
    const session = controller.getPlayerSession(adaptedPlayer.id);
    if (session) {
      session.hero.level = 2;
      session.hero.maxHp = 25;
      session.hero.hp = 11;
      session.hero.exp = 6;
      session.hero.shield = 4;
      session.hero.belongings.gold = 45;
      session.hero.belongings.keys.iron = 1;
      session.hero.hunger.level = 320;
      controller.dispatchCommand(adaptedPlayer, { type: 'wait', rest: false });
      const hud = session.getHudSnapshot();
      logProbe('HUD_MUT', {
        hp: hud.hp,
        maxHp: hud.maxHp,
        exp: hud.exp,
        maxExp: hud.maxExp,
        level: hud.level,
        gold: hud.gold,
        shield: hud.shield,
        keys: hud.keys.iron,
      });
    }
  } else if (id === 'spd:qa_combat') {
    // Live QA Checkpoints 5–7: `lock` (reticle + reach + HP bar), `hit` (damage enemy), `hurt` (hero hit + water — verify ZERO camera particles!)
    const modeArg = ev.message.trim().toLowerCase();
    const session = controller.getPlayerSession(adaptedPlayer.id);
    if (session) {
      const origin = controller.arena.getActiveOrigin();
      if (modeArg === 'hurt') {
        const snap = session.getSnapshot();
        controller.popups.spawnFloatingText(origin, {
          pos: snap.hero.pos,
          text: '-4',
          color: 'negative',
          iconId: 0,
          viewerPos: player.location,
          players: [adaptedPlayer],
        });
        controller.popups.spawnEffectParticle(origin, snap.hero.pos, PARTICLE_IDS.BLOOD_BURST, undefined, player.location);
        controller.popups.spawnEffectParticle(origin, snap.hero.pos, PARTICLE_IDS.WATER_SPLASH, undefined, player.location);
        logProbe('QA_HURT', { heroPos: snap.hero.pos, shapes: world.primitiveShapesManager.getShapes().length });
        return;
      }

      const snap = session.getSnapshot();
      const mob = snap.mobs.find((m) => m.hostile && m.maxHp >= 8) ?? snap.mobs.find((m) => m.hostile);
      if (mob) {
        const floor = session.dungeon.currentFloor;
        const lvl = floor.level;
        const dirs = [
          [0, 1],
          [0, -1],
          [1, 0],
          [-1, 0],
        ] as const;
        for (const [dx, dy] of dirs) {
          const nx = mob.pos.x + dx;
          const ny = mob.pos.y + dy;
          if (!lvl.inBounds(nx, ny)) continue;
          const cell = lvl.cellIndex(nx, ny);
          const tr = lvl.getTerrain(cell);
          if (tr === 1 || tr === 2 || tr === 14 || tr === 29) {
            session.hero.pos = cell;
            controller.dispatchCommand(adaptedPlayer, { type: 'wait', rest: false });
            const hWorld = { x: origin.x + nx * 2 + 1, y: origin.y, z: origin.z + ny * 2 + 1 };
            const mWorld = { x: origin.x + mob.pos.x * 2 + 1, y: origin.y, z: origin.z + mob.pos.y * 2 + 1 };
            const yaw = (Math.atan2(-(mWorld.x - hWorld.x), mWorld.z - hWorld.z) * 180) / Math.PI;
            player.teleport(hWorld, { dimension: player.dimension, rotation: { x: 8, y: yaw } });
            if (modeArg === 'lock') {
              const mobEnt = controller.entitySync.getMobEntity(mob.id);
              if (mobEnt) {
                controller.input.handleEntityHit(adaptedPlayer, mobEnt);
              }
            } else if (modeArg === 'hit') {
              controller.dispatchCommand(adaptedPlayer, { type: 'attack_mob', mobId: mob.id });
            }
            logProbe('QA_COMBAT', { mode: modeArg || 'pos', mobId: mob.id, hp: mob.hp, maxHp: mob.maxHp });
            break;
          }
        }
      }
    }
  } else if (id === 'spd:qa_gold') {
    // Live QA Checkpoint 8: places hero next to a real dungeon heap (preferring gold) and steps onto it!
    const session = controller.getPlayerSession(adaptedPlayer.id);
    if (session) {
      const origin = controller.arena.getActiveOrigin();
      const snap = session.getSnapshot();
      const floor = session.dungeon.currentFloor;
      const lvl = floor.level;
      const beforeGold = session.hero.belongings.gold;
      const targetHeap =
        snap.heaps.find((h) => h.count > 0 && h.heapType === 'heap' && h.topItemSpriteId === 'gold') ??
        snap.heaps.find((h) => h.count > 0 && h.heapType === 'heap');
      if (targetHeap) {
        const dirs: ReadonlyArray<{ stepDir: 'S' | 'N' | 'E' | 'W'; dx: number; dy: number }> = [
          { stepDir: 'N', dx: 0, dy: 1 },
          { stepDir: 'S', dx: 0, dy: -1 },
          { stepDir: 'W', dx: 1, dy: 0 },
          { stepDir: 'E', dx: -1, dy: 0 },
        ];
        for (const d of dirs) {
          const hx = targetHeap.pos.x + d.dx;
          const hy = targetHeap.pos.y + d.dy;
          if (!lvl.inBounds(hx, hy)) continue;
          const cell = lvl.cellIndex(hx, hy);
          const tr = lvl.getTerrain(cell);
          const blockedByMob = snap.mobs.some((m) => m.pos.x === hx && m.pos.y === hy);
          if (!blockedByMob && (tr === 1 || tr === 2 || tr === 14 || tr === 29)) {
            session.hero.pos = cell;
            controller.dispatchCommand(adaptedPlayer, { type: 'wait', rest: false });
            const hWorld = { x: origin.x + hx * 2 + 1, y: origin.y, z: origin.z + hy * 2 + 1 };
            const tWorld = { x: origin.x + targetHeap.pos.x * 2 + 1, y: origin.y, z: origin.z + targetHeap.pos.y * 2 + 1 };
            const yaw = (Math.atan2(-(tWorld.x - hWorld.x), tWorld.z - hWorld.z) * 180) / Math.PI;
            player.teleport(hWorld, { dimension: player.dimension, rotation: { x: 10, y: yaw } });
            if (ev.message.trim().toLowerCase() === 'pickup') {
              controller.dispatchCommand(adaptedPlayer, { type: 'step', dir: d.stepDir });
            }
            const afterGold = session.hero.belongings.gold;
            logProbe('QA_GOLD', {
              mode: ev.message.trim() || 'pos',
              sprite: targetHeap.topItemSpriteId,
              beforeGold,
              afterGold,
              delta: afterGold - beforeGold,
              remainingHeaps: session.getSnapshot().heaps.length,
            });
            break;
          }
        }
      }
    }
  } else if (id === 'spd:qa_audit_ghosts') {
    // Live QA Checkpoint 9: counts EVERY `spd:*` entity in the active arena vs tracked live entities!
    const origin = controller.arena.getActiveOrigin();
    const dim = player.dimension;
    const allInArena = dim
      .getEntities({
        location: { x: origin.x - 4, y: 80, z: origin.z - 4 },
        volume: { x: 112, y: 30, z: 112 },
      })
      .filter((e) => e.typeId.startsWith('spd:'));
    const trackedMobs = controller.entitySync.getTrackedMobCount();
    const trackedHeaps = controller.entitySync.getTrackedHeapCount();
    const doors = allInArena.filter((e) => e.typeId === ENTITY_IDS.DOOR_ENTITY).length;
    const reticles = allInArena.filter((e) => e.typeId === ENTITY_IDS.TARGET_RETICLE).length;
    const uiEnts = allInArena.filter((e) => e.typeId.startsWith('spd:ui_')).length;
    const nonDoorWorld = allInArena.length - doors - reticles - uiEnts;
    const trackedTotal = trackedMobs + trackedHeaps;
    const orphans = Math.max(0, nonDoorWorld - trackedTotal);
    logProbe('GHOST_AUDIT', {
      worldSpdTotal: allInArena.length,
      worldMobsAndHeaps: nonDoorWorld,
      trackedMobs,
      trackedHeaps,
      doors,
      reticles,
      uiEnts,
      orphans,
    });
  }
});

// Emit boot telemetry after 1 tick so BDS finishes loading packs & registries
system.runTimeout(() => {
  runBootSelfCheck();
}, 1);
