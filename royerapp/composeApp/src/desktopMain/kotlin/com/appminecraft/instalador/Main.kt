package com.appminecraft.instalador

import androidx.compose.ui.unit.dp
import androidx.compose.ui.window.Window
import androidx.compose.ui.window.application
import androidx.compose.ui.window.rememberWindowState
import com.appminecraft.instalador.res.Res
import com.appminecraft.instalador.res.icono
import org.jetbrains.compose.resources.painterResource

fun main() = application {
    Window(
        onCloseRequest = ::exitApplication,
        title = "Instalador de mods Bedrock",
        state = rememberWindowState(width = 440.dp, height = 860.dp),
        icon = painterResource(Res.drawable.icono),
    ) {
        App()
    }
}
