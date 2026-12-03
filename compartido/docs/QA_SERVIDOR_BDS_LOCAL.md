# Guía rápida — Servidor Local de Pruebas BDS (`FNAF1 QA Local`)

## ¿Para qué sirve?
Es un **Bedrock Dedicated Server (BDS)** oficial de Mojang instalado de forma portable y aislada dentro de `tools/bds_qa/` para probar cambios de `mod-fnaf1` **en tiempo real dentro del motor real de Minecraft** sin tocar tu mundo original `Mi mundo`:

- **Recarga de scripts (BP) en <1 segundo (`reload`)** sin salir del mundo ni desconectarte.
- **Pruebas de audio reales (`audio-qa`):** graba el audio FMOD real del juego vía WASAPI Loopback (`48 kHz`) sincronizado con logs `[FNAF1_QA]` para detectar cortes, silencios o volúmenes bajos.
- **Capturas reales de RenderDragon (`capturar_fnaf1.bat`):** saca capturas automáticas de Minecraft en ventana (`F11`) aunque tengas el chat encima (`PrintWindow`).
- **Auditoría de IA y mapa en vivo (`debug_ia`):** revisa los 39 nodos, chunks cargados, colisiones y los 4 animatrónicos sin errores de scripting.
- **0% consumo cuando no se usa:** solo corre mientras lo prendes; al apagarlo con `stop` vuelve a `0% CPU / 0 MB RAM`.

---

## Archivos que lo componen
- `tools/bds_qa/` — Instalación portable del BDS (`bedrock_server.exe` `1.26.65.1`, `server.properties`, `permissions.json`, copia aislada del mundo en `worlds/fnaf1_qa/` y copia de packs en `behavior_packs/` y `resource_packs/`).
- `tools/fnaf1_bds_qa.py` — Controlador principal (arranca/apaga el BDS, expone API local en `http://127.0.0.1:19145`, sincroniza packs, envía comandos, recarga y corre `audio-qa`).
- `tools/fnaf1_debug_qa.py` — Grabador WASAPI Loopback (`48 kHz`) y analizador de decibelios/silencios.
- `tools/fnaf1_screen_watcher.py` + `capturar_fnaf1.bat` — Capturador voluntario en segundo plano (escucha marcadores `[FNAF1_QA] SNAP` en `tools/bds_qa/qa_console.log` y guarda PNGs en `tools/qa_snaps/`).

---

## Cómo usarlo paso a paso (PowerShell en la raíz del proyecto)

### 1. Arrancar el servidor local
```powershell
python -u tools/fnaf1_bds_qa.py start
```
Luego entra desde tu Minecraft normal:
- **Amigos → Juegos LAN → `FNAF1 QA Local`**, o
- **Servidores → Agregar servidor → `127.0.0.1`, puerto `19132`**.

### 2. Aplicar cambios mientras pruebas
- **Si solo cambiaste scripts del BP (`mod-fnaf1/BP/scripts/*.js`):**
  ```powershell
  python tools/fnaf1_bds_qa.py sync
  python tools/fnaf1_bds_qa.py reload
  ```
  Recarga en ~0.3 s sin sacarte del servidor.
- **Si cambiaste archivos del RP (`fogs/`, `sounds/`, `particles/`, texturas, modelos):**
  ```powershell
  python tools/fnaf1_bds_qa.py sync --all
  python tools/fnaf1_bds_qa.py stop
  python -u tools/fnaf1_bds_qa.py start
  ```
  *(El BDS empaqueta el RP al iniciar; si solo necesitas reconectar al cliente para refrescar el RP ya cargado por el server, puedes usar `python tools/fnaf1_bds_qa.py rejoin`, que ejecuta `/transfer <jugador> 127.0.0.1 19132`.)*
- **Recuerda siempre sincronizar también tu Minecraft normal** cuando un cambio quede aprobado:
  ```powershell
  python tools/fnaf1_build_sync.py
  ```

### 3. Correr pruebas automáticas
- **Prueba headless (sin abrir Minecraft, solo verifica arranque + `SoundInstance=OK` + 0 errores):**
  ```powershell
  python tools/fnaf1_bds_qa.py smoke-test
  ```
- **Prueba de audio real en vivo (con tu cliente conectado):**
  ```powershell
  python tools/fnaf1_bds_qa.py audio-qa
  ```
- **Enviar cualquier comando al servidor:**
  ```powershell
  python tools/fnaf1_bds_qa.py cmd "execute as @a run scriptevent fnaf1:debug_ia"
  ```
- **Capturas automáticas en segundo plano:**
  1. Pon Minecraft en modo ventana (`F11`) y conéctate a `FNAF1 QA Local`.
  2. Haz doble clic en `capturar_fnaf1.bat` (puedes dejar el chat al frente mientras captura).
  3. Lanza `execute as @a run scriptevent fnaf1:debug_bonnie_snaps` (las fotos salen en `tools/qa_snaps/`).

### 4. Apagar el servidor al terminar (importante)
```powershell
python tools/fnaf1_bds_qa.py stop
```
Guarda el mundo de pruebas y cierra `bedrock_server.exe` limpiamente (`0% CPU / 0 MB RAM`).

---

## Comandos QA disponibles dentro del mod (`fnaf1:debug_*`)
Son 100% opcionales (`0` impacto en partida normal):
- `fnaf1:debug_ping` — Verifica latencia y comunicación script ↔ consola.
- `fnaf1:debug_status` — Imprime estado de `SoundInstance`, modo luz, ventilador, cámara y loops activos.
- `fnaf1:debug_audio` — Secuencia automática de 28 s (oficina ↔ CAM 1A ↔ CAM 7 ↔ oficina) para `audio-qa`.
- `fnaf1:debug_estatica` — Prueba estática de cámara + siseo final `random.fizz` en CAM 1A/1B.
- `fnaf1:debug_ia` — Auditoría en vivo de los 39 nodos, chunks, obstrucciones y los 4 animatrónicos.
- `fnaf1:debug_bonnie_snaps` — Toma 5 escenas sincronizadas de CAM 1B, CAM 2A y ventana izquierda.
- `fnaf1:debug_cam <0..10>` / `fnaf1:debug_escena <dia|noche|oficina>` / `fnaf1:debug_stop`.

---

## Notas técnicas clave
- **`transport=nethernet` obligatorio:** a partir de Bedrock `1.26.x`, RakNet ya no se soporta en BDS (`server.properties` debe mantener `transport=nethernet`).
- **Versión exacta:** si actualizas tu cliente de Minecraft a una versión más nueva en el futuro, descarga el `bedrock-server` de esa misma versión dentro de `tools/bds_qa/` (conservando `server.properties`, `permissions.json` y `worlds/fnaf1_qa/`).
- **Aislamiento de mundo:** `worlds/fnaf1_qa/` es una copia independiente; nada de lo que hagas en el servidor QA modifica tu mundo `Mi mundo`.
- **Ventana de Minecraft:** abre siempre Minecraft desde tu escritorio normal (no desde `minecraft://` en terminales aisladas).
