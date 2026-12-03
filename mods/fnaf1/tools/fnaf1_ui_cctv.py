"""
Generador de la Interfaz Visual CCTV estilo FNAF 1 original (JSON UI `RP/ui/server_form.json` + texturas pixel-art):
  - Marco CCTV transparente a pantalla completa con indicador rojo `● REC` y scanlines sutiles (`cctv_frame.png`)
  - Mapa arquitectónico blanco sobre fondo oscuro translúcido en la esquina inferior derecha (`fnaf1_cam_map.png`, 180x156)
  - 11 botones de cámara pixel-art nítidos (56x34 @ 2x) en versión apagada (gris oscuro) y activa (verde neón FNAF 1!)
    posicionados EXACTAMENTE sobre cada sala del mapa!
  - Barra ancha translúcida estilo FNAF 1 en la parte inferior central (`btn_bajar.png`) para bajar el monitor con 1 clic!
  - `RP/ui/server_form.json` condicional: solo se activa cuando `#title_text = 'fnaf1_cctv_ui'` (mantiene 100% intactos los
    demás menús de Minecraft!).
"""

import os
import json
import random
from PIL import Image, ImageDraw

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MOD = os.path.join(BASE, "mod-fnaf1")
RP = os.path.join(MOD, "RP")
TEX_UI = os.path.join(RP, "textures", "fnaf1", "ui")
UI_DIR = os.path.join(RP, "ui")

# Mini fuente pixel-art 3x5 / 4x5 ultra nítida para etiquetas CAM 1A..7, REC, YOU, BAJAR
FONT_3X5 = {
    "A": ["010", "101", "111", "101", "101"],
    "B": ["110", "101", "110", "101", "110"],
    "C": ["011", "100", "100", "100", "011"],
    "D": ["110", "101", "101", "101", "110"],
    "E": ["111", "100", "110", "100", "111"],
    "F": ["111", "100", "110", "100", "100"],
    "G": ["011", "100", "101", "101", "011"],
    "H": ["101", "101", "111", "101", "101"],
    "I": ["111", "010", "010", "010", "111"],
    "J": ["001", "001", "001", "101", "010"],
    "K": ["101", "101", "110", "101", "101"],
    "L": ["100", "100", "100", "100", "111"],
    "M": ["101", "111", "111", "101", "101"],
    "N": ["111", "101", "101", "101", "101"],
    "O": ["010", "101", "101", "101", "010"],
    "P": ["110", "101", "110", "100", "100"],
    "R": ["110", "101", "110", "101", "101"],
    "S": ["011", "100", "010", "001", "110"],
    "T": ["111", "010", "010", "010", "010"],
    "U": ["101", "101", "101", "101", "111"],
    "V": ["101", "101", "101", "101", "010"],
    "W": ["101", "101", "111", "111", "101"],
    "Y": ["101", "101", "010", "010", "010"],
    "0": ["111", "101", "101", "101", "111"],
    "1": ["010", "110", "010", "010", "111"],
    "2": ["111", "001", "111", "100", "111"],
    "3": ["111", "001", "111", "001", "111"],
    "4": ["101", "101", "111", "001", "001"],
    "5": ["111", "100", "111", "001", "111"],
    "6": ["111", "100", "111", "101", "111"],
    "7": ["111", "001", "001", "010", "010"],
    " ": ["000", "000", "000", "000", "000"],
    "-": ["000", "000", "111", "000", "000"],
}


def draw_pixel_text(draw, text, x, y, color, scale=2, spacing=1):
    cx = x
    for ch in text.upper():
        pat = FONT_3X5.get(ch, FONT_3X5[" "])
        for ry, row in enumerate(pat):
            for rx, bit in enumerate(row):
                if bit == "1":
                    draw.rectangle(
                        [cx + rx * scale, y + ry * scale, cx + (rx + 1) * scale - 1, y + (ry + 1) * scale - 1],
                        fill=color,
                    )
        cx += (3 + spacing) * scale


def text_width(text, scale=2, spacing=1):
    if not text:
        return 0
    return (len(text) * (3 + spacing) - spacing) * scale


# v5: el mapa y los botones salen del plano real de la pizzería (tools/fnaf1_estructura_v5.py),
# así el minimapa del monitor siempre coincide con el edificio construido.
import sys  # noqa: E402
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fnaf1_estructura_v5 as PLANO  # noqa: E402

MAPA_ESCALA = 2.7          # px de UI por bloque
MAPA_X0, MAPA_Z0 = 4, 1    # esquina noroeste del edificio (sin la fachada)
MAPA_OX, MAPA_OY = 13, 8   # margen dentro del recuadro de 180x156 (edificio x 4..60)
BOTON_W, BOTON_H = 28, 17


def plano_a_ui(x, z):
    return (MAPA_OX + (x - MAPA_X0) * MAPA_ESCALA, MAPA_OY + (z - MAPA_Z0) * MAPA_ESCALA)


# Punto del plano (x, z) donde va el centro del botón de cada cámara. Ordenados en columnas y filas:
#   columna oeste (x=9): 5 backstage, 1C cueva, 2A arriba del pasillo oeste, 3 armario, 2B abajo junto a la oficina
#   columna central (x=27): 1A escenario, 1B comedor, 6 cocina      columna este: 7 baños, 4A y 4B junto al pasillo este
#   filas: 5/1A/7 arriba, 1C/1B, 3/6, y 2B/4B abajo a la altura de la oficina
ANCLAS_BOTON = {
    "5": (9.0, 5.1), "1A": (27.0, 5.1), "7": (51.0, 5.1),
    "1C": (9.0, 19.9), "1B": (27.0, 19.9),
    "2A": (9.0, 28.4), "4A": (45.9, 32.5),
    "3": (9.0, 36.6), "6": (27.0, 36.6),
    "2B": (9.0, 48.0), "4B": (45.9, 48.0),
}


def _layout_camaras():
    out = []
    for cid, *_ in PLANO.CAMARAS:
        label = cid.replace("CAM ", "")
        ux, uy = plano_a_ui(*ANCLAS_BOTON[label])
        x = int(round(min(180 - BOTON_W, max(0, ux - BOTON_W / 2))))
        y = int(round(min(156 - BOTON_H, max(0, uy - BOTON_H / 2))))
        out.append((label.lower(), label, [x, y]))
    for i, (_, a, (ax, ay)) in enumerate(out):
        for _, b, (bx, by) in out[i + 1:]:
            if ax < bx + BOTON_W and bx < ax + BOTON_W and ay < by + BOTON_H and by < ay + BOTON_H:
                raise SystemExit(f"Los botones {a} y {b} del minimapa se tapan")
    return out


# [x, y] de cada botón dentro del mapa 180x156 (mismo orden que MAPA_FNAF1.camaras)
CAM_LAYOUT = _layout_camaras()


def build_ui_textures():
    os.makedirs(TEX_UI, exist_ok=True)

    # 1. MARCO CCTV RESPONSIVO (funciona perfecto en PC 16:9, ultrawide 21:9, tablet 4:3 y celular 19.5:9 / 20:9!)
    #    a) Scanlines CRT sutiles en patrón repetible 16x16 (`tiled: true`)
    scan = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    ds = ImageDraw.Draw(scan)
    for y in range(0, 16, 4):
        ds.line([(0, y), (15, y)], fill=(10, 20, 14, 22))
    scan.save(os.path.join(TEX_UI, "cctv_scanlines.png"))

    #    a2) Viñeta óptica muy leve de lente CCTV (160x90 -> centro 100% limpio, esquinas suavemente oscurecidas)
    vw, vh = 160, 90
    vig = Image.new("RGBA", (vw, vh), (0, 0, 0, 0))
    vpx = vig.load()
    for y in range(vh):
        ny = (y / (vh - 1)) * 2.0 - 1.0
        for x in range(vw):
            nx = (x / (vw - 1)) * 2.0 - 1.0
            r = (nx * nx + ny * ny) ** 0.5
            # Centro libre hasta r=0.72; degradado suave en bordes hasta alpha ~70 en las esquinas extremas
            t = max(0.0, min(1.0, (r - 0.72) / 0.70))
            a = int(round((t * t) * 72))
            if a > 0:
                vpx[x, y] = (4, 9, 7, a)
    vig.save(os.path.join(TEX_UI, "cctv_vignette.png"))

    #    a3) Marcas sutiles de visor de cámara (esquinas interiores en L + retícula central muy tenue)
    bw, bh = 320, 180
    brk = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
    dbrk = ImageDraw.Draw(brk)
    col_c = (212, 232, 220, 62)
    m, arm = 14, 12
    # 4 esquinas en L muy finas dentro del marco
    dbrk.line([(m, m), (m + arm, m)], fill=col_c, width=1)
    dbrk.line([(m, m), (m, m + arm)], fill=col_c, width=1)
    dbrk.line([(bw - 1 - m, m), (bw - 1 - m - arm, m)], fill=col_c, width=1)
    dbrk.line([(bw - 1 - m, m), (bw - 1 - m, m + arm)], fill=col_c, width=1)
    dbrk.line([(m, bh - 1 - m), (m + arm, bh - 1 - m)], fill=col_c, width=1)
    dbrk.line([(m, bh - 1 - m), (m, bh - 1 - m - arm)], fill=col_c, width=1)
    dbrk.line([(bw - 1 - m, bh - 1 - m), (bw - 1 - m - arm, bh - 1 - m)], fill=col_c, width=1)
    dbrk.line([(bw - 1 - m, bh - 1 - m), (bw - 1 - m, bh - 1 - m - arm)], fill=col_c, width=1)
    # Cruz de enfoque central ultra sutil (hueco al centro para no tapar la vista)
    cx, cy = bw // 2, bh // 2
    col_mid = (210, 232, 218, 34)
    dbrk.line([(cx - 10, cy), (cx - 4, cy)], fill=col_mid, width=1)
    dbrk.line([(cx + 4, cy), (cx + 10, cy)], fill=col_mid, width=1)
    dbrk.line([(cx, cy - 8), (cx, cy - 3)], fill=col_mid, width=1)
    dbrk.line([(cx, cy + 3), (cx, cy + 8)], fill=col_mid, width=1)
    brk.save(os.path.join(TEX_UI, "cctv_brackets.png"))

    #    b) Píxeles nítidos para las 4 líneas blancas del marco CCTV (externa nítida + brillo interno sutil)
    bpx = Image.new("RGBA", (4, 4), (232, 236, 232, 224))
    bpx.save(os.path.join(TEX_UI, "cctv_border_px.png"))
    bglow = Image.new("RGBA", (4, 4), (232, 236, 232, 82))
    bglow.save(os.path.join(TEX_UI, "cctv_border_glow.png"))

    #    c) Insignia `● REC` dividida en punto rojo parpadeante (`cctv_rec_dot.png`) + texto `REC` (`cctv_rec_txt.png`)
    rec = Image.new("RGBA", (112, 36), (0, 0, 0, 0))
    drec = ImageDraw.Draw(rec)
    drec.ellipse([4, 6, 28, 30], fill=(215, 28, 28, 248), outline=(255, 112, 112, 230), width=2)
    draw_pixel_text(drec, "REC", 38, 8, (242, 245, 242, 242), scale=4, spacing=1)
    rec.save(os.path.join(TEX_UI, "cctv_rec.png"))

    rec_dot = Image.new("RGBA", (112, 36), (0, 0, 0, 0))
    dd = ImageDraw.Draw(rec_dot)
    dd.ellipse([4, 6, 28, 30], fill=(224, 30, 30, 250), outline=(255, 120, 120, 235), width=2)
    rec_dot.save(os.path.join(TEX_UI, "cctv_rec_dot.png"))

    rec_txt = Image.new("RGBA", (112, 36), (0, 0, 0, 0))
    dt = ImageDraw.Draw(rec_txt)
    draw_pixel_text(dt, "REC", 38, 8, (242, 245, 242, 242), scale=4, spacing=1)
    rec_txt.save(os.path.join(TEX_UI, "cctv_rec_txt.png"))

    #    d) Conservar también `cctv_frame.png` (320x180) por compatibilidad con herramientas de vista previa
    frame = Image.new("RGBA", (320, 180), (0, 0, 0, 0))
    df = ImageDraw.Draw(frame)
    for y in range(0, 180, 4):
        df.line([(0, y), (319, y)], fill=(12, 20, 16, 16))
    df.rectangle([5, 5, 314, 174], outline=(228, 232, 228, 210), width=1)
    df.rectangle([6, 6, 313, 173], outline=(228, 232, 228, 80), width=1)
    df.ellipse([13, 12, 25, 24], fill=(215, 28, 28, 245), outline=(255, 100, 100, 220))
    draw_pixel_text(df, "REC", 30, 14, (240, 242, 240, 235), scale=2, spacing=1)
    frame.save(os.path.join(TEX_UI, "cctv_frame.png"))

    # 2. MAPA DEL PLANO v5 (360x312 @ 2x -> 180x156 UI) sacado de la cuadrícula real del plano: piso oscuro
    #    translúcido y UNA sola línea blanca por el centro de cada muro. Las puertas, arcos y la boca del escenario
    #    quedan abiertos solos; las ventanas (vidrio) cuentan como muro.
    W, H = 360, 312
    mp = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dm = ImageDraw.Draw(mp)
    s = 2  # escala 2x para líneas nítidas
    LINEA = (222, 228, 222, 240)
    FONDO = (10, 14, 12, 150)
    import fnaf1_auditor_luz as AU
    g, _ = PLANO.construir_grid()
    huella = PLANO.huella_edificio()
    vidrieras = {(56, z) for z in getattr(PLANO, "VIDRIERAS_Z", [])}

    def es_muro(spec):
        ident = spec[0]
        if ident.startswith(("minecraft:glass", "minecraft:iron_bars")) or "vidrio" in ident or "ventana" in ident:
            return True
        return AU.opaco(spec)

    piso = {(x, z) for (x, z) in huella if (x, z) not in vidrieras
            and any(not es_muro(g.get((x, y, z), PLANO.AIR)) for y in (2, 3, 4))}

    def esquina(x, z):
        u, v = plano_a_ui(x, z)
        return u * s, v * s

    def centro(x, z):
        u, v = plano_a_ui(x + 0.5, z + 0.5)
        return u * s, v * s

    for (x, z) in piso:
        a, b = esquina(x, z), esquina(x + 1, z + 1)
        dm.rectangle([round(a[0]), round(a[1]), round(b[0]) - 1, round(b[1]) - 1], fill=FONDO)
    alrededor = [(dx, dz) for dx in (-1, 0, 1) for dz in (-1, 0, 1) if dx or dz]
    muros = {(x, z) for (x, z) in huella if (x, z) not in piso
             and any((x + dx, z + dz) in piso for dx, dz in alrededor)}
    for (x, z) in muros:
        c = centro(x, z)
        for dx, dz in ((1, 0), (0, 1)):
            if (x + dx, z + dz) in muros:
                dm.line([c, centro(x + dx, z + dz)], fill=LINEA, width=3)
        if not any((x + dx, z + dz) in muros for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1))):
            dm.rectangle([c[0] - 1, c[1] - 1, c[0] + 1, c[1] + 1], fill=LINEA)

    # Cuadrito "YOU" en la oficina
    cx, cy = plano_a_ui(27.5, 46.5)
    dm.rectangle([round((cx - 5) * s), round((cy - 4) * s), round((cx + 5) * s), round((cy + 6) * s)],
                 fill=(230, 234, 230, 240))
    draw_pixel_text(dm, "YOU", round((cx - 5) * s), round((cy - 12) * s), (236, 240, 236, 240), scale=2, spacing=1)

    mp.save(os.path.join(TEX_UI, "fnaf1_cam_map.png"))

    # 3. 22 BOTONES DE CÁMARA CRISP (56x34 @ 2x -> 28x17 UI!) — OFF (gris) y ON (verde neón FNAF 1!)
    for slug, label, _ in CAM_LAYOUT:
        for state, bg_col, inner_col, border_col, txt_col in [
            ("off", (44, 48, 52, 238),  (60, 64, 70, 238),   (222, 226, 222, 255), (238, 242, 238, 255)),
            ("on",  (124, 186, 36, 250),(152, 216, 48, 250), (248, 255, 238, 255), (255, 255, 255, 255)),
        ]:
            b = Image.new("RGBA", (56, 34), bg_col)
            db = ImageDraw.Draw(b)
            db.rectangle([0, 0, 55, 33], fill=bg_col, outline=border_col, width=2)
            db.rectangle([3, 3, 52, 15], fill=inner_col)
            # "CAM" arriba + número ("1A", "1B", ..., "7") abajo centrado
            w_cam = text_width("CAM", scale=2, spacing=1)
            draw_pixel_text(db, "CAM", (56 - w_cam) // 2, 5, txt_col, scale=2, spacing=1)
            w_num = text_width(label, scale=2, spacing=1)
            draw_pixel_text(db, label, (56 - w_num) // 2, 19, txt_col, scale=2, spacing=1)
            b.save(os.path.join(TEX_UI, f"btn_{slug}_{state}.png"))

    # 4. BARRA ANCHA INFERIOR ESTILO FNAF 1 PARA BAJAR EL MONITOR (320x44 @ 2x -> 160x22 UI!)
    bar = Image.new("RGBA", (320, 44), (0, 0, 0, 0))
    dbar = ImageDraw.Draw(bar)
    dbar.rectangle([2, 2, 317, 41], fill=(58, 64, 70, 175), outline=(228, 234, 230, 235), width=2)
    dbar.rectangle([5, 5, 314, 38], outline=(160, 170, 166, 120), width=1)
    # Flechas dobles hacia abajo a izquierda y derecha (icono icónico de FNAF 1!)
    for fx in (22, 286):
        dbar.line([(fx - 10, 13), (fx, 23), (fx + 10, 13)], fill=(238, 244, 240, 245), width=3)
        dbar.line([(fx - 10, 21), (fx, 31), (fx + 10, 21)], fill=(238, 244, 240, 245), width=3)
    txt = "BAJAR MONITOR"
    tw = text_width(txt, scale=3, spacing=1)
    draw_pixel_text(dbar, txt, (320 - tw) // 2, 15, (242, 246, 242, 250), scale=3, spacing=1)
    bar.save(os.path.join(TEX_UI, "btn_bajar.png"))

    # La máscara comparte proporciones y borde visible con su botón, incluso al escalar la interfaz.
    for filename, base in [("btn_hover.png", b), ("btn_bajar_hover.png", bar)]:
        hov = Image.new("RGBA", base.size)
        left, top, right, bottom = base.getbbox()
        ImageDraw.Draw(hov).rectangle((left, top, right - 1, bottom - 1),
                                     fill=(255, 255, 255, 52), outline=(255, 255, 255, 220), width=2)
        hov.save(os.path.join(TEX_UI, filename))

    # 6. ESTÁTICA DE TV ANIMADA EN 4 CUADROS (128x512 -> 4 frames de 128x128 para flip_book a 18 FPS!)
    #    Grano blanco/negro CRT + bandas horizontales blancas de interferencia como en FNAF 1 original!
    strip = Image.new("RGBA", (128, 512), (0, 0, 0, 255))
    px = strip.load()
    for fidx in range(4):
        rng = random.Random(900 + fidx * 37)
        y0 = fidx * 128
        # 2-3 franjas horizontales de interferencia blanca por cuadro
        bands = [rng.randint(4, 120) for _ in range(3)]
        for y in range(128):
            in_band = any(abs(y - by) <= 2 for by in bands)
            scan = (y % 2 == 0)
            for x in range(128):
                v = rng.randint(15, 240)
                if in_band:
                    v = min(255, v + 85)
                elif scan:
                    v = max(0, v - 35)
                # Estática monocroma fría CRT
                px[x, y0 + y] = (v, min(255, v + 4), v, 255)
    strip.save(os.path.join(TEX_UI, "cctv_static_strip.png"))

    # 6B. DISTORSIÓN PREDETERMINADA DE CÁMARAS NORMALES: LÍNEAS HORIZONTALES CRT/VHS DE MUY BAJA OPACIDAD
    #     (256x1536 -> 6 cuadros de 256x256 a 10 FPS: scanlines finas + banda suave descendiendo + 3-4 líneas
    #      horizontales delgadas de interferencia CRT; CERO grano ruidoso, jamás estorba la vista!)
    lw, lh, n_frames = 256, 256, 6
    lines_strip = Image.new("RGBA", (lw, lh * n_frames), (0, 0, 0, 0))
    dl = ImageDraw.Draw(lines_strip)
    for fidx in range(n_frames):
        rng = random.Random(2400 + fidx * 53)
        y0 = fidx * lh
        # 1) Scanlines horizontales finísimas y parejas (1 px cada 4 px)
        for y in range(0, lh, 4):
            dl.line([(0, y0 + y), (lw - 1, y0 + y)], fill=(8, 16, 12, 24))
            if y + 1 < lh:
                dl.line([(0, y0 + y + 1), (lw - 1, y0 + y + 1)], fill=(215, 232, 224, 12))

        # 2) Banda horizontal suave de barrido VHS bajando cuadro a cuadro (degradado muy tenue)
        band_c = int((fidx / float(n_frames)) * lh)
        band_r = 12
        for dy in range(-band_r, band_r + 1):
            yy = (band_c + dy) % lh
            k = 1.0 - abs(dy) / float(band_r + 1)
            a_band = int(round(24 * (k * k)))
            if a_band > 0:
                dl.line([(0, y0 + yy), (lw - 1, y0 + yy)], fill=(224, 238, 230, a_band))

        # 3) 4 líneas horizontales delgadas de distorsión/tracking (1-2 px, muy baja opacidad, ancho completo o largo)
        ys_usadas = []
        for _ in range(4):
            for _t in range(12):
                ly = rng.randint(6, lh - 7)
                if all(abs(ly - u) > 18 for u in ys_usadas):
                    ys_usadas.append(ly)
                    break
            grosor = 1 if rng.random() < 0.7 else 2
            a_ln = rng.randint(26, 48)
            x1 = rng.randint(0, 28) if rng.random() < 0.45 else 0
            x2 = lw - 1 - (rng.randint(0, 28) if rng.random() < 0.45 else 0)
            col_ln = (232, 244, 236, a_ln)
            for gy in range(grosor):
                if ly + gy < lh:
                    dl.line([(x1, y0 + ly + gy), (x2, y0 + ly + gy)], fill=col_ln)
            # Micro-sombra de 1 px justo debajo para dar relieve de señal analógica
            if ly + grosor < lh:
                dl.line([(x1, y0 + ly + grosor), (x2, y0 + ly + grosor)], fill=(6, 12, 10, max(12, a_ln // 2)))

        # 4) 2 micro-trazos horizontales muy finos adicionales (sutil parpadeo de sincronía)
        for _ in range(2):
            ly = rng.randint(4, lh - 5)
            x1 = rng.randint(0, lw // 3)
            x2 = min(lw - 1, x1 + rng.randint(lw // 3, int(lw * 0.75)))
            dl.line([(x1, y0 + ly), (x2, y0 + ly)], fill=(238, 248, 242, rng.randint(22, 38)))

    lines_strip.save(os.path.join(TEX_UI, "cctv_lines_strip.png"))

    # 7. FONDO NEGRO SÓLIDO PARA CAM 6 (16x16) + BANNER CENTRADO "- CAMERA DISABLED - / AUDIO ONLY" (240x64)
    blk = Image.new("RGBA", (16, 16), (5, 6, 8, 255))
    blk.save(os.path.join(TEX_UI, "cam6_black.png"))

    ban = Image.new("RGBA", (240, 64), (0, 0, 0, 0))
    dban = ImageDraw.Draw(ban)
    t1 = "- CAMERA DISABLED -"
    t2 = "AUDIO ONLY"
    w1 = text_width(t1, scale=3, spacing=1)
    w2 = text_width(t2, scale=3, spacing=1)
    draw_pixel_text(dban, t1, (240 - w1) // 2, 10, (242, 244, 242, 250), scale=3, spacing=1)
    draw_pixel_text(dban, t2, (240 - w2) // 2, 36, (190, 198, 194, 235), scale=3, spacing=1)
    ban.save(os.path.join(TEX_UI, "cam6_banner.png"))

    # 8. BOTÓN "LUZ" JUNTO A BAJAR MONITOR (104x44 @ 2x -> 52x22 UI!) + PNG 1x1 TRANSPARENTE PARA CLIC EN PANTALLA
    luz = Image.new("RGBA", (104, 44), (0, 0, 0, 0))
    dluz = ImageDraw.Draw(luz)
    dluz.rectangle([2, 2, 101, 41], fill=(56, 62, 50, 190), outline=(238, 224, 128, 240), width=2)
    dluz.rectangle([5, 5, 98, 38], outline=(180, 170, 96, 120), width=1)
    # Iconito de foco/linterna a la izquierda + "LUZ"
    dluz.ellipse([11, 12, 25, 26], fill=(252, 232, 112, 250), outline=(255, 252, 210, 255))
    dluz.rectangle([15, 26, 21, 31], fill=(170, 174, 180, 255))
    draw_pixel_text(dluz, "LUZ", 34, 15, (252, 246, 200, 250), scale=3, spacing=1)
    luz.save(os.path.join(TEX_UI, "btn_luz_cam.png"))

    tr = Image.new("RGBA", (4, 4), (0, 0, 0, 0))
    tr.save(os.path.join(TEX_UI, "transparent.png"))
    # Brillo cálido visible mientras mantienes presionada la parte izquierda de la cámara!
    pr = Image.new("RGBA", (16, 16), (255, 250, 215, 58))
    pr.save(os.path.join(TEX_UI, "cam_light_pressed.png"))


def make_cam_button(slug, label, offset, size, layer=20, sound="ui.cartography_table.take_result", vol=0.55, pitch=2.0, offset_mob=None, size_mob=None):
    """Un solo botón ultraligero (`fnaf1_fast_button`, sin la sobrecarga de @common.button) por cámara:
    muestra `btn_<slug>_off` como base y superpone `btn_<slug>_on` solo si esta cámara está activa -> 50% menos botones y ~9x menos nodos UI!"""
    tok_on = f"FNAF_CAM_{label}_ON"
    tok_off = f"FNAF_CAM_{label}_OFF"
    wrap = {
        "type": "panel",
        "anchor_from": "top_left",
        "anchor_to": "top_left",
        "$fnaf1_btn_off|default": offset,
        "$fnaf1_btn_sz|default": size,
        "offset": "$fnaf1_btn_off",
        "size": "$fnaf1_btn_sz",
        "layer": layer,
        "bindings": [
            {
                "binding_name": "#form_button_text",
                "binding_type": "collection",
                "binding_collection_name": "form_buttons"
            },
            {
                "binding_type": "view",
                "source_property_name": f"((#form_button_text = '{tok_off}') or (#form_button_text = '{tok_on}'))",
                "target_property_name": "#visible"
            }
        ],
        "controls": [
            {
                f"cam_{slug}@server_form.fnaf1_fast_button": {
                    "size": ["100%", "100%"],
                    "layer": 2,
                    "sound_name": sound,
                    "sound_volume": vol,
                    "sound_pitch": pitch,
                    "bindings": [
                        {
                            "binding_type": "collection_details",
                            "binding_collection_name": "form_buttons"
                        }
                    ],
                    "controls": [
                        {
                            "base_off": {
                                "type": "image",
                                "texture": f"textures/fnaf1/ui/btn_{slug}_off",
                                "size": ["100%", "100%"],
                                "layer": 1
                            }
                        },
                        {
                            "active_on": {
                                "type": "image",
                                "texture": f"textures/fnaf1/ui/btn_{slug}_on",
                                "size": ["100%", "100%"],
                                "layer": 2,
                                "bindings": [
                                    {
                                        "binding_name": "#form_button_text",
                                        "binding_type": "collection",
                                        "binding_collection_name": "form_buttons"
                                    },
                                    {
                                        "binding_type": "view",
                                        "source_property_name": f"(#form_button_text = '{tok_on}')",
                                        "target_property_name": "#visible"
                                    }
                                ]
                            }
                        },
                        {"default": {"type": "panel"}},
                        {
                            "hover": {
                                "type": "image",
                                "texture": "textures/fnaf1/ui/btn_hover",
                                "size": ["100%", "100%"],
                                "layer": 3
                            }
                        },
                        {
                            "pressed": {
                                "type": "image",
                                "texture": "textures/fnaf1/ui/btn_hover",
                                "size": ["100%", "100%"],
                                "alpha": 0.75,
                                "layer": 3
                            }
                        }
                    ]
                }
            }
        ]
    }
    if offset_mob is not None or size_mob is not None:
        v = {"requires": "($pocket_screen or $touch)"}
        if offset_mob is not None:
            v["$fnaf1_btn_off"] = offset_mob
        if size_mob is not None:
            v["$fnaf1_btn_sz"] = size_mob
        wrap["variables"] = [v]
    return {f"cam_{slug}_wrap": wrap}


def build_server_form_json():
    os.makedirs(UI_DIR, exist_ok=True)

    # Escala proporcional exacta para celular (`$pocket_screen or $touch`):
    # PC: mapa 180x156, botones 28x17 | Celular: mapa 112x97 (~0.62x), botones 17x11 -> misma proporción visual sin estorbar!
    MOB_W, MOB_H = 112, 97
    MOB_BW, MOB_BH = 17, 11
    SX, SY = MOB_W / 180.0, MOB_H / 156.0
    mob_positions = []
    for slug, label, (px, py) in CAM_LAYOUT:
        mx = int(round(min(MOB_W - MOB_BW, max(0, px * SX))))
        my = int(round(min(MOB_H - MOB_BH, max(0, py * SY))))
        mob_positions.append((slug, label, [mx, my]))
    for i, (_, a, (ax, ay)) in enumerate(mob_positions):
        for _, b, (bx, by) in mob_positions[i + 1:]:
            if ax < bx + MOB_BW and bx < ax + MOB_BW and ay < by + MOB_BH and by < ay + MOB_BH:
                raise SystemExit(f"Los botones móviles {a} y {b} del minimapa se tapan")

    # 11 botones ligeros (1 por cámara, OFF+ON unificados) -> reduce controles instanciados de 312 @common.button a 169 botones puros!
    # En CAM 6 (Cocina, solo audio) el botón dispara directo `random.anvil_use` a volumen 0.60 en CADA clic!
    map_controls = []
    for (slug, label, pos), (_, _, pos_mob) in zip(CAM_LAYOUT, mob_positions):
        if slug == "6":
            s_kw = {"sound": "random.anvil_use", "vol": 0.60, "pitch": 1.4}
        else:
            s_kw = {}
        map_controls.append(
            make_cam_button(slug, label, pos, [28, 17], offset_mob=pos_mob, size_mob=[MOB_BW, MOB_BH], **s_kw)
        )

    # Botón BAJAR MONITOR 100% CENTRADO abajo (PC: 160x22 en y=134/156 | Celular: 112x17 en y=80/97 sin tocar el mapa!)
    bajar_centered = {
        "bajar_monitor_wrap": {
            "type": "panel",
            "anchor_from": "top_middle",
            "anchor_to": "top_middle",
            "$fnaf1_bajar_off|default": [0, 134],
            "$fnaf1_bajar_sz|default": [160, 22],
            "variables": [
                {
                    "requires": "($pocket_screen or $touch)",
                    "$fnaf1_bajar_off": [0, 80],
                    "$fnaf1_bajar_sz": [112, 17]
                }
            ],
            "offset": "$fnaf1_bajar_off",
            "size": "$fnaf1_bajar_sz",
            "layer": 20,
            "bindings": [
                {"binding_name": "#form_button_text", "binding_type": "collection", "binding_collection_name": "form_buttons"},
                {"binding_type": "view", "source_property_name": "(#form_button_text = 'FNAF_BAJAR')", "target_property_name": "#visible"}
            ],
            "controls": [
                {
                    "bajar_monitor@server_form.fnaf1_fast_button": {
                        "size": ["100%", "100%"],
                        "layer": 2,
                        "sound_name": "random.click",
                        "sound_volume": 0.8,
                        "sound_pitch": 0.9,
                        "bindings": [
                            {"binding_type": "collection_details", "binding_collection_name": "form_buttons"}
                        ],
                        "controls": [
                            {"base_img": {"type": "image", "texture": "textures/fnaf1/ui/btn_bajar", "size": ["100%", "100%"], "layer": 1}},
                            {"default": {"type": "panel"}},
                            {"hover": {"type": "image", "texture": "textures/fnaf1/ui/btn_bajar_hover", "size": ["100%", "100%"], "layer": 2}},
                            {"pressed": {"type": "image", "texture": "textures/fnaf1/ui/btn_bajar_hover", "size": ["100%", "100%"], "alpha": 0.75, "layer": 2}}
                        ]
                    }
                }
            ]
        }
    }

    # Área clicable de LUZ DE CÁMARA: EXCLUSIVAMENTE en la mitad IZQUIERDA (botón puro sin imágenes transparentes redundantes!)
    luz_left_only = {
        "luz_cam_area_wrap": {
            "type": "panel",
            "anchor_from": "top_left",
            "anchor_to": "top_left",
            "$fnaf1_luz_off|default": [6, -180],
            "$fnaf1_luz_sz|default": ["44%", 336],
            "variables": [
                {
                    "requires": "($pocket_screen or $touch)",
                    "$fnaf1_luz_off": [4, -140],
                    "$fnaf1_luz_sz": ["46%", 237]
                }
            ],
            "offset": "$fnaf1_luz_off",
            "size": "$fnaf1_luz_sz",
            "layer": 1,
            "bindings": [
                {"binding_name": "#form_button_text", "binding_type": "collection", "binding_collection_name": "form_buttons"},
                {"binding_type": "view", "source_property_name": "(#form_button_text = 'FNAF_LUZ_CAM')", "target_property_name": "#visible"}
            ],
            "controls": [
                {
                    "luz_cam_area@server_form.fnaf1_fast_button": {
                        "size": ["100%", "100%"],
                        "layer": 1,
                        "sound_name": "random.click",
                        "sound_volume": 0.9,
                        "sound_pitch": 1.65,
                        "bindings": [
                            {"binding_type": "collection_details", "binding_collection_name": "form_buttons"}
                        ],
                        "controls": [
                            {"default": {"type": "panel"}},
                            {"hover":   {"type": "panel"}},
                            {"pressed": {"type": "panel"}}
                        ]
                    }
                }
            ]
        }
    }

    slot_controls = [
        luz_left_only,
        bajar_centered,
        {
            "map_buttons_anchor": {
                "type": "panel",
                "anchor_from": "top_right",
                "anchor_to": "top_right",
                "$fnaf1_map_btn_off|default": [-8, 0],
                "$fnaf1_map_btn_sz|default": [180, 156],
                "variables": [
                    {
                        "requires": "($pocket_screen or $touch)",
                        "$fnaf1_map_btn_off": [-6, 0],
                        "$fnaf1_map_btn_sz": [MOB_W, MOB_H]
                    }
                ],
                "offset": "$fnaf1_map_btn_off",
                "size": "$fnaf1_map_btn_sz",
                "clips_children": False,
                "layer": 12,
                "controls": map_controls
            }
        }
    ]

    ui_doc = {
        "namespace": "server_form",

        # Quitar el fondo gris oscuro de pausa, animaciones vanilla de slide/fade, carga diferida y telemetría
        # (propiedades oficiales de Mojang `common.base_screen` -> apertura instantánea sin tirón!)
        "third_party_server_screen": {
            "$screen_bg_content": "server_form.fnaf1_conditional_bg",
            "$screen_animations": [],
            "$background_animations": [],
            "load_screen_immediately": True,
            "send_telemetry": False
        },

        # Botón nativo minimalista (evita heredar los ~15 sub-paneles internos de @common.button x 169 instancias!)
        "fnaf1_fast_button": {
            "type": "button",
            "focus_enabled": True,
            "default_control": "default",
            "hover_control": "hover",
            "pressed_control": "pressed",
            "button_mappings": [
                {
                    "from_button_id": "button.menu_select",
                    "to_button_id": "button.form_button_click",
                    "mapping_type": "pressed"
                },
                {
                    "from_button_id": "button.menu_ok",
                    "to_button_id": "button.form_button_click",
                    "mapping_type": "focused"
                }
            ]
        },

        "fnaf1_conditional_bg": {
            "type": "panel",
            "size": ["100%", "100%"],
            "controls": [
                {
                    "vanilla_bg@common.screen_background": {
                        "bindings": [
                            {"binding_name": "#title_text"},
                            {
                                "binding_type": "view",
                                "source_property_name": "((not (#title_text = 'fnaf1_cctv_ui')) and (not (#title_text = '')))",
                                "target_property_name": "#visible"
                            }
                        ]
                    }
                }
            ]
        },

        # Redimensionar main_screen_content a 100%x100% y rutear long_form entre vanilla y FNAF CCTV!
        "main_screen_content": {
            "type": "panel",
            "size": ["100%", "100%"],
            "controls": [
                {
                    "server_form_factory": {
                        "type": "factory",
                        "control_ids": {
                            "long_form": "@server_form.fnaf1_long_form_router",
                            "custom_form": "@server_form.custom_form"
                        }
                    }
                }
            ]
        },

        "fnaf1_long_form_router": {
            "type": "panel",
            "size": ["100%", "100%"],
            "controls": [
                {
                    "fnaf1_cctv_screen@server_form.fnaf1_cctv_screen": {
                        "bindings": [
                            {"binding_name": "#title_text"},
                            {
                                "binding_type": "view",
                                "source_property_name": "(#title_text = 'fnaf1_cctv_ui')",
                                "target_property_name": "#visible"
                            }
                        ]
                    }
                },
                {
                    "vanilla_long_form@server_form.long_form": {
                        "bindings": [
                            {"binding_name": "#title_text"},
                            {
                                "binding_type": "view",
                                "source_property_name": "((not (#title_text = 'fnaf1_cctv_ui')) and (not (#title_text = '')))",
                                "target_property_name": "#visible"
                            }
                        ]
                    }
                }
            ]
        },

        # ANIMACIONES NATIVAS DE ESTÁTICA DE TV (18 FPS flip_book + flash al cambiar de cámara!)
        "fnaf1_static_flipbook": {
            "anim_type": "flip_book",
            "initial_uv": [0, 0],
            "frame_count": 4,
            "frame_step": 128,
            "fps": 18,
            "reversible": False,
            "easing": "linear"
        },

        # Líneas horizontales sutiles CRT/VHS animadas (6 frames a 10 FPS) para las cámaras normales
        "fnaf1_lines_flipbook": {
            "anim_type": "flip_book",
            "initial_uv": [0, 0],
            "frame_count": 6,
            "frame_step": 256,
            "fps": 10,
            "reversible": False,
            "easing": "linear"
        },

        "fnaf1_switch_flash_wait": {
            "anim_type": "wait",
            "duration": 0.20,
            "next": "@server_form.fnaf1_switch_flash_fade"
        },

        "fnaf1_switch_flash_fade": {
            "anim_type": "alpha",
            "easing": "out_quad",
            "duration": 0.14,
            "from": 1.0,
            "to": 0.0,
            "destroy_at_end": "switch_static_flash"
        },

        # Parpadeo suave del punto rojo ● REC como en las cámaras de FNAF 1
        "fnaf1_rec_blink_out": {
            "anim_type": "alpha",
            "easing": "in_out_sine",
            "duration": 0.75,
            "from": 1.0,
            "to": 0.18,
            "next": "@server_form.fnaf1_rec_blink_in"
        },

        "fnaf1_rec_blink_in": {
            "anim_type": "alpha",
            "easing": "in_out_sine",
            "duration": 0.75,
            "from": 0.18,
            "to": 1.0,
            "next": "@server_form.fnaf1_rec_blink_out"
        },

        # PANTALLA COMPLETA TRANSPARENTE DEL MONITOR CCTV DE FNAF 1
        "fnaf1_cctv_screen": {
            "type": "panel",
            "size": ["100%", "100%"],
            "layer": 2,
            "controls": [
                # 1A. Pantalla negra + estática + "- CAMERA DISABLED - AUDIO ONLY" exclusiva de CAM 6!
                {
                    "cam6_disabled_overlay": {
                        "type": "panel",
                        "size": ["100%", "100%"],
                        "layer": 1,
                        "bindings": [
                            {"binding_name": "#form_text"},
                            {
                                "binding_type": "view",
                                "source_property_name": "(not ((#form_text - 'AUDIO ONLY') = #form_text))",
                                "target_property_name": "#visible"
                            }
                        ],
                        "controls": [
                            {
                                "cam6_bg": {
                                    "type": "image",
                                    "texture": "textures/fnaf1/ui/cam6_black",
                                    "size": ["100%", "100%"],
                                    "keep_ratio": False,
                                    "layer": 1
                                }
                            },
                            {
                                "cam6_static": {
                                    "type": "image",
                                    "texture": "textures/fnaf1/ui/cctv_static_strip",
                                    "uv": "@server_form.fnaf1_static_flipbook",
                                    "uv_size": [128, 128],
                                    "size": ["100%", "100%"],
                                    "alpha": 0.30,
                                    "layer": 2,
                                    "fill": True
                                }
                            },
                            {
                                "cam6_text_img": {
                                    "type": "image",
                                    "texture": "textures/fnaf1/ui/cam6_banner",
                                    "anchor_from": "center",
                                    "anchor_to": "center",
                                    "$fnaf1_cam6_off|default": [0, -14],
                                    "$fnaf1_cam6_sz|default": [180, 48],
                                    "variables": [
                                        {
                                            "requires": "($pocket_screen or $touch)",
                                            "$fnaf1_cam6_off": [0, -10],
                                            "$fnaf1_cam6_sz": [126, 34]
                                        }
                                    ],
                                    "offset": "$fnaf1_cam6_off",
                                    "size": "$fnaf1_cam6_sz",
                                    "layer": 3
                                }
                            }
                        ]
                    }
                },
                # 1A2. Distorsión predeterminada de cámaras normales: líneas horizontales CRT/VHS de muy baja opacidad
                {
                    "normal_cam_grain": {
                        "type": "image",
                        "texture": "textures/fnaf1/ui/cctv_lines_strip",
                        "uv": "@server_form.fnaf1_lines_flipbook",
                        "uv_size": [256, 256],
                        "size": ["100%", "100%"],
                        "keep_ratio": False,
                        "alpha": 0.42,
                        "layer": 2,
                        "bindings": [
                            {"binding_name": "#form_text"},
                            {
                                "binding_type": "view",
                                "source_property_name": "(((#form_text - 'AUDIO ONLY') = #form_text) and ((#form_text - 'INTERFERENCIA') = #form_text))",
                                "target_property_name": "#visible"
                            }
                        ]
                    }
                },
                {
                    "normal_cam_vignette": {
                        "type": "image",
                        "texture": "textures/fnaf1/ui/cctv_vignette",
                        "size": ["100%", "100%"],
                        "keep_ratio": False,
                        "layer": 2,
                        "bindings": [
                            {"binding_name": "#form_text"},
                            {
                                "binding_type": "view",
                                "source_property_name": "((#form_text - 'AUDIO ONLY') = #form_text)",
                                "target_property_name": "#visible"
                            }
                        ]
                    }
                },
                {
                    "normal_cam_brackets": {
                        "type": "image",
                        "texture": "textures/fnaf1/ui/cctv_brackets",
                        "size": ["100%", "100%"],
                        "keep_ratio": False,
                        "layer": 4,
                        "bindings": [
                            {"binding_name": "#form_text"},
                            {
                                "binding_type": "view",
                                "source_property_name": "((#form_text - 'AUDIO ONLY') = #form_text)",
                                "target_property_name": "#visible"
                            }
                        ]
                    }
                },
                # 1B. Interferencia semitransparente muy sutil cuando un animatrónico se mueve en cámaras visibles
                {
                    "anim_interference_overlay": {
                        "type": "image",
                        "texture": "textures/fnaf1/ui/cctv_static_strip",
                        "uv": "@server_form.fnaf1_static_flipbook",
                        "uv_size": [128, 128],
                        "size": ["100%", "100%"],
                        "alpha": 0.065,
                        "layer": 3,
                        "fill": True,
                        "bindings": [
                            {"binding_name": "#form_text"},
                            {
                                "binding_type": "view",
                                "source_property_name": "((not ((#form_text - 'INTERFERENCIA') = #form_text)) and ((#form_text - 'AUDIO ONLY') = #form_text))",
                                "target_property_name": "#visible"
                            }
                        ]
                    }
                },
                # 1C. Destello único de estática 100% opaca (0.20s hold -> 0.14s fade -> destroy_at_end!)
                #     SOLO visible cuando #form_text lleva la marca positiva '§w§r' (cambio de cámara / abrir monitor):
                #     en Frame 0 cuando #form_text='' da FALSE -> CERO flash/tirón de 1 frame al prender o apagar la luz!
                {
                    "switch_static_flash": {
                        "type": "image",
                        "texture": "textures/fnaf1/ui/cctv_static_strip",
                        "uv": "@server_form.fnaf1_static_flipbook",
                        "uv_size": [128, 128],
                        "size": ["100%", "100%"],
                        "alpha": 1.0,
                        "anims": [
                            "@server_form.fnaf1_switch_flash_wait"
                        ],
                        "layer": 4,
                        "fill": True,
                        "bindings": [
                            {"binding_name": "#form_text"},
                            {
                                "binding_type": "view",
                                "source_property_name": "(not ((#form_text - '§w§r') = #form_text))",
                                "target_property_name": "#visible"
                            }
                        ]
                    }
                },
                # 1E. Marco CCTV blanco responsivo + ● REC (las líneas horizontales ya las dibuja `normal_cam_grain`!)
                {
                    "cctv_border_overlay": {
                        "type": "panel",
                        "size": ["100%", "100%"],
                        "anchor_from": "center",
                        "anchor_to": "center",
                        "layer": 5,
                        "controls": [
                            {
                                "cctv_frame_outer": {
                                    "type": "panel",
                                    "anchor_from": "center",
                                    "anchor_to": "center",
                                    "size": ["100% - 10px", "100% - 10px"],
                                    "layer": 2,
                                    "controls": [
                                        {
                                            "border_top": {
                                                "type": "image",
                                                "texture": "textures/fnaf1/ui/cctv_border_px",
                                                "anchor_from": "top_middle",
                                                "anchor_to": "top_middle",
                                                "size": ["100%", 2],
                                                "keep_ratio": False,
                                                "layer": 2
                                            }
                                        },
                                        {
                                            "border_bottom": {
                                                "type": "image",
                                                "texture": "textures/fnaf1/ui/cctv_border_px",
                                                "anchor_from": "bottom_middle",
                                                "anchor_to": "bottom_middle",
                                                "size": ["100%", 2],
                                                "keep_ratio": False,
                                                "layer": 2
                                            }
                                        },
                                        {
                                            "border_left": {
                                                "type": "image",
                                                "texture": "textures/fnaf1/ui/cctv_border_px",
                                                "anchor_from": "left_middle",
                                                "anchor_to": "left_middle",
                                                "size": [2, "100% - 4px"],
                                                "keep_ratio": False,
                                                "layer": 2
                                            }
                                        },
                                        {
                                            "border_right": {
                                                "type": "image",
                                                "texture": "textures/fnaf1/ui/cctv_border_px",
                                                "anchor_from": "right_middle",
                                                "anchor_to": "right_middle",
                                                "size": [2, "100% - 4px"],
                                                "keep_ratio": False,
                                                "layer": 2
                                            }
                                        },
                                        {
                                            "glow_top": {
                                                "type": "image",
                                                "texture": "textures/fnaf1/ui/cctv_border_glow",
                                                "anchor_from": "top_middle",
                                                "anchor_to": "top_middle",
                                                "offset": [0, 2],
                                                "size": ["100% - 4px", 1],
                                                "keep_ratio": False,
                                                "layer": 1
                                            }
                                        },
                                        {
                                            "glow_bottom": {
                                                "type": "image",
                                                "texture": "textures/fnaf1/ui/cctv_border_glow",
                                                "anchor_from": "bottom_middle",
                                                "anchor_to": "bottom_middle",
                                                "offset": [0, -2],
                                                "size": ["100% - 4px", 1],
                                                "keep_ratio": False,
                                                "layer": 1
                                            }
                                        },
                                        {
                                            "glow_left": {
                                                "type": "image",
                                                "texture": "textures/fnaf1/ui/cctv_border_glow",
                                                "anchor_from": "left_middle",
                                                "anchor_to": "left_middle",
                                                "offset": [2, 0],
                                                "size": [1, "100% - 6px"],
                                                "keep_ratio": False,
                                                "layer": 1
                                            }
                                        },
                                        {
                                            "glow_right": {
                                                "type": "image",
                                                "texture": "textures/fnaf1/ui/cctv_border_glow",
                                                "anchor_from": "right_middle",
                                                "anchor_to": "right_middle",
                                                "offset": [-2, 0],
                                                "size": [1, "100% - 6px"],
                                                "keep_ratio": False,
                                                "layer": 1
                                            }
                                        },
                                        {
                                            "cctv_rec_txt_badge": {
                                                "type": "image",
                                                "texture": "textures/fnaf1/ui/cctv_rec_txt",
                                                "anchor_from": "top_left",
                                                "anchor_to": "top_left",
                                                "$fnaf1_rec_off|default": [10, 8],
                                                "$fnaf1_rec_sz|default": [56, 18],
                                                "variables": [
                                                    {
                                                        "requires": "($pocket_screen or $touch)",
                                                        "$fnaf1_rec_off": [6, 5],
                                                        "$fnaf1_rec_sz": [40, 13]
                                                    }
                                                ],
                                                "offset": "$fnaf1_rec_off",
                                                "size": "$fnaf1_rec_sz",
                                                "keep_ratio": True,
                                                "layer": 3
                                            }
                                        },
                                        {
                                            "cctv_rec_dot_badge": {
                                                "type": "image",
                                                "texture": "textures/fnaf1/ui/cctv_rec_dot",
                                                "anchor_from": "top_left",
                                                "anchor_to": "top_left",
                                                "$fnaf1_rec_off|default": [10, 8],
                                                "$fnaf1_rec_sz|default": [56, 18],
                                                "variables": [
                                                    {
                                                        "requires": "($pocket_screen or $touch)",
                                                        "$fnaf1_rec_off": [6, 5],
                                                        "$fnaf1_rec_sz": [40, 13]
                                                    }
                                                ],
                                                "offset": "$fnaf1_rec_off",
                                                "size": "$fnaf1_rec_sz",
                                                "keep_ratio": True,
                                                "anims": [
                                                    "@server_form.fnaf1_rec_blink_out"
                                                ],
                                                "layer": 4
                                            }
                                        }
                                    ]
                                }
                            }
                        ]
                    }
                },
                # 2. Etiqueta centrada limpiamente justo arriba del mapa (responsiva PC / Celular)
                {
                    "cam_hud_label": {
                        "type": "label",
                        "anchor_from": "bottom_right",
                        "anchor_to": "bottom_right",
                        "$fnaf1_lbl_off|default": [-10, -166],
                        "$fnaf1_lbl_sz|default": [176, "default"],
                        "$fnaf1_lbl_scale|default": 0.95,
                        "variables": [
                            {
                                "requires": "($pocket_screen or $touch)",
                                "$fnaf1_lbl_off": [-6, -104],
                                "$fnaf1_lbl_sz": [114, "default"],
                                "$fnaf1_lbl_scale": 0.70
                            }
                        ],
                        "offset": "$fnaf1_lbl_off",
                        "size": "$fnaf1_lbl_sz",
                        "text_alignment": "center",
                        "shadow": True,
                        "font_scale_factor": "$fnaf1_lbl_scale",
                        "color": [0.95, 0.98, 0.95],
                        "layer": 7,
                        "text": "#form_text",
                        "bindings": [
                            {"binding_name": "#form_text"}
                        ]
                    }
                },
                # 3. Fondo del mapa arquitectónico (PC: 180x156 | Celular: 112x97 en buena proporción!)
                {
                    "fnaf1_map_bg": {
                        "type": "panel",
                        "anchor_from": "bottom_right",
                        "anchor_to": "bottom_right",
                        "$fnaf1_map_bg_off|default": [-8, -8],
                        "$fnaf1_map_bg_sz|default": [180, 156],
                        "variables": [
                            {
                                "requires": "($pocket_screen or $touch)",
                                "$fnaf1_map_bg_off": [-6, -6],
                                "$fnaf1_map_bg_sz": [MOB_W, MOB_H]
                            }
                        ],
                        "offset": "$fnaf1_map_bg_off",
                        "size": "$fnaf1_map_bg_sz",
                        "clips_children": False,
                        "layer": 8,
                        "controls": [
                            {
                                "map_blueprint": {
                                    "type": "image",
                                    "texture": "textures/fnaf1/ui/fnaf1_cam_map",
                                    "size": ["100%", "100%"],
                                    "layer": 1
                                }
                            }
                        ]
                    }
                },
                # 4. Franja inferior de ancho 100% (PC: 156px | Celular: 97px) con el stack_panel de botones
                {
                    "fnaf1_all_buttons_factory": {
                        "type": "stack_panel",
                        "orientation": "vertical",
                        "anchor_from": "bottom_left",
                        "anchor_to": "bottom_left",
                        "$fnaf1_strip_off|default": [0, -8],
                        "$fnaf1_strip_sz|default": ["100%", 156],
                        "variables": [
                            {
                                "requires": "($pocket_screen or $touch)",
                                "$fnaf1_strip_off": [0, -6],
                                "$fnaf1_strip_sz": ["100%", MOB_H]
                            }
                        ],
                        "offset": "$fnaf1_strip_off",
                        "size": "$fnaf1_strip_sz",
                        "clips_children": False,
                        "allow_clipping": False,
                        "layer": 10,
                        "collection_name": "form_buttons",
                        "factory": {
                            "name": "buttons",
                            "control_ids": {
                                "button": "server_form.fnaf1_button_slot",
                                "label": "@server_form.dynamic_label",
                                "header": "@server_form.dynamic_header",
                                "divider": "@settings_common.option_group_section_divider"
                            }
                        },
                        "bindings": [
                            {
                                "binding_name": "#form_button_contents",
                                "binding_name_override": "#collection_length"
                            }
                        ]
                    }
                }
            ]
        },

        # Cada slot tiene ancho 100% y altura 0 -> todos nacen en el borde superior de la franja inferior de 156px!
        "fnaf1_button_slot": {
            "type": "panel",
            "size": ["100%", 0],
            "clips_children": False,
            "allow_clipping": False,
            "controls": slot_controls
        }
    }

    with open(os.path.join(UI_DIR, "server_form.json"), "w", encoding="utf-8") as f:
        json.dump(ui_doc, f, indent=2, ensure_ascii=False)
    print("OK: Texturas CCTV FNAF 1 + RP/ui/server_form.json generados.")


if __name__ == "__main__":
    build_ui_textures()
    build_server_form_json()
