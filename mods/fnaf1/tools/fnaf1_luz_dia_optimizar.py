"""
Optimizador de la luz de DÍA de la Pizzería v5 (la noche no se toca).

Pone luces de relleno solo de día (nivel de noche 0) donde el auditor ve rincones oscuros, siempre debajo o cerca de
una lámpara o fuente visible (nada de luz "de la nada") y nunca dentro de muebles, celdas de linterna de cámara o
huevos de pascua. Elige cada luz donde más rincones oscuros arregla y repite hasta que cada sala esté en su rango
bonito (tools/fnaf1_auditor_luz.py, OBJETIVO_DIA). Escribe la lista en fnaf1_estructura_v5.py (LUCES_DIA).

    python tools/fnaf1_luz_dia_optimizar.py
"""

import math
import os
import re
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)

import fnaf1_auditor_luz as AU  # noqa: E402

NIVEL = 15
RADIO_FIXTURE = 4          # distancia horizontal máxima a una lámpara/fuente visible
MAX_POR_SALA = 60
MARCAS = ("# >>> LUCES_DIA (lo genera tools/fnaf1_luz_dia_optimizar.py; no editar a mano)",
          "# <<< LUCES_DIA")


def incrementar(g, luz, c, nivel):
    """Agrega una fuente al mapa de luz ya calculado (la luz solo sube)."""
    if luz.get(c, 0) >= nivel:
        return
    luz[c] = nivel
    cubetas = {nivel: [c]}
    for n in range(nivel, 1, -1):
        for (x, y, z) in cubetas.get(n, []):
            if luz.get((x, y, z), 0) != n:
                continue
            for d in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)):
                v = (x + d[0], y + d[1], z + d[2])
                spec = g.get(v)
                if spec is None or AU.opaco(spec):
                    continue
                if luz.get(v, 0) < n - 1:
                    luz[v] = n - 1
                    cubetas.setdefault(n - 1, []).append(v)


def fixtures(g):
    """Celdas con algo que "explica" la luz: lámparas, barra de reflectores o bloques que emiten luz."""
    out = []
    for c, spec in g.items():
        ident = spec[0]
        if ident in ("fnaf1:lampara_tubo", "fnaf1:lampara_colgante", "fnaf1:luces_escenario", "fnaf1:farol_cueva") or (
                ident.startswith("fnaf1:") and AU.emision(spec) > 0):
            out.append(c)
    return out


def main():
    import fnaf1_estructura_v5 as PL
    g, _ = PL.construir_grid()
    oficina = PL.luces_oficina_actuales()
    prenden = PL.escenario_v5()[1]
    base_luces = [l for l in PL.LUCES if l not in PL.LUCES_DIA]
    luz = AU.propagar(g, AU.fuentes(g, "dia", base_luces, oficina, prenden))
    fix = fixtures(g)
    prohibidas = {tuple(p) for puntos in PL.LUZ_POR_CAMARA for p in puntos}
    prohibidas |= {(l[0], l[1], l[2]) for l in base_luces}
    prohibidas.add(tuple(PL.EGGS["luzBackstage"]))
    prohibidas |= {(17, 2, 44), (17, 3, 45), (17, 2, 48), (17, 3, 49), (37, 2, 44), (37, 3, 45), (37, 2, 48),
                   (37, 3, 49)}                                       # luces de pasillo que usa la oficina
    prohibidas |= {tuple(math.floor(v) for v in cam[2]) for cam in PL.CAMARAS}
    nuevas = []
    for sala, (minimo, media_min, _) in AU.OBJETIVO_DIA.items():
        celdas = AU.caminables(PL, g, sala)
        if not celdas:
            continue
        pies = {(x, z): y for (x, y, z) in celdas}
        x0, z0, x1, z1 = PL.SALAS[sala]["muros"]
        fix_sala = [(fx, fz) for (fx, fy, fz) in fix if x0 - 1 <= fx <= x1 + 1 and z0 - 1 <= fz <= z1 + 1]
        candidatos = []
        for (x, z), y in pies.items():
            if not any(max(abs(x - fx), abs(z - fz)) <= RADIO_FIXTURE for fx, fz in fix_sala):
                continue
            for dy in (1, 2):                               # a la altura de la cabeza o un poco arriba
                c = (x, y + dy, z)
                if c in prohibidas or g.get(c, PL.AIR)[0] != "minecraft:air":
                    continue
                candidatos.append(c)
                break
        puestas = 0
        while puestas < MAX_POR_SALA:
            vals = [luz.get(c, 0) for c in celdas]
            media = sum(vals) / len(vals)
            oscuras = [c for c in celdas if luz.get(c, 0) < minimo]
            if not oscuras and media >= media_min + 0.3:
                break
            objetivo = max(minimo, math.ceil(media_min + 1))

            def ganancia(c):
                cx, cy, cz = c
                tot = 0.0
                for (x, y, z) in celdas:
                    dist = abs(x - cx) + abs(y - cy) + abs(z - cz)
                    if dist > 7:
                        continue
                    nuevo = NIVEL - dist
                    actual = luz.get((x, y, z), 0)
                    if nuevo > actual:
                        peso = 3.0 if actual < minimo else 1.0
                        tot += peso * (min(nuevo, objetivo + 2) - actual) if actual < objetivo + 2 else 0.0
                return tot

            mejor = max(candidatos, key=ganancia, default=None)
            if mejor is None or ganancia(mejor) <= 0:
                break
            incrementar(g, luz, mejor, NIVEL)
            candidatos.remove(mejor)
            prohibidas.add(mejor)
            nuevas.append((mejor[0], mejor[1], mejor[2], NIVEL, 0, None, sala))
            puestas += 1
        vals = [luz.get(c, 0) for c in celdas]
        print(f"{sala:<10} +{puestas:>2} luces | min {min(vals):>2}  media {sum(vals) / len(vals):5.1f}")

    # Escribir LUCES_DIA en el plano
    ruta = os.path.join(AQUI, "fnaf1_estructura_v5.py")
    raw = open(ruta, "rb").read()
    crlf = b"\r\n" in raw
    src = raw.decode("utf-8").replace("\r\n", "\n")
    lineas = [MARCAS[0], "# Relleno de luz SOLO DE DÍA (noche 0): debajo o cerca de una lámpara visible. Sala por sala.",
              "LUCES_DIA = ["]
    sala_actual = None
    fila = []
    for x, y, z, dia, noche, lamp, sala in nuevas:
        if sala != sala_actual:
            if fila:
                lineas.append("    " + " ".join(fila))
                fila = []
            lineas.append(f"    # {sala}")
            sala_actual = sala
        fila.append(f"({x}, {y}, {z}, {dia}, 0, None),")
        if len(fila) == 6:
            lineas.append("    " + " ".join(fila))
            fila = []
    if fila:
        lineas.append("    " + " ".join(fila))
    lineas += ["]", MARCAS[1]]
    bloque = "\n".join(lineas)
    i, j = src.index(MARCAS[0]), src.index(MARCAS[1]) + len(MARCAS[1])
    src = src[:i] + bloque + src[j:]
    open(ruta, "wb").write((src.replace("\n", "\r\n") if crlf else src).encode("utf-8"))
    print(f"LUCES_DIA: {len(nuevas)} luces de relleno escritas en {ruta}")


if __name__ == "__main__":
    main()
