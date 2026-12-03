---
name: fnaf1-visor-animaciones
description: >-
  Genera, actualiza, abre y captura vistas previas del Visor 3D WebGL interactivo de
  animaciones de los animatrónicos de mod-fnaf1 (Freddy, Bonnie, Chica y Foxy).
  Activar esta skill SIEMPRE que se cree, modifique o depure cualquier animación,
  pose, expresión facial, efecto de ojos, modelo o sonido de animatrónicos en
  mod-fnaf1, o cuando el usuario pida ver/probar animaciones en el visor 3D o con
  capturas/GIFs antes de entrar a Minecraft.
---

# FNAF 1 — Visor 3D de Animaciones y Depuración Visual

Este flujo permite que el usuario inspeccione en tiempo real (60 FPS, 360°, cámara lenta, audio real y modo Escenario) cualquier animación nueva o modificada de `mod-fnaf1` **sin tener que abrir Minecraft**.

## Cuándo ejecutar este flujo

1. **Después de crear o editar cualquier animación** en `mods/fnaf1/tools/fnaf1_motion.py`, `mods/fnaf1/tools/fnaf1_animatronics.py`, `mods/fnaf1/tools/fnaf1_portraits.py`, `mods/fnaf1/tools/fnaf1_body.py`, `mods/fnaf1/tools/fnaf1_atlas.py` o `mods/fnaf1/tools/fnaf1_pasos_metal.py`.
2. **Cuando el usuario quiera ver o revisar animaciones** en el visor 3D o pida fotos/GIFs de una pose o transición.

## Procedimiento paso a paso

### 1. Asegurar que los assets del add-on estén recién generados
Si modificaste algún generador de animatrónicos, regenera primero:
```powershell
python mods/fnaf1/tools/fnaf1_animatronics.py
```
> Nota: Si también tocaste scripts/propiedades para jugar en Minecraft, corre después `python mods/fnaf1/tools/fnaf1_build_sync.py`.

### 2. Integrar animaciones nuevas en el visor (automático + metadatos opcionales)
`mods/fnaf1/tools/fnaf1_visor_animaciones.py` lee directamente los archivos reales de `mods/fnaf1/mod-fnaf1/RP/`:
- `models/entity/fnaf1_{freddy,bonnie,chica,foxy}.geo.json`
- `animations/fnaf1_animatronic.animation.json`
- `textures/fnaf1/entity/{freddy,bonnie,chica,foxy}.png`
- `sounds/fnaf1/animatronicos/*.ogg`

**Auto-detección:** Cualquier clip nuevo (`animation.fnaf1.<personaje>.<estado>`) se agrega automáticamente a la barra lateral del visor al regenerarlo.

**Mejoras opcionales en `mods/fnaf1/tools/fnaf1_visor_animaciones.py` cuando añadas una animación importante:**
- Añade su título y descripción en `STATE_META` (para que aparezca con nombre bonito y ordenado).
- Si usa un sonido `.ogg` nuevo, agrégalo a `SOUNDS` y dispáralo con `playSfx(...)` al seleccionar el clip o en el momento exacto del timeline.
- Si usa algún efecto Molang especial (como `overlay_color` de ojos rojos → blancos o desvanecimiento en sombra), replícalo en el shader/helper de `visor_animaciones.html` para que la vista previa coincida 1:1 con Bedrock.

### 3. Regenerar y validar el visor 3D
```powershell
python mods/fnaf1/tools/fnaf1_visor_animaciones.py
```
Esto escribe `mods/fnaf1/comparaciones_fnaf1/visor_animaciones.html` (100% autocontenido y offline).

Valida la sintaxis del JS embebido:
```powershell
python -c "import re, subprocess, tempfile; h=open('mods/fnaf1/comparaciones_fnaf1/visor_animaciones.html',encoding='utf-8').read(); js=re.search(r'<script>(.*)</script>',h,re.S).group(1); p=tempfile.NamedTemporaryFile(suffix='.js',delete=False,mode='w',encoding='utf-8'); p.write(js); p.close(); subprocess.run(['node','--check',p.name],check=True); print('JS syntax OK!')"
```

### 4. Servirlo en local y abrirlo para el usuario
> **Importante:** Un enlace `file:///.../visor_animaciones.html` en el chat abre el código fuente HTML en el editor en vez de renderizar la app. Siempre sirve por HTTP local en `127.0.0.1:8765` para dar un enlace `http://` real y poder abrirlo en el navegador integrado.

1. Si el servidor daemon del puerto `8765` no está activo aún, lánzalo en segundo plano (`IsDaemon: true`, `WaitMsBeforeAsync: 1500`):
   ```powershell
   python -m http.server 8765 --bind 127.0.0.1 --directory mods/fnaf1/comparaciones_fnaf1
   ```
2. Delega al subagente `browser` (`Model: "flash"`) abrir `http://127.0.0.1:8765/visor_animaciones.html` (o recargar la pestaña existente con `send_message` si ya hay un subagente `browser` abierto en ese visor) y verificar visualmente la animación recién tocada sin errores de consola.
3. Comparte al usuario el enlace clickable `http://127.0.0.1:8765/visor_animaciones.html` (además de la ruta local `mods/fnaf1/comparaciones_fnaf1/visor_animaciones.html` por si lo abre offline con doble clic).

### 5. (Opcional / Recomendado) Capturas rápidas PNG y GIF para el chat
Si quieres mostrarle fotos o un GIF animado directamente en un artefacto Markdown antes de que abra el visor, usa el script auxiliar [capturar_animacion.py](./scripts/capturar_animacion.py):

```powershell
# Genera hoja cuadro a cuadro (strip PNG) y GIF animado directo en la carpeta de artefactos
python .agents/skills/fnaf1-visor-animaciones/scripts/capturar_animacion.py --estado despertar --chars freddy,bonnie,chica --salida "<ArtifactDir>" --modo noche --gif
```

Parámetros útiles:
- `--estado <nombre>`: cualquier estado del archivo de animaciones (`apagado`, `despertar`, `stage`, `walk`, `run`, `cam`, `window`, `golpe`, `jumpscare` o cualquier estado nuevo).
- `--chars freddy,bonnie,chica`: lista separada por comas (default: `freddy,bonnie,chica`).
- `--modo noche|dia`: `noche` (fondo oscuro + pupilas emisivas) o `dia` (luz clara de debug para detectar clipping).
- `--vista cara|frente|perfil|tres_cuartos`: encuadre de cámara.
- `--frames 6`: número de cuadros en la tira PNG.
- `--gif`: además genera un `.gif` animado de la secuencia.

Luego inspecciona los PNG/GIF generados con `read_file` para verificar cero clipping y compártelos al usuario en un artefacto Markdown (`UserFacing: true`) con carrusel.
