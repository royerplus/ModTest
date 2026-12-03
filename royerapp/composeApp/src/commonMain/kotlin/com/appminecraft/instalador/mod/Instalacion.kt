package com.appminecraft.instalador.mod

import androidx.compose.runtime.Composable

enum class Nivel { INFO, AVISO, ERROR }

data class Aviso(
    val nivel: Nivel,
    val texto: String,
)

enum class AccionDuplicado { REEMPLAZAR, MANTENER_AMBOS, OMITIR, NUEVO }

data class Duplicado(
    val nombreInstalado: String,
    val versionInstalada: String?,
    val versionNueva: String?,
    val texto: String,
    val opciones: List<AccionDuplicado>,
    val porDefecto: AccionDuplicado,
    val pregunta: String? = null,
    val etiquetas: Map<AccionDuplicado, String> = emptyMap(),
)

enum class Metodo { COPIAR, ABRIR_CON_MINECRAFT }

data class Revision(
    val minecraftEncontrado: Boolean,
    val descripcionMinecraft: String?,
    val versionJuego: String?,
    val versionRequerida: String?,
    val compatible: Boolean?,
    val avisos: List<Aviso>,
    val duplicados: List<Duplicado>,
    val metodo: Metodo,
) {
    val bloqueado: Boolean
        get() = avisos.any { it.nivel == Nivel.ERROR }
}

sealed interface ResultadoInstalacion {
    data class Ok(
        val titulo: String,
        val detalles: List<String>,
        val necesitaAccion: Boolean,
    ) : ResultadoInstalacion

    data class Error(
        val mensaje: String,
    ) : ResultadoInstalacion
}

interface Instalador {
    suspend fun revisar(mod: ModRecibido): Revision
    suspend fun instalar(
        mod: ModRecibido,
        revision: Revision,
        decisiones: List<AccionDuplicado>,
        progreso: (fraccion: Float, texto: String) -> Unit,
    ): ResultadoInstalacion
    fun abrirMinecraft(): Boolean
}

@Composable
expect fun rememberInstalador(): Instalador
