package com.appminecraft.instalador.mod

import android.Manifest
import android.content.ContentResolver
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.net.Uri
import android.os.Build
import android.os.Environment
import android.provider.OpenableColumns
import android.provider.Settings
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.rememberUpdatedState
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.unit.dp
import androidx.compose.ui.window.Dialog
import androidx.compose.ui.window.DialogProperties
import androidx.core.content.ContextCompat
import com.appminecraft.instalador.ui.ArchivoEncontrado
import com.appminecraft.instalador.ui.AvisoPermisoArchivos
import com.appminecraft.instalador.ui.ListaMods
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import java.io.BufferedInputStream
import java.io.File
import java.io.FileInputStream
import java.io.FileNotFoundException
import java.io.FileOutputStream
import java.io.IOException
import java.util.Locale

private val EXT_MINECRAFT: Set<String> = setOf("mcpack", "mcaddon", "mcworld", "mctemplate")
private const val VIDA_COPIA_MS: Long = 600_000L

private enum class Vista {
    NADA,
    PERMISO,
    LISTA,
}

@Composable
actual fun rememberSelectorMod(
    alEmpezar: (nombreArchivo: String) -> Unit,
    alTerminar: (ResultadoLectura) -> Unit,
): (todos: Boolean) -> Unit {
    val contexto = LocalContext.current
    val scope = rememberCoroutineScope()
    val empezar by rememberUpdatedState(alEmpezar)
    val terminar by rememberUpdatedState(alTerminar)

    var vista by remember { mutableStateOf(Vista.NADA) }
    var encontrados by remember { mutableStateOf<List<ArchivoEncontrado>>(emptyList()) }
    var buscando by remember { mutableStateOf(false) }

    fun recibir(uri: Uri) {
        val resolver = contexto.applicationContext.contentResolver
        scope.launch {
            val (nombre, tamano) = withContext(Dispatchers.IO) {
                nombreYTamano(resolver, uri)
            }
            empezar(nombre)
            val resultado = withContext(Dispatchers.IO) {
                copiarYLeer(contexto, resolver, uri, nombre, tamano)
            }
            terminar(resultado)
        }
    }

    val lanzador = rememberLauncherForActivityResult(ActivityResultContracts.OpenDocument()) { uri ->
        if (uri != null) recibir(uri)
    }
    val selectorSistema = remember(lanzador) {
        { lanzador.launch(arrayOf("*/*")) }
    }

    fun abrirLista() {
        vista = Vista.LISTA
        buscando = true
        scope.launch {
            encontrados = withContext(Dispatchers.IO) { buscarArchivosMinecraft() }
            buscando = false
        }
    }

    val volverDeAjustes = rememberLauncherForActivityResult(ActivityResultContracts.StartActivityForResult()) {
        if (tieneAccesoArchivos(contexto)) {
            abrirLista()
        } else {
            vista = Vista.NADA
            selectorSistema()
        }
    }

    val pedirLectura = rememberLauncherForActivityResult(ActivityResultContracts.RequestPermission()) { ok ->
        if (ok) {
            abrirLista()
        } else {
            vista = Vista.NADA
            selectorSistema()
        }
    }

    when (vista) {
        Vista.NADA -> Unit
        Vista.PERMISO -> Ventana(alCerrar = { vista = Vista.NADA }) {
            AvisoPermisoArchivos(
                alActivar = {
                    if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.R) {
                        val propia = Intent(
                            Settings.ACTION_MANAGE_APP_ALL_FILES_ACCESS_PERMISSION,
                            Uri.parse("package:${contexto.packageName}"),
                        )
                        val general = Intent(Settings.ACTION_MANAGE_ALL_FILES_ACCESS_PERMISSION)
                        val r = runCatching { volverDeAjustes.launch(propia) }
                            .recoverCatching { volverDeAjustes.launch(general) }
                        if (r.isFailure) {
                            vista = Vista.NADA
                            selectorSistema()
                        }
                    } else {
                        pedirLectura.launch(Manifest.permission.READ_EXTERNAL_STORAGE)
                    }
                },
                alNoGracias = {
                    vista = Vista.NADA
                    selectorSistema()
                },
            )
        }
        Vista.LISTA -> Ventana(alCerrar = { vista = Vista.NADA }) {
            ListaMods(
                archivos = encontrados,
                buscando = buscando,
                alElegir = { a ->
                    vista = Vista.NADA
                    recibir(Uri.fromFile(File(a.ruta)))
                },
                alOtraCarpeta = {
                    vista = Vista.NADA
                    selectorSistema()
                },
                alCerrar = { vista = Vista.NADA },
            )
        }
    }

    return remember(lanzador) {
        { todos: Boolean ->
            when {
                todos -> selectorSistema()
                tieneAccesoArchivos(contexto) -> abrirLista()
                else -> vista = Vista.PERMISO
            }
        }
    }
}

@Composable
private fun Ventana(
    alCerrar: () -> Unit,
    contenido: @Composable () -> Unit,
) {
    Dialog(
        onDismissRequest = alCerrar,
        properties = DialogProperties(usePlatformDefaultWidth = false),
    ) {
        Box(
            modifier = Modifier
                .fillMaxWidth()
                .padding(horizontal = 16.dp),
        ) {
            contenido()
        }
    }
}

private fun tieneAccesoArchivos(contexto: Context): Boolean =
    if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.R) {
        Environment.isExternalStorageManager()
    } else {
        ContextCompat.checkSelfPermission(contexto, Manifest.permission.READ_EXTERNAL_STORAGE) ==
            PackageManager.PERMISSION_GRANTED
    }

private fun buscarArchivosMinecraft(): List<ArchivoEncontrado> {
    val raiz = Environment.getExternalStorageDirectory()
    val res = ArrayList<ArchivoEncontrado>()

    fun recorrer(dir: File, nivel: Int) {
        if (nivel > 7 || res.size >= 300) return
        val hijos = dir.listFiles() ?: return
        for (f in hijos) {
            if (f.name.startsWith(".")) continue
            if (f.isDirectory) {
                if (nivel == 0 && f.name == "Android") {
                    File(f, "media").takeIf { it.isDirectory }?.let { recorrer(it, nivel + 2) }
                } else {
                    recorrer(f, nivel + 1)
                }
            } else {
                val ext = f.name.substringAfterLast('.', "").lowercase(Locale.ROOT)
                if (ext in EXT_MINECRAFT) {
                    val carpeta = f.parentFile
                        ?.relativeTo(raiz)
                        ?.path
                        ?.ifEmpty { "Inicio" }
                        .orEmpty()
                    res.add(
                        ArchivoEncontrado(
                            nombre = f.name,
                            carpeta = carpeta,
                            tamanoBytes = f.length(),
                            modificado = f.lastModified(),
                            ruta = f.absolutePath,
                        ),
                    )
                }
            }
        }
    }

    runCatching { recorrer(raiz, 0) }
    return res.sortedByDescending { it.modificado }
}

private fun nombreYTamano(resolver: ContentResolver, uri: Uri): Pair<String, Long> {
    var nombre: String? = null
    var tamano = -1L
    try {
        resolver.query(uri, arrayOf(OpenableColumns.DISPLAY_NAME, OpenableColumns.SIZE), null, null, null)?.use { c ->
            if (c.moveToFirst()) {
                val iNombre = c.getColumnIndex(OpenableColumns.DISPLAY_NAME)
                val iTamano = c.getColumnIndex(OpenableColumns.SIZE)
                if (iNombre >= 0 && !c.isNull(iNombre)) nombre = c.getString(iNombre)
                if (iTamano >= 0 && !c.isNull(iTamano)) tamano = c.getLong(iTamano)
            }
        }
    } catch (_: Exception) {
    }
    val finalNombre = nombre?.takeIf { it.isNotBlank() }
        ?: uri.lastPathSegment?.substringAfterLast('/')?.takeIf { it.isNotBlank() }
        ?: "mod"
    return finalNombre to tamano
}

internal fun carpetaMods(contexto: Context): File = File(contexto.cacheDir, "mods")

private fun copiarYLeer(
    contexto: Context,
    resolver: ContentResolver,
    uri: Uri,
    nombre: String,
    tamano: Long,
): ResultadoLectura {
    val carpeta = carpetaMods(contexto.applicationContext)
    limpiarCopiasViejas(carpeta)
    val copia = File(carpeta, nombreSeguro(nombre))
    return try {
        if (!carpeta.isDirectory && !carpeta.mkdirs()) {
            throw IOException("No se pudo crear $carpeta")
        }
        val entrada = resolver.openInputStream(uri)
            ?: throw FileNotFoundException("No se pudo abrir $uri")
        entrada.use { e ->
            FileOutputStream(copia).use { s ->
                e.copyTo(s, bufferSize = 65_536)
            }
        }
        val resultado = leerMod(
            nombreArchivo = nombre,
            abrir = { BufferedInputStream(FileInputStream(copia), 8_192) },
            tamano = if (tamano >= 0) tamano else copia.length(),
        )
        when (resultado) {
            is ResultadoLectura.Ok -> ResultadoLectura.Ok(
                resultado.mod.copy(rutaLocal = copia.absolutePath),
            )
            is ResultadoLectura.Error -> {
                copia.delete()
                resultado
            }
        }
    } catch (_: FileNotFoundException) {
        copia.delete()
        ResultadoLectura.Error(nombre, "No pude abrir el archivo. Prueba a elegirlo otra vez.")
    } catch (_: Exception) {
        copia.delete()
        ResultadoLectura.Error(nombre, "No pude copiar el archivo. Revisa que tengas espacio libre en el teléfono.")
    }
}

private fun limpiarCopiasViejas(carpeta: File) {
    val limite = System.currentTimeMillis() - VIDA_COPIA_MS
    carpeta.listFiles()?.forEach { f ->
        if (f.lastModified() < limite) f.deleteRecursively()
    }
}

internal fun nombreSeguro(nombre: String): String {
    val base = nombre.substringAfterLast('/').substringAfterLast('\\')
    val ext = base.substringAfterLast('.', "")
        .lowercase(Locale.ROOT)
        .filter { it.isLetterOrDigit() }
        .take(12)
    val sinExt = if (ext.isEmpty()) base else base.substringBeforeLast('.')
    val raiz = sinExt.map { c ->
        if (c.isLetterOrDigit() || c in " -_()[]+") c else '_'
    }.joinToString("")
        .trim(' ', '.')
        .take(80)
        .ifEmpty { "mod" }
    return if (ext.isEmpty()) raiz else "$raiz.$ext"
}
