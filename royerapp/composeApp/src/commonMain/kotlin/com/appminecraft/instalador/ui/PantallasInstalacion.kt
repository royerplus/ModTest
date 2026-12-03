package com.appminecraft.instalador.ui

import androidx.compose.animation.AnimatedContent
import androidx.compose.animation.core.FastOutSlowInEasing
import androidx.compose.animation.core.LinearEasing
import androidx.compose.animation.core.animateFloat
import androidx.compose.animation.core.animateFloatAsState
import androidx.compose.animation.core.infiniteRepeatable
import androidx.compose.animation.core.rememberInfiniteTransition
import androidx.compose.animation.core.tween
import androidx.compose.animation.fadeIn
import androidx.compose.animation.fadeOut
import androidx.compose.animation.togetherWith
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.IntrinsicSize
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxHeight
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateListOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.appminecraft.instalador.mod.AccionDuplicado
import com.appminecraft.instalador.mod.Aviso
import com.appminecraft.instalador.mod.Duplicado
import com.appminecraft.instalador.mod.Instalador
import com.appminecraft.instalador.mod.Metodo
import com.appminecraft.instalador.mod.ModRecibido
import com.appminecraft.instalador.mod.Nivel
import com.appminecraft.instalador.mod.ResultadoInstalacion
import com.appminecraft.instalador.mod.Revision
import org.jetbrains.compose.resources.ExperimentalResourceApi
import org.jetbrains.compose.resources.decodeToImageBitmap
import kotlin.math.PI
import kotlin.math.cos
import kotlin.math.sin

private const val PI_F = PI.toFloat()

@Composable
fun PantallaRevision(
    mod: ModRecibido,
    instalador: Instalador,
    alInstalar: (Revision, List<AccionDuplicado>) -> Unit,
    alAtras: () -> Unit,
) {
    var revision by remember { mutableStateOf<Revision?>(null) }
    var fallo by remember { mutableStateOf<String?>(null) }
    var intento by remember { mutableStateOf(0) }

    LaunchedEffect(mod, intento) {
        revision = null
        fallo = null
        runCatching { instalador.revisar(mod) }
            .onSuccess { revision = it }
            .onFailure { fallo = it.message ?: "No se pudo revisar el mod." }
    }

    val decisiones = remember(revision) {
        mutableStateListOf<AccionDuplicado>().apply {
            revision?.duplicados?.forEach { add(it.porDefecto) }
        }
    }

    Contenido {
        EncabezadoPaso(
            numero = 2,
            titulo = "Revisamos tu mod",
            explicacion = "Que tu Minecraft lo aguante y que no lo tengas ya.",
        )
        Spacer(Modifier.height(14.dp))
        ResumenMod(mod)
        Spacer(Modifier.height(18.dp))

        val r = revision
        val fase = when {
            fallo != null -> 0
            r == null -> 1
            else -> 2
        }

        AnimatedContent(
            targetState = fase,
            transitionSpec = { fadeIn(tween(400)) togetherWith fadeOut(tween(200)) },
        ) { f ->
            when (f) {
                0 -> {
                    Column(
                        Modifier
                            .fillMaxWidth()
                            .marcoFino()
                            .padding(16.dp),
                    ) {
                        Etiqueta("No se pudo revisar")
                        Spacer(Modifier.height(6.dp))
                        Text(
                            text = fallo ?: "",
                            color = Color.White,
                            fontSize = 14.sp,
                            fontWeight = FontWeight.Light,
                        )
                    }
                }
                1 -> {
                    Row(
                        modifier = Modifier
                            .fillMaxWidth()
                            .padding(vertical = 8.dp),
                        verticalAlignment = Alignment.CenterVertically,
                    ) {
                        Girando(22.dp)
                        Spacer(Modifier.width(14.dp))
                        Text(
                            text = "Buscando Minecraft y revisando…",
                            color = Tenue,
                            fontSize = 14.sp,
                            fontWeight = FontWeight.Light,
                        )
                    }
                }
                else -> {
                    if (r != null) {
                        Column {
                            Etiqueta("Revisión")
                            Spacer(Modifier.height(10.dp))
                            LineaRevision(r, mod)
                            val avisos = r.avisos.filter { it.nivel == Nivel.ERROR || it.nivel == Nivel.AVISO }
                            avisos.take(2).forEach { a ->
                                Spacer(Modifier.height(8.dp))
                                TextoAviso(a)
                            }
                            r.duplicados.take(1).forEachIndexed { idx, d ->
                                Spacer(Modifier.height(16.dp))
                                val elegida = decisiones.getOrElse(idx) { d.porDefecto }
                                PreguntaDuplicado(d, elegida) { nueva ->
                                    if (idx < decisiones.size) decisiones[idx] = nueva
                                }
                            }
                        }
                    }
                }
            }
        }

        Empuje()

        val bloqueado = fallo != null || (r != null && r.bloqueado)
        if (bloqueado) {
            BotonTexto(if (fallo != null) "Intentar otra vez" else "Revisar otra vez") {
                intento++
            }
            Spacer(Modifier.height(4.dp))
        }

        Row(
            modifier = Modifier.fillMaxWidth(),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            BotonAtras(alAtras)
            Spacer(Modifier.width(10.dp))
            val textoBoton = if (r?.metodo == Metodo.ABRIR_CON_MINECRAFT) {
                "Mandar a Minecraft  →"
            } else {
                "Instalar  →"
            }
            val puede = r != null && !r.bloqueado
            BotonPrincipal(
                texto = textoBoton,
                habilitado = puede,
                relleno = puede,
                modifier = Modifier.weight(1f),
            ) {
                if (r != null) alInstalar(r, decisiones.toList())
            }
        }
    }
}

@Composable
fun LineaRevision(r: Revision, mod: ModRecibido) {
    val sinAcceso = r.metodo == Metodo.ABRIR_CON_MINECRAFT &&
        (r.duplicados.isEmpty() || r.duplicados.all { it.pregunta != null })

    val detalleJuego = listOfNotNull(
        r.descripcionMinecraft,
        r.versionJuego?.let { "versión ${versionVisible(it)}" },
    ).joinToString(" · ").ifEmpty { null }

    val textoCompat = when (r.compatible) {
        true -> "Tu versión es compatible"
        false -> "Tu versión es muy vieja"
        null -> "No pude comparar versiones"
    }

    val filas = listOf(
        Triple(
            r.minecraftEncontrado,
            if (r.minecraftEncontrado) "Minecraft encontrado" else "No encontré Minecraft",
            detalleJuego,
        ),
        Triple(
            r.compatible,
            textoCompat,
            r.versionRequerida?.let { "Necesita ${versionVisible(it)} o más nuevo" },
        ),
        Triple(
            if (sinAcceso || r.duplicados.isNotEmpty()) null else true,
            when {
                sinAcceso -> "No puedo ver qué tienes"
                r.duplicados.isEmpty() -> "No lo tienes instalado"
                else -> "Ya tienes algo parecido"
            },
            if (sinAcceso) "Android no deja ver la carpeta del juego" else null,
        ),
        Triple(
            true,
            if (r.metodo == Metodo.COPIAR) "Se copia directo a Minecraft" else "Minecraft lo va a importar",
            if (r.metodo == Metodo.COPIAR) "La app pone los packs en su carpeta" else "Se abre el juego y él lo instala",
        ),
    )

    Column {
        filas.forEachIndexed { idx, (ok, titulo, detalle) ->
            Aparece(retardo = idx * 160 + 120) {
                Row(
                    modifier = Modifier
                        .fillMaxWidth()
                        .height(IntrinsicSize.Min),
                ) {
                    Column(
                        modifier = Modifier
                            .width(22.dp)
                            .fillMaxHeight(),
                        horizontalAlignment = Alignment.CenterHorizontally,
                    ) {
                        MarcaTrazo(ok = ok, tam = 22.dp, retardo = idx * 160 + 200)
                        if (idx < filas.lastIndex) {
                            Box(
                                Modifier
                                    .width(0.75.dp)
                                    .weight(1f)
                                    .background(Linea),
                            )
                        }
                    }
                    Spacer(Modifier.width(14.dp))
                    Column(
                        modifier = Modifier
                            .weight(1f)
                            .padding(bottom = if (idx < filas.lastIndex) 12.dp else 0.dp),
                    ) {
                        Text(
                            text = titulo,
                            modifier = Modifier.padding(top = 1.dp),
                            color = Color.White.copy(alpha = if (ok == false) 1.0f else 0.92f),
                            fontSize = 14.sp,
                            lineHeight = 18.sp,
                            fontWeight = if (ok == false) FontWeight.Normal else FontWeight.Light,
                        )
                        if (detalle != null) {
                            Text(
                                text = detalle,
                                color = MuyTenue,
                                fontSize = 12.sp,
                                fontWeight = FontWeight.Light,
                                lineHeight = 16.sp,
                                maxLines = 1,
                                overflow = TextOverflow.Ellipsis,
                            )
                        }
                    }
                }
            }
        }
    }
}

@Composable
fun TextoAviso(a: Aviso) {
    val fuerte = a.nivel == Nivel.ERROR
    Row(
        modifier = Modifier
            .fillMaxWidth()
            .height(IntrinsicSize.Min),
    ) {
        Box(
            Modifier
                .width(if (fuerte) 2.dp else 1.dp)
                .fillMaxHeight()
                .background(Color.White.copy(alpha = if (fuerte) 1.0f else 0.5f)),
        )
        Spacer(Modifier.width(12.dp))
        Text(
            text = a.texto,
            color = Color.White.copy(alpha = if (fuerte) 1.0f else 0.7f),
            fontSize = 12.sp,
            fontWeight = FontWeight.Light,
            lineHeight = 17.sp,
            maxLines = 3,
            overflow = TextOverflow.Ellipsis,
        )
    }
}

@Composable
fun PreguntaDuplicado(
    d: Duplicado,
    elegida: AccionDuplicado,
    alElegir: (AccionDuplicado) -> Unit,
) {
    Column(Modifier.fillMaxWidth()) {
        Etiqueta("Una pregunta")
        Spacer(Modifier.height(6.dp))
        val pregunta = d.pregunta ?: buildString {
            append("Ya tienes ")
            append(d.nombreInstalado)
            if (d.versionInstalada != null) {
                append(" v")
                append(d.versionInstalada)
            }
        }
        Text(
            text = pregunta,
            color = Color.White,
            fontSize = 15.sp,
            fontWeight = FontWeight.Light,
            maxLines = 2,
            overflow = TextOverflow.Ellipsis,
        )
        Spacer(Modifier.height(10.dp))
        Segmentos(
            opciones = d.opciones,
            elegida = elegida,
            etiqueta = { op ->
                d.etiquetas[op] ?: when (op) {
                    AccionDuplicado.REEMPLAZAR -> "Reemplazar"
                    AccionDuplicado.MANTENER_AMBOS -> "Dejar los dos"
                    AccionDuplicado.OMITIR -> "No instalar"
                    AccionDuplicado.NUEVO -> "Es nuevo"
                }
            },
            alElegir = alElegir,
        )
        Spacer(Modifier.height(8.dp))
        AnimatedContent(
            targetState = elegida,
            transitionSpec = { fadeIn(tween(300)) togetherWith fadeOut(tween(150)) },
        ) { op ->
            val desc = when (op) {
                AccionDuplicado.NUEVO -> "Lo mando tal cual."
                AccionDuplicado.REEMPLAZAR -> "Le subo la versión para que Minecraft lo tome como actualización."
                AccionDuplicado.MANTENER_AMBOS -> "Lo mando como un mod aparte; te quedas con los dos."
                AccionDuplicado.OMITIR -> "No se instala."
            }
            Text(
                text = desc,
                color = MuyTenue,
                fontSize = 12.sp,
                fontWeight = FontWeight.Light,
                lineHeight = 16.sp,
                maxLines = 2,
            )
        }
    }
}

@OptIn(ExperimentalResourceApi::class)
@Composable
fun ResumenMod(mod: ModRecibido) {
    val portada = remember(mod.portadaPng) {
        mod.portadaPng?.let { runCatching { it.decodeToImageBitmap() }.getOrNull() }
    }
    Row(
        modifier = Modifier
            .fillMaxWidth()
            .marcoFino()
            .padding(12.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        Box(
            modifier = Modifier
                .size(46.dp)
                .border(0.75.dp, Color.White.copy(alpha = 0.5f))
                .padding(2.dp),
            contentAlignment = Alignment.Center,
        ) {
            if (portada != null) {
                Image(
                    bitmap = portada,
                    contentDescription = null,
                    modifier = Modifier.fillMaxSize(),
                    contentScale = ContentScale.Crop,
                )
            } else {
                Text(
                    text = mod.extension.uppercase(),
                    color = Tenue,
                    fontSize = 9.sp,
                    letterSpacing = 1.sp,
                )
            }
        }
        Spacer(Modifier.width(14.dp))
        Column(Modifier.weight(1f)) {
            Text(
                text = mod.titulo,
                color = Color.White,
                fontSize = 16.sp,
                fontWeight = FontWeight.Light,
                maxLines = 1,
                overflow = TextOverflow.Ellipsis,
            )
            val tipos = mod.tipos.map(::nombreTipo).distinct().joinToString(" + ").ifEmpty { null }
            val detalle = listOfNotNull(
                mod.version?.let { "v$it" },
                tipos,
                tamanoLegible(mod.tamanoBytes),
            ).joinToString("  ·  ")
            Text(
                text = detalle,
                color = MuyTenue,
                fontSize = 12.sp,
                fontWeight = FontWeight.Light,
                maxLines = 1,
                overflow = TextOverflow.Ellipsis,
            )
        }
    }
}

@Composable
fun Girando(tam: Dp) {
    val giro by rememberInfiniteTransition("giro").animateFloat(
        initialValue = 0f,
        targetValue = 360f,
        animationSpec = infiniteRepeatable(tween(1100, easing = LinearEasing)),
        label = "g",
    )
    Canvas(Modifier.size(tam)) {
        val g = 1.dp.toPx()
        drawCircle(
            color = Color.White.copy(alpha = 0.12f),
            style = Stroke(g),
        )
        drawArc(
            color = Color.White,
            startAngle = giro,
            sweepAngle = 90f,
            useCenter = false,
            style = Stroke(g, cap = StrokeCap.Round),
        )
    }
}

@Composable
fun PantallaInstalando(
    mod: ModRecibido,
    revision: Revision,
    decisiones: List<AccionDuplicado>,
    instalador: Instalador,
    alTerminar: (ResultadoInstalacion) -> Unit,
) {
    var fraccion by remember { mutableStateOf(0f) }
    var texto by remember { mutableStateOf("Preparando…") }

    LaunchedEffect(mod) {
        val r = runCatching {
            instalador.instalar(mod, revision, decisiones) { f, t ->
                fraccion = f.coerceIn(0f, 1f)
                texto = t
            }
        }.getOrElse {
            ResultadoInstalacion.Error(it.message ?: "Algo falló al instalar.")
        }
        alTerminar(r)
    }

    val suave by animateFloatAsState(
        targetValue = fraccion,
        animationSpec = tween(500, easing = FastOutSlowInEasing),
    )
    val giro by rememberInfiniteTransition("orbita").animateFloat(
        initialValue = 0f,
        targetValue = 360f,
        animationSpec = infiniteRepeatable(tween(2400, easing = LinearEasing)),
        label = "o",
    )

    Contenido {
        EncabezadoPaso(
            numero = 3,
            titulo = if (revision.metodo == Metodo.COPIAR) "Instalando tu mod" else "Mandando tu mod",
            explicacion = "No cierres la app, es rapidito.",
        )
        Spacer(Modifier.height(14.dp))
        ResumenMod(mod)
        Empuje()

        Box(
            modifier = Modifier
                .align(Alignment.CenterHorizontally)
                .size(210.dp),
            contentAlignment = Alignment.Center,
        ) {
            Canvas(Modifier.fillMaxSize()) {
                val g = 1.dp.toPx()
                val r = size.minDimension / 2f - 8.dp.toPx()
                val tl = Offset(center.x - r, center.y - r)
                val sz = Size(r * 2f, r * 2f)

                for (k in 0 until 60) {
                    val a = ((k * 6f - 90f) * PI_F) / 180f
                    val largo = (if (k % 5 == 0) 7.dp else 3.dp).toPx()
                    val r1 = r + 5.dp.toPx()
                    val r2 = r1 + 0.4f * largo
                    val activo = k / 60f <= suave
                    drawLine(
                        color = Color.White.copy(alpha = if (activo) 0.6f else 0.15f),
                        start = Offset(center.x + cos(a) * r1, center.y + sin(a) * r1),
                        end = Offset(center.x + cos(a) * r2, center.y + sin(a) * r2),
                        strokeWidth = 0.75.dp.toPx(),
                    )
                }

                drawCircle(
                    color = Color.White.copy(alpha = 0.12f),
                    radius = r,
                    style = Stroke(g),
                )
                drawArc(
                    color = Color.White,
                    startAngle = -90f,
                    sweepAngle = suave * 360f,
                    useCenter = false,
                    topLeft = tl,
                    size = sz,
                    style = Stroke(1.5.dp.toPx(), cap = StrokeCap.Round),
                )

                val a2 = (giro * PI_F) / 180f
                val ri = r - 14.dp.toPx()
                drawCircle(
                    color = Color.White.copy(alpha = 0.7f),
                    radius = 1.6.dp.toPx(),
                    center = Offset(center.x + cos(a2) * ri, center.y + sin(a2) * ri),
                )
                drawCircle(
                    color = Color.White.copy(alpha = 0.06f),
                    radius = ri,
                    style = Stroke(g),
                )
            }

            Column(horizontalAlignment = Alignment.CenterHorizontally) {
                Row(verticalAlignment = Alignment.Bottom) {
                    Text(
                        text = (suave * 100f).toInt().toString(),
                        color = Color.White,
                        fontSize = 54.sp,
                        fontWeight = FontWeight.ExtraLight,
                        lineHeight = 56.sp,
                    )
                    Text(
                        text = "%",
                        modifier = Modifier.padding(start = 2.dp, bottom = 10.dp),
                        color = Tenue,
                        fontSize = 18.sp,
                        fontWeight = FontWeight.ExtraLight,
                    )
                }
                Etiqueta(if (revision.metodo == Metodo.COPIAR) "Instalando" else "Preparando")
            }
        }

        Spacer(Modifier.height(18.dp))
        AnimatedContent(
            targetState = texto,
            modifier = Modifier.fillMaxWidth(),
            transitionSpec = { fadeIn(tween(300)) togetherWith fadeOut(tween(150)) },
        ) { t ->
            Text(
                text = t,
                modifier = Modifier.fillMaxWidth(),
                color = Tenue,
                fontSize = 13.sp,
                fontWeight = FontWeight.Light,
                textAlign = TextAlign.Center,
                maxLines = 2,
                overflow = TextOverflow.Ellipsis,
            )
        }

        Empuje()
    }
}

@Composable
fun PantallaListo(
    mod: ModRecibido,
    resultado: ResultadoInstalacion,
    instalador: Instalador,
    alOtroMod: () -> Unit,
    alReintentar: () -> Unit,
    alReenviar: ((AccionDuplicado) -> Unit)? = null,
) {
    var noAbrio by remember { mutableStateOf(false) }

    Contenido {
        when (resultado) {
            is ResultadoInstalacion.Ok -> {
                Row(verticalAlignment = Alignment.CenterVertically) {
                    MarcaTrazo(ok = true, tam = 58.dp, retardo = 250, grosor = 1.dp)
                    Spacer(Modifier.width(16.dp))
                    Column(Modifier.weight(1f)) {
                        Text(
                            text = resultado.titulo,
                            color = Color.White,
                            fontSize = 19.sp,
                            fontWeight = FontWeight.Light,
                            lineHeight = 24.sp,
                        )
                        Text(
                            text = mod.titulo,
                            color = MuyTenue,
                            fontSize = 13.sp,
                            fontWeight = FontWeight.Light,
                            maxLines = 1,
                            overflow = TextOverflow.Ellipsis,
                        )
                    }
                }

                if (resultado.detalles.isNotEmpty()) {
                    Spacer(Modifier.height(22.dp))
                    Etiqueta(if (resultado.necesitaAccion) "Lo que sigue" else "Cómo usarlo")
                    Spacer(Modifier.height(4.dp))
                    resultado.detalles.forEachIndexed { idx, d ->
                        Aparece(retardo = idx * 180 + 500) {
                            Row(
                                modifier = Modifier
                                    .fillMaxWidth()
                                    .padding(vertical = 8.dp),
                            ) {
                                Text(
                                    text = "0${idx + 1}",
                                    modifier = Modifier.width(38.dp),
                                    color = Color.White,
                                    fontSize = 20.sp,
                                    fontWeight = FontWeight.ExtraLight,
                                )
                                Text(
                                    text = d,
                                    modifier = Modifier.padding(top = 3.dp),
                                    color = Tenue,
                                    fontSize = 13.sp,
                                    fontWeight = FontWeight.Light,
                                    lineHeight = 18.sp,
                                )
                            }
                        }
                        if (idx < resultado.detalles.lastIndex) {
                            Box(
                                Modifier
                                    .fillMaxWidth()
                                    .height(0.75.dp)
                                    .background(Linea),
                            )
                        }
                    }
                }

                if (resultado.necesitaAccion && alReenviar != null) {
                    Spacer(Modifier.height(18.dp))
                    Column(
                        Modifier
                            .fillMaxWidth()
                            .marcoFino()
                            .padding(14.dp),
                    ) {
                        Text(
                            text = "¿Minecraft dijo que está duplicado?",
                            color = Color.White,
                            fontSize = 14.sp,
                            fontWeight = FontWeight.Normal,
                        )
                        Text(
                            text = "Mándalo otra vez de una de estas formas:",
                            color = MuyTenue,
                            fontSize = 12.sp,
                            fontWeight = FontWeight.Light,
                        )
                        Spacer(Modifier.height(10.dp))
                        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                            BotonChico("Como actualización", Modifier.weight(1f)) {
                                alReenviar(AccionDuplicado.REEMPLAZAR)
                            }
                            BotonChico("Como mod aparte", Modifier.weight(1f)) {
                                alReenviar(AccionDuplicado.MANTENER_AMBOS)
                            }
                        }
                    }
                }

                Empuje()

                if (noAbrio) {
                    Text(
                        text = "No pude abrir Minecraft. Ábrelo tú y busca tu mod.",
                        modifier = Modifier.padding(bottom = 8.dp),
                        color = Color.White,
                        fontSize = 12.sp,
                        fontWeight = FontWeight.Light,
                    )
                }

                BotonPrincipal(
                    texto = "Abrir Minecraft  →",
                    relleno = true,
                ) {
                    noAbrio = !instalador.abrirMinecraft()
                }
                BotonTexto("Instalar otro mod", alOtroMod)
            }

            is ResultadoInstalacion.Error -> {
                Row(verticalAlignment = Alignment.CenterVertically) {
                    MarcaTrazo(ok = false, tam = 58.dp, retardo = 250)
                    Spacer(Modifier.width(16.dp))
                    Text(
                        text = "No se pudo instalar",
                        color = Color.White,
                        fontSize = 19.sp,
                        fontWeight = FontWeight.Light,
                    )
                }
                Spacer(Modifier.height(20.dp))
                TextoAvisoGrande(resultado.mensaje)
                Empuje()
                BotonPrincipal(
                    texto = "Intentar otra vez",
                    relleno = true,
                    alPulsar = alReintentar,
                )
                BotonTexto("Elegir otro mod", alOtroMod)
            }
        }
    }
}

@Composable
fun TextoAvisoGrande(texto: String) {
    Row(
        modifier = Modifier
            .fillMaxWidth()
            .height(IntrinsicSize.Min),
    ) {
        Box(
            Modifier
                .width(2.dp)
                .fillMaxHeight()
                .background(Color.White),
        )
        Spacer(Modifier.width(14.dp))
        Text(
            text = texto,
            color = Color.White,
            fontSize = 14.sp,
            fontWeight = FontWeight.Light,
            lineHeight = 20.sp,
            maxLines = 8,
            overflow = TextOverflow.Ellipsis,
        )
    }
}

@Composable
fun BotonChico(
    texto: String,
    modifier: Modifier,
    alPulsar: () -> Unit,
) {
    Box(
        modifier = modifier
            .height(40.dp)
            .border(0.75.dp, Color.White.copy(alpha = 0.6f))
            .clickable(onClick = alPulsar),
        contentAlignment = Alignment.Center,
    ) {
        Text(
            text = texto,
            color = Color.White,
            fontSize = 12.sp,
            fontWeight = FontWeight.Normal,
            letterSpacing = 0.5.sp,
        )
    }
}
