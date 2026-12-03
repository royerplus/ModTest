package com.appminecraft.instalador.ui

import androidx.compose.animation.AnimatedContent
import androidx.compose.animation.animateColorAsState
import androidx.compose.animation.core.Animatable
import androidx.compose.animation.core.FastOutSlowInEasing
import androidx.compose.animation.core.LinearEasing
import androidx.compose.animation.core.RepeatMode
import androidx.compose.animation.core.animateFloat
import androidx.compose.animation.core.animateFloatAsState
import androidx.compose.animation.core.infiniteRepeatable
import androidx.compose.animation.core.rememberInfiniteTransition
import androidx.compose.animation.core.tween
import androidx.compose.animation.fadeIn
import androidx.compose.animation.fadeOut
import androidx.compose.animation.togetherWith
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.interaction.MutableInteractionSource
import androidx.compose.foundation.interaction.collectIsPressedAsState
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.BoxWithConstraints
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ColumnScope
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.WindowInsets
import androidx.compose.foundation.layout.fillMaxHeight
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.offset
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.safeDrawing
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.layout.windowInsetsPadding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.compositionLocalOf
import androidx.compose.runtime.getValue
import androidx.compose.runtime.remember
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.alpha
import androidx.compose.ui.draw.drawWithContent
import androidx.compose.ui.draw.scale
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.PathMeasure
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.StrokeJoin
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import kotlinx.coroutines.delay

val Borde = Color.White.copy(alpha = 0.14f)
val Tenue = Color.White.copy(alpha = 0.65f)
val MuyTenue = Color.White.copy(alpha = 0.45f)
val Linea = Color.White.copy(alpha = 0.18f)

private val NOMBRES_PASOS = listOf("Elige", "Revisa", "Instala", "Juega")

val LocalCabe = compositionLocalOf { true }

@Composable
fun Marco(
    paso: Int,
    titulo: String = "Sigue los pasos para instalar tu mod",
    contenido: @Composable () -> Unit,
) {
    Box(Modifier.fillMaxSize()) {
        Fondo()
        BoxWithConstraints(
            Modifier
                .fillMaxSize()
                .windowInsetsPadding(WindowInsets.safeDrawing),
        ) {
            val cabe = maxHeight >= 720.dp
            Column(
                modifier = Modifier
                    .fillMaxSize()
                    .then(if (cabe) Modifier else Modifier.verticalScroll(rememberScrollState()))
                    .padding(horizontal = 20.dp, vertical = 20.dp),
                horizontalAlignment = Alignment.CenterHorizontally,
            ) {
                Column(
                    modifier = Modifier
                        .widthIn(max = 460.dp)
                        .fillMaxWidth()
                        .then(if (cabe) Modifier.weight(1f) else Modifier),
                ) {
                    Text(
                        text = "Instalador de \"mods\" Bedrock",
                        color = Tenue,
                        fontSize = 13.sp,
                        fontWeight = FontWeight.Light,
                        letterSpacing = 2.sp,
                    )
                    Spacer(Modifier.height(10.dp))
                    AnimatedContent(
                        targetState = titulo,
                        transitionSpec = {
                            fadeIn(tween(500, delayMillis = 150)) togetherWith fadeOut(tween(250))
                        },
                    ) { t ->
                        Text(
                            text = t,
                            color = Color.White,
                            fontSize = 34.sp,
                            fontWeight = FontWeight.ExtraLight,
                            lineHeight = 40.sp,
                            minLines = 2,
                        )
                    }
                    Spacer(Modifier.height(18.dp))
                    BarraPasos(paso)
                    Spacer(Modifier.height(22.dp))
                    CompositionLocalProvider(LocalCabe provides cabe) {
                        Box(
                            Modifier
                                .fillMaxWidth()
                                .then(if (cabe) Modifier.weight(1f) else Modifier),
                        ) {
                            contenido()
                        }
                    }
                }
            }
        }
    }
}

@Composable
fun Contenido(contenido: @Composable ColumnScope.() -> Unit) {
    val cabe = LocalCabe.current
    Column(
        modifier = if (cabe) Modifier.fillMaxSize() else Modifier.fillMaxWidth(),
        content = contenido,
    )
}

@Composable
fun ColumnScope.Empuje(minimo: Dp = 14.dp) {
    Spacer(Modifier.height(minimo))
    if (LocalCabe.current) {
        Spacer(Modifier.weight(1f))
    }
}

@Composable
fun BarraPasos(paso: Int) {
    val posicion by animateFloatAsState(
        targetValue = (paso - 1).toFloat(),
        animationSpec = tween(700, easing = FastOutSlowInEasing),
    )
    Column(Modifier.fillMaxWidth()) {
        BoxWithConstraints(
            Modifier
                .fillMaxWidth()
                .height(2.dp),
        ) {
            val hueco = 8.dp
            val anchoSeg = (maxWidth - hueco * 3) / 4
            Row(
                modifier = Modifier
                    .fillMaxWidth()
                    .align(Alignment.Center),
                horizontalArrangement = Arrangement.spacedBy(hueco),
            ) {
                for (i in 0 until 4) {
                    val c by animateColorAsState(
                        targetValue = if (i + 1 < paso) Color.White.copy(alpha = 0.55f) else Linea,
                        animationSpec = tween(600),
                    )
                    Box(
                        Modifier
                            .weight(1f)
                            .height(1.dp)
                            .background(c),
                    )
                }
            }
            Box(
                Modifier
                    .offset(x = (anchoSeg + hueco) * posicion)
                    .width(anchoSeg)
                    .height(2.dp)
                    .background(Color.White),
            )
        }
        Spacer(Modifier.height(7.dp))
        Row(
            modifier = Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.spacedBy(8.dp),
        ) {
            NOMBRES_PASOS.forEachIndexed { idx, nombre ->
                val num = idx + 1
                val colorObjetivo = when {
                    num < paso -> Color.White.copy(alpha = 0.7f)
                    num == paso -> Color.White
                    else -> Color.White.copy(alpha = 0.25f)
                }
                val color by animateColorAsState(
                    targetValue = colorObjetivo,
                    animationSpec = tween(500),
                )
                val prefijo = if (num < paso) "✓  " else "$num  "
                Text(
                    text = prefijo + nombre,
                    modifier = Modifier.weight(1f),
                    color = color,
                    fontSize = 11.sp,
                    fontWeight = if (num == paso) FontWeight.Normal else FontWeight.Light,
                    letterSpacing = 1.sp,
                )
            }
        }
    }
}

@Composable
fun EncabezadoPaso(
    numero: Int,
    titulo: String,
    explicacion: String? = null,
) {
    Row(verticalAlignment = Alignment.CenterVertically) {
        Box(
            modifier = Modifier
                .size(26.dp)
                .border(1.dp, Color.White, CircleShape),
            contentAlignment = Alignment.Center,
        ) {
            Text(
                text = numero.toString(),
                color = Color.White,
                fontSize = 13.sp,
                fontWeight = FontWeight.Normal,
            )
        }
        Spacer(Modifier.width(12.dp))
        Text(
            text = titulo,
            color = Color.White,
            fontSize = 19.sp,
            fontWeight = FontWeight.Normal,
        )
    }
    if (explicacion != null) {
        Spacer(Modifier.height(6.dp))
        Text(
            text = explicacion,
            color = Tenue,
            fontSize = 14.sp,
            fontWeight = FontWeight.Light,
            lineHeight = 20.sp,
        )
    }
}

@Composable
fun Etiqueta(
    texto: String,
    modifier: Modifier = Modifier,
    color: Color = MuyTenue,
) {
    Text(
        text = texto.uppercase(),
        modifier = modifier,
        color = color,
        fontSize = 10.sp,
        fontWeight = FontWeight.Normal,
        letterSpacing = 2.5.sp,
    )
}

fun Modifier.marcoFino(
    fuerte: Boolean = false,
    fondo: Boolean = true,
): Modifier {
    val capaFondo = if (fondo) {
        Modifier
            .background(Color.Black.copy(alpha = 0.58f))
            .background(
                Brush.verticalGradient(
                    0.0f to Color.White.copy(alpha = if (fuerte) 0.08f else 0.05f),
                    0.6f to Color.Transparent,
                ),
            )
    } else {
        Modifier
    }
    return this.then(capaFondo).drawWithContent {
        drawContent()
        val pelo = 0.75.dp.toPx()
        drawRect(
            color = Color.White.copy(alpha = if (fuerte) 0.42f else 0.2f),
            topLeft = Offset(pelo / 2f, pelo / 2f),
            size = size.copy(width = size.width - pelo, height = size.height - pelo),
            style = Stroke(pelo),
        )
        val l = 12.dp.toPx()
        val g = (if (fuerte) 1.5f else 1.2f).dp.toPx()
        val c = Color.White.copy(alpha = if (fuerte) 1.0f else 0.75f)
        val w = size.width
        val h = size.height
        val m = g / 2f
        // Esquina superior izquierda
        drawLine(c, Offset(m, m), Offset(l, m), g)
        drawLine(c, Offset(m, m), Offset(m, l), g)
        // Esquina superior derecha
        drawLine(c, Offset(w - m, m), Offset(w - l, m), g)
        drawLine(c, Offset(w - m, m), Offset(w - m, l), g)
        // Esquina inferior izquierda
        drawLine(c, Offset(m, h - m), Offset(l, h - m), g)
        drawLine(c, Offset(m, h - m), Offset(m, h - l), g)
        // Esquina inferior derecha
        drawLine(c, Offset(w - m, h - m), Offset(w - l, h - m), g)
        drawLine(c, Offset(w - m, h - m), Offset(w - m, h - l), g)
    }
}

fun Modifier.vidrio(fuerte: Boolean = false): Modifier = marcoFino(fuerte = fuerte)

@Composable
fun BotonPrincipal(
    texto: String,
    habilitado: Boolean = true,
    relleno: Boolean = false,
    modifier: Modifier = Modifier.fillMaxWidth(),
    alPulsar: () -> Unit,
) {
    val flecha = texto.trimEnd().endsWith("→")
    val limpio = texto.replace("→", "").trim()

    val fuente = remember { MutableInteractionSource() }
    val pulsado by fuente.collectIsPressedAsState()
    val escala by animateFloatAsState(
        targetValue = if (pulsado) 0.97f else 1.0f,
        animationSpec = tween(120),
    )

    val fondoObj = when {
        !habilitado -> Color.Transparent
        relleno -> Color.White
        else -> Color.Black.copy(alpha = 0.4f)
    }
    val fondo by animateColorAsState(fondoObj, tween(400))

    val tintaObj = when {
        habilitado -> if (relleno) Color.Black else Color.White
        else -> Color.White.copy(alpha = 0.32f)
    }
    val tinta by animateColorAsState(tintaObj, tween(400))

    val vaiven = rememberInfiniteTransition("flecha")
    val dx by vaiven.animateFloat(
        initialValue = 0f,
        targetValue = 1f,
        animationSpec = infiniteRepeatable(
            animation = tween(900, easing = FastOutSlowInEasing),
            repeatMode = RepeatMode.Reverse,
        ),
        label = "dx",
    )
    val brillo by vaiven.animateFloat(
        initialValue = -0.4f,
        targetValue = 1.6f,
        animationSpec = infiniteRepeatable(
            animation = tween(3200, easing = LinearEasing),
        ),
        label = "brillo",
    )

    val decoracion = when {
        relleno && habilitado -> Modifier.drawWithContent {
            drawContent()
            val x = size.width * brillo
            drawRect(
                Brush.linearGradient(
                    0f to Color.Transparent,
                    0.5f to Color.Black.copy(alpha = 0.07f),
                    1f to Color.Transparent,
                    start = Offset(x - 80.dp.toPx(), 0f),
                    end = Offset(x, size.height),
                ),
            )
        }
        habilitado -> Modifier.marcoFino(fuerte = true, fondo = false)
        else -> Modifier.border(0.75.dp, Color.White.copy(alpha = 0.22f))
    }

    Box(
        modifier = modifier
            .height(52.dp)
            .scale(escala)
            .background(fondo)
            .then(decoracion)
            .clickable(
                interactionSource = fuente,
                indication = null,
                enabled = habilitado,
                onClick = alPulsar,
            ),
        contentAlignment = Alignment.Center,
    ) {
        Row(verticalAlignment = Alignment.CenterVertically) {
            Text(
                text = limpio.uppercase(),
                color = tinta,
                fontSize = 13.sp,
                fontWeight = if (relleno) FontWeight.Medium else FontWeight.Normal,
                letterSpacing = 2.8.sp,
            )
            if (flecha) {
                Spacer(Modifier.width(14.dp))
                FlechaFina(
                    color = tinta,
                    modifier = Modifier.offset(x = if (habilitado) (4f * dx).dp else 0.dp),
                )
            }
        }
    }
}

@Composable
fun FlechaFina(
    color: Color,
    modifier: Modifier = Modifier,
    haciaAtras: Boolean = false,
) {
    Canvas(modifier.size(22.dp, 10.dp)) {
        val w = 1.2.dp.toPx()
        val y = size.height / 2f
        val (a, b) = if (haciaAtras) size.width to 0f else 0f to size.width
        val s = if (haciaAtras) 1 else -1
        drawLine(color, Offset(a, y), Offset(b, y), w, cap = StrokeCap.Round)
        drawLine(color, Offset(b, y), Offset(b + s * 5.dp.toPx(), y - 4.dp.toPx()), w, cap = StrokeCap.Round)
        drawLine(color, Offset(b, y), Offset(b + s * 5.dp.toPx(), y + 4.dp.toPx()), w, cap = StrokeCap.Round)
    }
}

@Composable
fun BotonAtras(alPulsar: () -> Unit) {
    Box(
        modifier = Modifier
            .size(52.dp)
            .background(Color.Black.copy(alpha = 0.4f))
            .marcoFino(fondo = false)
            .clickable(onClick = alPulsar),
        contentAlignment = Alignment.Center,
    ) {
        FlechaFina(color = Color.White, haciaAtras = true)
    }
}

@Composable
fun BotonTexto(texto: String, alPulsar: () -> Unit) {
    Text(
        text = texto.uppercase(),
        modifier = Modifier
            .fillMaxWidth()
            .clickable(onClick = alPulsar)
            .padding(vertical = 12.dp),
        color = Tenue,
        fontSize = 11.sp,
        fontWeight = FontWeight.Normal,
        letterSpacing = 2.sp,
        textAlign = TextAlign.Center,
    )
}

@Composable
fun MarcaTrazo(
    ok: Boolean?,
    tam: Dp = 22.dp,
    retardo: Int = 0,
    grosor: Dp = 1.dp,
) {
    val p = remember { Animatable(0f) }
    LaunchedEffect(ok) {
        p.snapTo(0f)
        delay(retardo.toLong())
        p.animateTo(1f, tween(800, easing = FastOutSlowInEasing))
    }
    Box(
        modifier = Modifier.size(tam),
        contentAlignment = Alignment.Center,
    ) {
        Canvas(Modifier.fillMaxSize()) {
            val g = grosor.toPx()
            val circ = (p.value / 0.55f).coerceAtMost(1f)
            drawArc(
                color = Color.White.copy(alpha = if (ok == false) 1.0f else 0.75f),
                startAngle = -90f,
                sweepAngle = circ * 360f,
                useCenter = false,
                topLeft = Offset(g / 2f, g / 2f),
                size = size.copy(width = size.width - g, height = size.height - g),
                style = Stroke(g),
            )
            val t = ((p.value - 0.45f) / 0.55f).coerceIn(0f, 1f)
            if (t <= 0f || ok == null) return@Canvas

            val w = size.width
            val h = size.height
            val ruta = Path().apply {
                if (ok) {
                    moveTo(w * 0.3f, h * 0.52f)
                    lineTo(w * 0.44f, h * 0.66f)
                    lineTo(w * 0.71f, h * 0.36f)
                } else {
                    moveTo(w * 0.35f, h * 0.35f)
                    lineTo(w * 0.65f, h * 0.65f)
                    moveTo(w * 0.65f, h * 0.35f)
                    lineTo(w * 0.35f, h * 0.65f)
                }
            }
            val med = PathMeasure().apply { setPath(ruta, false) }
            val parcial = Path()
            if (ok) {
                med.getSegment(0f, med.length * t, parcial, true)
            } else {
                parcial.moveTo(w * 0.35f, h * 0.35f)
                parcial.lineTo((0.35f + t * 0.3f) * w, (0.35f + t * 0.3f) * h)
                parcial.moveTo(w * 0.65f, h * 0.35f)
                parcial.lineTo((0.65f - t * 0.3f) * w, (0.35f + t * 0.3f) * h)
            }
            drawPath(
                path = parcial,
                color = Color.White,
                style = Stroke(
                    width = g * 1.3f,
                    cap = StrokeCap.Round,
                    join = StrokeJoin.Round,
                ),
            )
        }
        if (ok == null) {
            Text(
                text = "?",
                modifier = Modifier.alpha(((p.value - 0.45f) / 0.55f).coerceIn(0f, 1f)),
                color = Color.White,
                fontSize = (tam.value * 0.5f).sp,
                fontWeight = FontWeight.Light,
            )
        }
    }
}

@Composable
fun Aparece(
    retardo: Int,
    contenido: @Composable () -> Unit,
) {
    val p = remember { Animatable(0f) }
    LaunchedEffect(Unit) {
        delay(retardo.toLong())
        p.animateTo(1f, tween(500, easing = FastOutSlowInEasing))
    }
    Box(
        Modifier
            .alpha(p.value)
            .offset(y = (10f * (1f - p.value)).dp),
    ) {
        contenido()
    }
}

@Composable
fun <T> Segmentos(
    opciones: List<T>,
    elegida: T,
    etiqueta: (T) -> String,
    alElegir: (T) -> Unit,
) {
    Row(
        modifier = Modifier
            .fillMaxWidth()
            .height(38.dp)
            .border(0.75.dp, Color.White.copy(alpha = 0.45f)),
    ) {
        opciones.forEachIndexed { idx, op ->
            val sel = op == elegida
            val fondo by animateColorAsState(
                targetValue = if (sel) Color.White else Color.Transparent,
                animationSpec = tween(300),
            )
            val tinta by animateColorAsState(
                targetValue = if (sel) Color.Black else Color.White.copy(alpha = 0.8f),
                animationSpec = tween(300),
            )
            if (idx > 0) {
                Box(
                    Modifier
                        .width(0.75.dp)
                        .fillMaxHeight()
                        .background(Color.White.copy(alpha = 0.3f)),
                )
            }
            Box(
                modifier = Modifier
                    .weight(1f)
                    .fillMaxHeight()
                    .background(fondo)
                    .clickable { alElegir(op) },
                contentAlignment = Alignment.Center,
            ) {
                Text(
                    text = etiqueta(op),
                    color = tinta,
                    fontSize = 12.sp,
                    fontWeight = if (sel) FontWeight.Medium else FontWeight.Light,
                    letterSpacing = 0.5.sp,
                    textAlign = TextAlign.Center,
                    maxLines = 1,
                )
            }
        }
    }
}

fun nombreTipo(t: String): String = when (t) {
    "behavior" -> "Comportamiento"
    "resource" -> "Texturas"
    "skin" -> "Skins"
    "world" -> "Mundo"
    "world_template" -> "Plantilla"
    else -> t
}

fun tamanoLegible(b: Long): String = when {
    b >= 1_048_576L -> "${(b * 10L / 1_048_576L) / 10.0}\u00A0MB"
    b >= 1024L -> "${b / 1024L}\u00A0KB"
    else -> "$b\u00A0B"
}

fun versionVisible(v: String): String {
    val p = v.split('.')
    val menor = p.getOrNull(1)?.toIntOrNull()
    return if (p.firstOrNull() == "1" && menor != null && menor >= 26) {
        p.drop(1).joinToString(".")
    } else {
        v
    }
}
