package com.appminecraft.instalador.mod

import android.content.ActivityNotFoundException
import android.content.ClipData
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.net.Uri
import androidx.compose.runtime.Composable
import androidx.compose.runtime.remember
import androidx.compose.ui.platform.LocalContext
import androidx.core.content.FileProvider
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import java.io.BufferedOutputStream
import java.io.File
import java.io.FileOutputStream
import java.util.Locale
import java.util.zip.ZipEntry
import java.util.zip.ZipFile
import java.util.zip.ZipOutputStream

private val PAQUETES_MINECRAFT: List<String> = listOf("com.mojang.minecraftpe")
private val EXT_MINECRAFT: Set<String> = setOf("mcpack", "mcaddon", "mcworld", "mctemplate")
private val TIPOS_MIME: List<String?> = listOf("application/octet-stream", "application/zip", null)

@Composable
actual fun rememberInstalador(): Instalador {
    val contexto = LocalContext.current.applicationContext
    return remember(contexto) { InstaladorAndroid(contexto) }
}

internal class Historial(contexto: Context) {
    private val archivo = File(contexto.filesDir, "mandados_a_minecraft.json")

    private fun leer(): MutableMap<String, List<Int>> = runCatching {
        @Suppress("UNCHECKED_CAST")
        val m = JsonTolerante.leer(archivo.readText()) as Map<String, Any?>
        m.entries.mapNotNull { (k, v) ->
            leerVersion(v)?.let { k to it }
        }.toMap().toMutableMap()
    }.getOrDefault(LinkedHashMap())

    fun version(uuid: String): List<Int>? = leer()[uuid.lowercase(Locale.ROOT)]

    fun recordar(cabeceras: List<Cabecera>) {
        val mapa = leer()
        for (c in cabeceras) {
            val previa = mapa[c.uuid]
            if (previa == null || compararVersiones(c.version, previa) > 0) {
                mapa[c.uuid] = c.version
            }
        }
        val paraJson = mapa.mapValues { (_, v) -> v.map { it.toLong() } }
        archivo.writeText(Json.escribir(paraJson))
    }
}

class InstaladorAndroid(private val contexto: Context) : Instalador {
    private val pm: PackageManager
        get() = contexto.packageManager

    private data class Juego(
        val paquete: String,
        val versionName: String?,
    )

    private enum class Forma {
        DIRECTO,
        SELECTOR,
    }

    private class Plan(
        val extension: String,
        val quitarCarpeta: String? = null,
        val unicoInterno: String? = null,
    )

    private fun buscarMinecraft(): Juego? {
        for (paquete in PAQUETES_MINECRAFT) {
            try {
                val info = pm.getPackageInfo(paquete, 0)
                if (info.applicationInfo?.enabled == false) continue
                return Juego(paquete, info.versionName)
            } catch (_: PackageManager.NameNotFoundException) {
            }
        }
        return null
    }

    override suspend fun revisar(mod: ModRecibido): Revision = withContext(Dispatchers.IO) {
        val juego = buscarMinecraft()
        if (juego == null) {
            return@withContext Revision(
                minecraftEncontrado = false,
                descripcionMinecraft = null,
                versionJuego = null,
                versionRequerida = mod.versionJuegoMinima,
                compatible = null,
                avisos = listOf(
                    Aviso(
                        Nivel.ERROR,
                        "No encontré Minecraft en este teléfono. Instálalo desde Google Play y vuelve a intentarlo.",
                    ),
                ),
                duplicados = emptyList(),
                metodo = Metodo.ABRIR_CON_MINECRAFT,
            )
        }

        val avisos = ArrayList<Aviso>()
        val version = VersionBedrock.leer(juego.versionName)
        val requerida = VersionBedrock.leer(mod.versionJuegoMinima)
        val compatible = if (version != null && requerida != null) version >= requerida else null

        when {
            version == null -> avisos.add(
                Aviso(
                    Nivel.INFO,
                    "No pude saber qué versión de Minecraft tienes. Si el mod no funciona, actualiza el juego.",
                ),
            )
            compatible == false -> avisos.add(
                Aviso(
                    Nivel.ERROR,
                    "Tu Minecraft es ${version.paraMostrar()} y este mod necesita ${requerida!!.paraMostrar()} o más nuevo. Actualiza Minecraft.",
                ),
            )
            compatible == true -> avisos.add(
                Aviso(
                    Nivel.INFO,
                    "Tu Minecraft (${version.paraMostrar()}) es compatible con este mod.",
                ),
            )
            else -> avisos.add(
                Aviso(
                    Nivel.INFO,
                    "Tienes Minecraft ${version.paraMostrar()}.",
                ),
            )
        }

        val duplicados = duplicadosPosibles(mod)
        Revision(
            minecraftEncontrado = true,
            descripcionMinecraft = "Minecraft para Android",
            versionJuego = version?.paraMostrar(),
            versionRequerida = mod.versionJuegoMinima,
            compatible = compatible,
            avisos = avisos,
            duplicados = duplicados,
            metodo = Metodo.ABRIR_CON_MINECRAFT,
        )
    }

    private fun duplicadosPosibles(mod: ModRecibido): List<Duplicado> {
        val tipos = mod.tipos.toSet()
        if (tipos.none { it == "behavior" || it == "resource" || it == "skin" }) {
            return emptyList()
        }
        val archivo = File(mod.rutaLocal)
        val cabeceras = runCatching { leerCabeceras(archivo) }.getOrDefault(emptyList())
        if (cabeceras.isEmpty()) return emptyList()

        val hist = Historial(contexto)
        val previa = cabeceras.firstNotNullOfOrNull { c ->
            hist.version(c.uuid)?.let { c to it }
        }
        val etiquetas = mapOf(
            AccionDuplicado.REEMPLAZAR to "Actualizarlo",
            AccionDuplicado.MANTENER_AMBOS to "Dejar los dos",
            AccionDuplicado.NUEVO to "No lo tengo",
            AccionDuplicado.OMITIR to "No instalar",
        )
        return if (previa != null) {
            listOf(
                Duplicado(
                    nombreInstalado = mod.titulo,
                    versionInstalada = previa.second.joinToString("."),
                    versionNueva = mod.version,
                    texto = "Ya lo mandaste a Minecraft antes. Si lo mandas igual, Minecraft dice que está duplicado. «Actualizarlo» le sube la versión para que el juego lo tome como nuevo; «Dejar los dos» lo instala como otro mod aparte.",
                    opciones = listOf(
                        AccionDuplicado.REEMPLAZAR,
                        AccionDuplicado.MANTENER_AMBOS,
                        AccionDuplicado.OMITIR,
                    ),
                    porDefecto = AccionDuplicado.REEMPLAZAR,
                    etiquetas = etiquetas,
                ),
            )
        } else {
            listOf(
                Duplicado(
                    nombreInstalado = mod.titulo,
                    versionInstalada = null,
                    versionNueva = mod.version,
                    texto = "Si ya lo tienes, Minecraft lo rechaza como duplicado. «Actualizarlo» le sube la versión para que el juego lo acepte; «Dejar los dos» lo instala aparte.",
                    opciones = listOf(
                        AccionDuplicado.NUEVO,
                        AccionDuplicado.REEMPLAZAR,
                        AccionDuplicado.MANTENER_AMBOS,
                    ),
                    porDefecto = AccionDuplicado.NUEVO,
                    pregunta = "¿Ya tienes «${mod.titulo}» en Minecraft?",
                    etiquetas = etiquetas,
                ),
            )
        }
    }

    private fun segunDecision(archivo: File, decision: AccionDuplicado?): File {
        val modo = when (decision) {
            AccionDuplicado.REEMPLAZAR -> ModoReempaque.ACTUALIZAR
            AccionDuplicado.MANTENER_AMBOS -> ModoReempaque.COPIA
            else -> return archivo
        }
        val hist = Historial(contexto)
        val minimas = runCatching { leerCabeceras(archivo) }
            .getOrDefault(emptyList())
            .mapNotNull { c -> hist.version(c.uuid)?.let { c.uuid to it } }
            .toMap()
        val sufijo = if (modo == ModoReempaque.ACTUALIZAR) "actualizado" else "copia"
        val destino = File(archivo.parentFile, "${archivo.nameWithoutExtension}_$sufijo.${archivo.extension}")
        destino.delete()
        reempaquetar(archivo, destino, modo, minimas)
        return destino
    }

    override suspend fun instalar(
        mod: ModRecibido,
        revision: Revision,
        decisiones: List<AccionDuplicado>,
        progreso: (fraccion: Float, texto: String) -> Unit,
    ): ResultadoInstalacion {
        progreso(0.1f, "Preparando el archivo…")
        val juego = withContext(Dispatchers.IO) { buscarMinecraft() }
            ?: return ResultadoInstalacion.Error(
                "No encontré Minecraft en este teléfono. Instálalo desde Google Play.",
            )

        val listo = try {
            withContext(Dispatchers.IO) { prepararArchivo(mod) }
        } catch (_: Exception) {
            null
        } ?: return ResultadoInstalacion.Error(
            "Ya no encuentro el archivo del mod. Elígelo otra vez.",
        )

        val decision = decisiones.firstOrNull()
        if (decision == AccionDuplicado.OMITIR) {
            return ResultadoInstalacion.Error("No se mandó nada a Minecraft, como elegiste.")
        }

        val textoPaso = when (decision) {
            AccionDuplicado.REEMPLAZAR -> "Subiéndole la versión para que Minecraft lo acepte…"
            AccionDuplicado.MANTENER_AMBOS -> "Preparando una copia aparte…"
            else -> "Revisando el archivo…"
        }
        progreso(0.3f, textoPaso)

        val final = try {
            withContext(Dispatchers.IO) { segunDecision(listo, decision) }
        } catch (e: Exception) {
            return ResultadoInstalacion.Error("No pude preparar el mod: ${e.message ?: "error desconocido"}")
        }

        progreso(0.5f, "Abriendo Minecraft…")
        val uri = try {
            FileProvider.getUriForFile(contexto, "${contexto.packageName}.archivos", final)
        } catch (_: Exception) {
            return ResultadoInstalacion.Error("No pude preparar el archivo para Minecraft. Prueba otra vez.")
        }

        val forma = withContext(Dispatchers.Main) {
            abrirConMinecraft(uri, juego.paquete)
        } ?: return ResultadoInstalacion.Error(
            "No pude abrir el mod con Minecraft. Abre el juego una vez y vuelve a intentarlo.",
        )

        progreso(1.0f, "Listo")
        withContext(Dispatchers.IO) {
            runCatching { Historial(contexto).recordar(leerCabeceras(final)) }
        }

        val detalles = ArrayList<String>()
        if (forma == Forma.SELECTOR) {
            detalles.add("En la lista que apareció, elige Minecraft.")
        }
        detalles.add("Espera a que Minecraft diga «Importación correcta».")
        if (decision == AccionDuplicado.MANTENER_AMBOS) {
            detalles.add("Este quedó como un mod aparte: en tu mundo activa el nuevo y quita el viejo si quieres.")
        }
        val tipos = mod.tipos.toSet()
        if ("world" in tipos || "world_template" in tipos) {
            detalles.add(
                if ("world" in tipos) {
                    "El mundo aparece en Jugar › Mundos."
                } else {
                    "La plantilla aparece al crear un mundo nuevo."
                },
            )
        }
        if ("behavior" in tipos || "resource" in tipos) {
            detalles.add("Abre tu mundo › Editar y activa «${mod.titulo}» en Packs de comportamiento y de recursos.")
        }
        if ("skin" in tipos) {
            detalles.add("La skin aparece en el Vestidor.")
        }
        if (mod.avisos.any { "APIs Beta" in it }) {
            detalles.add("En Experimentos del mundo activa «APIs Beta».")
        }

        return ResultadoInstalacion.Ok(
            titulo = "Minecraft está importando tu mod",
            detalles = detalles,
            necesitaAccion = true,
        )
    }

    override fun abrirMinecraft(): Boolean {
        val juego = buscarMinecraft() ?: return false
        val intent = pm.getLaunchIntentForPackage(juego.paquete) ?: return false
        return try {
            contexto.startActivity(intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))
            true
        } catch (_: Exception) {
            false
        }
    }

    private fun intentVer(uri: Uri, mime: String?): Intent = Intent(Intent.ACTION_VIEW).apply {
        if (mime == null) {
            data = uri
        } else {
            setDataAndType(uri, mime)
        }
        clipData = ClipData.newRawUri("", uri)
        addFlags(Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_GRANT_READ_URI_PERMISSION)
    }

    private fun abrirConMinecraft(uri: Uri, paquete: String): Forma? {
        runCatching {
            contexto.grantUriPermission(paquete, uri, Intent.FLAG_GRANT_READ_URI_PERMISSION)
        }
        val candidatos = ArrayList<Intent>()
        for (mime in TIPOS_MIME) {
            val i = intentVer(uri, mime).setPackage(paquete)
            if (puedeAbrir(i)) candidatos.add(i)
        }
        pm.getLaunchIntentForPackage(paquete)?.component?.let { principal ->
            candidatos.add(intentVer(uri, "application/octet-stream").setComponent(principal))
        }
        for (intent in candidatos) {
            try {
                contexto.startActivity(intent)
                return Forma.DIRECTO
            } catch (_: ActivityNotFoundException) {
            } catch (_: SecurityException) {
            }
        }
        return try {
            val selector = Intent.createChooser(
                intentVer(uri, "application/octet-stream"),
                "Abrir con Minecraft",
            ).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_GRANT_READ_URI_PERMISSION)
            contexto.startActivity(selector)
            Forma.SELECTOR
        } catch (_: Exception) {
            null
        }
    }

    private fun puedeAbrir(intent: Intent): Boolean = runCatching {
        pm.queryIntentActivities(intent, 0).isNotEmpty()
    }.getOrDefault(false)

    private fun prepararArchivo(mod: ModRecibido): File? {
        val original = File(mod.rutaLocal)
        if (mod.rutaLocal.isEmpty() || !original.isFile) return null
        original.setLastModified(System.currentTimeMillis())
        val ext = original.extension.lowercase(Locale.ROOT)
        if (ext in EXT_MINECRAFT) return original

        val carpeta = original.parentFile ?: carpetaMods(contexto)
        val raiz = original.nameWithoutExtension.ifEmpty { "mod" }
        val plan = analizarZip(original, mod)
        val destino = File(carpeta, "$raiz.${plan.extension}")
        destino.delete()
        when {
            plan.unicoInterno != null -> extraerEntrada(original, plan.unicoInterno, destino)
            plan.quitarCarpeta != null -> rearmarSinCarpeta(original, plan.quitarCarpeta, destino)
            else -> original.copyTo(destino, overwrite = true)
        }
        return destino
    }

    private fun nombreLimpio(n: String): String = n.replace('\\', '/').trimStart('/')

    private fun analizarZip(archivo: File, mod: ModRecibido): Plan {
        val tipos = mod.tipos.toSet()
        val porTipos = when (tipos) {
            setOf("world") -> "mcworld"
            setOf("world_template") -> "mctemplate"
            else -> "mcaddon"
        }

        fun planPara(nombresNivel: Set<String>): String? = when {
            "level.dat" in nombresNivel && "manifest.json" in nombresNivel -> "mctemplate"
            "level.dat" in nombresNivel -> "mcworld"
            "manifest.json" in nombresNivel -> "mcpack"
            else -> null
        }

        return try {
            val nombres = ZipFile(archivo).use { z ->
                z.entries().asSequence()
                    .filter { !it.isDirectory }
                    .map { nombreLimpio(it.name) }
                    .filter { it.isNotEmpty() && !it.startsWith("__MACOSX/") && !it.endsWith(".DS_Store") }
                    .toList()
            }
            val raiz = nombres.filter { '/' !in it }.map { it.lowercase(Locale.ROOT) }.toSet()
            planPara(raiz)?.let { return Plan(it) }

            if (nombres.size == 1) {
                val ext = nombres[0].substringAfterLast('.', "").lowercase(Locale.ROOT)
                if (ext in EXT_MINECRAFT) {
                    return Plan(extension = ext, unicoInterno = nombres[0])
                }
            }

            val primeras = nombres.map { it.substringBefore('/', "") }.toSet()
            if (primeras.size == 1 && primeras.first().isNotEmpty()) {
                val prefijo = "${primeras.first()}/"
                val dentro = nombres
                    .map { it.removePrefix(prefijo) }
                    .filter { '/' !in it }
                    .map { it.lowercase(Locale.ROOT) }
                    .toSet()
                planPara(dentro)?.let { return Plan(extension = it, quitarCarpeta = prefijo) }
            }
            Plan(porTipos)
        } catch (_: Exception) {
            Plan(porTipos)
        }
    }

    private fun extraerEntrada(zip: File, nombre: String, destino: File) {
        ZipFile(zip).use { z ->
            val entrada = z.entries().asSequence().first { !it.isDirectory && nombreLimpio(it.name) == nombre }
            z.getInputStream(entrada).use { e ->
                FileOutputStream(destino).use { s ->
                    e.copyTo(s, bufferSize = 65_536)
                }
            }
        }
    }

    private fun rearmarSinCarpeta(zip: File, prefijo: String, destino: File) {
        ZipFile(zip).use { z ->
            ZipOutputStream(BufferedOutputStream(FileOutputStream(destino), 8_192)).use { salida ->
                val it = z.entries()
                while (it.hasMoreElements()) {
                    val e = it.nextElement()
                    if (e.isDirectory) continue
                    val n = nombreLimpio(e.name)
                    if (!n.startsWith(prefijo)) continue
                    val nuevo = n.removePrefix(prefijo)
                    if (nuevo.isEmpty()) continue
                    if (nuevo.split('/').any { it == ".." } || (nuevo.length > 1 && nuevo[1] == ':')) continue
                    salida.putNextEntry(ZipEntry(nuevo))
                    z.getInputStream(e).use { inp -> inp.copyTo(salida, bufferSize = 65_536) }
                    salida.closeEntry()
                }
            }
        }
    }
}
