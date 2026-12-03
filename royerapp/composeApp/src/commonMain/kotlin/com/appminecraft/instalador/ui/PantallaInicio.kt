package com.appminecraft.instalador.ui

import androidx.compose.animation.AnimatedContent
import androidx.compose.animation.core.LinearOutSlowInEasing
import androidx.compose.animation.core.animateFloat
import androidx.compose.animation.core.infiniteRepeatable
import androidx.compose.animation.core.rememberInfiniteTransition
import androidx.compose.animation.core.tween
import androidx.compose.animation.fadeIn
import androidx.compose.animation.fadeOut
import androidx.compose.animation.togetherWith
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.drawBehind
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.appminecraft.instalador.mod.ModRecibido
import com.appminecraft.instalador.mod.ResultadoLectura
import com.appminecraft.instalador.mod.rememberSelectorMod
import org.jetbrains.compose.resources.ExperimentalResourceApi
import org.jetbrains.compose.resources.decodeToImageBitmap

sealed interface EstadoPaso1 {
    data object Vacio : EstadoPaso1
    data class Leyendo(val nombreArchivo: String) : EstadoPaso1
    data class Recibido(val mod: ModRecibido) : EstadoPaso1
    data class Fallo(val mensaje: String) : EstadoPaso1
}

private val ALTO_CAJA = 112.dp

@Composable
fun PantallaInicio(
    estadoInicial: EstadoPaso1 = EstadoPaso1.Vacio,
    alSiguiente: (ModRecibido) -> Unit = {},
) {
    var estado by remember { mutableStateOf(estadoInicial) }
    val abrirSelector = rememberSelectorMod(
        alEmpezar = { nombre -> estado = EstadoPaso1.Leyendo(nombre) },
        alTerminar = { r ->
            estado = when (r) {
                is ResultadoLectura.Ok -> EstadoPaso1.Recibido(r.mod)
                is ResultadoLectura.Error -> EstadoPaso1.Fallo(r.mensaje)
            }
        },
    )

    Contenido {
        PasoUno(estado = estado, abrirSelector = abrirSelector)
        Empuje()
        val listo = estado as? EstadoPaso1.Recibido
        BotonPrincipal(
            texto = "Siguiente  →",
            habilitado = listo != null,
            relleno = listo != null,
        ) {
            if (listo != null) alSiguiente(listo.mod)
        }
    }
}

@Composable
fun PasoUno(
    estado: EstadoPaso1,
    abrirSelector: (Boolean) -> Unit,
) {
    Column(Modifier.fillMaxWidth()) {
        EncabezadoPaso(
            numero = 1,
            titulo = "Elige tu mod  (╹▽╹)",
            explicacion = "Mira el video: pulsa el cuadro de abajo y elige tu archivo .mcpack. Se manda solito a la app.",
        )
        Spacer(Modifier.height(14.dp))
        Box(
            Modifier
                .fillMaxWidth()
                .background(Color.Black.copy(alpha = 0.55f))
                .border(1.dp, Borde),
        ) {
            TutorialDedo(Modifier.fillMaxWidth())
        }
        Spacer(Modifier.height(14.dp))
        CajaMod(estado = estado, abrirSelector = abrirSelector)

        val avisos = (estado as? EstadoPaso1.Recibido)?.mod?.avisos
        avisos?.forEach { aviso ->
            Text(
                text = "• $aviso",
                modifier = Modifier.padding(top = 8.dp),
                color = Tenue,
                fontSize = 12.sp,
                fontWeight = FontWeight.Light,
            )
        }

        if (estado is EstadoPaso1.Vacio || estado is EstadoPaso1.Fallo) {
            Row(
                modifier = Modifier
                    .fillMaxWidth()
                    .clickable { abrirSelector(true) }
                    .padding(top = 12.dp, bottom = 4.dp),
                horizontalArrangement = Arrangement.Center,
                verticalAlignment = Alignment.CenterVertically,
            ) {
                Text(
                    text = "¿No aparece tu archivo?",
                    color = MuyTenue,
                    fontSize = 12.sp,
                    fontWeight = FontWeight.Light,
                )
                Spacer(Modifier.width(6.dp))
                Text(
                    text = "Ver todos",
                    modifier = Modifier.drawBehind {
                        val y = size.height + 1.dp.toPx()
                        drawLine(
                            color = Color.White.copy(alpha = 0.4f),
                            start = Offset(0f, y),
                            end = Offset(size.width, y),
                            strokeWidth = 0.75.dp.toPx(),
                        )
                    },
                    color = Tenue,
                    fontSize = 12.sp,
                    fontWeight = FontWeight.Normal,
                )
            }
        }
    }
}

@Composable
private fun CajaMod(
    estado: EstadoPaso1,
    abrirSelector: (Boolean) -> Unit,
) {
    val leyendo = estado is EstadoPaso1.Leyendo
    Box(
        modifier = Modifier
            .fillMaxWidth()
            .height(ALTO_CAJA)
            .marcoFino(fuerte = true)
            .clickable(enabled = !leyendo) { abrirSelector(false) }
            .padding(horizontal = 18.dp),
        contentAlignment = Alignment.CenterStart,
    ) {
        AnimatedContent(
            targetState = estado,
            transitionSpec = {
                fadeIn(tween(400, delayMillis = 100)) togetherWith fadeOut(tween(200))
            },
            contentKey = { it::class },
        ) { e ->
            when (e) {
                EstadoPaso1.Vacio -> {
                    Row(verticalAlignment = Alignment.CenterVertically) {
                        IconoMas()
                        Spacer(Modifier.width(18.dp))
                        Column(Modifier.weight(1f)) {
                            Text(
                                text = "Pulsa y elige tu mod",
                                color = Color.White,
                                fontSize = 19.sp,
                                fontWeight = FontWeight.Light,
                            )
                            Spacer(Modifier.height(5.dp))
                            Etiqueta("mcpack · mcaddon · mcworld", color = Tenue)
                        }
                        FlechaFina(color = Color.White.copy(alpha = 0.7f))
                    }
                }
                is EstadoPaso1.Leyendo -> {
                    Row(verticalAlignment = Alignment.CenterVertically) {
                        CircularProgressIndicator(
                            modifier = Modifier.size(44.dp),
                            color = Color.White,
                            strokeWidth = 0.8.dp,
                            trackColor = Color.White.copy(alpha = 0.12f),
                        )
                        Spacer(Modifier.width(18.dp))
                        Column {
                            Etiqueta("Recibiendo")
                            Text(
                                text = e.nombreArchivo,
                                color = Tenue,
                                fontSize = 15.sp,
                                fontWeight = FontWeight.Light,
                                maxLines = 1,
                                overflow = TextOverflow.Ellipsis,
                            )
                        }
                    }
                }
                is EstadoPaso1.Recibido -> ModRecibidoContenido(e.mod)
                is EstadoPaso1.Fallo -> {
                    Column {
                        Etiqueta("No se pudo leer")
                        Spacer(Modifier.height(4.dp))
                        Text(
                            text = e.mensaje,
                            color = Color.White,
                            fontSize = 14.sp,
                            fontWeight = FontWeight.Light,
                            maxLines = 2,
                            overflow = TextOverflow.Ellipsis,
                        )
                        Spacer(Modifier.height(4.dp))
                        Text(
                            text = "Toca para elegir otro archivo",
                            color = Tenue,
                            fontSize = 12.sp,
                            fontWeight = FontWeight.Light,
                        )
                    }
                }
            }
        }
    }
}

@Composable
fun IconoMas() {
    val latido by rememberInfiniteTransition("latido").animateFloat(
        initialValue = 0f,
        targetValue = 1f,
        animationSpec = infiniteRepeatable(
            animation = tween(2200, easing = LinearOutSlowInEasing),
        ),
        label = "l",
    )
    Canvas(Modifier.size(48.dp)) {
        val r = size.minDimension / 2f
        val pelo = 1.dp.toPx()
        drawCircle(
            color = Color.White.copy(alpha = 0.35f * (1f - latido)),
            radius = r * (0.7f + 0.3f * latido),
            style = Stroke(pelo),
        )
        drawCircle(
            color = Color.White.copy(alpha = 0.85f),
            radius = r * 0.7f - pelo,
            style = Stroke(pelo),
        )
        val c = center
        val l = r * 0.26f
        val w = 1.2.dp.toPx()
        drawLine(Color.White, Offset(c.x - l, c.y), Offset(c.x + l, c.y), w, cap = StrokeCap.Round)
        drawLine(Color.White, Offset(c.x, c.y - l), Offset(c.x, c.y + l), w, cap = StrokeCap.Round)
    }
}

@OptIn(ExperimentalResourceApi::class)
@Composable
fun ModRecibidoContenido(mod: ModRecibido) {
    val portada = remember(mod.portadaPng) {
        mod.portadaPng?.let { runCatching { it.decodeToImageBitmap() }.getOrNull() }
    }
    Row(verticalAlignment = Alignment.CenterVertically) {
        Box(
            modifier = Modifier
                .size(56.dp)
                .background(Color.Black.copy(alpha = 0.5f))
                .border(0.75.dp, Color.White.copy(alpha = 0.6f))
                .padding(3.dp),
            contentAlignment = Alignment.Center,
        ) {
            if (portada != null) {
                Image(
                    bitmap = portada,
                    contentDescription = null,
                    modifier = Modifier.fillMaxSize(),
                    contentScale = ContentScale.Crop,
                )
            } else {
                Text(
                    text = mod.extension.uppercase(),
                    color = Tenue,
                    fontSize = 11.sp,
                )
            }
        }
        Spacer(Modifier.width(18.dp))
        Column(Modifier.weight(1f)) {
            Etiqueta("✓  Recibido", color = Color.White)
            Text(
                text = mod.titulo,
                color = Color.White,
                fontSize = 17.sp,
                fontWeight = FontWeight.Normal,
                lineHeight = 21.sp,
                maxLines = 1,
                overflow = TextOverflow.Ellipsis,
            )
            val tipos = mod.tipos.map(::nombreTipo).distinct().joinToString(" + ").ifEmpty { null }
            val detalle = listOfNotNull(
                mod.version?.let { "v$it" },
                tipos,
                tamanoLegible(mod.tamanoBytes),
            ).joinToString("  ·  ")
            Text(
                text = detalle,
                color = Tenue,
                fontSize = 12.sp,
                fontWeight = FontWeight.Light,
                lineHeight = 16.sp,
                maxLines = 1,
                overflow = TextOverflow.Ellipsis,
            )
            Text(
                text = "${mod.nombreArchivo}  ·  toca para cambiarlo",
                color = Color.White.copy(alpha = 0.45f),
                fontSize = 11.sp,
                fontWeight = FontWeight.Light,
                lineHeight = 14.sp,
                maxLines = 1,
                overflow = TextOverflow.Ellipsis,
            )
        }
    }
}
