// Cómo alumbra LIGHT el pasillo (posiciones y niveles en MAPA_FNAF1.puertas.*.luzEstilos):
//   "ventana"  = la luz sale de toda la ventana/puerta y va bajando poco a poco hasta la pared del fondo;
//   "original" = como estaba antes (para regresar, basta con poner este nombre);
//   "corta"    = un solo punto 3 niveles abajo (la pared del fondo casi no recibe luz).
// Al animatrónico lo alumbra su piel "alumbrada"; el parpadeo y `fnaf1:luz_pasillo` usan el nivel completo.
const LUZ_PASILLO_ESTILO = "ventana";

function aplicarLuzPasillo(dim, lado, nivelLuz, iluminarPuerta = !estado.puertas[lado]) {
  const cfg = MAPA_FNAF1.puertas[lado];
  if (nivelLuz > 0) {
    // En modo día el pasillo ya tiene luz solar/ambiente; no pisar ni apagar lámparas diurnas.
    if (estado.modoLuz === "dia") return;
    // [0] = ventana (Y=3, altura de cabeza/rostro); [3] = puerta (Y=3, SOLO si la puerta está ABIERTA!)
    const estilo = cfg.luzEstilos?.[LUZ_PASILLO_ESTILO] ?? { ventana: [0], puerta: [3], resta: 0 };
    const nivelBloque = Math.max(0, nivelLuz - estilo.resta);
    for (const i of estilo.ventana) setBloqueLuzPasillo(dim, cfg.luzPasillo[i], nivelBloque);
    for (const i of estilo.puerta) setBloqueLuzPasillo(dim, cfg.luzPasillo[i], iluminarPuerta ? nivelBloque : 0);
    setLamparaPuerta(dim, lado, iluminarPuerta && nivelLuz >= 7);
    return;
  }
  // Al apagar LIGHT: limpia todos los light_block de los puntos del pasillo (¡jamás toca velo_oscuridad!)
  for (const rel of cfg.luzPasillo) {
    try {
      const b = dim.getBlock(absPos(rel));
      if (b && b.typeId.startsWith("minecraft:light_block")) {
        b.setType("minecraft:air");
      }
    } catch {}
  }
  setLamparaPuerta(dim, lado, false);
}

