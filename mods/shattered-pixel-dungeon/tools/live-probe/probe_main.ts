/**
 * Shattered Pixel Dungeon Bedrock 1.26.60.5 — M1D Live Diagnostic & BDS Smoke Probe.
 *
 * Bundled into `packs/behavior_pack/scripts/main.js` until M4 (`packages/bedrock-adapter/src/main.ts`)
 * takes over. Zero experimental toggles (`@minecraft/server@2.11.0`, `@minecraft/server-ui@2.3.0`).
 *
 * Headless BDS verification command:
 *   scriptevent spd:probe_smoke
 *
 * Live PC / Mobile interactive commands:
 *   /scriptevent spd:probe_help
 *   /scriptevent spd:probe_gallery
 *   /scriptevent spd:probe_input
 *   /scriptevent spd:probe_hud
 *   /scriptevent spd:probe_anim
 *   /scriptevent spd:probe_audio
 *   /scriptevent spd:probe_fog normal|dark|torch|blind|void|clear
 *   /scriptevent spd:probe_lang es|en|pt|fr
 */
import {
  BlockPermutation,
  CatmullRomSpline,
  HudElement,
  MolangVariableMap,
  Player,
  SoundInstance,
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
  FLOATING_TEXT_ICON_IDS,
  FOG_IDS,
  MUSIC_IDS,
  PARTICLE_IDS,
  PLAYER_ANIMATION_IDS,
  SOUND_IDS,
  isLocaleCode,
  quantizeInputToDirection8,
  t,
  type LocaleCode,
} from '../../packages/shared/src/index.ts';

const PROBE_PREFIX = '[SPD_PROBE]';
const activeSounds = new Map<string, SoundInstance>();
const inputTelemetryPlayers = new Set<string>();
const hudHiddenPlayers = new Set<string>();
const swingCounts = new Map<string, number>();
const lastHotbarSlot = new Map<string, number>();
const activeTextPrimitives: TextPrimitive[] = [];
const galleryEntityIds: string[] = [];
let galleryAnimInterval: number | null = null;
let smokeRunning = false;

function logInfo(tag: string, payload: Record<string, unknown>): void {
  console.warn(`${PROBE_PREFIX}[${tag}] ${JSON.stringify(payload)}`);
}

function resolveCommandPlayer(sourceEntity: unknown): Player | null {
  if (sourceEntity instanceof Player) return sourceEntity;
  const players = world.getAllPlayers();
  return players.length > 0 ? players[0]! : null;
}

function clearProbeVisuals(): void {
  while (activeTextPrimitives.length > 0) {
    const prim = activeTextPrimitives.pop();
    if (prim) {
      try {
        world.primitiveShapesManager.removeText(prim);
      } catch {
        // ignore already removed
      }
    }
  }
  if (galleryAnimInterval !== null) {
    system.clearRun(galleryAnimInterval);
    galleryAnimInterval = null;
  }
  const overworld = world.getDimension('overworld');
  while (galleryEntityIds.length > 0) {
    const id = galleryEntityIds.pop();
    if (!id) continue;
    try {
      const ent = world.getEntity(id);
      if (ent && ent.isValid) ent.remove();
    } catch {
      // ignore unloaded
    }
  }
  // Best-effort cleanup if overworld exists
  void overworld;
}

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

  logInfo('BOOT', {
    blockIds: Object.keys(BLOCK_IDS).length,
    entityIds: Object.keys(ENTITY_IDS).length,
    soundIds: Object.keys(SOUND_IDS).length,
    musicIds: Object.keys(MUSIC_IDS).length,
    fogIds: Object.keys(FOG_IDS).length,
    particleIds: Object.keys(PARTICLE_IDS).length,
    cinematicPreset: CAMERA_PRESET_IDS.CINEMATIC,
    maxShapes: world.primitiveShapesManager.maxShapes,
    splineOk,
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
    dim.runCommand(`tickingarea add ${baseX - 16} ${baseY - 4} ${baseZ - 16} ${baseX + 64} ${baseY + 8} ${baseZ + 32} spd_smoke true`);
  } catch (err) {
    logInfo('SMOKE_WARN', { step: 'tickingarea_add', error: String(err) });
  }

  // Wait 10 ticks so chunks inside tickingarea are guaranteed loaded
  system.runTimeout(() => {
    const blockIds = Object.values(BLOCK_IDS);
    const entityIds = Object.values(ENTITY_IDS);
    const blockFailures: string[] = [];
    const entityFailures: string[] = [];
    const extraFailures: string[] = [];
    const spawnedIds: string[] = [];

    // 1. Place all 19 blocks + test key permutations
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

    // Verify spd:vis (0/1/2) on sewer_floor and spd:variant (0..3) on stairs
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

    // 2. Spawn all 33 entities
    let ratEntityId: string | null = null;
    let doorEntityId: string | null = null;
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
          ratEntityId = ent.id;
          ent.setProperty(ENTITY_PROPERTY_IDS.ANIM_STATE, 'attack');
          ent.setProperty(ENTITY_PROPERTY_IDS.FLASH_STATE, 'hit');
        }
        if (id === ENTITY_IDS.DOOR_ENTITY) {
          doorEntityId = ent.id;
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

    // 3. Test TextPrimitive create & remove
    let textPrimitiveOk = false;
    try {
      const tp = new TextPrimitive({ x: baseX + 0.5, y: baseY + 2.5, z: baseZ + 0.5 }, '§aSPD SMOKE OK');
      tp.useRotation = false;
      tp.depthTest = true;
      world.primitiveShapesManager.addText(tp, dim);
      const countAfterAdd = world.primitiveShapesManager.getShapes().length;
      world.primitiveShapesManager.removeText(tp);
      textPrimitiveOk = countAfterAdd >= 1;
    } catch (err) {
      extraFailures.push(`TextPrimitive: ${String(err)}`);
    }

    // 4. Verify next-tick entity property propagation, trigger door close, cleanup, and emit verdict
    system.runTimeout(() => {
      let ratPropPropagated = false;
      let doorEventOk = false;
      try {
        if (ratEntityId) {
          const rat = world.getEntity(ratEntityId);
          if (rat && rat.isValid) {
            ratPropPropagated =
              rat.getProperty(ENTITY_PROPERTY_IDS.ANIM_STATE) === 'attack' &&
              rat.getProperty(ENTITY_PROPERTY_IDS.FLASH_STATE) === 'hit';
          }
        }
        if (doorEntityId) {
          const door = world.getEntity(doorEntityId);
          if (door && door.isValid) {
            door.triggerEvent('spd:close_door');
            door.setProperty(ENTITY_PROPERTY_IDS.DOOR_OPEN, false);
            doorEventOk = true;
          }
        }
      } catch (err) {
        extraFailures.push(`nextTickCheck: ${String(err)}`);
      }

      // Cleanup spawned smoke entities & tickingarea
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

      const soundDefsCount = world.soundDefinitionRegistry.getDefinitions().length;
      const musicDefsCount = world.soundDefinitionRegistry.getDefinitions({ tags: { kind: ['music'] } }).length;
      const ok =
        blockFailures.length === 0 &&
        entityFailures.length === 0 &&
        extraFailures.length === 0 &&
        textPrimitiveOk &&
        ratPropPropagated &&
        doorEventOk &&
        soundDefsCount >= 102 &&
        musicDefsCount === 31;

      logInfo('SMOKE_RESULT', {
        ok,
        blocksOk: blockIds.length - blockFailures.length,
        blocksTotal: blockIds.length,
        entitiesOk: entityIds.length - entityFailures.length,
        entitiesTotal: entityIds.length,
        textPrimitiveOk,
        ratPropPropagated,
        doorEventOk,
        soundDefsCount,
        musicDefsCount,
        blockFailures,
        entityFailures,
        extraFailures,
      });
      smokeRunning = false;
    }, 2);
  }, 10);
}

function buildInteractiveGallery(player: Player): void {
  clearProbeVisuals();
  const dim = player.dimension;
  const origin = {
    x: Math.floor(player.location.x),
    y: Math.floor(player.location.y),
    z: Math.floor(player.location.z) - 6,
  };

  // Floor strip: spd:vis = 0, 1, 2 side by side
  for (let x = -8; x <= 14; x++) {
    for (let z = -6; z <= 4; z++) {
      const vis = x < 0 ? 0 : x < 7 ? 1 : 2;
      dim.getBlock({ x: origin.x + x, y: origin.y - 1, z: origin.z + z })?.setPermutation(
        BlockPermutation.resolve(BLOCK_IDS.SEWER_FLOOR, { 'spd:vis': vis }),
      );
      for (let y = 0; y <= 3; y++) {
        dim.getBlock({ x: origin.x + x, y: origin.y + y, z: origin.z + z })?.setType('minecraft:air');
      }
    }
  }

  // 2x2 animated sewer_water pool
  for (let dx = 0; dx < 2; dx++) {
    for (let dz = 0; dz < 2; dz++) {
      dim.getBlock({ x: origin.x + dx, y: origin.y - 1, z: origin.z - 2 + dz })?.setPermutation(
        BlockPermutation.resolve(BLOCK_IDS.SEWER_WATER, { 'spd:vis': 2 }),
      );
    }
  }

  // 2x2 descending & ascending stairs (variant 0..3)
  const stairMap: Array<[number, number, number]> = [
    [0, 0, 0],
    [1, 0, 1],
    [0, 1, 2],
    [1, 1, 3],
  ];
  for (const [dx, dz, variant] of stairMap) {
    dim.getBlock({ x: origin.x + 4 + dx, y: origin.y, z: origin.z - 2 + dz })?.setPermutation(
      BlockPermutation.resolve(BLOCK_IDS.STAIRS_DOWN, { 'spd:variant': variant }),
    );
    dim.getBlock({ x: origin.x + 8 + dx, y: origin.y, z: origin.z - 2 + dz })?.setPermutation(
      BlockPermutation.resolve(BLOCK_IDS.STAIRS_UP, { 'spd:variant': variant }),
    );
  }

  // Showcase row of architectural blocks
  const propBlocks = [
    BLOCK_IDS.VOID_BLACK,
    BLOCK_IDS.SEWER_WALL,
    BLOCK_IDS.SEWER_WALL_DECO,
    BLOCK_IDS.SEWER_HIGH_GRASS,
    BLOCK_IDS.SEWER_GRASS,
    BLOCK_IDS.SEWER_TRAP,
    BLOCK_IDS.SEWER_PEDESTAL,
    BLOCK_IDS.SEWER_STATUE,
    BLOCK_IDS.SEWER_BOOKSHELF,
    BLOCK_IDS.SEWER_BARRICADE,
    BLOCK_IDS.SEWER_ALCHEMY,
    BLOCK_IDS.SEWER_WELL,
    BLOCK_IDS.DOOR_FRAME,
  ];
  propBlocks.forEach((bid, idx) => {
    dim.getBlock({ x: origin.x - 6 + idx, y: origin.y, z: origin.z - 5 })?.setPermutation(
      BlockPermutation.resolve(bid),
    );
  });

  // Showcase entities (all 6 heroes + key mobs + props + UI + door)
  const showcaseEntities: string[] = [
    ENTITY_IDS.HERO_WARRIOR,
    ENTITY_IDS.HERO_MAGE,
    ENTITY_IDS.HERO_ROGUE,
    ENTITY_IDS.HERO_HUNTRESS,
    ENTITY_IDS.HERO_DUELIST,
    ENTITY_IDS.HERO_CLERIC,
    ENTITY_IDS.RAT,
    ENTITY_IDS.SNAKE,
    ENTITY_IDS.GNOLL,
    ENTITY_IDS.CRAB,
    ENTITY_IDS.SLIME,
    ENTITY_IDS.GOO,
    ENTITY_IDS.SAD_GHOST,
    ENTITY_IDS.RAT_KING,
    ENTITY_IDS.CHEST,
    ENTITY_IDS.CRYSTAL_CHEST,
    ENTITY_IDS.DOOR_ENTITY,
    ENTITY_IDS.UI_PANEL,
    ENTITY_IDS.UI_HERO_CARD,
    ENTITY_IDS.UI_BUTTON,
    ENTITY_IDS.UI_ICON,
    ENTITY_IDS.TARGET_RETICLE,
  ];

  const animatableIds: string[] = [];
  let doorId: string | null = null;
  showcaseEntities.forEach((eid, idx) => {
    const col = idx % 8;
    const row = Math.floor(idx / 8);
    const ent = dim.spawnEntity(eid, {
      x: origin.x - 6 + col * 2.4 + 0.5,
      y: origin.y,
      z: origin.z + 1 + row * 2.5 + 0.5,
    });
    galleryEntityIds.push(ent.id);
    if (eid === ENTITY_IDS.DOOR_ENTITY) {
      doorId = ent.id;
    } else if (eid === ENTITY_IDS.UI_ICON) {
      // Spawn a second UI_ICON beside it in items.png mode (variant=1) so both atlases can be inspected!
      ent.setProperty(ENTITY_PROPERTY_IDS.VARIANT, 0);
      ent.setProperty(ENTITY_PROPERTY_IDS.ICON_U, 0);
      ent.setProperty(ENTITY_PROPERTY_IDS.ICON_V, 0);
      const itemIcon = dim.spawnEntity(ENTITY_IDS.UI_ICON, {
        x: origin.x - 6 + col * 2.4 + 1.5,
        y: origin.y,
        z: origin.z + 1 + row * 2.5 + 0.5,
      });
      itemIcon.setProperty(ENTITY_PROPERTY_IDS.VARIANT, 1);
      itemIcon.setProperty(ENTITY_PROPERTY_IDS.ICON_U, 0);
      itemIcon.setProperty(ENTITY_PROPERTY_IDS.ICON_V, 2);
      galleryEntityIds.push(itemIcon.id);
    } else if (
      !eid.startsWith('spd:ui_') &&
      eid !== ENTITY_IDS.TARGET_RETICLE &&
      eid !== ENTITY_IDS.CHEST &&
      eid !== ENTITY_IDS.CRYSTAL_CHEST
    ) {
      animatableIds.push(ent.id);
    }
  });

  // Floating TextPrimitive banner + sample GPU damage particles
  const banner = new TextPrimitive(
    { x: origin.x + 2.5, y: origin.y + 3.0, z: origin.z - 2.0 },
    '§6Shattered Pixel Dungeon §f1.26.60.5\n§7M1 Gallery: vis 0/1/2 | 2x2 Water & Stairs | 2.5D Mobs & UI',
  );
  banner.useRotation = false;
  banner.depthTest = true;
  world.primitiveShapesManager.addText(banner, dim);
  activeTextPrimitives.push(banner);

  try {
    const vars = new MolangVariableMap();
    vars.setFloat('digit', 7);
    vars.setFloat('color_r', 1.0);
    vars.setFloat('color_g', 0.25);
    vars.setFloat('color_b', 0.25);
    dim.spawnParticle(PARTICLE_IDS.DAMAGE_DIGIT, { x: origin.x + 1.5, y: origin.y + 2.0, z: origin.z + 1.5 }, vars);
    const iconVars = new MolangVariableMap();
    iconVars.setFloat('icon_id', FLOATING_TEXT_ICON_IDS.HIT_SUPR);
    dim.spawnParticle(PARTICLE_IDS.DAMAGE_ICON, { x: origin.x + 1.1, y: origin.y + 2.0, z: origin.z + 1.5 }, iconVars);
    dim.spawnParticle(PARTICLE_IDS.BLOOD_BURST, { x: origin.x + 1.5, y: origin.y + 1.4, z: origin.z + 1.5 });
  } catch {
    // ignore if client not attached
  }

  // Cycle animations & door open/close every 3 seconds
  const animCycle = ['idle', 'run', 'attack', 'die'] as const;
  let step = 0;
  galleryAnimInterval = system.runInterval(() => {
    const state = animCycle[step % animCycle.length]!;
    for (const id of animatableIds) {
      const e = world.getEntity(id);
      if (e && e.isValid) {
        try {
          e.setProperty(ENTITY_PROPERTY_IDS.ANIM_STATE, state);
          e.setProperty(ENTITY_PROPERTY_IDS.FLASH_STATE, state === 'attack' ? 'hit' : 'none');
        } catch {
          // ignore
        }
      }
    }
    if (doorId) {
      const door = world.getEntity(doorId);
      if (door && door.isValid) {
        const open = step % 2 === 1;
        try {
          door.triggerEvent(open ? 'spd:open_door' : 'spd:close_door');
          door.setProperty(ENTITY_PROPERTY_IDS.DOOR_OPEN, open);
        } catch {
          // ignore
        }
      }
    }
    step++;
  }, 60);

  player.sendMessage('§a[SPD Probe] §fGalería M1 generada frente a ti (bloques, vis 0/1/2, agua 2x2, escaleras 2x2, 2.5D mobs, UI icons+items, puerta abriendo/cerrando).');
}

function toggleInputTelemetry(player: Player): void {
  if (inputTelemetryPlayers.has(player.id)) {
    inputTelemetryPlayers.delete(player.id);
    player.onScreenDisplay.setActionBar('§7[SPD Probe] Telemetría de input desactivada.');
  } else {
    inputTelemetryPlayers.add(player.id);
    player.sendMessage(
      '§a[SPD Probe] §fTelemetría de input ACTIVA: pulsa A/D/W/S, diagonales, clic izq. y rueda de hotbar para verificar signos y eventos en PC/móvil.',
    );
  }
}

function toggleHudTest(player: Player): void {
  if (hudHiddenPlayers.has(player.id)) {
    hudHiddenPlayers.delete(player.id);
    player.onScreenDisplay.resetHudElementsVisibility();
    player.sendMessage('§a[SPD Probe] §fHUD vanilla restaurado (`resetHudElementsVisibility`).');
  } else {
    hudHiddenPlayers.add(player.id);
    player.onScreenDisplay.hideAllExcept([HudElement.Crosshair, HudElement.TouchControls]);
    player.sendMessage(
      '§a[SPD Probe] §fHUD ocultado excepto Crosshair + TouchControls. Cambia de slot (1-9 / rueda) para probar `playerHotbarSelectedSlotChange`.',
    );
  }
}

function runAnimAndCameraProbe(player: Player): void {
  const loc = player.location;
  try {
    player.playAnimation(PLAYER_ANIMATION_IDS.STAIR_WALK, {
      blendOutTime: 0.25,
      stopExpression: 'q.anim_time > 2.5',
    });
    player.camera.setCamera(CAMERA_PRESET_IDS.CINEMATIC, {
      location: { x: loc.x + 2.8, y: loc.y + 2.1, z: loc.z + 2.8 },
      facingLocation: { x: loc.x, y: loc.y + 1.0, z: loc.z },
    });
    player.sendMessage('§a[SPD Probe] §fProbando `spd:cinematic` (`extend_player_rendering`) + `animation.spd.player_stair_walk` durante 3s...');
    system.runTimeout(() => {
      if (player.isValid) {
        player.camera.clear();
        player.sendMessage('§a[SPD Probe] §fCámara restaurada a 1ª persona.');
      }
    }, 60);
  } catch (err) {
    player.sendMessage(`§c[SPD Probe] Error anim/cam: ${err instanceof Error ? err.message : String(err)}`);
  }
}

function runAudioProbe(player: Player): void {
  const prev = activeSounds.get(player.id);
  if (prev) {
    try {
      prev.stop();
    } catch {
      // ignore
    }
    activeSounds.delete(player.id);
    player.playSound(SOUND_IDS.UI_CLOSE, { volume: 1.0 });
    player.sendMessage('§a[SPD Probe] §fMúsica `spd.music.sewers_1` detenida + reproducido `spd.ui.close`.');
    return;
  }
  player.playSound(SOUND_IDS.UI_OPEN, { volume: 1.0 });
  system.runTimeout(() => {
    if (!player.isValid) return;
    player.playSound(SOUND_IDS.HIT_SLASH, { volume: 1.0 });
  }, 10);
  system.runTimeout(() => {
    if (!player.isValid) return;
    const inst = player.dimension.playSound(MUSIC_IDS.SEWERS_1, player.location, {
      volume: 0.85,
      pitch: 1.0,
    });
    activeSounds.set(player.id, inst);
    player.sendMessage('§a[SPD Probe] §fReproduciendo `spd.ui.open`, `spd.hit_slash` y `spd.music.sewers_1`. Ejecuta de nuevo para detener.');
  }, 20);
}

function runFogProbe(player: Player, arg: string): void {
  const map: Record<string, string> = {
    normal: FOG_IDS.SEWERS_NORMAL,
    dark: FOG_IDS.SEWERS_DARK,
    torch: FOG_IDS.TORCH,
    blind: FOG_IDS.BLIND,
    void: FOG_IDS.TITLE_VOID,
  };
  const key = arg.trim().toLowerCase();
  if (!key || key === 'clear') {
    player.fogSettings.remove('spd_probe');
    player.sendMessage('§a[SPD Probe] §fNiebla limpiada.');
    return;
  }
  const fogId = map[key];
  if (!fogId) {
    player.sendMessage('§e[SPD Probe] §fUsa: normal | dark | torch | blind | void | clear');
    return;
  }
  player.fogSettings.setStack([fogId], 'spd_probe');
  player.sendMessage(`§a[SPD Probe] §fNiebla activa: §e${fogId}`);
}

function runLangProbe(player: Player, arg: string): void {
  const code = arg.trim().toLowerCase();
  const locale: LocaleCode = isLocaleCode(code) ? code : 'es';
  const playLabel = t('scenes.titlescene.enter', undefined, locale);
  const heroLabel = t('actors.hero.heroclass.warrior', undefined, locale);
  const ratLabel = t('actors.mobs.rat.name', undefined, locale);
  player.sendMessage(`§a[SPD Probe][${locale}] §fplay="${playLabel}" | hero="${heroLabel}" | mob="${ratLabel}"`);
}

// Track live input events
world.afterEvents.playerSwingStart.subscribe((ev) => {
  const p = ev.player;
  swingCounts.set(p.id, (swingCounts.get(p.id) ?? 0) + 1);
});

world.afterEvents.playerHotbarSelectedSlotChange.subscribe((ev) => {
  lastHotbarSlot.set(ev.player.id, ev.newSlotSelected);
});

// Live 4-tick actionbar telemetry loop for opted-in players
system.runInterval(() => {
  if (inputTelemetryPlayers.size === 0) return;
  for (const player of world.getAllPlayers()) {
    if (!inputTelemetryPlayers.has(player.id)) continue;
    const vec = player.inputInfo.getMovementVector();
    const mode = String(player.inputInfo.lastInputModeUsed);
    const yaw = player.getRotation().y;
    const dir8 = quantizeInputToDirection8(vec, yaw) ?? 'NONE';
    const swings = swingCounts.get(player.id) ?? 0;
    const slot = lastHotbarSlot.get(player.id) ?? player.selectedSlotIndex;
    player.onScreenDisplay.setActionBar(
      `§6SPD Input §f| mode:§e${mode} §f| vec:(§b${vec.x.toFixed(2)}§f,§b${vec.y.toFixed(2)}§f) | dir8:§a${dir8} §f| yaw:${yaw.toFixed(0)} | swings:${swings} | slot:${slot}`,
    );
  }
}, 4);

// Scriptevent dispatcher
system.afterEvents.scriptEventReceive.subscribe((ev) => {
  const id = ev.id;
  if (!id.startsWith('spd:probe')) return;

  if (id === 'spd:probe_smoke') {
    runHeadlessSmokeTest();
    return;
  }

  const player = resolveCommandPlayer(ev.sourceEntity);
  if (!player) {
    logInfo('WARN', { event: id, reason: 'No online player for interactive probe command' });
    return;
  }

  switch (id) {
    case 'spd:probe_help':
      player.sendMessage(
        '§6[SPD M1 Probe] §fComandos:\n' +
          '§e/scriptevent spd:probe_gallery §7— Bloques, agua/escaleras 2x2, mobs 2.5D, UI icons+items, puerta\n' +
          '§e/scriptevent spd:probe_input §7— Telemetría X/Y de WASD/Joystick + swings + hotbar\n' +
          '§e/scriptevent spd:probe_hud §7— Ocultar HUD vanilla (Crosshair + TouchControls)\n' +
          '§e/scriptevent spd:probe_anim §7— Cámara spd:cinematic + skin real + stair_walk\n' +
          '§e/scriptevent spd:probe_audio §7— SFX + música spd.music.sewers_1\n' +
          '§e/scriptevent spd:probe_fog <normal|dark|torch|blind|void|clear>\n' +
          '§e/scriptevent spd:probe_lang <es|en|pt|fr>',
      );
      break;
    case 'spd:probe_gallery':
      buildInteractiveGallery(player);
      break;
    case 'spd:probe_input':
      toggleInputTelemetry(player);
      break;
    case 'spd:probe_hud':
      toggleHudTest(player);
      break;
    case 'spd:probe_anim':
      runAnimAndCameraProbe(player);
      break;
    case 'spd:probe_audio':
      runAudioProbe(player);
      break;
    case 'spd:probe_fog':
      runFogProbe(player, ev.message);
      break;
    case 'spd:probe_lang':
      runLangProbe(player, ev.message);
      break;
    default:
      player.sendMessage(`§e[SPD Probe] Comando desconocido: ${id}. Usa /scriptevent spd:probe_help`);
      break;
  }
});

// Boot self-check at tick 20
system.runTimeout(() => {
  runBootSelfCheck();
}, 20);
