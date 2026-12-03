# RoyerBedrockMod

Monorepo organizado con todos los proyectos de Minecraft Bedrock: mods, app instaladora multiplataforma y página web.

## Estructura de carpetas

```text
RoyerBedrockMod/
├── mods/
│   ├── fnaf1/                      # Mod FNAF 1 Oficina (BP/RP, animatrónicos, visor 3D, tools)
│   ├── shattered-pixel-dungeon/    # Port de Shattered Pixel Dungeon para Minecraft Bedrock
│   └── cofre-ruleta/               # Mod Cofre Ruleta (BP/RP y herramientas)
├── royerapp/                       # App instaladora de mods Bedrock (Kotlin + Compose: Android y Windows)
├── pagina-web/                     # Página web de descargas de mods y granjas
├── compartido/
│   └── docs/                       # Guías compartidas (props animados 60 FPS, QA BDS local)
└── .agents/                        # Skills locales del workspace
```

## Ramas de trabajo

Como cada proyecto es independiente, el trabajo diario se separa por rama saliendo desde `main`:

| Rama | Proyecto |
| --- | --- |
| `main` | Versión estable unificada de todo el monorepo |
| `app/royerapp` | App instaladora Android / Windows (`royerapp/`) |
| `mod/fnaf1` | Mod FNAF 1 Oficina (`mods/fnaf1/`) |
| `mod/shattered-pixel-dungeon` | Mod Shattered Pixel Dungeon (`mods/shattered-pixel-dungeon/`) |
| `mod/cofre-ruleta` | Mod Cofre Ruleta (`mods/cofre-ruleta/`) |
| `web/pagina-web` | Página web (`pagina-web/`) |

> **Nota:** `compartido/bds_qa/` (binarios del Bedrock Dedicated Server) y los outputs de compilación (`build/`, `dist/`, `node_modules/`, `.gradle/`) están ignorados en `.gitignore`.
