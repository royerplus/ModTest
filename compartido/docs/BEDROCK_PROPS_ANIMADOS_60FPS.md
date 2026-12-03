# Guía Técnica: Props Interactivos Animados a 60–144 FPS en Minecraft Bedrock (Sin Parpadeo y 100% Spameables)

> **Caso real documentado:** `fnaf1:estante_peluches` + `fnaf1:peluches_estante_ent` en `mod-fnaf1` (Bedrock `1.21.90` / `1.26`, `@minecraft/server` `2.6.0+`).
> **Objetivo:** Registrar todo lo que falló, las reglas reales de ejes/rotaciones/UV de Bedrock comprobadas en capturas dentro del juego, y el patrón definitivo para animar props interactivos sin repetir dolores de cabeza.

---

## 1. Resumen Ejecutivo (El Patrón Ganador)

Cuando un bloque decorativo necesita **animación 3D fluida a 60–144 FPS** al hacer clic (aplastarse, rebotar, girar, tambalearse) **sin parpadeo, sin cambio de iluminación/textura y pudiendo spamear clics**:

1. **Bloque sólido (`minecraft:block`)** = solo colisión, caja de selección, clic (`faceLocation`) y las partes estáticas (el marco de madera).
   - Incluye un estado `0/1` (`fnaf1:aplastado`) + `minecraft:geometry` con `bone_visibility` para que **en el inventario** muestre el mueble completo (`0`), pero **en el mundo** oculte la copia estática (`1`) una sola vez al vincularse con su entidad.
2. **Entidad permanente ultraligera (`minecraft:entity`)** = renderiza las piezas móviles **siempre en el mismo pipeline** (nunca se crea ni destruye al hacer clic).
   - Sin IA, sin físicas, sin gravedad, sin colisión (`0.0 × 0.0`), `minecraft:body_rotation_blocked: {}` y `minecraft:persistent: {}`.
   - Agrupa varias sub-piezas en **una sola entidad** usando huesos independientes con pivote propio (ej. `p0..p3` = 4 peluches en 1 sola entidad → solo `12` entidades para 48 peluches).
3. **Disparo spameable con contadores enteros + física de resorte en Molang (`pre_animation`)**:
   - Una propiedad entera `0..15` (`client_sync: true`) por cada sub-pieza (`fnaf1:c0`..`fnaf1:c3`).
   - Cada clic solo suma `(cur + 1) & 15`: **cero cambios de bloque, cero reconstrucción de chunks, cero spawn/despawn**.
   - El cliente detecta el cambio de contador en `pre_animation`, guarda `q.life_time` y evalúa una ecuación de resorte amortiguado a la tasa nativa del monitor (60/120/144 FPS).

---

## 2. Lo que NO funcionó (y exactamente por qué)

### Enfoque fallido A — Ocultar el bloque y spawnear una entidad temporal por clic
* **Síntoma 1 (parpadeo instantáneo y flash de otro modelo):** `dim.spawnEntity()` envía el paquete `AddActor` con las propiedades por defecto (`fnaf1:tipo = 0` = Freddy) y `ent.setProperty(...)` llega en un paquete aparte; durante 1–2 cuadros aparece Freddy encima de Bonnie/Chica/Foxy, además de que `setPermutation` (hilo de chunks) y `spawnEntity` (hilo de actores) no caen en el mismo frame.
* **Síntoma 2 (cambio brusco de textura/sombra al entrar y salir):** el bloque usa `opaque` con *Ambient Occlusion* (sombras oscuras dentro del estante) y `face_dimming`, mientras la entidad usa `entity_alphatest` (sombreado liso de mob). Intercambiar bloque ↔ entidad siempre produce un salto visual de luz.
* **Síntoma 3 (corte brusco al terminar):** el servidor no sabe exactamente en qué milisegundo empezó la animación del cliente (latencia de 1–3 ticks), así que al restaurar el bloque la entidad se corta a mitad del rebote.

### Enfoque fallido B — Animación 100% en bloque con `bone_visibility` paso a paso
* **Ventaja:** 0 entidades, 0 parpadeo, 0 cambio de luz (usa la API oficial `minecraft:geometry` → `bone_visibility` con `q.block_state(...)`, máx. `64` huesos y máx. `16` valores por estado).
* **Limitación real:** los bloques custom de Bedrock **no soportan `.animation.json`**; animar por estados de bloque queda limitado a **20 FPS** (`50 ms` por tick con reconstrucción de chunk), se ve entrecortado y no permite spamear ni animar varias piezas de forma independiente con fluidez.
* **Cuándo SÍ usarlo:** estados discretos o de 2 poses (lámpara encendida/apagada, palanca de maquinita arcade, llave de agua, puertas/tapas instantáneas).

---

## 3. Trampas de Coordenadas, UV y Rotación entre Bloques y Entidades en Bedrock

Todas estas reglas fueron **comprobadas empíricamente en capturas reales del juego** (comparando `estante_peluches` sólido vs `peluches_estante_ent`, `archivador_ent`, `panel_custom_fondo` y `freddy` en escenario):

| Eje / Propiedad (mirando hacia el **Sur `+Z`**, jugador viendo al **Norte `-Z`**) | Bloque (`cardinal_direction = "south"`, `rot: [0, 180, 0]`) | Entidad (`yaw = 0`, `orient.rot = [0, yaw - body_y_rotation, 0]`) | ¿Hay que invertir al pasar Bloque → Entidad? |
|---|---|---|---|
| **Posición `X` de cubos (`origin.x`)** | `-X` = izquierda pantalla, `+X` = derecha pantalla | `-X` = izquierda pantalla, `+X` = derecha pantalla | **NO.** Nunca espejes `origin.x` ni `pivot.x`. |
| **Posición `Z` de cubos (`origin.z`)** | `-Z` = frente hacia jugador, `+Z` = fondo del estante | `-Z` = frente hacia jugador, `+Z` = fondo del estante | **NO.** Si la entidad nace en `(x + 0.5, y, z + 0.5)`, usa el mismo `(sx, sy, sz)`. |
| **UV horizontal de cara `north` (`u: 0 → max`)** | `u = 0` izquierda pantalla, `u = max` derecha pantalla | `u = 0` izquierda pantalla, `u = max` derecha pantalla | **NO.** Nunca voltees la textura ni los UVs horizontales. |
| **Rotación `Z` en cubos (`cube.rotation[2]`)** | **Signo INVERTIDO** respecto a entidades | Signo normal de entidad (`-14` brazo izq / `+14` brazo der abren `/ \`) | **SÍ (`rz_bloque = -rz_entidad`).** Si usas el mismo signo, brazos y orejas se voltean al revés. |
| **Yaw por dirección cardinal del bloque** | `north: 0`, `east: 270`, `south: 180`, `west: 90` (`transformation`) | `south: 0`, `west: 90`, `north: 180`, `east: -90` (`fnaf1:yaw`) | Usar tabla `YAW_PELUCHE` separada de `ROT_BLOQUE`. |
| **Texturas de hocico / caras con detalle frontal** | Usar `caras(n=detalle, e=liso, w=liso, u=liso, d=liso)` | Igual | Nunca pongas una textura con nariz/boca en `e, w, u, d` o se repetirá de lado y arriba. |

---

## 4. Implementación Exacta del Patrón Definitivo

### A. Geometría y Entidad BP/RP ([fnaf1_decoracion_v5.py](file:///c:/Users/PC/Downloads/royerdos/tools/fnaf1_decoracion_v5.py))

1. **Bloque (`BP/blocks/estante_peluches.json`):**
   - Estados: `fnaf1:var: [0, 1]` y `fnaf1:aplastado: [0, 1]`.
   - Huesos del bloque: `"marco"` (siempre `true`) y `"peluches"` (`"q.block_state('fnaf1:aplastado') == 0"`).
   - **Regla oficial de Mojang:** si usas `bone_visibility` dentro de `permutations`, **debes incluir también** el objeto `minecraft:geometry` con `bone_visibility` en los `components` base.

2. **Entidad BP (`BP/entities/peluches_estante_ent.json`):**
   - Propiedades `client_sync: true`: `fnaf1:var` (`0..1`), `fnaf1:yaw` (`-180..360`), `fnaf1:c0..c3` (`0..15`).
   - Eventos `fnaf1:v0` y `fnaf1:v1` con `"set_property": { "fnaf1:var": 0|1 }` para pasarlos en `spawnEvent` desde el primer frame.
   - Componentes clave: `collision_box: { width: 0, height: 0 }`, `physics: { has_gravity: false, has_collision: false }`, `body_rotation_blocked: {}`, `persistent: {}`, `damage_sensor` inmune.

3. **Entidad RP (`RP/entity/peluches_estante_ent.entity.json`) — Física elástica Molang a 60–144 FPS:**
   - Reutiliza directamente la textura del bloque (`textures/fnaf1/blocks/estante_peluches`), sin duplicar PNG.
   - Una sentencia por elemento en `initialize` y `pre_animation` (100% compatible con cualquier versión del parser Molang):
   ```json
   "initialize": [
     "v.l0 = -1;", "v.t0 = -99;", "v.w0 = 0;"
   ],
   "pre_animation": [
     "v.c0 = q.property('fnaf1:c0');",
     "v.t0 = (v.l0 >= 0 && v.c0 != v.l0) ? q.life_time : v.t0;",
     "v.l0 = v.c0;",
     "v.d0 = q.life_time - v.t0;",
     "v.w0 = (v.d0 >= 0 && v.d0 < 0.72) ? (math.exp(-6.2 * v.d0) * math.sin(v.d0 * 1440)) : 0;"
   ]
   ```
   - **Por qué `v.l0 = -1`:** evita falsos rebotes al cargar el chunk; solo dispara cuando `v.l0 >= 0` y el contador cambia por un clic real.
   - **Por qué es 100% spameable:** cada clic cambia `c0` de nuevo (`(cur + 1) & 15`), reiniciando `v.t0 = q.life_time` al instante sin esperar a que termine el rebote anterior.

4. **Animación (`RP/animations/fnaf1_peluches_estante.animation.json`):**
   - Cada hueso `p0..p3` tiene su pivote en la base de su peluche `(sx, sy, sz + 1.6)`:
   ```json
   "p0": {
     "scale": [
       "1.0 + (v.w0 > 0 ? 0.50 : 0.28) * v.w0",
       "1.0 - (v.w0 > 0 ? 0.66 : 0.16) * v.w0",
       "1.0 + (v.w0 > 0 ? 0.44 : 0.24) * v.w0"
     ],
     "rotation": [
       "5.0 * v.w0",
       0,
       "(math.mod(v.l0, 2) == 0 ? 1 : -1) * 8.0 * v.w0"
     ]
   }
   ```
   - El factor asimétrico en `scale_y` (`0.66` al aplastarse vs `0.16` al estirarse) da un aplastón gordito muy expresivo sin que el sombrero atraviese la repisa superior.
   - `math.mod(v.l0, 2)` alterna el balanceo izquierda/derecha en cada clic al spamear.

### B. Script ([main.js](file:///c:/Users/PC/Downloads/royerdos/mod-fnaf1/BP/scripts/main.js#L2693-L2807))

- `onPlace`: crea la entidad permanente y pone `fnaf1:aplastado = 1`.
- `onPlayerBreak`: elimina la entidad en ese bloque.
- `onPlayerInteract`:
  - Antirrebote de solo `1 tick` (hasta 20 clics/seg).
  - Detecta cuál de los 4 cuadrantes se tocó usando `ev.faceLocation`.
  - Solo hace `ent.setProperty("fnaf1:c" + slotIdx, (cur + 1) & 15)` + sonido `.ogg` + partícula `*plaf`.
- Auto-migración de mundos ya construidos: `asegurarPeluchesPizzeria()` convierte automáticamente los 12 estantes existentes al cargarse el chunk del vestíbulo y luego detiene su intervalo (`0%` CPU en reposo).

---

## 5. Checklist Rápido para Futuros Props Animados

- [ ] ¿Necesita >20 FPS o spam de clics? → Usa **Bloque marco sólido + Entidad permanente con contadores Molang `c0..cN`**.
- [ ] ¿Solo cambia entre 2 estados fijos (prendido/apagado, abierto/cerrado sin curva)? → Usa **Bloque puro con `bone_visibility`** (0 entidades).
- [ ] Si conviertes un modelo de bloque a entidad: **NO espejes X**, **NO voltees la textura**, **SÍ invierte el signo de `cube.rotation[2]`**.
- [ ] Usa `SpawnEntityOptions` (`initialRotation`, `spawnEvent` con `set_property`) + `minecraft:body_rotation_blocked: {}` + `minecraft:persistent: {}`.
- [ ] Revisa siempre el `ContentLog` en `C:\Users\PC\AppData\Roaming\Minecraft Bedrock\logs\` si algo no se comporta como esperas (ahí salen avisos silenciosos de Molang, enums y materiales).
