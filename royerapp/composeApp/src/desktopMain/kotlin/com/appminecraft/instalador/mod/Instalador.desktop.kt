package com.appminecraft.instalador.mod

import androidx.compose.runtime.Composable
import androidx.compose.runtime.remember
import com.appminecraft.instalador.mod.windows.InstaladorWindows

@Composable
actual fun rememberInstalador(): Instalador = remember { InstaladorWindows() }
