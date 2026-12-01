# Memoria Técnica y Contexto de Subagentes (Handoff Sin Amnesia)

Este documento resume todo el conocimiento técnico, avances, correcciones y detalles pendientes que generaron los subagentes del proyecto (`r1`–`r7`, que vivían en `.agents/teamwork/` ignorado por git) para que un **nuevo chat o nueva cuenta** pueda continuar exactamente desde aquí sin repetir investigaciones ni tropezar con errores ya resueltos.

---

## 1. Mapa Completo de Documentos del Proyecto en GitHub

- [`PROJECT.md`](../PROJECT.md) — Especificación maestra con las **25 features (`F01`–`F25`)** y todos los requisitos obligatorios del usuario.
- [`TEST_INFRA.md`](../TEST_INFRA.md) — Arquitectura de pruebas E2E de caja opaca (`Tiers 1–4`, `bun test`).
- [`docs/RESUME_HERE.md`](RESUME_HERE.md) — Guía rápida de arranque, decisiones del usuario y tabla de hitos.
- [`docs/PLAN.md`](PLAN.md) — Plan maestro de diseño visual, cinemáticas, HUD y fases 1–5.
- [`docs/MAPA_BEDROCK.md`](MAPA_BEDROCK.md) — Mapa del submódulo oficial `reference/bedrock-samples` (`v1.26.60.5`).
- Informes de investigación (Fase 0):
  - [`docs/SURVEY_BEDROCK_1_26_60.md`](SURVEY_BEDROCK_1_26_60.md) — APIs reales de Bedrock `1.26.60.5` (`@minecraft/server@2.11.0`, `TextPrimitive`, `playerSwingStart`, `fogSettings`, `CatmullRomSpline`, `hud_player_renderer`).
  - [`docs/SURVEY_SPD_4_0_3.md`](SURVEY_SPD_4_0_3.md) — Inventario exacto de `00-Evan/shattered-pixel-dungeon` `v4.0.3` (40 terrenos, `ShadowCaster`, `Actor`, 6 clases, 14 enemigos de Alcantarillas, Goo, 67 SFX `.mp3`, 31 músicas `.ogg`, 51 ventanas).
  - [`docs/SURVEY_ARCHITECTURE_25D.md`](SURVEY_ARCHITECTURE_25D.md) — Diseño de escala `2×2×4`, Arenas Ping-Pong A/B, extrusión 2.5D en 3 capas y cinemáticas.
- Scopes detallados ya diseñados por los subagentes (listos para ejecutar sin re-explorar):
  - [`docs/scopes/M1_SCOPE.md`](scopes/M1_SCOPE.md) — Detalle de `M1A`, `M1B`, `M1C` (audio/UI/niebla/cámara) y `M1D` (validador + `.mcaddon`).
  - [`docs/scopes/M2_SCOPE.md`](scopes/M2_SCOPE.md) — Especificación completa de `packages/spd-core` (`M2A`/`M2B`/`M2C`: Alcantarillas Pisos 1–5, FOV, turnos 8-dir, 6 clases, combate, bestiario, Sad Ghost, Rey Rata, Jefe Goo).
  - [`docs/scopes/E2E_SCOPE.md`](scopes/E2E_SCOPE.md) — Plan de las suites `E2E-1` y `E2E-2A..2D`.

---

## 2. Qué Hicieron los Subagentes Hasta Ahora (y Qué Dejaron Listo)

### A. `M1A` — **100 % Cerrado, Verificado (5/5) y Pusheado (`20171a1`)**
- Workspace raíz (`package.json`, `tsconfig.base.json`, `.gitignore`), `LICENSE` (GPLv3 íntegra) y `CREDITS.md` (créditos `AboutScene.java` + atribuciones CC-BY).
- `tools/asset-pipeline/fetch_spd_assets.py` (descarga/verifica `00-Evan/shattered-pixel-dungeon` `v4.0.3` en `.cache/spd-upstream`) y `tools/asset-pipeline/build_i18n.py` (compiló **4 idiomas**: `es`, `en`, `pt`, `fr` con **5,088 claves** por idioma en `packages/shared/src/generated/locales.{ts,json}`).
- `packages/shared/src/{contracts,hud-protocol,i18n,ids,spatial,index}.ts` + **53/53 pruebas unitarias pasando** (1,433 assertions, 0 errores `tsc`).

### B. `M1B` — **~95 % Listo y Subido en `94e5acf`**
Los subagentes implementaron y corrigieron ambos generadores Python y generaron los **327 archivos** en `packs/`:
- `tools/asset-pipeline/extrude_25d.py` (101 KB): extrusor determinista en 3 capas con greedy meshing rectangular para las **33 entidades** (`ENTITY_IDS`), usando `format_version: "1.21.0"` y **UVs por cara** (evita bug de Box UV en cubos finos), sombras de contacto en 16 mobs, `ignore_lighting: true` en las 6 entidades UI, `uv_anim` en `ui_icon`, `Texture.default` en las 33 entidades y **sin tocar `player.entity.json`** (para conservar la skin real del usuario).
- `tools/asset-pipeline/build_blocks_3d.py` (77 KB): genera los **19 `BLOCK_IDS`** (`format_version: "1.26.60"`), bloques de suelo con 3 estados `spd:vis` (`0/1/2` → `light_emission: 0/3/10`), agua animada (`flipbook_textures.json`), hierba alta 3D (`spd:variant` 0/1 × `spd:vis` 0/1/2 — ya corregido un `IndexError` en `vis=2`), `spd:void_black` sin luz para la pantalla título negra, y las **escaleras 3D de 4 peldaños** (`spd:stairs_down` y `spd:stairs_up`) respetando `≤ 30×30×30px` y ya limpiadas de solapamientos coplanares (z-fighting).
- **Validaciones ya pasadas por el worker de M1B**:
  - 327 archivos en `packs/` (0 huérfanos, pruning determinista activo).
  - Doble pasada con `-W error` y verificación SHA-256 determinista (idéntica byte a byte).
  - **0 errores AJV** contra los 1,029 esquemas oficiales de Mojang `1.26.60`.
  - 53/53 `npm run test:unit` en verde.
- *Pendiente menor*: solo se pausó antes de concluir la revisión de los 5 verificadores externos (el código y los 327 archivos ya pasaron todas las pruebas automatizadas).

### C. `E2E-1` (`tests/e2e/harness/**`) — **~95 % Listo y Subido en `94e5acf`**
- Se implementó y corrigió el harness de pruebas de caja opaca en `tests/e2e/harness/{bedrock-runtime-driver,contract-loader,pack-inspector,index}.ts` (**0 errores `tsc`**, **163/163 assertions**, auditoría forense `auditor_1`: **CLEAN**).
- `pack-inspector.ts` ya valida contra esquemas reales de Mojang `1.26.60` y corpus completo de `bedrock-samples`.
- `bedrock-runtime-driver.ts` usa `Bun.build` con namespace virtual `spd-mc-bridge` para aislar el addon sin hacks de regex.
- **3 detalles puntuales que detectó `challenger_2` en `tests/e2e/harness/bedrock-runtime-driver.ts` (fáciles de arreglar en pocos minutos)**:
  1. **`SoundDefinition.tags` y `SoundDefinitionRegistry.getDefinitions` (`L652–666, 1393–1426, 1452–1513`)**: En `@minecraft/server@2.11.0`, `tags` es `Record<string, string[]>` (no `Map`), las comparaciones de `artists`/`genres`/`moods`/`titles`/`tags` deben ser **case-insensitive**, y una entrada de filtro con array vacío (`{ missing: [] }`) debe ignorarse en lugar de rechazar.
  2. **`SoundInstance` (`L1546–1685`)**: revisar `seekTo` más allá de `duration`, `seekTo` en `loopCount: 2` y `fade()` después de `stop()`.
  3. **`Camera.addShake` y `Camera.playAnimation` (`L2255–2481`)**: `Camera.addShake` debería encolar/coexistir sacudidas concurrentes en vez de sobrescribir la activa, y `Camera.playAnimation` necesita usar `TICK_EPSILON` al calcular expiración en ticks.

---

## 3. Reglas Técnicas Críticas de Bedrock `1.26.60.5` (No Romper)

1. **Cero toggles experimentales**: solo `@minecraft/server@2.11.0`, `@minecraft/server-ui@2.3.0`, `@minecraft/server-graphics@1.0.0`, `min_engine_version: [1, 26, 60]`.
2. **NO crear `packs/resource_pack/entity/player.entity.json`**: preservar el archivo vanilla garantiza que **la skin real del usuario** aparezca en el HUD (`hud_player_renderer`) y en las cinemáticas 3ª persona (`extend_player_rendering: true`).
3. **Geometría Bedrock**: bloques `≤ 30×30×30px`; entidades extruidas 2.5D siempre con `format_version: "1.21.0"` y **UVs por cara** (nunca Box UV en cubos de grosor `<1`).
4. **Audio `1.26.60`**: guardar cada `SoundInstance` en bucle (`loopCount: -1`) dentro de un `Map` fuerte para que el GC no corte la música; silenciar pisadas/golpes/música vanilla en `RP/sounds.json` y `blocks.json` (`spd_silent`).
5. **Protocolo HUD**: cadena fija 7-bit ASCII (49 bytes, 1 byte/carácter) sobre `#hud_title_text_string` + `#hud_subtitle_text_string` (`packages/shared/src/hud-protocol.ts`) para slicing seguro `'%.Ns'` en `hud_screen.json`.
6. **Primera pantalla (Title / Lobby)**: completamente **negra** (`spd:void_black`, sin paredes de piedra), posición bloqueada, pantalla original 2D enfrente con **click izquierdo** (`playerSwingStart` + intersección rayo-plano) y **selector de idioma en vivo**.
7. **Movimiento**: 8 direcciones (incluyendo diagonales `W+A`, `W+D`, `S+A`, `S+D` vía `inputInfo.getMovementVector()`), 1 paso por turno.

---

## 4. Orden Recomendado para Continuar en el Nuevo Chat (Sin `/teamwork`)

1. *(Opcional, 5 min)* Aplicar los 3 fixes puntuales en `tests/e2e/harness/bedrock-runtime-driver.ts`.
2. **`M1C` (`F05`)**: `tools/asset-pipeline/convert_audio.py` (67 SFX `.mp3` → `.ogg` + 31 músicas + `spd.ui.open/close/hover` + `sounds.json`/`sound_definitions.json`), texturas UI, partículas de daño, archivos de niebla (`fixed` + `volumetric`) y `BP/cameras/presets/spd_cinematic.json` (ver `docs/scopes/M1_SCOPE.md`).
3. **`M1D` (`F07`)**: `tools/validate-pack.ts` + `tools/package-addon.ts` (`dist/ShatteredPixelDungeon_Bedrock.mcaddon`) + `manifest.json` de BP y RP.
4. **`M2` (`F08`–`F13`)**: `packages/spd-core/` completo (ver `docs/scopes/M2_SCOPE.md`: Alcantarillas Pisos 1–5, FOV, turnos 8-dir, las 6 clases, combate, 14 enemigos, Sad Ghost, Rey Rata y Jefe Goo) + pruebas unitarias/fuzzing.
5. **`M3` (`F14`–`F18`)**: `packages/bedrock-adapter/` (Lobby negro + Arenas Ping-Pong A/B, sync 2.5D, daño flotante 1ª persona, niebla 3 estados, `AudioDirector`, cinemáticas 3ª persona escaleras/abismo).
6. **`M4` (`F19`–`F23`)**: Controles 8-dir + doble click enemigos, Title Screen negro + selector idioma + 6 clases, ventanas 2D fijas con `spd.ui.open`, `RP/ui/hud_screen.json` (sin corazones/hotbar, con skin real), `GameRuntimeController` + bundle `esbuild`.
7. **`M5` (`F24`–`F25`)**: Pruebas E2E, `validate-pack.ts` y generación final de `dist/ShatteredPixelDungeon_Bedrock.mcaddon` → **detenerse al completar Fase 1** para revisión y preguntas del usuario.
