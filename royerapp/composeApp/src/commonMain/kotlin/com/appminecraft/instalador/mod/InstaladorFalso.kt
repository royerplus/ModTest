package com.appminecraft.instalador.mod

import kotlinx.coroutines.delay

class InstaladorFalso(
    private val revision: Revision? = null,
    private val resultado: ResultadoInstalacion? = null,
    private val pausaMs: Long = 50L,
) : Instalador {

    override suspend fun revisar(mod: ModRecibido): Revision {
        return revision ?: Revision(
            minecraftEncontrado = true,
            descripcionMinecraft = "Minecraft (prueba)",
            versionJuego = "1.21.120",
            versionRequerida = mod.versionJuegoMinima,
            compatible = true,
            avisos = emptyList(),
            duplicados = emptyList(),
            metodo = Metodo.COPIAR,
        )
    }

    override suspend fun instalar(
        mod: ModRecibido,
        revision: Revision,
        decisiones: List<AccionDuplicado>,
        progreso: (fraccion: Float, texto: String) -> Unit,
    ): ResultadoInstalacion {
        val pasos = listOf(
            0.2f to "Preparando archivos…",
            0.5f to "Copiando packs…",
            0.85f to "Verificando instalación…",
            1.0f to "Listo",
        )
        for ((f, t) in pasos) {
            progreso(f, t)
            if (pausaMs > 0) delay(pausaMs)
        }
        return resultado ?: ResultadoInstalacion.Ok(
            titulo = "Mod instalado",
            detalles = listOf(
                "Abre Minecraft y edita tu mundo.",
                "Activa «${mod.titulo}» en Packs de comportamiento y de recursos.",
            ),
            necesitaAccion = false,
        )
    }

    override fun abrirMinecraft(): Boolean = true
}
