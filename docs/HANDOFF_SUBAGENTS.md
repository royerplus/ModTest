# Memoria Técnica y Contexto de Subagentes (Handoff Sin Amnesia)

Este documento resume todo el conocimiento técnico, avances, correcciones y **reglas empíricas verificadas en BDS `1.26.65.1` real** para que cualquier nuevo chat o desarrollador pueda arrancar **M2 (`packages/spd-core`)** de inmediato sin repetir investigaciones ni tropezar con errores del motor Bedrock.

---

## 1. Mapa Completo de Documentos del Proyecto en GitHub

- [`PROJECT.md`](../PROJECT.md) — Especificación maestra con las **25 features (`F01`–`F25`)** y todos los requisitos obligatorios del usuario.
- [`TEST_INFRA.md`](../TEST_INFRA.md) — Arquitectura de pruebas E2E de caja opaca (`Tiers 1–4`).
- [`docs/RESUME_HERE.md`](RESUME_HERE.md) — Guía rápida de arranque, estado de hitos y comandos de sonda en vivo.
- [`docs/PLAN.md`](PLAN.md) — Plan maestro de diseño visual, cinemáticas, HUD y fases 1–5.
- [`docs/MAPA_BEDROCK.md`](MAPA_BEDROCK.md) — Mapa del submódulo oficial `reference/bedrock-samples` (`v1.26.60.5`).
- Informes de investigación (Fase 0):
  - [`docs/SURVEY_BEDROCK_1_26_60.md`](SURVEY_BEDROCK_1_26_60.md)
  - [`docs/SURVEY_SPD_4_0_3.md`](SURVEY_SPD_4_0_3.md)
  - [`docs/SURVEY_ARCHITECTURE_25D.md`](SURVEY_ARCHITECTURE_25D.md)
- Scopes detallados:
  - [`docs/scopes/M1_SCOPE.md`](scopes/M1_SCOPE.md) (**100 % completado**)
  - [`docs/scopes/M2_SCOPE.md`](scopes/M2_SCOPE.md) (**100 % completado — `packages/spd-core/`, 82/82 pruebas + fuzz 500 semillas / 2,500 pisos, 0 imports `@minecraft/*`**)
  - [`docs/scopes/E2E_SCOPE.md`](scopes/E2E_SCOPE.md)

---

## 2. Estado Verificado al Cierre de M1 (`M1A`–`M1D` + `E2E-1`)

### A. `M1A` + `packages/shared` + Portabilidad Windows/Node 24 — **100 % Cerrado**
- `tools/asset-pipeline/fetch_spd_assets.py` (endurecido para Windows: `core.autocrlf=false`, `core.eol=lf`, `encoding="utf-8"`, limpieza chmod) + `.gitattributes` garantizando LF en `LICENSE` (SHA-256 `d0495053...` exacto).
- `tools/asset-pipeline/build_i18n.py` compila **las 5,088 claves × 4 idiomas (`es/en/pt/fr`)** íntegras con parseo perezoso vía `JSON.parse` por idioma en `packages/shared/src/generated/locales.ts` (evita parseo síncrono pesado en el arranque de QuickJS).
- `packages/shared/src/{contracts,hud-protocol,i18n,ids,spatial}.ts`:
  - `i18n.ts`: `t()` sin argumentos desescapa `%% → %` preservando `%` sueltos.
  - `contracts.ts`: `MobFlashState`, `MobSnapshot.flashState`, `HudSnapshot.bossHp/bossMaxHp/bossShield`, `feeling: LevelFeeling`, `heapType: HeapType`.
  - `hud-protocol.ts`: prioriza debuffs implícitos críticos (`blindness`/`starving`/`hungry`/`light`) si hay >8 buffs, limpia `§` huérfanos en truncado, añade `quantizeBarSteps()` y `encodeBossBarToken()`.
  - `spatial.ts`: `safeNormalize3` a prueba de overflow, `DEFAULT_STRAFE_LEFT_SIGN` configurable tras prueba en vivo, y `computeStepWaypoints()` para esquinas diagonales en 3D.
- `tools/run-scripts.mjs` + `tools/bun-test-node-{shim,impl}.mjs`: ejecutan `assets`, `build`, `test:unit`, `test:e2e`, `validate` y `pack` nativamente en Windows/Linux/macOS tanto con Bun como con Node 24 (`--experimental-transform-types`). **58/58 unit tests PASS**.

### B. `M1B` — **100 % Completado y Verificado en BDS `1.26.65.1` Real**
- `tools/asset-pipeline/build_blocks_3d.py`: 19 `BLOCK_IDS`, 14 geometrías 3D, 122 texturas, agua flipbook `32×512` opaca con agua en caras visibles (0 paredes de piedra internas en charcos `2×2`), `stairs_down`/`stairs_up` sin peldaños flotantes y frente abierto en `variant != 3` para `2×2`, emisión de luz suave solo en suelos (`spd:vis` `0/1/2` → `0/2/7`, `vis=1` calibrado al 58 %).
- `tools/asset-pipeline/extrude_25d.py`: 33 `ENTITY_IDS`, `RP/materials/entity.material` (`spd_entity_alphatest_uv` con `"+defines": ["USE_UV_ANIM"]` + `spd_entity_alphablend` para puertas de cristal), `ui_icon` con modo dual-atlas (`variant=0` `icons.png` / `variant=1` `items.png` `16×32` para `WndBag`), `door_entity` con `component_groups` + eventos `spd:open_door`/`spd:close_door` para que puertas abiertas no bloqueen ataques sorpresa, `ui_panel`/`ui_title_panel` con hitbox `0.01×0.01` + `cannot_be_attacked`, `ui_hero_card` proporción 4:3, `player_cinematics` pivotado en `waist`, culling de caras internas ocluidas + minificación `.geo.json` (`18.39 → 3.49 MiB` **100 % sin pérdida**).

### C. `M1C` — **100 % Completado y Verificado en BDS `1.26.65.1` Real**
- `tools/asset-pipeline/convert_audio.py`: convierte vía `ffmpeg-static` (`libvorbis`) **los 67 SFX `.mp3` → `.ogg` Vorbis I**, sintetiza `spd.ui.open`, `spd.ui.close`, `spd.ui.hover` y `spd.silent`, y copia íntegras **las 31 pistas musicales `.ogg`** del SPD original (**102 `.ogg` = 18.31 MiB**, cero recortes). Emite `RP/sounds/sound_definitions.json` (doble alias `spd.*` + `spd:*` al mismo archivo `.ogg` sin duplicar espacio), `BP/sounds/sound_definitions.json` (`minecraft:server_sound_definitions` con duraciones Ogg exactas) y `RP/sounds.json` (`spd_silent` + silenciamiento vanilla).
- `tools/asset-pipeline/build_ui_textures.py`: copia **las 21 `interfaces/*.png` + 6 `effects/*.png` + `items.png` + 15 `splashes/**/*.png`**, genera `pack_icon.png` (`256×256`) para BP y RP, genera las 8 partículas (`spd:damage_digit` + `spd:damage_icon` usando `effects/text_icons.png` exacto `128×64` en celdas `7×8` con soporte tanto de `v.icon_id` como `v.icon_u`/`v.icon_v` + 6 efectos elementales), las 5 nieblas (`distance.air` `fixed` + `volumetric`), `RP/lighting/global.json` (`1.21.80`) y `BP/cameras/presets/spd_cinematic.json`.

### D. `M1D` + `E2E-1` — **100 % Completado y Verificado en BDS `1.26.65.1` Real**
- `tools/asset-pipeline/build_all.ts`: orquestador determinista de las 6 etapas (~4.6s).
- `packs/behavior_pack/manifest.json` y `packs/resource_pack/manifest.json` + `texts/{languages.json,en_US,es_ES,es_MX,pt_BR,fr_FR}.lang`.
- `tools/live-probe/probe_main.ts` compilado a `packs/behavior_pack/scripts/main.js` (2.8 MB minificado) para pruebas automáticas en BDS y pruebas interactivas en PC/móvil.
- `tools/validate-pack.ts`: 0 errores, paridad total con `packages/shared/src/ids.ts`, verificación binaria Ogg Vorbis I, verificación de `LICENSE`, materiales `+USE_UV_ANIM` y prohibición de `player.entity.json`.
- `tools/package-addon.ts`: empaquetador ZIP determinista puro en Node/TS (0 dependencias externas de `zip`), genera `dist/SPD_BP.mcpack` (`0.75 MiB`), `dist/SPD_RP.mcpack` (`26.76 MiB`) y `dist/ShatteredPixelDungeon_Bedrock.mcaddon` (`27.51 MiB`, SHA-256 100 % idéntico en doble pasada, `BP=63`, `RP=454` archivos).
- `tools/bds_smoke_test.py`: prueba automatizada en BDS `1.26.65.1` aislado usando los packs reales (`19/19` bloques, `33/33` entidades, `102` sound defs / `31` músicas, `TextPrimitive`, i18n 4 idiomas, `0` errores, `Quit correctly`).
- `tests/e2e/harness/{bedrock-runtime-driver,pack-inspector,contract-loader}.ts`: corregidos los 3 puntos de `challenger_2`, parser ZIP puro en Node sin `unzip` y reglas empíricas de BDS `1.26.65.1`.

---

## 3. Reglas Empíricas Verificadas en BDS `1.26.65.1` Real (NO ROMPER)

1. **Cero toggles experimentales (`min_engine_version: [1, 26, 60]`)**:
   - Solo declarar `@minecraft/server@2.11.0` y `@minecraft/server-ui@2.3.0` en `BP/manifest.json`.
   - **NO añadir `@minecraft/server-graphics@1.0.0`** a `BP/manifest.json`: el archivo por defecto `config/default/permissions.json` de BDS `1.26.65.1` NO incluye `@minecraft/server-graphics` y bloquea la carga de scripts. (`Player.fogSettings` ya forma parte estable de `@minecraft/server@2.11.0`).
2. **`minecraft:collision_box` en bloques `1.26.60`**:
   - SOLO acepta `true`, `false`, o **array de objetos `[{"origin": [x,y,z], "size": [w,h,d]}]`** (hasta 16 cajas, `max Y=24`).
   - El formato `{min, max}` requiere el toggle *Upcoming Creator Features*, y un objeto suelto `{origin, size}` sin array es rechazado (`expected an array`).
3. **`BP/sounds/sound_definitions.json` en `1.26.60` (Server Sound Definitions)**:
   - Debe ser un objeto `{ "format_version": "1.26.60", "minecraft:server_sound_definitions": [...] }` (NO un array JSON raíz).
   - Cada `sound_event_name` **debe llevar prefijo con dos puntos** (`namespace:value`, p. ej. `spd:music.sewers_1`, `spd:hit`). `RP/sounds/sound_definitions.json` registra tanto `spd.*` como `spd:*` apuntando al mismo `.ogg` para compatibilidad total y eventos `world.afterEvents.soundCompleted`.
4. **`BP/cameras/presets/spd_cinematic.json`**:
   - En modo no experimental (`format_version: "1.21.40"`), NO declarar `"extend_player_rendering"` (BDS `1.26.65.1` lo rechaza como campo no reconocido en el esquema). Al heredar de `"minecraft:free"`, Bedrock ya extiende el renderizado del jugador por defecto desde `1.20.80+`.
5. **Molang y materiales en entidades 2.5D**:
   - Nunca asignar strings a variables temporales (`t.st_str = q.property(...)`): comparar directo `q.property('spd:anim_state') == 'run'`.
   - Toda entidad cuyo render controller use `uv_anim` debe usar el material custom `spd_entity_alphatest_uv` (`"+defines": ["USE_UV_ANIM"]` en `RP/materials/entity.material`).
   - **NO crear `packs/resource_pack/entity/player.entity.json`** para preservar la skin real del usuario.
6. **Runtime `@minecraft/server@2.11.0`**:
   - `world.primitiveShapesManager.maxShapes === 1000`; `TextPrimitive.depthTest` por defecto es `false` (poner `true` para daño flotante ocluido por muros).
   - `entity.setProperty(...)` no se refleja en `entity.getProperty(...)` hasta el **siguiente tick**.
   - Guardar cada `SoundInstance` en bucle dentro de un `Map` fuerte para evitar recolección de basura.
   - Al ejecutar BDS aislado (`tools/bds_smoke_test.py`), enlazar también los packs internos `server_library`, `server_ui_library` y `server_editor_library` de `behavior_packs/`.

---

## 4. Estado Final de Fase 1 (`F01`–`F25` — 100 % Completada)

1. ~~**`M1` (`F01`–`F07`) + `E2E-1`**~~ — **100 % completado y verificado** (`c5dbd2b`).
2. ~~**`M2` (`F08`–`F13`)**: `packages/spd-core/`~~ — **100 % completado y verificado** (`122bb55`, 82/82 pruebas + fuzz 500 semillas / 2,500 pisos, 0 imports `@minecraft/*`).
3. ~~**`M3` (`F14`–`F18`)**: `packages/bedrock-adapter/`~~ — **100 % completado y verificado** (`1559798`, 97/97 pruebas).
4. ~~**`M4` (`F19`–`F23`)**: Controles 8-dir + doble click enemigos, Title Screen negro + selector idioma + 6 clases, ventanas 2D fijas (`WndBag` dual-atlas `items.png` + `spd.ui.open` + guardia `0.2s` abismo), `RP/ui/{_ui_defs,hud_screen,spd_hud}.json` (`hud_player_renderer`), `GameRuntimeController` + `main.ts` (`BP/scripts/main.js` 3.1 MB, `World::getDimension` perezoso para `early execution` de BDS `1.26.65.1`)~~ — **100 % completado y verificado en BDS `1.26.65.1` real** (`f3a6078`, 105/105 pruebas unitarias, 0 errores BDS).
5. ~~**`M5` (`F24`–`F25`)**: 18 suites E2E de caja opaca (`267/267` PASS: 115 Tier 1 + 115 Tier 2 + 25 Tier 3 + 12 Tier 4 `S01`–`S12`), alineación real de claves i18n `mod.*`, [`TEST_READY.md`](../TEST_READY.md), `tsc --noEmit` 0 errores, `validate` 0 errores, doble pasada determinista `.mcaddon` (`27.57 MiB`, SHA-256 `DC33C732959BD06DDAB94A0EE791F8E4A6EF83663AAC8A16C7133FD6B597CA36`) y BDS `1.26.65.1` real `PASS` (`0` errores)~~ — **100 % completado y verificado**.

> **Nota de frontera:** **NO iniciar Fase 2 (Prisión)** sin confirmación explícita del usuario tras probar Fase 1 (`dist/ShatteredPixelDungeon_Bedrock.mcaddon`).
