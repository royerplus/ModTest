# Idea guardada — Luz del botón LIGHT (piel "alumbrada" + luz que sale de la ventana)

Guardado el 2026-11-27. En el juego se regresó todo a como estaba antes; esta carpeta tiene la versión completa
por si quieres retomarla después.

## Qué es

Cambia cómo se ve la luz de las puertas y ventanas de la oficina al apretar **LIGHT**. Son dos partes:

### 1. Piel "alumbrada" del animatrónico
- Cuando LIGHT alumbra a un animatrónico en la puerta o la ventana, cambia a una textura con la luz pintada.
  - La luz viene de frente y un poco de arriba: la cara y el pecho claros, los costados a media luz y la espalda y las
    piernas perdiéndose en lo oscuro, con un tono frío de foco.
  - Se ve alumbrado aunque la luz del pasillo sea baja, porque esa pasada se dibuja sin la luz del mundo (`ignore_lighting`).
- Sigue el mismo parpadeo de siempre:
  - luz completa → piel alumbrada;
  - bajadas de voltaje → piel alumbrada a media luz;
  - cortes → la silueta oscura de siempre.
- La textura normal del animatrónico reutiliza los mismos pixeles en muchas caras: frente, espalda y costados
  comparten muestras de color. Por eso la luz no se puede pintar encima de ella. El generador arma una **copia del
  modelo** (`geometry.fnaf1_<personaje>_iluminada`) con los mismos huesos (las animaciones funcionan igual), pero con un
  pedazo de textura propio para cada cara (256×512), y pinta la luz cara por cara.
- Se activa con el nivel de luz del pasillo que ya recibe el animatrónico (`fnaf1:luz_pasillo`):
  - `v.fnaf1_lp >= 5` → pasada `controller.render.fnaf1_animatronic.iluminada`;
  - si no → la pasada normal.

### 2. Luz del pasillo que sale de la ventana o la puerta
- La luz sale de toda la ventana (3 puntos) y de toda la puerta (2 puntos).
  - Están arriba del marco por fuera, en Y=4, arriba de la oscuridad del pasillo; así no chocan con el velo.
  - Va bajando poco a poco hasta la pared del fondo: 13 junto a la ventana → 12 → 11 → 10 → 9 en la pared.
  - Antes era un foco de 15 a un bloque afuera, que dejaba todo el tramo igual de alumbrado (11–14).
- Tenía un interruptor de estilos en `main.js`, `const LUZ_PASILLO_ESTILO = "ventana";`:
  - `"ventana"`: la de arriba;
  - `"original"`: como estaba;
  - `"corta"`: un solo punto 3 niveles abajo. La pared casi no recibe luz y el animatrónico se veía "pegado" sobre negro.

### Lo que se probó antes y NO gustó (no repetir)
- Un foquito visible arriba de la puerta con un cono de luz apuntando al animatrónico ("no debería una luz apuntar a ningún lado").
- Un volumen de luz suave encima de toda la zona (capas aditivas).

## Archivos de esta carpeta
- `tools/fnaf1_textura_iluminada.py` — genera la piel y el modelo "alumbrados" de los 4.
  - Parámetros: ambiente 0.28, difusa 0.85, envolver 0.30, caída vertical 0.50–1.06 y tinte frío.
  - Uso: `python tools/fnaf1_textura_iluminada.py`.
- `tools/fnaf1_animatronics_con_piel_alumbrada.py` — el generador de animatrónicos tal como estaba con la piel alumbrada conectada.
- `parches/fnaf1_animatronics.py.diff` — solo las líneas que se le agregaron al generador. Úsalo este, porque el generador lo edita otra IA.
- `parches/main.js_aplicarLuzPasillo_con_estilos.js` y `parches/main.js_aplicarLuzPasillo_original.js` — la función de la luz del pasillo con estilos y la original.
- `parches/mapa_coords.js_puertas_con_estilos.js` y `parches/mapa_coords.js_puertas_original.js` — las posiciones de la luz (`luzPasillo` + `luzEstilos`) con estilos y las originales.
- `RP/` — lo ya generado: `textures/fnaf1/entity/<cid>_iluminada.png`, `models/entity/fnaf1_<cid>_iluminada.geo.json`, las 4 entidades cliente y el render controller con la pasada alumbrada.
- `vistas_previas/` — comparaciones de antes y después.
  - `preview_animatronico_alumbrado.png`: hoy contra alumbrado.
  - `preview_luz_pasillo_estilos.png`: original, corta y ventana.

## Cómo retomarla
1. Copia `tools/fnaf1_textura_iluminada.py` a `tools/`.
2. Aplica `parches/fnaf1_animatronics.py.diff` a `tools/fnaf1_animatronics.py`. Son 3 cambios:
   - `"iluminada"` en geometry y textures de la entidad cliente, y las 2 pasadas condicionadas;
   - la pasada `.iluminada` en `controllers()`;
   - la llamada a `fnaf1_textura_iluminada.hornear(cid, geo, rp=RP)` en `main()`.
3. Genera la piel: `python tools/fnaf1_textura_iluminada.py`. Luego reescribe solo las entidades cliente y los render
   controllers con las funciones del generador (`client_entity(...)` y `controllers(True)`), o corre el generador completo
   si nadie más lo cambió.
4. Para la luz del pasillo:
   - pon `luzPasillo` + `luzEstilos` de `parches/mapa_coords.js_puertas_con_estilos.js` en `mapa_coords.js`;
   - cambia `aplicarLuzPasillo` en `main.js` por la de `parches/main.js_aplicarLuzPasillo_con_estilos.js`.
5. `python tools/fnaf1_build_sync.py` (debe dar `Errors: 0`) y reinicia Minecraft.
