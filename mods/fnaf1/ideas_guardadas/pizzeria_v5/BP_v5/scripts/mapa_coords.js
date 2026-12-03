// Coordenadas relativas exactas de la Pizzería Completa FNAF 1 v5 (Interior 55x8x54 + Fachada Exterior 55x14x26).
export const MAPA_FNAF1 = {
  size: { x: 55, y: 8, z: 54 },
  fachadaOffset: { x: 0, y: 0, z: 54 },
  totalSize: { x: 55, y: 14, z: 80 },
  spawnJugador:   { x: 27.5, y: 1.0, z: 47.9, yaw: 180, pitch: 4 },
  sillaOficina:   { x: 27, y: 1, z: 46 },
  tabletMesa:     { x: 26.5, y: 2.0, z: 43.5, yaw: 0 },
  ventilador:     { x: 27.5, y: 2.0, z: 43.5, dir: 0 },
  luzOficina:     { x: 27, y: 3, z: 44 },
  lamparaOficina: { x: 27, y: 4, z: 44 },
  pilaMonitores:  { x: 24, y: 2, z: 42 },
  relojHora:      { x: 25, y: 3, z: 42 },
  panelEnergia:   { x: 27, y: 2, z: 50 },
  telefono:       { x: 29, y: 2, z: 43 },
  cupcake:        { x: 28, y: 2, z: 42 },
  efectosOficina: {
    polvo:       { x: 27.5, y: 3.05, z: 44.55 },
    zumbido:     { x: 27.5, y: 4.3, z: 44.5 },
    ventilacion: { x: 21.5, y: 4.5, z: 42.3 },
    chispas: [
      { x: 23.5, y: 5.28, z: 49.5 }, { x: 30.5, y: 5.28, z: 45.5 }, { x: 31.5, y: 2.55, z: 50.62 },
    ],
    goteo:       { x: 32.5, y: 5.18, z: 48.5, suelo: 1.02 },
    tuberias: [
      { x: 32.5, y: 5.4, z: 44.5 }, { x: 32.5, y: 5.4, z: 49.5 }, { x: 25.5, y: 5.6, z: 47.5 },
    ],
  },
  efectosExterior: {
  "farolas": [
    {
      "x": 12.5,
      "y": 6.6,
      "z": 66.5
    },
    {
      "x": 42.5,
      "y": 6.6,
      "z": 66.5
    },
    {
      "x": 12.5,
      "y": 6.6,
      "z": 76.5
    },
    {
      "x": 42.5,
      "y": 6.6,
      "z": 76.5
    }
  ],
  "neonFachada": [
    {
      "x": 25.5,
      "y": 9.5,
      "z": 61.8
    },
    {
      "x": 27.5,
      "y": 9.5,
      "z": 61.8
    }
  ],
  "toldoEntrada": {
    "x": 27.0,
    "y": 3.4,
    "z": 61.5
  }
},
  veloOscuridad: {
    izq: [
      { x: 18, y: 2, z: 43 }, { x: 18, y: 3, z: 43 },
      { x: 18, y: 2, z: 44 }, { x: 18, y: 3, z: 44 },
      { x: 18, y: 2, z: 45 }, { x: 18, y: 3, z: 45 },
      { x: 18, y: 1, z: 48 }, { x: 18, y: 2, z: 48 }, { x: 18, y: 3, z: 48 },
      { x: 18, y: 1, z: 49 }, { x: 18, y: 2, z: 49 }, { x: 18, y: 3, z: 49 },
    ],
    der: [
      { x: 36, y: 2, z: 43 }, { x: 36, y: 3, z: 43 },
      { x: 36, y: 2, z: 44 }, { x: 36, y: 3, z: 44 },
      { x: 36, y: 2, z: 45 }, { x: 36, y: 3, z: 45 },
      { x: 36, y: 1, z: 48 }, { x: 36, y: 2, z: 48 }, { x: 36, y: 3, z: 48 },
      { x: 36, y: 1, z: 49 }, { x: 36, y: 2, z: 49 }, { x: 36, y: 3, z: 49 },
    ],
  },
  cortinaPirate:  { x: 12.25, y: 2.0, z: 18.0, dir: 1 },
  cartelPirate:   { x: 13, y: 1, z: 21 },
  lucesAmbiente: [
  {
    "x": 27,
    "y": 5,
    "z": 13,
    "dia": 15,
    "noche": 1
  },
  {
    "x": 27,
    "y": 5,
    "z": 20,
    "dia": 15,
    "noche": 1
  },
  {
    "x": 17,
    "y": 5,
    "z": 17,
    "dia": 14,
    "noche": 1
  },
  {
    "x": 37,
    "y": 5,
    "z": 17,
    "dia": 14,
    "noche": 1
  },
  {
    "x": 22,
    "y": 5,
    "z": 14,
    "dia": 14,
    "noche": 0
  },
  {
    "x": 32,
    "y": 5,
    "z": 14,
    "dia": 14,
    "noche": 0
  },
  {
    "x": 22,
    "y": 5,
    "z": 22,
    "dia": 14,
    "noche": 0
  },
  {
    "x": 32,
    "y": 5,
    "z": 22,
    "dia": 14,
    "noche": 0
  },
  {
    "x": 27,
    "y": 5,
    "z": 4,
    "dia": 15,
    "noche": 3
  },
  {
    "x": 22,
    "y": 5,
    "z": 4,
    "dia": 15,
    "noche": 2
  },
  {
    "x": 32,
    "y": 5,
    "z": 4,
    "dia": 15,
    "noche": 2
  },
  {
    "x": 27,
    "y": 4,
    "z": 8,
    "dia": 14,
    "noche": 0
  },
  {
    "x": 45,
    "y": 5,
    "z": 22,
    "dia": 15,
    "noche": 3
  },
  {
    "x": 50,
    "y": 5,
    "z": 22,
    "dia": 14,
    "noche": 2
  },
  {
    "x": 7,
    "y": 5,
    "z": 26,
    "dia": 14,
    "noche": 3
  },
  {
    "x": 7,
    "y": 5,
    "z": 31,
    "dia": 14,
    "noche": 3
  },
  {
    "x": 5,
    "y": 4,
    "z": 39,
    "dia": 13,
    "noche": 2
  },
  {
    "x": 9,
    "y": 5,
    "z": 48,
    "dia": 14,
    "noche": 2
  },
  {
    "x": 10,
    "y": 5,
    "z": 18,
    "dia": 13,
    "noche": 2
  },
  {
    "x": 14,
    "y": 5,
    "z": 18,
    "dia": 14,
    "noche": 2
  },
  {
    "x": 7,
    "y": 4,
    "z": 7,
    "dia": 13,
    "noche": 2
  },
  {
    "x": 45,
    "y": 4,
    "z": 10,
    "dia": 13,
    "noche": 2
  },
  {
    "x": 50,
    "y": 4,
    "z": 6,
    "dia": 12,
    "noche": 1
  },
  {
    "x": 50,
    "y": 4,
    "z": 14,
    "dia": 12,
    "noche": 1
  },
  {
    "x": 48,
    "y": 4,
    "z": 34,
    "dia": 13,
    "noche": 0
  },
  {
    "x": 17,
    "y": 5,
    "z": 30,
    "dia": 13,
    "noche": 0
  },
  {
    "x": 17,
    "y": 5,
    "z": 43,
    "dia": 13,
    "noche": 0
  },
  {
    "x": 17,
    "y": 4,
    "z": 49,
    "dia": 13,
    "noche": 0
  },
  {
    "x": 17,
    "y": 4,
    "z": 52,
    "dia": 13,
    "noche": 1
  },
  {
    "x": 12,
    "y": 4,
    "z": 38,
    "dia": 12,
    "noche": 2
  },
  {
    "x": 37,
    "y": 5,
    "z": 30,
    "dia": 13,
    "noche": 0
  },
  {
    "x": 37,
    "y": 5,
    "z": 43,
    "dia": 13,
    "noche": 0
  },
  {
    "x": 37,
    "y": 4,
    "z": 49,
    "dia": 13,
    "noche": 0
  },
  {
    "x": 37,
    "y": 4,
    "z": 52,
    "dia": 13,
    "noche": 1
  },
  {
    "x": 27,
    "y": 3,
    "z": 44,
    "dia": 15,
    "noche": 11
  },
  {
    "x": 23,
    "y": 4,
    "z": 46,
    "dia": 14,
    "noche": 6
  },
  {
    "x": 31,
    "y": 4,
    "z": 46,
    "dia": 14,
    "noche": 6
  },
  {
    "x": 21,
    "y": 2,
    "z": 46,
    "dia": 13,
    "noche": 6
  },
  {
    "x": 33,
    "y": 2,
    "z": 46,
    "dia": 13,
    "noche": 6
  },
  {
    "x": 27,
    "y": 3,
    "z": 49,
    "dia": 14,
    "noche": 8
  },
  {
    "x": 22,
    "y": 2,
    "z": 49,
    "dia": 13,
    "noche": 7
  },
  {
    "x": 32,
    "y": 2,
    "z": 49,
    "dia": 13,
    "noche": 7
  },
  {
    "x": 24,
    "y": 4,
    "z": 44,
    "dia": 14,
    "noche": 0
  },
  {
    "x": 30,
    "y": 4,
    "z": 44,
    "dia": 14,
    "noche": 0
  },
  {
    "x": 12,
    "y": 6,
    "z": 65,
    "dia": 15,
    "noche": 14
  },
  {
    "x": 12,
    "y": 2,
    "z": 65,
    "dia": 14,
    "noche": 11
  },
  {
    "x": 42,
    "y": 6,
    "z": 65,
    "dia": 15,
    "noche": 14
  },
  {
    "x": 42,
    "y": 2,
    "z": 65,
    "dia": 14,
    "noche": 11
  },
  {
    "x": 12,
    "y": 6,
    "z": 75,
    "dia": 15,
    "noche": 14
  },
  {
    "x": 12,
    "y": 2,
    "z": 75,
    "dia": 14,
    "noche": 11
  },
  {
    "x": 42,
    "y": 6,
    "z": 75,
    "dia": 15,
    "noche": 14
  },
  {
    "x": 42,
    "y": 2,
    "z": 75,
    "dia": 14,
    "noche": 11
  },
  {
    "x": 27,
    "y": 5,
    "z": 57,
    "dia": 15,
    "noche": 4
  },
  {
    "x": 16,
    "y": 5,
    "z": 57,
    "dia": 14,
    "noche": 3
  },
  {
    "x": 38,
    "y": 5,
    "z": 57,
    "dia": 14,
    "noche": 3
  },
  {
    "x": 26,
    "y": 3,
    "z": 61,
    "dia": 15,
    "noche": 13
  },
  {
    "x": 27,
    "y": 3,
    "z": 61,
    "dia": 15,
    "noche": 13
  },
  {
    "x": 26,
    "y": 9,
    "z": 62,
    "dia": 15,
    "noche": 15
  },
  {
    "x": 27,
    "y": 9,
    "z": 62,
    "dia": 15,
    "noche": 15
  }
],
  puertas: {
    izq: {
      entidad:  { x: 19.5, y: 1.0, z: 49.0, dir: 3 },
      colision: [
        { x: 19, y: 1, z: 48 }, { x: 19, y: 2, z: 48 }, { x: 19, y: 3, z: 48 },
        { x: 19, y: 1, z: 49 }, { x: 19, y: 2, z: 49 }, { x: 19, y: 3, z: 49 },
      ],
      botonPuerta: { x: 20, y: 2, z: 47 },
      botonLuz:    { x: 20, y: 2, z: 46 },
      luzPasillo: [
        { x: 17, y: 2, z: 44 },
        { x: 17, y: 3, z: 45 },
        { x: 17, y: 2, z: 48 },
        { x: 17, y: 3, z: 49 },
      ],
    },
    der: {
      entidad:  { x: 35.5, y: 1.0, z: 49.0, dir: 1 },
      colision: [
        { x: 35, y: 1, z: 48 }, { x: 35, y: 2, z: 48 }, { x: 35, y: 3, z: 48 },
        { x: 35, y: 1, z: 49 }, { x: 35, y: 2, z: 49 }, { x: 35, y: 3, z: 49 },
      ],
      botonPuerta: { x: 34, y: 2, z: 47 },
      botonLuz:    { x: 34, y: 2, z: 46 },
      luzPasillo: [
        { x: 37, y: 2, z: 44 },
        { x: 37, y: 3, z: 45 },
        { x: 37, y: 2, z: 48 },
        { x: 37, y: 3, z: 49 },
      ],
    },
  },
  camaras: [
    { id: "CAM 1A", nombre: "Show Stage",          pos: { x: 27.5, y: 4.8, z: 11.4 }, yaw: 180, pitch: 15, pan: 24 },
    { id: "CAM 1B", nombre: "Gran Comedor",        pos: { x: 39.8, y: 4.8, z: 24.8 }, yaw: 132, pitch: 18, pan: 26 },
    { id: "CAM 1C", nombre: "Pirate Cove",         pos: { x: 17.4, y: 4.8, z: 18.0 }, yaw: 90,  pitch: 15, pan: 16 },
    { id: "CAM 2A", nombre: "Pasillo Oeste",       pos: { x: 17.5, y: 4.8, z: 28.6 }, yaw: 0,   pitch: 14, pan: 10 },
    { id: "CAM 2B", nombre: "Esquina Oeste",       pos: { x: 16.5, y: 4.4, z: 49.8 }, yaw: 192, pitch: 26, pan: 12 },
    { id: "CAM 3",  nombre: "Supply Closet",       pos: { x: 14.2, y: 3.9, z: 36.4 }, yaw: 62,  pitch: 20, pan: 16 },
    { id: "CAM 4A", nombre: "Pasillo Este",        pos: { x: 37.5, y: 4.8, z: 28.6 }, yaw: 0,   pitch: 14, pan: 10 },
    { id: "CAM 4B", nombre: "Esquina Este",        pos: { x: 38.5, y: 4.4, z: 49.8 }, yaw: 168, pitch: 26, pan: 12 },
    { id: "CAM 5",  nombre: "Backstage",           pos: { x: 11.2, y: 3.9, z: 3.6 },  yaw: 54,  pitch: 20, pan: 18 },
    { id: "CAM 6",  nombre: "Cocina (SOLO AUDIO)", audioOnly: true, pos: { x: 48.5, y: 6.5, z: 34.5 }, yaw: 0, pitch: 85, pan: 0 },
    { id: "CAM 7",  nombre: "Corredor de Baños",   pos: { x: 43.5, y: 3.9, z: 4.6 },  yaw: 344, pitch: 15, pan: 14 },
  ],
};
