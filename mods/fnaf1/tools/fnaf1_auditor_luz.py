"""
Auditor de luz de la Pizzería v5 (día y noche).

Simula la luz de bloque de Bedrock sobre el plano (tools/fnaf1_estructura_v5.py): fuentes = luces del plano
(nivel de día o de noche), luces de la oficina tal como están en mapa_coords.js y bloques que emiten luz según su
estado (de día el escenario y la cabina prendidos, de noche apagados). La luz baja 1 por bloque y no cruza bloques
opacos. Luego mide cada sala en las celdas donde se camina y revisa:

  - DÍA: ninguna sala pública con rincones oscuros (debajo del mínimo de su sala), promedio dentro del rango que se
    ve bonito, y toda luz de día con una lámpara o fuente visible cerca (nada de luz que sale "de la nada").
  - NOCHE: que la luz de noche no cambie respecto a la foto guardada (de noche ya está bien).

    python tools/fnaf1_auditor_luz.py               reporte + mapas (mod-fnaf1/preview_luz_dia.png y _noche.png)
    python tools/fnaf1_auditor_luz.py --base        guarda la foto de la luz de noche actual (tools/datos/)

fnaf1_estructura_v5.py llama a auditar_plano() antes de exportar: si hay errores, no se escribe nada.
"""

import json
import math
import os
import re
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)

BASE_NOCHE = os.path.join(AQUI, "datos", "luz_noche_base.json")
RAIZ = os.path.normpath(os.path.join(AQUI, "..", "mod-fnaf1"))

# Rango que se ve bonito de día por sala: (mínimo en cualquier punto donde se camina, promedio mínimo, promedio máx.)
OBJETIVO_DIA = {
    "comedor":   (11, 12.5, 14.6),
    "escenario": (11, 12.5, 15.0),9o00
    "vestibulo": (11, 12.5, 14.6),
    "banos":     (10, 11.5, 14.2),
    "pasillo_o": (9, 10.5, 13.8),
    "pasillo_e": (9, 10.5, 13.8),
    "cocina":    (10, 11.0, 14.0),
    "backstage": (8, 9.5, 13.0),
    "bastidor":  (9, 10.5, 13.5),
    "armario":   (7, 8.5, 12.5),
    "cueva":     (7, 8.5, 12.5),
}
# Una luz de día necesita algo que la "explique" cerca: lámpara encima o un bloque que emite luz a esta distancia
DIST_FUENTE_VISIBLE = 4

TRANSPARENTES_VANILLA = ("minecraft:air", "minecraft:glass", "minecraft:glass_pane", "minecraft:iron_bars",
                         "minecraft:chain", "minecraft:light_block")
SUFIJOS_TRANSPARENTES = ("_slab", "_stairs", "_fence", "_carpet", "_door", "_trapdoor", "_pane", "_wall_sign",
                         "_button", "_pressure_plate")


# ─────────────────────────────────────────────────────────────
# Bloques: opacidad y emisión según el estado
# ─────────────────────────────────────────────────────────────

_BLOQUES = None


def _bloques():
    global _BLOQUES
    if _BLOQUES is None:
        _BLOQUES = {}
        d = os.path.join(RAIZ, "BP", "blocks")
        for f in os.listdir(d):
            if f.endswith(".json"):
                b = json.load(open(os.path.join(d, f), encoding="utf-8"))["minecraft:block"]
                _BLOQUES[b["description"]["identifier"]] = b
    return _BLOQUES


_COND = re.compile(r"q\.block_state\('([^']+)'\)\s*==\s*('?)([^'&\s)]+)\2")


def _cumple(cond, estados):
    for clave, _, valor in _COND.findall(cond):
        actual = estados.get(clave)
        if actual is None:
            return False
        if str(actual).lower() != str(valor).lower():
            return False
    return True


def emision(spec):
    ident, st = spec
    if ident.startswith("minecraft:light_block_"):
        return int(ident.rsplit("_", 1)[1])
    b = _bloques().get(ident)
    if not b:
        return 0
    nivel = b["components"].get("minecraft:light_emission", 0)
    for p in b.get("permutations", []):
        if "minecraft:light_emission" in p["components"] and _cumple(p["condition"], st):
            nivel = p["components"]["minecraft:light_emission"]
    return int(nivel)


def opaco(spec):
    ident = spec[0]
    if ident.startswith(TRANSPARENTES_VANILLA) or ident.endswith(SUFIJOS_TRANSPARENTES):
        return False
    if ident.startswith("fnaf1:"):
        b = _bloques().get(ident)
        if not b:
            return True
        return b["components"].get("minecraft:light_dampening", 15) >= 15
    return True


# ─────────────────────────────────────────────────────────────
# Simulación de la luz
# ─────────────────────────────────────────────────────────────

def fuentes(g, modo, luces, luces_oficina, prenden_de_dia):
    """{celda: nivel}. modo 'dia' o 'noche'."""
    out = {}

    def poner(c, n):
        if n > out.get(c, 0):
            out[c] = n

    for x, y, z, dia, noche, lampara in luces:
        poner((x, y, z), dia if modo == "dia" else noche)
    for l in luces_oficina:
        poner((l["x"], l["y"], l["z"]), l["dia"] if modo == "dia" else l["noche"])
    prenden = set(prenden_de_dia)
    for c, spec in g.items():
        ident, st = spec
        if not ident.startswith("fnaf1:"):
            continue
        if c in prenden:
            st = dict(st)
            st["fnaf1:encendida"] = 1 if modo == "dia" else 0
        n = emision((ident, st))
        if n:
            poner(c, n)
    return out


def propagar(g, srcs):
    """Luz de bloque: baja 1 por paso, no entra a bloques opacos (las fuentes sí irradian aunque sean opacas)."""
    luz = dict(srcs)
    cubetas = [[] for _ in range(16)]
    for c, n in srcs.items():
        cubetas[n].append(c)
    for nivel in range(15, 1, -1):
        for (x, y, z) in cubetas[nivel]:
            if luz.get((x, y, z), 0) != nivel:
                continue
            for d in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)):
                v = (x + d[0], y + d[1], z + d[2])
                spec = g.get(v)
                if spec is None or opaco(spec):
                    continue
                if luz.get(v, 0) < nivel - 1:
                    luz[v] = nivel - 1
                    cubetas[nivel - 1].append(v)
    return luz


# ─────────────────────────────────────────────────────────────
# Medición por sala
# ─────────────────────────────────────────────────────────────

def _estorba(PL, spec):
    return PL.forma_solida(spec) is not None


def caminables(PL, g, sala):
    """Celdas (x, y, z) a la altura de los pies donde se puede parar alguien dentro de la sala."""
    x0, z0, x1, z1 = PL.SALAS[sala]["muros"]
    techo = PL.SALAS[sala]["techo"]
    out = []
    for x in range(x0 + 1, x1):
        for z in range(z0 + 1, z1):
            if PL.OFICINA[0] <= x <= PL.OFICINA[2] and PL.OFICINA[1] <= z <= PL.OFICINA[3]:
                continue
            for y in range(1, techo - 1):
                pies, cabeza = g.get((x, y, z)), g.get((x, y + 1, z))
                piso = g.get((x, y - 1, z))
                if pies is None or cabeza is None or piso is None:
                    continue
                if "fnaf1:velo_oscuridad" in (pies[0], cabeza[0]):     # oscuridad a propósito (puertas de la oficina)
                    break
                if not _estorba(PL, pies) and not _estorba(PL, cabeza) and _estorba(PL, piso):
                    out.append((x, y, z))
                    break
    return out


def medir(luz, celdas):
    vals = sorted(luz.get(c, 0) for c in celdas)
    if not vals:
        return None
    n = len(vals)
    return {"n": n, "min": vals[0], "p10": vals[n // 10], "media": sum(vals) / n, "max": vals[-1],
            "pct15": sum(1 for v in vals if v >= 15) / n}


FIXTURES = ("fnaf1:lampara_tubo", "fnaf1:lampara_colgante", "fnaf1:luces_escenario", "fnaf1:farol_cueva")


def _hay_fuente_visible(g, c, lampara):
    """Lámpara encima o una fuente visible a <= DIST_FUENTE_VISIBLE en horizontal (a cualquier altura del cuarto)."""
    x, y, z = c
    if lampara:
        return True
    for dx in range(-DIST_FUENTE_VISIBLE, DIST_FUENTE_VISIBLE + 1):
        for dz in range(-DIST_FUENTE_VISIBLE, DIST_FUENTE_VISIBLE + 1):
            for yy in range(0, 8):
                spec = g.get((x + dx, yy, z + dz))
                if spec and spec[0].startswith("fnaf1:") and (spec[0] in FIXTURES or emision(spec) > 0):
                    return True
    return False


def sala_de(PL, x, z):
    for nombre, s in PL.SALAS.items():
        x0, z0, x1, z1 = s["muros"]
        if x0 < x < x1 and z0 < z < z1:
            return nombre
    return None


def auditar_plano(g, PL=None, luces_oficina=None, imprimir=False):
    """Devuelve (errores, reporte). Errores: rincones oscuros de día, promedios fuera de rango, luces sin fuente
    visible y cualquier cambio en la luz de noche respecto a la foto guardada."""
    if PL is None:
        import fnaf1_estructura_v5 as PL
    if luces_oficina is None:
        luces_oficina = PL.luces_oficina_actuales()
    prenden = PL.escenario_v5()[1]
    luz_dia = propagar(g, fuentes(g, "dia", PL.LUCES, luces_oficina, prenden))
    luz_noche = propagar(g, fuentes(g, "noche", PL.LUCES, luces_oficina, prenden))
    errores, reporte = [], {}
    for sala, (minimo, media_min, media_max) in OBJETIVO_DIA.items():
        celdas = caminables(PL, g, sala)
        m = medir(luz_dia, celdas)
        reporte[sala] = {"dia": m, "noche": medir(luz_noche, celdas)}
        if m is None:
            errores.append(f"luz de día: {sala} no tiene celdas caminables (¿cambió la sala?)")
            continue
        oscuras = [c for c in celdas if luz_dia.get(c, 0) < minimo]
        if oscuras:
            muestra = ", ".join(f"{c}={luz_dia.get(c, 0)}" for c in oscuras[:6])
            errores.append(f"luz de día: {sala} tiene {len(oscuras)} rincones oscuros (< {minimo}): {muestra}")
        if not media_min <= m["media"] <= media_max:
            errores.append(f"luz de día: {sala} promedia {m['media']:.1f} (bonito: {media_min}..{media_max})")
    for x, y, z, dia, noche, lampara in PL.LUCES:
        if dia > 0 and sala_de(PL, x, z) in OBJETIVO_DIA and not _hay_fuente_visible(g, (x, y, z), lampara):
            errores.append(f"luz de día sin lámpara ni fuente visible cerca: {(x, y, z)}")
    if os.path.isfile(BASE_NOCHE):
        base = json.load(open(BASE_NOCHE, encoding="utf-8"))
        actual = {f"{x},{y},{z}": v for (x, y, z), v in luz_noche.items() if v > 0}
        cambios = [k for k in set(base) | set(actual) if base.get(k, 0) != actual.get(k, 0)]
        if cambios:
            errores.append(f"la luz de NOCHE cambió en {len(cambios)} celdas (de noche ya estaba bien): "
                           f"{', '.join(sorted(cambios)[:5])}... Si fue a propósito: python tools/fnaf1_auditor_luz.py --base")
    if imprimir:
        print(f"{'sala':<10} {'celdas':>6} | {'DÍA min':>7} {'p10':>4} {'media':>6} {'máx':>4} | {'NOCHE media':>11}")
        for sala, r in reporte.items():
            d, n = r["dia"], r["noche"]
            if d:
                print(f"{sala:<10} {d['n']:>6} | {d['min']:>7} {d['p10']:>4} {d['media']:>6.1f} {d['max']:>4} | "
                      f"{n['media']:>11.1f}")
    return errores, reporte, luz_dia, luz_noche


# ─────────────────────────────────────────────────────────────
# Mapas de calor (vista de planta)
# ─────────────────────────────────────────────────────────────

def mapa_png(PL, g, luz, ruta, titulo):
    from PIL import Image, ImageDraw, ImageFont
    esc = 9
    lx0, _, lz0, lx1, _, lz1 = PL.LOTE
    W, H = (lx1 - lx0 + 1) * esc, (lz1 - lz0 + 1) * esc + 30
    img = Image.new("RGB", (W, H), (12, 12, 16))
    d = ImageDraw.Draw(img)
    try:
        f = ImageFont.truetype("arialbd.ttf", 15)
        fs = ImageFont.truetype("arial.ttf", 11)
    except OSError:
        f = fs = ImageFont.load_default()

    def color(v):
        t = v / 15.0
        return (int(30 + 225 * t ** 1.1), int(26 + 210 * t ** 1.5), int(40 + 120 * t ** 3))

    for sala in list(OBJETIVO_DIA) + ["oficina"]:
        if sala == "oficina":
            x0, z0, x1, z1 = PL.OFICINA
            celdas = []
            for x in range(x0 + 1, x1):
                for z in range(z0 + 1, z1):
                    for y in range(1, 4):
                        if not _estorba(PL, g.get((x, y, z), PL.AIR)) and _estorba(PL, g.get((x, y - 1, z), PL.AIR)):
                            celdas.append((x, y, z))
                            break
        else:
            celdas = caminables(PL, g, sala)
        for (x, y, z) in celdas:
            v = luz.get((x, y, z), 0)
            px, pz = (x - lx0) * esc, (z - lz0) * esc + 30
            d.rectangle([px, pz, px + esc - 1, pz + esc - 1], fill=color(v))
            if esc >= 9:
                d.text((px + 1, pz - 1), f"{v:x}", fill=(0, 0, 0) if v > 9 else (200, 200, 200), font=fs)
    for nombre, s in PL.SALAS.items():
        x0, z0, x1, z1 = s["muros"]
        d.rectangle([(x0 - lx0) * esc + esc // 2, (z0 - lz0) * esc + 30 + esc // 2,
                     (x1 - lx0) * esc + esc // 2, (z1 - lz0) * esc + 30 + esc // 2], outline=(90, 90, 110))
    d.text((8, 6), titulo, fill=(255, 255, 255), font=f)
    img.save(ruta)


def main():
    import fnaf1_estructura_v5 as PL
    g, _ = PL.construir_grid()
    luces_oficina = PL.luces_oficina_actuales()
    if "--base" in sys.argv:
        prenden = PL.escenario_v5()[1]
        luz_noche = propagar(g, fuentes(g, "noche", PL.LUCES, luces_oficina, prenden))
        os.makedirs(os.path.dirname(BASE_NOCHE), exist_ok=True)
        json.dump({f"{x},{y},{z}": v for (x, y, z), v in sorted(luz_noche.items()) if v > 0},
                  open(BASE_NOCHE, "w", encoding="utf-8"), separators=(",", ":"))
        print(f"Foto de la luz de noche guardada: {BASE_NOCHE} ({sum(1 for v in luz_noche.values() if v)} celdas)")
        return
    errores, reporte, luz_dia, luz_noche = auditar_plano(g, PL, luces_oficina, imprimir=True)
    mapa_png(PL, g, luz_dia, os.path.join(RAIZ, "preview_luz_dia.png"), "Luz de DÍA (nivel 0-f en cada celda donde se camina)")
    mapa_png(PL, g, luz_noche, os.path.join(RAIZ, "preview_luz_noche.png"), "Luz de NOCHE")
    for e in errores:
        print("ERR:", e)
    print(f"Auditoría de luz: {len(errores)} problemas.")


if __name__ == "__main__":
    main()
