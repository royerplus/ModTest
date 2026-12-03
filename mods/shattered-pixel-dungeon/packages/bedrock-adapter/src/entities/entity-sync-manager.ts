/**
 * F15 — `EntitySyncManager`: 2.5D Mob, NPC, and Item/Prop Entity Synchronizer.
 *
 * Responsibilities:
 *  - Syncs all `MobSnapshot`s and `HeapSnapshot`s onto exact `2×2×4` tile centers
 *    via `tileToWorldCenter(arenaOrigin, tx, ty)`.
 *  - Drives synced Bedrock entity properties (`spd:anim_state`, `spd:flash_state`,
 *    `spd:enraged`, `spd:hovered`, `spd:in_fov`) with write deduplication and automatic
 *    `4`-tick transient hit-flash reset.
 *  - Smoothly interpolates `mob_moved` steps over `4` ticks with a subtle hop arc
 *    (`+0.12 * sin(pi * t)`) and damped turn-to-face yaw toward the hero so 3-layer
 *    2.5D extruded silhouettes show genuine volumetric depth instead of flat billboarding.
 *  - Enforces strict per-player FOV visibility masking via
 *    `player.setPropertyOverrideForEntity(entity, 'spd:in_fov', visible)` (zero wall-hack spoilers!).
 *  - Exposes reverse lookup maps (`getMobIdByEntityId`, `getHeapPosByEntityId`) for M4 input.
 */

import {
  ENTITY_IDS,
  ENTITY_PROPERTY_IDS,
  SPATIAL_CONSTANTS,
  tileToWorldCenter,
  type GridPos,
  type HeapSnapshot,
  type HeapType,
  type MobAnimState,
  type MobFlashState,
  type MobSnapshot,
  type Vec3,
} from '@spd/shared';
import type {
  BedrockDimensionLike,
  BedrockEntityLike,
  BedrockPlayerLike,
  BedrockRuntime,
} from '../runtime/bedrock-types.ts';

export const MOB_STEP_INTERP_TICKS = SPATIAL_CONSTANTS.STEP_INTERP_TICKS; // 4
export const MOB_HIT_FLASH_TICKS = 4;
export const MOB_DEATH_REMOVE_TICKS = 8;

/** Canonical `items.png` (`16×32` cells) UV table verified 1:1 against upstream `ItemSpriteSheet.java`. */
const KNOWN_ITEM_SPRITE_UV: Readonly<Record<string, readonly [number, number]>> = {
  // Uncollectible (`xy(3, 2)` -> v=1)
  gold: [2, 1],
  dewdrop: [5, 1],
  // Misc consumables (`xy(1, 4)` -> v=3)
  arcane_stylus: [1, 3],
  stylus: [1, 3],
  broken_seal: [2, 3],
  torch: [3, 3],
  iron_key: [7, 3],
  golden_key: [8, 3],
  crystal_key: [9, 3],
  worn_key: [10, 3],
  // Tier 1 & Tier 2 melee weapons (`xy(1, 7)` / `xy(9, 7)` -> v=6)
  worn_shortsword: [0, 6],
  cudgel: [1, 6],
  gloves: [2, 6],
  rapier: [3, 6],
  dagger: [4, 6],
  mages_staff: [5, 6],
  shortsword: [8, 6],
  hand_axe: [9, 6],
  spear: [10, 6],
  quarterstaff: [11, 6],
  dirk: [12, 6],
  // Missile weapons & Spirit Bow (`xy(1, 10)` -> v=9)
  spirit_bow: [0, 9],
  throwing_spike: [1, 9],
  throwing_knife: [2, 9],
  throwing_stone: [3, 9],
  fishing_spear: [4, 9],
  // Armor (`xy(1, 12)` -> v=11)
  cloth_armor: [0, 11],
  leather_armor: [1, 11],
  mail_armor: [2, 11],
  // Wands (`xy(1, 14)` -> v=13)
  wand_magic_missile: [0, 13],
  wand_fireblast: [1, 13],
  wand_frost: [2, 13],
  wand_lightning: [3, 13],
  // Rings (`xy(1, 15)` -> v=14)
  ring_accuracy: [0, 14],
  ring_arcana: [1, 14],
  ring_elements: [2, 14],
  ring_energy: [3, 14],
  ring_evasion: [4, 14],
  ring_force: [5, 14],
  ring_furor: [6, 14],
  ring_haste: [7, 14],
  ring_might: [8, 14],
  ring_sharpshooting: [9, 14],
  ring_tenacity: [10, 14],
  ring_wealth: [11, 14],
  // Artifacts (`xy(1, 16)` -> v=15..16)
  cloak_of_shadows: [0, 15],
  holy_tome: [7, 16],
  // Scrolls (`xy(1, 20)` -> v=19)
  scroll_kaunan: [0, 19],
  scroll_identify: [0, 19],
  scroll_sowilo: [1, 19],
  scroll_upgrade: [1, 19],
  scroll_laguz: [2, 19],
  scroll_remove_curse: [2, 19],
  scroll_yngvi: [3, 19],
  scroll_magic_mapping: [3, 19],
  scroll_gyfu: [4, 19],
  scroll_teleportation: [4, 19],
  scroll_raido: [5, 19],
  scroll_rage: [5, 19],
  scroll_isaz: [6, 19],
  scroll_lullaby: [6, 19],
  scroll_mannaz: [7, 19],
  scroll_mirror_image: [7, 19],
  scroll_naudiz: [8, 19],
  scroll_recharging: [8, 19],
  scroll_berkanan: [9, 19],
  scroll_retribution: [9, 19],
  scroll_odal: [10, 19],
  scroll_terror: [10, 19],
  scroll_tiwaz: [11, 19],
  scroll_transmutation: [11, 19],
  // Potions (`xy(1, 23)` -> v=22) + Elixirs (`xy(9, 26)` -> v=25)
  potion_crimson: [0, 22],
  potion_healing: [0, 22],
  potion_amber: [1, 22],
  potion_strength: [1, 22],
  potion_golden: [2, 22],
  potion_liquid_flame: [2, 22],
  potion_jade: [3, 22],
  potion_frost: [3, 22],
  potion_turquoise: [4, 22],
  potion_toxic_gas: [4, 22],
  potion_azure: [5, 22],
  potion_paralytic_gas: [5, 22],
  potion_indigo: [6, 22],
  potion_purity: [6, 22],
  potion_magenta: [7, 22],
  potion_levitation: [7, 22],
  potion_bistre: [8, 22],
  potion_mind_vision: [8, 22],
  potion_charcoal: [9, 22],
  potion_invisibility: [9, 22],
  potion_silver: [10, 22],
  potion_experience: [10, 22],
  potion_ivory: [11, 22],
  potion_haste: [11, 22],
  elixir_feather_fall: [15, 25],
  // Seeds (`xy(1, 25)` -> v=24)
  seed_rotberry: [0, 24],
  seed_firebloom: [1, 24],
  seed_swiftthistle: [2, 24],
  seed_sungrass: [3, 24],
  seed_icecap: [4, 24],
  seed_stormvine: [5, 24],
  seed_sorrowmoss: [6, 24],
  seed_mageroyal: [7, 24],
  seed_earthroot: [8, 24],
  seed_starflower: [9, 24],
  seed_fadeleaf: [10, 24],
  seed_blindweed: [11, 24],
  // Food (`xy(1, 28)` -> v=27)
  mystery_meat: [0, 27],
  chargrilled_meat: [1, 27],
  frozen_carpaccio: [4, 27],
  ration: [5, 27],
  pasty: [6, 27],
  // Quest (`xy(1, 30)` -> v=29)
  goo_blob: [7, 29],
  // Bags & Waterskin (`xy(1, 31)` -> v=30)
  waterskin: [0, 30],
  backpack: [1, 30],
  velvet_pouch: [2, 30],
  scroll_holder: [3, 30],
  potion_bandolier: [4, 30],
  magical_holster: [5, 30],
};

export function resolveItemSpriteUv(spriteId: string): { u: number; v: number } {
  const known = KNOWN_ITEM_SPRITE_UV[spriteId];
  if (known) return { u: known[0], v: known[1] };

  let hash = 2166136261;
  for (let i = 0; i < spriteId.length; i++) {
    hash ^= spriteId.charCodeAt(i);
    hash = Math.imul(hash, 16777619);
  }
  const unsigned = hash >>> 0;
  return { u: unsigned % 16, v: (unsigned >>> 4) % 32 };
}

export function resolveHeapEntityType(heapType: HeapType): string {
  switch (heapType) {
    case 'chest':
    case 'locked_chest':
      return ENTITY_IDS.CHEST;
    case 'crystal_chest':
      return ENTITY_IDS.CRYSTAL_CHEST;
    case 'tomb':
    case 'skeleton':
    case 'remains':
      return ENTITY_IDS.TOMB;
    default:
      return ENTITY_IDS.ITEM_DROP;
  }
}

function normalizeAngleDeg(angle: number): number {
  let a = ((angle + 180) % 360 + 360) % 360 - 180;
  if (a === -180) a = 180;
  return a;
}

function computeYawToward(from: Vec3, to: Vec3): number {
  const dx = to.x - from.x;
  const dz = to.z - from.z;
  if (Math.hypot(dx, dz) < 1e-4) return 0;
  return normalizeAngleDeg((Math.atan2(-dx, dz) * 180) / Math.PI);
}

interface MobInterpolation {
  from: Vec3;
  to: Vec3;
  elapsed: number;
  duration: number;
}

interface TrackedMob {
  readonly mobId: string;
  readonly entityTypeId: string;
  readonly entity: BedrockEntityLike;
  pos: GridPos;
  anim: MobAnimState;
  flash: MobFlashState;
  enraged: boolean;
  inFov: boolean;
  hovered: boolean;
  currentYaw: number;
  interp: MobInterpolation | null;
  flashResetRunId: number | null;
  deathRemoveRunId: number | null;
}

interface TrackedHeap {
  readonly key: string;
  readonly pos: GridPos;
  heapType: HeapType;
  entityTypeId: string;
  entity: BedrockEntityLike;
  spriteId: string | null;
  inFov: boolean;
}

export class EntitySyncManager {
  private readonly runtime: BedrockRuntime;
  private _dimension?: BedrockDimensionLike;
  private readonly mobs = new Map<string, TrackedMob>();
  private readonly entityIdToMobId = new Map<string, string>();
  private readonly heaps = new Map<string, TrackedHeap>();
  private readonly entityIdToHeapKey = new Map<string, string>();

  constructor(runtime: BedrockRuntime, dimension?: BedrockDimensionLike) {
    this.runtime = runtime;
    this._dimension = dimension;
  }

  private get dimension(): BedrockDimensionLike {
    this._dimension ??= this.runtime.world.getDimension('overworld');
    return this._dimension;
  }

  private static heapKey(pos: GridPos): string {
    return `${pos.x},${pos.y}`;
  }

  getTrackedMobCount(): number {
    return this.mobs.size;
  }

  getTrackedHeapCount(): number {
    return this.heaps.size;
  }

  getMobEntity(mobId: string): BedrockEntityLike | undefined {
    const t = this.mobs.get(mobId);
    return t && t.entity.isValid ? t.entity : undefined;
  }

  getHeapEntity(pos: GridPos): BedrockEntityLike | undefined {
    const h = this.heaps.get(EntitySyncManager.heapKey(pos));
    return h && h.entity.isValid ? h.entity : undefined;
  }

  getMobIdByEntityId(entityId: string): string | undefined {
    return this.entityIdToMobId.get(entityId);
  }

  getHeapPosByEntityId(entityId: string): GridPos | undefined {
    const key = this.entityIdToHeapKey.get(entityId);
    if (!key) return undefined;
    const h = this.heaps.get(key);
    return h ? { ...h.pos } : undefined;
  }

  /**
   * Synchronizes an entire floor's mobs and heaps after an arena build or swap.
   */
  syncFullLevel(
    arenaOrigin: Vec3,
    mobs: ReadonlyArray<MobSnapshot>,
    heaps: ReadonlyArray<HeapSnapshot>,
    players: ReadonlyArray<BedrockPlayerLike> = this.runtime.world.getAllPlayers(),
  ): void {
    this.clearAll();
    for (const mob of mobs) {
      this.spawnOrUpdateMob(arenaOrigin, mob, players);
    }
    for (const heap of heaps) {
      this.syncHeap(arenaOrigin, heap, true, players);
    }
  }

  /**
   * Spawns a 2.5D mob entity if absent or updates its properties/location if already tracked.
   */
  spawnOrUpdateMob(
    arenaOrigin: Vec3,
    mob: MobSnapshot,
    players: ReadonlyArray<BedrockPlayerLike> = this.runtime.world.getAllPlayers(),
  ): BedrockEntityLike {
    const existing = this.mobs.get(mob.id);
    const targetWorld = tileToWorldCenter(arenaOrigin, mob.pos.x, mob.pos.y);

    if (!existing || !existing.entity.isValid) {
      if (existing) {
        this.entityIdToMobId.delete(existing.entity.id);
      }
      const entity = this.dimension.spawnEntity(mob.entityTypeId, targetWorld);
      const flash = mob.flashState ?? 'none';
      const enraged = Boolean(mob.enraged);

      entity.setProperty(ENTITY_PROPERTY_IDS.ANIM_STATE, mob.anim);
      entity.setProperty(ENTITY_PROPERTY_IDS.FLASH_STATE, flash);
      entity.setProperty(ENTITY_PROPERTY_IDS.ENRAGED, enraged);
      entity.setProperty(ENTITY_PROPERTY_IDS.HOVERED, false);
      entity.setProperty(ENTITY_PROPERTY_IDS.IN_FOV, mob.inFov);

      const tracked: TrackedMob = {
        mobId: mob.id,
        entityTypeId: mob.entityTypeId,
        entity,
        pos: { ...mob.pos },
        anim: mob.anim,
        flash,
        enraged,
        inFov: mob.inFov,
        hovered: false,
        currentYaw: 0,
        interp: null,
        flashResetRunId: null,
        deathRemoveRunId: null,
      };
      this.mobs.set(mob.id, tracked);
      this.entityIdToMobId.set(entity.id, mob.id);

      this.applyEntityFovOverrides(entity, mob.inFov, players);
      if (flash === 'hit') {
        this.scheduleHitFlashReset(tracked);
      }
      return entity;
    }

    // Update existing mob
    if (existing.pos.x !== mob.pos.x || existing.pos.y !== mob.pos.y) {
      existing.pos = { ...mob.pos };
      existing.interp = null;
      existing.entity.teleport(targetWorld, { checkForBlocks: false });
    }
    this.setMobAnim(existing, mob.anim);
    this.setMobFlash(existing, mob.flashState ?? 'none');
    const enraged = Boolean(mob.enraged);
    if (existing.enraged !== enraged) {
      existing.enraged = enraged;
      existing.entity.setProperty(ENTITY_PROPERTY_IDS.ENRAGED, enraged);
    }
    if (existing.inFov !== mob.inFov) {
      existing.inFov = mob.inFov;
      existing.entity.setProperty(ENTITY_PROPERTY_IDS.IN_FOV, mob.inFov);
    }
    this.applyEntityFovOverrides(existing.entity, mob.inFov, players);
    return existing.entity;
  }

  /**
   * Starts a smooth `4`-tick step interpolation with hop arc when a `mob_moved` event arrives.
   */
  handleMobMoved(
    arenaOrigin: Vec3,
    mobId: string,
    from: GridPos,
    to: GridPos,
    anim: MobAnimState = 'run',
  ): boolean {
    const tracked = this.mobs.get(mobId);
    if (!tracked || !tracked.entity.isValid) return false;

    const fromWorld = tileToWorldCenter(arenaOrigin, from.x, from.y);
    const toWorld = tileToWorldCenter(arenaOrigin, to.x, to.y);
    tracked.pos = { ...to };
    tracked.interp = {
      from: fromWorld,
      to: toWorld,
      elapsed: 0,
      duration: MOB_STEP_INTERP_TICKS,
    };
    tracked.currentYaw = computeYawToward(fromWorld, toWorld);
    tracked.entity.setRotation({ x: 0, y: tracked.currentYaw });
    this.setMobAnim(tracked, anim);
    return true;
  }

  /**
   * Plays `'die'` animation and schedules clean entity removal after `MOB_DEATH_REMOVE_TICKS`.
   */
  handleMobDied(mobId: string): boolean {
    const tracked = this.mobs.get(mobId);
    if (!tracked) return false;

    if (tracked.deathRemoveRunId !== null) {
      this.runtime.system.clearRun(tracked.deathRemoveRunId);
    }
    if (tracked.flashResetRunId !== null) {
      this.runtime.system.clearRun(tracked.flashResetRunId);
      tracked.flashResetRunId = null;
    }

    if (tracked.entity.isValid) {
      this.setMobAnim(tracked, 'die');
      this.setMobFlash(tracked, 'hit');
    }

    tracked.deathRemoveRunId = this.runtime.system.runTimeout(() => {
      this.removeMobImmediate(mobId);
    }, MOB_DEATH_REMOVE_TICKS);
    return true;
  }

  removeMobImmediate(mobId: string): boolean {
    const tracked = this.mobs.get(mobId);
    if (!tracked) return false;
    if (tracked.flashResetRunId !== null) {
      this.runtime.system.clearRun(tracked.flashResetRunId);
    }
    if (tracked.deathRemoveRunId !== null) {
      this.runtime.system.clearRun(tracked.deathRemoveRunId);
    }
    this.mobs.delete(mobId);
    this.entityIdToMobId.delete(tracked.entity.id);
    try {
      if (tracked.entity.isValid) tracked.entity.remove();
    } catch {
      // ignore already removed
    }
    return true;
  }

  /**
   * Sets hover highlight (`spd:hovered`) on a single mob (clearing previous hover if needed).
   */
  setHoveredMob(mobId: string | null): void {
    for (const tracked of this.mobs.values()) {
      const next = mobId !== null && tracked.mobId === mobId;
      if (tracked.hovered !== next) {
        tracked.hovered = next;
        if (tracked.entity.isValid) {
          tracked.entity.setProperty(ENTITY_PROPERTY_IDS.HOVERED, next);
        }
      }
    }
  }

  /**
   * Applies strict per-player FOV visibility masking (`spd:in_fov`) across all tracked mobs.
   * Any mob NOT in `visibleMobIds` is hidden via `player.setPropertyOverrideForEntity`.
   */
  applyFovVisibility(
    visibleMobIds: ReadonlyArray<string>,
    players: ReadonlyArray<BedrockPlayerLike> = this.runtime.world.getAllPlayers(),
  ): void {
    const visibleSet = new Set(visibleMobIds);
    for (const tracked of this.mobs.values()) {
      if (!tracked.entity.isValid) continue;
      const visible = visibleSet.has(tracked.mobId);
      if (tracked.inFov !== visible) {
        tracked.inFov = visible;
        tracked.entity.setProperty(ENTITY_PROPERTY_IDS.IN_FOV, visible);
      }
      this.applyEntityFovOverrides(tracked.entity, visible, players);
    }
  }

  /**
   * Synchronizes a single floor item heap / chest / tomb prop (`item_heap_updated`).
   * Removes the entity automatically when `count <= 0` or `topItemSpriteId === null`.
   */
  syncHeap(
    arenaOrigin: Vec3,
    heap: HeapSnapshot,
    inFov = true,
    players: ReadonlyArray<BedrockPlayerLike> = this.runtime.world.getAllPlayers(),
  ): void {
    const key = EntitySyncManager.heapKey(heap.pos);
    const existing = this.heaps.get(key);

    if (heap.count <= 0 || (heap.heapType === 'heap' && heap.topItemSpriteId === null)) {
      if (existing) {
        this.removeHeap(heap.pos);
      }
      return;
    }

    const desiredType = resolveHeapEntityType(heap.heapType);
    const center = tileToWorldCenter(arenaOrigin, heap.pos.x, heap.pos.y);

    if (existing && (!existing.entity.isValid || existing.entityTypeId !== desiredType)) {
      this.removeHeap(heap.pos);
    }

    let tracked = this.heaps.get(key);
    if (!tracked) {
      const entity = this.dimension.spawnEntity(desiredType, center);
      entity.setProperty(ENTITY_PROPERTY_IDS.HOVERED, false);
      entity.setProperty(ENTITY_PROPERTY_IDS.IN_FOV, inFov);
      tracked = {
        key,
        pos: { ...heap.pos },
        heapType: heap.heapType,
        entityTypeId: desiredType,
        entity,
        spriteId: null,
        inFov,
      };
      this.heaps.set(key, tracked);
      this.entityIdToHeapKey.set(entity.id, key);
    } else {
      tracked.heapType = heap.heapType;
      if (tracked.inFov !== inFov) {
        tracked.inFov = inFov;
        tracked.entity.setProperty(ENTITY_PROPERTY_IDS.IN_FOV, inFov);
      }
    }

    // Set item UV properties for `spd:item_drop` or chest variant for chests/tombs
    if (desiredType === ENTITY_IDS.ITEM_DROP && heap.topItemSpriteId) {
      if (tracked.spriteId !== heap.topItemSpriteId) {
        tracked.spriteId = heap.topItemSpriteId;
        const { u, v } = resolveItemSpriteUv(heap.topItemSpriteId);
        tracked.entity.setProperty(ENTITY_PROPERTY_IDS.ICON_U, u);
        tracked.entity.setProperty(ENTITY_PROPERTY_IDS.ICON_V, v);
      }
    } else {
      const variant =
        heap.heapType === 'locked_chest'
          ? 1
          : heap.heapType === 'skeleton'
            ? 1
            : heap.heapType === 'remains'
              ? 2
              : 0;
      tracked.entity.setProperty(ENTITY_PROPERTY_IDS.VARIANT, variant);
    }

    this.applyEntityFovOverrides(tracked.entity, inFov, players);
  }

  /**
   * Updates per-player FOV visibility for heaps on tiles whose visibility changed.
   */
  updateHeapVisibility(
    changedTiles: ReadonlyArray<{ pos: GridPos; vis: number }>,
    players: ReadonlyArray<BedrockPlayerLike> = this.runtime.world.getAllPlayers(),
  ): void {
    for (const tile of changedTiles) {
      const tracked = this.heaps.get(EntitySyncManager.heapKey(tile.pos));
      if (!tracked || !tracked.entity.isValid) continue;
      // Explored (`vis >= 1`) chests/items remain visible in memory; unseen (`vis === 0`) hidden.
      const visible = tile.vis > 0;
      if (tracked.inFov !== visible) {
        tracked.inFov = visible;
        tracked.entity.setProperty(ENTITY_PROPERTY_IDS.IN_FOV, visible);
      }
      this.applyEntityFovOverrides(tracked.entity, visible, players);
    }
  }

  removeHeap(pos: GridPos): boolean {
    const key = EntitySyncManager.heapKey(pos);
    const existing = this.heaps.get(key);
    if (!existing) return false;
    this.heaps.delete(key);
    this.entityIdToHeapKey.delete(existing.entity.id);
    try {
      if (existing.entity.isValid) existing.entity.remove();
    } catch {
      // ignore already removed
    }
    return true;
  }

  /**
   * Per-tick animation step: advances smooth mob step interpolations (with 2-hop arc)
   * and applies damped turn-to-face yaw toward `heroWorldPos` so 3-layer 2.5D depth
   * edges stay visually alive without snapping flat toward the camera.
   */
  tick(heroWorldPos?: Vec3): void {
    for (const tracked of this.mobs.values()) {
      if (!tracked.entity.isValid) continue;

      if (tracked.interp) {
        tracked.interp.elapsed += 1;
        const t = Math.min(1, tracked.interp.elapsed / tracked.interp.duration);
        const hopY = Math.sin(Math.PI * t) * 0.12;
        const loc: Vec3 = {
          x: tracked.interp.from.x + (tracked.interp.to.x - tracked.interp.from.x) * t,
          y: tracked.interp.from.y + (tracked.interp.to.y - tracked.interp.from.y) * t + hopY,
          z: tracked.interp.from.z + (tracked.interp.to.z - tracked.interp.from.z) * t,
        };
        tracked.entity.teleport(loc, {
          checkForBlocks: false,
          rotation: { x: 0, y: tracked.currentYaw },
        });
        if (t >= 1) {
          tracked.interp = null;
          if (tracked.anim === 'run') {
            this.setMobAnim(tracked, 'idle');
          }
        }
      } else if (heroWorldPos && tracked.inFov && tracked.anim !== 'sleep' && tracked.anim !== 'die') {
        const desiredYaw = computeYawToward(tracked.entity.location, heroWorldPos);
        const delta = normalizeAngleDeg(desiredYaw - tracked.currentYaw);
        if (Math.abs(delta) > 1.0) {
          // Damped turn-to-face (25% per tick) preserves oblique 3D side-bevel sightlines!
          tracked.currentYaw = normalizeAngleDeg(tracked.currentYaw + delta * 0.25);
          tracked.entity.setRotation({ x: 0, y: tracked.currentYaw });
        }
      }
    }
  }

  clearAll(): void {
    for (const mobId of Array.from(this.mobs.keys())) {
      this.removeMobImmediate(mobId);
    }
    for (const heap of Array.from(this.heaps.values())) {
      this.removeHeap(heap.pos);
    }
  }

  private setMobAnim(tracked: TrackedMob, anim: MobAnimState): void {
    if (tracked.anim === anim) return;
    tracked.anim = anim;
    tracked.entity.setProperty(ENTITY_PROPERTY_IDS.ANIM_STATE, anim);
  }

  private setMobFlash(tracked: TrackedMob, flash: MobFlashState): void {
    if (tracked.flash === flash) return;
    tracked.flash = flash;
    tracked.entity.setProperty(ENTITY_PROPERTY_IDS.FLASH_STATE, flash);
    if (flash === 'hit') {
      this.scheduleHitFlashReset(tracked);
    }
  }

  private scheduleHitFlashReset(tracked: TrackedMob): void {
    if (tracked.flashResetRunId !== null) {
      this.runtime.system.clearRun(tracked.flashResetRunId);
    }
    tracked.flashResetRunId = this.runtime.system.runTimeout(() => {
      tracked.flashResetRunId = null;
      if (tracked.entity.isValid && tracked.flash === 'hit') {
        tracked.flash = 'none';
        tracked.entity.setProperty(ENTITY_PROPERTY_IDS.FLASH_STATE, 'none');
      }
    }, MOB_HIT_FLASH_TICKS);
  }

  private applyEntityFovOverrides(
    entity: BedrockEntityLike,
    visible: boolean,
    players: ReadonlyArray<BedrockPlayerLike>,
  ): void {
    for (const player of players) {
      try {
        player.setPropertyOverrideForEntity(entity, ENTITY_PROPERTY_IDS.IN_FOV, visible);
      } catch {
        // ignore invalid player/entity during disconnect
      }
    }
  }
}
