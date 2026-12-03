package com.appminecraft.instalador.mod

class VersionJuego private constructor(val partes: List<Long>) : Comparable<VersionJuego> {

    fun clave(n: Int = 4): List<Long> {
        val lista = partes.take(n).toMutableList()
        while (lista.size < n) lista.add(0L)
        return lista
    }

    override fun compareTo(other: VersionJuego): Int {
        val a = clave()
        val b = other.clave()
        for (i in a.indices) {
            val c = a[i].compareTo(b[i])
            if (c != 0) return c
        }
        return 0
    }

    override fun equals(other: Any?): Boolean =
        other is VersionJuego && clave() == other.clave()

    override fun hashCode(): Int = clave().hashCode()

    fun mismaMenor(otra: VersionJuego): Boolean = clave(2) == otra.clave(2)

    override fun toString(): String {
        val p = partes.toMutableList()
        while (p.size > 3 && p.last() == 0L) p.removeAt(p.lastIndex)
        return p.joinToString(".")
    }

    fun mostrar(): String {
        if (partes[0] == 1L && partes.size > 1 && partes[1] >= 26L) {
            val resto = partes.drop(1).toMutableList()
            while (resto.size > 2 && resto.last() == 0L) resto.removeAt(resto.lastIndex)
            return resto.joinToString(".")
        }
        return toString()
    }

    companion object {
        private val RE_NUM = Regex("\\d+")

        fun parse(valor: Any?): VersionJuego? {
            if (valor == null) return null
            if (valor is VersionJuego) return valor
            val nums: MutableList<Long> = if (valor is List<*>) {
                val res = ArrayList<Long>(valor.size)
                for (item in valor) {
                    val v = when (item) {
                        is Boolean -> if (item) 1L else 0L
                        is Number -> item.toLong()
                        is String -> item.trim().toLongOrNull() ?: return null
                        else -> return null
                    }
                    res.add(v)
                }
                res
            } else {
                RE_NUM.findAll(valor.toString())
                    .map { it.value.toLongOrNull() ?: Long.MAX_VALUE }
                    .toMutableList()
            }
            if (nums.isEmpty()) return null
            if (nums[0] in 26L until 100L) {
                nums.add(0, 1L)
            }
            while (nums.size < 3) {
                nums.add(0L)
            }
            return VersionJuego(nums)
        }

        fun desdeAppx(valor: String?): VersionJuego? {
            val nums = RE_NUM.findAll(valor.orEmpty()).mapNotNull { it.value.toLongOrNull() }.toList()
            if (nums.size < 3) return parse(valor)
            val mayor = nums[0]
            val menor = nums[1]
            val junto = nums[2]
            return if (junto < 100L) {
                VersionJuego(listOf(mayor, menor, junto))
            } else {
                VersionJuego(listOf(mayor, menor, junto / 100L, junto % 100L))
            }
        }
    }
}

internal val SCRIPT_API_JUEGO_MINIMO: Map<String, Map<String, String>> = mapOf(
    "@minecraft/server" to linkedMapOf(
        "1.0.0" to "1.19.70",
        "1.1.0" to "1.19.80",
        "1.2.0" to "1.20.0",
        "1.3.0" to "1.20.10",
        "1.4.0" to "1.20.20",
        "1.5.0" to "1.20.30",
        "1.6.0" to "1.20.40",
        "1.7.0" to "1.20.50",
        "1.8.0" to "1.20.60",
        "1.9.0" to "1.20.70",
        "1.10.0" to "1.20.80",
        "1.11.0" to "1.21.0",
        "1.13.0" to "1.21.20",
        "1.14.0" to "1.21.30",
        "1.15.0" to "1.21.40",
        "1.16.0" to "1.21.50",
        "1.17.0" to "1.21.60",
        "1.18.0" to "1.21.70",
        "1.19.0" to "1.21.80",
        "2.0.0" to "1.21.90",
        "2.1.0" to "1.21.100",
        "2.2.0" to "1.21.110",
        "2.3.0" to "1.21.120",
        "2.4.0" to "1.21.130",
        "2.5.0" to "1.26.0",
        "2.6.0" to "1.26.10",
        "2.7.0" to "1.26.20",
    ),
)

internal val SCRIPT_API_ESTIMADAS: Set<String> = setOf(
    "1.18.0", "1.19.0", "2.0.0", "2.1.0", "2.2.0", "2.3.0", "2.4.0", "2.5.0", "2.6.0", "2.7.0",
)

internal fun juegoMinimoParaScript(modulo: String, version: String?): Pair<VersionJuego?, Boolean> {
    val mapa = SCRIPT_API_JUEGO_MINIMO[modulo] ?: return null to false
    if (version.isNullOrEmpty()) return null to false
    val base = version.split("-")[0]
    mapa[base]?.let { return VersionJuego.parse(it) to (base in SCRIPT_API_ESTIMADAS) }
    val v = VersionJuego.parse(base) ?: return null to false
    val menores = mapa.entries.mapNotNull { (k, g) ->
        val kv = VersionJuego.parse(k)
        if (kv != null && kv <= v) VersionJuego.parse(g) else null
    }
    val max = menores.maxOrNull() ?: return null to false
    return max to true
}

internal fun versionDependencia(v: Any?): String? = when (v) {
    null -> null
    is List<*> -> v.joinToString(".") { it.toString() }
    is String -> v.takeIf { it.isNotEmpty() }
    is Boolean -> if (v) "True" else null
    is Number -> if (v.toDouble() == 0.0) null else v.toString()
    else -> v.toString()
}

internal fun versionRequerida(
    header: Map<*, *>,
    dependencias: List<Map<*, *>>,
): Pair<VersionJuego?, String> {
    val minEngine = VersionJuego.parse(header["min_engine_version"])
    var req = minEngine
    var razon = if (minEngine != null) "min_engine_version del manifest" else ""
    for (dep in dependencias) {
        val modulo = dep["module_name"]?.toString()?.takeIf { it.isNotEmpty() } ?: continue
        val v = versionDependencia(dep["version"])
        val (g, estimada) = juegoMinimoParaScript(modulo, v.orEmpty())
        if (g != null && (req == null || g > req)) {
            req = g
            razon = "$modulo $v${if (estimada) " (estimado)" else ""}"
        }
    }
    return req to razon
}
