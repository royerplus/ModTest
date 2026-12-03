package com.appminecraft.instalador.ui

import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.BlurredEdgeTreatment
import androidx.compose.ui.draw.blur
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.ImageBitmap
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.drawscope.DrawScope
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.graphics.drawscope.rotate
import androidx.compose.ui.graphics.drawscope.translate
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.IntOffset
import androidx.compose.ui.unit.IntSize
import androidx.compose.ui.unit.dp
import com.appminecraft.instalador.res.Res
import com.appminecraft.instalador.res.gato_origami
import org.jetbrains.compose.resources.imageResource
import kotlin.math.hypot
import kotlin.math.max
import kotlin.math.min
import kotlin.random.Random

private data class Pose(
    val x: Float,
    val y: Float,
    val tam: Float,
    val giro: Float,
    val alfa: Float,
)

private val POSES = listOf(
    Pose(0.2f, 0.17f, 0.62f, -14f, 0.8f),
    Pose(0.8f, 0.8f, 0.7f, 12f, 0.75f),
    Pose(0.86f, 0.24f, 0.34f, 18f, 0.5f),
    Pose(0.15f, 0.76f, 0.36f, -10f, 0.5f),
    Pose(0.55f, 0.48f, 0.24f, 6f, 0.25f),
)

@Composable
fun FondoOrigami(
    modifier: Modifier = Modifier,
    desenfoque: Dp = 14.dp,
    semilla: Int = 7,
) {
    val gato = imageResource(Res.drawable.gato_origami)
    Box(
        modifier = modifier
            .fillMaxSize()
            .background(Color.Black),
    ) {
        Canvas(
            modifier = Modifier
                .fillMaxSize()
                .blur(desenfoque, BlurredEdgeTreatment.Rectangle),
        ) {
            facetas(semilla)
            gatos(gato)
        }
        Canvas(Modifier.fillMaxSize()) {
            velo()
        }
    }
}

private fun DrawScope.velo() {
    val radio = hypot(size.width.toDouble(), size.height.toDouble()).toFloat() / 2f
    drawRect(
        Brush.radialGradient(
            0f to Color.Black.copy(alpha = 0.1f),
            1f to Color.Black.copy(alpha = 0.5f),
            center = center,
            radius = radio,
        ),
    )
    drawRect(
        Brush.verticalGradient(
            0f to Color.Black.copy(alpha = 0.3f),
            0.4f to Color.Transparent,
            1f to Color.Black.copy(alpha = 0.3f),
        ),
    )
}

private fun DrawScope.facetas(semilla: Int) {
    val rnd = Random(semilla)
    val lado = min(size.width, size.height) / 5f
    val cols = (size.width / lado).toInt() + 2
    val filas = (size.height / lado).toInt() + 2
    val dx = size.width / (cols - 1)
    val dy = size.height / (filas - 1)

    val pts = Array(filas) { f ->
        Array(cols) { c ->
            val jx = if (c == 0 || c == cols - 1) 0f else (rnd.nextFloat() - 0.5f) * dx * 0.8f
            val jy = if (f == 0 || f == filas - 1) 0f else (rnd.nextFloat() - 0.5f) * dy * 0.8f
            Offset(c * dx + jx, f * dy + jy)
        }
    }

    val luz = Offset(size.width * 0.95f, size.height * 0.05f)
    val alcance = max(size.width, size.height) * 1.1f

    fun cara(a: Offset, b: Offset, c: Offset) {
        val centro = Offset((a.x + b.x + c.x) / 3f, (a.y + b.y + c.y) / 3f)
        val d = (centro - luz).getDistance() / alcance
        val base = (1f - d).coerceIn(0f, 1f) * 0.36f
        val tono = (0.04f + base + (rnd.nextFloat() - 0.5f) * 0.1f).coerceIn(0.02f, 0.45f)
        val p = Path().apply {
            moveTo(a.x, a.y)
            lineTo(b.x, b.y)
            lineTo(c.x, c.y)
            close()
        }
        drawPath(p, Color(tono, tono, tono))
        drawPath(p, Color.White.copy(alpha = 0.05f), style = Stroke(1.5f))
    }

    for (f in 0 until filas - 1) {
        for (c in 0 until cols - 1) {
            val a = pts[f][c]
            val b = pts[f][c + 1]
            val d = pts[f + 1][c]
            val e = pts[f + 1][c + 1]
            if (rnd.nextBoolean()) {
                cara(a, b, e)
                cara(a, e, d)
            } else {
                cara(a, b, d)
                cara(b, e, d)
            }
        }
    }
}

private fun DrawScope.gatos(gato: ImageBitmap) {
    val corto = min(size.width, size.height)
    for (p in POSES) {
        val w = p.tam * corto
        val h = gato.height * w / gato.width
        val cx = size.width * p.x
        val cy = size.height * p.y
        translate(cx, cy) {
            rotate(p.giro, pivot = Offset.Zero) {
                drawImage(
                    image = gato,
                    srcOffset = IntOffset.Zero,
                    srcSize = IntSize(gato.width, gato.height),
                    dstOffset = IntOffset((-w / 2f).toInt(), (-h / 2f).toInt()),
                    dstSize = IntSize(w.toInt(), h.toInt()),
                    alpha = p.alfa,
                )
            }
        }
    }
}
