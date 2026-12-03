/**
 * `SpdGameSession` Public Engine Facade (`SpdSessionApi` from `@spd/shared`).
 *
 * Pure deterministic TypeScript — ZERO `@minecraft/*` imports!
 * Handles ALL 18 `PlayerCommand` variants safely (never throws uncaught errors on invalid input),
 * runs float-time `ActorScheduler` turns, emits complete coherent `DomainEvent[]`,
 * produces `@spd/shared` `WorldStateSnapshot` & `HudSnapshot` (round-trips `encodeHudTitle`),
 * and supports 100% lossless JSON `serialize()` / `SpdGameSession.deserialize()`.
 */
import {
  DIRECTION8_DELTAS,
  FLOATING_TEXT_ICON_IDS,
  SOUND_IDS,
  SPATIAL_CONSTANTS,
  TERRAIN_IDS,
  isLocaleCode,
  type CommandResult,
  type DomainEvent,
  type GridPos,
  type HeroClassId,
  type HudSnapshot,
  type LocaleCode,
  type PlayerCommand,
  type SpdSessionApi,
  type WorldStateSnapshot,
} from '@spd/shared';
import {
  ACTOR_PRIORITY,
  ActorScheduler,
  type SerializedScheduler,
} from '../actors/actor-scheduler.ts';
import {
  SEWERS_BESTIARY,
  applyMobTerror,
  executeMobTurn,
  triggerMobDefenseProc,
  trySplitSwarm,
} from '../actors/bestiary.ts';
import {
  TORCH_LIGHT_DURATION,
  applyBuff,
  buffsToSnapshots,
  getHungerState,
  hasBuff,
  removeBuff,
  satisfyHunger,
  tickBuffs,
  tickHunger,
} from '../actors/buffs.ts';
import { Hero, type ClericSpellId, type SerializedHero } from '../actors/hero.ts';
import type { Mob } from '../actors/mob.ts';
import { buildFloatingTextEvent, resolveAttack } from '../combat/combat.ts';
import {
  Dungeon,
  SEWERS_MAX_DEPTH,
  type FloorState,
  type SerializedDungeon,
} from '../dungeon/dungeon.ts';
import { heapToSnapshot } from '../items/belongings.ts';
import {
  createItemInstance,
  getItemTemplate,
  getWeaponDamageBounds,
  toItemSnapshot,
  type ItemInstance,
} from '../items/item-catalog.ts';
import {
  ItemStatusHandler,
  type SerializedItemStatus,
} from '../items/item-status.ts';
import {
  getTerrainInfoKeys,
  isEntranceTerrain,
  isExitTerrain,
  isWalkableTerrain,
} from '../level/terrain.ts';
import { evaluateTrapEffect } from '../level/traps.ts';
import { BALLISTICA_FLAGS, castBallistica } from '../mechanics/ballistica.ts';
import { computeChasmLanding, evaluateChasmStep } from '../mechanics/chasm.ts';
import {
  enterDoor,
  getRequiredKeyForTerrain,
  leaveDoor,
  unlockTerrain,
} from '../mechanics/door.ts';
import { trampleHighGrass } from '../mechanics/high-grass.ts';
import { getStep } from '../mechanics/pathfinder.ts';
import { updateHeroFov } from '../mechanics/shadow-caster.ts';
import { SeededRng, deriveFloorSeed, type SeededRngState } from '../rng/seeded-rng.ts';

export interface CreateGameSessionOptions {
  readonly seed?: number;
  readonly heroClass?: HeroClassId;
  readonly locale?: LocaleCode;
}

interface SerializedSession {
  readonly version: 1;
  readonly seed: number;
  readonly locale: LocaleCode;
  readonly turn: number;
  readonly rng: SeededRngState;
  readonly itemStatus: SerializedItemStatus;
  readonly hero: SerializedHero;
  readonly dungeon: SerializedDungeon;
  readonly scheduler: SerializedScheduler;
  readonly pendingChasmCell: number | null;
  readonly pendingFallIntoPit: boolean;
  readonly lastSubtitle: string;
}

const HERO_ACTOR_ID = 'hero' as const;
const BLOB_ACTOR_ID = 'blobs' as const;

export class SpdGameSession implements SpdSessionApi {
  readonly seed: number;
  locale: LocaleCode;
  turn = 0;
  rng: SeededRng;
  itemStatus: ItemStatusHandler;
  hero: Hero;
  dungeon: Dungeon;
  scheduler: ActorScheduler;

  pendingChasmCell: number | null = null;
  pendingFallIntoPit = false;
  lastSubtitle = '';
  private initEvents: DomainEvent[] = [];

  constructor(opts: CreateGameSessionOptions = {}, skipInit = false) {
    this.seed = Number.isFinite(opts.seed) ? (Math.trunc(opts.seed!) >>> 0) || 1 : 1337;
    this.locale = opts.locale && isLocaleCode(opts.locale) ? opts.locale : 'es';
    const heroClass: HeroClassId = opts.heroClass ?? 'warrior';

    this.rng = new SeededRng(deriveFloorSeed(this.seed, 0, 777));
    this.itemStatus = new ItemStatusHandler(this.rng.fork(13), heroClass);
    this.hero = new Hero(heroClass, !skipInit);
    this.dungeon = new Dungeon(this.seed, !skipInit);
    this.scheduler = new ActorScheduler();

    if (!skipInit) {
      const floor = this.dungeon.currentFloor;
      this.hero.pos = floor.level.entrance;
      this.syncSchedulerForFloor(floor);
      const fov = updateHeroFov(floor.level, this.hero.pos, {
        hasTorchLight: this.hero.hasTorchLight,
        isBlind: this.hero.isBlind,
      });
      this.initEvents.push(
        {
          type: 'level_changed',
          depth: floor.depth,
          region: 'sewers',
          mode: 'start',
          width: floor.level.width,
          height: floor.level.height,
          feeling: floor.level.feeling,
        },
        {
          type: 'music',
          trackId: this.dungeon.getMusicTrackForDepth(floor.depth, floor.level.locked),
          fadeSeconds: 1.0,
        },
        {
          type: 'fov_updated',
          viewDistance: fov.viewDistance,
          isDarkFloor: floor.level.feeling === 'dark',
          hasTorch: this.hero.hasTorchLight,
          isBlind: this.hero.isBlind,
          changedTiles: fov.changedTiles,
          visibleMobIds: this.getVisibleMobs(floor).map((m) => m.id),
        },
        { type: 'hud_dirty', hud: this.getHudSnapshot() },
      );
    }
  }

  /** Consumes initial startup events emitted during session creation. */
  drainInitEvents(): DomainEvent[] {
    const out = this.initEvents;
    this.initEvents = [];
    return out;
  }

  private syncSchedulerForFloor(floor: FloorState): void {
    this.scheduler.clear();
    this.scheduler.add(HERO_ACTOR_ID, ACTOR_PRIORITY.HERO, 0);
    this.scheduler.add(BLOB_ACTOR_ID, ACTOR_PRIORITY.BLOB, 1.0);
    for (const mob of floor.mobs) {
      if (mob.alive && !mob.isNpc) {
        this.scheduler.add(mob.id, ACTOR_PRIORITY.MOB, 0.5);
      }
    }
  }

  private getVisibleMobs(floor: FloorState): Mob[] {
    const mindVision = hasBuff(this.hero.buffs, 'mind_vision');
    return floor.mobs.filter(
      (m) => m.alive && (mindVision || floor.level.heroFOV[m.pos] === 1),
    );
  }

  private getMobAt(floor: FloorState, cell: number): Mob | null {
    return floor.mobs.find((m) => m.alive && m.pos === cell) ?? null;
  }

  private getOccupiedCells(floor: FloorState): Set<number> {
    const set = new Set<number>([this.hero.pos]);
    for (const m of floor.mobs) {
      if (m.alive) set.add(m.pos);
    }
    return set;
  }

  getHudSnapshot(): HudSnapshot {
    const floor = this.dungeon.currentFloor;
    const visibleMobs = this.getVisibleMobs(floor);
    const hostileVisible = visibleMobs.filter((m) => m.hostile && !m.isNpc);
    const goo = floor.mobs.find((m) => m.alive && m.isBoss);
    const bossVisible = Boolean(goo && (floor.level.heroFOV[goo.pos] === 1 || floor.level.locked));

    return {
      heroClass: this.hero.heroClass,
      hp: this.hero.hp,
      maxHp: this.hero.maxHp,
      shield: this.hero.shield,
      exp: this.hero.exp,
      maxExp: this.hero.maxExp,
      level: this.hero.level,
      strength: this.hero.effectiveStrength,
      depth: floor.depth,
      gold: this.hero.belongings.gold,
      dangerCount: hostileVisible.length,
      keys: { ...this.hero.belongings.keys },
      feeling: floor.level.feeling,
      hungerState: getHungerState(this.hero.hunger),
      hasTorch: this.hero.hasTorchLight,
      isBlind: this.hero.isBlind,
      bossVisible,
      bossEnraged: Boolean(goo?.enraged),
      bossHp: bossVisible && goo ? goo.hp : undefined,
      bossMaxHp: bossVisible && goo ? goo.maxHp : undefined,
      bossShield: bossVisible && goo && goo.shield > 0 ? goo.shield : undefined,
      floorLocked: floor.level.locked,
      buffs: buffsToSnapshots(this.hero.buffs),
      quickslots: this.hero.belongings.getQuickslotSnapshots(this.itemStatus),
      subtitleText: this.lastSubtitle || undefined,
    };
  }

  getSnapshot(): WorldStateSnapshot {
    const floor = this.dungeon.currentFloor;
    const lvl = floor.level;
    const tiles = new Array(lvl.length);
    for (let i = 0; i < lvl.length; i++) {
      tiles[i] = {
        pos: lvl.cellToPos(i),
        terrain: lvl.getTerrain(i),
        vis: lvl.getTileVisState(i),
      };
    }

    const mindVision = hasBuff(this.hero.buffs, 'mind_vision');
    return {
      seed: this.seed,
      depth: floor.depth,
      region: 'sewers',
      width: lvl.width,
      height: lvl.height,
      feeling: lvl.feeling,
      isDarkFloor: lvl.feeling === 'dark',
      floorLocked: lvl.locked,
      turn: this.turn,
      locale: this.locale,
      hero: this.hero.toSnapshot(lvl.width, this.itemStatus),
      tiles,
      mobs: floor.mobs
        .filter((m) => m.alive)
        .map((m) => m.toSnapshot(lvl, mindVision || lvl.heroFOV[m.pos] === 1)),
      heaps: Array.from(floor.heaps.values()).map((h) => heapToSnapshot(h, lvl.width)),
      hud: this.getHudSnapshot(),
    };
  }

  dispatch(command: PlayerCommand): CommandResult {
    if (!command || typeof command !== 'object' || typeof command.type !== 'string') {
      return { ok: false, reasonKey: 'mod.error.invalid_command', events: [], turnAdvanced: false };
    }

    const events: DomainEvent[] = [];

    // Locale change & UI inspections work even if hero is dead or pending chasm confirm
    if (command.type === 'set_locale') {
      if (!isLocaleCode(command.locale)) {
        return { ok: false, reasonKey: 'mod.error.invalid_locale', events, turnAdvanced: false };
      }
      this.locale = command.locale;
      events.push({ type: 'hud_dirty', hud: this.getHudSnapshot() });
      return { ok: true, events, turnAdvanced: false };
    }

    if (command.type === 'assign_quickslot') {
      const ok = this.hero.belongings.assignQuickslot(command.slotIndex, command.itemId);
      if (!ok) {
        return { ok: false, reasonKey: 'mod.error.invalid_quickslot', events, turnAdvanced: false };
      }
      events.push({ type: 'hud_dirty', hud: this.getHudSnapshot() });
      return { ok: true, events, turnAdvanced: false };
    }

    if (command.type === 'inspect_mob') {
      const floor = this.dungeon.currentFloor;
      const mob = floor.mobs.find((m) => m.id === command.mobId && m.alive);
      if (!mob) {
        return { ok: false, reasonKey: 'mod.error.mob_not_found', events, turnAdvanced: false };
      }
      const inFov = floor.level.heroFOV[mob.pos] === 1 || hasBuff(this.hero.buffs, 'mind_vision');
      events.push(
        { type: 'sound', soundId: SOUND_IDS.UI_OPEN },
        { type: 'open_window', window: { kind: 'info_mob', mob: mob.toSnapshot(floor.level, inFov) } },
      );
      return { ok: true, events, turnAdvanced: false };
    }

    if (command.type === 'inspect_tile') {
      const floor = this.dungeon.currentFloor;
      if (!command.pos || !floor.level.inBounds(command.pos.x, command.pos.y)) {
        return { ok: false, reasonKey: 'mod.error.out_of_bounds', events, turnAdvanced: false };
      }
      const cell = floor.level.cellIndex(command.pos.x, command.pos.y);
      const terrain = floor.level.getTerrain(cell);
      const info = getTerrainInfoKeys(terrain);
      const heap = floor.heaps.get(cell);
      const mob = this.getMobAt(floor, cell);
      events.push(
        { type: 'sound', soundId: SOUND_IDS.UI_OPEN },
        {
          type: 'open_window',
          window: {
            kind: 'info_cell',
            pos: { ...command.pos },
            terrain,
            titleKey: info.titleKey,
            descKey: info.descKey,
            items: heap?.items.map((it) => toItemSnapshot(it, this.itemStatus, this.hero.belongings.ownedBags)),
            mob: mob ? mob.toSnapshot(floor.level, floor.level.heroFOV[cell] === 1) : undefined,
          },
        },
      );
      return { ok: true, events, turnAdvanced: false };
    }

    if (!this.hero.alive) {
      return { ok: false, reasonKey: 'mod.error.hero_dead', events, turnAdvanced: false };
    }

    if (command.type === 'confirm_chasm_jump') {
      return this.handleConfirmChasmJump(Boolean(command.confirmed), events);
    }

    // Any other command clears a stale chasm prompt
    this.pendingChasmCell = null;
    this.pendingFallIntoPit = false;

    let heroTimeSpent = 0;
    let res: CommandResult;

    switch (command.type) {
      case 'step': {
        const delta = DIRECTION8_DELTAS[command.dir];
        if (!delta) {
          return { ok: false, reasonKey: 'mod.error.invalid_direction', events, turnAdvanced: false };
        }
        const out = this.handleStep(delta.x, delta.y, events);
        if (!out.ok) return { ok: false, reasonKey: out.reasonKey, reasonParams: out.reasonParams, events, turnAdvanced: false };
        heroTimeSpent = out.timeSpent;
        break;
      }
      case 'wait': {
        heroTimeSpent = this.handleWait(Boolean(command.rest), events);
        break;
      }
      case 'search': {
        heroTimeSpent = this.handleSearch(events);
        break;
      }
      case 'attack_mob': {
        const out = this.handleAttackOrApproachMob(command.mobId, true, events);
        if (!out.ok) return { ok: false, reasonKey: out.reasonKey, events, turnAdvanced: false };
        heroTimeSpent = out.timeSpent;
        break;
      }
      case 'approach_mob': {
        const out = this.handleAttackOrApproachMob(command.mobId, false, events);
        if (!out.ok) return { ok: false, reasonKey: out.reasonKey, events, turnAdvanced: false };
        heroTimeSpent = out.timeSpent;
        break;
      }
      case 'interact_tile': {
        const out = this.handleInteractTile(command.pos, events);
        if (!out.ok) return { ok: false, reasonKey: out.reasonKey, events, turnAdvanced: false };
        heroTimeSpent = out.timeSpent;
        break;
      }
      case 'use_item': {
        const out = this.handleUseItem(command.itemId, command.action, command.targetCell, events);
        if (!out.ok) return { ok: false, reasonKey: out.reasonKey, events, turnAdvanced: false };
        heroTimeSpent = out.timeSpent;
        break;
      }
      case 'use_quickslot': {
        const slotIdx = command.slotIndex;
        const itemId =
          Number.isInteger(slotIdx) && slotIdx >= 0 && slotIdx < this.hero.belongings.quickslots.length
            ? this.hero.belongings.quickslots[slotIdx] ?? null
            : null;
        if (!itemId) {
          return { ok: false, reasonKey: 'mod.error.quickslot_empty', events, turnAdvanced: false };
        }
        const item = this.hero.belongings.getItemById(itemId);
        if (!item) {
          return { ok: false, reasonKey: 'items.item.not_found', events, turnAdvanced: false };
        }
        this.hero.belongings.selectedQuickslot = slotIdx;
        const defaultAction = getItemTemplate(item.itemTypeId).defaultAction ?? 'USE';
        const out = this.handleUseItem(item.id, defaultAction, command.targetCell, events);
        if (!out.ok) return { ok: false, reasonKey: out.reasonKey, events, turnAdvanced: false };
        heroTimeSpent = out.timeSpent;
        break;
      }
      case 'descend_stairs': {
        return this.handleStairs('descend', events);
      }
      case 'ascend_stairs': {
        return this.handleStairs('ascend', events);
      }
      case 'quest_choice': {
        return this.handleQuestChoice(command.npcId, command.choiceIndex, events);
      }
      case 'cast_cleric_spell': {
        const out = this.handleCastClericSpell(command.spellId, command.targetCell, events);
        if (!out.ok) return { ok: false, reasonKey: out.reasonKey, events, turnAdvanced: false };
        heroTimeSpent = out.timeSpent;
        break;
      }
      case 'use_weapon_ability': {
        const out = this.handleWeaponAbility(command.targetCell, events);
        if (!out.ok) return { ok: false, reasonKey: out.reasonKey, events, turnAdvanced: false };
        heroTimeSpent = out.timeSpent;
        break;
      }
      default:
        return { ok: false, reasonKey: 'mod.error.unknown_command', events, turnAdvanced: false };
    }

    if (heroTimeSpent > 0) {
      this.advanceWorldAfterHeroAction(heroTimeSpent, events);
    }

    this.refreshFovAndHud(events);
    res = { ok: true, events, turnAdvanced: heroTimeSpent > 0 };
    return res;
  }

  private handleStep(
    dx: number,
    dy: number,
    events: DomainEvent[],
  ): { ok: boolean; timeSpent: number; reasonKey?: string; reasonParams?: Record<string, string | number> } {
    const floor = this.dungeon.currentFloor;
    const lvl = floor.level;
    const cur = lvl.cellToPos(this.hero.pos);
    const nx = cur.x + dx;
    const ny = cur.y + dy;
    if (!lvl.inBounds(nx, ny)) {
      return { ok: false, timeSpent: 0, reasonKey: 'mod.move.blocked' };
    }
    const target = lvl.cellIndex(nx, ny);

    // Prevent squeezing diagonally straight through a zero-width crack between two solid walls
    if (dx !== 0 && dy !== 0) {
      const sideA = lvl.getTerrain(lvl.cellIndex(cur.x + dx, cur.y));
      const sideB = lvl.getTerrain(lvl.cellIndex(cur.x, cur.y + dy));
      if (!isWalkableTerrain(sideA) && !isWalkableTerrain(sideB)) {
        return { ok: false, timeSpent: 0, reasonKey: 'mod.move.blocked' };
      }
    }

    // Check mob occupying target cell
    const occupant = this.getMobAt(floor, target);
    if (occupant) {
      if (occupant.isNpc) {
        return this.interactWithNpc(occupant, events);
      }
      if (occupant.hostile || occupant.aiState !== 'passive') {
        return this.performHeroMeleeAttack(occupant, events);
      }
      // Passive non-hostile mob (e.g. Gnoll Exile): bumping attacks & provokes it
      return this.performHeroMeleeAttack(occupant, events);
    }

    const terrain = lvl.getTerrain(target);

    // Locked doors / crystal doors / locked exit
    const keyNeeded = getRequiredKeyForTerrain(terrain);
    if (keyNeeded) {
      if (this.hero.belongings.keys[keyNeeded] > 0) {
        this.hero.belongings.keys[keyNeeded] -= 1;
        const u = unlockTerrain(lvl, target);
        events.push(
          { type: 'sound', soundId: u.soundId ?? SOUND_IDS.UNLOCK, pos: lvl.cellToPos(target) },
          { type: 'tile_updated', pos: lvl.cellToPos(target), terrain: u.newTerrain, vis: lvl.getTileVisState(target) },
          { type: 'log', messageKey: 'actors.hero.hero.unlocked', color: 'positive' },
        );
        return { ok: true, timeSpent: 1.0 };
      }
      events.push(
        { type: 'sound', soundId: SOUND_IDS.CLICK },
        { type: 'log', messageKey: 'actors.hero.hero.locked_door', color: 'warning' },
      );
      return { ok: false, timeSpent: 0, reasonKey: 'actors.hero.hero.locked_door' };
    }

    // Chasm edge -> check confirmation (never auto-suicide unless flying safely!)
    if (terrain === TERRAIN_IDS.CHASM) {
      const check = evaluateChasmStep(lvl, target, {
        flying: this.hero.isFlying,
        levitationTurnsRemaining: this.hero.getLevitationTurns(),
        moveDelay: 1.0 / this.hero.speed,
      });
      if (check.requiresConfirmation) {
        if (floor.depth >= SEWERS_MAX_DEPTH) {
          return { ok: false, timeSpent: 0, reasonKey: 'levels.features.chasm.bottom' };
        }
        this.pendingChasmCell = target;
        this.pendingFallIntoPit = check.fallIntoPit;
        events.push(
          { type: 'sound', soundId: SOUND_IDS.UI_OPEN },
          {
            type: 'open_window',
            window: {
              kind: 'options',
              id: 'chasm_jump',
              titleKey: 'levels.features.chasm.chasm',
              messageKey: 'levels.features.chasm.jump',
              guardSeconds: SPATIAL_CONSTANTS.CHASM_GUARD_SECONDS,
              cancelable: true,
              options: [
                { id: 'yes', labelKey: 'levels.features.chasm.yes', enabled: true },
                { id: 'no', labelKey: 'levels.features.chasm.no', enabled: true },
              ],
            },
          },
        );
        return { ok: true, timeSpent: 0 };
      }
      // Safely flying over chasm!
    } else if (!isWalkableTerrain(terrain)) {
      return { ok: false, timeSpent: 0, reasonKey: 'mod.move.blocked' };
    }

    // Perform step!
    const fromCell = this.hero.pos;
    const fromPos = lvl.cellToPos(fromCell);
    const toPos = lvl.cellToPos(target);

    // Leave old tile (auto-close OPEN_DOOR ONLY if no heap & no remaining char!)
    this.hero.pos = target;
    const closed = leaveDoor(lvl, fromCell, {
      hasHeapOnCell: floor.heaps.has(fromCell),
      remainingCharsOnCell: floor.mobs.filter((m) => m.alive && m.pos === fromCell).length,
    });
    if (closed.changed) {
      events.push(
        { type: 'door_toggled', pos: fromPos, open: false },
        { type: 'tile_updated', pos: fromPos, terrain: TERRAIN_IDS.DOOR, vis: lvl.getTileVisState(fromCell) },
      );
    }

    // Enter new tile (auto-open DOOR)
    const opened = enterDoor(lvl, target);
    if (opened.changed) {
      events.push(
        { type: 'door_toggled', pos: toPos, open: true },
        { type: 'tile_updated', pos: toPos, terrain: TERRAIN_IDS.OPEN_DOOR, vis: lvl.getTileVisState(target) },
        { type: 'sound', soundId: opened.soundId ?? SOUND_IDS.DOOR_OPEN, pos: toPos },
      );
    }

    // High grass trampling
    const grass = trampleHighGrass(lvl, target, {
      isHuntress: this.hero.heroClass === 'huntress',
      isHero: true,
      rng: this.rng,
    });
    if (grass.trampled) {
      events.push(
        { type: 'tile_updated', pos: toPos, terrain: grass.newTerrain, vis: lvl.getTileVisState(target) },
        { type: 'sound', soundId: grass.soundId ?? SOUND_IDS.TRAMPLE, pos: toPos },
      );
      for (const dropType of grass.droppedItems) {
        const dropItem = createItemInstance(this.dungeon.allocateItemId('gr'), dropType);
        const heap = this.dungeon.dropItem(floor, target, dropItem);
        events.push({
          type: 'item_heap_updated',
          pos: toPos,
          topItemSpriteId: getItemTemplate(dropType).spriteId,
          count: heap.items.length,
          heapType: heap.heapType,
        });
      }
    }

    // Movement sound & hero_moved event
    const finalTerrain = lvl.getTerrain(target);
    const stepSfx =
      finalTerrain === TERRAIN_IDS.WATER
        ? SOUND_IDS.WATER
        : finalTerrain === TERRAIN_IDS.GRASS
          ? SOUND_IDS.GRASS
          : SOUND_IDS.STEP;
    events.push(
      {
        type: 'hero_moved',
        from: fromPos,
        to: toPos,
        durationTicks: SPATIAL_CONSTANTS.STEP_INTERP_TICKS,
        terrain: finalTerrain,
      },
      { type: 'sound', soundId: stepSfx, pos: toPos },
    );

    // Water washes off Ooze & Burning immediately
    if (finalTerrain === TERRAIN_IDS.WATER) {
      removeBuff(this.hero.buffs, 'ooze');
      removeBuff(this.hero.buffs, 'burning');
    }

    // Trigger trap if stepping onto active TRAP / SECRET_TRAP (unless flying)
    if (!this.hero.isFlying && (finalTerrain === TERRAIN_IDS.TRAP || finalTerrain === TERRAIN_IDS.SECRET_TRAP)) {
      this.triggerTrapAt(floor, target, events);
    }

    // Auto-collect instant pickups (gold, keys, dewdrops) if standing on simple heap
    this.tryAutoCollectInstantItems(floor, target, events);

    return { ok: true, timeSpent: 1.0 / this.hero.speed };
  }

  private handleConfirmChasmJump(confirmed: boolean, events: DomainEvent[]): CommandResult {
    if (this.pendingChasmCell === null) {
      return { ok: false, reasonKey: 'mod.chasm.no_pending', events, turnAdvanced: false };
    }
    const fallIntoPit = this.pendingFallIntoPit;
    this.pendingChasmCell = null;
    this.pendingFallIntoPit = false;

    if (!confirmed) {
      events.push({ type: 'sound', soundId: SOUND_IDS.UI_CLOSE });
      return { ok: true, events, turnAdvanced: false };
    }

    const nextDepth = this.dungeon.currentDepth + 1;
    if (nextDepth > SEWERS_MAX_DEPTH) {
      return { ok: false, reasonKey: 'levels.features.chasm.bottom', events, turnAdvanced: false };
    }

    const hasFeatherFall = hasBuff(this.hero.buffs, 'feather_fall');
    if (hasFeatherFall) removeBuff(this.hero.buffs, 'feather_fall');

    const landing = computeChasmLanding({
      hp: this.hero.hp,
      maxHp: this.hero.maxHp,
      hasFeatherFall,
      rng: this.rng,
    });

    const { floor, landingCell, musicTrackId } = this.dungeon.transitionToDepth(
      nextDepth,
      'fall',
      fallIntoPit,
      this.rng,
    );
    this.hero.pos = landingCell;
    this.syncSchedulerForFloor(floor);

    events.push(
      { type: 'sound', soundId: SOUND_IDS.FALLING },
      {
        type: 'level_changed',
        depth: floor.depth,
        region: 'sewers',
        mode: 'fall',
        width: floor.level.width,
        height: floor.level.height,
        feeling: floor.level.feeling,
      },
      { type: 'music', trackId: musicTrackId, fadeSeconds: 1.0 },
    );

    if (!landing.featherFallProtected) {
      const dealt = this.hero.takeDamage(landing.upfrontDamage);
      applyBuff(this.hero.buffs, 'bleeding', 10, landing.bleedingAmount);
      applyBuff(this.hero.buffs, 'cripple', landing.crippleTurns);
      events.push(
        buildFloatingTextEvent(
          floor.level.cellToPos(this.hero.pos),
          String(dealt),
          'negative',
          FLOATING_TEXT_ICON_IDS.BLEEDING,
        ),
        { type: 'log', messageKey: 'levels.features.chasm.fall_damage', color: 'negative' },
      );
      if (!this.hero.alive) {
        events.push(
          { type: 'sound', soundId: SOUND_IDS.DEATH },
          {
            type: 'hero_died',
            causeKey: 'levels.features.chasm.death',
            depth: floor.depth,
            level: this.hero.level,
            gold: this.hero.belongings.gold,
          },
          {
            type: 'open_window',
            window: {
              kind: 'death',
              causeKey: 'levels.features.chasm.death',
              depth: floor.depth,
              level: this.hero.level,
              gold: this.hero.belongings.gold,
              heroClass: this.hero.heroClass,
            },
          },
        );
      }
    } else {
      events.push({ type: 'log', messageKey: 'items.potions.elixiroffeatherfall.land', color: 'positive' });
    }

    this.refreshFovAndHud(events);
    return { ok: true, events, turnAdvanced: true };
  }

  private handleStairs(mode: 'descend' | 'ascend', events: DomainEvent[]): CommandResult {
    const floor = this.dungeon.currentFloor;
    const terrain = floor.level.getTerrain(this.hero.pos);

    if (floor.level.locked) {
      events.push({ type: 'log', messageKey: 'levels.level.locked', color: 'warning' });
      return { ok: false, reasonKey: 'levels.level.locked', events, turnAdvanced: false };
    }

    if (mode === 'descend') {
      if (!isExitTerrain(terrain)) {
        return { ok: false, reasonKey: 'mod.stairs.not_on_exit', events, turnAdvanced: false };
      }
      if (floor.depth >= SEWERS_MAX_DEPTH) {
        events.push({ type: 'log', messageKey: 'mod.phase1.sewers_complete', color: 'highlight' });
        return { ok: false, reasonKey: 'mod.phase1.sewers_complete', events, turnAdvanced: false };
      }
      const next = this.dungeon.transitionToDepth(floor.depth + 1, 'descend', false, this.rng);
      this.hero.pos = next.landingCell;
      this.syncSchedulerForFloor(next.floor);
      events.push(
        { type: 'sound', soundId: SOUND_IDS.DESCEND },
        {
          type: 'level_changed',
          depth: next.floor.depth,
          region: 'sewers',
          mode: 'descend',
          width: next.floor.level.width,
          height: next.floor.level.height,
          feeling: next.floor.level.feeling,
        },
        { type: 'music', trackId: next.musicTrackId, fadeSeconds: 1.0 },
      );
      this.refreshFovAndHud(events);
      return { ok: true, events, turnAdvanced: true };
    }

    // Ascend
    if (!isEntranceTerrain(terrain)) {
      return { ok: false, reasonKey: 'mod.stairs.not_on_entrance', events, turnAdvanced: false };
    }
    if (floor.depth <= 1) {
      return { ok: false, reasonKey: 'mod.stairs.surface_locked', events, turnAdvanced: false };
    }
    const prev = this.dungeon.transitionToDepth(floor.depth - 1, 'ascend', false, this.rng);
    this.hero.pos = prev.landingCell;
    this.syncSchedulerForFloor(prev.floor);
    events.push(
      { type: 'sound', soundId: SOUND_IDS.DESCEND },
      {
        type: 'level_changed',
        depth: prev.floor.depth,
        region: 'sewers',
        mode: 'ascend',
        width: prev.floor.level.width,
        height: prev.floor.level.height,
        feeling: prev.floor.level.feeling,
      },
      { type: 'music', trackId: prev.musicTrackId, fadeSeconds: 1.0 },
    );
    this.refreshFovAndHud(events);
    return { ok: true, events, turnAdvanced: true };
  }

  private handleWait(rest: boolean, events: DomainEvent[]): number {
    if (!rest) return 1.0;
    // Rest up to 5 turns or until hostile mob is visible / HP full
    const floor = this.dungeon.currentFloor;
    const hostileVisible = this.getVisibleMobs(floor).some((m) => m.hostile && !m.isNpc);
    if (hostileVisible || this.hero.hp >= this.hero.maxHp) {
      return 1.0;
    }
    events.push({ type: 'log', messageKey: 'actors.hero.hero.resting', color: 'default' });
    return 1.0;
  }

  private handleSearch(events: DomainEvent[]): number {
    const floor = this.dungeon.currentFloor;
    const lvl = floor.level;
    const hPos = lvl.cellToPos(this.hero.pos);
    let found = 0;

    for (let dy = -2; dy <= 2; dy++) {
      for (let dx = -2; dx <= 2; dx++) {
        const nx = hPos.x + dx;
        const ny = hPos.y + dy;
        if (!lvl.inBounds(nx, ny)) continue;
        const cell = lvl.cellIndex(nx, ny);
        const cur = lvl.getTerrain(cell);
        if (cur === TERRAIN_IDS.SECRET_DOOR || cur === TERRAIN_IDS.SECRET_TRAP) {
          const next = lvl.discover(cell);
          found++;
          events.push({
            type: 'tile_updated',
            pos: { x: nx, y: ny },
            terrain: next,
            vis: lvl.getTileVisState(cell),
          });
        }
      }
    }

    if (found > 0) {
      events.push(
        { type: 'sound', soundId: SOUND_IDS.SECRET, pos: hPos },
        { type: 'log', messageKey: 'actors.hero.hero.search_found', color: 'positive' },
      );
    } else {
      events.push({ type: 'sound', soundId: SOUND_IDS.SCAN, pos: hPos });
    }
    return 2.0; // SPD Search takes 2 turns
  }

  private performHeroMeleeAttack(
    mob: Mob,
    events: DomainEvent[],
    opts: { dmgMulti?: number; dmgBonus?: number; forceSurprise?: boolean } = {},
  ): { ok: boolean; timeSpent: number; reasonKey?: string } {
    const floor = this.dungeon.currentFloor;
    const lvl = floor.level;
    const mobPos = lvl.cellToPos(mob.pos);

    const isSurprise = opts.forceSurprise || mob.isSurprisedByHero(lvl, this.hero.pos, this.hero.isInvisible);
    const defSkill = mob.effectiveDefenseSkill(this.hero.isInvisible, isSurprise);

    // Attacking breaks stealth
    const wasInvis = this.hero.isInvisible;
    this.hero.breakStealth();

    const rawDamage = this.hero.rollMeleeDamage(this.rng, isSurprise);
    const drRoll = mob.drMax > 0 ? this.rng.normalIntRange(mob.drMin, mob.drMax) : 0;
    const wep = this.hero.belongings.weapon;
    const hitSound = wep ? getItemTemplate(wep.itemTypeId).hitSound : SOUND_IDS.HIT;

    const result = resolveAttack({
      attackSkill: this.hero.attackSkill,
      defenseSkill: defSkill,
      rawDamage,
      drRoll,
      isSurprise,
      dmgMulti: opts.dmgMulti,
      dmgBonus: opts.dmgBonus,
      attackerWeak: hasBuff(this.hero.buffs, 'weakness'),
      attackerBlessed: hasBuff(this.hero.buffs, 'bless') || hasBuff(this.hero.buffs, 'guiding_light'),
      isTargetSlime: mob.isSlime,
      weaponHitSound: hitSound,
      rng: this.rng,
    });

    if (hasBuff(this.hero.buffs, 'guiding_light')) {
      removeBuff(this.hero.buffs, 'guiding_light');
    }

    events.push(
      { type: 'sound', soundId: result.soundId, pos: mobPos },
      buildFloatingTextEvent(mobPos, result.floatingText.text, result.floatingText.color, result.floatingText.iconId),
    );

    if (result.hit) {
      mob.flashState = 'hit';
      mob.aggroOnDamage(this.hero.pos);
      mob.takeDamage(result.effectiveDamage);

      // Fetid Rat defenseProc: releases StenchGas when damaged!
      if (triggerMobDefenseProc(mob, floor.stenchGas)) {
        events.push({ type: 'sound', soundId: SOUND_IDS.GAS, pos: mobPos });
      }

      // Swarm split on physical hit when hp >= 2!
      if (mob.mobType === 'swarm' && mob.alive && mob.hp >= 2) {
        const child = trySplitSwarm(
          mob,
          lvl,
          this.getOccupiedCells(floor),
          () => this.dungeon.allocateMobId('swarm'),
          this.rng,
        );
        if (child) {
          floor.mobs.push(child);
          this.scheduler.add(child.id, ACTOR_PRIORITY.MOB, 1.0);
          events.push({
            type: 'mob_spawned',
            mob: child.toSnapshot(lvl, lvl.heroFOV[child.pos] === 1),
          });
        }
      }

      this.handlePostMobDamage(floor, mob, events);
    } else if (wasInvis) {
      mob.aggroOnDamage(this.hero.pos);
    }

    return { ok: true, timeSpent: this.hero.attackDelay };
  }

  private handlePostMobDamage(floor: FloorState, mob: Mob, events: DomainEvent[]): void {
    const lvl = floor.level;
    const mobPos = lvl.cellToPos(mob.pos);

    if (!mob.alive) {
      this.scheduler.remove(mob.id);
      const xpAward = this.hero.level <= mob.maxLvl + 2 ? mob.exp : 0;
      const lvlRes = this.hero.earnExp(xpAward);

      events.push(
        { type: 'mob_died', mobId: mob.id, pos: mobPos, xp: xpAward },
        { type: 'sound', soundId: SOUND_IDS.DEATH, pos: mobPos },
      );

      if (xpAward > 0) {
        events.push(
          buildFloatingTextEvent(
            lvl.cellToPos(this.hero.pos),
            `+${xpAward} XP`,
            'positive',
            FLOATING_TEXT_ICON_IDS.EXPERIENCE,
          ),
        );
      }

      if (lvlRes.leveledUp > 0) {
        events.push(
          { type: 'sound', soundId: SOUND_IDS.LEVELUP },
          buildFloatingTextEvent(
            lvl.cellToPos(this.hero.pos),
            `LV ${this.hero.level}!`,
            'positive',
            FLOATING_TEXT_ICON_IDS.EXPERIENCE,
          ),
          { type: 'log', messageKey: 'actors.hero.hero.new_level', params: { level: this.hero.level }, color: 'positive' },
        );
      }

      // Loot drop from bestiary table
      const arch = SEWERS_BESTIARY[mob.mobType];
      if (arch?.lootItem && arch.lootChance && this.rng.chance(arch.lootChance)) {
        const qty = arch.lootItem === 'gold' ? this.rng.intRange(10, 35) : 1;
        const loot = createItemInstance(this.dungeon.allocateItemId('loot'), arch.lootItem, { quantity: qty });
        const heap = this.dungeon.dropItem(floor, mob.pos, loot);
        events.push({
          type: 'item_heap_updated',
          pos: mobPos,
          topItemSpriteId: getItemTemplate(loot.itemTypeId).spriteId,
          count: heap.items.length,
          heapType: heap.heapType,
        });
      }

      // Sad Ghost quest completion check
      if (mob.isQuestTarget) {
        this.dungeon.sadGhostQuest.completed = true;
        const ghost = floor.mobs.find((m) => m.mobType === 'sad_ghost' && m.alive);
        if (ghost) ghost.questCompleted = true;
        events.push({ type: 'log', messageKey: 'actors.mobs.npcs.ghost.quest_complete', color: 'positive' });
      }

      // Goo Boss defeat -> unlock floor + drop WornKey!
      if (mob.mobType === 'goo') {
        this.dungeon.gooDefeated = true;
        lvl.locked = false;
        const wornKey = createItemInstance(this.dungeon.allocateItemId('wkey'), 'worn_key');
        const heap = this.dungeon.dropItem(floor, mob.pos, wornKey);
        events.push(
          {
            type: 'item_heap_updated',
            pos: mobPos,
            topItemSpriteId: getItemTemplate('worn_key').spriteId,
            count: heap.items.length,
            heapType: heap.heapType,
          },
          { type: 'boss_bar', visible: false },
          { type: 'music', trackId: this.dungeon.getMusicTrackForDepth(5, false), fadeSeconds: 1.5 },
          { type: 'sound', soundId: SOUND_IDS.BADGE },
          { type: 'log', messageKey: 'actors.mobs.goo.defeated', color: 'highlight' },
        );
      }
    } else {
      events.push({
        type: 'mob_updated',
        mob: mob.toSnapshot(lvl, lvl.heroFOV[mob.pos] === 1),
      });
      if (mob.isBoss) {
        events.push({
          type: 'boss_bar',
          visible: true,
          nameKey: mob.nameKey,
          hp: mob.hp,
          maxHp: mob.maxHp,
          shield: mob.shield > 0 ? mob.shield : undefined,
          enraged: mob.enraged,
        });
      }
    }
  }

  private handleAttackOrApproachMob(
    mobId: string,
    allowAttack: boolean,
    events: DomainEvent[],
  ): { ok: boolean; timeSpent: number; reasonKey?: string } {
    const floor = this.dungeon.currentFloor;
    const mob = floor.mobs.find((m) => m.id === mobId && m.alive);
    if (!mob) {
      return { ok: false, timeSpent: 0, reasonKey: 'mod.error.mob_not_found' };
    }
    if (mob.isNpc) {
      if (floor.level.distance(this.hero.pos, mob.pos) <= 1) {
        return this.interactWithNpc(mob, events);
      }
    }

    const dist = floor.level.distance(this.hero.pos, mob.pos);
    if (allowAttack && !mob.isNpc && dist <= this.hero.weaponReach) {
      return this.performHeroMeleeAttack(mob, events);
    }

    // Step 1 tile closer using 8-directional A* PathFinder
    const occupied = this.getOccupiedCells(floor);
    const passable = new Uint8Array(floor.level.length);
    for (let i = 0; i < floor.level.length; i++) {
      if (i === mob.pos) {
        passable[i] = 1;
      } else if (!occupied.has(i) && isWalkableTerrain(floor.level.getTerrain(i))) {
        passable[i] = 1;
      }
    }
    const nextCell = getStep(floor.level, this.hero.pos, mob.pos, passable);
    if (nextCell < 0 || nextCell === this.hero.pos) {
      return { ok: false, timeSpent: 0, reasonKey: 'mod.move.unreachable' };
    }
    const cur = floor.level.cellToPos(this.hero.pos);
    const nxt = floor.level.cellToPos(nextCell);
    return this.handleStep(nxt.x - cur.x, nxt.y - cur.y, events);
  }

  private interactWithNpc(npc: Mob, events: DomainEvent[]): { ok: boolean; timeSpent: number; reasonKey?: string } {
    if (npc.mobType === 'sad_ghost') {
      const q = this.dungeon.sadGhostQuest;
      events.push({ type: 'sound', soundId: SOUND_IDS.UI_OPEN });
      if (!q.completed) {
        events.push({
          type: 'open_window',
          window: {
            kind: 'sad_ghost',
            npcId: npc.id,
            questType: q.questType,
            titleKey: 'actors.mobs.npcs.ghost.name',
            messageKey: `actors.mobs.npcs.ghost.${q.questType}_1`,
            rewards: [],
          },
        });
      } else if (!q.rewardClaimed) {
        events.push({
          type: 'open_window',
          window: {
            kind: 'sad_ghost',
            npcId: npc.id,
            questType: q.questType,
            titleKey: 'actors.mobs.npcs.ghost.name',
            messageKey: 'windows.wndsadghost.message',
            rewards: [
              toItemSnapshot(q.rewardWeapon, this.itemStatus, this.hero.belongings.ownedBags),
              toItemSnapshot(q.rewardArmor, this.itemStatus, this.hero.belongings.ownedBags),
            ],
          },
        });
      }
      return { ok: true, timeSpent: 0 };
    }

    if (npc.mobType === 'rat_king') {
      npc.aiState = 'wandering';
      npc.anim = 'idle';
      events.push(
        { type: 'sound', soundId: SOUND_IDS.UI_OPEN },
        { type: 'log', messageKey: 'actors.mobs.npcs.ratking.awake', color: 'highlight' },
        { type: 'mob_updated', mob: npc.toSnapshot(this.dungeon.level, true) },
      );
      return { ok: true, timeSpent: 0 };
    }

    return { ok: true, timeSpent: 0 };
  }

  private handleQuestChoice(npcId: string, choiceIndex: number, events: DomainEvent[]): CommandResult {
    const floor = this.dungeon.currentFloor;
    const ghost = floor.mobs.find((m) => m.id === npcId && m.mobType === 'sad_ghost' && m.alive);
    const q = this.dungeon.sadGhostQuest;
    if (!ghost || !q.completed || q.rewardClaimed) {
      return { ok: false, reasonKey: 'mod.quest.unavailable', events, turnAdvanced: false };
    }
    if (choiceIndex !== 0 && choiceIndex !== 1) {
      return { ok: false, reasonKey: 'mod.quest.invalid_choice', events, turnAdvanced: false };
    }

    const chosen = choiceIndex === 0 ? { ...q.rewardWeapon } : { ...q.rewardArmor };
    const col = this.hero.belongings.collect(chosen);
    if (!col.collected) {
      this.dungeon.dropItem(floor, this.hero.pos, chosen);
    }
    q.rewardClaimed = true;
    ghost.questRewardGiven = true;
    ghost.alive = false;
    events.push(
      { type: 'sound', soundId: SOUND_IDS.GHOST },
      { type: 'mob_died', mobId: ghost.id, pos: floor.level.cellToPos(ghost.pos), xp: 0 },
      { type: 'log', messageKey: 'windows.wndsadghost.reward_taken', color: 'positive' },
      { type: 'hud_dirty', hud: this.getHudSnapshot() },
    );
    return { ok: true, events, turnAdvanced: false };
  }

  private handleInteractTile(
    pos: GridPos,
    events: DomainEvent[],
  ): { ok: boolean; timeSpent: number; reasonKey?: string } {
    const floor = this.dungeon.currentFloor;
    const lvl = floor.level;
    if (!pos || !lvl.inBounds(pos.x, pos.y)) {
      return { ok: false, timeSpent: 0, reasonKey: 'mod.error.out_of_bounds' };
    }
    const cell = lvl.cellIndex(pos.x, pos.y);
    const dist = lvl.distance(this.hero.pos, cell);

    const npc = this.getMobAt(floor, cell);
    if (npc && npc.isNpc && dist <= 1) {
      return this.interactWithNpc(npc, events);
    }

    // Unlock locked terrain if adjacent
    const terrain = lvl.getTerrain(cell);
    const reqKey = getRequiredKeyForTerrain(terrain);
    if (reqKey && dist <= 1) {
      if (this.hero.belongings.keys[reqKey] > 0) {
        this.hero.belongings.keys[reqKey] -= 1;
        const u = unlockTerrain(lvl, cell);
        events.push(
          { type: 'sound', soundId: u.soundId ?? SOUND_IDS.UNLOCK, pos },
          { type: 'tile_updated', pos, terrain: u.newTerrain, vis: lvl.getTileVisState(cell) },
        );
        return { ok: true, timeSpent: 1.0 };
      }
      return { ok: false, timeSpent: 0, reasonKey: 'actors.hero.hero.locked_door' };
    }

    // Magic Well -> full heal + satisfy hunger!
    if (terrain === TERRAIN_IDS.WELL && dist <= 1) {
      lvl.setTerrain(cell, TERRAIN_IDS.EMPTY_WELL);
      this.hero.hp = this.hero.maxHp;
      satisfyHunger(this.hero.hunger, 450);
      removeBuff(this.hero.buffs, 'bleeding');
      removeBuff(this.hero.buffs, 'poison');
      removeBuff(this.hero.buffs, 'ooze');
      events.push(
        { type: 'sound', soundId: SOUND_IDS.DRINK, pos },
        { type: 'tile_updated', pos, terrain: TERRAIN_IDS.EMPTY_WELL, vis: lvl.getTileVisState(cell) },
        buildFloatingTextEvent(lvl.cellToPos(this.hero.pos), 'FULL HP', 'positive', FLOATING_TEXT_ICON_IDS.HEALING),
      );
      return { ok: true, timeSpent: 1.0 };
    }

    // Heap / Chest / Tomb interaction (must be on cell or adjacent for chest/tomb)
    const heap = floor.heaps.get(cell);
    if (heap && dist <= 1) {
      if (heap.heapType === 'locked_chest') {
        if (this.hero.belongings.keys.golden <= 0) {
          return { ok: false, timeSpent: 0, reasonKey: 'items.heap.locked_chest' };
        }
        this.hero.belongings.keys.golden -= 1;
        heap.heapType = 'heap';
        events.push({ type: 'sound', soundId: SOUND_IDS.UNLOCK, pos });
      } else if (heap.heapType === 'crystal_chest') {
        if (this.hero.belongings.keys.crystal <= 0) {
          return { ok: false, timeSpent: 0, reasonKey: 'items.heap.crystal_chest' };
        }
        this.hero.belongings.keys.crystal -= 1;
        heap.heapType = 'heap';
        events.push({ type: 'sound', soundId: SOUND_IDS.UNLOCK, pos });
      } else if (heap.heapType === 'chest' || heap.heapType === 'tomb' || heap.heapType === 'skeleton') {
        const sfx = heap.heapType === 'tomb' ? SOUND_IDS.TOMB : SOUND_IDS.UNLOCK;
        heap.heapType = 'heap';
        events.push({ type: 'sound', soundId: sfx, pos });
      }

      // Collect top item into hero belongings
      const top = heap.items[heap.items.length - 1];
      if (top) {
        const res = this.hero.belongings.collect(top);
        if (!res.collected) {
          events.push({ type: 'log', messageKey: res.reasonKey ?? 'items.item.pack_full', color: 'warning' });
          return { ok: false, timeSpent: 0, reasonKey: res.reasonKey };
        }
        heap.items.pop();
        if (res.dewHealed) {
          this.hero.heal(Math.max(1, Math.round(this.hero.maxHp * 0.05)));
        }
        const sfx =
          top.itemTypeId === 'gold'
            ? SOUND_IDS.GOLD
            : top.itemTypeId === 'dewdrop'
              ? SOUND_IDS.DEWDROP
              : SOUND_IDS.ITEM;
        events.push({ type: 'sound', soundId: sfx, pos });
        if (heap.items.length === 0) {
          floor.heaps.delete(cell);
          events.push({ type: 'item_heap_updated', pos, topItemSpriteId: null, count: 0, heapType: 'heap' });
        } else {
          const nextTop = heap.items[heap.items.length - 1]!;
          events.push({
            type: 'item_heap_updated',
            pos,
            topItemSpriteId: getItemTemplate(nextTop.itemTypeId).spriteId,
            count: heap.items.length,
            heapType: heap.heapType,
          });
        }
        return { ok: true, timeSpent: 1.0 };
      }
    }

    return { ok: false, timeSpent: 0, reasonKey: 'mod.interact.nothing' };
  }

  private handleUseItem(
    itemId: string,
    rawAction: string,
    targetCell: GridPos | undefined,
    events: DomainEvent[],
  ): { ok: boolean; timeSpent: number; reasonKey?: string } {
    const floor = this.dungeon.currentFloor;
    const lvl = floor.level;
    const item = this.hero.belongings.getItemById(itemId);
    if (!item) {
      return { ok: false, timeSpent: 0, reasonKey: 'items.item.not_found' };
    }
    const action = rawAction.trim().toUpperCase();
    const tpl = getItemTemplate(item.itemTypeId);

    if (action === 'EQUIP') {
      const res = this.hero.belongings.equip(item.id);
      if (!res.ok) {
        events.push({ type: 'sound', soundId: SOUND_IDS.CURSED }, { type: 'log', messageKey: res.reasonKey!, color: 'negative' });
        return { ok: false, timeSpent: 0, reasonKey: res.reasonKey };
      }
      if (res.cursedTriggered) {
        events.push({ type: 'sound', soundId: SOUND_IDS.CURSED }, { type: 'log', messageKey: 'items.equipableitem.cursed', color: 'negative' });
      } else {
        events.push({ type: 'sound', soundId: SOUND_IDS.ITEM });
      }
      if (this.hero.hasInsufficientStrWarning()) {
        events.push({ type: 'log', messageKey: 'items.equipableitem.insufficient_str', color: 'warning' });
      }
      return { ok: true, timeSpent: 1.0 };
    }

    if (action === 'UNEQUIP') {
      const res = this.hero.belongings.unequip(item.id);
      if (!res.ok) {
        events.push({ type: 'sound', soundId: SOUND_IDS.CURSED }, { type: 'log', messageKey: res.reasonKey!, color: 'negative' });
        return { ok: false, timeSpent: 0, reasonKey: res.reasonKey };
      }
      events.push({ type: 'sound', soundId: SOUND_IDS.ITEM });
      return { ok: true, timeSpent: 1.0 };
    }

    if (action === 'DROP') {
      if (item.equipped) {
        const un = this.hero.belongings.unequip(item.id);
        if (!un.ok) {
          events.push({ type: 'sound', soundId: SOUND_IDS.CURSED });
          return { ok: false, timeSpent: 0, reasonKey: un.reasonKey };
        }
      }
      const dropped = this.hero.belongings.consumeItem(item.id, 1);
      if (!dropped) return { ok: false, timeSpent: 0, reasonKey: 'items.item.not_found' };
      const heap = this.dungeon.dropItem(floor, this.hero.pos, dropped);
      events.push(
        { type: 'sound', soundId: SOUND_IDS.ITEM, pos: lvl.cellToPos(this.hero.pos) },
        {
          type: 'item_heap_updated',
          pos: lvl.cellToPos(this.hero.pos),
          topItemSpriteId: tpl.spriteId,
          count: heap.items.length,
          heapType: heap.heapType,
        },
      );
      return { ok: true, timeSpent: 1.0 };
    }

    if (action === 'STEALTH' && item.itemTypeId === 'cloak_of_shadows') {
      const res = this.hero.toggleCloakOfShadows();
      if (!res.ok) return { ok: false, timeSpent: 0, reasonKey: res.reasonKey };
      events.push({ type: 'sound', soundId: SOUND_IDS.MELD });
      return { ok: true, timeSpent: 0 };
    }

    if (action === 'ABILITY') {
      return this.handleWeaponAbility(targetCell, events);
    }

    if (action === 'CAST' && item.itemTypeId === 'holy_tome') {
      return this.handleCastClericSpell('guiding_light', targetCell, events);
    }

    if (action === 'DRINK' && item.itemTypeId === 'waterskin') {
      const res = this.hero.belongings.drinkWaterskin(this.hero.hp, this.hero.maxHp);
      if (res.dropsConsumed <= 0) {
        return { ok: false, timeSpent: 0, reasonKey: 'items.waterskin.empty_or_full' };
      }
      this.hero.heal(res.healed);
      events.push(
        { type: 'sound', soundId: SOUND_IDS.DRINK },
        buildFloatingTextEvent(
          lvl.cellToPos(this.hero.pos),
          `+${res.healed}`,
          'positive',
          FLOATING_TEXT_ICON_IDS.HEALING,
        ),
      );
      return { ok: true, timeSpent: 1.0 };
    }

    if (action === 'EAT' && tpl.category === 'food') {
      this.hero.belongings.consumeItem(item.id, 1);
      const sat = item.itemTypeId === 'pasty' ? 450 : item.itemTypeId === 'ration' ? 300 : 150;
      satisfyHunger(this.hero.hunger, sat);
      events.push(
        { type: 'sound', soundId: SOUND_IDS.EAT },
        { type: 'log', messageKey: 'items.food.food.eat_msg', color: 'positive' },
      );
      return { ok: true, timeSpent: 3.0 };
    }

    if (action === 'LIGHT' && item.itemTypeId === 'torch') {
      this.hero.belongings.consumeItem(item.id, 1);
      applyBuff(this.hero.buffs, 'light', TORCH_LIGHT_DURATION);
      events.push(
        { type: 'sound', soundId: SOUND_IDS.BURNING },
        { type: 'log', messageKey: 'items.torch.lit', color: 'positive' },
      );
      return { ok: true, timeSpent: 1.0 };
    }

    if (action === 'INSCRIBE' && item.itemTypeId === 'arcane_stylus') {
      const arm = this.hero.belongings.armor;
      if (!arm) return { ok: false, timeSpent: 0, reasonKey: 'items.stylus.no_armor' };
      this.hero.belongings.consumeItem(item.id, 1);
      arm.glyph = this.rng.oneOf(['swiftness', 'brimstone', 'camouflage', 'potential', 'stone']);
      events.push(
        { type: 'sound', soundId: SOUND_IDS.BURNING },
        { type: 'log', messageKey: 'items.stylus.inscribed', color: 'positive' },
      );
      return { ok: true, timeSpent: 2.0 };
    }

    if (action === 'DRINK' && tpl.category === 'potion') {
      return this.drinkPotion(item, events);
    }

    if (action === 'READ' && tpl.category === 'scroll') {
      return this.readScroll(item, events);
    }

    if ((action === 'ZAP' || action === 'SHOOT' || action === 'THROW') && targetCell) {
      return this.handleRangedItemUse(item, action, targetCell, events);
    }

    return { ok: false, timeSpent: 0, reasonKey: 'mod.item.invalid_action' };
  }

  private drinkPotion(
    item: ItemInstance,
    events: DomainEvent[],
  ): { ok: boolean; timeSpent: number; reasonKey?: string } {
    const floor = this.dungeon.currentFloor;
    const heroPos = floor.level.cellToPos(this.hero.pos);
    this.hero.belongings.consumeItem(item.id, 1);
    this.itemStatus.identify(item.itemTypeId);
    events.push({ type: 'sound', soundId: SOUND_IDS.DRINK });

    switch (item.itemTypeId) {
      case 'potion_healing': {
        const healed = this.hero.heal(this.hero.maxHp);
        removeBuff(this.hero.buffs, 'poison');
        removeBuff(this.hero.buffs, 'bleeding');
        removeBuff(this.hero.buffs, 'cripple');
        removeBuff(this.hero.buffs, 'weakness');
        events.push(buildFloatingTextEvent(heroPos, `+${healed}`, 'positive', FLOATING_TEXT_ICON_IDS.HEALING));
        break;
      }
      case 'potion_strength': {
        this.hero.strength += 1;
        events.push(buildFloatingTextEvent(heroPos, '+1 STR', 'positive', FLOATING_TEXT_ICON_IDS.STRENGTH));
        break;
      }
      case 'potion_invisibility':
        applyBuff(this.hero.buffs, 'invisibility', 20);
        break;
      case 'potion_levitation':
        applyBuff(this.hero.buffs, 'levitation', 20);
        break;
      case 'potion_mind_vision':
        applyBuff(this.hero.buffs, 'mind_vision', 20);
        break;
      case 'potion_haste':
        applyBuff(this.hero.buffs, 'haste', 20);
        break;
      case 'potion_purity':
        removeBuff(this.hero.buffs, 'toxic_gas');
        removeBuff(this.hero.buffs, 'ooze');
        applyBuff(this.hero.buffs, 'bless', 20);
        break;
      case 'potion_experience': {
        const res = this.hero.earnExp(this.hero.maxExp);
        if (res.leveledUp > 0) events.push({ type: 'sound', soundId: SOUND_IDS.LEVELUP });
        break;
      }
      case 'elixir_feather_fall':
        applyBuff(this.hero.buffs, 'feather_fall', 50);
        break;
      case 'potion_liquid_flame':
        applyBuff(this.hero.buffs, 'burning', 8);
        break;
      case 'potion_frost':
        applyBuff(this.hero.buffs, 'chill', 10);
        break;
      case 'potion_toxic_gas':
        floor.toxicGas.seed(this.hero.pos, 60);
        events.push({ type: 'sound', soundId: SOUND_IDS.GAS });
        break;
      case 'potion_paralytic_gas':
        applyBuff(this.hero.buffs, 'paralysis', 5);
        break;
    }

    return { ok: true, timeSpent: 1.0 };
  }

  private readScroll(
    item: ItemInstance,
    events: DomainEvent[],
  ): { ok: boolean; timeSpent: number; reasonKey?: string } {
    if (this.hero.isBlind) {
      return { ok: false, timeSpent: 0, reasonKey: 'items.scrolls.scroll.blinded' };
    }
    const floor = this.dungeon.currentFloor;
    const lvl = floor.level;
    this.hero.belongings.consumeItem(item.id, 1);
    this.itemStatus.identify(item.itemTypeId);
    events.push({ type: 'sound', soundId: SOUND_IDS.READ });

    switch (item.itemTypeId) {
      case 'scroll_identify': {
        const unid = this.hero.belongings.items.find((it) => !it.identified || !this.itemStatus.isKnown(it.itemTypeId));
        if (unid) {
          unid.identified = true;
          unid.cursedKnown = true;
          this.itemStatus.identify(unid.itemTypeId);
        }
        break;
      }
      case 'scroll_upgrade': {
        const target = this.hero.belongings.weapon ?? this.hero.belongings.armor;
        if (target) {
          target.level += 1;
          target.cursed = false;
          target.identified = true;
        }
        break;
      }
      case 'scroll_remove_curse': {
        for (const it of this.hero.belongings.items) {
          it.cursed = false;
          it.cursedKnown = true;
        }
        break;
      }
      case 'scroll_magic_mapping': {
        const discovered = lvl.revealMap();
        for (const c of discovered) {
          events.push({
            type: 'tile_updated',
            pos: lvl.cellToPos(c),
            terrain: lvl.getTerrain(c),
            vis: lvl.getTileVisState(c),
          });
        }
        events.push({ type: 'sound', soundId: SOUND_IDS.SECRET });
        break;
      }
      case 'scroll_teleportation': {
        const cands: number[] = [];
        const occ = this.getOccupiedCells(floor);
        for (let i = 0; i < lvl.length; i++) {
          if (lvl.passable[i] === 1 && lvl.pit[i] === 0 && !occ.has(i)) cands.push(i);
        }
        if (cands.length > 0) {
          const from = lvl.cellToPos(this.hero.pos);
          this.hero.pos = this.rng.oneOf(cands);
          events.push(
            { type: 'sound', soundId: SOUND_IDS.TELEPORT },
            { type: 'hero_moved', from, to: lvl.cellToPos(this.hero.pos), durationTicks: 1, terrain: lvl.getTerrain(this.hero.pos) },
          );
        }
        break;
      }
      case 'scroll_rage': {
        for (const mob of floor.mobs) {
          if (mob.alive && !mob.isNpc) mob.beckon(this.hero.pos);
        }
        events.push({ type: 'sound', soundId: SOUND_IDS.CHALLENGE });
        break;
      }
      case 'scroll_lullaby': {
        for (const mob of this.getVisibleMobs(floor)) {
          if (!mob.isNpc) {
            mob.aiState = 'sleeping';
            mob.anim = 'sleep';
            if (mob.mobType === 'goo') mob.pumpedUp = 0;
          }
        }
        events.push({ type: 'sound', soundId: SOUND_IDS.LULLABY });
        break;
      }
      case 'scroll_terror': {
        for (const mob of this.getVisibleMobs(floor)) {
          if (!mob.isNpc) applyMobTerror(mob, 20);
        }
        events.push({ type: 'sound', soundId: SOUND_IDS.READ });
        break;
      }
      case 'scroll_recharging': {
        applyBuff(this.hero.buffs, 'recharging', 30);
        events.push({ type: 'sound', soundId: SOUND_IDS.CHARGEUP });
        break;
      }
      case 'scroll_retribution': {
        for (const mob of this.getVisibleMobs(floor)) {
          if (!mob.isNpc) {
            const dmg = Math.max(4, Math.round((this.hero.maxHp - this.hero.hp) * 0.8 + 6));
            mob.takeDamage(dmg);
            this.handlePostMobDamage(floor, mob, events);
          }
        }
        events.push({ type: 'sound', soundId: SOUND_IDS.BLAST });
        break;
      }
      case 'scroll_mirror_image':
      case 'scroll_transmutation':
        events.push({ type: 'sound', soundId: SOUND_IDS.CHARMS });
        break;
    }

    return { ok: true, timeSpent: 1.0 };
  }

  private handleRangedItemUse(
    item: ItemInstance,
    action: string,
    targetPos: GridPos,
    events: DomainEvent[],
  ): { ok: boolean; timeSpent: number; reasonKey?: string } {
    const floor = this.dungeon.currentFloor;
    const lvl = floor.level;
    if (!lvl.inBounds(targetPos.x, targetPos.y)) {
      return { ok: false, timeSpent: 0, reasonKey: 'mod.error.out_of_bounds' };
    }
    const targetCell = lvl.cellIndex(targetPos.x, targetPos.y);
    const tpl = getItemTemplate(item.itemTypeId);
    const isMagic = tpl.category === 'wand' || item.itemTypeId === 'mages_staff';

    if (isMagic) {
      if ((item.charges ?? 0) < 1) {
        return { ok: false, timeSpent: 0, reasonKey: 'items.wands.wand.fizzles' };
      }
      item.charges = Math.max(0, (item.charges ?? 0) - 1);
    } else if (item.itemTypeId !== 'spirit_bow') {
      // Throw consumable / missile
      this.hero.belongings.consumeItem(item.id, 1);
    }

    this.hero.breakStealth();

    const mobCells = new Set<number>(floor.mobs.filter((m) => m.alive).map((m) => m.pos));
    const ray = castBallistica(
      lvl,
      this.hero.pos,
      targetCell,
      isMagic ? BALLISTICA_FLAGS.MAGIC_BOLT : BALLISTICA_FLAGS.PROJECTILE,
      mobCells,
    );

    const hitMob = this.getMobAt(floor, ray.collisionPos);
    events.push({
      type: 'sound',
      soundId: isMagic ? SOUND_IDS.ZAP : tpl.hitSound ?? SOUND_IDS.HIT_ARROW,
      pos: lvl.cellToPos(ray.collisionPos),
    });

    if (hitMob && !hitMob.isNpc) {
      const isSurprise = hitMob.isSurprisedByHero(lvl, this.hero.pos, false);
      // Great Crab parries wand / Cleric spell damage when seeing visible hero!
      const defSkill = hitMob.effectiveDefenseSkill(false, isSurprise);
      const bounds = getWeaponDamageBounds(item, this.hero.level);
      const raw = this.rng.normalIntRange(bounds.min, bounds.max);
      const dr = isMagic ? 0 : hitMob.drMax > 0 ? this.rng.normalIntRange(hitMob.drMin, hitMob.drMax) : 0;

      const res = resolveAttack({
        attackSkill: this.hero.attackSkill,
        defenseSkill: defSkill,
        rawDamage: raw,
        drRoll: dr,
        isSurprise,
        isMagic,
        isTargetSlime: hitMob.isSlime,
        weaponHitSound: tpl.hitSound,
        rng: this.rng,
      });

      const mPos = lvl.cellToPos(hitMob.pos);
      events.push(
        buildFloatingTextEvent(mPos, res.floatingText.text, res.floatingText.color, res.floatingText.iconId),
      );
      if (res.hit) {
        hitMob.flashState = 'hit';
        hitMob.aggroOnDamage(this.hero.pos);
        hitMob.takeDamage(res.effectiveDamage);
        if (item.itemTypeId === 'wand_frost') applyBuff(hitMob.buffs, 'chill', 6);
        if (item.itemTypeId === 'wand_fireblast') applyBuff(hitMob.buffs, 'burning', 6);
        this.handlePostMobDamage(floor, hitMob, events);
      }
    } else if (action === 'THROW' && tpl.category === 'potion') {
      // Shatter thrown potion at collision cell!
      events.push({ type: 'sound', soundId: SOUND_IDS.SHATTER, pos: lvl.cellToPos(ray.collisionPos) });
      if (item.itemTypeId === 'potion_toxic_gas') {
        floor.toxicGas.seed(ray.collisionPos, 80);
      }
    } else if (action === 'THROW' && tpl.category === 'missile' && item.itemTypeId !== 'spirit_bow') {
      // Thrown missile drops on ground
      const dropped = createItemInstance(this.dungeon.allocateItemId('mis'), item.itemTypeId, {
        level: item.level,
        identified: item.identified,
      });
      const heap = this.dungeon.dropItem(floor, ray.collisionPos, dropped);
      events.push({
        type: 'item_heap_updated',
        pos: lvl.cellToPos(ray.collisionPos),
        topItemSpriteId: tpl.spriteId,
        count: heap.items.length,
        heapType: heap.heapType,
      });
    }

    return { ok: true, timeSpent: 1.0 };
  }

  private handleCastClericSpell(
    spellId: string,
    targetCell: GridPos | undefined,
    events: DomainEvent[],
  ): { ok: boolean; timeSpent: number; reasonKey?: string } {
    const validSpells: readonly ClericSpellId[] = ['guiding_light', 'holy_weapon', 'holy_ward'];
    if (!validSpells.includes(spellId as ClericSpellId)) {
      return { ok: false, timeSpent: 0, reasonKey: 'actors.hero.spells.unknown' };
    }
    const chargeRes = this.hero.consumeHolyTomeCharge();
    if (!chargeRes.ok) {
      return { ok: false, timeSpent: 0, reasonKey: chargeRes.reasonKey };
    }

    const floor = this.dungeon.currentFloor;
    const lvl = floor.level;
    events.push({ type: 'sound', soundId: SOUND_IDS.READ });

    if (spellId === 'holy_weapon') {
      applyBuff(this.hero.buffs, 'holy_weapon', 50);
      events.push({ type: 'log', messageKey: 'actors.hero.spells.holyweapon.cast', color: 'positive' });
      return { ok: true, timeSpent: 1.0 };
    }
    if (spellId === 'holy_ward') {
      applyBuff(this.hero.buffs, 'holy_ward', 50);
      events.push({ type: 'log', messageKey: 'actors.hero.spells.holyward.cast', color: 'positive' });
      return { ok: true, timeSpent: 1.0 };
    }

    // Guiding Light: fires magic bolt illuminating + dealing light damage + granting guiding_light accuracy buff!
    applyBuff(this.hero.buffs, 'guiding_light', 5);
    if (targetCell && lvl.inBounds(targetCell.x, targetCell.y)) {
      const targetIdx = lvl.cellIndex(targetCell.x, targetCell.y);
      const mobCells = new Set<number>(floor.mobs.filter((m) => m.alive).map((m) => m.pos));
      const ray = castBallistica(lvl, this.hero.pos, targetIdx, BALLISTICA_FLAGS.MAGIC_BOLT, mobCells);
      const hitMob = this.getMobAt(floor, ray.collisionPos);
      if (hitMob && !hitMob.isNpc) {
        const isSurprise = hitMob.isSurprisedByHero(lvl, this.hero.pos, this.hero.isInvisible);
        const defSkill = hitMob.effectiveDefenseSkill(this.hero.isInvisible, isSurprise);
        const res = resolveAttack({
          attackSkill: this.hero.attackSkill,
          defenseSkill: defSkill,
          rawDamage: this.rng.normalIntRange(2, 6 + this.hero.level),
          drRoll: 0,
          isMagic: true,
          isSurprise,
          isTargetSlime: hitMob.isSlime,
          weaponHitSound: SOUND_IDS.HIT_MAGIC,
          rng: this.rng,
        });
        events.push(
          buildFloatingTextEvent(
            lvl.cellToPos(hitMob.pos),
            res.floatingText.text,
            res.floatingText.color,
            res.floatingText.iconId,
          ),
        );
        if (res.hit) {
          hitMob.aggroOnDamage(this.hero.pos);
          hitMob.takeDamage(res.effectiveDamage);
          this.handlePostMobDamage(floor, hitMob, events);
        }
      }
    }
    return { ok: true, timeSpent: 1.0 };
  }

  private handleWeaponAbility(
    targetCell: GridPos | undefined,
    events: DomainEvent[],
  ): { ok: boolean; timeSpent: number; reasonKey?: string } {
    const chargeRes = this.hero.consumeWeaponAbilityCharge();
    if (!chargeRes.ok) {
      return { ok: false, timeSpent: 0, reasonKey: chargeRes.reasonKey };
    }
    const floor = this.dungeon.currentFloor;
    const lvl = floor.level;

    // Duelist Rapier Lunge: finds target mob within distance 2, dashes adjacent, strikes with +50% bonus!
    let targetMob: Mob | null = null;
    if (targetCell && lvl.inBounds(targetCell.x, targetCell.y)) {
      targetMob = this.getMobAt(floor, lvl.cellIndex(targetCell.x, targetCell.y));
    }
    if (!targetMob) {
      targetMob =
        this.getVisibleMobs(floor).find(
          (m) => !m.isNpc && lvl.distance(this.hero.pos, m.pos) <= 2,
        ) ?? null;
    }
    if (!targetMob || lvl.distance(this.hero.pos, targetMob.pos) > 2) {
      return { ok: false, timeSpent: 0, reasonKey: 'actors.hero.abilities.no_target' };
    }

    if (lvl.distance(this.hero.pos, targetMob.pos) === 2) {
      // Dash onto intermediate open tile
      const ray = castBallistica(lvl, this.hero.pos, targetMob.pos, BALLISTICA_FLAGS.STOP_SOLID);
      const dashCell = ray.path[1];
      if (dashCell !== undefined && dashCell !== targetMob.pos && isWalkableTerrain(lvl.getTerrain(dashCell))) {
        const from = lvl.cellToPos(this.hero.pos);
        this.hero.pos = dashCell;
        events.push({
          type: 'hero_moved',
          from,
          to: lvl.cellToPos(dashCell),
          durationTicks: 2,
          terrain: lvl.getTerrain(dashCell),
        });
      }
    }

    return this.performHeroMeleeAttack(targetMob, events, { dmgMulti: 1.5, dmgBonus: 2 });
  }

  private triggerTrapAt(floor: FloorState, cell: number, events: DomainEvent[]): void {
    const lvl = floor.level;
    const trap = lvl.traps.get(cell);
    if (!trap || !trap.active) return;

    trap.visible = true;
    if (!trap.reusable) {
      trap.active = false;
      lvl.setTerrain(cell, TERRAIN_IDS.INACTIVE_TRAP);
    } else {
      lvl.setTerrain(cell, TERRAIN_IDS.TRAP);
    }

    const pos = lvl.cellToPos(cell);
    const out = evaluateTrapEffect(trap, floor.depth, this.rng);
    events.push(
      { type: 'sound', soundId: out.soundId, pos },
      { type: 'tile_updated', pos, terrain: lvl.getTerrain(cell), vis: lvl.getTileVisState(cell) },
    );

    if (out.damage > 0) {
      const dealt = this.hero.takeDamage(out.damage);
      events.push(buildFloatingTextEvent(pos, String(dealt), 'negative', FLOATING_TEXT_ICON_IDS.PHYS_DMG));
    }
    if (out.buffId && out.buffTurns) {
      applyBuff(this.hero.buffs, out.buffId, out.buffTurns);
    }
    if (out.gasType === 'toxic_gas' && out.gasVolume) {
      floor.toxicGas.seed(cell, out.gasVolume);
    }
    if (out.alertMobs) {
      for (const m of floor.mobs) {
        if (m.alive && !m.isNpc) m.beckon(cell);
      }
    }
    if (out.teleportTarget) {
      const occ = this.getOccupiedCells(floor);
      const cands: number[] = [];
      for (let i = 0; i < lvl.length; i++) {
        if (lvl.passable[i] === 1 && lvl.pit[i] === 0 && !occ.has(i)) cands.push(i);
      }
      if (cands.length > 0) {
        this.hero.pos = this.rng.oneOf(cands);
      }
    }
  }

  private tryAutoCollectInstantItems(floor: FloorState, cell: number, events: DomainEvent[]): void {
    const heap = floor.heaps.get(cell);
    if (!heap || heap.heapType !== 'heap') return;
    const pos = floor.level.cellToPos(cell);
    let changed = false;

    for (let i = heap.items.length - 1; i >= 0; i--) {
      const it = heap.items[i]!;
      const tpl = getItemTemplate(it.itemTypeId);
      if (tpl.category === 'gold' || tpl.category === 'key' || it.itemTypeId === 'dewdrop') {
        const res = this.hero.belongings.collect(it);
        if (res.collected) {
          heap.items.splice(i, 1);
          changed = true;
          if (res.dewHealed) {
            this.hero.heal(Math.max(1, Math.round(this.hero.maxHp * 0.05)));
          }
          events.push({
            type: 'sound',
            soundId: tpl.category === 'gold' ? SOUND_IDS.GOLD : it.itemTypeId === 'dewdrop' ? SOUND_IDS.DEWDROP : SOUND_IDS.ITEM,
            pos,
          });
        }
      }
    }

    if (changed) {
      if (heap.items.length === 0) {
        floor.heaps.delete(cell);
        events.push({ type: 'item_heap_updated', pos, topItemSpriteId: null, count: 0, heapType: 'heap' });
      } else {
        const top = heap.items[heap.items.length - 1]!;
        events.push({
          type: 'item_heap_updated',
          pos,
          topItemSpriteId: getItemTemplate(top.itemTypeId).spriteId,
          count: heap.items.length,
          heapType: heap.heapType,
        });
      }
    }
  }

  /** Advances the float-time `ActorScheduler` until it is the hero's turn again! */
  private advanceWorldAfterHeroAction(heroTimeSpent: number, events: DomainEvent[]): void {
    const floor = this.dungeon.currentFloor;
    const lvl = floor.level;

    this.scheduler.spend(HERO_ACTOR_ID, heroTimeSpent);
    this.turn = Math.floor(this.scheduler.getTime(HERO_ACTOR_ID) ?? this.turn + 1);

    // Hunger & hero buff ticks proportional to heroTimeSpent (Hunger PAUSED when floor.level.locked!)
    const hungerRes = tickHunger(this.hero.hunger, {
      turns: heroTimeSpent,
      maxHp: this.hero.maxHp,
      floorLocked: lvl.locked,
      wellFed: hasBuff(this.hero.buffs, 'well_fed'),
    });
    if (hungerRes.stateChanged) {
      events.push({
        type: 'log',
        messageKey: hungerRes.newState === 'starving' ? 'actors.buffs.hunger.onstarving' : 'actors.buffs.hunger.onhungry',
        color: hungerRes.newState === 'starving' ? 'negative' : 'warning',
      });
    }
    if (hungerRes.starvationDamage > 0) {
      this.hero.takeDamage(hungerRes.starvationDamage);
      events.push(
        buildFloatingTextEvent(
          lvl.cellToPos(this.hero.pos),
          String(hungerRes.starvationDamage),
          'negative',
          FLOATING_TEXT_ICON_IDS.HUNGER,
        ),
      );
    }

    const dotDamages = tickBuffs(this.hero.buffs, {
      turns: heroTimeSpent,
      inWater: lvl.getTerrain(this.hero.pos) === TERRAIN_IDS.WATER,
      depth: floor.depth,
    });
    for (const d of dotDamages) {
      const dealt = this.hero.takeDamage(d.damage);
      events.push(
        buildFloatingTextEvent(
          lvl.cellToPos(this.hero.pos),
          String(dealt),
          'negative',
          d.buffId === 'ooze'
            ? FLOATING_TEXT_ICON_IDS.OOZE
            : d.buffId === 'burning'
              ? FLOATING_TEXT_ICON_IDS.BURNING
              : d.buffId === 'poison'
                ? FLOATING_TEXT_ICON_IDS.POISON
                : FLOATING_TEXT_ICON_IDS.BLEEDING,
        ),
      );
    }

    this.hero.tickPassiveSystems(heroTimeSpent, hungerRes.newState === 'starving');

    // Run scheduler until HERO_ACTOR_ID is next (safety cap prevents infinite loops)
    let safetySteps = 0;
    while (this.hero.alive && safetySteps < 256) {
      const next = this.scheduler.peekNext();
      if (!next || next.id === HERO_ACTOR_ID) {
        this.scheduler.stepNext();
        break;
      }
      this.scheduler.stepNext();
      safetySteps++;

      if (next.id === BLOB_ACTOR_ID) {
        this.tickBlobsAndRespawner(floor, events);
        this.scheduler.spend(BLOB_ACTOR_ID, 1.0);
        continue;
      }

      const mob = floor.mobs.find((m) => m.id === next.id);
      if (!mob || !mob.alive || mob.isNpc) {
        this.scheduler.remove(next.id);
        continue;
      }

      // Tick mob buffs
      const mobDots = tickBuffs(mob.buffs, {
        turns: 1.0,
        inWater: lvl.getTerrain(mob.pos) === TERRAIN_IDS.WATER,
        depth: floor.depth,
      });
      for (const md of mobDots) {
        mob.takeDamage(md.damage);
      }
      if (!mob.alive) {
        this.handlePostMobDamage(floor, mob, events);
        continue;
      }

      const outcome = executeMobTurn({
        mob,
        level: lvl,
        heroPos: this.hero.pos,
        heroDefenseSkill: this.hero.defenseSkill,
        heroDrRoll: this.hero.rollArmorDr(this.rng),
        heroInvisible: this.hero.isInvisible,
        heroBlessed: hasBuff(this.hero.buffs, 'bless'),
        occupiedCells: this.getOccupiedCells(floor),
        rng: this.rng,
      });

      this.scheduler.spend(mob.id, outcome.timeSpent);

      if (outcome.lockedFloor) {
        events.push(
          { type: 'music', trackId: this.dungeon.getMusicTrackForDepth(floor.depth, true), fadeSeconds: 1.0 },
          {
            type: 'boss_bar',
            visible: true,
            nameKey: mob.nameKey,
            hp: mob.hp,
            maxHp: mob.maxHp,
            enraged: mob.enraged,
          },
        );
      }

      if (outcome.movedFrom !== undefined && outcome.movedTo !== undefined) {
        // Mob opening/closing doors
        const mFrom = lvl.cellToPos(outcome.movedFrom);
        const mTo = lvl.cellToPos(outcome.movedTo);
        const closed = leaveDoor(lvl, outcome.movedFrom, {
          hasHeapOnCell: floor.heaps.has(outcome.movedFrom),
          remainingCharsOnCell:
            (this.hero.pos === outcome.movedFrom ? 1 : 0) +
            floor.mobs.filter((m) => m.alive && m.pos === outcome.movedFrom).length,
        });
        if (closed.changed) {
          events.push({ type: 'door_toggled', pos: mFrom, open: false });
        }
        const opened = enterDoor(lvl, outcome.movedTo);
        if (opened.changed) {
          events.push({ type: 'door_toggled', pos: mTo, open: true });
        }
        events.push({
          type: 'mob_moved',
          mobId: mob.id,
          from: mFrom,
          to: mTo,
          anim: 'run',
        });
      }

      if (outcome.gooPumpStarted) {
        events.push(
          { type: 'sound', soundId: SOUND_IDS.CHARGEUP, pos: lvl.cellToPos(mob.pos) },
          buildFloatingTextEvent(lvl.cellToPos(mob.pos), '!!!', 'warning', FLOATING_TEXT_ICON_IDS.NO_ICON),
          { type: 'mob_updated', mob: mob.toSnapshot(lvl, lvl.heroFOV[mob.pos] === 1) },
        );
      }

      if (outcome.attackResult) {
        const heroPos = lvl.cellToPos(this.hero.pos);
        events.push(
          { type: 'sound', soundId: outcome.attackResult.soundId, pos: heroPos },
          buildFloatingTextEvent(
            heroPos,
            outcome.attackResult.floatingText.text,
            outcome.attackResult.floatingText.color,
            outcome.attackResult.floatingText.iconId,
          ),
        );
        if (outcome.attackResult.hit) {
          this.hero.takeDamage(outcome.attackResult.effectiveDamage);
          if (outcome.attackProc) {
            applyBuff(this.hero.buffs, outcome.attackProc.buffId, outcome.attackProc.turns, outcome.attackProc.potency);
          }
        }
      }
    }

    if (!this.hero.alive) {
      events.push(
        { type: 'sound', soundId: SOUND_IDS.DEATH },
        {
          type: 'hero_died',
          causeKey: 'actors.hero.hero.death',
          depth: floor.depth,
          level: this.hero.level,
          gold: this.hero.belongings.gold,
        },
        {
          type: 'open_window',
          window: {
            kind: 'death',
            causeKey: 'actors.hero.hero.death',
            depth: floor.depth,
            level: this.hero.level,
            gold: this.hero.belongings.gold,
            heroClass: this.hero.heroClass,
          },
        },
      );
    }
  }

  private tickBlobsAndRespawner(floor: FloorState, events: DomainEvent[]): void {
    const lvl = floor.level;
    // Apply gas damage on occupied tiles before diffusion
    const applyGas = (vol: number, kind: 'toxic_gas' | 'stench_gas'): void => {
      if (vol <= 0) return;
      if (kind === 'toxic_gas') {
        const dmg = Math.max(1, 1 + Math.floor(floor.depth / 5));
        this.hero.takeDamage(dmg);
        events.push(
          buildFloatingTextEvent(lvl.cellToPos(this.hero.pos), String(dmg), 'negative', FLOATING_TEXT_ICON_IDS.TOXIC),
        );
      } else {
        // StenchGas: applies paralysis/coughing & light damage
        applyBuff(this.hero.buffs, 'ooze', 5);
      }
    };

    applyGas(floor.toxicGas.volumeAt(this.hero.pos), 'toxic_gas');
    applyGas(floor.stenchGas.volumeAt(this.hero.pos), 'stench_gas');

    for (const mob of floor.mobs) {
      if (!mob.alive || mob.isNpc) continue;
      if (floor.toxicGas.volumeAt(mob.pos) > 0) {
        mob.takeDamage(Math.max(1, 1 + Math.floor(floor.depth / 5)));
        this.handlePostMobDamage(floor, mob, events);
      }
      // Fetid Rat is immune to StenchGas!
      if (mob.alive && mob.mobType !== 'fetid_rat' && floor.stenchGas.volumeAt(mob.pos) > 0) {
        applyBuff(mob.buffs, 'paralysis', 2);
      }
    }

    floor.toxicGas.tick(lvl.width, lvl.height, lvl.solid);
    floor.stenchGas.tick(lvl.width, lvl.height, lvl.solid);

    const respawned = this.dungeon.tickRespawner(floor, this.hero.pos, 1.0, this.rng);
    if (respawned) {
      this.scheduler.add(respawned.id, ACTOR_PRIORITY.MOB, 1.0);
      events.push({
        type: 'mob_spawned',
        mob: respawned.toSnapshot(lvl, lvl.heroFOV[respawned.pos] === 1),
      });
    }
  }

  private refreshFovAndHud(events: DomainEvent[]): void {
    const floor = this.dungeon.currentFloor;
    const fov = updateHeroFov(floor.level, this.hero.pos, {
      hasTorchLight: this.hero.hasTorchLight,
      isBlind: this.hero.isBlind,
    });
    const visibleMobs = this.getVisibleMobs(floor);
    events.push(
      {
        type: 'fov_updated',
        viewDistance: fov.viewDistance,
        isDarkFloor: floor.level.feeling === 'dark',
        hasTorch: this.hero.hasTorchLight,
        isBlind: this.hero.isBlind,
        changedTiles: fov.changedTiles,
        visibleMobIds: visibleMobs.map((m) => m.id),
      },
      { type: 'hud_dirty', hud: this.getHudSnapshot() },
    );
  }

  serialize(): string {
    const payload: SerializedSession = {
      version: 1,
      seed: this.seed,
      locale: this.locale,
      turn: this.turn,
      rng: this.rng.serialize(),
      itemStatus: this.itemStatus.serialize(),
      hero: this.hero.serialize(),
      dungeon: this.dungeon.serialize(),
      scheduler: this.scheduler.serialize(),
      pendingChasmCell: this.pendingChasmCell,
      pendingFallIntoPit: this.pendingFallIntoPit,
      lastSubtitle: this.lastSubtitle,
    };
    return JSON.stringify(payload);
  }

  static deserialize(json: string): SpdGameSession {
    const data = JSON.parse(json) as SerializedSession;
    const s = new SpdGameSession(
      {
        seed: data.seed,
        heroClass: data.hero.heroClass,
        locale: data.locale,
      },
      true,
    );
    s.turn = data.turn;
    s.rng = SeededRng.deserialize(data.rng);
    s.itemStatus = ItemStatusHandler.deserialize(data.itemStatus);
    s.hero = Hero.deserialize(data.hero);
    s.dungeon = Dungeon.deserialize(data.dungeon);
    s.scheduler = ActorScheduler.deserialize(data.scheduler);
    s.pendingChasmCell = data.pendingChasmCell;
    s.pendingFallIntoPit = data.pendingFallIntoPit;
    s.lastSubtitle = data.lastSubtitle;
    return s;
  }
}

export function createGameSession(opts: CreateGameSessionOptions = {}): SpdGameSession {
  return new SpdGameSession(opts);
}
