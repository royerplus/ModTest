package com.appminecraft.instalador.mod

import java.io.ByteArrayOutputStream
import java.io.EOFException
import java.io.FilterInputStream
import java.io.IOException
import java.io.InputStream
import java.io.PushbackInputStream
import java.nio.charset.Charset
import java.util.Locale
import java.util.zip.ZipException
import java.util.zip.ZipInputStream

val EXTENSIONES_MOD: List<String> = listOf("mcpack", "mcaddon", "mcworld", "mctemplate", "zip")

internal object LimitesLector {
    const val MAX_TOTAL_BYTES: Long = 2_147_483_648L
    const val MAX_ARCHIVOS: Int = 100_000
    const val MAX_PROFUNDIDAD: Int = 3
    const val MAX_ARCHIVO_UNICO: Long = 1_073_741_824L
    const val MAX_GUARDADO: Int = 8_388_608
    const val MAX_PROFUNDIDAD_CARPETAS: Int = 6
}

private object Mensajes {
    const val NO_ZIP = "Ese archivo no es un mod de Minecraft. Elige un .mcpack, .mcaddon, .mcworld, .mctemplate o .zip."
    const val DANADO = "El archivo está dañado o incompleto. Prueba a descargarlo otra vez."
    const val SIN_MANIFEST = "Ese archivo no es un mod de Minecraft (no tiene manifest.json)."
    const val MANIFEST_ROTO = "El mod tiene el manifest.json dañado y no se puede leer."
    const val CONTRASENA = "El archivo está protegido con contraseña."
    const val MUY_GRANDE = "El archivo es demasiado grande para ser un mod."
    const val MUCHOS_ARCHIVOS = "El archivo tiene demasiados ficheros dentro."
    const val MUY_ANIDADO = "El archivo tiene demasiados comprimidos uno dentro de otro."
    const val NO_SE_PUDO_LEER = "No pude leer el archivo. Prueba a elegirlo otra vez."
}

private class ErrorLectura(mensaje: String) : Exception(mensaje)

private class SinCerrar(entrada: InputStream) : FilterInputStream(entrada) {
    override fun close() {}
}

private val NOMBRES_GUARDADOS: Set<String> = setOf(
    "manifest.json",
    "pack_icon.png",
    "pack_icon.jpg",
    "world_icon.jpeg",
    "world_icon.jpg",
    "world_icon.png",
    "levelname.txt",
    "appminecraft.json",
    "addon_info.json",
)

private val LANGS_PREFERIDOS: List<String> = listOf("es_MX", "es_ES", "en_US")
private val EXT_ANIDADAS: Set<String> = setOf("mcpack", "mcaddon", "mcworld", "mctemplate", "zip")
private val EXT_PORTADA: Set<String> = setOf("png", "jpg", "jpeg", "webp")

private val TIPO_POR_MODULO: Map<String, String> = mapOf(
    "data" to "behavior",
    "script" to "behavior",
    "client_data" to "behavior",
    "javascript" to "behavior",
    "resources" to "resource",
    "skin_pack" to "skin",
    "world_template" to "world_template",
)

private val ORDEN_PRINCIPAL: Map<String, Int> = mapOf(
    "world" to 0,
    "world_template" to 1,
    "behavior" to 2,
    "resource" to 3,
    "skin" to 4,
)

private val RE_COLOR = Regex("§.")
private val RE_SUFIJO = Regex(
    "\\s*[\\[(]?\\b(BP|RP|B\\.P\\.|R\\.P\\.|Behaviou?r Pack|Resource Pack)\\b[\\])]?\\s*$",
    RegexOption.IGNORE_CASE,
)

internal object JsonTolerante {
    fun leer(texto: String): Any? {
        val p = Analizador(texto.removePrefix("\uFEFF"))
        val v = p.valor()
        p.espacios()
        require(p.i >= p.s.length) { "Sobra texto en la posición ${p.i}" }
        return v
    }

    private class Analizador(val s: String) {
        var i: Int = 0

        fun espacios() {
            while (i < s.length) {
                val c = s[i]
                when {
                    c.isWhitespace() -> i++
                    s.startsWith("//", i) -> {
                        val j = s.indexOf('\n', i)
                        i = if (j < 0) s.length else j
                    }
                    s.startsWith("/*", i) -> {
                        val j = s.indexOf("*/", i + 2)
                        i = if (j < 0) s.length else j + 2
                    }
                    else -> return
                }
            }
        }

        fun valor(): Any? {
            espacios()
            require(i < s.length) { "Fin inesperado" }
            return when (val c = s[i]) {
                '"' -> cadena()
                '[' -> lista()
                '{' -> objeto()
                't' -> literal("true", true)
                'f' -> literal("false", false)
                'n' -> literal("null", null)
                else -> {
                    if (c == '-' || c == '+' || c == '.' || c.isDigit()) {
                        numero()
                    } else {
                        throw IllegalArgumentException("Carácter inesperado '$c'")
                    }
                }
            }
        }

        private fun literal(palabra: String, v: Any?): Any? {
            require(s.startsWith(palabra, i)) { "Se esperaba $palabra" }
            i += palabra.length
            return v
        }

        private fun numero(): Any {
            val ini = i
            while (i < s.length && (s[i].isDigit() || s[i] in "+-.eE")) i++
            val t = s.substring(ini, i).removePrefix("+")
            return t.toLongOrNull() ?: t.toDoubleOrNull()
                ?: throw IllegalArgumentException("Número inválido '$t'")
        }

        private fun objeto(): Map<String, Any?> {
            val m = LinkedHashMap<String, Any?>()
            i++
            while (true) {
                espacios()
                require(i < s.length) { "Objeto sin cerrar" }
                if (s[i] == '}') {
                    i++
                    return m
                }
                require(s[i] == '"') { "Se esperaba una clave" }
                val k = cadena()
                espacios()
                require(i < s.length && s[i] == ':') { "Se esperaba ':'" }
                i++
                m[k] = valor()
                espacios()
                require(i < s.length) { "Objeto sin cerrar" }
                when (s[i]) {
                    ',' -> i++
                    '}' -> {
                        i++
                        return m
                    }
                    else -> throw IllegalArgumentException("Se esperaba ',' o '}'")
                }
            }
        }

        private fun lista(): List<Any?> {
            val l = ArrayList<Any?>()
            i++
            while (true) {
                espacios()
                require(i < s.length) { "Lista sin cerrar" }
                if (s[i] == ']') {
                    i++
                    return l
                }
                l.add(valor())
                espacios()
                require(i < s.length) { "Lista sin cerrar" }
                when (s[i]) {
                    ',' -> i++
                    ']' -> {
                        i++
                        return l
                    }
                    else -> throw IllegalArgumentException("Se esperaba ',' o ']'")
                }
            }
        }

        private fun cadena(): String {
            val sb = StringBuilder()
            i++
            while (true) {
                require(i < s.length) { "Texto sin cerrar" }
                when (val c = s[i++]) {
                    '"' -> return sb.toString()
                    '\\' -> {
                        require(i < s.length) { "Texto sin cerrar" }
                        when (val e = s[i++]) {
                            'b' -> sb.append('\b')
                            'f' -> sb.append('\u000C')
                            'n' -> sb.append('\n')
                            'r' -> sb.append('\r')
                            't' -> sb.append('\t')
                            'u' -> {
                                require(i + 4 <= s.length) { "Escape \\u incompleto" }
                                sb.append(s.substring(i, i + 4).toInt(16).toChar())
                                i += 4
                            }
                            else -> sb.append(e)
                        }
                    }
                    else -> sb.append(c)
                }
            }
        }
    }
}

private class Escaneo(val soloRuta: String? = null) {
    val archivos: LinkedHashSet<String> = LinkedHashSet()
    val carpetas: HashSet<String> = hashSetOf("")
    private val vistosMinus: HashSet<String> = HashSet()
    val datos: HashMap<String, ByteArray> = HashMap()
    var totalBytes: Long = 0L
    var totalArchivos: Int = 0
    var rutasPeligrosas: Boolean = false
    var duplicados: Int = 0
    var encontrado: Boolean = false

    fun registrarCarpeta(ruta: String) {
        var r = ruta
        while (r.isNotEmpty() && carpetas.add(r)) {
            r = padre(r)
        }
    }

    fun registrarArchivo(ruta: String): Boolean {
        if (!vistosMinus.add(ruta.lowercase(Locale.ROOT))) {
            duplicados++
            return false
        }
        archivos.add(ruta)
        registrarCarpeta(padre(ruta))
        return true
    }

    fun hayQueGuardar(ruta: String): Boolean {
        if (soloRuta != null) return ruta == soloRuta
        val nombre = base(ruta)
        if (nombre in NOMBRES_GUARDADOS) return true
        if (base(padre(ruta)) == "texts" && LANGS_PREFERIDOS.any { nombre == "$it.lang" }) {
            return true
        }
        return false
    }
}

private class Pack(
    var tipo: String,
    val dir: String,
    val nombre: String,
    val version: String? = null,
    val uuid: String? = null,
    val moduloUuids: List<String> = emptyList(),
    var icono: String? = null,
    val avisos: MutableList<String> = ArrayList(),
    val requerida: VersionJuego? = null,
    val razonRequerida: String = "",
)

private class Contenido(
    val esc: Escaneo,
    val nombreRaiz: String,
) {
    private val hijos: Map<String, List<String>> = esc.carpetas
        .filter { it.isNotEmpty() }
        .groupBy { padre(it) }
        .mapValues { (_, v) -> v.sortedBy { base(it) } }

    fun esArchivo(ruta: String): Boolean = ruta in esc.archivos
    fun esCarpeta(ruta: String): Boolean = ruta in esc.carpetas

    fun texto(ruta: String): String? =
        esc.datos[ruta]?.toString(Charsets.UTF_8)?.removePrefix("\uFEFF")

    fun nombreDe(dir: String): String =
        if (dir.isEmpty()) nombreRaiz else base(dir).removeSuffixIgnoreCase()

    private fun String.removeSuffixIgnoreCase(): String =
        if (extension(this) in EXT_ANIDADAS) substringBeforeLast('.') else this

    fun buscar(): List<Pack> {
        val encontrados = ArrayList<Pack>()
        fun recorrer(d: String, nivel: Int) {
            if (nivel > LimitesLector.MAX_PROFUNDIDAD_CARPETAS) return
            if (esArchivo(unir(d, "level.dat"))) {
                if (!esArchivo(unir(d, "manifest.json"))) {
                    encontrados.add(leerMundo(d))
                    return
                }
                val p = try {
                    leerManifest(d)
                } catch (e: ErrorLectura) {
                    Pack(
                        tipo = "world_template",
                        dir = d,
                        nombre = nombreDe(d),
                        avisos = mutableListOf(e.message.orEmpty()),
                    )
                }
                p.tipo = "world_template"
                if (p.icono == null) p.icono = iconoMundo(d)
                encontrados.add(p)
                return
            }
            if (esArchivo(unir(d, "manifest.json"))) {
                val p = try {
                    leerManifest(d)
                } catch (e: ErrorLectura) {
                    Pack(
                        tipo = "unknown",
                        dir = d,
                        nombre = nombreDe(d),
                        avisos = mutableListOf(e.message.orEmpty()),
                    )
                }
                encontrados.add(p)
                return
            }
            for (h in hijos[d].orEmpty()) {
                recorrer(h, nivel + 1)
            }
        }
        recorrer("", 0)
        return encontrados
    }

    private fun iconoMundo(d: String): String? =
        listOf("world_icon.jpeg", "world_icon.jpg", "world_icon.png")
            .map { unir(d, it) }
            .firstOrNull { it in esc.datos }

    private fun leerMundo(d: String): Pack {
        val nombre = texto(unir(d, "levelname.txt"))?.trim()?.takeIf { it.isNotEmpty() } ?: nombreDe(d)
        return Pack(
            tipo = "world",
            dir = d,
            nombre = nombre,
            icono = iconoMundo(d),
        )
    }

    private fun leerLang(d: String): Map<String, String> {
        for (codigo in LANGS_PREFERIDOS) {
            val t = texto(unir(d, "texts/$codigo.lang")) ?: continue
            val mapa = HashMap<String, String>()
            for (linea0 in t.lines()) {
                val linea = linea0.split("##")[0].trim()
                val idx = linea.indexOf('=')
                if (idx >= 0) {
                    mapa[linea.substring(0, idx).trim()] = linea.substring(idx + 1).trim()
                }
            }
            if (mapa.isNotEmpty()) return mapa
        }
        return emptyMap()
    }

    private fun leerManifest(d: String): Pack {
        val texto = texto(unir(d, "manifest.json"))
            ?: throw ErrorLectura("El manifest.json de ${nombreDe(d)} es demasiado grande.")
        val datos = try {
            JsonTolerante.leer(texto) as? Map<*, *>
        } catch (_: IllegalArgumentException) {
            null
        } ?: throw ErrorLectura("El manifest.json de ${nombreDe(d)} está dañado.")

        val avisos = ArrayList<String>()
        val header = (datos["header"] as? Map<*, *>) ?: emptyMap<Any?, Any?>()
        val modulos = ((datos["modules"] as? List<*>) ?: emptyList<Any?>()).filterIsInstance<Map<*, *>>()

        val tipos = modulos.map { (it["type"] ?: "").toString().lowercase(Locale.ROOT) }
        var tipo = tipos.firstNotNullOfOrNull { TIPO_POR_MODULO[it] }
        if (tipo == null) {
            tipo = if (esCarpeta(unir(d, "textures"))) "resource" else "behavior"
            avisos.add("No se reconoció el tipo de módulo; se dedujo por las carpetas.")
        }

        val lang = leerLang(d)
        val nombreCrudo = (header["name"] as? String)?.takeIf { it.isNotEmpty() }
            ?: header["name"]?.toString()?.takeIf { it.isNotEmpty() }
            ?: nombreDe(d)
        val nombre = lang[nombreCrudo] ?: nombreCrudo

        val uuid = header["uuid"]?.toString()?.takeIf { it.isNotEmpty() }?.lowercase(Locale.ROOT)
        if (uuid == null) {
            avisos.add("«${limpiarNombre(nombre)}» no tiene uuid en el manifest: Minecraft no lo va a cargar.")
        }

        val dependencias = ((datos["dependencies"] as? List<*>) ?: emptyList<Any?>()).filterIsInstance<Map<*, *>>()
        val (requerida, razon) = versionRequerida(header, dependencias)

        for (dep in dependencias) {
            val modulo = dep["module_name"] as? String ?: continue
            val v = dep["version"]?.toString().orEmpty()
            if ("beta" in v) {
                avisos.add("Usa $modulo $v: necesita 'APIs Beta' activadas y exactamente la versión del juego para la que se hizo.")
            }
        }

        val version = formatearVersion(header["version"])
        val moduloUuids = modulos.mapNotNull { it["uuid"]?.toString()?.lowercase(Locale.ROOT) }
        val icono = listOf("pack_icon.png", "pack_icon.jpg")
            .map { unir(d, it) }
            .firstOrNull { it in esc.datos }

        return Pack(
            tipo = tipo,
            dir = d,
            nombre = nombre,
            version = version,
            uuid = uuid,
            moduloUuids = moduloUuids,
            icono = icono,
            avisos = avisos,
            requerida = requerida,
            razonRequerida = razon,
        )
    }

    fun leerMetadatos(): Pair<String?, String?>? {
        for (nombre in listOf("appminecraft.json", "addon_info.json")) {
            val candidatos = listOf(nombre) + hijos[""].orEmpty().map { unir(it, nombre) }
            for (ruta in candidatos) {
                val t = texto(ruta) ?: continue
                val d = runCatching { JsonTolerante.leer(t) }.getOrNull() as? Map<*, *> ?: continue
                val titulo = (d["title"] as? String)?.trim()?.takeIf { it.isNotEmpty() }
                val cover = (d["cover"] as? String)?.let { resolverPortada(padre(ruta), it) }
                return titulo to cover
            }
        }
        return null
    }

    private fun resolverPortada(dir: String, relativa: String): String? {
        val r = relativa.replace('\\', '/')
        if (r.startsWith("/") || (r.length > 1 && r[1] == ':')) return null
        val partes = if (dir.isEmpty()) ArrayList() else dir.split('/').toMutableList()
        for (p in r.split('/')) {
            when (p) {
                "", "." -> Unit
                ".." -> {
                    if (partes.isEmpty()) return null
                    partes.removeAt(partes.lastIndex)
                }
                else -> partes.add(p)
            }
        }
        val ruta = partes.joinToString("/")
        return if (esArchivo(ruta) && extension(ruta) in EXT_PORTADA) ruta else null
    }
}

fun leerMod(
    nombreArchivo: String,
    abrir: () -> InputStream,
    tamano: Long,
): ResultadoLectura = try {
    val mod = try {
        leerInterno(nombreArchivo, abrir, tamano, Charsets.UTF_8)
    } catch (_: IllegalArgumentException) {
        leerInterno(nombreArchivo, abrir, tamano, charsetCp437())
    }
    ResultadoLectura.Ok(mod)
} catch (e: ErrorLectura) {
    ResultadoLectura.Error(nombreArchivo, e.message ?: Mensajes.NO_SE_PUDO_LEER)
} catch (_: EOFException) {
    ResultadoLectura.Error(nombreArchivo, Mensajes.DANADO)
} catch (e: ZipException) {
    val msg = if (e.message?.contains("encrypt", ignoreCase = true) == true) {
        Mensajes.CONTRASENA
    } else {
        Mensajes.DANADO
    }
    ResultadoLectura.Error(nombreArchivo, msg)
} catch (_: IOException) {
    ResultadoLectura.Error(nombreArchivo, Mensajes.NO_SE_PUDO_LEER)
} catch (_: OutOfMemoryError) {
    ResultadoLectura.Error(nombreArchivo, Mensajes.MUY_GRANDE)
} catch (_: Exception) {
    ResultadoLectura.Error(nombreArchivo, Mensajes.NO_SE_PUDO_LEER)
}

private fun charsetCp437(): Charset =
    runCatching { Charset.forName("IBM437") }.getOrDefault(Charsets.ISO_8859_1)

private fun padre(ruta: String): String = ruta.substringBeforeLast('/', "")
private fun base(ruta: String): String = ruta.substringAfterLast('/')
private fun unir(dir: String, nombre: String): String = if (dir.isEmpty()) nombre else "$dir/$nombre"
private fun extension(nombre: String): String = nombre.substringAfterLast('.', "").lowercase(Locale.ROOT)

private fun rutaSegura(nombre: String): String? {
    val n = nombre.replace('\\', '/')
    if (n.startsWith("/") || (n.length > 1 && n[1] == ':')) return null
    val partes = n.split('/').filter { it.isNotEmpty() && it != "." }
    if (partes.isEmpty()) return ""
    for (p in partes) {
        if (p == "..") return null
        if (p.any { it < ' ' || it in "<>:\"|?*" }) return null
    }
    if (partes[0] == "__MACOSX" || partes.last() == ".DS_Store") return ""
    return partes.joinToString("/")
}

private fun escanearZip(
    entrada: InputStream,
    prefijo: String,
    profundidad: Int,
    esc: Escaneo,
    charset: Charset,
): Boolean {
    val pb = PushbackInputStream(entrada, 4)
    val firma = ByteArray(4)
    var leidos = 0
    while (leidos < 4) {
        val n = pb.read(firma, leidos, 4 - leidos)
        if (n < 0) break
        leidos += n
    }
    if (leidos > 0) pb.unread(firma, 0, leidos)

    val esZip = leidos == 4 &&
        firma[0] == 0x50.toByte() &&
        firma[1] == 0x4B.toByte() &&
        ((firma[2] == 0x03.toByte() && firma[3] == 0x04.toByte()) ||
            (firma[2] == 0x05.toByte() && firma[3] == 0x06.toByte()))
    if (!esZip) return false

    if (profundidad > LimitesLector.MAX_PROFUNDIDAD) {
        throw ErrorLectura(Mensajes.MUY_ANIDADO)
    }

    val zip = ZipInputStream(pb, charset)
    while (!esc.encontrado) {
        val e = zip.nextEntry ?: return true
        val ruta = rutaSegura(e.name)
        if (ruta == null) {
            esc.rutasPeligrosas = true
            continue
        }
        if (ruta.isEmpty()) continue
        val completa = unir(prefijo, ruta)
        if (e.isDirectory) {
            esc.registrarCarpeta(completa)
            continue
        }
        esc.totalArchivos++
        if (esc.totalArchivos > LimitesLector.MAX_ARCHIVOS) {
            throw ErrorLectura(Mensajes.MUCHOS_ARCHIVOS)
        }
        if (e.size > LimitesLector.MAX_ARCHIVO_UNICO) {
            throw ErrorLectura(Mensajes.MUY_GRANDE)
        }
        if (extension(completa) in EXT_ANIDADAS &&
            escanearZip(SinCerrar(zip), completa, profundidad + 1, esc, charset)
        ) {
            esc.registrarCarpeta(completa)
            consumir(zip, esc, guardar = false)
        } else if (esc.registrarArchivo(completa)) {
            val bytes = consumir(zip, esc, guardar = esc.hayQueGuardar(completa))
            if (bytes != null) {
                esc.datos[completa] = bytes
                if (esc.soloRuta != null) {
                    esc.encontrado = true
                }
            }
        }
    }
    return true
}

private fun consumir(entrada: InputStream, esc: Escaneo, guardar: Boolean): ByteArray? {
    val buf = ByteArray(65_536)
    var salida: ByteArrayOutputStream? = if (guardar) ByteArrayOutputStream() else null
    var escrito = 0L
    while (true) {
        val n = entrada.read(buf)
        if (n < 0) return salida?.toByteArray()
        escrito += n
        esc.totalBytes += n
        if (escrito > LimitesLector.MAX_ARCHIVO_UNICO || esc.totalBytes > LimitesLector.MAX_TOTAL_BYTES) {
            throw ErrorLectura(Mensajes.MUY_GRANDE)
        }
        if (salida != null) {
            if (escrito > LimitesLector.MAX_GUARDADO) {
                salida = null
            } else {
                salida.write(buf, 0, n)
            }
        }
    }
}

private fun principal(packs: List<Pack>): Pack? =
    packs.minByOrNull { ORDEN_PRINCIPAL[it.tipo] ?: 9 }

internal fun limpiarNombre(nombre: String): String {
    val n = RE_COLOR.replace(nombre, "").trim()
    return RE_SUFIJO.replace(n, "").trim(' ', '-', '_').ifEmpty { nombre.trim() }
}

private fun tituloComun(packs: List<Pack>): String {
    val nombres = packs.map { limpiarNombre(it.nombre) }
    if (nombres.map { it.lowercase(Locale.ROOT) }.toSet().size == 1) {
        return nombres[0]
    }
    return principal(packs)?.let { limpiarNombre(it.nombre) } ?: nombres[0]
}

internal fun formatearVersion(valor: Any?): String? {
    if (valor == null) return null
    val nums: List<Long> = if (valor is List<*>) {
        val res = ArrayList<Long>(valor.size)
        for (item in valor) {
            val v = when (item) {
                is Number -> item.toLong()
                is String -> item.trim().toLongOrNull() ?: return null
                else -> return null
            }
            res.add(v)
        }
        res
    } else {
        Regex("\\d+").findAll(valor.toString()).map { it.value.toLongOrNull() ?: 0L }.toList()
    }
    if (nums.isEmpty()) return null
    val p = nums.toMutableList()
    while (p.size < 3) p.add(0L)
    while (p.size > 3 && p.last() == 0L) p.removeAt(p.lastIndex)
    return p.joinToString(".")
}

private fun leerInterno(
    nombreArchivo: String,
    abrir: () -> InputStream,
    tamano: Long,
    charset: Charset,
): ModRecibido {
    val ext = extension(nombreArchivo)
    val escaneo = Escaneo()
    val fueZip = abrir().use { escanearZip(it, "", 0, escaneo, charset) }
    if (!fueZip) {
        val msg = if (ext in EXTENSIONES_MOD && ext != "zip") {
            "El archivo está dañado: no es un .$ext válido."
        } else {
            Mensajes.NO_ZIP
        }
        throw ErrorLectura(msg)
    }

    val nombreRaiz = nombreArchivo.substringBeforeLast('.').ifEmpty { nombreArchivo }
    val contenido = Contenido(escaneo, nombreRaiz)
    val packs = contenido.buscar()
    if (packs.isEmpty()) throw ErrorLectura(Mensajes.SIN_MANIFEST)

    val validos = packs.filter { it.tipo != "unknown" }
    if (validos.isEmpty()) throw ErrorLectura(Mensajes.MANIFEST_ROTO)

    val avisos = ArrayList<String>()
    for (p in packs) avisos.addAll(p.avisos)
    if (escaneo.rutasPeligrosas) {
        avisos.add("Se ignoraron archivos con rutas peligrosas dentro del mod.")
    }
    if (escaneo.duplicados > 0) {
        avisos.add("Se ignoraron ${escaneo.duplicados} archivos repetidos.")
    }

    val tipos = validos.map { it.tipo }.distinct()
    if (ext == "mcworld" && "world" !in tipos) {
        avisos.add("El archivo dice ser un mundo, pero no tiene level.dat.")
    }
    if (ext == "mcpack" && validos.size > 1) {
        avisos.add("El .mcpack trae varios packs; se instalarán todos.")
    }

    val vistosUuid = HashMap<String, String>()
    for (p in validos) {
        for (u in listOfNotNull(p.uuid) + p.moduloUuids) {
            val previo = vistosUuid[u]
            if (previo != null && previo != p.nombre) {
                avisos.add("«${p.nombre}» y «$previo» usan el mismo UUID; Minecraft cargará solo uno.")
            }
            vistosUuid.putIfAbsent(u, p.nombre)
        }
    }

    val meta = contenido.leerMetadatos()
    val titulo = meta?.first ?: tituloComun(validos)
    var portada: ByteArray? = meta?.second?.let { ruta ->
        escaneo.datos[ruta] ?: runCatching {
            val esc2 = Escaneo(soloRuta = ruta)
            abrir().use { escanearZip(it, "", 0, esc2, charset) }
            esc2.datos[ruta]
        }.getOrNull()
    }
    if (portada == null) {
        portada = listOf("world", "world_template", "resource", "behavior", "skin")
            .firstNotNullOfOrNull { tipo ->
                validos.firstOrNull { it.tipo == tipo && it.icono != null }
                    ?.icono
                    ?.let { escaneo.datos[it] }
            }
    }

    val packReq = validos.filter { it.requerida != null }.maxByOrNull { it.requerida!! }

    return ModRecibido(
        nombreArchivo = nombreArchivo,
        extension = if (ext in EXTENSIONES_MOD) ext else "zip",
        tamanoBytes = tamano,
        titulo = titulo,
        version = principal(validos)?.version,
        tipos = tipos,
        portadaPng = portada,
        avisos = avisos.distinct(),
        versionJuegoMinima = packReq?.requerida?.toString(),
        razonVersion = packReq?.razonRequerida.orEmpty(),
    )
}
