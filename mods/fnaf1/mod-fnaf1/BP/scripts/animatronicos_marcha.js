// Generado por tools/fnaf1_animatronics.py — no editar a mano.
// velCorrida/velCaminata: bloques por tick. pasoCorrida/pasoCaminata: bloques por pisada.
export const MARCHA = {
  freddy: { velCorrida: 0.26, pasoCorrida: 1.6, velCaminata: 0.04, pasoCaminata: 0.56 },
  bonnie: { velCorrida: 0.32, pasoCorrida: 1.452, velCaminata: 0.048, pasoCaminata: 0.672 },
  chica: { velCorrida: 0.29, pasoCorrida: 1.562, velCaminata: 0.044, pasoCaminata: 0.616 },
  foxy: { velCorrida: 0.42, pasoCorrida: 1.524, velCaminata: 0.048, pasoCaminata: 0.672 },
};
export const GOLPE = { largoTicks: 34, impactosTicks: [4, 15] };
export const DESPERTAR = { largoTicks: 32 };
export const ACERCON = { largoTicks: 28, paso: 0.16, inicioTicks: 1, cimaTicks: 4, retiradaTicks: 18 };
export const ENTRADA = { largoTicks: 17, manoTick: 3, pisadaTick: 9 };
export const APAGON_MUSICA = { intervaloTicks: 100, maxTicks: 400, probCorte: 0.2 };
