package com.appminecraft.instalador.ui

import androidx.compose.foundation.Canvas
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.layout.ContentScale
import com.appminecraft.instalador.res.Res
import com.appminecraft.instalador.res.fondo_poly
import org.jetbrains.compose.resources.painterResource

@Composable
fun Fondo(modifier: Modifier = Modifier) {
    Box(
        modifier = modifier
            .fillMaxSize()
            .background(Color.Black),
    ) {
        Image(
            painter = painterResource(Res.drawable.fondo_poly),
            contentDescription = null,
            modifier = Modifier.fillMaxSize(),
            contentScale = ContentScale.Crop,
            alpha = 0.5f,
        )
        Canvas(Modifier.fillMaxSize()) {
            drawRect(
                Brush.verticalGradient(
                    0.0f to Color.Black.copy(alpha = 0.2f),
                    0.45f to Color.Transparent,
                    1.0f to Color.Black.copy(alpha = 0.35f),
                ),
            )
        }
    }
}
