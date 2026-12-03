package com.appminecraft.instalador.ui

import androidx.compose.animation.core.LinearEasing
import androidx.compose.animation.core.RepeatMode
import androidx.compose.animation.core.animateFloat
import androidx.compose.animation.core.infiniteRepeatable
import androidx.compose.animation.core.rememberInfiniteTransition
import androidx.compose.animation.core.tween
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.layout.aspectRatio
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clipToBounds
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.ColorFilter
import androidx.compose.ui.graphics.ImageBitmap
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.drawscope.DrawScope
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.graphics.drawscope.withTransform
import androidx.compose.ui.text.TextMeasurer
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.drawText
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.rememberTextMeasurer
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.Constraints
import androidx.compose.ui.unit.Density
import androidx.compose.ui.unit.TextUnit
import androidx.compose.ui.unit.sp
import com.appminecraft.instalador.res.Res
import com.appminecraft.instalador.res.mano_realista
import org.jetbrains.compose.resources.imageResource
import kotlin.math.cos
import kotlin.math.min

private const val DURACION_MS = 7200
private const val VW = 320f
private const val VH = 180f
private const val PUNTA_X = 0.035f
private const val PUNTA_Y = 0.03f

private const val CX = 60f
private const val CY = 58f
private const val CW = 200f
private const val CH = 56f

private const val HOJA_Y = 22f
private const val TILE_W = 64f
private const val TILE_H = 78f
private const val TILE_Y = 58f
private val TILES_X = floatArrayOf(16f, 90f, 164f, 238f)
private const val ELEGIDO = 1
private val ARCHIVOS = listOf(
    "Texturas_HD.mcpack" to "1.2 MB",
    "Mi_mod.mcaddon" to "8.7 MB",
    "Mundo_Isla.mcworld" to "24 MB",
    "Skins.mcpack" to "310 kB",
)

private class Texto(
    val medidor: TextMeasurer,
    val fuente: FontFamily,
) {
    fun DrawScope.escribir(
        s: String,
        x: Float,
        y: Float,
        tam: TextUnit,
        alfa: Float = 1f,
        peso: FontWeight = FontWeight.Normal,
        ancho: Float? = null,
        color: Color = Color.White,
    ) {
        if (alfa <= 0.01f) return
        val r = medidor.measure(
            text = s,
            style = TextStyle(
                color = color.copy(alpha = color.alpha * alfa),
                fontSize = tam,
                fontWeight = peso,
                fontFamily = fuente,
            ),
            overflow = TextOverflow.Ellipsis,
            maxLines = 1,
            constraints = if (ancho != null) {
                Constraints(maxWidth = ancho.toInt().coerceAtLeast(1))
            } else {
                Constraints()
            },
            density = Density(1f),
        )
        drawText(r, topLeft = Offset(x, y))
    }
}

@Composable
fun TutorialDedo(modifier: Modifier = Modifier) {
    val mano = imageResource(Res.drawable.mano_realista)
    val medidor = rememberTextMeasurer()
    val fuente = fuenteOutfit()
    val t by rememberInfiniteTransition("tutorial").animateFloat(
        initialValue = 0f,
        targetValue = 1f,
        animationSpec = infiniteRepeatable(
            animation = tween(DURACION_MS, easing = LinearEasing),
            repeatMode = RepeatMode.Restart,
        ),
        label = "t",
    )

    Canvas(
        modifier = modifier
            .fillMaxWidth()
            .aspectRatio(16f / 9f)
            .clipToBounds(),
    ) {
        escena(t, mano, Texto(medidor, fuente))
    }
}

private fun suave(x: Float): Float {
    val c = x.coerceIn(0f, 1f)
    return c * c * (3f - 2f * c)
}

private fun tramo(t: Float, a: Float, b: Float): Float = suave((t - a) / (b - a))

private fun DrawScope.escena(t: Float, mano: ImageBitmap, tx: Texto) {
    val k = min(size.width / VW, size.height / VH)
    val ox = (size.width - VW * k) / 2f
    val oy = (size.height - VH * k) / 2f

    drawRect(Color(0xFF050608))
    drawRect(
        Brush.radialGradient(
            colors = listOf(Color.White.copy(alpha = 0.07f), Color.Transparent),
            center = Offset(size.width * 0.8f, size.height * 0.1f),
            radius = size.width * 0.8f,
        ),
    )

    withTransform({
        translate(ox, oy)
        scale(k, k, pivot = Offset.Zero)
    }) {
        val e1Entra = tramo(t, 0.0f, 0.1f)
        val e1Baja = tramo(t, 0.11f, 0.145f)
        val e1Sube = tramo(t, 0.17f, 0.205f)
        val e1Sale = tramo(t, 0.21f, 0.29f)
        val e1Toque = t - 0.145f

        val hoja = tramo(t, 0.2f, 0.27f) * (1f - tramo(t, 0.6f, 0.67f))
        val e2Entra = tramo(t, 0.3f, 0.4f)
        val e2Baja = tramo(t, 0.41f, 0.445f)
        val e2Sube = tramo(t, 0.47f, 0.505f)
        val e2Sale = tramo(t, 0.52f, 0.61f)
        val e2Toque = t - 0.445f

        val marcado = tramo(t, 0.445f, 0.47f)
        val recibido = tramo(t, 0.64f, 0.72f) * (1f - tramo(t, 0.93f, 0.99f))
        val presion1 = e1Baja * (1f - e1Sube)

        val pulso = if (t in 0.64f..0.8f) {
            cos(((t - 0.72f) / 0.08f) * 1.5707964f).coerceAtLeast(0f)
        } else {
            0f
        }

        cuadroApp(tx, presion1, recibido, pulso)
        onda(Offset(228f, 92.72f), e1Toque)

        if (hoja > 0.001f) {
            descargas(tx, hoja, marcado, e2Baja * (1f - e2Sube))
        }
        if (hoja > 0.5f) {
            onda(Offset(TILES_X[ELEGIDO] + 32f, 90.76f), e2Toque)
        }

        if (t < 0.3f) {
            manoEn(mano, Offset(228f, 92.72f), e1Entra, e1Baja * (1f - e1Sube), e1Sale)
        } else if (t < 0.62f) {
            manoEn(mano, Offset(TILES_X[ELEGIDO] + 32f, 90.76f), e2Entra, e2Baja * (1f - e2Sube), e2Sale)
        }
    }

    drawRect(
        Brush.radialGradient(
            0.6f to Color.Transparent,
            1.0f to Color.Black.copy(alpha = 0.55f),
            center = center,
            radius = size.maxDimension * 0.62f,
        ),
    )
}

private fun DrawScope.cuadroApp(
    tx: Texto,
    presion: Float,
    recibido: Float,
    pulso: Float,
) {
    val esc = 1f - PUNTA_Y * presion
    withTransform({
        scale(esc, esc, pivot = Offset(160f, 86f))
    }) {
        drawRect(
            color = Color.Black.copy(alpha = 0.7f),
            topLeft = Offset(CX, CY),
            size = Size(CW, CH),
        )
        drawRect(
            brush = Brush.verticalGradient(
                colors = listOf(
                    Color.White.copy(alpha = 0.1f + 0.18f * presion + 0.15f * pulso),
                    Color.Transparent,
                ),
                startY = CY,
                endY = CY + CH,
            ),
            topLeft = Offset(CX, CY),
            size = Size(CW, CH),
        )
        drawRect(
            color = Color.White,
            topLeft = Offset(CX, CY),
            size = Size(CW, CH),
            style = Stroke(1.1f + 0.8f * pulso),
        )

        val vacio = 1f - recibido
        if (vacio > 0.01f) {
            drawRect(
                color = Color.White.copy(alpha = vacio * 0.6f),
                topLeft = Offset(72f, 70f),
                size = Size(32f, 32f),
                style = Stroke(0.8f),
            )
            drawLine(
                color = Color.White.copy(alpha = vacio),
                start = Offset(72f + 10f, 70f + 16f),
                end = Offset(72f + 22f, 70f + 16f),
                strokeWidth = 1.1f,
            )
            drawLine(
                color = Color.White.copy(alpha = vacio),
                start = Offset(72f + 16f, 70f + 10f),
                end = Offset(72f + 16f, 70f + 22f),
                strokeWidth = 1.1f,
            )
            with(tx) {
                escribir("Pulsa y elige tu mod", 116f, 72f, 13.sp, alfa = vacio)
                escribir("Archivos .mcpack", 116f, 90f, 8.5.sp, alfa = vacio * 0.6f, peso = FontWeight.Light)
            }
        }

        if (recibido > 0.01f) {
            drawRect(
                color = Color.Black.copy(alpha = recibido),
                topLeft = Offset(72f, 70f),
                size = Size(32f, 32f),
            )
            drawRect(
                color = Color.White.copy(alpha = recibido * 0.6f),
                topLeft = Offset(72f, 70f),
                size = Size(32f, 32f),
                style = Stroke(0.8f),
            )
            cubo(Offset(72f + 16f, 70f + 16f), 9f, recibido)
            with(tx) {
                escribir("✓  Recibido", 116f, 66f, 7.sp, alfa = recibido, peso = FontWeight.Medium)
                escribir("Mi mod", 116f, 77f, 13.sp, alfa = recibido)
                escribir(
                    "v1.0.0  ·  Comportamiento + Texturas",
                    116f,
                    95f,
                    7.sp,
                    alfa = recibido * 0.6f,
                    peso = FontWeight.Light,
                )
            }
        }
    }
}

private fun DrawScope.cubo(c: Offset, r: Float, alfa: Float) {
    val top = Path().apply {
        moveTo(c.x, c.y - r)
        lineTo(c.x + r, c.y - r / 2f)
        lineTo(c.x, c.y)
        lineTo(c.x - r, c.y - r / 2f)
        close()
    }
    val izq = Path().apply {
        moveTo(c.x - r, c.y - r / 2f)
        lineTo(c.x, c.y)
        lineTo(c.x, c.y + r)
        lineTo(c.x - r, c.y + r / 2f)
        close()
    }
    val der = Path().apply {
        moveTo(c.x + r, c.y - r / 2f)
        lineTo(c.x, c.y)
        lineTo(c.x, c.y + r)
        lineTo(c.x + r, c.y + r / 2f)
        close()
    }
    drawPath(top, Color.White.copy(alpha = alfa * 0.85f))
    drawPath(izq, Color.White.copy(alpha = alfa * 0.45f))
    drawPath(der, Color.White.copy(alpha = alfa * 0.25f))
}

private fun DrawScope.descargas(
    tx: Texto,
    hoja: Float,
    marcado: Float,
    presion: Float,
) {
    val dy = (1f - hoja) * 168f
    withTransform({
        translate(0f, dy)
    }) {
        drawRect(
            color = Color.Black.copy(alpha = hoja * 0.5f),
            topLeft = Offset(0f, -dy),
            size = Size(VW, 200f),
        )
        drawRect(
            color = Color(0xFF15171B),
            topLeft = Offset(0f, HOJA_Y),
            size = Size(VW, VH),
        )
        drawLine(
            color = Color.White.copy(alpha = 0.25f),
            start = Offset(0f, HOJA_Y),
            end = Offset(VW, HOJA_Y),
            strokeWidth = 0.6f,
        )
        for (i in 0 until 3) {
            val y = i * 4f + 34f
            drawLine(
                color = Color.White.copy(alpha = 0.8f),
                start = Offset(16f, y),
                end = Offset(26f, y),
                strokeWidth = 0.9f,
            )
        }
        with(tx) {
            escribir("Descargas", 36f, 29f, 13.sp)
            escribir("Solo archivos de Minecraft", 196f, 33f, 7.sp, alfa = 0.55f, peso = FontWeight.Light)
        }

        ARCHIVOS.forEachIndexed { idx, (nombre, peso) ->
            val x = TILES_X[idx]
            val sel = idx == ELEGIDO
            val esc = if (sel) 1f - presion * 0.04f else 1f
            withTransform({
                scale(esc, esc, pivot = Offset(x + 32f, 97f))
            }) {
                drawRect(
                    color = Color.White.copy(alpha = if (sel) 0.05f + 0.1f * marcado else 0.04f),
                    topLeft = Offset(x, TILE_Y),
                    size = Size(TILE_W, TILE_H),
                )
                val bordeColor = if (sel && marcado > 0.5f) {
                    Color(0xFFB8C7FF)
                } else {
                    Color.White.copy(alpha = 0.25f)
                }
                drawRect(
                    color = bordeColor,
                    topLeft = Offset(x, TILE_Y),
                    size = Size(TILE_W, TILE_H),
                    style = Stroke(if (sel && marcado > 0.5f) 1.2f else 0.6f),
                )

                val fx = x + 32f
                val doc = Path().apply {
                    moveTo(fx - 10f, 84f - 13f)
                    lineTo(fx + 4f, 84f - 13f)
                    lineTo(fx + 10f, 84f - 7f)
                    lineTo(fx + 10f, 84f + 13f)
                    lineTo(fx - 10f, 84f + 13f)
                    close()
                }
                drawPath(doc, Color.White.copy(alpha = 0.18f))
                drawPath(doc, Color.White.copy(alpha = 0.6f), style = Stroke(0.7f))
                cubo(Offset(fx, 86f), 5f, 1f)

                with(tx) {
                    escribir(nombre, x + 4f, 108f, 6.5.sp, alfa = 0.95f, ancho = CH)
                    escribir(peso, x + 4f, 119f, 6.sp, alfa = 0.5f, peso = FontWeight.Light)
                }

                if (sel && marcado > 0.01f) {
                    drawCircle(
                        color = Color(0xFFB8C7FF).copy(alpha = marcado),
                        radius = 6f,
                        center = Offset(x + 10f, 68f),
                    )
                    drawLine(
                        color = Color.Black.copy(alpha = marcado),
                        start = Offset(x + 7.3f, 68.2f),
                        end = Offset(x + 9.3f, 70.2f),
                        strokeWidth = 1.2f,
                    )
                    drawLine(
                        color = Color.Black.copy(alpha = marcado),
                        start = Offset(x + 9.3f, 70.2f),
                        end = Offset(x + 13f, 66f),
                        strokeWidth = 1.2f,
                    )
                }
            }
        }
    }
}

private fun DrawScope.onda(p: Offset, tiempo: Float) {
    if (tiempo <= 0f || tiempo >= 0.14f) return
    val f = tiempo / 0.14f
    drawCircle(
        color = Color.White.copy(alpha = (1f - f) * 0.55f),
        radius = suave(f) * 30f + 4f,
        center = p,
        style = Stroke(1.2f),
    )
    drawCircle(
        color = Color.White.copy(alpha = (1f - f) * 0.18f),
        radius = suave(f) * 12f + 3f,
        center = p,
    )
}

private fun DrawScope.manoEn(
    mano: ImageBitmap,
    punto: Offset,
    entra: Float,
    presion: Float,
    sale: Float,
) {
    val alfa = entra * (1f - sale)
    if (alfa <= 0.001f) return
    val ancho = mano.width * 170f / mano.height
    val llegada = 1f - entra
    val dx = (llegada + sale) * 150f + (1f - presion) * 8f * (1f - llegada) * (1f - sale)
    val dy = (llegada + sale) * 120f + (1f - presion) * 6f * (1f - llegada) * (1f - sale)
    val escala = 1f + (1f - presion) * 0.05f
    val izq = punto.x + dx - ancho * escala * PUNTA_X
    val arr = punto.y + dy - 170f * escala * PUNTA_Y
    val sep = 4f + (1f - presion) * 10f

    for (i in 0 until 3) {
        val o = (0.6f + i * 0.4f) * sep
        imagen(
            img = mano,
            x = izq + o,
            y = arr + 1.2f * o,
            w = ancho * escala,
            h = 170f * escala,
            alpha = alfa * 0.12f,
            filtro = ColorFilter.tint(Color.Black),
        )
    }
    imagen(
        img = mano,
        x = izq,
        y = arr,
        w = ancho * escala,
        h = 170f * escala,
        alpha = alfa,
        filtro = null,
    )
}

private fun DrawScope.imagen(
    img: ImageBitmap,
    x: Float,
    y: Float,
    w: Float,
    h: Float,
    alpha: Float,
    filtro: ColorFilter?,
) {
    withTransform({
        translate(x, y)
        scale(w / img.width, h / img.height, pivot = Offset.Zero)
    }) {
        drawImage(
            image = img,
            alpha = alpha,
            colorFilter = filtro,
        )
    }
}
