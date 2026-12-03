package com.appminecraft.instalador

import androidx.activity.compose.BackHandler
import androidx.compose.runtime.Composable

@Composable
actual fun ManejarAtras(activo: Boolean, alAtras: () -> Unit) {
    BackHandler(enabled = activo, onBack = alAtras)
}
