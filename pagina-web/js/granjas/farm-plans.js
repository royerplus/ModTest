'use strict';

const FarmPlans = (() => {
  const materials = {
    stone: { name: 'Ladrillos de piedra', block: 'stone_bricks', color: '#8b8b85' },
    deepslate: { name: 'Pizarra profunda pulida', block: 'polished_deepslate', color: '#505155' },
    farmland: { name: 'Tierra de cultivo', block: 'farmland', color: '#765038', height: 15 / 16 },
    water: { name: 'Fuente de agua', block: 'water', color: '#346dc4', height: 0.875 },
    wheat: { name: 'Semillas de trigo', block: 'wheat', color: '#d9b65e', shape: 'wheat' },
    sand: { name: 'Arena', block: 'sand', color: '#dace9a' },
    cane: { name: 'Caña de azúcar', block: 'reeds', color: '#7da960', shape: 'cane' },
    lantern: { name: 'Farol', block: 'lantern', color: '#efb364', shape: 'lantern' },
    chest: { name: 'Cofre', block: 'chest', color: '#bc854b', shape: 'chest' },
    hopper: { name: 'Tolva', block: 'hopper', color: '#626d7a', shape: 'hopper' },
    cactus: { name: 'Cactus', block: 'cactus', color: '#71a065', shape: 'cactus' },
    breaker: { name: 'Bloque de piedra lisa', block: 'smooth_stone', color: '#a5a5a0' },
    bed: { name: 'Cama', block: 'bed', color: '#b8322a', shape: 'bed', transparent: true },
    fletching: { name: 'Mesa de flechas', block: 'fletching_table', color: '#c4b183' },
    glass: { name: 'Cristal', block: 'glass', color: '#b4d6dc', transparent: true },
    lava: { name: 'Cubo de lava', block: 'lava', color: '#e66217', height: 0.875, transparent: true },
    sign: { name: 'Cartel de roble', block: 'standing_sign', color: '#a88753', shape: 'sign', transparent: true },
    leaves: { name: 'Hojas de roble', block: 'oak_leaves', color: '#3b7a22', transparent: true }
  };

  function area(minX, maxX, minZ, maxZ, getBlock) {
    const blocks = [];
    for (let z = minZ; z <= maxZ; z += 1) {
      for (let x = minX; x <= maxX; x += 1) {
        const block = getBlock(x, z);
        if (block) blocks.push(block);
      }
    }
    return blocks;
  }

  function rim(width, depth, y) {
    return area(0, width - 1, 0, depth - 1, (x, z) => (
      x === 0 || z === 0 || x === width - 1 || z === depth - 1 ? tile('stone', x, y, z) : null
    ));
  }

  function tile(material, x, y, z, states) {
    return { material, x, y, z, states };
  }

  function step(title, description, blocks) {
    return { title, description, blocks };
  }

  function lights(width, depth) {
    return [[0, 0], [width - 1, 0], [0, depth - 1], [width - 1, depth - 1]]
      .map(([x, z]) => tile('lantern', x, 1, z));
  }

  const wheatBed = (material, y) => area(1, 9, 1, 9, (x, z) => (
    x === 5 && z === 5 ? null : tile(material, x, y, z)
  ));
  const caneRows = (material, y) => area(1, 7, 1, 9, (x, z) => (
    x % 2 === 1 ? tile(material, x, y, z) : null
  ));
  const cactusPlots = [[2, 3], [5, 3], [2, 5], [5, 5]];

  const farms = [
    {
      id: 'trigo', name: 'Huerto de trigo', glyph: 'T', kind: 'Cosecha manual',
      width: 11, depth: 11, groundOffset: -1, height: 2, accent: '#dab976',
      summary: 'Un huerto de 80 cultivos con una sola fuente de agua y un borde iluminado para caminar alrededor.',
      operation: 'Cosecha el trigo cuando esté dorado y vuelve a plantar las semillas. La fuente central hidrata la tierra hasta cuatro bloques en cada dirección. Usa la azada sobre la tierra y evita saltar sobre los cultivos.',
      gallery: [
        { label: 'VISTA GENERAL', caption: 'Huerto completo con el trigo listo para cosechar', angle: 0.77 },
        { label: 'RIEGO', caption: 'La fuente central y los 80 espacios de cultivo', angle: 0.28, through: 3, pitch: 0.77 },
        { label: 'VISTA TRASERA', caption: 'Recorrido alrededor del huerto y faroles de las esquinas', angle: 3.9 }
      ],
      steps: [
        step('Traza el perímetro', 'Coloca un borde de ladrillos de piedra de 11 × 11 bloques al nivel del suelo.', rim(11, 11, 0)),
        step('Prepara la tierra', 'Labra el interior de 9 × 9 con una azada. Deja libre la casilla del centro para el agua.', wheatBed('farmland', 0)),
        step('Coloca el agua', 'Vierte un cubo de agua en el centro. Conserva un bloque de suelo debajo de la fuente.', [tile('water', 5, 0, 5)]),
        step('Siembra el trigo', 'Planta una semilla en cada casilla de tierra de cultivo. El visor muestra cómo queda cuando madura.', wheatBed('wheat', 1)),
        step('Ilumina el huerto', 'Pon un farol sobre cada esquina del borde.', lights(11, 11))
      ]
    },
    {
      id: 'cana', name: 'Granja de caña de azúcar', glyph: 'C', kind: 'Cosecha manual',
      width: 9, depth: 11, groundOffset: -1, height: 2, accent: '#a6c081',
      summary: 'Cuatro filas de caña de azúcar con dos canales de agua y un pasillo central para cosechar.',
      operation: 'Al cosechar, rompe los tramos superiores y deja la caña de abajo plantada. Usa el pasillo central y el borde exterior para alcanzar las cuatro filas.',
      gallery: [
        { label: 'VISTA GENERAL', caption: 'Las cuatro filas de caña y el paso central', angle: 0.72 },
        { label: 'CANALES', caption: 'Arena y agua con el pasillo en el centro', angle: 0.1, through: 3, pitch: 0.81 },
        { label: 'VISTA TRASERA', caption: 'Acceso desde el borde opuesto', angle: 3.7 }
      ],
      steps: [
        step('Marca el borde y el pasillo', 'Construye un borde de 9 × 11. Coloca la pizarra en el centro, a lo largo del huerto.', [
          ...rim(9, 11, 0), ...area(4, 4, 1, 9, (x, z) => tile('deepslate', x, 0, z))
        ]),
        step('Prepara las cuatro hileras', 'Coloca una fila de arena a cada lado de los dos canales vacíos. Cada fila tiene nueve bloques.', caneRows('sand', 0)),
        step('Llena los canales', 'Coloca fuentes de agua en las dos hileras libres. El suelo debajo de los canales mantiene el agua al nivel de la arena.', [
          ...area(2, 2, 1, 9, (x, z) => tile('water', x, 0, z)),
          ...area(6, 6, 1, 9, (x, z) => tile('water', x, 0, z))
        ]),
        step('Planta la caña', 'Planta la caña sobre la arena que toca el agua. Deja espacio libre arriba para que crezca.', caneRows('cane', 1)),
        step('Coloca los faroles', 'Un farol en cada esquina marca los accesos al huerto.', lights(9, 11))
      ]
    },
    {
      id: 'cactus', name: 'Granja automática de cactus', glyph: 'X', kind: 'Recolección automática',
      width: 9, depth: 9, groundOffset: 0, height: 6, accent: '#91baa0',
      flow: { step: 3, y: 2, xMin: 1, xMax: 7, zMin: 1, zMax: 7 },
      summary: 'Cuatro cactus con un sistema de corte por bloque y un canal de agua que lleva la cosecha al cofre.',
      operation: 'Cuando crece el segundo tramo de un cactus, el bloque contiguo lo rompe. El agua conduce los objetos que caen al canal hasta las tolvas. Recoge el cactus desde el cofre bajo el lado sur.',
      gallery: [
        { label: 'VISTA GENERAL', caption: 'Granjas de cactus sobre el canal de recolección', angle: 0.52 },
        { label: 'RECOLECCIÓN', caption: 'Vista en corte de las tolvas conectadas al cofre central', angle: 0.23, through: 2, pitch: 0.53, cutaway: true },
        { label: 'CORTE', caption: 'Los bloques de piedra quedan a la altura del segundo tramo', angle: 3.5 }
      ],
      steps: [
        step('Levanta la bandeja', 'Construye la base elevada y su borde. Deja libre la última fila interior del suelo para las tolvas.', [
          ...[[0, 0], [8, 0], [0, 8], [8, 8]].map(([x, z]) => tile('stone', x, 0, z)),
          ...rim(9, 9, 1), ...rim(9, 9, 2),
          ...area(1, 7, 1, 6, (x, z) => tile('stone', x, 1, z))
        ]),
        step('Conecta las tolvas al cofre', 'Pon el cofre debajo de la fila central del extremo sur. Apunta la tolva central hacia abajo y las demás hacia la tolva central.', [
          tile('chest', 4, 0, 7, { 'minecraft:cardinal_direction': 'south' }),
          ...[4, 3, 5, 2, 6, 1, 7].map((x) => tile('hopper', x, 1, 7, { facing_direction: x === 4 ? 0 : x < 4 ? 5 : 4 }))
        ]),
        step('Haz las bases para la arena', 'Sobre el fondo de la bandeja, coloca cuatro apoyos de pizarra y encima un bloque de arena por apoyo.', [
          ...cactusPlots.map(([x, z]) => tile('deepslate', x, 2, z)),
          ...cactusPlots.map(([x, z]) => tile('sand', x, 3, z))
        ]),
        step('Abre el canal de agua', 'Pon las siete fuentes en el lado opuesto al cofre. El agua fluye hacia la fila de tolvas.', area(1, 7, 1, 1, (x, z) => tile('water', x, 2, z))),
        step('Planta cuatro cactus', 'Coloca un cactus sobre cada bloque de arena y conserva el espacio libre a sus lados.', cactusPlots.map(([x, z]) => tile('cactus', x, 4, z))),
        step('Agrega los bloques de corte', 'Coloca cada bloque de piedra lisa junto al espacio del segundo tramo del cactus. Usa un bloque temporal para apoyarte y retíralo después.', cactusPlots.map(([x, z]) => tile('breaker', x + 1, 5, z)))
      ]
    },
    {
      id: 'hierro', name: 'Granja automática de hierro', glyph: 'H', kind: 'Recolección automática',
      width: 11, depth: 11, groundOffset: 0, height: 10, accent: '#d87a4a',
      flow: [
        { step: 4, y: 7, xMin: 1, xMax: 9, zMin: 1, zMax: 7 },
        { step: 4, y: 6, xMin: 1, xMax: 7, zMin: 8, zMax: 9 }
      ],
      summary: 'Diseño compacto para Bedrock 1.21+ con 20 camas, 20 mesas de flechas, corrientes de agua en dos niveles y cámara de lava segura.',
      operation: 'Lleva 20 aldeanos adultos (sin túnica verde) a la sala interior para que se vinculen a las 20 camas y mesas de flechas. Los gólems aparecerán arriba, el agua los arrastrará hacia la esquina de lava y los lingotes caerán al cofre inferior. Construye a más de 96 bloques de cualquier otra aldea.',
      gallery: [
        { label: 'VISTA GENERAL', caption: 'Plataforma elevada con agua, borde de hojas y cámara de lava visible en la esquina', angle: 0.62, pitch: 0.54 },
        { label: 'ALDEANOS Y CAMAS', caption: 'Las 20 camas rojas, 20 mesas de flechas y el sistema de recolección', angle: 0.56, through: 3, pitch: 0.56 },
        { label: 'CÁMARA DE LAVA', caption: 'Esquina panorámica de cristal con lava suspendida sobre carteles y tolvas al cofre', angle: 0.72, pitch: 0.38 }
      ],
      steps: [
        step('Construye la base y la recolección', 'Coloca el suelo de 11 × 11 con pilares de pizarra en las esquinas, el cofre en la esquina sureste y la cadena de 7 tolvas conectadas.', [
          ...area(0, 10, 0, 10, (x, z) => tile(
            (x === 0 || x === 10) && (z === 0 || z === 10) ? 'deepslate' : 'stone', x, 0, z
          )),
          ...[1, 2, 3, 4, 5].flatMap((y) => [[0, 0], [10, 0], [0, 10], [10, 10]].map(([x, z]) => tile('deepslate', x, y, z))),
          tile('chest', 9, 1, 9, { 'minecraft:cardinal_direction': 'south' }),
          ...[2, 3, 4].map((y) => tile('hopper', 9, y, 9, { facing_direction: 0 })),
          tile('hopper', 9, 5, 9, { facing_direction: 0 }),
          tile('hopper', 8, 5, 9, { facing_direction: 5 }),
          tile('hopper', 9, 5, 8, { facing_direction: 3 }),
          tile('hopper', 8, 5, 8, { facing_direction: 5 })
        ]),
        step('Coloca las 20 camas', 'Distribuye cuatro filas de cinco camas sobre la base. Todas quedan dentro del rango vertical para que los aldeanos se vinculen en Bedrock.', [
          ...[1, 2, 3, 4, 5].flatMap((z) => [1, 3, 6, 8].map((x) => tile('bed', x, 1, z, { direction: 1 })))
        ]),
        step('Arma la sala de aldeanos y 20 mesas', 'Levanta el piso de pizarra sobre las camas, rodea la sala con 20 mesas de flechas, cierra arriba con cristal e ilumina con cuatro faroles.', [
          ...area(1, 7, 1, 7, (x, z) => tile('deepslate', x, 2, z)),
          ...[[1, 1], [7, 1], [1, 7], [7, 7]].map(([x, z]) => tile('deepslate', x, 3, z)),
          ...[2, 3, 4, 5, 6].map((x) => tile('fletching', x, 3, 1)),
          ...[2, 3, 4, 5, 6].map((x) => tile('fletching', x, 3, 7)),
          ...[2, 3, 4, 5, 6].map((z) => tile('fletching', 1, 3, z)),
          ...[2, 3, 4, 5, 6].map((z) => tile('fletching', 7, 3, z)),
          ...[[2, 2], [6, 2], [2, 6], [6, 6]].map(([x, z]) => tile('lantern', x, 3, z)),
          ...area(1, 7, 1, 7, (x, z) => (
            x === 1 || x === 7 || z === 1 || z === 7 ? tile('glass', x, 4, z) : null
          ))
        ]),
        step('Levanta la plataforma y el canal', 'Cierra el techo de los aldeanos con la plataforma de aparición, forma el canal de dos bloques hacia las tolvas y deja cristal en la esquina de corte.', [
          ...area(1, 7, 8, 9, (x, z) => tile('stone', x, 5, z)),
          ...area(1, 9, 10, 10, (x, z) => tile('stone', x, 5, z)),
          ...[8, 9].flatMap((z) => [tile('stone', 0, 5, z), tile('stone', 10, 5, z)]),
          ...area(1, 9, 1, 7, (x, z) => tile('stone', x, 6, z)),
          ...[6, 7].flatMap((y) => area(0, 10, 0, 10, (x, z) => {
            if (x !== 0 && x !== 10 && z !== 0 && z !== 10) return null;
            const windowSpot = (x === 10 && z >= 8) || (z === 10 && x >= 8);
            return tile(windowSpot ? 'glass' : 'stone', x, y, z);
          })),
          ...rim(11, 11, 8)
        ]),
        step('Coloca las corrientes de agua', 'Pon nueve fuentes de agua en el borde norte de la plataforma y dos en el extremo oeste del canal para empujar a los gólems hacia la esquina.', [
          ...area(1, 9, 1, 1, (x, z) => tile('water', x, 7, z)),
          tile('water', 1, 6, 8),
          tile('water', 1, 6, 9)
        ]),
        step('Instala la lava y cubre con hojas', 'Coloca tres carteles de roble que sostienen la lava en la esquina a la altura del gólem y cubre todo el borde superior con hojas de roble para evitar apariciones fuera.', [
          tile('sign', 9, 6, 9, { ground_sign_direction: 0 }),
          tile('sign', 8, 7, 9, { ground_sign_direction: 4 }),
          tile('sign', 9, 7, 8, { ground_sign_direction: 8 }),
          tile('lava', 9, 7, 9),
          ...area(0, 10, 0, 10, (x, z) => (
            x === 0 || x === 10 || z === 0 || z === 10 ? tile('leaves', x, 9, z) : null
          ))
        ])
      ]
    }
  ];

  for (const farm of farms) {
    farm.steps.forEach(({ blocks }, index) => {
      blocks.forEach((block) => {
        block.step = index;
        block.key = [block.x, block.y, block.z].join(',');
      });
    });
    farm.blocks = farm.steps.flatMap(({ blocks }) => blocks);
  }

  return { farms, materials, packFile: 'descargas/granjas/Granjas-Bedrock-Archive.mcpack' };
})();

if (typeof module !== 'undefined') module.exports = FarmPlans;
