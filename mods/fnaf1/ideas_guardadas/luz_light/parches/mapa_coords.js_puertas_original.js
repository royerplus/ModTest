  puertas: {
    izq: {
      entidad:  { x: 19.5, y: 1.0, z: 49.0, dir: 3 },
      colision: [
        { x: 19, y: 1, z: 48 }, { x: 19, y: 2, z: 48 }, { x: 19, y: 3, z: 48 },
        { x: 19, y: 1, z: 49 }, { x: 19, y: 2, z: 49 }, { x: 19, y: 3, z: 49 },
      ],
      botonPuerta: { x: 20, y: 2, z: 47 },
      botonLuz:    { x: 20, y: 2, z: 46 },
      lamparaPuerta: { x: 16, y: 5, z: 49 },
      // Separados 1 bloque fuera del plano del velo oscuro (X=17 vs X=18): ¡jamás borran un velo al apagar LIGHT!
      // Y=3 (altura de rostro/pecho del animatrónico) para iluminación dramática superior como en FNAF 1!
      luzPasillo: [
        { x: 17, y: 3, z: 44 },
        { x: 17, y: 2, z: 44 },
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
      lamparaPuerta: { x: 38, y: 5, z: 49 },
      // Separados 1 bloque fuera del plano del velo oscuro (X=37 vs X=36): ¡jamás borran un velo al apagar LIGHT!
      luzPasillo: [
        { x: 37, y: 3, z: 44 },
        { x: 37, y: 2, z: 44 },
        { x: 37, y: 2, z: 48 },
        { x: 37, y: 3, z: 49 },
      ],
    },
  },
