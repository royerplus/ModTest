package com.appminecraft.instalador

import androidx.compose.runtime.Composable

@Composable
actual fun ManejarAtras(activo: Boolean, alAtras: () -> Unit) {
    // En escritorio no hay botón físico de atrás; las pantallas tienen su botón "Volver".
}
