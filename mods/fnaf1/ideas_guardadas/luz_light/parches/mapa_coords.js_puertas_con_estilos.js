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
      // Luz de LIGHT. Todas las posiciones se limpian al apagar; cuáles se prenden y cuántos niveles se le restan
      // al parpadeo lo decide el estilo (LUZ_PASILLO_ESTILO en main.js):
      //   ventana  = sale de toda la ventana/puerta (dintel de afuera, arriba del velo) y baja poco a poco hasta la pared;
      //   original = como estaba: un foco de 15 a un bloque afuera, a la altura de la cara;
      //   corta    = un solo punto en el dintel, 3 niveles abajo (casi no llega a la pared).
      luzPasillo: [
        { x: 18, y: 4, z: 44 },   // [0] ventana (centro)
        { x: 17, y: 2, z: 44 },   // [1] vieja
        { x: 17, y: 2, z: 48 },   // [2] vieja
        { x: 18, y: 4, z: 49 },   // [3] puerta
        { x: 17, y: 3, z: 44 },   // [4] original: ventana
        { x: 17, y: 3, z: 49 },   // [5] original: puerta
        { x: 18, y: 4, z: 43 },   // [6] ventana
        { x: 18, y: 4, z: 45 },   // [7] ventana
        { x: 18, y: 4, z: 48 },   // [8] puerta
      ],
      luzEstilos: {
        ventana: { ventana: [0, 6, 7], puerta: [3, 8], resta: 1 },
        original: { ventana: [4], puerta: [5], resta: 0 },
        corta: { ventana: [0], puerta: [3], resta: 3 },
      },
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
      // Luz de LIGHT: mismos estilos que el lado izquierdo (ver arriba).
      luzPasillo: [
        { x: 36, y: 4, z: 44 },   // [0] ventana (centro)
        { x: 37, y: 2, z: 44 },   // [1] vieja
        { x: 37, y: 2, z: 48 },   // [2] vieja
        { x: 36, y: 4, z: 49 },   // [3] puerta
        { x: 37, y: 3, z: 44 },   // [4] original: ventana
        { x: 37, y: 3, z: 49 },   // [5] original: puerta
        { x: 36, y: 4, z: 43 },   // [6] ventana
        { x: 36, y: 4, z: 45 },   // [7] ventana
        { x: 36, y: 4, z: 48 },   // [8] puerta
      ],
      luzEstilos: {
        ventana: { ventana: [0, 6, 7], puerta: [3, 8], resta: 1 },
        original: { ventana: [4], puerta: [5], resta: 0 },
        corta: { ventana: [0], puerta: [3], resta: 3 },
      },
    },
  },
