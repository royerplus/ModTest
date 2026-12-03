'use strict';

/* ==========================================================================
   DATOS DEL CATÁLOGO DE MODS — MINECRAFT BEDROCK EDITION
   Para usar imágenes reales en cualquier portada o captura, agrega:
   src: "ruta/a/tu-imagen.webp"
   ========================================================================== */
const MODS_DATA = [
  {
    id: 'fnaf1-oficina',
    index: '01',
    glyph: 'F',
    featured: true,
    name: 'FNAF 1 — Oficina Interactiva',
    category: 'Biomas & Mundo',
    version: 'Bedrock 1.21.100+',
    latestTag: 'v1.1.1',
    format: '.mcaddon',
    size: '8.5 MB',
    sizeMB: 8.5,
    downloads: '2.4K',
    downloadsNum: 2400,
    rating: '4.9',
    updatedAt: 'Hoy',
    fpsScore: 4,
    fpsImpact: 'Estable (modelos 3D optimizados)',
    platforms: 'Windows · Android · iOS',
    experiments: 'Script API (@minecraft/server 2.6)',
    resolution: 'Texturas pixel-art 16×16',
    apiEngine: 'Script API + entidades personalizadas',
    author: 'Bedrock Archive',
    tags: ['Five Nights at Freddy\'s', 'Pizzería completa', 'Animatrónicos', 'Terror', 'Script API'],
    summary:
      'La oficina de Freddy Fazbear\'s Pizza con puertas blindadas animadas, botones de luz, monitor de cámaras, ventilador, energía y reloj, más la pizzería completa para recorrer.',
    fullDescription: [
      'FNAF 1 — Oficina Interactiva recrea en Minecraft Bedrock la oficina de seguridad de Freddy Fazbear\'s Pizza con todo lo que la hace reconocible: puertas blindadas animadas, botones de luz con parpadeo, monitor de cámaras, ventilador, póster, cupcake, indicador de energía y reloj.',
      'El paquete incluye la pizzería completa para explorar: arco de BIENVENIDOS, vestíbulo con máquinas recreativas y vitrinas de premios, comedor de fiesta, escenario con bocinas y reflectores, baños, cocina, backstage, armario de limpieza y la fachada con el estacionamiento.',
      'Freddy, Bonnie, Chica, Foxy y Golden Freddy son entidades propias con inteligencia artificial por Script API, recorridos entre salas, cinemáticas y voz con subtítulos. Todo ello con más de 600 texturas pixel-art, 214 modelos 3D y 100 sonidos.'
    ],
    features: [
      { title: 'Oficina totalmente interactiva', desc: 'Puertas blindadas animadas, luces con parpadeo, monitor de cámaras y control de energía como en el juego.' },
      { title: 'Pizzería completa', desc: 'Vestíbulo, comedor, escenario, baños, cocina y backstage construidos con 165 bloques personalizados.' },
      { title: 'Animatrónicos con IA', desc: 'Freddy, Bonnie, Chica, Foxy y Golden Freddy se mueven entre salas con scripts propios y animaciones 3D.' },
      { title: 'Sonido y subtítulos', desc: 'Más de 100 sonidos, llamadas de teléfono guionizadas y voz con subtítulos en pantalla.' }
    ],
    versions: [
      { version: 'v1.1.1 Estable', mcVersion: '1.21.100+', date: 'Hoy', size: '8.5 MB', notes: 'Oficina interactiva, pizzería completa y animatrónicos con IA. Incluye Behavior Pack y Resource Pack en un solo archivo.', recommended: true, downloadUrl: 'descargas/mods/FNAF1_Oficina.mcaddon', downloadName: 'FNAF1_Oficina.mcaddon' }
    ],
    installNote: 'Abre el archivo .mcaddon con Minecraft Bedrock para importar el Behavior Pack y el Resource Pack, actívalos ambos en tu mundo y habilita los trucos. El paquete usa Script API (@minecraft/server 2.6).',
    gallery: [
      { label: 'PORTADA', caption: 'Arco de BIENVENIDOS en el vestíbulo de la pizzería', src: 'assets/mods/fnaf1/portada-arco.webp' },
      { label: 'CAPTURA 01', caption: 'Fachada y entrada desde el estacionamiento', src: 'assets/mods/fnaf1/fachada.webp' },
      { label: 'CAPTURA 02', caption: 'Maqueta sin techo del edificio completo', src: 'assets/mods/fnaf1/maqueta.webp' },
      { label: 'CAPTURA 03', caption: 'Comedor con mesas de fiesta y banderines', src: 'assets/mods/fnaf1/comedor.webp' },
      { label: 'CAPTURA 04', caption: 'Escenario con bocinas, estrellas y reflectores', src: 'assets/mods/fnaf1/escenario.webp' },
      { label: 'CAPTURA 05', caption: 'Mostrador y vitrinas del vestíbulo', src: 'assets/mods/fnaf1/mostrador.webp' }
    ]
  },
  {
    id: 'monolith-shader',
    index: '02',
    glyph: 'M',
    featured: true,
    name: 'Monolith Shader B&W',
    category: 'Shaders & RTX',
    version: 'Bedrock 1.21.50+',
    latestTag: 'v2.4',
    format: '.mcpack',
    size: '4.2 MB',
    sizeMB: 4.2,
    downloads: '148.2K',
    downloadsNum: 148200,
    rating: '4.9',
    updatedAt: 'Hace 2 días',
    fpsScore: 5,
    fpsImpact: 'Ligero (60+ FPS)',
    platforms: 'Android · iOS · Windows',
    experiments: 'RenderDragon Deferred / Gráficos vibrantes',
    resolution: 'Mapas de sombras 2048px',
    apiEngine: 'RenderDragon PBR',
    author: 'KuroVoxel Studio',
    tags: ['Monocromo', 'Sombras nítidas', '60 FPS', 'Sin lag', 'Agua limpia'],
    summary:
      'Iluminación direccional de alto contraste, sombras arquitectónicas definidas y niebla volumétrica monocromática pensada para destacar cada bloque sin ruido visual.',
    fullDescription: [
      'Monolith Shader B&W transforma la atmósfera de Minecraft Bedrock mediante una curva de exposición calibrada en negro profundo y blanco limpio, resaltando el relieve de las construcciones sin saturar colores ni fatigar la vista.',
      'A diferencia de los shaders pesados que saturan GPU móviles, su pipeline diferido optimiza el muestreo de sombras direccionales y reflejos especulares en agua y bloques pulidos para mantener fluidez constante de 60 FPS en gama media.',
      'Incluye presets automáticos para el ciclo día/noche: amaneceres con haces de luz nítidos, mediodías de contraste editorial y noches profundas donde antorchas, linternas del alma y faros actúan como puntos focales limpios.'
    ],
    features: [
      { title: 'Sombras direccionales limpias', desc: 'Proyección paralela sin parpadeo en bordes de bloques durante el movimiento del sol.' },
      { title: 'Agua reflectiva minimalista', desc: 'Ondulación suave en superficie y transparencia graduada según la profundidad.' },
      { title: 'Niebla de distancia progresiva', desc: 'Separa planos lejanos de montañas y estructuras para mayor sensación de escala.' },
      { title: 'Perfil móvil de bajo consumo', desc: 'Reduce automáticamente pasos volumétricos en Android/iOS para cuidar batería y temperatura.' }
    ],
    versions: [
      { version: 'v2.4 Stable', mcVersion: '1.21.50+', date: '20 Nov 2026', size: '4.2 MB', notes: 'Soporte completo para Gráficos Vibrantes y corrección de bordes en agua.', recommended: true },
      { version: 'v2.3 Lite Mobile', mcVersion: '1.21.20+', date: '04 Nov 2026', size: '2.9 MB', notes: 'Versión optimizada para 4 GB RAM con sombras medias a 60 FPS estables.', recommended: false },
      { version: 'v2.0 Legacy', mcVersion: '1.20.80+', date: '18 Oct 2026', size: '3.6 MB', notes: 'Compilación clásica compatible con compilaciones anteriores de RenderDragon.', recommended: false }
    ],
    installNote: 'Importa el .mcpack, actívalo en Recursos Globales y habilita Gráficos Diferidos o Vibrantes en Ajustes de Video.',
    gallery: [
      { label: 'PORTADA', caption: 'Monolito bajo iluminación direccional de alto contraste', scene: 'shader-cover' },
      { label: 'CAPTURA 01', caption: 'Sombras proyectadas al amanecer sobre pilares voxel', scene: 'shader-shadows' },
      { label: 'CAPTURA 02', caption: 'Reflejos limpios en estanque arquitectónico', scene: 'shader-water' },
      { label: 'CAPTURA 03', caption: 'Contraste nocturno con iluminación focal de linternas', scene: 'shader-night' },
      { label: 'CAPTURA 04', caption: 'Niebla volumétrica entre cordilleras de pizarra', scene: 'shader-fog' },
      { label: 'CAPTURA 05', caption: 'Interior subterráneo con haces de luz por tragaluz', scene: 'shader-interior' }
    ]
  },
  {
    id: 'aetheris-biomes',
    index: '03',
    glyph: 'A',
    featured: true,
    name: 'Aetheris — Expansión de Biomas',
    category: 'Biomas & Mundo',
    version: 'Bedrock 1.21.40+',
    latestTag: 'v3.1',
    format: '.mcaddon',
    size: '18.6 MB',
    sizeMB: 18.6,
    downloads: '112.4K',
    downloadsNum: 112400,
    rating: '4.8',
    updatedAt: 'Hace 5 días',
    fpsScore: 4,
    fpsImpact: 'Estable (60 FPS)',
    platforms: 'Android · iOS · Windows · Consola',
    experiments: 'Funciones de creador próximas + API Beta',
    resolution: 'Texturas 16×16 Vanilla+',
    apiEngine: 'WorldGen + Script API 1.15',
    author: 'Norden Craft',
    tags: ['Biomas', 'Generación de mundo', 'Cuevas', 'Supervivencia', 'Vanilla+'],
    summary:
      'Siete biomas nuevos integrados en el mundo normal: acantilados de pizarra negra, bosques pálidos de altura, valles brumosos y cavernas de basalto geométrico.',
    fullDescription: [
      'Aetheris reimagina la exploración del Overworld añadiendo siete biomas inéditos que respetan la escala cúbica de Minecraft mientras introducen perfiles geográficos mucho más dramáticos y ordenados.',
      'Cada bioma cuenta con su propia tabla de generación de menas, flora exclusiva en paleta sobria, partículas ambientales discretas y transiciones naturales hacia biomas vanilla para evitar cortes bruscos entre chunks.',
      'Incluye 14 bloques de construcción nuevos (pizarra pulida, basalto estriado, madera ceniza y linternas de cuarzo) completamente crafteables en supervivencia.'
    ],
    features: [
      { title: '7 biomas con clima propio', desc: 'Desde Valles de Ceniza hasta Mesetas Albinas con transiciones suaves entre chunks.' },
      { title: 'Cavernas de basalto geométrico', desc: 'Formaciones hexagonales subterráneas con yacimientos ricos en hierro y amatista.' },
      { title: '14 bloques arquitectónicos', desc: 'Texturas 16×16 de alto contraste diseñadas para construcción moderna y brutalista.' },
      { title: 'Compatible con mundos existentes', desc: 'Genera los nuevos biomas al explorar zonas nuevas sin dañar construcciones previas.' }
    ],
    versions: [
      { version: 'v3.1 Full WorldGen', mcVersion: '1.21.40+', date: '17 Nov 2026', size: '18.6 MB', notes: 'Añade Mesetas Albinas y mejora densidad de árboles altos en bosques pálidos.', recommended: true },
      { version: 'v3.0 Core', mcVersion: '1.21.20+', date: '29 Oct 2026', size: '16.9 MB', notes: 'Lanzamiento mayor con 6 biomas completos y mesas de crafteo actualizadas.', recommended: false },
      { version: 'v2.6 Light Biomes', mcVersion: '1.20.80+', date: '02 Oct 2026', size: '12.4 MB', notes: 'Sin partículas ambientales adicionales para dispositivos de gama baja.', recommended: false }
    ],
    installNote: 'Abre el archivo .mcaddon para importar Behavior y Resource Pack automáticamente y actívalos ambos en tu mundo.',
    gallery: [
      { label: 'PORTADA', caption: 'Valle de Pizarra con arcos de piedra monumentales', scene: 'biome-cover' },
      { label: 'CAPTURA 01', caption: 'Bosque pálido con troncos altos y copa limpia', scene: 'biome-forest' },
      { label: 'CAPTURA 02', caption: 'Acantilados escalonados y cascadas verticales', scene: 'biome-cliffs' },
      { label: 'CAPTURA 03', caption: 'Cavernas basálticas iluminadas con cuarzo blanco', scene: 'biome-cave' },
      { label: 'CAPTURA 04', caption: 'Mirador natural sobre nubes bajas al amanecer', scene: 'biome-peak' },
      { label: 'CAPTURA 05', caption: 'Muestrario completo de bloques de pizarra y ceniza', scene: 'biome-blocks' }
    ]
  },
  {
    id: 'obsidian-combat',
    index: '04',
    glyph: 'O',
    featured: true,
    name: 'Obsidian Combat & Katana Animations',
    category: 'Combate & Armas',
    version: 'Bedrock 1.21+',
    latestTag: 'v1.9',
    format: '.mcaddon',
    size: '6.8 MB',
    sizeMB: 6.8,
    downloads: '204.5K',
    downloadsNum: 204500,
    rating: '4.9',
    updatedAt: 'Ayer',
    fpsScore: 5,
    fpsImpact: 'Cero pérdida de FPS',
    platforms: 'Android · iOS · Windows',
    experiments: 'Capacidades de creador de días festivos',
    resolution: 'Animaciones 60 Hz',
    apiEngine: 'Molang + Script API',
    author: 'RoninBedrock',
    tags: ['Combate', 'Katanas', 'Parry', 'Animaciones', 'Primera persona'],
    summary:
      'Sistema de combate técnico con animaciones en primera y tercera persona, katanas forjables en supervivencia, parry preciso y estelas de corte limpias.',
    fullDescription: [
      'Obsidian Combat eleva el ritmo de batalla en Minecraft Bedrock introduciendo combos de tres golpes encadenados, cancelación mediante esquiva lateral y bloqueo activo con ventana de parry perfecto.',
      'Todas las armas del set (Katana de Hierro Negro, Odachi de Obsidiana, Tanto ligero y Espada Larga) poseen animaciones fluidas de desenfundado, impacto y reposo tanto en primera persona como visibles para otros jugadores en multijugador.',
      'El control táctil en celular incorpora un botón contextual limpio para guardia y dash, evitando llenar la pantalla de controles invasivos.'
    ],
    features: [
      { title: 'Combos de 3 tiempos', desc: 'Cada ataque enlaza postura, giro de cámara suave y estela geométrica limpia.' },
      { title: 'Parry y contraataque', desc: 'Bloquear justo antes del impacto anula el daño y abre ventana de golpe crítico.' },
      { title: 'Esquiva direccional ágil', desc: 'Desplazamiento corto con invulnerabilidad breve ideal para jefes y PvP.' },
      { title: 'Multijugador sincronizado', desc: 'Todas las poses y cortes se ven en tiempo real en servidores locales y Realms.' }
    ],
    versions: [
      { version: 'v1.9 Definitive', mcVersion: '1.21.50+', date: '21 Nov 2026', size: '6.8 MB', notes: 'Añade Odachi de Obsidiana y mejora precisión del parry en controles táctiles.', recommended: true },
      { version: 'v1.8 Balance Patch', mcVersion: '1.21.20+', date: '08 Nov 2026', size: '6.4 MB', notes: 'Ajuste de enfriamiento de dash y compatibilidad con escudos vanilla.', recommended: false },
      { version: 'v1.5 Classic', mcVersion: '1.20.80+', date: '12 Oct 2026', size: '5.5 MB', notes: 'Set base de 3 katanas con animaciones en primera persona.', recommended: false }
    ],
    installNote: 'Requiere activar las opciones experimentales de Script API y Capacidades de Creador en los ajustes del mundo.',
    gallery: [
      { label: 'PORTADA', caption: 'Duelo con estela de corte en primera persona', scene: 'combat-cover' },
      { label: 'CAPTURA 01', caption: 'Postura de guardia alta y ventana de parry perfecto', scene: 'combat-parry' },
      { label: 'CAPTURA 02', caption: 'Secuencia de 3 golpes con arco diagonal limpio', scene: 'combat-combo' },
      { label: 'CAPTURA 03', caption: 'Mesa de forja y variantes de acero oscuro', scene: 'combat-forge' },
      { label: 'CAPTURA 04', caption: 'Esquiva lateral ágil con rastro monocromo', scene: 'combat-dash' },
      { label: 'CAPTURA 05', caption: 'Vista en tercera persona de katana envainada', scene: 'combat-third' }
    ]
  },
  {
    id: 'minimal-hud',
    index: '05',
    glyph: 'U',
    featured: false,
    name: 'Minimal HUD & Clean UI',
    category: 'Interfaz / HUD',
    version: 'Bedrock 1.20.80+',
    latestTag: 'v4.0',
    format: '.mcpack',
    size: '1.9 MB',
    sizeMB: 1.9,
    downloads: '94.7K',
    downloadsNum: 94700,
    rating: '4.9',
    updatedAt: 'Hace 1 semana',
    fpsScore: 5,
    fpsImpact: 'Mejora respuesta de UI',
    platforms: 'Android · iOS · Windows · Consola',
    experiments: 'No requiere (100% logros activos)',
    resolution: 'Vectores UI 4K nítidos',
    apiEngine: 'JSON UI Nativa',
    author: 'Atelier UI',
    tags: ['Interfaz', 'HUD negro', 'Sin logros bloqueados', 'Móvil', 'Minimalista'],
    summary:
      'Rediseño integral de menús, barra rápida, inventario, ajustes y controles táctiles en negro carbón y blanco puro con bordes de 1 píxel.',
    fullDescription: [
      'Minimal HUD & Clean UI reemplaza las ventanas grises tradicionales de Bedrock por una interfaz inspirada en diseño editorial oscuro: fondos negro mate translúcidos, líneas divisoras finas y jerarquía tipográfica inmediata.',
      'Al ser únicamente un Resource Pack (.mcpack), mantiene tus logros de Xbox/Bedrock intactos y funciona sin restricciones en servidores públicos y Realms.',
      'En dispositivos móviles reduce la opacidad y tamaño visual de los botones táctiles para liberar hasta un 25% más de campo de visión mientras juegas.'
    ],
    features: [
      { title: '100% compatible con logros', desc: 'Solo modifica JSON de interfaz y texturas; no altera mecánicas del mundo.' },
      { title: 'Inventario y crafteo rápido', desc: 'Grilla de alto contraste con acceso directo a recetas y botón de vaciado rápido.' },
      { title: 'HUD táctil discreto', desc: 'Controles translúcidos finos diseñados específicamente para pantallas de celular.' },
      { title: 'Menú de pausa compacto', desc: 'Muestra coordenadas, hora del mundo y ajustes rápidos sin tapar toda la vista.' }
    ],
    versions: [
      { version: 'v4.0 Obsidian UI', mcVersion: '1.21.50+', date: '15 Nov 2026', size: '1.9 MB', notes: 'Soporte para nuevas pantallas de creación de mundo y mejoras táctiles.', recommended: true },
      { version: 'v3.6 Classic Dark', mcVersion: '1.21.0+', date: '22 Oct 2026', size: '1.7 MB', notes: 'Ajuste de legibilidad en pantallas OLED y barras de experiencia.', recommended: false }
    ],
    installNote: 'Solo activa el Resource Pack en Recursos Globales. Funciona en servidores, Realms y mundos con logros.',
    gallery: [
      { label: 'PORTADA', caption: 'HUD limpio durante exploración nocturna', scene: 'ui-cover' },
      { label: 'CAPTURA 01', caption: 'Inventario y mesa de crafteo con bordes finos de 1px', scene: 'ui-inventory' },
      { label: 'CAPTURA 02', caption: 'Menú de pausa minimalista sobre vista translúcida', scene: 'ui-pause' },
      { label: 'CAPTURA 03', caption: 'Controles táctiles limpios para celular', scene: 'ui-touch' },
      { label: 'CAPTURA 04', caption: 'Pantalla de creación de mundo estilo archivo', scene: 'ui-stats' },
      { label: 'CAPTURA 05', caption: 'Hotbar minimalista y barra de vida monocroma', scene: 'ui-hotbar' }
    ]
  },
  {
    id: 'forgotten-ruins',
    index: '06',
    glyph: 'F',
    featured: false,
    name: 'Forgotten Ruins & Structures',
    category: 'Biomas & Mundo',
    version: 'Bedrock 1.21+',
    latestTag: 'v2.2',
    format: '.mcaddon',
    size: '14.1 MB',
    sizeMB: 14.1,
    downloads: '78.3K',
    downloadsNum: 78300,
    rating: '4.7',
    updatedAt: 'Hace 9 días',
    fpsScore: 4,
    fpsImpact: 'Ligero',
    platforms: 'Android · iOS · Windows',
    experiments: 'Ninguno requerido en 1.21+',
    resolution: 'Estructuras Jigsaw',
    apiEngine: 'Structure Feature API',
    author: 'Monolith Builders',
    tags: ['Estructuras', 'Mazmorras', 'Exploración', 'Arquitectura', 'Loot'],
    summary:
      'Más de 40 estructuras arquitectónicas generadas de forma natural en el mundo: santuarios brutalistas, puentes de cañón, obeliscos y bibliotecas enterradas.',
    fullDescription: [
      'Forgotten Ruins puebla las llanuras, desiertos, montañas y océanos de Minecraft Bedrock con monumentos y ruinas sobrias que invitan a ser exploradas o restauradas como base principal.',
      'Todas las estructuras están construidas exclusivamente con bloques de la paleta base del juego y variantes de piedra profunda, manteniendo coherencia estética total sin elementos recargados.',
      'Incluye cámaras ocultas con puzles simples de redstone, pasadizos bajo escaleras y tablas de botín equilibradas para acompañar la progresión normal de supervivencia.'
    ],
    features: [
      { title: '42 estructuras únicas', desc: 'Desde pequeños santuarios de camino hasta complejos subterráneos multinivel.' },
      { title: 'Integración natural al terreno', desc: 'Base adaptativa automática para evitar estructuras flotantes en pendientes.' },
      { title: 'Puzles de redstone integrados', desc: 'Mecanismos discretos de pistones y lectores para abrir cámaras selladas.' },
      { title: 'Ideal para bases de jugador', desc: 'Espacios amplios, simétricos y limpios listos para habitar en supervivencia.' }
    ],
    versions: [
      { version: 'v2.2 Horizon Pack', mcVersion: '1.21.40+', date: '11 Nov 2026', size: '14.1 MB', notes: 'Añade 8 puentes monumentales en cañones y mejora generación costera.', recommended: true },
      { version: 'v2.0 Foundations', mcVersion: '1.21.0+', date: '18 Oct 2026', size: '12.8 MB', notes: 'Reescritura completa sin necesidad de toggles experimentales.', recommended: false }
    ],
    installNote: 'No necesita experimentos en Bedrock 1.21+. Solo activa el add-on en tu mundo antes de explorar áreas nuevas.',
    gallery: [
      { label: 'PORTADA', caption: 'Santuario brutalista de piedra profunda en llanura', scene: 'ruins-cover' },
      { label: 'CAPTURA 01', caption: 'Puente colgante de piedra cruzando un cañón', scene: 'ruins-bridge' },
      { label: 'CAPTURA 02', caption: 'Biblioteca enterrada iluminada por tragaluz superior', scene: 'ruins-library' },
      { label: 'CAPTURA 03', caption: 'Obelisco partido con escalinata simétrica', scene: 'ruins-obelisk' },
      { label: 'CAPTURA 04', caption: 'Interior de cámara sellada con puerta de pistones', scene: 'ruins-vault' },
      { label: 'CAPTURA 05', caption: 'Faro antiguo abandonado en acantilado costero', scene: 'ruins-lighthouse' }
    ]
  },
  {
    id: 'realism-physics',
    index: '07',
    glyph: 'R',
    featured: false,
    name: 'Realism Survival & Physics',
    category: 'Combate & Armas',
    version: 'Bedrock 1.21.20+',
    latestTag: 'v1.6',
    format: '.mcaddon',
    size: '9.4 MB',
    sizeMB: 9.4,
    downloads: '131.0K',
    downloadsNum: 131000,
    rating: '4.8',
    updatedAt: 'Hace 4 días',
    fpsScore: 4,
    fpsImpact: 'Moderado (ajustable)',
    platforms: 'Android · iOS · Windows',
    experiments: 'API Beta (Script API)',
    resolution: 'Física de entidades 30 Hz',
    apiEngine: 'Bedrock Script API',
    author: 'Kinetik Lab',
    tags: ['Físicas', 'Árboles', 'Iluminación en mano', 'Inmersión', 'Configurable'],
    summary:
      'Tala física con caída completa de árboles, fragmentación limpia de bloques al picar, antorchas dinámicas en mano y panel interno de optimización.',
    fullDescription: [
      'Realism Survival & Physics añade peso táctil y respuesta física al interactuar con el entorno de Minecraft Bedrock sin romper el flujo rápido de construcción y minería.',
      'Al talar la base de un árbol, el tronco entero se inclina y colapsa en dirección al golpe antes de transformarse en troncos recogibles; al picar piedra u obsidiana, fragmentos cúbicos responden a la gravedad durante un instante.',
      'Integra un menú in-game ejecutable con /function physics:config para activar o desactivar cada módulo individualmente según la potencia de tu teléfono o PC.'
    ],
    features: [
      { title: 'Caída articulada de árboles', desc: 'Tala realista por gravedad respetando hojas y madera conectada.' },
      { title: 'Fragmentos de bloques 3D', desc: 'Microcubos limpios al romper bloques con tiempo de desaparición ajustable.' },
      { title: 'Luz dinámica en mano', desc: 'Sostener antorchas, linternas o piedra luminosa ilumina túneles al instante.' },
      { title: 'Panel de rendimiento móvil', desc: 'Activa modo Eco para limitar entidades activas simultáneas y mantener 60 FPS.' }
    ],
    versions: [
      { version: 'v1.6 Kinetic', mcVersion: '1.21.40+', date: '18 Nov 2026', size: '9.4 MB', notes: 'Optimización de luz dinámica en mano secundaria y nuevo modo Eco móvil.', recommended: true },
      { version: 'v1.4 Core', mcVersion: '1.21.20+', date: '30 Oct 2026', size: '8.9 MB', notes: 'Física de caída de árboles grandes y menú de configuración.', recommended: false }
    ],
    installNote: 'Activa API Beta en Experimentos. Usa el comando /function physics:config dentro del juego para personalizar calidad.',
    gallery: [
      { label: 'PORTADA', caption: 'Colapso físico articulado al talar árbol completo', scene: 'physics-cover' },
      { label: 'CAPTURA 01', caption: 'Fragmentos cúbicos tras picar piedra profunda', scene: 'physics-break' },
      { label: 'CAPTURA 02', caption: 'Luz dinámica progresiva al portar antorcha en cueva', scene: 'physics-torch' },
      { label: 'CAPTURA 03', caption: 'Respuesta al viento en pasto alto y hojas', scene: 'physics-wind' },
      { label: 'CAPTURA 04', caption: 'Menú limpio in-game para ajustar límite de partículas', scene: 'physics-config' },
      { label: 'CAPTURA 05', caption: 'Física de caída de grava y arena en cascada', scene: 'physics-sand' }
    ]
  }
];

/* ==========================================================================
   ARTE VECTORIAL MONOCROMÁTICO DE ALTO CONTRASTE (NEGRO PROFUNDO / BLANCO)
   ========================================================================== */
let artworkUidCounter = 0;

function createSceneArtwork(mod, slide, slideIdx) {
  if (mod.farm) return FarmVisuals.artwork(mod.farm, slide);
  if (slide.src) {
    const img = document.createElement('img');
    img.src = slide.src;
    img.alt = `${mod.name} — ${slide.caption}`;
    img.loading = slideIdx === 0 ? 'eager' : 'lazy';
    img.decoding = 'async';
    return img;
  }

  const svgNS = 'http://www.w3.org/2000/svg';
  const svg = document.createElementNS(svgNS, 'svg');
  svg.setAttribute('viewBox', '0 0 960 600');
  svg.setAttribute('preserveAspectRatio', 'xMidYMid slice');
  svg.setAttribute('role', 'img');
  svg.setAttribute('aria-label', `${mod.name}: ${slide.caption}`);

  // Variaciones apagadas dentro del rango negro profundo -> plata mate
  const themes = [
    { bg0: '#060608', bg1: '#121218', mid: '#272731', hi: '#b8b8c6', stroke: '#9e9eac', grid: '#ffffff' },
    { bg0: '#08080b', bg1: '#17171f', mid: '#31313d', hi: '#c2c2cf', stroke: '#a6a6b4', grid: '#ffffff' },
    { bg0: '#0d0d12', bg1: '#1d1d26', mid: '#3a3a48', hi: '#b2b2c0', stroke: '#9898a6', grid: '#e4e4ec' },
    { bg0: '#070709', bg1: '#14141b', mid: '#2c2c37', hi: '#bebecb', stroke: '#a0a0ae', grid: '#ffffff' }
  ];

  const modNum = parseInt(mod.index, 10) || 1;
  const pal = themes[(modNum + slideIdx) % themes.length];
  const uid = `${mod.id}-${slideIdx}-${++artworkUidCounter}`;

  const defs = `
    <defs>
      <linearGradient id="bg-${uid}" x1="0" y1="0" x2="1" y2="1">
        <stop offset="0%" stop-color="${pal.bg0}"/>
        <stop offset="100%" stop-color="${pal.bg1}"/>
      </linearGradient>
      <radialGradient id="glow-${uid}" cx="55%" cy="35%" r="55%">
        <stop offset="0%" stop-color="${pal.hi}" stop-opacity="0.18"/>
        <stop offset="100%" stop-color="${pal.bg0}" stop-opacity="0"/>
      </radialGradient>
      <pattern id="grid-${uid}" width="48" height="48" patternUnits="userSpaceOnUse">
        <path d="M 48 0 L 0 0 0 48" fill="none" stroke="${pal.grid}" stroke-width="0.6" opacity="0.1"/>
      </pattern>
    </defs>
  `;

  let body = `<rect width="960" height="600" fill="url(#bg-${uid})"/>`;
  body += `<rect width="960" height="600" fill="url(#grid-${uid})"/>`;
  body += `<rect width="960" height="600" fill="url(#glow-${uid})"/>`;

  const scene = slide.scene || '';

  if (scene.startsWith('shader')) {
    const sunX = 180 + slideIdx * 115;
    const sunY = 95 + (slideIdx % 2) * 35;
    body += `<rect x="${sunX}" y="${sunY}" width="64" height="64" fill="${pal.hi}" opacity="0.72"/>`;
    body += `<polygon points="${sunX},${sunY + 64} ${sunX + 64},${sunY + 64} 930,540 360,540" fill="${pal.hi}" opacity="0.1"/>`;
    body += `<rect x="0" y="396" width="960" height="204" fill="${pal.bg0}" opacity="0.88"/>`;
    body += `<line x1="0" y1="396" x2="960" y2="396" stroke="${pal.stroke}" stroke-width="1.2" opacity="0.45"/>`;
    for (let i = 0; i < 6; i++) {
      const bx = 96 + i * 134;
      const bh = 90 + ((i * 2 + slideIdx) % 4) * 48;
      const by = 396 - bh;
      body += `<rect x="${bx}" y="${by}" width="84" height="${bh}" fill="${pal.bg1}" stroke="${pal.stroke}" stroke-width="1.4"/>`;
      body += `<polygon points="${bx},${by} ${bx + 24},${by - 18} ${bx + 108},${by - 18} ${bx + 84},${by}" fill="${pal.hi}" opacity="0.9"/>`;
      body += `<polygon points="${bx + 84},${by} ${bx + 108},${by - 18} ${bx + 108},378 ${bx + 84},396" fill="${pal.mid}"/>`;
      body += `<polygon points="${bx},396 ${bx + 84},396 ${bx + 210 + slideIdx * 18},490 ${bx + 115 + slideIdx * 18},490" fill="#000000" opacity="0.58"/>`;
    }
  } else if (scene.startsWith('biome')) {
    const base = 335 - slideIdx * 12;
    for (let layer = 0; layer < 3; layer++) {
      let pts = '0,600 ';
      const yOff = base + layer * 48;
      for (let x = 0; x <= 960; x += 48) {
        const h = ((Math.sin(x * 0.014 + slideIdx * 1.1 + layer) + 1) * 52) | 0;
        const y = Math.round((yOff - h) / 24) * 24;
        pts += `${x},${y} ${x + 48},${y} `;
      }
      pts += '960,600';
      const fill = layer === 0 ? pal.mid : layer === 1 ? pal.bg1 : pal.bg0;
      body += `<polygon points="${pts}" fill="${fill}" stroke="${pal.stroke}" stroke-width="${layer === 2 ? 1.8 : 1}" opacity="${0.65 + layer * 0.15}"/>`;
    }
    for (let t = 0; t < 4; t++) {
      const tx = 130 + t * 210 + (slideIdx % 2) * 32;
      const ty = 315 + (t % 2) * 28;
      body += `<rect x="${tx}" y="${ty}" width="18" height="128" fill="${pal.bg0}" stroke="${pal.stroke}" stroke-width="1.4"/>`;
      body += `<rect x="${tx - 38}" y="${ty - 58}" width="94" height="58" fill="${pal.hi}" opacity="0.92"/>`;
      body += `<rect x="${tx - 20}" y="${ty - 92}" width="58" height="34" fill="${pal.mid}" stroke="${pal.stroke}" stroke-width="1.2"/>`;
    }
  } else if (scene.startsWith('combat')) {
    const cx = 480;
    const cy = 295;
    body += `<circle cx="${cx}" cy="${cy}" r="${155 + slideIdx * 14}" fill="none" stroke="${pal.stroke}" stroke-width="1.4" stroke-dasharray="10 8" opacity="0.35"/>`;
    body += `<path d="M ${150 + slideIdx * 24} ${440 - slideIdx * 16} Q 480 ${110 + slideIdx * 18} ${800 - slideIdx * 18} ${250 + slideIdx * 22}" fill="none" stroke="${pal.hi}" stroke-width="${14 - slideIdx}" stroke-linecap="square"/>`;
    body += `<path d="M ${175 + slideIdx * 24} ${468 - slideIdx * 16} Q 480 ${150 + slideIdx * 18} ${780 - slideIdx * 18} ${290 + slideIdx * 22}" fill="none" stroke="${pal.stroke}" stroke-width="2.5" opacity="0.5"/>`;
    const rot = -34 + slideIdx * 13;
    body += `
      <g transform="translate(${cx}, ${cy}) rotate(${rot})">
        <rect x="-210" y="-8" width="300" height="16" fill="${pal.hi}" stroke="${pal.bg0}" stroke-width="2"/>
        <rect x="90" y="-24" width="12" height="48" fill="${pal.hi}"/>
        <rect x="102" y="-7" width="84" height="14" fill="${pal.mid}" stroke="${pal.stroke}" stroke-width="1.4"/>
      </g>
    `;
  } else if (scene.startsWith('ui')) {
    body += `<rect x="132" y="88" width="696" height="368" rx="10" fill="${pal.bg0}" stroke="${pal.stroke}" stroke-width="1.8"/>`;
    body += `<line x1="132" y1="142" x2="828" y2="142" stroke="${pal.stroke}" stroke-width="1" opacity="0.45"/>`;
    body += `<rect x="160" y="108" width="150" height="14" rx="2" fill="${pal.hi}"/>`;
    for (let r = 0; r < 3; r++) {
      for (let c = 0; c < 9; c++) {
        const sx = 174 + c * 68;
        const sy = 172 + r * 68;
        const active = (r * 9 + c + slideIdx) % 7 === 0;
        body += `<rect x="${sx}" y="${sy}" width="54" height="54" rx="4" fill="${active ? pal.hi : pal.bg1}" stroke="${pal.stroke}" stroke-width="1.2" opacity="${active ? 0.95 : 0.7}"/>`;
      }
    }
    for (let h = 0; h < 9; h++) {
      const hx = 174 + h * 68;
      const selected = h === (slideIdx % 9);
      body += `<rect x="${hx}" y="492" width="56" height="56" rx="5" fill="${selected ? pal.hi : pal.bg0}" stroke="${pal.stroke}" stroke-width="${selected ? 2.6 : 1.2}"/>`;
    }
  } else if (scene.startsWith('ruins')) {
    body += `<rect x="0" y="432" width="960" height="168" fill="${pal.bg0}" opacity="0.88"/>`;
    body += `<line x1="0" y1="432" x2="960" y2="432" stroke="${pal.stroke}" stroke-width="1.6"/>`;
    for (let c = 0; c < 4; c++) {
      const px = 188 + c * 176;
      const broken = (c + slideIdx) % 4 === 2 ? 78 : 0;
      body += `<rect x="${px}" y="${148 + broken}" width="56" height="${284 - broken}" fill="${pal.bg1}" stroke="${pal.stroke}" stroke-width="1.8"/>`;
      body += `<line x1="${px + 18}" y1="${148 + broken}" x2="${px + 18}" y2="432" stroke="${pal.stroke}" stroke-width="0.9" opacity="0.35"/>`;
    }
    body += `<rect x="156" y="106" width="644" height="44" fill="${pal.hi}"/>`;
    body += `<rect x="424" y="340" width="112" height="92" fill="${pal.mid}" stroke="${pal.stroke}" stroke-width="1.6"/>`;
  } else {
    for (let k = 0; k < 10; k++) {
      const x = 130 + ((k * 93 + slideIdx * 41) % 680);
      const y = 120 + ((k * 69 + slideIdx * 29) % 300);
      const sz = 28 + (k % 4) * 20;
      const angle = (k * 19 + slideIdx * 11) % 45;
      const filled = (k + slideIdx) % 2 === 0;
      body += `
        <g transform="translate(${x}, ${y}) rotate(${angle})">
          <rect width="${sz}" height="${sz}" fill="${filled ? pal.hi : pal.bg1}" stroke="${pal.stroke}" stroke-width="1.6"/>
        </g>
      `;
    }
    body += `<line x1="90" y1="494" x2="870" y2="494" stroke="${pal.stroke}" stroke-width="1.6"/>`;
  }

  svg.innerHTML = defs + body;
  return svg;
}

/* ==========================================================================
   ESTADO DE APLICACIÓN Y PERSISTENCIA
   ========================================================================== */
const STORAGE_KEY_SAVED = 'bedrock-olympus-saved-v1';

const state = {
  searchQuery: '',
  activeCategory: 'Todos',
  sortBy: 'featured',
  savedIds: loadSavedIds(),
  currentRouteModId: null,
  detailSlideIndex: 0,
  lightbox: {
    modId: null,
    slideIndex: 0
  }
};

function loadSavedIds() {
  try {
    const raw = localStorage.getItem(STORAGE_KEY_SAVED);
    const parsed = raw ? JSON.parse(raw) : [];
    return Array.isArray(parsed) ? parsed : [];
  } catch (e) {
    return [];
  }
}

function persistSavedIds() {
  try {
    localStorage.setItem(STORAGE_KEY_SAVED, JSON.stringify(state.savedIds));
  } catch (e) {}
}

function isModSaved(modId) {
  return state.savedIds.includes(modId);
}

/* ==========================================================================
   REFERENCIAS DEL DOM
   ========================================================================== */
const dom = {
  homeView: document.getElementById('home-view'),
  detailView: document.getElementById('mod-detail-view'),
  heroTrack: document.getElementById('hero-track'),
  heroDots: document.getElementById('hero-dots'),
  heroCount: document.getElementById('hero-count'),
  heroPrev: document.getElementById('hero-prev'),
  heroNext: document.getElementById('hero-next'),

  modsList: document.getElementById('mods-sections-list'),
  emptyState: document.getElementById('empty-state'),
  searchInput: document.getElementById('search-input'),
  searchClear: document.getElementById('search-clear'),
  filterPills: document.getElementById('category-filters'),
  sortSelect: document.getElementById('sort-select'),
  resultsCounter: document.getElementById('results-counter'),
  resetFiltersBtn: document.getElementById('reset-filters-btn'),

  savedBadge: document.getElementById('saved-count-badge'),
  topbarCount: document.getElementById('topbar-mod-count'),
  navSavedBtn: document.getElementById('nav-saved-btn'),
  quickSearchBtn: document.getElementById('quick-search-btn'),
  mobileSearchBtn: document.getElementById('mobile-search-btn'),
  mobileSavedBtn: document.getElementById('mobile-saved-btn'),
  scrollTopBtn: document.getElementById('scroll-top-btn'),

  lightbox: document.getElementById('lightbox'),
  lightboxModName: document.getElementById('lightbox-mod-name'),
  lightboxCaption: document.getElementById('lightbox-caption'),
  lightboxCounter: document.getElementById('lightbox-counter'),
  lightboxMedia: document.getElementById('lightbox-media'),
  lightboxClose: document.getElementById('lightbox-close'),
  lightboxPrev: document.getElementById('lightbox-prev'),
  lightboxNext: document.getElementById('lightbox-next'),
  lightboxStage: document.getElementById('lightbox-stage'),

  toastContainer: document.getElementById('toast-container')
};

/* ==========================================================================
   UTILIDADES UI: TOASTS Y DESCARGA DE MANIFIESTO
   ========================================================================== */
function showToast(message) {
  const toast = document.createElement('div');
  toast.className = 'toast';
  toast.innerHTML = `<span>${message}</span>`;
  dom.toastContainer.appendChild(toast);

  setTimeout(() => {
    toast.style.opacity = '0';
    toast.style.transform = 'translateY(-6px)';
    toast.style.transition = 'opacity 0.2s, transform 0.2s';
    setTimeout(() => toast.remove(), 220);
  }, 3000);
}

function triggerModDownload(mod, versionObj) {
  const v = versionObj || mod.versions[0];

  // Mods con archivo real: descarga directa del .mcaddon / .mcpack
  if (v.downloadUrl) {
    const file = document.createElement('a');
    file.href = v.downloadUrl;
    file.download = v.downloadName || v.downloadUrl.split('/').pop();
    document.body.appendChild(file);
    file.click();
    file.remove();
    showToast(`Descargando ${mod.name} (${v.version} · ${v.size})`);
    return;
  }

  const lines = [
    'BEDROCK / ARCHIVE — PAQUETE DE INSTALACIÓN',
    '====================================================',
    `Mod: ${mod.name}`,
    `Autor: ${mod.author}`,
    `Categoría: ${mod.category}`,
    `Versión del paquete: ${v.version}`,
    `Compatible con Minecraft Bedrock: ${v.mcVersion}`,
    `Formato: ${mod.format} (${v.size})`,
    `Experimentos requeridos: ${mod.experiments}`,
    '',
    'Notas de esta versión:',
    v.notes,
    '',
    'Cómo instalar:',
    mod.installNote
  ].join('\n');

  const blob = new Blob([lines], { type: 'text/plain;charset=utf-8' });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = `${mod.id}-${v.version.toLowerCase().replace(/\s+/g, '-')}.txt`;
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);

  showToast(`Descargando ${mod.name} (${v.version} · ${v.size})`);
}

function toggleSaveMod(modId) {
  const idx = state.savedIds.indexOf(modId);
  const mod = MODS_DATA.find((m) => m.id === modId) || Farms.find(modId);
  let nowSaved = false;
  if (idx >= 0) {
    state.savedIds.splice(idx, 1);
    if (mod) showToast(`Quitado de guardados: ${mod.name}`);
  } else {
    state.savedIds.push(modId);
    nowSaved = true;
    if (mod) showToast(`Guardado en favoritos: ${mod.name}`);
  }
  persistSavedIds();
  updateSavedBadges();
  renderCatalog();
  if (mod?.farm) {
    document.querySelectorAll(`[data-mod-id="${modId}"] .btn-icon-only`).forEach((button) => {
      button.classList.toggle('is-saved', nowSaved);
      button.setAttribute('aria-pressed', String(nowSaved));
      button.setAttribute('aria-label', nowSaved ? `Quitar ${mod.name} de guardados` : `Guardar ${mod.name}`);
      button.querySelector('svg').setAttribute('fill', nowSaved ? 'currentColor' : 'none');
    });
  }
  if (state.currentRouteModId === modId) {
    const topSave = document.getElementById('detail-top-save');
    const heroSave = document.getElementById('detail-hero-save');
    if (topSave) {
      topSave.classList.toggle('is-saved', nowSaved);
      topSave.textContent = nowSaved ? '★ Guardado' : mod?.farm ? '☆ Guardar granja' : '☆ Guardar mod';
    }
    if (heroSave) {
      heroSave.classList.toggle('is-saved', nowSaved);
      heroSave.textContent = nowSaved ? 'Guardado en favoritos' : 'Guardar';
    }
  }
}

function updateSavedBadges() {
  dom.savedBadge.textContent = String(state.savedIds.length);
}

/* ==========================================================================
   HERO SLIDER DE DESTACADOS ESTILO OLYMPUS
   ========================================================================== */
function renderHeroCarousel() {
  const featuredMods = MODS_DATA.filter((m) => m.featured);
  let activeHeroIdx = 0;

  dom.heroTrack.replaceChildren();
  dom.heroDots.replaceChildren();

  featuredMods.forEach((mod, idx) => {
    const slide = document.createElement('article');
    slide.className = 'hero-slide';

    const art = document.createElement('div');
    art.className = 'hero-art';
    art.appendChild(createSceneArtwork(mod, mod.gallery[0], 0));

    const scrim = document.createElement('div');
    scrim.className = 'hero-scrim';

    const content = document.createElement('div');
    content.className = 'hero-content';
    content.innerHTML = `
      <div class="hero-tag-row">
        <span class="hero-tag">DESTACADO ${mod.index}</span>
        <span class="hero-chip">${mod.category}</span>
        <span class="hero-chip">${mod.version} · ${mod.format}</span>
      </div>
      <h2 class="hero-title">${mod.name}</h2>
      <p class="hero-desc">${mod.summary}</p>
      <div class="hero-actions">
        <button type="button" class="btn-primary hero-open-btn">Entrar al Mod →</button>
        <button type="button" class="btn-secondary hero-dl-btn">Descargar ${mod.latestTag}</button>
      </div>
    `;

    content.querySelector('.hero-open-btn').addEventListener('click', () => navigateToMod(mod.id));
    content.querySelector('.hero-dl-btn').addEventListener('click', () => triggerModDownload(mod, mod.versions[0]));

    slide.append(art, scrim, content);
    dom.heroTrack.appendChild(slide);

    const dot = document.createElement('button');
    dot.type = 'button';
    dot.className = idx === 0 ? 'is-active' : '';
    dot.setAttribute('role', 'tab');
    dot.setAttribute('aria-selected', String(idx === 0));
    dot.setAttribute('aria-label', `Destacado ${idx + 1}: ${mod.name}`);
    dot.innerHTML = '<i></i>';
    dot.addEventListener('click', () => scrollHeroTo(idx));
    dom.heroDots.appendChild(dot);
  });

  const total = featuredMods.length;
  const updateHeroUI = (idx) => {
    activeHeroIdx = idx;
    dom.heroCount.textContent = `${String(idx + 1).padStart(2, '0')} / ${String(total).padStart(2, '0')}`;
    dom.heroPrev.disabled = idx === 0;
    dom.heroNext.disabled = idx === total - 1;
    Array.from(dom.heroDots.children).forEach((dot, i) => {
      const on = i === idx;
      dot.classList.toggle('is-active', on);
      dot.setAttribute('aria-selected', String(on));
    });
  };

  const scrollHeroTo = (idx) => {
    const clamped = Math.max(0, Math.min(total - 1, idx));
    const slide = dom.heroTrack.children[clamped];
    if (!slide) return;
    dom.heroTrack.scrollTo({ left: slide.offsetLeft, behavior: 'smooth' });
  };

  let raf = 0;
  dom.heroTrack.addEventListener(
    'scroll',
    () => {
      if (raf) return;
      raf = requestAnimationFrame(() => {
        raf = 0;
        const w = dom.heroTrack.clientWidth || 1;
        const idx = Math.round(dom.heroTrack.scrollLeft / w);
        updateHeroUI(Math.max(0, Math.min(total - 1, idx)));
      });
    },
    { passive: true }
  );

  dom.heroPrev.addEventListener('click', () => scrollHeroTo(activeHeroIdx - 1));
  dom.heroNext.addEventListener('click', () => scrollHeroTo(activeHeroIdx + 1));

  updateHeroUI(0);
}

/* ==========================================================================
   GRAN SECCIÓN HORIZONTAL POR CADA MOD EN EL INICIO
   ========================================================================== */
function createModSectionCard(mod) {
  const card = document.createElement('article');
  card.className = 'mod-section-card';
  card.dataset.modId = mod.id;

  // --- BLOQUE IZQUIERDO: PORTADA + IDENTIDAD + ENTRAR AL MOD ---
  const identity = document.createElement('div');
  identity.className = 'mod-identity';

  const coverBtn = document.createElement('button');
  coverBtn.type = 'button';
  coverBtn.className = 'mod-cover-link';
  coverBtn.setAttribute('aria-label', `Entrar a ${mod.name}`);

  const coverMedia = document.createElement('div');
  coverMedia.className = 'mod-cover-media';
  coverMedia.appendChild(createSceneArtwork(mod, mod.gallery[0], 0));

  const coverGlyph = document.createElement('span');
  coverGlyph.className = 'cover-glyph';
  coverGlyph.setAttribute('aria-hidden', 'true');
  coverGlyph.textContent = mod.glyph;

  const coverBadges = document.createElement('div');
  coverBadges.className = 'cover-badge-row';
  coverBadges.innerHTML = `
    <span class="badge-solid">${mod.index} · PORTADA</span>
    <span class="badge-dark">${mod.latestTag}</span>
  `;

  const coverHint = document.createElement('div');
  coverHint.className = 'cover-bottom-hint';
  coverHint.innerHTML = `
    <span>${mod.category}</span>
    <span>Abrir ficha completa →</span>
  `;

  coverBtn.append(coverMedia, coverGlyph, coverBadges, coverHint);
  coverBtn.addEventListener('click', () => navigateToMod(mod.id));

  const infoBody = document.createElement('div');
  infoBody.className = 'mod-info-body';

  const chips = document.createElement('div');
  chips.className = 'mod-meta-chips';
  chips.innerHTML = mod.farm ? `
    <span class="meta-chip">${mod.version}</span>
    <span class="meta-chip">${mod.farm.kind}</span>
    <span class="meta-chip">${mod.farm.width} × ${mod.farm.depth} bloques</span>
  ` : `
    <span class="meta-chip">${mod.version}</span>
    <span class="meta-chip">${mod.format} · ${mod.size}</span>
    <span class="meta-chip">★ ${mod.rating}</span>
    <span class="meta-chip">${mod.downloads} descargas</span>
  `;

  const titleBtn = document.createElement('button');
  titleBtn.type = 'button';
  titleBtn.className = 'mod-card-title-btn';
  titleBtn.innerHTML = `<h2 class="mod-card-title">${mod.name}</h2>`;
  titleBtn.addEventListener('click', () => navigateToMod(mod.id));

  const summary = document.createElement('p');
  summary.className = 'mod-card-summary';
  summary.textContent = mod.summary;

  infoBody.append(chips, titleBtn, summary);

  const actions = document.createElement('div');
  actions.className = 'mod-card-actions';

  const enterBtn = document.createElement('button');
  enterBtn.type = 'button';
  enterBtn.className = 'btn-primary';
  enterBtn.textContent = mod.farm ? 'Ver granja' : 'Entrar al Mod →';
  enterBtn.addEventListener('click', () => navigateToMod(mod.id));

  const saved = isModSaved(mod.id);
  const saveBtn = document.createElement('button');
  saveBtn.type = 'button';
  saveBtn.className = saved ? 'btn-secondary btn-icon-only is-saved' : 'btn-secondary btn-icon-only';
  saveBtn.setAttribute('aria-label', saved ? `Quitar ${mod.name} de guardados` : `Guardar ${mod.name}`);
  saveBtn.setAttribute('aria-pressed', String(saved));
  saveBtn.innerHTML = `
    <svg width="17" height="17" viewBox="0 0 24 24" fill="${saved ? 'currentColor' : 'none'}" stroke="currentColor" stroke-width="1.9" aria-hidden="true">
      <path d="M19 21l-7-5-7 5V5a2 2 0 0 1 2-2h10a2 2 0 0 1 2 2z"></path>
    </svg>
  `;
  saveBtn.addEventListener('click', () => toggleSaveMod(mod.id));

  actions.append(enterBtn, saveBtn);
  identity.append(coverBtn, infoBody, actions);

  // --- BLOQUE DERECHO: GRAN SECCIÓN HORIZONTAL SCROLLEABLE DE IMÁGENES ---
  const railCol = document.createElement('div');
  railCol.className = 'mod-rail-column';

  const totalSlides = mod.gallery.length;
  let activeSlideIdx = 0;
  const dots = [];

  const railTopbar = document.createElement('div');
  railTopbar.className = 'rail-topbar';

  const railTopLeft = document.createElement('div');
  railTopLeft.className = 'rail-topbar-left';

  const railCounter = document.createElement('span');
  railCounter.className = 'rail-counter';
  railCounter.textContent = `01 / ${String(totalSlides).padStart(2, '0')}`;

  const railCaptionLive = document.createElement('span');
  railCaptionLive.className = 'rail-caption-live';
  railCaptionLive.textContent = mod.gallery[0].caption;

  railTopLeft.append(railCounter, railCaptionLive);

  const railNav = document.createElement('div');
  railNav.className = 'rail-nav';

  const prevBtn = document.createElement('button');
  prevBtn.type = 'button';
  prevBtn.disabled = true;
  prevBtn.setAttribute('aria-label', `Imagen anterior de ${mod.name}`);
  prevBtn.innerHTML = `
    <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true">
      <path d="M15 18l-6-6 6-6"></path>
    </svg>
  `;

  const nextBtn = document.createElement('button');
  nextBtn.type = 'button';
  nextBtn.setAttribute('aria-label', `Siguiente imagen de ${mod.name}`);
  nextBtn.innerHTML = `
    <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true">
      <path d="M9 18l6-6-6-6"></path>
    </svg>
  `;

  railNav.append(prevBtn, nextBtn);
  railTopbar.append(railTopLeft, railNav);

  const track = document.createElement('div');
  track.className = 'mod-gallery-track';
  track.setAttribute('role', 'region');
  track.setAttribute('aria-label', `Galería scrolleable de ${mod.name}`);
  track.tabIndex = 0;

  mod.gallery.forEach((slide, slideIdx) => {
    const slideEl = document.createElement('div');
    slideEl.className = 'rail-slide';

    const slideBtn = document.createElement('button');
    slideBtn.type = 'button';
    slideBtn.className = 'rail-slide-btn';
    slideBtn.setAttribute('aria-label', `Ampliar ${slide.label}: ${slide.caption}`);

    const media = document.createElement('div');
    media.className = 'rail-slide-media';
    media.appendChild(createSceneArtwork(mod, slide, slideIdx));

    const overlay = document.createElement('div');
    overlay.className = 'rail-slide-overlay';
    overlay.innerHTML = `
      <span class="rail-slide-tag">${slide.label}</span>
      <span class="rail-slide-caption">${slide.caption}</span>
    `;

    slideBtn.append(media, overlay);
    slideBtn.addEventListener('click', (e) => {
      if (track.dataset.justDragged === 'true') {
        e.preventDefault();
        return;
      }
      openLightbox(mod.id, slideIdx);
    });

    slideEl.appendChild(slideBtn);
    track.appendChild(slideEl);
  });

  const railBottom = document.createElement('div');
  railBottom.className = 'rail-bottombar';

  const dotsWrap = document.createElement('div');
  dotsWrap.className = 'rail-dots';

  mod.gallery.forEach((slide, idx) => {
    const dot = document.createElement('button');
    dot.type = 'button';
    dot.className = idx === 0 ? 'rail-dot is-active' : 'rail-dot';
    dot.setAttribute('aria-label', `Ir a ${slide.label}`);
    dot.addEventListener('click', () => scrollTrackTo(track, idx));
    dots.push(dot);
    dotsWrap.appendChild(dot);
  });

  const railHint = document.createElement('span');
  railHint.className = 'rail-hint';
  railHint.textContent = 'Desliza horizontalmente · Clic para ampliar';

  railBottom.append(dotsWrap, railHint);
  railCol.append(railTopbar, track, railBottom);

  const syncRailState = () => {
    const slides = track.children;
    if (!slides.length) return;
    const scrollLeft = track.scrollLeft;
    const maxScroll = track.scrollWidth - track.clientWidth;

    let closest = 0;
    if (maxScroll > 0 && scrollLeft >= maxScroll - 8) {
      closest = slides.length - 1;
    } else {
      let bestDist = Infinity;
      for (let i = 0; i < slides.length; i++) {
        const dist = Math.abs(slides[i].offsetLeft - scrollLeft);
        if (dist < bestDist) {
          bestDist = dist;
          closest = i;
        }
      }
    }

    if (closest !== activeSlideIdx) {
      activeSlideIdx = closest;
      railCounter.textContent = `${String(closest + 1).padStart(2, '0')} / ${String(totalSlides).padStart(2, '0')}`;
      railCaptionLive.textContent = mod.gallery[closest].caption;
      dots.forEach((d, i) => d.classList.toggle('is-active', i === closest));
    }

    prevBtn.disabled = scrollLeft <= 4;
    nextBtn.disabled = maxScroll <= 4 || scrollLeft >= maxScroll - 4;
  };

  let raf = 0;
  track.addEventListener(
    'scroll',
    () => {
      if (!raf) {
        raf = requestAnimationFrame(() => {
          raf = 0;
          syncRailState();
        });
      }
    },
    { passive: true }
  );

  prevBtn.addEventListener('click', () => scrollTrackTo(track, Math.max(0, activeSlideIdx - 1)));
  nextBtn.addEventListener('click', () => scrollTrackTo(track, Math.min(totalSlides - 1, activeSlideIdx + 1)));

  enableDesktopDragScroll(track);

  card.append(identity, railCol);
  return card;
}

function scrollTrackTo(track, idx) {
  const target = track.children[idx];
  if (!target) return;
  track.scrollTo({ left: target.offsetLeft, behavior: 'smooth' });
}

function enableDesktopDragScroll(track) {
  let down = false;
  let startX = 0;
  let startLeft = 0;
  let moved = false;

  track.addEventListener('pointerdown', (e) => {
    if (e.pointerType !== 'mouse' || e.button !== 0) return;
    down = true;
    moved = false;
    startX = e.clientX;
    startLeft = track.scrollLeft;
    track.classList.add('is-dragging');
  });

  window.addEventListener('pointermove', (e) => {
    if (!down) return;
    const dx = e.clientX - startX;
    if (Math.abs(dx) > 6) moved = true;
    if (moved) track.scrollLeft = startLeft - dx;
  });

  const end = () => {
    if (!down) return;
    down = false;
    track.classList.remove('is-dragging');
    if (moved) {
      track.dataset.justDragged = 'true';
      setTimeout(() => delete track.dataset.justDragged, 60);
    }
  };

  window.addEventListener('pointerup', end);
  window.addEventListener('pointercancel', end);
}

/* ==========================================================================
   FILTRADO, ORDEN Y RENDER DEL CATÁLOGO
   ========================================================================== */
function getFilteredAndSortedMods() {
  const q = state.searchQuery.trim().toLowerCase();
  const cat = state.activeCategory;

  const filtered = MODS_DATA.filter((mod) => {
    if (cat === 'Guardados') {
      if (!isModSaved(mod.id)) return false;
    } else if (cat !== 'Todos' && mod.category !== cat) {
      return false;
    }

    if (!q) return true;

    const hay = [
      mod.name,
      mod.category,
      mod.version,
      mod.format,
      mod.summary,
      mod.author,
      ...mod.tags
    ]
      .join(' ')
      .toLowerCase();

    return hay.includes(q);
  });

  if (state.sortBy === 'downloads') {
    filtered.sort((a, b) => b.downloadsNum - a.downloadsNum);
  } else if (state.sortBy === 'rating') {
    filtered.sort((a, b) => parseFloat(b.rating) - parseFloat(a.rating));
  } else if (state.sortBy === 'lightweight') {
    filtered.sort((a, b) => a.sizeMB - b.sizeMB);
  } else {
    filtered.sort((a, b) => Number(b.featured) - Number(a.featured) || parseInt(a.index, 10) - parseInt(b.index, 10));
  }

  return filtered;
}

function renderCatalog() {
  const mods = getFilteredAndSortedMods();
  const viewingSaved = state.activeCategory === 'Guardados';
  const savedFarms = viewingSaved
    ? Farms.cards.filter((farm) => isModSaved(farm.id) && Farms.matches(farm, state.searchQuery)) : [];
  const totalStr = String(MODS_DATA.length).padStart(2, '0');
  const shown = mods.length + savedFarms.length;
  const shownStr = String(shown).padStart(2, '0');
  const available = viewingSaved ? state.savedIds.length : MODS_DATA.length;
  dom.resultsCounter.textContent = `${shownStr} / ${String(available).padStart(2, '0')}`;
  dom.topbarCount.textContent = `${totalStr} MODS`;

  const fragment = document.createDocumentFragment();
  [...mods, ...savedFarms].forEach((mod) => fragment.appendChild(createModSectionCard(mod)));

  dom.modsList.replaceChildren(fragment);
  dom.emptyState.hidden = shown > 0;
}

function setActiveCategory(category) {
  state.activeCategory = category;
  dom.filterPills.querySelectorAll('.pill-btn').forEach((btn) => {
    const active = btn.dataset.category === category;
    btn.classList.toggle('is-active', active);
    btn.setAttribute('aria-pressed', String(active));
  });
  renderCatalog();
}

/* ==========================================================================
   VISTA 2: PÁGINA COMPLETA DE DETALLE DEL MOD (#mod/<id>)
   ========================================================================== */
function navigateToMod(modId) {
  window.location.hash = `${Farms.find(modId) ? 'granja' : 'mod'}/${modId}`;
}

function navigateToHome(sectionHash) {
  state.currentRouteModId = null;
  dom.detailView.hidden = true;
  dom.homeView.hidden = false;

  if (sectionHash && sectionHash !== '#inicio') {
    if (window.location.hash !== sectionHash) {
      history.replaceState(null, '', sectionHash);
    }
    const target = document.querySelector(sectionHash);
    if (target) target.scrollIntoView({ behavior: 'smooth' });
  } else {
    if (window.location.hash && window.location.hash.startsWith('#mod/')) {
      history.replaceState(null, '', '#inicio');
    }
    window.scrollTo({ top: 0, behavior: 'smooth' });
  }

  updateNavActiveState(sectionHash === '#catalogo' ? 'catalogo' : 'inicio');
}

function renderModDetailView(modId) {
  const modIndex = MODS_DATA.findIndex((m) => m.id === modId);
  if (modIndex < 0) {
    navigateToHome('#inicio');
    return;
  }

  const mod = MODS_DATA[modIndex];
  const prevMod = MODS_DATA[(modIndex - 1 + MODS_DATA.length) % MODS_DATA.length];
  const nextMod = MODS_DATA[(modIndex + 1) % MODS_DATA.length];

  state.currentRouteModId = mod.id;
  state.detailSlideIndex = 0;

  dom.homeView.hidden = true;
  dom.detailView.hidden = false;
  dom.detailView.setAttribute('aria-label', 'Detalle del mod');
  updateNavActiveState('catalogo');

  const saved = isModSaved(mod.id);
  const meterBars = Array.from({ length: 5 }, (_, i) => `<i class="${i < mod.fpsScore ? 'is-filled' : ''}"></i>`).join('');

  dom.detailView.innerHTML = `
    <div class="container">
      <div class="detail-breadcrumb-bar">
        <div class="detail-back-group">
          <button type="button" class="btn-secondary" id="detail-back-btn">← Volver al catálogo</button>
          <span class="breadcrumb-path">Inicio / ${mod.category} / <strong>${mod.name}</strong></span>
        </div>
        <button type="button" class="btn-ghost ${saved ? 'is-saved' : ''}" id="detail-top-save">
          ${saved ? '★ Guardado' : '☆ Guardar mod'}
        </button>
      </div>

      <section class="detail-hero">
        <div class="detail-cover-box" id="detail-cover-art">
          <span class="cover-glyph" aria-hidden="true">${mod.glyph}</span>
          <div class="cover-badge-row">
            <span class="badge-solid">${mod.index} · PORTADA</span>
          </div>
        </div>

        <div class="detail-hero-info">
          <div>
            <div class="detail-badges">
              <span class="badge-solid">${mod.category}</span>
              <span class="badge-dark">${mod.version}</span>
              <span class="badge-dark">${mod.format}</span>
              <span class="badge-dark">Por ${mod.author}</span>
            </div>
            <h1 class="detail-title" style="margin-top: 14px;">${mod.name}</h1>
            <p class="detail-tagline" style="margin-top: 12px;">${mod.summary}</p>
          </div>

          <div class="detail-stats-grid">
            <div class="detail-stat-card">
              <span class="detail-stat-label">Descargas</span>
              <span class="detail-stat-value">${mod.downloads}</span>
            </div>
            <div class="detail-stat-card">
              <span class="detail-stat-label">Valoración</span>
              <span class="detail-stat-value">★ ${mod.rating} / 5</span>
            </div>
            <div class="detail-stat-card">
              <span class="detail-stat-label">Peso / Formato</span>
              <span class="detail-stat-value">${mod.size} (${mod.format})</span>
            </div>
            <div class="detail-stat-card">
              <span class="detail-stat-label">Actualizado</span>
              <span class="detail-stat-value">${mod.updatedAt}</span>
            </div>
          </div>

          <div class="detail-cta-row">
            <button type="button" class="btn-primary" id="detail-download-main">
              Descargar ${mod.versions[0].version} (${mod.format})
            </button>
            <button type="button" class="btn-secondary" id="detail-open-gallery">
              Ampliar galería (${mod.gallery.length} imágenes)
            </button>
            <button type="button" class="btn-ghost ${saved ? 'is-saved' : ''}" id="detail-hero-save">
              ${saved ? 'Guardado en favoritos' : 'Guardar'}
            </button>
          </div>
        </div>
      </section>

      <!-- Escenario Teatro + Tira Scrolleable de Capturas -->
      <section class="detail-theater" aria-label="Galería completa del mod">
        <div class="theater-header">
          <h2 class="theater-title">Galería e Imágenes en Alta Definición</h2>
          <div class="rail-nav">
            <span class="rail-counter" id="theater-counter">01 / ${String(mod.gallery.length).padStart(2, '0')}</span>
            <button type="button" id="theater-prev" aria-label="Imagen anterior">
              <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true">
                <path d="M15 18l-6-6 6-6"></path>
              </svg>
            </button>
            <button type="button" id="theater-next" aria-label="Imagen siguiente">
              <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true">
                <path d="M9 18l6-6-6-6"></path>
              </svg>
            </button>
          </div>
        </div>

        <div class="theater-stage" id="theater-stage" role="button" tabindex="0" aria-label="Abrir imagen actual en pantalla completa"></div>

        <div class="theater-caption-bar">
          <span id="theater-caption">${mod.gallery[0].label} · ${mod.gallery[0].caption}</span>
          <span>Clic en la imagen para pantalla completa</span>
        </div>

        <div class="theater-thumbs" id="theater-thumbs" role="tablist" aria-label="Miniaturas de imágenes"></div>
      </section>

      <!-- Cuerpo de 2 Columnas Estilo Olympus (.sd-layout) -->
      <div class="sd-layout">
        <div class="sd-main">
          <section class="detail-panel">
            <h2 class="panel-heading">Descripción Completa</h2>
            <div class="detail-paragraphs">
              ${mod.fullDescription.map((p) => `<p>${p}</p>`).join('')}
            </div>
          </section>

          <section class="detail-panel">
            <h2 class="panel-heading">Características Principales</h2>
            <div class="features-grid">
              ${mod.features
                .map(
                  (feat, i) => `
                  <article class="feature-box">
                    <span class="feature-num">0${i + 1}</span>
                    <h3 class="feature-title">${feat.title}</h3>
                    <p class="feature-desc">${feat.desc}</p>
                  </article>
                `
                )
                .join('')}
            </div>
          </section>

          <section class="detail-panel">
            <h2 class="panel-heading">Versiones y Descargas Disponibles</h2>
            <div class="versions-list" id="detail-versions-list"></div>
          </section>

          <section class="detail-panel">
            <h2 class="panel-heading">Notas de Instalación</h2>
            <div class="detail-paragraphs">
              <p>${mod.installNote}</p>
            </div>
          </section>
        </div>

        <aside class="sd-sidebar" aria-label="Ficha técnica">
          <div class="detail-panel">
            <h2 class="panel-heading">Ficha Técnica</h2>
            <dl class="spec-list">
              <div class="spec-row">
                <dt>Versión MCBE</dt>
                <dd>${mod.version}</dd>
              </div>
              <div class="spec-row">
                <dt>Formato</dt>
                <dd>${mod.format}</dd>
              </div>
              <div class="spec-row">
                <dt>Peso</dt>
                <dd>${mod.size}</dd>
              </div>
              <div class="spec-row">
                <dt>Resolución / Datos</dt>
                <dd>${mod.resolution}</dd>
              </div>
              <div class="spec-row">
                <dt>Motor / API</dt>
                <dd>${mod.apiEngine}</dd>
              </div>
              <div class="spec-row">
                <dt>Plataformas</dt>
                <dd>${mod.platforms}</dd>
              </div>
              <div class="spec-row">
                <dt>Experimentos</dt>
                <dd>${mod.experiments}</dd>
              </div>
              <div class="spec-row" style="display: block;">
                <div style="display: flex; justify-content: space-between; align-items: baseline;">
                  <dt>Rendimiento</dt>
                  <dd>${mod.fpsImpact}</dd>
                </div>
                <div class="fps-meter" aria-label="Puntuación de fluidez ${mod.fpsScore} de 5">
                  ${meterBars}
                </div>
              </div>
            </dl>
          </div>

          <div class="detail-panel">
            <h2 class="panel-heading">Etiquetas</h2>
            <div class="tags-wrap">
              ${mod.tags.map((t) => `<span class="tag-chip">#${t}</span>`).join('')}
            </div>
          </div>
        </aside>
      </div>

      <!-- Navegación Inferior entre Mods -->
      <nav class="detail-pager" aria-label="Navegar entre mods">
        <button type="button" class="pager-card" id="pager-prev-mod">
          <span class="pager-dir">← Mod anterior</span>
          <span class="pager-name">${prevMod.index} · ${prevMod.name}</span>
        </button>
        <button type="button" class="pager-card is-next" id="pager-next-mod">
          <span class="pager-dir">Siguiente mod →</span>
          <span class="pager-name">${nextMod.index} · ${nextMod.name}</span>
        </button>
      </nav>
    </div>
  `;

  // Insertar portada SVG/imagen en detail-cover-box
  const detailCoverBox = document.getElementById('detail-cover-art');
  detailCoverBox.insertAdjacentElement('afterbegin', createSceneArtwork(mod, mod.gallery[0], 0));

  // Renderizar escenario teatro y miniaturas scrolleables
  const theaterStage = document.getElementById('theater-stage');
  const theaterCounter = document.getElementById('theater-counter');
  const theaterCaption = document.getElementById('theater-caption');
  const theaterThumbs = document.getElementById('theater-thumbs');
  const theaterPrev = document.getElementById('theater-prev');
  const theaterNext = document.getElementById('theater-next');

  const setTheaterSlide = (idx) => {
    const clamped = (idx + mod.gallery.length) % mod.gallery.length;
    state.detailSlideIndex = clamped;
    const slide = mod.gallery[clamped];

    theaterStage.replaceChildren(createSceneArtwork(mod, slide, clamped));
    theaterCounter.textContent = `${String(clamped + 1).padStart(2, '0')} / ${String(mod.gallery.length).padStart(2, '0')}`;
    theaterCaption.textContent = `${slide.label} · ${slide.caption}`;

    Array.from(theaterThumbs.children).forEach((btn, i) => {
      const on = i === clamped;
      btn.classList.toggle('is-active', on);
      btn.setAttribute('aria-selected', String(on));
      if (on) btn.scrollIntoView({ behavior: 'smooth', inline: 'nearest', block: 'nearest' });
    });
  };

  mod.gallery.forEach((slide, idx) => {
    const thumb = document.createElement('button');
    thumb.type = 'button';
    thumb.className = idx === 0 ? 'theater-thumb is-active' : 'theater-thumb';
    thumb.setAttribute('role', 'tab');
    thumb.setAttribute('aria-selected', String(idx === 0));

    const media = document.createElement('div');
    media.className = 'theater-thumb-media';
    media.appendChild(createSceneArtwork(mod, slide, idx));

    const label = document.createElement('span');
    label.className = 'theater-thumb-label';
    label.textContent = slide.label;

    thumb.append(media, label);
    thumb.addEventListener('click', () => setTheaterSlide(idx));
    theaterThumbs.appendChild(thumb);
  });

  setTheaterSlide(0);

  theaterPrev.addEventListener('click', () => setTheaterSlide(state.detailSlideIndex - 1));
  theaterNext.addEventListener('click', () => setTheaterSlide(state.detailSlideIndex + 1));
  theaterStage.addEventListener('click', () => openLightbox(mod.id, state.detailSlideIndex));
  theaterStage.addEventListener('keydown', (e) => {
    if (e.key === 'Enter' || e.key === ' ') {
      e.preventDefault();
      openLightbox(mod.id, state.detailSlideIndex);
    }
  });

  // Renderizar filas de versiones descargables
  const versionsList = document.getElementById('detail-versions-list');
  mod.versions.forEach((v) => {
    const row = document.createElement('div');
    row.className = 'version-row';
    row.innerHTML = `
      <div class="version-info">
        <div class="version-top">
          <span class="version-tag">${v.version}</span>
          ${v.recommended ? '<span class="badge-solid">RECOMENDADA</span>' : ''}
          <span class="version-meta">MCBE ${v.mcVersion} · ${v.size} · ${v.date}</span>
        </div>
        <p class="version-note">${v.notes}</p>
      </div>
      <button type="button" class="btn-primary version-dl-btn">Descargar ${mod.format}</button>
    `;
    row.querySelector('.version-dl-btn').addEventListener('click', () => triggerModDownload(mod, v));
    versionsList.appendChild(row);
  });

  // Listeners de botones principales de detalle
  document.getElementById('detail-back-btn').addEventListener('click', () => {
    window.location.hash = 'catalogo';
  });
  document.getElementById('detail-top-save').addEventListener('click', () => toggleSaveMod(mod.id));
  document.getElementById('detail-hero-save').addEventListener('click', () => toggleSaveMod(mod.id));
  document.getElementById('detail-download-main').addEventListener('click', () => triggerModDownload(mod, mod.versions[0]));
  document.getElementById('detail-open-gallery').addEventListener('click', () => openLightbox(mod.id, state.detailSlideIndex));
  document.getElementById('pager-prev-mod').addEventListener('click', () => navigateToMod(prevMod.id));
  document.getElementById('pager-next-mod').addEventListener('click', () => navigateToMod(nextMod.id));

  window.scrollTo(0, 0);
}

/* ==========================================================================
   ENRUTAMIENTO POR HASH Y NAVEGACIÓN GLOBAL
   ========================================================================== */
function handleRouteChange() {
  const hash = window.location.hash || '#inicio';
  Farms.closeView();
  if (hash.startsWith('#granja/')) {
    if (Farms.openView(hash.slice(8))) return;
    history.replaceState(null, '', '#granjas');
    handleRouteChange();
    return;
  }
  if (hash.startsWith('#mod/')) {
    const modId = hash.slice(5);
    renderModDetailView(modId);
    return;
  }

  state.currentRouteModId = null;
  dom.detailView.hidden = true;
  dom.homeView.hidden = false;

  if (hash === '#destacados') {
    state.sortBy = 'featured';
    dom.sortSelect.value = 'featured';
    setActiveCategory('Todos');
    window.scrollTo({ top: 0, behavior: 'smooth' });
    updateNavActiveState('destacados');
  } else if (hash === '#catalogo' || hash === '#granjas') {
    const section = hash.slice(1);
    updateNavActiveState(section);
    const el = document.getElementById(section);
    if (el) el.scrollIntoView({ behavior: 'smooth' });
  } else {
    updateNavActiveState('inicio');
    window.scrollTo({ top: 0, behavior: 'instant' });
  }
}

function updateNavActiveState(activeKey) {
  document.querySelectorAll('[data-nav]').forEach((el) => {
    el.classList.toggle('is-active', el.dataset.nav === activeKey);
  });
}

/* ==========================================================================
   VISOR LIGHTBOX A PANTALLA COMPLETA
   ========================================================================== */
function openLightbox(modId, slideIndex) {
  state.lightbox.modId = modId;
  state.lightbox.slideIndex = slideIndex;
  updateLightbox();

  if (typeof dom.lightbox.showModal === 'function') {
    if (!dom.lightbox.open) dom.lightbox.showModal();
  } else {
    dom.lightbox.setAttribute('open', '');
  }
}

function closeLightbox() {
  if (typeof dom.lightbox.close === 'function' && dom.lightbox.open) {
    dom.lightbox.close();
  } else {
    dom.lightbox.removeAttribute('open');
  }
}

function stepLightbox(delta) {
  const mod = MODS_DATA.find((m) => m.id === state.lightbox.modId) || Farms.find(state.lightbox.modId);
  if (!mod) return;
  const total = mod.gallery.length;
  state.lightbox.slideIndex = (state.lightbox.slideIndex + delta + total) % total;
  updateLightbox();
}

function updateLightbox() {
  const mod = MODS_DATA.find((m) => m.id === state.lightbox.modId) || Farms.find(state.lightbox.modId);
  if (!mod) return;
  const idx = state.lightbox.slideIndex;
  const slide = mod.gallery[idx];

  dom.lightboxModName.textContent = `${mod.index} — ${mod.name}`;
  dom.lightboxCaption.textContent = `${slide.label} · ${slide.caption}`;
  dom.lightboxCounter.textContent = `${String(idx + 1).padStart(2, '0')} / ${String(mod.gallery.length).padStart(2, '0')}`;
  dom.lightboxMedia.replaceChildren(createSceneArtwork(mod, slide, idx));
}

function initLightbox() {
  dom.lightboxClose.addEventListener('click', closeLightbox);
  dom.lightboxPrev.addEventListener('click', () => stepLightbox(-1));
  dom.lightboxNext.addEventListener('click', () => stepLightbox(1));

  dom.lightbox.addEventListener('click', (e) => {
    if (e.target === dom.lightbox || e.target === dom.lightboxStage) closeLightbox();
  });

  document.addEventListener('keydown', (e) => {
    if (dom.lightbox.open) {
      if (e.key === 'ArrowLeft') {
        e.preventDefault();
        stepLightbox(-1);
      } else if (e.key === 'ArrowRight') {
        e.preventDefault();
        stepLightbox(1);
      }
      return;
    }

    if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 'k') {
      e.preventDefault();
      focusCatalogSearch();
    }
  });

  let touchX = 0;
  dom.lightboxStage.addEventListener(
    'touchstart',
    (e) => {
      touchX = e.changedTouches[0].clientX;
    },
    { passive: true }
  );

  dom.lightboxStage.addEventListener(
    'touchend',
    (e) => {
      const dx = e.changedTouches[0].clientX - touchX;
      if (Math.abs(dx) > 45) stepLightbox(dx < 0 ? 1 : -1);
    },
    { passive: true }
  );
}

function focusCatalogSearch() {
  if (state.currentRouteModId) {
    window.location.hash = 'catalogo';
  }
  setTimeout(() => {
    dom.searchInput.scrollIntoView({ behavior: 'smooth', block: 'center' });
    dom.searchInput.focus({ preventScroll: true });
  }, 60);
}

/* ==========================================================================
   INICIALIZACIÓN GENERAL
   ========================================================================== */
function initEvents() {
  dom.searchInput.addEventListener('input', (e) => {
    state.searchQuery = e.target.value;
    dom.searchClear.hidden = state.searchQuery.length === 0;
    renderCatalog();
  });

  dom.searchClear.addEventListener('click', () => {
    state.searchQuery = '';
    dom.searchInput.value = '';
    dom.searchClear.hidden = true;
    dom.searchInput.focus();
    renderCatalog();
  });

  dom.filterPills.addEventListener('click', (e) => {
    const btn = e.target.closest('.pill-btn');
    if (!btn) return;
    const cat = btn.dataset.category;
    if (cat) setActiveCategory(cat);
  });

  dom.sortSelect.addEventListener('change', (e) => {
    state.sortBy = e.target.value;
    renderCatalog();
  });

  dom.resetFiltersBtn.addEventListener('click', () => {
    state.searchQuery = '';
    dom.searchInput.value = '';
    dom.searchClear.hidden = true;
    state.sortBy = 'featured';
    dom.sortSelect.value = 'featured';
    setActiveCategory('Todos');
  });

  dom.quickSearchBtn.addEventListener('click', focusCatalogSearch);
  dom.mobileSearchBtn.addEventListener('click', focusCatalogSearch);

  const openSavedFilter = () => {
    if (state.currentRouteModId) {
      window.location.hash = 'catalogo';
    }
    setActiveCategory('Guardados');
    setTimeout(() => {
      updateNavActiveState('guardados');
      const el = document.getElementById('catalogo');
      if (el) el.scrollIntoView({ behavior: 'smooth' });
    }, 60);
  };

  dom.navSavedBtn.addEventListener('click', openSavedFilter);
  dom.mobileSavedBtn.addEventListener('click', openSavedFilter);

  dom.scrollTopBtn.addEventListener('click', () => {
    window.scrollTo({ top: 0, behavior: 'smooth' });
  });

  window.addEventListener('hashchange', handleRouteChange);
}

document.addEventListener('DOMContentLoaded', () => {
  updateSavedBadges();
  renderHeroCarousel();
  renderCatalog();
  document.getElementById('farms-sections-list').replaceChildren(...Farms.cards.map(createModSectionCard));
  initLightbox();
  initEvents();
  handleRouteChange();
});
