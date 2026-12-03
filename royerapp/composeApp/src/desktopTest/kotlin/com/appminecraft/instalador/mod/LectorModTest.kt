package com.appminecraft.instalador.mod

import java.io.File
import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertIs
import kotlin.test.assertNotNull
import kotlin.test.assertTrue

class LectorModTest {

    @Test
    fun versionBedrockParseYComparacion() {
        val v1 = VersionBedrock.leer("1.21.70.04")
        val v2 = VersionBedrock.leer("1.21.80")
        val v26 = VersionBedrock.leer("1.26.0")
        val v26Corto = VersionBedrock.leer("26.0")
        assertNotNull(v1)
        assertNotNull(v2)
        assertNotNull(v26)
        assertNotNull(v26Corto)
        assertTrue(v1 < v2)
        assertEquals(v26, v26Corto)
        assertEquals("26.0", v26.paraMostrar())
        assertEquals("1.21.70", v1.paraMostrar())
    }

    @Test
    fun versionJuegoYScriptApi() {
        val appx = VersionJuego.desdeAppx("1.21.7004.0")
        assertNotNull(appx)
        assertEquals("1.21.70.4", appx.toString())

        val (minJuego, estimada) = juegoMinimoParaScript("@minecraft/server", "2.0.0")
        assertEquals(VersionJuego.parse("1.21.90"), minJuego)
        assertTrue(estimada)
    }

    @Test
    fun jsonToleranteSoportaComentariosYComasFinales() {
        val raw = """
            {
              // comentario de línea
              "header": {
                "name": "Prueba", /* comentario bloque */
                "version": [1, 2, 3,],
              },
            }
        """.trimIndent()
        val parsed = JsonTolerante.leer(raw) as Map<*, *>
        val header = parsed["header"] as Map<*, *>
        assertEquals("Prueba", header["name"])
        assertEquals(listOf(1L, 2L, 3L), header["version"])
    }

    @Test
    fun leeMcaddonRealSiExiste() {
        val fnaf = File("c:/Users/PC/Downloads/royerdos/mods/fnaf1/mod-fnaf1/FNAF1_Oficina.mcaddon")
        if (!fnaf.isFile) return
        val res = leerMod(fnaf.name, { fnaf.inputStream().buffered() }, fnaf.length())
        val ok = assertIs<ResultadoLectura.Ok>(res)
        assertEquals("mcaddon", ok.mod.extension)
        assertTrue(ok.mod.titulo.isNotBlank())
        assertTrue(ok.mod.tipos.isNotEmpty())
        val cabeceras = leerCabeceras(fnaf)
        assertTrue(cabeceras.isNotEmpty())
    }
}
