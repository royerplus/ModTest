"""
Generador de texturas pixel-art para FNAF 1 Oficina Interactiva (Minecraft Bedrock).
Crea texturas estilo Minecraft Vanilla+ fieles a la atmósfera de Freddy Fazbear's Pizza:
  1. Puerta de acero pesada con remaches y franja de peligro negro/amarillo (64x64)
  2. Botones de pared (Puerta OFF rojo / ON verde, Luz OFF gris / ON cian luminoso)
  3. Monitor CRT de seguridad (pantalla verde fósforo con estática/rejilla + carcasa gris oscuro)
  4. Pila de monitores CRT secundarios de escritorio
  5. Ventilador metálico negro de escritorio (rejilla + aspas)
  6. Póster 'CELEBRATE!' con Freddy, Bonnie y Chica estilo pixel-art + nariz clickeable
  7. Carl el Cupcake (rosa con glaseado, ojos amarillos, vela)
  8. Teléfono de oficina retro (negro/gris con teclado y auricular)
  9. Cámara de seguridad de techo (cuerpo metálico + lente + LED rojo)
  10. Bloque de pared pizzería (arriba gris oscuro, franja roja y ajedrezado blanco/negro!)
  11. Piso ajedrezado blanco/negro clásico de la pizzería
  12. Pack icon 128x128
"""

import os
import random
from PIL import Image, ImageDraw, ImageFont

BASE = r"c:\Users\PC\Downloads\royerdos"
MOD = os.path.join(BASE, "mod-fnaf1")
RP = os.path.join(MOD, "RP")
BP = os.path.join(MOD, "BP")
FONT_PATH = os.path.join(BASE, "referencia", "vanilla-items", "minecraft.ttf")

TEX = os.path.join(RP, "textures", "fnaf1")


def ensure_dirs():
    for d in [
        os.path.join(TEX, "blocks"),
        os.path.join(TEX, "entity"),
        os.path.join(TEX, "items"),
        os.path.join(BP, "scripts"),
    ]:
        os.makedirs(d, exist_ok=True)


def clamp(v, lo=0, hi=255):
    return max(lo, min(hi, int(round(v))))


def add_noise(img, amount=10, seed=42):
    rng = random.Random(seed)
    px = img.load()
    w, h = img.size
    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            if a == 0:
                continue
            d = rng.randint(-amount, amount)
            px[x, y] = (clamp(r + d), clamp(g + d), clamp(b + d), a)
    return img


# 1. PISO AJEDREZADO CLÁSICO FNAF (16x16 -> 4 cuadros de 8x8 con ligero desgaste)
def build_pizzeria_floor():
    img = Image.new("RGBA", (16, 16), (0, 0, 0, 255))
    draw = ImageDraw.Draw(img)
    for ty in range(2):
        for tx in range(2):
            is_white = (tx + ty) % 2 == 0
            base = (206, 206, 202, 255) if is_white else (26, 26, 30, 255)
            x0, y0 = tx * 8, ty * 8
            draw.rectangle([x0, y0, x0 + 7, y0 + 7], fill=base)
            # Junta fina entre baldosas
            edge = (168, 168, 164, 255) if is_white else (16, 16, 20, 255)
            draw.line([(x0, y0 + 7), (x0 + 7, y0 + 7)], fill=edge)
            draw.line([(x0 + 7, y0), (x0 + 7, y0 + 7)], fill=edge)
    add_noise(img, 6, seed=11)
    img.save(os.path.join(TEX, "blocks", "piso_ajedrez.png"))


# 2. PARED CLÁSICA DE LA PIZZERÍA CON FRANJA ROJA + AJEDREZADO B/N EN EL MEDIO (16x16)
def build_pizzeria_wall():
    img = Image.new("RGBA", (16, 16), (62, 62, 68, 255))
    draw = ImageDraw.Draw(img)
    # Parte superior gris concreto oscuro
    draw.rectangle([0, 0, 15, 5], fill=(66, 66, 72, 255))
    # Franja roja superior (1 px)
    draw.rectangle([0, 6, 15, 6], fill=(158, 28, 32, 255))
    # 2 filas de mini ajedrezado blanco/negro (2x2 px cada cuadrito!)
    for row in range(2):
        for col in range(8):
            c = (212, 212, 208, 255) if (row + col) % 2 == 0 else (20, 20, 24, 255)
            draw.rectangle([col * 2, 7 + row * 2, col * 2 + 1, 8 + row * 2], fill=c)
    # Franja roja inferior (1 px)
    draw.rectangle([0, 11, 15, 11], fill=(158, 28, 32, 255))
    # Parte inferior gris más oscuro
    draw.rectangle([0, 12, 15, 15], fill=(48, 48, 54, 255))
    add_noise(img, 5, seed=22)
    img.save(os.path.join(TEX, "blocks", "pared_pizzeria.png"))

    # Pared superior lisa de ladrillo/hormigón gris oscuro
    top_wall = Image.new("RGBA", (16, 16), (56, 56, 62, 255))
    d2 = ImageDraw.Draw(top_wall)
    for y in range(0, 16, 4):
        d2.line([(0, y), (15, y)], fill=(44, 44, 50, 255))
        off = 4 if (y // 4) % 2 == 0 else 0
        for x in range(off, 16, 8):
            d2.line([(x, y), (x, y + 3)], fill=(44, 44, 50, 255))
    add_noise(top_wall, 6, seed=23)
    top_wall.save(os.path.join(TEX, "blocks", "pared_oscura.png"))


# 3. PUERTA DE ACERO DE LA OFICINA (64x64 para entidad animada 1x2.5 bloques)
def build_blast_door():
    # Usaremos un panel metálico acanalado oscuro con remaches y franja de peligro negro/amarillo en el borde inferior
    img = Image.new("RGBA", (64, 64), (58, 62, 70, 255))
    draw = ImageDraw.Draw(img)

    # Marco exterior metálico
    draw.rectangle([0, 0, 63, 63], fill=(54, 58, 66, 255))
    draw.rectangle([2, 2, 61, 61], fill=(74, 78, 86, 255))

    # 5 paneles horizontales acanalados (estilo compuerta industrial blindada)
    for i in range(5):
        y0 = 4 + i * 10
        y1 = y0 + 8
        draw.rectangle([4, y0, 59, y1], fill=(86, 92, 102, 255))
        draw.line([(4, y0), (59, y0)], fill=(116, 122, 134, 255))     # brillo superior
        draw.line([(4, y1), (59, y1)], fill=(42, 46, 52, 255))        # sombra inferior
        # Remaches en los extremos
        for rx in (6, 56):
            draw.rectangle([rx, y0 + 3, rx + 1, y0 + 4], fill=(138, 144, 156, 255))
            draw.point((rx + 1, y0 + 5), fill=(36, 40, 46, 255))

    # Franja de peligro industrial (amarillo y negro en diagonal) abajo (y=54..61)
    for y in range(54, 62):
        for x in range(4, 60):
            stripe = ((x + y) // 6) % 2 == 0
            c = (214, 174, 34, 255) if stripe else (24, 24, 28, 255)
            draw.point((x, y), fill=c)
    draw.line([(4, 54), (59, 54)], fill=(30, 32, 36, 255))
    draw.line([(4, 61), (59, 61)], fill=(20, 22, 26, 255))

    add_noise(img, 6, seed=31)
    img.save(os.path.join(TEX, "entity", "puerta_acero.png"))


# 4. BOTONES DE PARED (Puerta + Luz en 1 caja metálica vertical, 4 estados visuales -> 4 texturas 32x32)
def build_button_panel():
    # Estados: (door_on, light_on) -> 00, 10, 01, 11
    for door_on in (False, True):
        for light_on in (False, True):
            img = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
            draw = ImageDraw.Draw(img)
            # Caja metálica gris oscura (todo el atlas 32x32 lo usamos para las caras del panel)
            draw.rectangle([0, 0, 31, 31], fill=(56, 60, 68, 255))
            draw.rectangle([1, 1, 30, 30], outline=(82, 88, 98, 255))
            # Tornillos en las 4 esquinas
            for sx, sy in [(3, 3), (28, 3), (3, 28), (28, 28)]:
                draw.point((sx, sy), fill=(130, 136, 148, 255))

            # Botón SUPERIOR: PUERTA (rojo apagado / verde brillante encendido)
            d_col = (52, 235, 92, 255) if door_on else (188, 36, 36, 255)
            d_hi  = (145, 255, 168, 255) if door_on else (235, 86, 86, 255)
            d_sh  = (24, 130, 48, 255) if door_on else (102, 18, 18, 255)
            draw.rectangle([5, 4, 26, 14], fill=(22, 24, 28, 255))
            draw.rectangle([6, 5, 25, 13], fill=d_col)
            draw.line([(6, 5), (25, 5)], fill=d_hi)
            draw.line([(6, 5), (6, 13)], fill=d_hi)
            draw.line([(6, 13), (25, 13)], fill=d_sh)
            draw.line([(25, 5), (25, 13)], fill=d_sh)
            # Símbolo minimalista de barra/puerta en el centro del botón
            draw.rectangle([12, 8, 19, 10], fill=(255, 255, 255, 230))

            # Botón INFERIOR: LUZ (blanco apagado / azul cian brillante encendido)
            l_col = (85, 220, 255, 255) if light_on else (178, 184, 196, 255)
            l_hi  = (185, 246, 255, 255) if light_on else (225, 230, 238, 255)
            l_sh  = (32, 118, 165, 255) if light_on else (105, 110, 120, 255)
            draw.rectangle([5, 17, 26, 27], fill=(22, 24, 28, 255))
            draw.rectangle([6, 18, 25, 26], fill=l_col)
            draw.line([(6, 18), (25, 18)], fill=l_hi)
            draw.line([(6, 18), (6, 26)], fill=l_hi)
            draw.line([(6, 26), (25, 26)], fill=l_sh)
            draw.line([(25, 18), (25, 26)], fill=l_sh)
            # Símbolo bombilla/foco en el centro
            draw.rectangle([14, 20, 17, 23], fill=(255, 255, 240, 240))
            draw.rectangle([15, 24, 16, 24], fill=(60, 65, 75, 255))

            add_noise(img, 3, seed=40 + int(door_on) * 2 + int(light_on))
            tag = f"{int(door_on)}{int(light_on)}"
            img.save(os.path.join(TEX, "blocks", f"panel_botones_{tag}.png"))


# 5. MONITOR CRT DE SEGURIDAD (colocable en la mesa y funcional!)
def build_monitor_textures():
    # Textura 64x64: carcasa beige/gris oscuro retro + pantalla CRT con scanlines verde/azul estática + teclado
    img = Image.new("RGBA", (64, 64), (54, 58, 64, 255))
    draw = ImageDraw.Draw(img)

    # Carcasa base (toda la hoja en gris industrial retro)
    draw.rectangle([0, 0, 63, 63], fill=(58, 62, 68, 255))
    # Rejillas de ventilación atrás (x=32..63, y=0..31)
    for y in range(4, 28, 3):
        draw.line([(36, y), (59, y)], fill=(32, 34, 38, 255))

    # Pantalla frontal (región UV dedicada: x=0..31, y=0..31)
    draw.rectangle([0, 0, 31, 31], fill=(48, 52, 58, 255))
    draw.rectangle([2, 2, 29, 25], fill=(24, 28, 32, 255))
    # Cristal CRT con scanlines y tono fósforo azul-verdoso de cámara de seguridad
    rng = random.Random(55)
    for y in range(4, 24):
        scan = -12 if y % 2 == 0 else 8
        for x in range(4, 28):
            n = rng.randint(-14, 14)
            r = clamp(32 + scan + n)
            g = clamp(68 + scan + n)
            b = clamp(76 + scan + n)
            draw.point((x, y), fill=(r, g, b, 255))
    # Marco de cámara [ ] en las esquinas de la pantalla
    for cx, cy in [(5, 5), (6, 5), (5, 6), (26, 5), (25, 5), (26, 6),
                   (5, 22), (6, 22), (5, 21), (26, 22), (25, 22), (26, 21)]:
        draw.point((cx, cy), fill=(220, 245, 255, 255))
    # Punto rojo REC arriba izquierda
    draw.rectangle([7, 7, 8, 8], fill=(240, 42, 42, 255))
    # Pequeñas barras de "CAM" simuladas
    draw.line([(10, 7), (15, 7)], fill=(215, 240, 245, 255))
    draw.line([(7, 20), (14, 20)], fill=(140, 225, 190, 255))
    # Botón power verde abajo a la derecha del monitor
    draw.rectangle([25, 27, 27, 28], fill=(55, 230, 95, 255))
    draw.rectangle([4, 27, 14, 28], fill=(32, 35, 40, 255))

    # Teclado (región UV x=0..31, y=32..47)
    draw.rectangle([0, 32, 31, 47], fill=(46, 50, 56, 255))
    for ky in range(34, 45, 3):
        for kx in range(2, 29, 3):
            draw.rectangle([kx, ky, kx + 1, ky + 1], fill=(112, 118, 128, 255))

    add_noise(img, 4, seed=56)
    img.save(os.path.join(TEX, "blocks", "monitor_crt.png"))


# 6. VENTILADOR DE ESCRITORIO ANIMADO (32x32 para entidad)
def build_fan_texture():
    img = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    # Cuerpo y base metálica negra/gris oscuro (x=0..15, y=0..31)
    draw.rectangle([0, 0, 15, 31], fill=(34, 36, 42, 255))
    draw.rectangle([2, 2, 13, 13], outline=(62, 66, 74, 255))
    # Rejilla metálica frontal transparente (x=16..31, y=0..15)
    # Aro circular de la jaula
    for y in range(16):
        for x in range(16):
            d = ((x - 7.5) ** 2 + (y - 7.5) ** 2) ** 0.5
            if 6.2 <= d <= 7.8:
                draw.point((16 + x, y), fill=(52, 56, 64, 255))
            elif d < 6.2 and (x == 7 or x == 8 or y == 7 or y == 8):
                draw.point((16 + x, y), fill=(44, 48, 54, 255))
            elif d <= 2.2:
                draw.point((16 + x, y), fill=(72, 76, 86, 255))
    # Aspas (x=16..31, y=16..31)
    draw.rectangle([22, 17, 25, 30], fill=(92, 98, 110, 255))
    draw.rectangle([17, 22, 30, 25], fill=(92, 98, 110, 255))
    draw.rectangle([22, 22, 25, 25], fill=(142, 148, 160, 255))
    img.save(os.path.join(TEX, "entity", "ventilador.png"))


# 7. PÓSTER "CELEBRATE!" DE FNAF 1 (64x64 pixel art fiel con Bonnie, Freddy y Chica!)
def build_celebrate_poster():
    img = Image.new("RGBA", (64, 64), (24, 20, 36, 255))
    draw = ImageDraw.Draw(img)

    # Fondo escenario cortina morada oscura + luces cálidas arriba
    draw.rectangle([0, 0, 63, 63], fill=(32, 22, 48, 255))
    for x in range(0, 64, 4):
        draw.rectangle([x, 0, x + 1, 63], fill=(44, 30, 66, 255))
    # Borde blanco/crema de póster gastado
    draw.rectangle([0, 0, 63, 63], outline=(210, 204, 192, 255), width=2)

    # Haz de foco de escenario
    for y in range(12, 58):
        spread = (y - 10) // 2
        draw.line([(max(3, 32 - spread), y), (min(60, 32 + spread), y)], fill=(58, 44, 82, 255))

    # --- BONNIE (izquierda, morado-azulado) ---
    draw.rectangle([7, 26, 20, 48], fill=(92, 78, 162, 255))   # cuerpo
    draw.rectangle([9, 34, 18, 46], fill=(132, 122, 195, 255)) # panza
    draw.rectangle([8, 18, 19, 27], fill=(102, 86, 178, 255))  # cabeza
    draw.rectangle([9, 11, 12, 18], fill=(92, 78, 162, 255))   # oreja izq
    draw.rectangle([15, 11, 18, 18], fill=(92, 78, 162, 255))  # oreja der
    draw.rectangle([10, 21, 12, 22], fill=(225, 65, 95, 255))  # ojo izq
    draw.rectangle([15, 21, 17, 22], fill=(225, 65, 95, 255))  # ojo der
    draw.rectangle([11, 27, 16, 29], fill=(205, 32, 38, 255))  # moño rojo

    # --- CHICA (derecha, amarilla + babero LET'S EAT) ---
    draw.rectangle([43, 27, 56, 49], fill=(215, 182, 42, 255)) # cuerpo
    draw.rectangle([45, 31, 54, 40], fill=(235, 232, 224, 255))# babero
    draw.rectangle([44, 18, 55, 28], fill=(228, 195, 48, 255)) # cabeza
    draw.rectangle([46, 21, 48, 22], fill=(180, 62, 195, 255)) # ojo izq
    draw.rectangle([51, 21, 53, 22], fill=(180, 62, 195, 255)) # ojo der
    draw.rectangle([48, 24, 51, 26], fill=(232, 122, 28, 255)) # pico

    # --- FREDDY (centro al frente, marrón + sombrero negro + ¡NARIZ BOOP!) ---
    draw.rectangle([22, 30, 41, 56], fill=(128, 76, 38, 255))  # torso
    draw.rectangle([26, 36, 37, 54], fill=(168, 112, 62, 255)) # panza
    draw.rectangle([23, 17, 40, 31], fill=(142, 86, 44, 255))  # cabeza
    draw.rectangle([21, 14, 25, 18], fill=(120, 70, 34, 255))  # oreja izq
    draw.rectangle([38, 14, 42, 18], fill=(120, 70, 34, 255))  # oreja der
    # Sombrero de copa negro
    draw.rectangle([26, 15, 37, 17], fill=(22, 22, 26, 255))
    draw.rectangle([28, 9, 35, 15], fill=(26, 26, 32, 255))
    # Ojos azules claros
    draw.rectangle([26, 21, 29, 23], fill=(245, 245, 250, 255))
    draw.rectangle([34, 21, 37, 23], fill=(245, 245, 250, 255))
    draw.point((28, 22), fill=(62, 165, 235, 255))
    draw.point((35, 22), fill=(62, 165, 235, 255))
    # Hocico + NARIZ NEGRA CLICKEABLE!
    draw.rectangle([26, 25, 37, 29], fill=(176, 120, 70, 255))
    draw.rectangle([30, 24, 33, 26], fill=(18, 18, 22, 255))   # ¡BOOP!
    # Moño negro + micrófono
    draw.rectangle([29, 31, 34, 33], fill=(22, 22, 26, 255))
    draw.rectangle([38, 36, 41, 40], fill=(165, 172, 182, 255))

    # Banner superior "CELEBRATE!"
    draw.rectangle([4, 2, 59, 9], fill=(162, 26, 32, 255))
    try:
        font = ImageFont.truetype(FONT_PATH, 7)
        draw.text((8, 2), "CELEBRATE!", font=font, fill=(255, 232, 92, 255))
    except Exception:
        draw.line([(8, 5), (55, 5)], fill=(255, 232, 92, 255))

    add_noise(img, 5, seed=70)
    img.save(os.path.join(TEX, "blocks", "poster_celebrate.png"))


# 8. CARL EL CUPCAKE (32x32)
def build_cupcake_texture():
    img = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    # Base marrón de papelillo (y=16..31)
    draw.rectangle([0, 16, 31, 31], fill=(142, 86, 44, 255))
    for x in range(0, 32, 4):
        draw.line([(x, 16), (x, 31)], fill=(108, 62, 28, 255))
    # Glaseado rosa arriba (y=0..15)
    draw.rectangle([0, 0, 31, 15], fill=(238, 118, 178, 255))
    draw.rectangle([0, 12, 31, 15], fill=(215, 92, 154, 255))
    # Ojos amarillos saltones en el frente (x=4..14, y=4..11)
    draw.rectangle([3, 5, 7, 10], fill=(248, 220, 62, 255))
    draw.rectangle([10, 5, 14, 10], fill=(248, 220, 62, 255))
    draw.rectangle([4, 6, 6, 8], fill=(24, 24, 28, 255))
    draw.rectangle([11, 6, 13, 8], fill=(24, 24, 28, 255))
    draw.point((4, 6), fill=(255, 255, 255, 255))
    draw.point((11, 6), fill=(255, 255, 255, 255))
    # Dientes blancos
    draw.rectangle([5, 12, 7, 14], fill=(248, 248, 245, 255))
    draw.rectangle([10, 12, 12, 14], fill=(248, 248, 245, 255))
    # Vela rayada (x=24..31, y=0..15)
    for y in range(16):
        c = (248, 244, 232, 255) if (y // 2) % 2 == 0 else (235, 72, 92, 255)
        draw.line([(24, y), (31, y)], fill=c)
    add_noise(img, 4, seed=81)
    img.save(os.path.join(TEX, "blocks", "cupcake.png"))


# 9. TELÉFONO DE OFICINA + CÁMARA DE TECHO
def build_phone_and_camera():
    # Teléfono retro gris-azul oscuro (32x32)
    ph = Image.new("RGBA", (32, 32), (42, 46, 54, 255))
    d = ImageDraw.Draw(ph)
    d.rectangle([1, 1, 30, 30], outline=(68, 74, 84, 255))
    # Teclado numérico (3x4 botoncitos claros)
    for r in range(4):
        for c in range(3):
            d.rectangle([5 + c * 4, 6 + r * 4, 7 + c * 4, 8 + r * 4], fill=(185, 190, 198, 255))
    # Botón rojo mensaje
    d.rectangle([20, 6, 25, 10], fill=(215, 42, 42, 255))
    add_noise(ph, 4, seed=90)
    ph.save(os.path.join(TEX, "blocks", "telefono.png"))

    # Cámara de vigilancia de techo (32x32)
    cam = Image.new("RGBA", (32, 32), (68, 72, 78, 255))
    dc = ImageDraw.Draw(cam)
    dc.rectangle([0, 0, 31, 31], fill=(78, 82, 88, 255))
    dc.rectangle([2, 2, 14, 14], fill=(20, 22, 26, 255))   # frente lente
    dc.ellipse([4, 4, 12, 12], fill=(42, 54, 68, 255))     # vidrio lente
    dc.point((6, 6), fill=(165, 220, 255, 255))            # reflejo lente
    dc.rectangle([11, 3, 13, 5], fill=(245, 38, 38, 255))  # LED rojo REC
    add_noise(cam, 4, seed=91)
    cam.save(os.path.join(TEX, "blocks", "camara_techo.png"))


# 10. ÍCONO DE TABLET/MONITOR PORTÁTIL + PACK ICON
def build_icons():
    # Ítem tablet de cámaras (16x16)
    tab = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    dt = ImageDraw.Draw(tab)
    dt.rectangle([1, 3, 14, 13], fill=(42, 46, 54, 255))
    dt.rectangle([2, 4, 13, 12], fill=(28, 62, 68, 255))
    dt.rectangle([3, 5, 4, 6], fill=(240, 42, 42, 255))
    dt.line([(6, 5), (11, 5)], fill=(195, 245, 240, 255))
    dt.line([(3, 9), (12, 9)], fill=(60, 125, 130, 255))
    dt.line([(3, 11), (9, 11)], fill=(60, 125, 130, 255))
    tab.save(os.path.join(TEX, "items", "tablet_camaras.png"))

    # pack_icon.png (128x128)
    icon = Image.new("RGBA", (128, 128), (16, 14, 22, 255))
    di = ImageDraw.Draw(icon)
    # Fondo ajedrezado sutil
    for ty in range(8):
        for tx in range(8):
            c = (28, 26, 36, 255) if (tx + ty) % 2 == 0 else (16, 14, 22, 255)
            di.rectangle([tx * 16, ty * 16, tx * 16 + 15, ty * 16 + 15], fill=c)
    # Borde rojo pizzería
    di.rectangle([4, 4, 123, 123], outline=(185, 32, 38, 255), width=4)
    # Pegar póster Celebrate escalado en el centro
    pos_img = Image.open(os.path.join(TEX, "blocks", "poster_celebrate.png")).resize((88, 88), Image.Resampling.NEAREST)
    icon.paste(pos_img, (20, 20), pos_img)
    icon.save(os.path.join(RP, "pack_icon.png"))
    icon.save(os.path.join(BP, "pack_icon.png"))


if __name__ == "__main__":
    ensure_dirs()
    build_pizzeria_floor()
    build_pizzeria_wall()
    build_blast_door()
    build_button_panel()
    build_monitor_textures()
    build_fan_texture()
    build_celebrate_poster()
    build_cupcake_texture()
    build_phone_and_camera()
    build_icons()
    print("OK: Todas las texturas pixel-art de FNAF 1 generadas.")
