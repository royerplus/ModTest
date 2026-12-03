package com.appminecraft.instalador

import androidx.compose.animation.AnimatedContent
import androidx.compose.animation.core.FastOutSlowInEasing
import androidx.compose.animation.core.tween
import androidx.compose.animation.fadeIn
import androidx.compose.animation.fadeOut
import androidx.compose.animation.slideInHorizontally
import androidx.compose.animation.slideOutHorizontally
import androidx.compose.animation.togetherWith
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.darkColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import com.appminecraft.instalador.mod.AccionDuplicado
import com.appminecraft.instalador.mod.Instalador
import com.appminecraft.instalador.mod.ModRecibido
import com.appminecraft.instalador.mod.ResultadoInstalacion
import com.appminecraft.instalador.mod.Revision
import com.appminecraft.instalador.mod.rememberInstalador
import com.appminecraft.instalador.ui.EstadoPaso1
import com.appminecraft.instalador.ui.Marco
import com.appminecraft.instalador.ui.PantallaInicio
import com.appminecraft.instalador.ui.PantallaInstalando
import com.appminecraft.instalador.ui.PantallaListo
import com.appminecraft.instalador.ui.PantallaRevision
import com.appminecraft.instalador.ui.tipografiaApp

sealed interface Pantalla {
    data class Elegir(val estado: EstadoPaso1 = EstadoPaso1.Vacio) : Pantalla
    data class Revisar(val mod: ModRecibido) : Pantalla
    data class Instalar(
        val mod: ModRecibido,
        val revision: Revision,
        val decisiones: List<AccionDuplicado>,
    ) : Pantalla
    data class Listo(
        val mod: ModRecibido,
        val resultado: ResultadoInstalacion,
        val revision: Revision? = null,
    ) : Pantalla
}

val Pantalla.paso: Int
    get() = when (this) {
        is Pantalla.Elegir -> 1
        is Pantalla.Revisar -> 2
        is Pantalla.Instalar -> 3
        is Pantalla.Listo -> 4
    }

@Composable
expect fun ManejarAtras(activo: Boolean, alAtras: () -> Unit)

@Composable
fun App(
    inicial: Pantalla = Pantalla.Elegir(),
    instalador: Instalador? = null,
) {
    MaterialTheme(
        colorScheme = darkColorScheme(
            primary = Color.White,
            onPrimary = Color.Black,
            background = Color.Black,
            onBackground = Color.White,
            surface = Color.Black,
            onSurface = Color.White,
        ),
        typography = tipografiaApp(),
    ) {
        val inst = instalador ?: rememberInstalador()
        var pantalla by remember { mutableStateOf(inicial) }

        val anterior: Pantalla? = when (val p = pantalla) {
            is Pantalla.Elegir -> null
            is Pantalla.Revisar -> Pantalla.Elegir(EstadoPaso1.Recibido(p.mod))
            is Pantalla.Instalar -> p
            is Pantalla.Listo -> Pantalla.Elegir(EstadoPaso1.Recibido(p.mod))
        }
        ManejarAtras(activo = anterior != null) {
            if (anterior != null) pantalla = anterior
        }

        val paso = pantalla.paso
        val titulo = (pantalla as? Pantalla.Listo)?.let {
            if (it.resultado is ResultadoInstalacion.Ok) "¡Listo, a jugar!" else "Algo salió mal"
        } ?: "Sigue los pasos para instalar tu mod"

        Marco(paso = paso, titulo = titulo) {
            AnimatedContent(
                targetState = pantalla,
                modifier = Modifier.fillMaxSize(),
                transitionSpec = {
                    val adelante = targetState.paso >= initialState.paso
                    val dir = if (adelante) 1 else -1
                    (slideInHorizontally(tween(520, delayMillis = 90, easing = FastOutSlowInEasing)) { w -> (dir * w) / 4 } +
                        fadeIn(tween(420, delayMillis = 140))) togetherWith
                        (slideOutHorizontally(tween(380, easing = FastOutSlowInEasing)) { w -> (-dir * w) / 4 } +
                            fadeOut(tween(260)))
                },
                contentKey = { it::class },
            ) { p ->
                when (p) {
                    is Pantalla.Elegir -> PantallaInicio(
                        estadoInicial = p.estado,
                        alSiguiente = { mod -> pantalla = Pantalla.Revisar(mod) },
                    )
                    is Pantalla.Revisar -> PantallaRevision(
                        mod = p.mod,
                        instalador = inst,
                        alInstalar = { r, d -> pantalla = Pantalla.Instalar(p.mod, r, d) },
                        alAtras = { pantalla = Pantalla.Elegir(EstadoPaso1.Recibido(p.mod)) },
                    )
                    is Pantalla.Instalar -> PantallaInstalando(
                        mod = p.mod,
                        revision = p.revision,
                        decisiones = p.decisiones,
                        instalador = inst,
                        alTerminar = { r -> pantalla = Pantalla.Listo(p.mod, r, p.revision) },
                    )
                    is Pantalla.Listo -> {
                        val rev = p.revision?.takeIf { it.duplicados.isNotEmpty() }
                        PantallaListo(
                            mod = p.mod,
                            resultado = p.resultado,
                            instalador = inst,
                            alOtroMod = { pantalla = Pantalla.Elegir() },
                            alReintentar = { pantalla = Pantalla.Revisar(p.mod) },
                            alReenviar = rev?.let { r ->
                                { accion -> pantalla = Pantalla.Instalar(p.mod, r, listOf(accion)) }
                            },
                        )
                    }
                }
            }
        }
    }
}
