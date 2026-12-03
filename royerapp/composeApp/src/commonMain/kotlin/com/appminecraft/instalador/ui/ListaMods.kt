package com.appminecraft.instalador.ui

import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp

data class ArchivoEncontrado(
    val nombre: String,
    val carpeta: String,
    val tamanoBytes: Long,
    val modificado: Long,
    val ruta: String,
)

@Composable
fun ListaMods(
    archivos: List<ArchivoEncontrado>,
    buscando: Boolean,
    alElegir: (ArchivoEncontrado) -> Unit,
    alOtraCarpeta: () -> Unit,
    alCerrar: () -> Unit,
    modifier: Modifier = Modifier,
) {
    Column(
        modifier = modifier
            .fillMaxWidth()
            .background(Color(0xF2050608))
            .border(1.dp, Color.White)
            .padding(18.dp),
    ) {
        Row(verticalAlignment = Alignment.CenterVertically) {
            Column(Modifier.weight(1f)) {
                Text(
                    text = "Tus mods de Minecraft",
                    color = Color.White,
                    fontSize = 20.sp,
                    fontWeight = FontWeight.Normal,
                )
                Text(
                    text = "Solo .mcpack, .mcaddon, .mcworld y .mctemplate",
                    color = Tenue,
                    fontSize = 12.sp,
                    fontWeight = FontWeight.Light,
                )
            }
            Text(
                text = "✕",
                modifier = Modifier
                    .clickable(onClick = alCerrar)
                    .padding(8.dp),
                color = Tenue,
                fontSize = 20.sp,
            )
        }
        Spacer(Modifier.height(14.dp))
        when {
            buscando -> {
                Row(
                    modifier = Modifier
                        .fillMaxWidth()
                        .padding(vertical = 28.dp),
                    horizontalArrangement = Arrangement.Center,
                    verticalAlignment = Alignment.CenterVertically,
                ) {
                    CircularProgressIndicator(
                        modifier = Modifier.size(20.dp),
                        color = Color.White,
                        strokeWidth = 1.5.dp,
                    )
                    Spacer(Modifier.width(12.dp))
                    Text(
                        text = "Buscando en tu cel…",
                        color = Tenue,
                        fontSize = 14.sp,
                        fontWeight = FontWeight.Light,
                    )
                }
            }
            archivos.isEmpty() -> {
                Text(
                    text = "No encontré archivos de Minecraft en tu cel. Descarga tu mod primero, o búscalo en otra carpeta.",
                    modifier = Modifier
                        .fillMaxWidth()
                        .padding(vertical = 24.dp),
                    color = Tenue,
                    fontSize = 14.sp,
                    fontWeight = FontWeight.Light,
                    textAlign = TextAlign.Center,
                )
            }
            else -> {
                LazyColumn(
                    modifier = Modifier
                        .fillMaxWidth()
                        .heightIn(max = 460.dp),
                ) {
                    items(archivos, key = { it.ruta }) { a ->
                        FilaArchivo(a) { alElegir(a) }
                        HorizontalDivider(thickness = 1.dp, color = Borde)
                    }
                }
            }
        }
        Spacer(Modifier.height(14.dp))
        Text(
            text = "¿No está aquí? Buscar en otra carpeta",
            modifier = Modifier
                .fillMaxWidth()
                .clickable(onClick = alOtraCarpeta)
                .padding(vertical = 8.dp),
            color = MuyTenue,
            fontSize = 12.sp,
            fontWeight = FontWeight.Light,
            textAlign = TextAlign.Center,
        )
    }
}

@Composable
private fun FilaArchivo(a: ArchivoEncontrado, alElegir: () -> Unit) {
    val ext = when (a.nombre.substringAfterLast('.', "").lowercase()) {
        "mcpack" -> "PACK"
        "mcaddon" -> "ADDON"
        "mcworld" -> "MUNDO"
        "mctemplate" -> "PLANT."
        else -> "MOD"
    }
    Row(
        modifier = Modifier
            .fillMaxWidth()
            .clickable(onClick = alElegir)
            .padding(vertical = 10.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        Box(
            modifier = Modifier
                .size(44.dp)
                .border(1.dp, Color.White.copy(alpha = 0.6f)),
            contentAlignment = Alignment.Center,
        ) {
            Text(
                text = ext,
                color = Tenue,
                fontSize = 9.sp,
                letterSpacing = 0.5.sp,
                maxLines = 1,
            )
        }
        Spacer(Modifier.width(14.dp))
        Column(Modifier.weight(1f)) {
            Text(
                text = a.nombre.substringBeforeLast('.'),
                color = Color.White,
                fontSize = 15.sp,
                fontWeight = FontWeight.Normal,
                maxLines = 1,
                overflow = TextOverflow.Ellipsis,
            )
            Text(
                text = "${a.carpeta}  ·  ${tamanoLegible(a.tamanoBytes)}",
                color = Tenue,
                fontSize = 12.sp,
                fontWeight = FontWeight.Light,
                maxLines = 1,
                overflow = TextOverflow.Ellipsis,
            )
        }
    }
}

@Composable
fun AvisoPermisoArchivos(
    alActivar: () -> Unit,
    alNoGracias: () -> Unit,
    modifier: Modifier = Modifier,
) {
    Column(
        modifier = modifier
            .fillMaxWidth()
            .background(Color(0xF2050608))
            .border(1.dp, Color.White)
            .padding(20.dp),
    ) {
        Text(
            text = "Para ver solo tus mods",
            color = Color.White,
            fontSize = 20.sp,
            fontWeight = FontWeight.Normal,
        )
        Spacer(Modifier.height(8.dp))
        Text(
            text = "Android no sabe qué es un .mcpack, por eso te enseña todos tus archivos. Si me das acceso a tus archivos, busco y te enseño solo los de Minecraft.\n\nEn la siguiente pantalla activa \"Permitir acceso para administrar todos los archivos\" y regresa.",
            color = Tenue,
            fontSize = 14.sp,
            fontWeight = FontWeight.Light,
        )
        Spacer(Modifier.height(18.dp))
        BotonPrincipal(
            texto = "Dar acceso",
            relleno = true,
            alPulsar = alActivar,
        )
        Text(
            text = "Ahora no, usar el selector normal",
            modifier = Modifier
                .fillMaxWidth()
                .clickable(onClick = alNoGracias)
                .padding(top = 12.dp, bottom = 4.dp),
            color = MuyTenue,
            fontSize = 12.sp,
            fontWeight = FontWeight.Light,
            textAlign = TextAlign.Center,
        )
    }
}
