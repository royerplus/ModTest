package com.appminecraft.instalador.mod

import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.rememberUpdatedState
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import java.awt.FileDialog
import java.awt.Frame
import java.io.File
import java.util.Locale

@Composable
actual fun rememberSelectorMod(
    alEmpezar: (nombreArchivo: String) -> Unit,
    alTerminar: (ResultadoLectura) -> Unit,
): (todos: Boolean) -> Unit {
    val scope = rememberCoroutineScope()
    val empezar by rememberUpdatedState(alEmpezar)
    val terminar by rememberUpdatedState(alTerminar)

    return remember(scope) {
        { todos: Boolean ->
            scope.launch {
                val archivo = withContext(Dispatchers.IO) {
                    abrirDialogoArchivo(todos)
                } ?: return@launch

                empezar(archivo.name)
                val resultado = withContext(Dispatchers.IO) {
                    val leido = leerMod(
                        nombreArchivo = archivo.name,
                        abrir = { archivo.inputStream().buffered() },
                        tamano = archivo.length(),
                    )
                    when (leido) {
                        is ResultadoLectura.Ok -> ResultadoLectura.Ok(
                            leido.mod.copy(rutaLocal = archivo.absolutePath),
                        )
                        is ResultadoLectura.Error -> leido
                    }
                }
                terminar(resultado)
            }
        }
    }
}

private fun abrirDialogoArchivo(todos: Boolean): File? {
    val dialogo = FileDialog(null as Frame?, "Elige tu mod de Minecraft Bedrock", FileDialog.LOAD)
    if (!todos) {
        dialogo.file = "*.mcpack;*.mcaddon;*.mcworld;*.mctemplate;*.zip"
        dialogo.setFilenameFilter { _, name ->
            val ext = name.substringAfterLast('.', "").lowercase(Locale.ROOT)
            ext in EXTENSIONES_MOD
        }
    }
    dialogo.isVisible = true
    val dir = dialogo.directory ?: return null
    val nombre = dialogo.file ?: return null
    return File(dir, nombre).takeIf { it.isFile }
}
