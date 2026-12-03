package com.appminecraft.instalador.mod

import androidx.compose.runtime.Composable

data class ModRecibido(
    val nombreArchivo: String,
    val extension: String,
    val tamanoBytes: Long,
    val titulo: String,
    val version: String?,
    val tipos: List<String>,
    val portadaPng: ByteArray?,
    val avisos: List<String> = emptyList(),
    val rutaLocal: String = "",
    val versionJuegoMinima: String? = null,
    val razonVersion: String = "",
)

sealed interface ResultadoLectura {
    data class Ok(val mod: ModRecibido) : ResultadoLectura
    data class Error(val nombreArchivo: String?, val mensaje: String) : ResultadoLectura
}

@Composable
expect fun rememberSelectorMod(
    alEmpezar: (nombreArchivo: String) -> Unit,
    alTerminar: (ResultadoLectura) -> Unit,
): (todos: Boolean) -> Unit
