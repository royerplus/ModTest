# Guía de Reanudación — Shattered Pixel Dungeon en Primera Persona (Minecraft Bedrock `1.26.60.5`)

> **Última actualización**: 2026-12-03  
> **Repositorio**: `https://github.com/royerplus/ModTest` (`main`)  
> **Avance aproximado Fase 1 (`F01`–`F25`)**: **~93 % (`M1A`–`M1D` + `E2E-1` + `M2` + `M3` + `M4` 100 % completados y verificados en BDS `1.26.65.1` real; 105/105 pruebas unitarias + fuzz 500 semillas / 2,500 pisos)**  
> **Objetivo actual**: Completar **100 % de la Fase 1** (Alcantarillas Pisos 1–5 + Jefe Goo + 6 clases + HUD/ventanas 2D/cinemáticas 3D + `.mcaddon` verificado) y **detenerse al terminar Fase 1** antes de pasar a Fase 2 (Prisión) para revisar con el usuario.

---

## 1. Decisiones Obligatorias Aprobadas por el Usuario

1. **CERO recortes del SPD original**: *NO eliminar nada del contenido original de Shattered Pixel Dungeon v4.0.3 aunque pese más*. Se conservan íntegras las **31 pistas musicales** (todas las regiones), los **67 SFX** (+ 3 cues UI), las **6 clases jugables**, las **5,088 claves i18n × 4 idiomas**, todas las interfaces/effects/splashes, y las ventanas 2D diegéticas en el mundo (`WndBag` incluida con soporte dual-atlas `icons.png` + `items.png`). Solo se aplican optimizaciones **100 % sin pérdida** (culling de caras internas ocluidas, minificación `.geo.json`, parseo perezoso de `locales.ts`).
2. **Alcance Fase 1**: Vertical slice completo y jugable de **Alcantarillas (Pisos 1–5 + Jefe Goo + Sala Secreta del Rey Rata + Misión del Fantasma Triste)** incluyendo **las 6 clases jugables desde Fase 1**: Guerrero, Mago, Pícaro, Cazadora (arquera), Duelista y Clérigo.
3. **Assets y licencia (Opción A)**: Sprites, tilesets y audios reales de `00-Evan/shattered-pixel-dungeon` `v4.0.3` bajo licencia **GPLv3** ([LICENSE](../LICENSE) + [CREDITS.md](../CREDITS.md)).
4. **Escala espacial**: **`2×2×4` bloques por casilla** de SPD.
5. **Primera pantalla (Title / Lobby)**: Entorno **completamente en negro** (`spd:void_black`) con límites estrictos, pantalla original 2D fija en el mundo controlada 100 % por **clicks izquierdos** y **selector de idioma en vivo** (`es`, `en`, `pt`, `fr`) hasta elegir personaje (6 clases) e **Iniciar**.
6. **Controles en 1ª persona**: Movimiento por turnos **1 paso = 1 casilla (`2.0m`)** en **8 direcciones** (incluidas diagonales/esquinas), **doble click izquierdo** sobre enemigos, **ventanas 2D fijas en el mundo** con `spd.ui.open` obligatorio y guardia `0.2s` en abismo, y **HUD estilo SPD original** sin corazones/hotbar vanilla conservando la **skin real del usuario**.

---

## 2. Documentos de Referencia Guardados en GitHub

- Especificación completa de las 25 features (`F01`–`F25`): [`PROJECT.md`](../PROJECT.md)
- Infraestructura de pruebas E2E (`Tiers 1–4`): [`TEST_INFRA.md`](../TEST_INFRA.md)
- Plan maestro aprobado: [`docs/PLAN.md`](PLAN.md)
- Memoria técnica y descubrimientos empíricos de BDS `1.26.65.1`: [`docs/HANDOFF_SUBAGENTS.md`](HANDOFF_SUBAGENTS.md)
- Mapa del submódulo oficial `reference/bedrock-samples` (`1.26.60.5`): [`docs/MAPA_BEDROCK.md`](MAPA_BEDROCK.md)
- Scopes detallados: [`docs/scopes/M1_SCOPE.md`](scopes/M1_SCOPE.md), [`docs/scopes/M2_SCOPE.md`](scopes/M2_SCOPE.md), [`docs/scopes/E2E_SCOPE.md`](scopes/E2E_SCOPE.md)

---

## 3. Qué Está Completado vs Pendiente (Fase 1)

| Sub-hito | Contenido | Estado actual |
|---|---|---|
| **M1A** (`F01`, `F02`, `F06`) | Workspace TS multiplataforma (Windows/Linux/macOS, Bun y Node 24+), `LICENSE` GPLv3 (LF garantizado en `.gitattributes`), `CREDITS.md`, `fetch_spd_assets.py`, `build_i18n.py` (4 idiomas `es/en/pt/fr`, 5,088 claves con carga perezosa en `locales.ts`), `packages/shared/` endurecido | **100 % completado y verificado** (58/58 pruebas unitarias, 0 errores `tsc`). |
| **M1B** (`F03`, `F04`) | `build_blocks_3d.py` (19 `BLOCK_IDS`, `collision_box` array `{origin,size}` no experimental, luz solo en suelos `{0,2,7}`, agua `32×512` flipbook 2×2 sin paredes internas, escaleras 3D `2×2` sin flotantes) + `extrude_25d.py` (33 `ENTITY_IDS`, `entity.material` con `+USE_UV_ANIM` y `spd_entity_alphablend`, `ui_icon` dual-atlas `icons.png`+`items.png`, `door_entity` con `spd:open_door`/`spd:close_door`, sin bug Molang `t.st_str`, sin `player.entity.json`) | **100 % completado y verificado en BDS `1.26.65.1` real** (`19/19` bloques, `33/33` entidades, `0` errores, 100 % determinista, `18.39 → 3.49 MiB` sin pérdida). |
| **M1C** (`F05`) | `convert_audio.py` (67 SFX `.mp3→.ogg` Vorbis I + 3 cues UI `spd.ui.open/close/hover` + `spd.silent` + **todas las 31 pistas musicales** = 102 `.ogg`, 18.31 MiB, `RP/sounds/sound_definitions.json`, `BP/sounds/sound_definitions.json` `minecraft:server_sound_definitions`, `RP/sounds.json`) + `build_ui_textures.py` (21 interfaces + 6 effects + `items.png` + 15 splashes + `pack_icon.png` BP/RP + 8 partículas con `effects/text_icons.png` 7×8 + 5 nieblas `fixed`+`volumetric` + `lighting/global.json` + `BP/cameras/presets/spd_cinematic.json`) | **100 % completado y verificado en BDS `1.26.65.1` real** (`102` definiciones de sonido en `world.soundDefinitionRegistry`, `31` músicas, `spd:cinematic` con `0` errores). |
| **M1D** (`F07`) | `tools/asset-pipeline/build_all.ts`, `packs/{behavior,resource}_pack/{manifest.json,pack_icon.png,texts/*.lang}`, `tools/validate-pack.ts`, `tools/package-addon.ts` (ZIP determinista puro en Node/TS sin binario `zip`, `dist/ShatteredPixelDungeon_Bedrock.mcaddon` 27.51 MiB), `tools/live-probe/probe_main.ts` compilado a `BP/scripts/main.js` (2.8 MB minificado) y `tools/bds_smoke_test.py` | **100 % completado y verificado en BDS `1.26.65.1` real** (`0` errores `validate`, determinismo SHA-256 100 %, `0` errores ContentLog/QuickJS en BDS). |
| **E2E-1** (parte de `F24`) | `tests/e2e/harness/{bedrock-runtime-driver,contract-loader,pack-inspector,index}.ts` actualizado con los 3 fixes de `challenger_2`, parser ZIP puro sin `unzip`, y reglas empíricas de BDS `1.26.65.1` | **100 % completado y verificado** (0 errores `tsc`, 58/58 unit tests). |
| **M2** (`F08`–`F13`) | `packages/spd-core`: PRNG determinista, Alcantarillas Pisos 1–5 + sala secreta Rey Rata, `ShadowCaster` FOV 8 octantes, cola de turnos `ActorScheduler` (6 prioridades + snap `0.001`), 8-dir `PathFinder`/`Ballistica`/`Door`/`HighGrass`/`Chasm`, **las 6 clases**, inventario + random ID 12×3 + Waterskin + Hunger, combate + sorpresa + compresión Slime, 14 enemigos + Sad Ghost + Jefe Goo, `Dungeon` y fachada `SpdGameSession` (18 comandos + serialización lossless) | **100 % completado y verificado** (82/82 unit + fuzz 500 semillas = 2,500 pisos, 0 errores `tsc`, 0 imports `@minecraft/*`). |
| **M3** (`F14`–`F18`) | `packages/bedrock-adapter`: interfaces estructurales `@minecraft/server@2.11.0` + `bedrock-mock` determinista, `ArenaManager` (Lobby negro `spd:void_black` + Arenas Ping-Pong A/B con chunking `fillBlocks <= 32,000` y presupuesto `<= 100` chunks), `BlockMapper` (`2×2×4` 40 terrenos + caché diferencial `spd:vis` 0/1/2 + escaleras `2×2` `variant 1..3`), `DoorSync` (`spd:open_door`/`spd:close_door`), `EntitySyncManager` (interpolación 4 ticks + yaw amortiguado + máscara FOV por jugador + heaps), `FloatingDamagePopups` (GPU `spd:damage_digit`/`spd:damage_icon` + `TextPrimitive` `depthTest=true` con tope `maxShapes`), `FogAndVisionController` (5 nieblas estables sin `@minecraft/server-graphics`), `AudioDirector` (`Map` fuerte anti-GC + crossfade `SoundInstance.fade`), `CinematicDirector` (boom seguro 8 rayos + `CatmullRomSpline` + skin real: bajada 57t / subida 53t / caída 64t + Feather Fall) | **100 % completado y verificado** (97/97 unit tests PASS, 0 errores `tsc`, 0 errores `validate`, 0 imports `@minecraft/server-graphics`). |
| **M4** (`F19`–`F23`) | `InputController` (8 direcciones incluidas diagonales `W+A/W+D/S+A/S+D`, interpolación 4t `computeStepWaypoints`, doble click enemigos con `spd:target_reticle` 400ms ataque/aproximación, fallback Touch, `Shift`/`Space`/slots `1–9`), `WorldSpaceUIController` (anclaje wall-safe en pasillos + ray-plane analítico + `spd.ui.open` obligatorio + guardia `0.2s` abismo), `LobbyMenus` (Title negro `Z=-3.0` 100 % click izquierdo + `WndLangs` en vivo + Hero Select 6 clases + About GPLv3), `DungeonWindows` (`WndOptions`, `WndInfoMob`, `WndInfoCell`, `WndBag` 5 cols dual-atlas `items.png`, `WndUseItem`, `WndHero`, `WndSadGhost`, `WndQuickBar`, `WndGame`, `WndDeath`), `HudController` + `RP/ui/{_ui_defs,hud_screen,spd_hud}.json` (sin corazones/hotbar/locator_bar, con `hud_player_renderer` skin real + protocolo 49B ASCII), `GameRuntimeController` + `main.ts` compilado a `BP/scripts/main.js` (3.1 MB, `early-execution` safe) y `.mcaddon` (27.57 MiB) | **100 % completado y verificado en BDS `1.26.65.1` real** (105/105 unit tests PASS, `validate` 0 errores, BDS real `19/19` bloques, `33/33` entidades, `102` sonidos/`31` músicas, 6 clases round-trip, `0` errores). |
| **E2E + M5** (`F24`–`F25`) | Suites E2E de caja opaca (`tests/e2e/tier1..tier4`), `TEST_READY.md`, auditoría final y `.mcaddon` de entrega Fase 1 | **Siguiente paso inmediato (recta final)**. |

---

## 4. Prueba Rápida en Vivo (PC / Móvil) con `dist/ShatteredPixelDungeon_Bedrock.mcaddon`

Antes de arrancar `M2`/`M3`/`M4`, puedes importar `dist/ShatteredPixelDungeon_Bedrock.mcaddon` en Minecraft Bedrock `1.26.60.5+` (**SIN activar ningún toggle experimental**) y validar en 2 minutos los 5 comportamientos dependientes del cliente:

- `/scriptevent spd:probe_help` — lista todos los comandos.
- `/scriptevent spd:probe_gallery` — genera frente a ti los 19 bloques (`spd:vis` 0/1/2, agua 2×2, escaleras 2×2), los 6 héroes + mobs 2.5D ciclando animaciones, `ui_icon` (en modo `icons.png` y modo `items.png`), `door_entity` abriendo/cerrando, `TextPrimitive` y partículas `spd:damage_digit`/`spd:damage_icon`.
- `/scriptevent spd:probe_input` — muestra en tiempo real `inputInfo.getMovementVector()` (`x, y`), `lastInputModeUsed`, `dir8`, swings y cambios de slot de hotbar (**confirma si `A` da `x > 0` o `x < 0`** en teclado y táctil).
- `/scriptevent spd:probe_hud` — alterna `hideAllExcept([Crosshair, TouchControls])` vs `resetHudElementsVisibility()` (verifica `playerHotbarSelectedSlotChange` con hotbar oculta).
- `/scriptevent spd:probe_anim` — prueba `spd:cinematic` + `animation.spd.player_stair_walk` mostrando tu skin real.
- `/scriptevent spd:probe_audio` — prueba `spd.ui.open`, `spd.hit_slash` y la música `spd.music.sewers_1`.
- `/scriptevent spd:probe_fog <normal|dark|torch|blind|void|clear>` y `/scriptevent spd:probe_lang <es|en|pt|fr>`.

---

## 5. Cómo Reconstruir y Verificar Todo (Windows / Linux / macOS)

```bash
npm install
npm run assets          # 6 etapas deterministas (~4.6s)
npm run build           # tsc --noEmit + esbuild --minify -> BP/scripts/main.js
npm run test:unit       # 58/58 unit tests (Node 24+ o Bun)
npm run validate        # validador estricto Bedrock 1.26.60.5 (0 errores)
npm run pack            # genera dist/SPD_BP.mcpack, SPD_RP.mcpack y .mcaddon determinista
python tools/bds_smoke_test.py   # opcional: prueba en BDS 1.26.65.1 aislado (~10s, 0 errores)
```
