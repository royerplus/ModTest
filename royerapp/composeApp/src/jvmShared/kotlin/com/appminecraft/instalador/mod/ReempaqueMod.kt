package com.appminecraft.instalador.mod

import java.io.ByteArrayInputStream
import java.io.ByteArrayOutputStream
import java.io.File
import java.io.FileInputStream
import java.io.FileOutputStream
import java.io.FilterInputStream
import java.io.FilterOutputStream
import java.io.InputStream
import java.io.OutputStream
import java.util.Locale
import java.util.UUID
import java.util.zip.ZipEntry
import java.util.zip.ZipInputStream
import java.util.zip.ZipOutputStream
import kotlin.math.abs
import kotlin.math.max

enum class ModoReempaque {
    ACTUALIZAR,
    COPIA,
}

data class Cabecera(
    val uuid: String,
    val version: List<Int>,
    val nombre: String,
)

private val EXT_ZIP: Set<String> = setOf("mcpack", "mcaddon", "mcworld", "mctemplate", "zip")
private const val MAX_ENTRADA: Long = 536_870_912L

private class NoCerrar(entrada: InputStream) : FilterInputStream(entrada) {
    override fun close() {}
}

private class NoCerrarSalida(salida: OutputStream) : FilterOutputStream(salida) {
    override fun write(b: ByteArray, off: Int, len: Int) {
        out.write(b, off, len)
    }

    override fun close() {}
}

internal object Json {
    fun escribir(v: Any?, sangria: String = ""): String = when (v) {
        null -> "null"
        is String -> texto(v)
        is Boolean -> v.toString()
        is Long, is Int -> v.toString()
        is Double -> {
            if (v % 1.0 == 0.0 && abs(v) < 1e15) v.toLong().toString() else v.toString()
        }
        is Number -> v.toString()
        is Map<*, *> -> {
            if (v.isEmpty()) {
                "{}"
            } else {
                val s2 = "$sangria  "
                v.entries.joinToString(
                    separator = ",\n",
                    prefix = "{\n",
                    postfix = "\n$sangria}",
                ) { (k, x) ->
                    "$s2${texto(k.toString())}: ${escribir(x, s2)}"
                }
            }
        }
        is List<*> -> {
            if (v.isEmpty()) {
                "[]"
            } else if (v.all { it is Number }) {
                v.joinToString(", ", "[", "]") { escribir(it) }
            } else {
                val s2 = "$sangria  "
                v.joinToString(
                    separator = ",\n",
                    prefix = "[\n",
                    postfix = "\n$sangria]",
                ) { "$s2${escribir(it, s2)}" }
            }
        }
        else -> texto(v.toString())
    }

    private fun texto(s: String): String {
        val sb = StringBuilder("\"")
        for (c in s) {
            when (c) {
                '\t' -> sb.append("\\t")
                '\n' -> sb.append("\\n")
                '\r' -> sb.append("\\r")
                '"' -> sb.append("\\\"")
                '\\' -> sb.append("\\\\")
                else -> if (c < ' ') {
                    sb.append(String.format("\\u%04x", c.code))
                } else {
                    sb.append(c)
                }
            }
        }
        return sb.append('"').toString()
    }
}

private fun esManifest(nombre: String): Boolean =
    nombre.substringAfterLast('/').equals("manifest.json", ignoreCase = true)

private fun esZipAnidado(nombre: String): Boolean =
    nombre.substringAfterLast('.', "").lowercase(Locale.ROOT) in EXT_ZIP

internal fun leerVersion(v: Any?): List<Int>? = when (v) {
    is List<*> -> v.mapNotNull { elem ->
        when (elem) {
            is Number -> elem.toInt()
            is String -> elem.toIntOrNull()
            else -> null
        }
    }.takeIf { it.isNotEmpty() }
    is String -> v.split('.', '-').take(3).mapNotNull { it.toIntOrNull() }.takeIf { it.isNotEmpty() }
    else -> null
}

private fun escribirVersion(original: Any?, nueva: List<Int>): Any =
    if (original is String) nueva.joinToString(".") else nueva.map { it.toLong() }

internal fun compararVersiones(a: List<Int>, b: List<Int>): Int {
    val n = max(a.size, b.size)
    for (i in 0 until n) {
        val d = a.getOrElse(i) { 0 }.compareTo(b.getOrElse(i) { 0 })
        if (d != 0) return d
    }
    return 0
}

fun leerCabeceras(archivo: File): List<Cabecera> =
    FileInputStream(archivo).use { cabecerasDe(it, 0) }

private fun cabecerasDe(entrada: InputStream, nivel: Int): List<Cabecera> {
    val res = ArrayList<Cabecera>()
    val zip = ZipInputStream(entrada)
    while (true) {
        val e = zip.nextEntry ?: return res
        if (e.isDirectory) continue
        if (esManifest(e.name)) {
            val json = runCatching {
                JsonTolerante.leer(zip.readBytes().toString(Charsets.UTF_8))
            }.getOrNull() as? Map<*, *>
            val h = json?.get("header") as? Map<*, *> ?: continue
            val uuid = (h["uuid"] as? String)?.lowercase(Locale.ROOT) ?: continue
            val ver = leerVersion(h["version"]) ?: listOf(1, 0, 0)
            val nombre = h["name"] as? String ?: ""
            res.add(Cabecera(uuid = uuid, version = ver, nombre = nombre))
        } else if (esZipAnidado(e.name) && nivel < 3) {
            res.addAll(cabecerasDe(NoCerrar(zip), nivel + 1))
        }
    }
}

fun reempaquetar(
    entrada: File,
    salida: File,
    modo: ModoReempaque,
    versionesMinimas: Map<String, List<Int>> = emptyMap(),
): List<Cabecera> {
    val cabeceras = leerCabeceras(entrada)
    require(cabeceras.isNotEmpty()) { "Este archivo no trae packs con manifest.json" }

    val nuevoUuid = HashMap<String, String>()
    val nuevaVersion = HashMap<String, List<Int>>()
    for (c in cabeceras) {
        val base = listOf(
            c.version.getOrElse(0) { 1 },
            c.version.getOrElse(1) { 0 },
            c.version.getOrElse(2) { 0 },
        )
        val minima = versionesMinimas[c.uuid]
        val mayor = if (minima != null && compararVersiones(minima, base) > 0) minima else base
        nuevaVersion[c.uuid] = when (modo) {
            ModoReempaque.ACTUALIZAR -> listOf(
                mayor[0],
                mayor.getOrElse(1) { 0 },
                mayor.getOrElse(2) { 0 } + 1,
            )
            ModoReempaque.COPIA -> base
        }
        nuevoUuid[c.uuid] = if (modo == ModoReempaque.COPIA) UUID.randomUUID().toString() else c.uuid
    }

    salida.parentFile?.mkdirs()
    FileOutputStream(salida).use { out ->
        FileInputStream(entrada).use { inp ->
            reescribir(inp, out, modo, nuevoUuid, nuevaVersion, 0)
        }
    }
    return leerCabeceras(salida)
}

private fun reescribir(
    entrada: InputStream,
    salida: OutputStream,
    modo: ModoReempaque,
    nuevoUuid: Map<String, String>,
    nuevaVersion: Map<String, List<Int>>,
    nivel: Int,
) {
    val zin = ZipInputStream(entrada)
    val zout = ZipOutputStream(NoCerrarSalida(salida))
    val vistos = HashSet<String>()
    while (true) {
        val e = zin.nextEntry ?: break
        if (!vistos.add(e.name)) continue
        zout.putNextEntry(ZipEntry(e.name))
        if (!e.isDirectory) {
            when {
                esManifest(e.name) -> {
                    val bytes = leerLimitado(zin)
                    zout.write(arreglarManifest(bytes, modo, nuevoUuid, nuevaVersion))
                }
                esZipAnidado(e.name) && nivel < 3 -> {
                    val interno = ByteArrayOutputStream()
                    reescribir(
                        ByteArrayInputStream(leerLimitado(zin)),
                        interno,
                        modo,
                        nuevoUuid,
                        nuevaVersion,
                        nivel + 1,
                    )
                    zout.write(interno.toByteArray())
                }
                else -> zin.copyTo(zout)
            }
        }
        zout.closeEntry()
    }
    zout.finish()
}

private fun leerLimitado(zin: InputStream): ByteArray {
    val out = ByteArrayOutputStream()
    val buf = ByteArray(65_536)
    var total = 0L
    while (true) {
        val n = zin.read(buf)
        if (n < 0) return out.toByteArray()
        total += n
        require(total <= MAX_ENTRADA) { "Un archivo dentro del mod es demasiado grande" }
        out.write(buf, 0, n)
    }
}

private fun arreglarManifest(
    bytes: ByteArray,
    modo: ModoReempaque,
    nuevoUuid: Map<String, String>,
    nuevaVersion: Map<String, List<Int>>,
): ByteArray {
    val json = runCatching {
        JsonTolerante.leer(bytes.toString(Charsets.UTF_8))
    }.getOrNull() as? Map<*, *> ?: return bytes

    val m = LinkedHashMap<Any?, Any?>(json)
    val hOrig = m["header"] as? Map<*, *> ?: return bytes
    val header = LinkedHashMap<Any?, Any?>(hOrig)
    val uuid = (header["uuid"] as? String)?.lowercase(Locale.ROOT) ?: return bytes

    nuevoUuid[uuid]?.let { header["uuid"] = it }
    nuevaVersion[uuid]?.let { header["version"] = escribirVersion(header["version"], it) }
    m["header"] = header

    if (modo == ModoReempaque.COPIA) {
        val mods = m["modules"] as? List<*>
        if (mods != null) {
            m["modules"] = mods.map { x ->
                val modMap = x as? Map<*, *> ?: return@map x
                LinkedHashMap<Any?, Any?>(modMap).apply {
                    if (containsKey("uuid")) {
                        this["uuid"] = UUID.randomUUID().toString()
                    }
                }
            }
        }
    }

    val deps = m["dependencies"] as? List<*>
    if (deps != null) {
        m["dependencies"] = deps.map { x ->
            val depMap = x as? Map<*, *> ?: return@map x
            val copia = LinkedHashMap<Any?, Any?>(depMap)
            val du = (copia["uuid"] as? String)?.lowercase(Locale.ROOT)
            if (du != null && du in nuevoUuid) {
                copia["uuid"] = nuevoUuid.getValue(du)
                val ver = nuevaVersion[du]
                if (ver != null && copia.containsKey("version")) {
                    copia["version"] = escribirVersion(copia["version"], ver)
                }
            }
            copia
        }
    }

    return Json.escribir(m).toByteArray(Charsets.UTF_8)
}
