# Mapa de `reference/bedrock-samples` (Minecraft Bedrock, versión 1.26.60.5)

Repo oficial de Mojang como submódulo en `reference/bedrock-samples` (NO modificar; actualizar con `git submodule update --remote`).
Para buscar: `rg "palabra" reference/bedrock-samples/<carpeta>`.

## behavior_pack/ — LÓGICA del juego
| Qué | Carpeta | Archivos |
|---|---|---|
| Comportamiento de entidades (mobs, IA, componentes) | `behavior_pack/entities/` | 128 |
| Bloques | `behavior_pack/blocks/` | 98 |
| Ítems | `behavior_pack/items/` | 79 |
| Recetas | `behavior_pack/recipes/` | 1892 |
| Loot tables | `behavior_pack/loot_tables/` | 309 |
| Reglas de aparición (spawn) | `behavior_pack/spawn_rules/` | 60 |
| Intercambios de aldeanos | `behavior_pack/trading/` | 27 |
| Biomas (lógica/generación) | `behavior_pack/biomes/` | 89 |
| Formas/shapes (geometría de bloques) | `behavior_pack/shapes/` | 218 |
| Manifest del pack | `behavior_pack/manifest.json` | 1 |

> Nota: este repo NO trae carpeta `structures/` ni `scripts/` de ejemplo. Para scripting ver `metadata/script_modules` (API) y `documentation/`.

## resource_pack/ — APARIENCIA
| Qué | Carpeta |
|---|---|
| Animaciones | `resource_pack/animations/` (143) |
| Controladores de animación (máquinas de estado) | `resource_pack/animation_controllers/` (73) |
| Definición visual de entidades (modelo+textura+anim) | `resource_pack/entity/` (180) |
| Modelos geométricos | `resource_pack/models/` (198) |
| Render controllers | `resource_pack/render_controllers/` (173) |
| Attachables (armaduras, ítems en mano) | `resource_pack/attachables/` (55) |
| Partículas | `resource_pack/particles/` (192) |
| Texturas | `resource_pack/textures/` (11762) |
| Sonidos (+ `sounds.json`) | `resource_pack/sounds/` (4766) |
| Textos / traducciones (.lang) | `resource_pack/texts/` (269) |
| UI / menús | `resource_pack/ui/` (206) |
| Atmósfera, niebla, luz, color, agua | `atmospherics/`, `fogs/`, `lighting/`, `color_grading/`, `water/` |
| Biomas (lado cliente) | `resource_pack/biomes/`, `biomes_client.json` |
| Registro de bloques visuales | `resource_pack/blocks.json` |

## documentation/ — Docs HTML oficiales
`Entities.html`, `Blocks.html`, `Item.html`, `Animations.html`, `Molang.html`, `Particles.html`, `Recipes.html`, `Biomes.html`, `Features.html`, `Entity Events.html`, `Schemas.html`, etc.

## metadata/ — Referencias técnicas
- `json_schemas/` (1029): esquemas para validar JSON de packs.
- `script_modules/` (95): API de scripting (`@minecraft/server`, etc.).
- `command_modules/`, `molang_modules/`, `vanilladata_modules/`, `engine_modules/`, `doc_modules/`.

## Recetas rápidas: "quiero hacer X, miro en..."
- Mob nuevo → `behavior_pack/entities/` + `resource_pack/entity/` + `models/` + `render_controllers/` + `animations/`
- Bloque nuevo → `behavior_pack/blocks/` + `resource_pack/blocks.json` + `textures/`
- Ítem nuevo → `behavior_pack/items/` + `textures/`
- Animación → `resource_pack/animations/` + `animation_controllers/`
- Qué suelta un mob → `behavior_pack/loot_tables/`

## Decisiones de nuestro mod (completar)
- _(vacío por ahora)_
