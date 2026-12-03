"""
Compatibilidad: desde el plano v5 la pizzería la genera `tools/fnaf1_estructura_v5.py`.

Este módulo se conserva porque otras herramientas (por ejemplo `fnaf1_v9_escena.py`) importan `construir_grid`.
Si alguien lo ejecuta, genera el plano v5 (estructuras, mapa_coords.js, nodos y luces) y NO vuelve a escribir
el plano viejo de 55x8x54. El plano viejo quedó respaldado en backups/pizzeria_v4_antes_v5_*/tools/.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from fnaf1_estructura_v5 import construir_grid, main as _generar_v5  # noqa: E402,F401


def build_full_pizzeria():
    _generar_v5()


if __name__ == "__main__":
    _generar_v5()
