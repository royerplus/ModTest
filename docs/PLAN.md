# Plan Maestro de Arquitectura, Diseño Visual y Ejecución — Shattered Pixel Dungeon en Primera Persona para Minecraft Bedrock (`1.26.60.5`)

> **Estado**: Propuesta de diseño e implementación (`/plan`) — **Sin cambios de código en el repositorio hasta tu aprobación y confirmación de decisiones.**
> **Repositorio**: `/home/antigravity/royerplus/ModTest` (`main`)
> **Plataforma verificada**: Minecraft Bedrock Edition **`1.26.60.5`** (`min_engine_version: [1, 26, 60]`, `@minecraft/server@2.11.0`, `@minecraft/server-ui@2.3.0`, `@minecraft/server-graphics@1.0.0` — **100 % APIs estables, cero toggles experimentales**).
> **Referencia upstream verificada**: `00-Evan/shattered-pixel-dungeon` `v4.0.3` (`0fbf411d`, 1,302 archivos Java, 78 hojas de sprites, 28 tilesets, 67 SFX `.mp3`, 31 pistas `.ogg`).

---

## 1. Resumen Ejecutivo y Viabilidad Técnica

Tras auditar en detalle `reference/bedrock-samples` (`v1.26.60.5`), `docs/MAPA_BEDROCK.md`, la documentación oficial de Bedrock y el repositorio oficial de *Shattered Pixel Dungeon* (`v4.0.3`), confirmamos que **todos y cada uno de los requisitos solicitados son 100 % realizables en Minecraft Bedrock `1.26.60.5` usando exclusivamente APIs estables**.

Cinco descubrimientos clave de Bedrock `1.26.60.5` desbloquean la experiencia exacta que buscas sin "trucos feos" ni mods externos:
1. **`world.primitiveShapesManager` + `TextPrimitive` (estable en `2.11.0`)**: Permite texto dinámico real anclado en el espacio 3D (`useRotation: true`, fondo transparente, oclusión por profundidad `depthTest: true`) para las **ventanas 2D fijas en el mundo** y en modo billboard (`useRotation: false`) para textos flotantes de combate.
2. **`world.afterEvents.playerSwingStart` (`Attack`, estable en `2.11.0`)**: Detecta **cualquier click izquierdo / golpe** incluso al aire o a distancia, ideal para la pantalla inicial por clicks izquierdos, botones de ventanas 2D en el mundo y doble click sobre enemigos.
3. **`InputInfo.getMovementVector()` + `PlayerInputPermissions` (estables)**: Bloquear `InputPermissionCategory.Movement` detiene el caminar libre de Minecraft **pero sigue permitiendo leer WASD / joystick**, logrando un movimiento **estrictamente por turnos paso a paso en primera persona** mientras la cámara libre sigue siendo fluida.
4. **`Camera.playAnimation(CatmullRomSpline)` + preset `spd_cinematic` (`extend_player_rendering: true`) + `hud_player_renderer`**: Permite cinemáticas cinematográficas en tercera persona bajando/subiendo escaleras 3D mostrando **la skin real del usuario**, y además proyectar esa misma skin en vivo en el retrato superior izquierdo del HUD estilo SPD.
5. **`player.fogSettings` + bloques con emisión de 3 estados (`spd:vis = 0/1/2`) + `player.setPropertyOverrideForEntity` + `@minecraft/server-graphics`**: Replica fielmente el campo de visión reducido y la niebla de guerra de 3 estados de SPD (no explorado / explorado tenue / visible) tanto en gráficos Clásicos como en Vibrant Visuals (`Deferred`).

---

## 2. Arquitectura Espacial: Escala del Mundo y Mazmorra Multi-Piso

### 2.1 Escala Óptima: `2×2×4` bloques por cada casilla de SPD

Analizamos `1×1×3`, `2×2×4` y `3×3×5` bloques por casilla (tile) de *Shattered Pixel Dungeon*. **`2×2` horizontal × `4` bloques de altura interior** es la única escala que satisface todas las restricciones matemáticas y visuales de Bedrock al mismo tiempo:

| Criterio | `1×1×3` | **`2×2×4` (Recomendada)** | `3×3×5` |
|---|---|---|---|
| **Pasillos (1 casilla de SPD)** | `1.0m` (claustrofóbico; sprites atraviesan paredes) | **`2.0m` (`0.7m` libres por lado; sensación clásica de dungeon crawler)** | `3.0m` (salas demasiado vacías) |
| **Alcance diagonal cuerpo a cuerpo** (límite Bedrock `≈ 3.0m`) | `1.41m` (enemigos pegados a la cámara) | **`2√2 = 2.83m` centro a centro; borde hitbox `~2.23m < 3.0m` (CUMPLE)** | `4.24m` (**ROMPE golpe diagonal nativo**) |
| **Escalera 3D en 1 casilla** | `1×1m` (no caben peldaños + cámara 3ª persona) | **`2×2m` (32×32 px): 4 peldaños esculpidos, brocal, antorcha y órbita libre** | Demasiado monumental para 1 casilla |
| **Ventana 2D fija en pasillo** | `≤ 0.8m` (ilegible o atraviesa paredes) | **Panel `1.6m × 1.1m` a `1.4m` con `0.2m` de margen por lado** | Flota muy lejos |
| **Piso más grande (`52×52` `Feeling.LARGE`) vs límite `100` chunks/tickingarea** | `16–25` chunks | **`49–64` chunks (`≤ 100` — cabe en 1 solo `tickingarea`)** | `100–121` chunks (**EXCEDE el límite**) |
| **Paso por turno** | `1.0m` (entrecortado) | **`2.0m` interpolado en `180–200ms` (4 ticks) — firme y ágil** | `3.0m` (se siente teletransporte) |

### 2.2 Envolvente Vertical (`Y = 85..104`) y Arenas Doble-Buffer (Ping-Pong)
- **`Y = 104`**: Techo sellado oscuro (bloquea 100 % la luz solar del Overworld para que el motor de iluminación/niebla de SPD tenga control absoluto).
- **`Y = 100..103`**: Espacio interior (ojos del jugador en `Y = 101.62`, puertas 3D de `2.0m × 2.5m`, antorchas en `Y = 102.2`, escaleras ascendentes `Y = 100 → 103.5`).
- **`Y = 99`**: Capa de suelo (suelo normal, agua hundida `2px`, trampas incrustadas, hueco de escalera descendente `Y = 97..99`).
- **`Y = 86..98`**: Pozo de **abismo (`CHASM`)** de 13 bloques de profundidad con paredes oscuras de la región, fondo negro en `Y = 85` y partículas de neblina ascendente.
- **Distribución del mundo (Overworld plano/vacío sellado)**:
  1. **Cámara del Lobby / Título** en `(0, 100, 0)` (`2×2` chunks fijos): sala de piedra iluminada con antorchas donde aparece el jugador mirando de frente a la gran interfaz inicial 2D interactuable con click izquierdo.
  2. **Arenas Ping-Pong (`Arena A` en `256, 100, 256` y `Arena B` en `512, 100, 256`)**: En SPD solo un piso está activo mientras los pisos visitados se guardan serializados en memoria. Mientras se reproduce la cinemática de `2.85s` bajando escaleras en `Arena A`, el motor construye asíncronamente el siguiente piso en `Arena B` (`dimension.fillBlocks` en lotes de ticks). Al fundir a negro, el jugador aparece ya en `Arena B` sin pantallas de carga congeladas.

---

## 3. Diseño Detallado por Requisito del Usuario

### 3.1 Primera Persona por Turnos ("cada movimiento es un paso")
- **Bloqueo limpio de movimiento libre**: `player.inputPermissions.setPermissionCategory(InputPermissionCategory.Movement, false)` manteniendo `Camera = true` (mirada libre suave en 1ª persona).
- **Lectura de dirección**: `player.inputInfo.getMovementVector()` (verificado activo aun con `Movement` deshabilitado) se cuantiza con zona muerta (`0.35`) respecto a la orientación actual de la cámara (4 u 8 direcciones de SPD) y un debounce de repetición al mantener pulsado.
- **Paso animado + Cola de Tiempo exacta de SPD**:
  - Cada paso mueve al jugador exactamente 1 casilla (`2.0m`) mediante interpolación fluida en 4 ticks (`~200ms`) con suave vaivén vertical + `spd.step` (o `spd.water` / `spd.grass`).
  - Al iniciar el paso, el motor avanza la cola de prioridad flotante de `Actor` (`TICK = 1.0`, velocidades fraccionarias como Cangrejo `2.0x`, hambre, regeneración, buffs, IA de enemigos en 6 estados: `SLEEPING`, `WANDERING`, `INVESTIGATING`, `HUNTING`, `FLEEING`, `PASSIVE`).
  - Los enemigos se mueven **en sincronía visual** durante ese mismo turno antes de habilitar el siguiente paso, con interrupción automática si aparece un enemigo nuevo, pisas una trampa o llegas al borde de un abismo.

### 3.2 Elementos 2D con Profundidad y Enemigos No Planos con Animaciones en Bucle
Para que los sprites pixel-art de SPD tengan **verdadera profundidad volumétrica** y los enemigos se sientan vivos y nunca como "cartulinas planas":
- **Pipeline automatizado de extrusión 2.5D en 3 capas (`tools/asset-pipeline/extrude_25d.py`)**:
  - Toma cada frame de los 78 spritesheets de SPD y calcula la distancia de borde de cada píxel opaco:
    - **Ítems, gotas, trampas, props**: extrusión sólida uniforme de `1.5–2.0` unidades (aspecto de pieza voxel-pixel sólida).
    - **Enemigos y NPCs (relieve esculpido de 3 capas)**: contorno exterior `2.0` u, capa media `3.2` u, núcleo/torso central `4.2` u → volumen orgánico redondeado sin modelado manual.
  - **Greedy Meshing rectangular 2D**: reduce cada frame de ~120 cubos a **14–32 cubos** (~75–82 % menos geometría), con UVs por cara (`format_version: "1.21.0"`, evitando el bug de Box UV en espesores `<1`) y bordes laterales auto-sombreados al `78%` de luminancia para dar relieve nítido incluso con poca luz.
- **Animación de cuadros sin recortes + movimiento continuo en bucle**:
  - En lugar de desplazar UVs sobre una malla fija (que cortaría extremidades entre frames), cada enemigo exporta sus frames únicos (`f0..fK`) y los alterna a **60 FPS en el cliente** mediante `render_controllers` con `"arrays.geometries"` (`Array.frames[v.frame_idx]`) siguiendo las tablas y FPS exactos de SPD (ej. Rata: `idle` 2 FPS, `run` 10 FPS, `attack` 15 FPS, `die` 10 FPS; Goo: `pump` 20 FPS + partículas de advertencia).
  - **Truco anti-planitud**: En vez de billboarding rígido de `0°` que esconde el grosor lateral, los enemigos usan **giro amortiguado hacia el jugador** + **animaciones procedurales en bucle continuo**:
    - *Idle*: respiración rítmica (`1.8 Hz` squash/stretch sutil) + ligero giro lateral `±6°` que deja ver el bisel 3D.
    - *Caminar*: salto/paso en arco de 2 tiempos + balanceo `±10°` + partículas de polvo.
    - *Atacar*: anticipación atrás (`120ms`) → embestida adelante (`80ms`) + efecto de corte + recuperación.
    - *Daño / Estados*: flash blanco (`overlay_color`), tinte de sangrado/fuego/escarcha + **disco de sombra de contacto** bajo los pies (`y = 0.02`) para anclarlos al suelo.
- **Entorno arquitectónico 3D fiel a SPD**:
  - **Puertas 3D con bisagra**: marco de piedra + hoja de madera/hierro que **gira `90°` al abrirse** (`spd.door_open`) y se cierra al salir (manteniéndose abierta si hay un ítem apoyado, igual que en SPD!). Puertas de cristal translúcidas (dejan ver el botín sin bloquear LOS).
  - **Hierba alta 3D**: láminas cruzadas pixel-art de `1.35m` que bloquean la visión y al pisarlas se aplastan (`spd.trample`) soltando rocío/semillas.
  - **Agua animada**: hundida `2px` con `flipbook_textures.json` (`water0..4.png`) y salpicaduras al caminar.

### 3.3 Comienzo por Clicks Izquierdos y Ventanas 2D Fijas en el Mundo (+ Sonido de Apertura)
- **Pantalla Inicial (Cámara del Lobby — 100 % clicks izquierdos antes de entrar al juego)**:
  - Apareces en la cámara inicial oscura con antorchas y música `theme_1.ogg`, sin HUD vanilla, solo una mira limpia.
  - Frente a ti (`Z = -3.2`) flota el mural 2D en el mundo de **Shattered Pixel Dungeon** (logo 2.5D + antorchas parpadeantes + fondo parallax) y botones biselados 2D (`ENTRAR A LA MAZMORRA`, `GUÍA`, `RANKINGS`, `OPCIONES`, `ACERCA DE`).
  - Al apuntar a un botón se ilumina su borde dorado y sobresale un `+4%`; **al dar click izquierdo (golpear)** se dispara `playerSwingStart`, suena `spd.click` y avanza al **Muro de Selección de Héroe** (tarjetas 2D de clases con emblema 2.5D, descripción y botón `INICIAR PARTIDA`).
- **Ventanas de Interfaz Fijas en el Mundo en 2D (nunca pegadas a la cara)**:
  - Al activarse cualquier ventana (`WndOptions` de **saltar al abismo**, `WndInfoMob`, `WndInfoCell`, `WndBag` inventario de 5 columnas, `WndUseItem`, `WndHero`, `WndTradeItem`, `WndSadGhost`, `WndGame`, `WndResurrect`):
    1. **Sonido obligatorio al abrir**: Se reproduce **`spd.ui.open`** (efecto de apertura nítido — añadido deliberadamente ya que SPD vanilla solo sonaba al pulsar botones), `spd.click` al pulsar botones y `spd.ui.close` al cerrar.
    2. **Anclaje anti-colisión en el mundo**: Se hace raycast frontal y lateral desde los ojos del jugador; el panel 2.5D (`chrome.png`, `entity_alphatest` + `"ignore_lighting": true` para leerse siempre aunque estés a oscuras) queda **fijo en esa coordenada del mundo** a `0.95–1.45m` frente a ti, ajustado lateralmente para nunca incrustarse en muros.
    3. **Precisión analítica Rayo-Plano**: En lugar de cajas AABB que se solapan cuando el panel está rotado, cada tick calculamos la intersección exacta entre tu mirada y el plano 2D del panel para iluminar el botón/slot exacto bajo la mira, y el click izquierdo (`playerSwingStart`) lo acciona. (En dispositivos táctiles, tocar el panel vía `playerInteractWithEntity` ejecuta el mismo cálculo como respaldo.)
    4. **Texto dinámico e iconos**: `TextPrimitive` (`useRotation: true`, `depthTest: true`, fondo alpha `0`) renderiza nombres, stats, precios y descripciones (en español) directamente sobre el panel; sub-entidades `uv_anim` renderizan iconos nítidos de ítems y monstruos.
    5. **Guardia anti-misclick en el abismo**: Igual que en SPD, la ventana *"¿Seguro que quieres saltar al abismo?"* ignora clicks durante los primeros `0.2s` (4 ticks) para evitar saltos accidentales.

### 3.4 Interacción con Enemigos por Doble Click y Números de Daño en 1ª Persona
- **Doble Click sobre Enemigos**:
  - **1er Click Izquierdo** mirando a un enemigo (a alcance cuerpo a cuerpo o dentro del FOV vía raycast): fija el objetivo, muestra un anillo/retícula 2.5D alrededor del enemigo + su barra de vida/nombre y reproduce `spd.click`, abriendo una ventana de `400ms` (8 ticks).
  - **2do Click Izquierdo** sobre el mismo enemigo:
    - Si está en alcance del arma (ortogonal o diagonal, o alcance extendido con lanza/látigo): **ataca inmediatamente** consumiendo el turno.
    - Si está lejos: inicia **aproximación automática paso a paso** (o dispara el arma/varita del quickslot activo si estás apuntando con ella).
  - **Click Derecho (o botón Examinar)**: abre la tarjeta 2D fija en el mundo `WndInfoMob` con descripción, vida, estados alterados y acciones (`Atacar` / `Lanzar` / `Cerrar`).
- **Puntos de Daño en Perspectiva de Primera Persona**:
  - Nacen exactamente sobre el torso del objetivo en 3D y flotan hacia arriba `1` casilla durante `1.0s` mirando hacia tu cámara:
    - **Números con iconos de SPD (`7×8` `text_icons.png`)**: Partículas personalizadas con `MolangVariableMap` (`particles_alpha`, `lookat_xyz`), animadas en GPU a **60 FPS** con los colores exactos del original (rojo daño físico/mágico, amarillo esquiva/bloqueo, verde curación/XP, naranja advertencia/jefe, blanco estándar + icono de ataque sorpresa `!`).
    - **Textos de estado arbitrarios** (`¡SORPRESA!`, `ESQUIVADO`, `BLOQUEADO`, `¡NIVEL +1!`): `TextPrimitive` billboard (`useRotation: false`, `depthTest: true`, fondo transparente).

### 3.5 HUD de Pantalla Estilo Original (Sin Slots Vanilla ni Corazones, con Skin del Usuario)
- **Supresión total del HUD vanilla**:
  - `player.onScreenDisplay.hideAllExcept([HudElement.Crosshair])` elimina **corazones, barra de hambre, armadura, hotbar/slots de inventario normal, barra de XP, efectos vanilla, nombre de ítem y muñeco vanilla**.
  - `gamerule playerwaypoints off` + `player.locatorBar.removeAllWaypoints()` oculta también la barra localizadora de Bedrock `1.21.90+`.
- **Nuevo HUD personalizado (`RP/ui/hud_screen.json`)**:
  - Alimentado en tiempo real desde TypeScript mediante un protocolo compacto 7-bit ASCII (1 byte/carácter para compatibilidad segura con el slicing `'%.Ns'` de JSON UI) sobre `#hud_title_text_string` + `#hud_subtitle_text_string` (suprimiendo el título vanilla cuando coincide el prefijo `SPD:`):
    - **Arriba-Izquierda (`StatusPane`)**: Retrato con **la skin real en vivo del jugador** usando `hud_player_renderer`! + Brújula hacia escaleras + **Barra de Vida (HP) + Escudo + vista previa de daño DoT** + número `HP/MAX` + Barra de EXP + Nivel + Fila de Buffs/Debuffs (Hambre, Sangrado, Veneno, Antorcha, etc.).
    - **Arriba-Derecha (`MenuPane`)**: Número de Piso + icono de Sensación del Piso (`OSCURO`, `AGUA`, `ABISMO`, etc.) + Llaves del piso + **Indicador de Peligro** (calavera roja + contador de enemigos visibles).
    - **Arriba-Centro (`BossHealthBar`)**: Solo visible en combates contra jefes (con partículas de sangre al entrar en fase furiosa ≤50 %).
    - **Abajo (`Toolbar` + `GameLog`)**: Indicadores de Esperar (Reloj), Buscar (Lupa), 6 Quickslots, Mochila + contador de Oro, y 3 líneas de registro de combate con colores de SPD.
  - **Nota técnica clave de controles del Toolbar**: Como en Bedrock PC el HUD en pantalla no recibe clicks del ratón mientras miras con la mira, asignamos atajos directos limpios (`Shift` = Esperar / mantener = Descansar; `Espacio` = Examinar / doble toque = Buscar; `Click derecho` al aire o tecla de menú = abrir panel 2D de Mochila / Quickslots en el mundo; teclas `1–6` = Quickslots sujetos a prueba en cliente real en Hito 1).

### 3.6 Efectos de Luz y Visión Reducida (Fog of War de 3 Estados)
Replicando el `ShadowCaster` de 8 octantes de SPD:
- **Niebla por jugador (`player.fogSettings.push`)** con perfiles por región (`Sewers`, `Prison`, `Caves`, `City`, `Halls`) y radio dinámico en bloques (`render_distance_type: "fixed"` + sección **`volumetric`** para compatibilidad con Vibrant Visuals + `@minecraft/server-graphics`):
  - Visión normal (`8` casillas = `16m`): niebla empieza en `10m` y cierra en `17.5m`.
  - Piso oscuro (`5` casillas = `10m`): niebla `4.5m → 10.5m`.
  - Con Antorcha (`Light` buff): radio ampliado y tinte cálido ámbar.
  - Ceguera (`Blindness`) o Profundidad 24 (`2` casillas): niebla `1.5m → 4.5m`.
- **Bloques de suelo con iluminación de 3 estados (`spd:vis`)** (sin parpadeos ni entidades de luz flotantes):
  - `0` (**No explorado**): `light_emission: 0`, textura negra/en penumbra.
  - `1` (**Explorado en memoria**): `light_emission: 3`, textura desaturada tenue.
  - `2` (**Visible en FOV actual**): `light_emission: 10`, textura completa iluminada.
- **Ocultación real de enemigos fuera de FOV**: `player.setPropertyOverrideForEntity(mob, 'spd:in_fov', false)` oculta enemigos fuera de tu línea de visión (salvo con poción de Visión Mental) para que no haya spoilers tras paredes.

### 3.7 Escaleras 3D y Cinemáticas Fluidas en Tercera Persona (Skin Real del Usuario)
- **Diseño de las Escaleras 3D en 1 casilla (`2×2` bloques, dentro del límite Bedrock `30×30×30px`)**:
  - **Escalera de Bajada (`EXIT`)**: Hueco arquitectónico hundido en el suelo `2×2` con brocal bajo de piedra en 3 lados, **4 peldaños de piedra esculpidos** descendiendo suavemente (`Y: 99.65 → 99.25 → 98.85 → 98.45`) hacia un arco sombrío en el fondo iluminado por una pequeña antorcha de pared con brasas flotantes.
  - **Escalera de Subida (`ENTRANCE`)**: Arco abovedado de piedra (`Y: 100 → 103.5`) con **4 peldaños ascendentes** hacia un descansillo superior bañado en luz cálida con motas de polvo.
- **Cámara segura y preservación de Skin**:
  - Usamos el preset `BP/cameras/presets/spd_cinematic.json` (`inherit_from: "minecraft:free"`, `"player_effects": true`, `"listener": "player"`, `"extend_player_rendering": true`) sin alterar `player.entity.json` → **la skin exacta del usuario** (clásica, slim o Character Creator) camina por las escaleras.
  - Antes de lanzar la cámara, un raycast en 8 direcciones elige el ángulo trasero-lateral con mayor espacio libre (`≥ 2.4m`, margen `0.45m` de muros) para **cero recortes dentro de paredes**.
- **Guion de Cinemática de Bajada (`2.85s` / 57 ticks)**:
  1. `0.00–0.40s`: Bloqueo de controles; la cámara se despega con curva suave (`InOutCubic`) desde 1ª persona a un plano 3/4 elevado en 3ª persona mientras `Arena B` empieza a generar el siguiente piso en segundo plano.
  2. `0.40–1.55s`: `Camera.playAnimation(CatmullRomSpline)` acompaña en arco descendente mientras el jugador (con su skin y `player.playAnimation`) baja los 4 peldaños al compás de `spd.descend` + 4 pisadas sincronizadas (`spd.step`).
  3. `1.55–2.35s`: `camera.fade` a negro suave (`0.40s` in, `0.35s` hold) + banner del nuevo piso (`"Piso N+1 — Alcantarillas"`) + transición musical (`SoundInstance.fade`) + teletransporte silencioso al descansillo superior de `Arena B`.
  4. `2.35–2.85s`: Fade-out mostrando al jugador terminar los últimos 2 pasos al entrar en la nueva sala y transición suave de vuelta a `minecraft:first_person` (`InOutSine`).
- **Cinemática de Subida (`2.65s`)**: Plano heroico en contrapicado acompañando al jugador mientras sube los 4 peldaños iluminados hacia el arco superior.
- **Cinemática de Caída al Abismo (`3.20s`)**: Al confirmar *"Sí, sé lo que hago"* en la ventana 2D sobre el borde del abismo, cámara lateral dramática + salto al vacío con curva parabólica (`Y: 100 → 87`), apertura de FOV (`70° → 82°`), sonido `spd.falling` + ráfagas de viento, impacto seco en el piso inferior (`spd.hit_crush` + `camera.addShake` posicional/rotacional + daño rojo en 1ª persona + estados de Sangrado/Invalidez, o aterrizaje suave si llevas Elixir de Caída de Pluma).

### 3.8 Audio Fiel al Original sin Interferencias de Minecraft Vanilla
- **31 pistas musicales de SPD** ya vienen en `.ogg` Vorbis → copia directa con `stream: true`, reproducidas vía `player.playSound(..., { loopCount: -1 })` guardando siempre referencia fuerte a `SoundInstance` en un `Map` (evitando el auto-corte por GC de `1.26.60`) y fundidos cruzados con `SoundInstance.fade()`.
- **67 efectos de sonido (`.mp3` upstream)** → transcodificados automáticamente a `.ogg` Vorbis (`mono` para SFX 3D del mundo; `estéreo` para UI y música) instalando `ffmpeg` (o respaldo `.wav` PCM inmediato con `PyAV 19.0.2`).
- **Silencio total de ruidos vanilla**: `RP/sounds.json` + `sound_definitions.json` + `minecraft:swing_sounds` silencian pisadas de piedra vanilla, golpes al aire, daño vanilla y música de Minecraft para que solo suene el paisaje sonoro auténtico de SPD.

---

## 4. Arquitectura de Software y Pipeline de Verificación

Separación estricta para máxima calidad, mantenibilidad y pruebas automatizadas sin depender de ejecución manual:

```text
ModTest/
├── packages/
│   ├── spd-core/             # Motor determinista puro en TypeScript (CERO imports de @minecraft/*)
│   │   ├── rng/              # PRNG con semilla reproducible (idéntico concepto a seeds de SPD)
│   │   ├── level/            # 40 Terrains, RegularLevel, LoopBuilder, FigureEightBuilder, salas, trampas
│   │   ├── mechanics/        # ShadowCaster FOV 8 octantes, PathFinder A*, Ballistica, Chasm
│   │   ├── actors/           # Cola de turnos Actor (float time), Héroe, Mobs, IA 6 estados, Buffs
│   │   ├── combat/           # Precisión/Evasión, Ataque Sorpresa, DR armadura, daño Slime/Goo
│   │   ├── items/            # Armas, armaduras, pociones/pergaminos/anillos con ID aleatoria, bolsas
│   │   └── events/           # Bus de eventos tipados (Moved, Attacked, FloatingText, OpenWindow, Descend...)
│   └── bedrock-adapter/      # Puente fino hacia @minecraft/server 2.11.0 (compilado con esbuild)
│       ├── world/            # ArenaManager (Lobby + Ping-Pong A/B), BlockMapper, suelo spd:vis 0/1/2
│       ├── entities/         # EntitySyncManager (mobs 2.5D, ítems, puertas con bisagra), FloatingPopups
│       ├── camera/           # CinematicDirector (escaleras abajo/arriba, abismo, raycast anti-muro)
│       ├── input/            # InputController (paso discreto, doble click enemigo, click izquierdo UI)
│       ├── ui/               # WorldSpaceUIController (rayo-plano + TextPrimitive), CustomHUDProtocol
│       ├── audio/            # AudioDirector (SoundInstance Map + crossfade + SFX UI)
│       └── atmosphere/       # FogAndVisionController (fogSettings + server-graphics + FOV masking)
├── tools/
│   ├── asset-pipeline/       # Python 3.12 (Pillow) + TS: extrusión 2.5D 3 capas, tilesets, audio, UI, manifests
│   ├── validate-pack.ts      # Validador ajv contra reference/bedrock-samples/metadata/json_schemas/
│   └── package-addon.ts      # Empaquetado automático a dist/SPD_BP.mcpack, SPD_RP.mcpack y .mcaddon
└── dist/                     # Salida generada (en .gitignore)
```

### Pruebas y Validación (4 Capas)
1. **Pruebas unitarias y fuzzing de `spd-core` (`vitest` / `bun test`)**: 500+ semillas aleatorias verificando conectividad entrada↔salida, simetría de FOV, cola de turnos con velocidades distintas, fórmulas exactas de combate y serialización.
2. **Pruebas E2E headless con Mock de `@minecraft/server 2.11.0`**: Simula el flujo completo de extremo a extremo (Click izquierdo en Lobby → Selección de Héroe → Generación Piso 1 → Pasos discretos → Detección FOV → Doble click combate → Daño flotante → Ventana 2D de abismo → Cinemática de caída/escaleras → Swap a Arena B).
3. **Validador estricto de esquemas Bedrock `1.26.60`**: Valida cada JSON generado (bloques, entidades, `collision_box` array, `minecraft:tags`, `ambient_occlusion` float, geometrías `≤30×30×30`, referencias cruzadas de texturas/sonidos/animaciones).
4. **Checklist de calibración en cliente real `1.26.60.5` (Hito 1)**: 4 comprobaciones puntuales que no se pueden ver en Linux sin cliente gráfico: (a) tamaño/alineación visual exacta de `TextPrimitive` sobre paneles 2D, (b) valor exacto en ejecución de `maxShapes`, (c) comportamiento de teclas `1–6` (`playerHotbarSelectedSlotChange`) con `Hotbar` oculto, y (d) sensación física de la interpolación de 4 ticks en 1ª persona.

---

## 5. Hoja de Ruta Realista por Fases

*Shattered Pixel Dungeon `v4.0.3`* completo abarca **1,302 archivos Java, 26 pisos + 2 pisos de misión, 6 clases, 66+ enemigos, 5 jefes multi-fase, ~240 ítems y 51 ventanas**. Para entregar una experiencia impecable desde el primer entregable en lugar de algo incompleto a medias, proponemos **5 Fases incrementales**, donde la **Fase 1 ya es un Vertical Slice completo, pulido y 100 % jugable de principio a fin**:

### Fase 1 — Vertical Slice Completo: Motor + UX Firma + Alcantarillas (Pisos 1–5 + Jefe Goo)
- **Hito 1.1 — Infraestructura, Pipeline de Assets 2.5D y Esquemas `1.26.60`**: Configuración TS/esbuild/Vitest, `.gitignore`, validador de esquemas, pipeline automatizado de extrusión 2.5D (3 capas + `arrays.geometries`), conversión de audio `.ogg`, silenciado de sonidos vanilla y bloques/escaleras 3D de Alcantarillas.
- **Hito 1.2 — Motor Determinista `spd-core` (Región 1 Completa)**: Generador procedimental `SewerLevel` (Pisos 1–4, `LoopBuilder`/`FigureEightBuilder`, salas estándar/especiales/secretas, abismos, puertas, agua, hierba alta, trampas) + `SewerBossLevel` (Piso 5 + sala secreta del Rey Rata), `ShadowCaster` FOV, cola de turnos `Actor`, combate exacto, hambre, odre de rocío (`Waterskin`), identificación aleatoria de pociones/pergaminos/anillos, inventario y equipamiento T1–T2 + consumibles base.
- **Hito 1.3 — Mundo 3D, Iluminación FOV y Primera Persona por Turnos**: Arenas Ping-Pong A/B, movimiento 1ª persona paso a paso (`InputInfo`), niebla de distancia/volumétrica + suelo 3 estados (`spd:vis 0/1/2`) + ocultación de enemigos fuera de FOV, puertas 3D con bisagra y audio ambiental/pasos.
- **Hito 1.4 — Lobby por Click Izquierdo, Ventanas 2D en el Mundo y HUD SPD**: Cámara de Título y Selección de Héroe 100 % por click izquierdo, motor de ventanas 2D fijas en el mundo (rayo-plano + `TextPrimitive` + `spd.ui.open`: Abismo, Inspección, Mochila `WndBag`, Usar Ítem, Héroe, Fantasma Triste, Menú de Pausa), HUD `hud_screen.json` sin corazones ni hotbar y con la **skin del usuario** en `StatusPane`, doble click sobre enemigos y números de daño flotantes en 1ª persona.
- **Hito 1.5 — Bestiario de Alcantarillas, Jefe Goo y Cinemáticas 3D**: Los 14 enemigos/minijefes de Alcantarillas (Rata, Albina, Serpiente, Gnoll, Cangrejo 2x vel., Enjambre que se divide, Slime con compresión de daño, Fantasma Triste y sus 3 minijefes) + **Jefe Goo** (curación en agua + ataque cargado telegrafiado + barra de jefe) + **cinemáticas fluidas en 3ª persona** de escaleras abajo, escaleras arriba y caída al abismo con skin del jugador.
- **Hito 1.6 — Suite E2E Completa, Hardening Adversarial y Empaquetado `.mcaddon`**: Validación de Tiers 1–4 + endurecimiento adversarial Tier 5 + generación lista para instalar de `ShatteredPixelDungeon_Bedrock.mcaddon`.

### Fases 2 a 5 — Expansión al Juego Completo (Pisos 6–26)
- **Fase 2 — Prisión (Pisos 6–10) + Jefe Tengu + Tiendas y Alquimia**: Tienda (`WndTradeItem`), misión del Fabricante de Varitas, enemigos/trampas de Prisión, Tengu (2 fases), Subclases, Alquimia (`AlchemyScene`) y clases Mago y Cazadora.
- **Fase 3 — Cuevas (Pisos 11–15) + Rama Minera + Jefe DM-300**: Tileset/enemigos de Cuevas, misión del Herrero (`MiningLevel`), DM-300 con 4 Pilones, equipo T3–T4, Anillos y Artefactos.
- **Fase 4 — Ciudad Enana (Pisos 16–20) + Bóveda del Imp + Jefe Rey Enano**: Ciudad Enana, `VaultLevel`, Rey Enano (3 fases), Habilidades de Armadura y clase Duelista.
- **Fase 5 — Salones Demoníacos (Pisos 21–25) + Yog-Dzewa + Piso 26 y Ascensión**: FOV decreciente + Antorchas obligatorias, Yog-Dzewa + 6 Puños, Amuleto de Yendor, desafío de Ascensión hasta la Superficie (`SurfaceScene`) y clase Clérigo (30 hechizos).

---

## 6. Decisiones Necesarias para Alinear Contigo Antes de Escribir Código

Por favor confírmame estas **5 decisiones** (o dime simplemente *"apruebo con tus recomendaciones"* si estás de acuerdo con todas):

1. **Alcance de la primera implementación**:
   - **Recomendado**: Construir primero la **Fase 1 completa** (todo el motor, Lobby por click izquierdo, HUD sin corazones/hotbar con tu skin, ventanas 2D fijas en el mundo con sonido, doble click en enemigos, daño flotante 1ª persona, visión reducida, cinemáticas 3D de escaleras/abismo y las **Alcantarillas completas Pisos 1–5 + Jefe Goo** con Guerrero, Pícaro y Mago) y al terminar avanzar a Prisión → Cuevas → Ciudad → Salones Demoníacos.
   - *Alternativa*: ¿Quieres las 6 clases desde Fase 1 o empezar con Guerrero + Pícaro + Mago (o solo Guerrero)?
2. **Assets de *Shattered Pixel Dungeon* y Licencia (GPLv3)**:
   - SPD `v4.0.3` es código abierto **GPLv3** (permite reutilizar sprites y sonidos si el mod mantiene licencia GPLv3, los créditos de `AboutScene` y las atribuciones CC-BY de Freesound).
   - **Opción A (Recomendada — fidelidad 100 % al original)**: Script automatizado que toma los sprites, tilesets y audios reales de `00-Evan/shattered-pixel-dungeon` (`v4.0.3`), los extruye a 2.5D y convierte el audio a `.ogg`, manteniendo cumplimiento GPLv3 y créditos completos.
   - **Opción B (Clean-room)**: Crear pixel art y sonidos nuevos propios inspirados en SPD sin incluir archivos del repositorio original.
3. **Escala espacial**:
   - **Recomendada**: **`2×2×4` bloques por casilla** (permite escaleras 3D reales en 1 casilla, golpe diagonal nativo `< 3.0m`, ventanas 2D sin chocar con muros y pisos grandes dentro del límite de chunks). ¿Confirmas `2×2×4`?
4. **Esquema de controles en 1ª persona**:
   - **WASD / joystick** = 1 paso por turno (fluido en ~180–200 ms) · **Click izquierdo** = pulsar botones 2D del mundo y **doble click** para fijar/atacar enemigos · **Click derecho** = inspeccionar enemigo/casilla o abrir Mochila/Acciones · **Shift** = Esperar 1 turno (mantener = descansar) · **Espacio** = Examinar / doble toque = Buscar secretos · **Teclas 1–6** = Quickslots (con respaldo en panel 2D del mundo para PC/móvil/mando). ¿Te parece cómodo o quieres cambiar algún botón?
5. **Idioma del contenido dentro del mod**:
   - **Recomendado**: **Español** para toda la interfaz, ventanas 2D (ej. *"¿Seguro que quieres saltar al abismo?"*), nombres y registro de combate (aprovechando los textos oficiales `*_es.properties` de SPD), o bilingüe ES/EN.

---

### Reportes Técnicos de Respaldo (Fase 0 Survey)
- Especificación Bedrock `1.26.60.5`: `/home/antigravity/royerplus/ModTest/.agents/teamwork/teamwork_preview_spec_miner_survey_1/handoff.md`
- Especificación *Shattered Pixel Dungeon* `v4.0.3`: `/home/antigravity/royerplus/ModTest/.agents/teamwork/teamwork_preview_spec_miner_survey_2/handoff.md`
- Arquitectura Espacial, 2.5D, Cinemáticas y Pipeline: `/home/antigravity/royerplus/ModTest/.agents/teamwork/teamwork_preview_explorer_survey_3/handoff.md`
