package com.appminecraft.instalador.mod.windows

import com.appminecraft.instalador.mod.AccionDuplicado
import com.appminecraft.instalador.mod.Aviso
import com.appminecraft.instalador.mod.Duplicado
import com.appminecraft.instalador.mod.Instalador
import com.appminecraft.instalador.mod.Json
import com.appminecraft.instalador.mod.JsonTolerante
import com.appminecraft.instalador.mod.Metodo
import com.appminecraft.instalador.mod.ModRecibido
import com.appminecraft.instalador.mod.ModoReempaque
import com.appminecraft.instalador.mod.Nivel
import com.appminecraft.instalador.mod.ResultadoInstalacion
import com.appminecraft.instalador.mod.Revision
import com.appminecraft.instalador.mod.VersionJuego
import com.appminecraft.instalador.mod.formatearVersion
import com.appminecraft.instalador.mod.leerCabeceras
import com.appminecraft.instalador.mod.limpiarNombre
import com.appminecraft.instalador.mod.reempaquetar
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import java.awt.Desktop
import java.io.File
import java.io.FileInputStream
import java.io.FileOutputStream
import java.net.URI
import java.nio.file.Files
import java.nio.file.StandardCopyOption
import java.security.SecureRandom
import java.text.Normalizer
import java.time.LocalDateTime
import java.time.format.DateTimeFormatter
import java.util.Locale
import java.util.zip.ZipInputStream

private val TIPOS_SOLO_IMPORTAR: Set<String> = setOf("skin", "world_template")
private val EXT_ANIDADAS: Set<String> = setOf("mcpack", "mcaddon", "mcworld", "mctemplate", "zip")

private data class InstalacionBedrock(
    val etiqueta: String,
    val canal: String,
    val raizPacks: File,
    val raizMundos: File,
    val version: VersionJuego?,
) {
    fun describir(): String = "Minecraft Bedrock ($etiqueta)"

    fun destinoPara(tipo: String): File = when (tipo) {
        "behavior" -> File(raizPacks, "development_behavior_packs")
        "resource" -> File(raizPacks, "development_resource_packs")
        "skin" -> File(raizPacks, "development_skin_packs")
        "world" -> File(raizMundos, "minecraftWorlds")
        "world_template" -> File(raizPacks, "world_templates")
        else -> File(raizPacks, "development_behavior_packs")
    }
}

private data class PackEnDisco(
    val tipo: String,
    val carpeta: File,
    val nombre: String,
    val uuid: String?,
    val version: String?,
)

class InstaladorWindows : Instalador {
    private val rng = SecureRandom()

    override suspend fun revisar(mod: ModRecibido): Revision = withContext(Dispatchers.IO) {
        val inst = detectarInstalacion()
        val avisos = ArrayList<Aviso>()
        val duplicados = ArrayList<Duplicado>()

        val gv = inst?.version ?: detectarVersionJuego()
        val req = VersionJuego.parse(mod.versionJuegoMinima)
        val compatible = if (gv != null && req != null) gv >= req else null

        if (inst == null) {
            avisos.add(
                Aviso(
                    Nivel.AVISO,
                    "No encontré la carpeta de Minecraft Bedrock. Lo abriré con Minecraft para que el juego lo importe.",
                ),
            )
        }

        when {
            gv == null -> avisos.add(
                Aviso(
                    Nivel.INFO,
                    "No pude saber tu versión de Minecraft. Puedes verla abajo a la derecha en el menú principal del juego.",
                ),
            )
            compatible == false -> {
                val estimado = "estimado" in mod.razonVersion
                avisos.add(
                    Aviso(
                        if (estimado) Nivel.AVISO else Nivel.ERROR,
                        "Tu Minecraft es ${gv.mostrar()} y esto necesita ${req!!.mostrar()} o más nuevo" +
                            (if (mod.razonVersion.isNotBlank()) " (${mod.razonVersion})" else "") +
                            ". Actualiza el juego desde la Microsoft Store.",
                    ),
                )
            }
            compatible == true -> avisos.add(
                Aviso(
                    Nivel.INFO,
                    "Tu Minecraft (${gv.mostrar()}) es compatible con este mod.",
                ),
            )
            else -> avisos.add(
                Aviso(Nivel.INFO, "Tienes Minecraft ${gv.mostrar()}."),
            )
        }

        val tipos = mod.tipos.toSet()
        val metodo = if (inst != null && tipos.none { it in TIPOS_SOLO_IMPORTAR }) {
            Metodo.COPIAR
        } else {
            Metodo.ABRIR_CON_MINECRAFT
        }

        if (inst != null && tipos.any { it in TIPOS_SOLO_IMPORTAR }) {
            avisos.add(
                Aviso(
                    Nivel.INFO,
                    "Este tipo de contenido se instala abriéndolo con Minecraft.",
                ),
            )
        }

        if (inst != null && metodo == Metodo.COPIAR) {
            val archivo = File(mod.rutaLocal)
            if (archivo.isFile) {
                val cabeceras = runCatching { leerCabeceras(archivo) }.getOrDefault(emptyList())
                val instalados = listarInstalados(inst)
                for (c in cabeceras) {
                    val existente = instalados.firstOrNull { it.uuid != null && it.uuid == c.uuid }
                    if (existente != null) {
                        val verNueva = c.version.joinToString(".")
                        val misma = existente.version == verNueva
                        val texto = if (misma) {
                            "«${existente.nombre}» ${existente.version ?: "?"} ya está instalado (es el mismo pack)."
                        } else {
                            "Ya tienes «${existente.nombre}» versión ${existente.version ?: "?"}; este archivo trae la $verNueva."
                        }
                        duplicados.add(
                            Duplicado(
                                nombreInstalado = existente.nombre,
                                versionInstalada = existente.version,
                                versionNueva = verNueva,
                                texto = texto,
                                opciones = listOf(
                                    AccionDuplicado.REEMPLAZAR,
                                    AccionDuplicado.MANTENER_AMBOS,
                                    AccionDuplicado.OMITIR,
                                ),
                                porDefecto = if (misma) AccionDuplicado.OMITIR else AccionDuplicado.REEMPLAZAR,
                            ),
                        )
                    }
                }
                if (inst.raizPacks.usableSpace in 1 until (mod.tamanoBytes * 3 + 20_000_000L)) {
                    avisos.add(Aviso(Nivel.ERROR, "No hay espacio suficiente en el disco."))
                }
            }
        }

        if (estaMinecraftAbierto()) {
            avisos.add(
                Aviso(
                    Nivel.AVISO,
                    "Minecraft está abierto. Ciérralo y vuelve a abrirlo después de instalar para que aparezca el contenido.",
                ),
            )
        }

        Revision(
            minecraftEncontrado = inst != null || gv != null,
            descripcionMinecraft = inst?.describir() ?: if (gv != null) "Minecraft Bedrock" else null,
            versionJuego = gv?.mostrar(),
            versionRequerida = req?.mostrar() ?: mod.versionJuegoMinima,
            compatible = compatible,
            avisos = avisos,
            duplicados = duplicados,
            metodo = metodo,
        )
    }

    override suspend fun instalar(
        mod: ModRecibido,
        revision: Revision,
        decisiones: List<AccionDuplicado>,
        progreso: (fraccion: Float, texto: String) -> Unit,
    ): ResultadoInstalacion = withContext(Dispatchers.IO) {
        val origen = File(mod.rutaLocal)
        if (!origen.isFile) {
            return@withContext ResultadoInstalacion.Error("Ya no encuentro el archivo del mod. Elígelo otra vez.")
        }

        val inst = detectarInstalacion()
        if (revision.metodo == Metodo.ABRIR_CON_MINECRAFT || inst == null) {
            progreso(0.4f, "Preparando el archivo para Minecraft…")
            val listo = prepararParaImportar(origen, mod)
            progreso(0.8f, "Abriendo con Minecraft…")
            val abierto = abrirConSistema(listo)
            progreso(1.0f, "Listo")
            return@withContext if (abierto) {
                ResultadoInstalacion.Ok(
                    titulo = "Minecraft está importando tu mod",
                    detalles = listOf(
                        "Espera el mensaje «Importación correcta» arriba de la pantalla de Minecraft.",
                        "Después actívalo en la configuración de tu mundo.",
                    ),
                    necesitaAccion = true,
                )
            } else {
                ResultadoInstalacion.Error(
                    "No pude abrir Minecraft automáticamente. Haz doble clic en: ${listo.absolutePath}",
                )
            }
        }

        progreso(0.15f, "Descomprimiendo el mod…")
        val tmpDir = Files.createTempDirectory("appmc_").toFile()
        val staged = ArrayList<Pair<File, File>>()
        val instaladosOk = ArrayList<Map<String, Any?>>()
        val respaldos = ArrayList<Map<String, String>>()

        try {
            extraerSeguro(origen, tmpDir, 0)
            val packs = encontrarPacksEnCarpeta(tmpDir)
            if (packs.isEmpty()) {
                return@withContext ResultadoInstalacion.Error("No encontré packs ni mundos válidos dentro del archivo.")
            }

            val existentes = listarInstalados(inst)
            var idxDup = 0
            val total = packs.size.coerceAtLeast(1)

            for ((i, pack) in packs.withIndex()) {
                progreso(0.25f + 0.6f * (i.toFloat() / total), "Instalando ${pack.nombre}…")
                val viejo = pack.uuid?.let { u -> existentes.firstOrNull { it.uuid == u } }
                val accion = if (viejo != null) {
                    val elegida = decisiones.getOrNull(idxDup) ?: AccionDuplicado.REEMPLAZAR
                    idxDup++
                    elegida
                } else {
                    AccionDuplicado.NUEVO
                }

                if (accion == AccionDuplicado.OMITIR) continue

                if (accion == AccionDuplicado.REEMPLAZAR && viejo != null && viejo.carpeta.exists()) {
                    val copia = moverARespaldo(viejo.carpeta)
                    respaldos.add(mapOf("from" to viejo.carpeta.absolutePath, "to" to copia.absolutePath))
                }

                val padre = inst.destinoPara(pack.tipo)
                padre.mkdirs()
                val destino = if (pack.tipo == "world") {
                    carpetaMundoUnica(padre)
                } else {
                    carpetaUnica(padre, nombreCarpetaPack(pack))
                }
                val tmpDest = File(padre, ".appmc_tmp_${tokenHex(4)}")
                copiarCarpeta(pack.carpeta, tmpDest)

                if (accion == AccionDuplicado.MANTENER_AMBOS && viejo != null) {
                    // Generar UUID nuevo en el manifest copiado para que Minecraft no choque
                    val manifest = File(tmpDest, "manifest.json")
                    if (manifest.isFile) {
                        val copiaZip = File(tmpDir, "copia_$i.mcpack")
                        val salidaZip = File(tmpDir, "copia_${i}_out.mcpack")
                        comprimirCarpeta(tmpDest, copiaZip)
                        runCatching {
                            reempaquetar(copiaZip, salidaZip, ModoReempaque.COPIA)
                            tmpDest.deleteRecursively()
                            tmpDest.mkdirs()
                            extraerSeguro(salidaZip, tmpDest, 0)
                        }
                    }
                }

                staged.add(tmpDest to destino)
                instaladosOk.add(
                    mapOf(
                        "name" to pack.nombre,
                        "kind" to pack.tipo,
                        "version" to (pack.version ?: ""),
                        "uuid" to (pack.uuid ?: ""),
                        "path" to destino.absolutePath,
                    ),
                )
            }

            progreso(0.92f, "Guardando cambios…")
            for ((tmpDest, destino) in staged) {
                if (!tmpDest.renameTo(destino)) {
                    copiarCarpeta(tmpDest, destino)
                    tmpDest.deleteRecursively()
                }
            }

            registrarInstalacion(
                mapOf(
                    "date" to LocalDateTime.now().format(DateTimeFormatter.ISO_LOCAL_DATE_TIME),
                    "source" to origen.absolutePath,
                    "title" to mod.titulo,
                    "installation" to inst.describir(),
                    "installed" to instaladosOk,
                    "backups" to respaldos,
                ),
            )
            progreso(1.0f, "Listo")

            if (instaladosOk.isEmpty()) {
                return@withContext ResultadoInstalacion.Ok(
                    titulo = "No se instaló nada nuevo",
                    detalles = listOf("Todos los packs ya estaban instalados o los omitiste."),
                    necesitaAccion = false,
                )
            }

            val detalles = ArrayList<String>()
            val hayPacks = instaladosOk.any { it["kind"] != "world" }
            val hayMundos = instaladosOk.any { it["kind"] == "world" }
            if (hayPacks) {
                detalles.add("Abre Minecraft: al crear o editar un mundo, activa «${mod.titulo}» en Paquetes de comportamiento / recursos.")
            }
            if (hayMundos) {
                detalles.add("Abre Minecraft: el mundo ya aparece en tu lista de Jugar.")
            }
            if (respaldos.isNotEmpty()) {
                detalles.add("Guardé un respaldo de la versión anterior en AppData\\Roaming\\AppMinecraft\\respaldos.")
            }
            if (estaMinecraftAbierto()) {
                detalles.add("Como Minecraft ya estaba abierto, ciérralo y ábrelo otra vez.")
            }

            ResultadoInstalacion.Ok(
                titulo = "¡Mod instalado en tu PC!",
                detalles = detalles,
                necesitaAccion = false,
            )
        } catch (e: Exception) {
            for ((tmpDest, _) in staged) tmpDest.deleteRecursively()
            ResultadoInstalacion.Error("Falló la instalación y no se dejó nada a medias: ${e.message ?: "error"}")
        } finally {
            tmpDir.deleteRecursively()
        }
    }

    override fun abrirMinecraft(): Boolean = runCatching {
        if (Desktop.isDesktopSupported() && Desktop.getDesktop().isSupported(Desktop.Action.BROWSE)) {
            Desktop.getDesktop().browse(URI("minecraft://"))
            true
        } else {
            ProcessBuilder("cmd", "/c", "start", "", "minecraft://").start()
            true
        }
    }.getOrDefault(false)

    private fun detectarInstalacion(): InstalacionBedrock? {
        val appData = System.getenv("APPDATA")?.let(::File)
        val localAppData = System.getenv("LOCALAPPDATA")?.let(::File)
        val version = detectarVersionJuego()

        // 1) GDK (Minecraft Bedrock moderno en Windows)
        if (appData != null) {
            val usersDir = File(appData, "Minecraft Bedrock/Users")
            val sharedMojang = File(usersDir, "Shared/games/com.mojang")
            if (sharedMojang.isDirectory) {
                val userMojang = usersDir.listFiles()
                    ?.firstOrNull { it.isDirectory && !it.name.equals("Shared", ignoreCase = true) }
                    ?.let { File(it, "games/com.mojang") }
                    ?.takeIf { it.isDirectory }
                    ?: sharedMojang
                return InstalacionBedrock(
                    etiqueta = "GDK",
                    canal = "release",
                    raizPacks = sharedMojang,
                    raizMundos = userMojang,
                    version = version,
                )
            }
        }

        // 2) UWP clásico (Microsoft Store)
        if (localAppData != null) {
            val uwpRelease = File(
                localAppData,
                "Packages/Microsoft.MinecraftUWP_8wekyb3d8bbwe/LocalState/games/com.mojang",
            )
            if (uwpRelease.isDirectory) {
                return InstalacionBedrock(
                    etiqueta = "UWP",
                    canal = "release",
                    raizPacks = uwpRelease,
                    raizMundos = uwpRelease,
                    version = version,
                )
            }
            val uwpBeta = File(
                localAppData,
                "Packages/Microsoft.MinecraftWindowsBeta_8wekyb3d8bbwe/LocalState/games/com.mojang",
            )
            if (uwpBeta.isDirectory) {
                return InstalacionBedrock(
                    etiqueta = "Preview",
                    canal = "preview",
                    raizPacks = uwpBeta,
                    raizMundos = uwpBeta,
                    version = version,
                )
            }
        }
        return null
    }

    private fun detectarVersionJuego(): VersionJuego? = runCatching {
        val proc = ProcessBuilder(
            "powershell",
            "-NoProfile",
            "-Command",
            "(Get-AppxPackage -Name 'Microsoft.MinecraftUWP' | Select-Object -First 1 -ExpandProperty Version)",
        ).redirectErrorStream(true).start()
        val salida = proc.inputStream.bufferedReader().readText().trim()
        proc.waitFor()
        if (salida.isNotBlank()) VersionJuego.desdeAppx(salida) else null
    }.getOrNull()

    private fun estaMinecraftAbierto(): Boolean = runCatching {
        val proc = ProcessBuilder("tasklist", "/FI", "IMAGENAME eq Minecraft.Windows.exe", "/NH")
            .redirectErrorStream(true)
            .start()
        val texto = proc.inputStream.bufferedReader().readText()
        proc.waitFor()
        texto.contains("Minecraft.Windows.exe", ignoreCase = true)
    }.getOrDefault(false)

    private fun listarInstalados(inst: InstalacionBedrock): List<PackEnDisco> {
        val res = ArrayList<PackEnDisco>()
        val carpetas = listOf(
            "behavior" to File(inst.raizPacks, "development_behavior_packs"),
            "behavior" to File(inst.raizPacks, "behavior_packs"),
            "resource" to File(inst.raizPacks, "development_resource_packs"),
            "resource" to File(inst.raizPacks, "resource_packs"),
            "skin" to File(inst.raizPacks, "development_skin_packs"),
            "skin" to File(inst.raizPacks, "skin_packs"),
        )
        for ((tipo, dir) in carpetas) {
            dir.listFiles()?.filter { it.isDirectory }?.forEach { sub ->
                leerPackCarpeta(sub, tipo)?.let(res::add)
            }
        }
        return res
    }

    private fun leerPackCarpeta(dir: File, tipoPorDefecto: String): PackEnDisco? {
        val manifest = File(dir, "manifest.json")
        if (!manifest.isFile) return null
        val datos = runCatching {
            JsonTolerante.leer(manifest.readText(Charsets.UTF_8)) as? Map<*, *>
        }.getOrNull() ?: return null
        val header = datos["header"] as? Map<*, *> ?: return null
        val uuid = header["uuid"]?.toString()?.lowercase(Locale.ROOT)
        val nombre = limpiarNombre(header["name"]?.toString()?.takeIf { it.isNotBlank() } ?: dir.name)
        val ver = formatearVersion(header["version"])
        val modulos = (datos["modules"] as? List<*>)?.filterIsInstance<Map<*, *>>().orEmpty()
        val tipo = modulos.firstNotNullOfOrNull { m ->
            when ((m["type"] ?: "").toString().lowercase(Locale.ROOT)) {
                "data", "script", "client_data", "javascript" -> "behavior"
                "resources" -> "resource"
                "skin_pack" -> "skin"
                "world_template" -> "world_template"
                else -> null
            }
        } ?: tipoPorDefecto
        return PackEnDisco(tipo = tipo, carpeta = dir, nombre = nombre, uuid = uuid, version = ver)
    }

    private fun extraerSeguro(zipFile: File, destino: File, nivel: Int) {
        if (nivel > 3) return
        val canonDest = destino.canonicalPath
        ZipInputStream(FileInputStream(zipFile).buffered()).use { zin ->
            while (true) {
                val e = zin.nextEntry ?: break
                val limpio = e.name.replace('\\', '/').trimStart('/')
                if (limpio.isEmpty() || limpio.startsWith("__MACOSX/") || limpio.endsWith(".DS_Store")) continue
                val salida = File(destino, limpio)
                if (!salida.canonicalPath.startsWith(canonDest)) continue
                if (e.isDirectory) {
                    salida.mkdirs()
                } else {
                    salida.parentFile?.mkdirs()
                    FileOutputStream(salida).use { zin.copyTo(it, 65_536) }
                    val ext = salida.extension.lowercase(Locale.ROOT)
                    if (ext in EXT_ANIDADAS && nivel < 3) {
                        val subDir = File(salida.parentFile, salida.nameWithoutExtension)
                        subDir.mkdirs()
                        runCatching { extraerSeguro(salida, subDir, nivel + 1) }
                        salida.delete()
                    }
                }
            }
        }
    }

    private fun encontrarPacksEnCarpeta(raiz: File): List<PackEnDisco> {
        val res = ArrayList<PackEnDisco>()
        fun recorrer(dir: File, nivel: Int) {
            if (nivel > 6) return
            val tieneLevel = File(dir, "level.dat").isFile
            val tieneManifest = File(dir, "manifest.json").isFile
            if (tieneLevel) {
                val tipo = if (tieneManifest) "world_template" else "world"
                val nombre = File(dir, "levelname.txt")
                    .takeIf { it.isFile }
                    ?.runCatching { readText().trim() }
                    ?.getOrNull()
                    ?.takeIf { it.isNotEmpty() }
                    ?: dir.name
                res.add(PackEnDisco(tipo = tipo, carpeta = dir, nombre = nombre, uuid = null, version = null))
                return
            }
            if (tieneManifest) {
                leerPackCarpeta(dir, if (File(dir, "textures").isDirectory) "resource" else "behavior")
                    ?.let(res::add)
                return
            }
            dir.listFiles()?.filter { it.isDirectory }?.sortedBy { it.name }?.forEach {
                recorrer(it, nivel + 1)
            }
        }
        recorrer(raiz, 0)
        return res
    }

    private fun prepararParaImportar(origen: File, mod: ModRecibido): File {
        val ext = origen.extension.lowercase(Locale.ROOT)
        if (ext in setOf("mcpack", "mcaddon", "mcworld", "mctemplate")) return origen
        val nuevaExt = when (mod.tipos.toSet()) {
            setOf("world") -> "mcworld"
            setOf("world_template") -> "mctemplate"
            else -> "mcaddon"
        }
        val tmp = File(System.getProperty("java.io.tmpdir"), "${origen.nameWithoutExtension}.$nuevaExt")
        origen.copyTo(tmp, overwrite = true)
        return tmp
    }

    private fun abrirConSistema(archivo: File): Boolean = runCatching {
        if (Desktop.isDesktopSupported() && Desktop.getDesktop().isSupported(Desktop.Action.OPEN)) {
            Desktop.getDesktop().open(archivo)
            true
        } else {
            ProcessBuilder("cmd", "/c", "start", "", archivo.absolutePath).start()
            true
        }
    }.getOrDefault(false)

    private fun appDataDir(): File {
        val base = System.getenv("APPDATA")?.let(::File)
            ?: File(System.getProperty("user.home"), ".local/share")
        return File(base, "AppMinecraft").apply { mkdirs() }
    }

    private fun moverARespaldo(origen: File): File {
        val sello = LocalDateTime.now().format(DateTimeFormatter.ofPattern("yyyyMMdd-HHmmss"))
        val dest = File(appDataDir(), "respaldos/$sello/${origen.parentFile?.name ?: "pack"}/${origen.name}")
        dest.parentFile?.mkdirs()
        if (!origen.renameTo(dest)) {
            copiarCarpeta(origen, dest)
            origen.deleteRecursively()
        }
        return dest
    }

    private fun registrarInstalacion(entrada: Map<String, Any?>) {
        val archivo = File(appDataDir(), "instalaciones.json")
        val lista = runCatching {
            (JsonTolerante.leer(archivo.readText(Charsets.UTF_8)) as? List<*>)?.toMutableList()
        }.getOrNull() ?: ArrayList()
        lista.add(entrada)
        runCatching { archivo.writeText(Json.escribir(lista), Charsets.UTF_8) }
    }

    private fun nombreCarpetaPack(p: PackEnDisco): String {
        val norm = Normalizer.normalize(limpiarNombre(p.nombre), Normalizer.Form.NFKD)
            .replace(Regex("[^\\p{ASCII}]"), "")
            .replace(Regex("[^\\w\\-]+"), "_")
            .trim('_')
            .take(40)
            .ifEmpty { "pack" }
        val sufijo = when (p.tipo) {
            "behavior" -> "_BP"
            "resource" -> "_RP"
            "skin" -> "_SP"
            else -> ""
        }
        val ver = p.version?.let { "_v$it" }.orEmpty()
        return "$norm$sufijo$ver"
    }

    private fun carpetaUnica(padre: File, nombre: String): File {
        var f = File(padre, nombre)
        var n = 2
        while (f.exists()) {
            f = File(padre, "${nombre}_$n")
            n++
        }
        return f
    }

    private fun carpetaMundoUnica(padre: File): File {
        while (true) {
            val f = File(padre, tokenHex(6))
            if (!f.exists()) return f
        }
    }

    private fun tokenHex(bytes: Int): String {
        val b = ByteArray(bytes)
        rng.nextBytes(b)
        return b.joinToString("") { "%02x".format(it) }
    }

    private fun copiarCarpeta(origen: File, destino: File) {
        origen.walkTopDown().forEach { src ->
            val rel = src.relativeTo(origen).path
            val dst = if (rel.isEmpty()) destino else File(destino, rel)
            if (src.isDirectory) {
                dst.mkdirs()
            } else {
                dst.parentFile?.mkdirs()
                Files.copy(src.toPath(), dst.toPath(), StandardCopyOption.REPLACE_EXISTING)
            }
        }
    }

    private fun comprimirCarpeta(origen: File, salida: File) {
        java.util.zip.ZipOutputStream(FileOutputStream(salida).buffered()).use { zout ->
            origen.walkTopDown().filter { it.isFile }.forEach { f ->
                val rel = f.relativeTo(origen).path.replace('\\', '/')
                zout.putNextEntry(java.util.zip.ZipEntry(rel))
                FileInputStream(f).use { it.copyTo(zout, 65_536) }
                zout.closeEntry()
            }
        }
    }
}
