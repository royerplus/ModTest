# Guía de Reanudación — Shattered Pixel Dungeon en Primera Persona (Minecraft Bedrock `1.26.60.5`)

> **Última actualización**: 2026-12-01  
> **Repositorio**: `https://github.com/royerplus/ModTest` (`main`)  
> **Avance aproximado Fase 1 (`F01`–`F25`)**: **~28 % – 30 %**  
> **Objetivo actual**: Completar **100 % de la Fase 1** (Alcantarillas Pisos 1–5 + Jefe Goo + 6 clases + HUD/ventanas 2D/cinemáticas 3D + `.mcaddon` verificado) y **detenerse al terminar Fase 1** antes de pasar a Fase 2 (Prisión) para revisar con el usuario.

---

## 1. Decisiones Obligatorias Aprobadas por el Usuario

1. **Alcance Fase 1**: Vertical slice completo y jugable de **Alcantarillas (Pisos 1–5 + Jefe Goo + Sala Secreta del Rey Rata + Misión del Fantasma Triste)** incluyendo **las 6 clases jugables desde Fase 1**: Guerrero, Mago, Pícaro, Cazadora (arquera), Duelista y Clérigo.
2. **Assets y licencia (Opción A)**: Usar y convertir los sprites, tilesets y audios reales de `00-Evan/shattered-pixel-dungeon` `v4.0.3` bajo licencia **GPLv3** ([LICENSE](../LICENSE) + [CREDITS.md](../CREDITS.md)).
3. **Escala espacial**: **`2×2×4` bloques por casilla** de SPD.
4. **Primera pantalla (Title / Lobby)**:
   - Entorno **completamente en negro** (`spd:void_black`) con **límites estrictos de movimiento** (sin muros de piedra visibles).
   - Justo enfrente, la **pantalla original de Shattered Pixel Dungeon en 2D fija en el mundo** controlada 100 % por **clicks izquierdos**, incluyendo el **botón/selector de cambio de idioma en vivo** (`es`, `en`, `pt`, `fr`) hasta elegir personaje (6 clases) e **Iniciar**.
5. **Controles en 1ª persona**:
   - Movimiento por turnos **1 paso = 1 casilla (`2.0m`)** en **8 direcciones** (habilitando las **diagonales / esquinas**: `W+A`, `W+D`, `S+A`, `S+D` y los 8 sectores del joystick).
   - **Doble click izquierdo** sobre enemigos (1er click fija objetivo + retícula + `spd.click`; 2do click ataca o avanza).
   - **Ventanas de interfaz 2D fijas en el mundo** (nunca pegadas a la cara, con **sonido obligatorio `spd.ui.open`** al abrirse, guardia anti-misclick de `0.2s` en abismo).
   - **HUD estilo SPD original** eliminando corazones y slots de inventario vanilla, mostrando la **skin real del usuario** en `StatusPane` y en las cinemáticas 3ª persona de escaleras 3D/abismo.

---

## 2. Documentos de Referencia Guardados en GitHub

- Especificación completa de las 25 features (`F01`–`F25`): [`PROJECT.md`](../PROJECT.md)
- Infraestructura de pruebas E2E (`Tiers 1–4`): [`TEST_INFRA.md`](../TEST_INFRA.md)
- Plan maestro aprobado: [`docs/PLAN.md`](PLAN.md)
- Mapa del submódulo oficial `reference/bedrock-samples` (`1.26.60.5`): [`docs/MAPA_BEDROCK.md`](MAPA_BEDROCK.md)
- Informes técnicos de investigación (Fase 0):
  - [`docs/SURVEY_BEDROCK_1_26_60.md`](SURVEY_BEDROCK_1_26_60.md)
  - [`docs/SURVEY_SPD_4_0_3.md`](SURVEY_SPD_4_0_3.md)
  - [`docs/SURVEY_ARCHITECTURE_25D.md`](SURVEY_ARCHITECTURE_25D.md)

---

## 3. Qué Está Completado vs Pendiente (Fase 1)

| Sub-hito | Contenido | Estado actual |
|---|---|---|
| **M1A** (`F01`, `F02`, `F06`) | Workspace TS, `LICENSE` GPLv3, `CREDITS.md`, `tools/asset-pipeline/fetch_spd_assets.py`, `build_i18n.py` (4 idiomas `es/en/pt/fr`, 5,088 claves), `packages/shared/` | **100 % completado y verificado** (53/53 pruebas unitarias, 0 errores `tsc`, commit `20171a1`). |
| **M1B** (`F03`, `F04`) | `tools/asset-pipeline/extrude_25d.py` (extrusor 3 capas para 33 entidades), `tools/asset-pipeline/build_blocks_3d.py` (bloques Alcantarillas `spd:vis` 0/1/2 + escaleras 3D `stairs_down`/`stairs_up`) y **327 archivos generados en `packs/`** | **~95 % completado** (ya pasó 0 errores AJV contra los 1,029 esquemas Mojang `1.26.60`, determinismo SHA-256 en doble pasada y 53/53 `npm run test:unit`; se pausó a mitad de su revisión externa para ahorrar cuota). |
| **E2E-1** (parte de `F24`) | `tests/e2e/harness/{bedrock-runtime-driver,contract-loader,pack-inspector,index}.ts` | **~95 % completado** (0 errores `tsc`, 163/163 assertions; auditoría limpia, solo quedaron 3 ajustes menores en `bedrock-runtime-driver.ts` sobre `SoundDefinition.tags`, `SoundInstance` y `Camera`). |
| **M1C** (`F05`) | Pipeline de audio (`convert_audio.py`: 67 SFX `.mp3` → `.ogg` + 31 músicas + `spd.ui.open/close/hover` + silenciado vanilla), texturas UI (`chrome.png`, `hud_screen.json` assets), partículas de daño, nieblas y preset de cámara `spd_cinematic.json` | **Pendiente (0 %)** — **Siguiente paso inmediato**. |
| **M1D** (`F07`) | `tools/validate-pack.ts` + `tools/package-addon.ts` (generación `.mcpack` / `dist/ShatteredPixelDungeon_Bedrock.mcaddon`) | **Pendiente (0 %)**. |
| **M2** (`F08`–`F13`) | `packages/spd-core`: PRNG determinista, Alcantarillas Pisos 1–5 + sala Rey Rata, `ShadowCaster` FOV 8 octantes, cola de turnos `Actor` + movimiento 8-dir, **las 6 clases**, combate + sorpresa + identificación aleatoria, 14 enemigos + Sad Ghost + Jefe Goo | **Pendiente (0 %)**. |
| **M3** (`F14`–`F18`) | `packages/bedrock-adapter`: Lobby negro + Arenas Ping-Pong A/B, sync 2.5D + daño flotante 1ª persona, niebla 3 estados + iluminación `spd:vis`, `AudioDirector`, cinemáticas 3ª persona con skin real | **Pendiente (0 %)**. |
| **M4** (`F19`–`F23`) | Input 8-dir + doble click enemigos, Title Screen negro 100% click izquierdo + selector de idioma + 6 clases, ventanas 2D fijas en el mundo (`WndOptions`, `WndBag`, `WndInfoMob`, etc.) + `spd.ui.open`, `RP/ui/hud_screen.json` sin corazones/hotbar con skin real, `GameRuntimeController` + bundle `esbuild` | **Pendiente (0 %)**. |
| **E2E + M5** (`F24`–`F25`) | Suites E2E (`Tiers 1–4`), pruebas finales y `dist/ShatteredPixelDungeon_Bedrock.mcaddon` listo para instalar | **Pendiente (0 %)**. |

---

## 4. Cómo Retomar Rápido (en Esta Cuenta o en Otra)

Si se clona desde cero en una nueva máquina/cuenta:
```bash
git submodule update --init --recursive --depth 1
npm install
python3 tools/asset-pipeline/fetch_spd_assets.py
npm run build
npm run test:unit
```

> **Consejo para rendir mucho más la cuota de tokens**: Para los siguientes hitos (`M1C → M1D → M2 → M3 → M4 → M5`), implementar y verificar directamente con pruebas reales (`npm run build`, `npm run test:unit`, `bun test`, `validate-pack.ts`) en vez de lanzar múltiples oleadas paralelas de 5–10 subagentes por cada sub-hito consume una fracción mínima de cuota y avanza mucho más rápido.
