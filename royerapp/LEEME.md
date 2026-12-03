# Instalador de mods Bedrock

App para Android y Windows (Kotlin + Compose Multiplatform) que instala mods de
Minecraft Bedrock (.mcpack, .mcaddon, .mcworld, .mctemplate, .zip) en 4 pasos:

1. **Elige**: video tutorial y cuadro para elegir el archivo. La app lo lee (nombre, portada, versión, tipo).
2. **Revisa**: busca Minecraft, compara versiones, busca si ya lo tienes y revisa el espacio.
3. **Instala**:
   - **PC**: copia los packs directo a `com.mojang` (development_behavior_packs, development_resource_packs, minecraftWorlds). Si reemplazas algo, antes guarda un respaldo en `%APPDATA%\AppMinecraft\respaldos`.
   - **Android**: Android no deja que otras apps escriban en la carpeta de Minecraft, así que la app le manda el archivo al juego y Minecraft lo importa solo.
4. **Juega**: te explica cómo activarlo y abre Minecraft.

## Probarlo

- **Android**: instala `InstaladorMods-debug.apk` (pide permitir instalar apps de origen desconocido).
- **Windows**: pon `InstaladorMods-windows.jar` y `InstaladorMods.bat` en la misma carpeta y abre el `.bat`.
  Necesita Java 17 o más nuevo. El de Android Studio sirve y el `.bat` lo busca solo.
- **Instalador .msi de Windows**: en una PC con Windows y JDK 17+ corre `gradlew.bat :composeApp:packageMsi`.
  El resultado queda en `composeApp\build\compose\binaries\main\msi\`.

## Compilar

- PC: `./gradlew :composeApp:run`
- APK: `./gradlew :composeApp:assembleDebug` (necesita el SDK de Android en `local.properties`)
- Pruebas: `./gradlew :composeApp:desktopTest :composeApp:testDebugUnitTest`
- Capturas de todas las pantallas: `./gradlew :composeApp:captura -Pmod=ruta/al/mod.mcaddon`
- Cuadros del video tutorial: `./gradlew :composeApp:capturaVideo`

## Dónde está cada cosa

- `composeApp/src/commonMain/.../ui/`: pantallas (PantallaInicio, PantallasInstalacion, TutorialDedo, Componentes, Fondo).
- `composeApp/src/commonMain/.../mod/Instalacion.kt`: el contrato entre las pantallas y cada plataforma.
- `composeApp/src/jvmShared/.../mod/`: lector de mods y versiones (compartido Android + PC).
- `composeApp/src/desktopMain/.../mod/windows/`: instalador de Windows (port del núcleo en Python `bedrock_installer`).
- `composeApp/src/androidMain/.../mod/`: selector e instalador de Android.

Fuente Outfit: SIL Open Font License 1.1 (`composeResources/files/OFL_Outfit.txt`).
