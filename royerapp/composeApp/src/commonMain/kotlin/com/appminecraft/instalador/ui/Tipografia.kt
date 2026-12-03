package com.appminecraft.instalador.ui

import androidx.compose.material3.Typography
import androidx.compose.runtime.Composable
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import com.appminecraft.instalador.res.Res
import com.appminecraft.instalador.res.outfit_200
import com.appminecraft.instalador.res.outfit_300
import com.appminecraft.instalador.res.outfit_400
import com.appminecraft.instalador.res.outfit_500
import com.appminecraft.instalador.res.outfit_600
import org.jetbrains.compose.resources.Font

@Composable
fun fuenteOutfit(): FontFamily = FontFamily(
    Font(Res.font.outfit_200, FontWeight.ExtraLight),
    Font(Res.font.outfit_300, FontWeight.Light),
    Font(Res.font.outfit_400, FontWeight.Normal),
    Font(Res.font.outfit_500, FontWeight.Medium),
    Font(Res.font.outfit_600, FontWeight.SemiBold),
)

@Composable
fun tipografiaApp(): Typography {
    val f = fuenteOutfit()
    val t = Typography()
    fun TextStyle.o() = copy(fontFamily = f)
    return Typography(
        displayLarge = t.displayLarge.o(),
        displayMedium = t.displayMedium.o(),
        displaySmall = t.displaySmall.o(),
        headlineLarge = t.headlineLarge.o(),
        headlineMedium = t.headlineMedium.o(),
        headlineSmall = t.headlineSmall.o(),
        titleLarge = t.titleLarge.o(),
        titleMedium = t.titleMedium.o(),
        titleSmall = t.titleSmall.o(),
        bodyLarge = t.bodyLarge.o(),
        bodyMedium = t.bodyMedium.o(),
        bodySmall = t.bodySmall.o(),
        labelLarge = t.labelLarge.o(),
        labelMedium = t.labelMedium.o(),
        labelSmall = t.labelSmall.o(),
    )
}
