"""
Generador de texturas y assets visuales para el Add-On 'Cofre Ruleta' (Minecraft Bedrock).
Genera:
  1. 5 texturas pulidas de cofre (64x64): madera, hierro, oro, diamante, amatista/ender
     respetando exactamente el mapeo UV del cofre vanilla (64x64).
  2. Tira de Hotbar horizontal de 5 slots con marco/grosor blanco limpio + marcador central
     (resolución 4x nítida pixel-art).
  3. Textura de cada ítem (16 ítems vanilla) en PNG individual para el render_controller
     de cada slot + un atlas de vista previa.
  4. Carteles de nombre de ítem con fondo 100% transparente y fuente normal de Minecraft
     (borde/sombra sutil para legibilidad sobre cualquier bioma).
  5. Texturas de partículas (brillos/estrellas flipbook y chispas).
  6. pack_icon.png para BP y RP.
"""

import os
import json
from PIL import Image, ImageDraw, ImageFont, ImageEnhance, ImageOps

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VANILLA = os.path.join(BASE, "referencia", "vanilla-items")
MOD_ROOT = os.path.join(BASE, "mod-cofre-ruleta")
RP = os.path.join(MOD_ROOT, "RP")
BP = os.path.join(MOD_ROOT, "BP")

# Definición central de los 16 ítems de la ruleta (compartida con el generador de JSON y scripts)
ITEMS = [
    {"key": "diamond",           "id": "minecraft:diamond",           "amount": 4,  "name": "Diamante x4",           "file": "diamond.png",           "color": (85, 255, 255),  "tier": "epico"},
    {"key": "emerald",           "id": "minecraft:emerald",           "amount": 6,  "name": "Esmeralda x6",          "file": "emerald.png",           "color": (85, 255, 85),   "tier": "raro"},
    {"key": "gold_ingot",        "id": "minecraft:gold_ingot",        "amount": 8,  "name": "Lingote de Oro x8",     "file": "gold_ingot.png",        "color": (255, 215, 64),  "tier": "comun"},
    {"key": "netherite_ingot",   "id": "minecraft:netherite_ingot",   "amount": 1,  "name": "Lingote de Netherita",  "file": "netherite_ingot.png",   "color": (190, 145, 255), "tier": "legendario"},
    {"key": "netherite_sword",   "id": "minecraft:netherite_sword",   "amount": 1,  "name": "Espada de Netherita",   "file": "netherite_sword.png",   "color": (210, 160, 255), "tier": "legendario"},
    {"key": "diamond_pickaxe",   "id": "minecraft:diamond_pickaxe",   "amount": 1,  "name": "Pico de Diamante",      "file": "diamond_pickaxe.png",   "color": (85, 240, 255),  "tier": "epico"},
    {"key": "apple_golden",      "id": "minecraft:enchanted_golden_apple", "amount": 1, "name": "Manzana Encantada", "file": "apple_golden.png",      "color": (255, 170, 255), "tier": "legendario"},
    {"key": "totem",             "id": "minecraft:totem_of_undying",  "amount": 1,  "name": "Totem de Inmortalidad", "file": "totem.png",             "color": (255, 235, 95),  "tier": "legendario"},
    {"key": "elytra",            "id": "minecraft:elytra",            "amount": 1,  "name": "Elitros",               "file": "elytra.png",            "color": (180, 225, 255), "tier": "legendario"},
    {"key": "trident",           "id": "minecraft:trident",           "amount": 1,  "name": "Tridente",              "file": "trident.png",           "color": (95, 245, 235),  "tier": "epico"},
    {"key": "ender_pearl",       "id": "minecraft:ender_pearl",       "amount": 6,  "name": "Perla de Ender x6",     "file": "ender_pearl.png",       "color": (110, 245, 200), "tier": "raro"},
    {"key": "nether_star",       "id": "minecraft:nether_star",       "amount": 1,  "name": "Estrella del Nether",   "file": "nether_star.png",       "color": (255, 255, 180), "tier": "legendario"},
    {"key": "mace",              "id": "minecraft:mace",              "amount": 1,  "name": "Maza",                  "file": "mace.png",              "color": (195, 215, 255), "tier": "legendario"},
    {"key": "wind_charge",       "id": "minecraft:wind_charge",       "amount": 16, "name": "Carga de Viento x16",   "file": "wind_charge.png",       "color": (215, 245, 255), "tier": "comun"},
    {"key": "experience_bottle", "id": "minecraft:experience_bottle", "amount": 16, "name": "Frasco de Exp. x16",    "file": "experience_bottle.png", "color": (165, 255, 110), "tier": "comun"},
    {"key": "amethyst_shard",    "id": "minecraft:amethyst_shard",    "amount": 12, "name": "Fragmento Amatista x12","file": "amethyst_shard.png",    "color": (210, 145, 255), "tier": "raro"},
]

def ensure_dirs():
    for d in [
        os.path.join(RP, "textures", "cofre_ruleta", "cofres"),
        os.path.join(RP, "textures", "cofre_ruleta", "ruleta"),
        os.path.join(RP, "textures", "cofre_ruleta", "items"),
        os.path.join(RP, "textures", "cofre_ruleta", "nombres"),
        os.path.join(RP, "textures", "cofre_ruleta", "particles"),
        os.path.join(RP, "textures", "cofre_ruleta", "huevos"),
        os.path.join(BP, "scripts"),
    ]:
        os.makedirs(d, exist_ok=True)


def clamp(v, lo=0, hi=255):
    return max(lo, min(hi, int(round(v))))


def recolor_chest(base_img: Image.Image, palette_fn, lock_color_fn=None) -> Image.Image:
    """Recolorea la textura 64x64 del cofre preservando el sombreado, bordes metálicos y cerradura."""
    out = Image.new("RGBA", base_img.size, (0, 0, 0, 0))
    px_in = base_img.load()
    px_out = out.load()
    w, h = base_img.size
    for y in range(h):
        for x in range(w):
            r, g, b, a = px_in[x, y]
            if a == 0:
                continue
            # La cerradura (knob) está en la esquina superior izquierda (0..6, 0..6)
            is_lock = (x <= 6 and y <= 6)
            # Luminancia normalizada 0..1
            lum = (0.299 * r + 0.587 * g + 0.114 * b) / 255.0
            # Saturación para distinguir el borde/herraje oscuro de la madera cálida
            mx, mn = max(r, g, b), min(r, g, b)
            sat = (mx - mn) / mx if mx > 0 else 0.0
            is_trim = (sat < 0.28 and lum < 0.52) or (lum < 0.24)
            if is_lock and lock_color_fn:
                nr, ng, nb = lock_color_fn(lum, r, g, b)
            else:
                nr, ng, nb = palette_fn(lum, sat, is_trim, r, g, b)
            px_out[x, y] = (clamp(nr), clamp(ng), clamp(nb), a)
    return out


def build_chest_textures():
    normal = Image.open(os.path.join(VANILLA, "chest_normal.png")).convert("RGBA")
    ender = Image.open(os.path.join(VANILLA, "chest_ender.png")).convert("RGBA")
    out_dir = os.path.join(RP, "textures", "cofre_ruleta", "cofres")

    # 0: Cofre Clásico (madera pulida con un toque más vivo y cerradura dorada)
    def pal_madera(lum, sat, is_trim, r, g, b):
        if is_trim:
            return r * 0.92, g * 0.90, b * 0.88
        return r * 1.08, g * 1.04, b * 0.95
    def lock_oro(lum, r, g, b):
        return clamp(lum * 290 + 35), clamp(lum * 225 + 15), clamp(lum * 85)
    c0 = recolor_chest(normal, pal_madera, lock_oro)
    c0.save(os.path.join(out_dir, "cofre_madera.png"))

    # 1: Cofre de Hierro / Plateado (acero brillante + herrajes azul pizarra + cerradura cian claro)
    def pal_hierro(lum, sat, is_trim, r, g, b):
        if is_trim:
            return lum * 150 + 25, lum * 165 + 30, lum * 195 + 40
        v = lum * 255
        return v * 1.05 + 32, v * 1.09 + 36, v * 1.16 + 44
    def lock_cian(lum, r, g, b):
        return clamp(lum * 130 + 30), clamp(lum * 255 + 40), clamp(lum * 270 + 60)
    c1 = recolor_chest(normal, pal_hierro, lock_cian)
    c1.save(os.path.join(out_dir, "cofre_hierro.png"))

    # 2: Cofre de Oro Real (oro amarillo vibrante y brillante + herrajes bronce cálido + cerradura rubí)
    def pal_oro(lum, sat, is_trim, r, g, b):
        if is_trim:
            return lum * 215 + 35, lum * 145 + 15, lum * 25
        return clamp(lum * 335 + 55), clamp(lum * 285 + 35), clamp(lum * 85 + 5)
    def lock_rubi(lum, r, g, b):
        return clamp(lum * 290 + 55), clamp(lum * 65 + 10), clamp(lum * 85 + 15)
    c2 = recolor_chest(normal, pal_oro, lock_rubi)
    c2.save(os.path.join(out_dir, "cofre_oro.png"))

    # 3: Cofre de Diamante (turquesa cristalino + herrajes azul profundo + cerradura blanca brillante)
    def pal_diamante(lum, sat, is_trim, r, g, b):
        if is_trim:
            return lum * 50 + 12, lum * 125 + 25, lum * 185 + 38
        return lum * 115 + 20, lum * 275 + 42, lum * 295 + 52
    def lock_blanco(lum, r, g, b):
        return clamp(lum * 245 + 65), clamp(lum * 255 + 75), clamp(lum * 265 + 85)
    c3 = recolor_chest(normal, pal_diamante, lock_blanco)
    c3.save(os.path.join(out_dir, "cofre_diamante.png"))

    # 4: Cofre Místico / Amatista (basado en Ender Chest con tonos amatista y oro brillante)
    def pal_amatista(lum, sat, is_trim, r, g, b):
        if is_trim:
            return lum * 110 + 18, lum * 55 + 10, lum * 165 + 28
        return lum * 245 + 35, lum * 115 + 18, lum * 305 + 48
    c4 = recolor_chest(ender, pal_amatista, lock_oro)
    c4.save(os.path.join(out_dir, "cofre_amatista.png"))

    print("OK: 5 texturas de cofre generadas.")


def build_hotbar_texture():
    """
    Construye la textura de la ruleta horizontal de 5 slots:
    - Estética Hotbar de Minecraft limpia con GROSOR/MARCO BLANCO brillante y nítido.
    - Centro resaltado (marco blanco más grueso + flechitas blancas arriba y abajo).
    - Tamaño final: 256 x 96 px (escala 2x respecto al pixel-art base de 128x48 para nitidez).
      Vamos a diseñar en base exacta 124 x 44 y escalar 2x -> 248 x 88, centrado en 256 x 96.
      Espera: mejor aún, que el canvas sea exactamente proporcional al plano del modelo!
      Plano del modelo: 5 slots de 20px base + márgenes:
        Cada slot = 20x20 px internos, paso entre centros = 22 px.
        5 slots ocupan 5*22 = 110 px de ancho + bordes = 116 px de ancho.
        Alto: 22 px la barra + flecha arriba (6 px) + flecha abajo (6 px) + margen = 38 px.
      Escalado x2 (NEAREST) = 232 x 76 px. ¡Súper nítido!
    """
    W, H = 116, 38
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # Coordenadas verticales de la barra principal de 5 slots
    bar_y0 = 8
    bar_y1 = 30  # alto = 22 px
    bar_x0 = 2
    bar_x1 = W - 3  # 113 -> ancho = 112 px

    # 1. Sombra exterior muy suave y semi-transparente (despega el blanco sin verse gris pesado)
    draw.rectangle([bar_x0 - 1, bar_y0 - 1, bar_x1 + 1, bar_y1 + 1], fill=(12, 16, 24, 90))

    # 2. Grosor BLANCO principal alrededor de toda la hotbar (2 px de grosor blanco nítido)
    draw.rectangle([bar_x0, bar_y0, bar_x1, bar_y1], fill=(255, 255, 255, 255))
    # Bisel inferior-derecho muy sutil
    draw.line([(bar_x0 + 1, bar_y1), (bar_x1, bar_y1)], fill=(224, 232, 242, 255))
    draw.line([(bar_x1, bar_y0 + 1), (bar_x1, bar_y1)], fill=(224, 232, 242, 255))

    # 3. Fondo interior SEMI-TRANSPARENTE limpio (cristal ligero en vez de gris-negro pesado)
    draw.rectangle([bar_x0 + 2, bar_y0 + 2, bar_x1 - 2, bar_y1 - 2], fill=(20, 26, 38, 86))

    # 4. Los 5 slots individuales (i = 0..4, centro en i = 2)
    slot_x_starts = []
    for i in range(5):
        sx0 = (bar_x0 + 2) + i * 22  # 4, 26, 48, 70, 92
        sx1 = sx0 + 19               # 23, 45, 67, 89, 111
        sy0 = bar_y0 + 2             # 10
        sy1 = bar_y1 - 2             # 28
        slot_x_starts.append(sx0)

        # Fondo semi-transparente ligero: deja ver el mundo detrás sin perder contraste con los ítems
        bg = (45, 58, 80, 112) if i == 2 else (18, 24, 36, 78)
        draw.rectangle([sx0, sy0, sx1, sy1], fill=bg)

        # Bisel interior muy delicado y semi-transparente
        draw.line([(sx0, sy0), (sx1, sy0)], fill=(10, 14, 22, 115))
        draw.line([(sx0, sy0), (sx0, sy1)], fill=(10, 14, 22, 115))
        draw.line([(sx0 + 1, sy1), (sx1, sy1)], fill=(220, 232, 250, 95))
        draw.line([(sx1, sy0 + 1), (sx1, sy1)], fill=(220, 232, 250, 95))

        # Separador blanco vertical entre slots (2 px de grosor blanco)
        if i < 4:
            sep_x = sx1 + 1
            draw.rectangle([sep_x, bar_y0 + 1, sep_x + 1, bar_y1 - 1], fill=(246, 250, 255, 245))

    # 5. MARCO CENTRAL DESTACADO (slot índice 2: sx0=48..67)
    cx0 = slot_x_starts[2] - 2  # 46
    cx1 = slot_x_starts[2] + 21 # 69
    cy0 = bar_y0 - 2            # 6
    cy1 = bar_y1 + 2            # 32

    # Borde exterior oscuro sutil para contraste del selector central
    draw.rectangle([cx0 - 1, cy0 - 1, cx1 + 1, cy1 + 1], outline=(16, 20, 30, 150))
    # Doble grosor BLANCO puro para el marco del slot ganador
    draw.rectangle([cx0, cy0, cx1, cy1], outline=(255, 255, 255, 255))
    draw.rectangle([cx0 + 1, cy0 + 1, cx1 - 1, cy1 - 1], outline=(255, 255, 255, 255))
    # Brillo suave interior en el slot central
    draw.rectangle([cx0 + 2, cy0 + 2, cx1 - 2, cy1 - 2], outline=(225, 240, 255, 130))

    # 6. Flechitas indicadoras BLANCAS arriba y abajo del centro exacto (x = 57..58)
    top_tri = [
        (54, 1, 61, 1),
        (55, 2, 60, 2),
        (56, 3, 59, 3),
        (57, 4, 58, 4),
    ]
    for x0, y0, x1, y1 in top_tri:
        draw.line([(x0 - 1, y0), (x1 + 1, y1)], fill=(15, 18, 25, 150))
    draw.line([(54, 0), (61, 0)], fill=(15, 18, 25, 150))
    for x0, y0, x1, y1 in top_tri:
        draw.line([(x0, y0), (x1, y1)], fill=(255, 255, 255, 255))

    bot_tri = [
        (57, 33, 58, 33),
        (56, 34, 59, 34),
        (55, 35, 60, 35),
        (54, 36, 61, 36),
    ]
    for x0, y0, x1, y1 in bot_tri:
        draw.line([(x0 - 1, y0), (x1 + 1, y1)], fill=(15, 18, 25, 150))
    draw.line([(54, 37), (61, 37)], fill=(15, 18, 25, 150))
    for x0, y0, x1, y1 in bot_tri:
        draw.line([(x0, y0), (x1, y1)], fill=(255, 255, 255, 255))

    img2x = img.resize((W * 2, H * 2), Image.Resampling.NEAREST)
    out_path = os.path.join(RP, "textures", "cofre_ruleta", "ruleta", "hotbar_marco.png")
    img2x.save(out_path)

    # Versión "ganador" con resplandor blanco-dorado semi-transparente en el slot central
    win = img.copy()
    wdraw = ImageDraw.Draw(win)
    wdraw.rectangle([slot_x_starts[2], bar_y0 + 2, slot_x_starts[2] + 19, bar_y1 - 2], fill=(255, 246, 195, 115))
    wdraw.rectangle([cx0, cy0, cx1, cy1], outline=(255, 255, 255, 255))
    wdraw.rectangle([cx0 + 1, cy0 + 1, cx1 - 1, cy1 - 1], outline=(255, 240, 155, 255))
    win2x = win.resize((W * 2, H * 2), Image.Resampling.NEAREST)
    win2x.save(os.path.join(RP, "textures", "cofre_ruleta", "ruleta", "hotbar_ganador.png"))

    print(f"OK: hotbar_marco.png ({W*2}x{H*2}) y hotbar_ganador.png generados.")


def build_item_textures():
    """Copia y prepara cada ítem 16x16 a 32x32 nítido (NEAREST) con ligero padding para evitar bleeding UV."""
    out_dir = os.path.join(RP, "textures", "cofre_ruleta", "items")
    for idx, item in enumerate(ITEMS):
        src = Image.open(os.path.join(VANILLA, item["file"])).convert("RGBA")
        # Centrar en 18x18 (1px transparente alrededor) y escalar a 36x36 para evitar sangrado de bordes
        canvas = Image.new("RGBA", (18, 18), (0, 0, 0, 0))
        canvas.paste(src, (1, 1), src)
        # Si es manzana encantada, darle un sutil tinte/destello púrpura encantado
        if item["key"] == "apple_golden":
            px = canvas.load()
            for y in range(18):
                for x in range(18):
                    r, g, b, a = px[x, y]
                    if a > 0:
                        px[x, y] = (clamp(r * 0.95 + 38), clamp(g * 0.78 + 18), clamp(b * 0.95 + 72), a)
        out = canvas.resize((36, 36), Image.Resampling.NEAREST)
        # Asegurar fondo 100% transparente binario (sin alfa residual) para entity_alphatest limpio
        px = out.load()
        for py in range(36):
            for px_i in range(36):
                r, g, b, a = px[px_i, py]
                px[px_i, py] = (r, g, b, 255) if a >= 128 else (0, 0, 0, 0)
        out.save(os.path.join(out_dir, f"item_{idx:02d}.png"))

    print(f"OK: {len(ITEMS)} texturas de ítems generadas.")


def build_name_textures():
    """
    Genera un PNG de nombre para cada ítem con:
    - Fondo 100% transparente (alpha = 0).
    - Fuente normal de Minecraft (minecraft.ttf), texto centrado, blanco puro + sombra clásica Minecraft
      (desplazada 2px abajo-derecha en negro semitransparente y contorno sutil para máxima lectura).
    - Tamaño: 320 x 64 px (ratio 5:1, se renderiza nítido arriba del ítem ganador).
    """
    font_path = os.path.join(VANILLA, "minecraft.ttf")
    out_dir = os.path.join(RP, "textures", "cofre_ruleta", "nombres")
    W, H = 320, 64

    for idx, item in enumerate(ITEMS):
        img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)
        text = item["name"]

        # Elegir tamaño que quepa holgado en el ancho de 300px
        font_size = 24
        while font_size >= 14:
            font = ImageFont.truetype(font_path, font_size)
            bbox = draw.textbbox((0, 0), text, font=font)
            tw = bbox[2] - bbox[0]
            th = bbox[3] - bbox[1]
            if tw <= W - 24:
                break
            font_size -= 2

        tx = (W - tw) // 2 - bbox[0]
        ty = (H - th) // 2 - bbox[1]

        # Contorno fino oscuro 100% opaco (alpha=255) para entity_alphatest nítido y fondo 100% transparente (alpha=0)
        for ox, oy in [(-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (1, -1), (-1, 1), (1, 1)]:
            draw.text((tx + ox, ty + oy), text, font=font, fill=(14, 14, 20, 255))
        # Sombra clásica Minecraft (abajo-derecha)
        draw.text((tx + 2, ty + 2), text, font=font, fill=(10, 10, 16, 255))
        # Texto principal en blanco puro
        draw.text((tx, ty), text, font=font, fill=(255, 255, 255, 255))

        # Binarizar alfa (0 o 255) para que entity_alphatest jamás dibuje halo/recuadro alrededor del texto
        px = img.load()
        for py in range(H):
            for px_i in range(W):
                r, g, b, a = px[px_i, py]
                px[px_i, py] = (r, g, b, 255) if a >= 128 else (0, 0, 0, 0)

        img.save(os.path.join(out_dir, f"nombre_{idx:02d}.png"))

    print(f"OK: {len(ITEMS)} texturas de nombres con fondo transparente generadas.")


def build_particle_textures():
    """
    Genera:
    - sparkle_flipbook.png (16 x 80 = 5 frames de 16x16 de estrellita brillante estilo servidor)
    - orb_glow.png (16 x 16 = partícula suave circular/rombo para ascenso y explosión)
    """
    out_dir = os.path.join(RP, "textures", "cofre_ruleta", "particles")

    # 1. Flipbook de 5 frames de estrella de 4 puntas (16x80)
    fb = Image.new("RGBA", (16, 80), (0, 0, 0, 0))
    frames_radii = [2, 5, 7, 5, 2]
    for f_idx, rad in enumerate(frames_radii):
        y_off = f_idx * 16
        cx, cy = 8, y_off + 8
        px = fb.load()
        for dy in range(-7, 8):
            for dx in range(-7, 8):
                ax, ay = abs(dx), abs(dy)
                # Cruz de 4 puntas nítida + centro brillante
                if ax == 0 and ay <= rad:
                    alpha = clamp(255 * (1 - ay / (rad + 1.2)))
                    px[cx + dx, cy + dy] = (255, 255, 255, alpha)
                elif ay == 0 and ax <= rad:
                    alpha = clamp(255 * (1 - ax / (rad + 1.2)))
                    px[cx + dx, cy + dy] = (255, 255, 255, alpha)
                elif ax <= 1 and ay <= 1 and rad >= 4:
                    px[cx + dx, cy + dy] = (255, 255, 255, 220)
                elif ax == ay and ax <= max(1, rad // 3) and rad >= 5:
                    px[cx + dx, cy + dy] = (255, 255, 255, 140)
    fb.save(os.path.join(out_dir, "sparkle_flipbook.png"))

    # 2. Partícula rombo/pixel brillante (16x16)
    orb = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    px = orb.load()
    for y in range(16):
        for x in range(16):
            dist = ((x - 7.5) ** 2 + (y - 7.5) ** 2) ** 0.5
            if dist <= 6.5:
                a = clamp(255 * (1 - (dist / 6.5) ** 1.6))
                px[x, y] = (255, 255, 255, a)
    orb.save(os.path.join(out_dir, "orb_glow.png"))

    print("OK: Texturas de partículas generadas.")


def build_egg_and_pack_icons():
    """Genera íconos bonitos para los huevos/items de invocación de cofres y pack_icon.png."""
    out_dir = os.path.join(RP, "textures", "cofre_ruleta", "huevos")
    cofres_dir = os.path.join(RP, "textures", "cofre_ruleta", "cofres")

    # Hacer un ícono 16x16 de frente de cofre para cada variante tomando la cara frontal de su textura
    variants = ["madera", "hierro", "oro", "diamante", "amatista"]
    for v in variants:
        c = Image.open(os.path.join(cofres_dir, f"cofre_{v}.png")).convert("RGBA")
        icon = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
        # Cara frontal de la tapa (14x5 en x=14..28, y=14..19) y base (14x10 en x=14..28, y=33..43)
        lid_front = c.crop((14, 14, 28, 19))
        base_front = c.crop((14, 33, 28, 43))
        lock_front = c.crop((1, 1, 3, 5))
        icon.paste(lid_front, (1, 1), lid_front)
        icon.paste(base_front, (1, 5), base_front)
        icon.paste(lock_front, (7, 4), lock_front)
        icon.save(os.path.join(out_dir, f"cofre_{v}.png"))

    # pack_icon.png (128x128): cofre de diamante con destello y tira blanca
    pack_icon = Image.new("RGBA", (128, 128), (18, 22, 34, 255))
    d = ImageDraw.Draw(pack_icon)
    # Fondo degradado radial simple
    for r in range(60, 0, -2):
        val = clamp(30 + (60 - r) * 1.4)
        d.ellipse([64 - r, 64 - r, 64 + r, 64 + r], fill=(val // 2, val, clamp(val * 1.4), 255))
    # Borde blanco
    d.rectangle([4, 4, 123, 123], outline=(255, 255, 255, 255), width=4)
    # Pegar ícono del cofre diamante escalado
    cd = Image.open(os.path.join(out_dir, "cofre_diamante.png")).resize((80, 80), Image.Resampling.NEAREST)
    pack_icon.paste(cd, (24, 32), cd)
    # Pequeña barrita blanca arriba representando la ruleta
    d.rectangle([20, 14, 108, 28], fill=(255, 255, 255, 255))
    d.rectangle([23, 17, 105, 25], fill=(24, 28, 38, 255))
    d.rectangle([56, 12, 72, 30], outline=(255, 255, 255, 255), width=2)
    pack_icon.save(os.path.join(RP, "pack_icon.png"))
    pack_icon.save(os.path.join(BP, "pack_icon.png"))
    print("OK: Íconos de ítems y pack_icon.png generados.")


def save_items_manifest():
    """Guarda el JSON con la lista de ítems para que los generadores JS/JSON usen exactamente los mismos índices."""
    with open(os.path.join(MOD_ROOT, "items_catalog.json"), "w", encoding="utf-8") as f:
        json.dump(ITEMS, f, indent=2, ensure_ascii=False)
    print("OK: items_catalog.json guardado.")


if __name__ == "__main__":
    ensure_dirs()
    build_chest_textures()
    build_hotbar_texture()
    build_item_textures()
    build_name_textures()
    build_particle_textures()
    build_egg_and_pack_icons()
    save_items_manifest()
