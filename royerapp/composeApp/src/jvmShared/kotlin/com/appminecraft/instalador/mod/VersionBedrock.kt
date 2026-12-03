package com.appminecraft.instalador.mod

class VersionBedrock private constructor(val partes: List<Int>) : Comparable<VersionBedrock> {

    fun clave(n: Int = 4): List<Int> = List(n) { partes.getOrElse(it) { 0 } }

    override fun compareTo(other: VersionBedrock): Int {
        val a = clave()
        val b = other.clave()
        for (i in a.indices) {
            if (a[i] != b[i]) return a[i].compareTo(b[i])
        }
        return 0
    }

    override fun equals(other: Any?): Boolean =
        other is VersionBedrock && clave() == other.clave()

    override fun hashCode(): Int = clave().hashCode()

    override fun toString(): String {
        val p = partes.toMutableList()
        while (p.size > 3 && p.last() == 0) p.removeAt(p.lastIndex)
        return p.joinToString(".")
    }

    fun corta(): String = clave(3).joinToString(".")

    fun paraMostrar(): String {
        if (partes[0] == 1 && partes.size > 1 && partes[1] >= 26) {
            val resto = clave(3).drop(1).toMutableList()
            while (resto.size > 2 && resto.last() == 0) resto.removeAt(resto.lastIndex)
            return resto.joinToString(".")
        }
        return corta()
    }

    companion object {
        private val NUMEROS = Regex("\\d+")

        fun leer(texto: String?): VersionBedrock? {
            if (texto == null) return null
            var nums = NUMEROS.findAll(texto).mapNotNull { it.value.toIntOrNull() }.toList()
            if (nums.isEmpty()) return null
            if (nums[0] in 26 until 100) {
                nums = listOf(1) + nums
            }
            while (nums.size < 3) {
                nums = nums + 0
            }
            return VersionBedrock(nums)
        }
    }
}
