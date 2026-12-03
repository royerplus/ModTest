function aplicarLuzPasillo(dim, lado, nivelLuz, iluminarPuerta = !estado.puertas[lado]) {
  const cfg = MAPA_FNAF1.puertas[lado];
  if (nivelLuz > 0) {
    // En modo día el pasillo ya tiene luz solar/ambiente; no pisar ni apagar lámparas diurnas.
    if (estado.modoLuz === "dia") return;
    // [0] = ventana (Y=3, altura de cabeza/rostro); [3] = puerta (Y=3, SOLO si la puerta está ABIERTA!)
    setBloqueLuzPasillo(dim, cfg.luzPasillo[0], nivelLuz);
    setBloqueLuzPasillo(dim, cfg.luzPasillo[3], iluminarPuerta ? nivelLuz : 0);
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

