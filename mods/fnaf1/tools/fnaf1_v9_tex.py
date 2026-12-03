"""
Kit de texturas procedurales v9 para la Oficina del Guardia (mod-fnaf1).

Todo se pinta desde cero con ruido fractal tileable (sin colores planos):
concreto pintado de bloques, franja de cuadros, piso de baldosas con desgaste, techo de lámina,
acero remachado, vidrio armado, escritorio, monitores CRT (flipbook), reloj LED (flipbook),
medidor de energía, botones, silla, lámpara, utilería de pared y partículas.

Densidad: 2 texels por pixel de modelo (superficies de bloque 32x32).
"""

import math
import numpy as np
from PIL import Image

# ─────────────────────────────────────────────────────────────
# Ruido
# ─────────────────────────────────────────────────────────────

def _ruido_periodico(w, h, cx, cy, rng):
    grid = rng.random((cy, cx))
    xs = np.arange(w) * cx / w
    ys = np.arange(h) * cy / h
    x0 = np.floor(xs).astype(int)
    y0 = np.floor(ys).astype(int)
    fx = xs - x0
    fy = ys - y0
    sx = fx * fx * (3 - 2 * fx)
    sy = fy * fy * (3 - 2 * fy)
    x1 = (x0 + 1) % cx
    y1 = (y0 + 1) % cy
    g00 = grid[np.ix_(y0, x0)]
    g10 = grid[np.ix_(y0, x1)]
    g01 = grid[np.ix_(y1, x0)]
    g11 = grid[np.ix_(y1, x1)]
    top = g00 + (g10 - g00) * sx[None, :]
    bot = g01 + (g11 - g01) * sx[None, :]
    return top + (bot - top) * sy[:, None]


def fbm(w, h, seed, base=2, octavas=4, persist=0.55, estirar_x=1.0):
    """Ruido fractal 0..1 que tilea perfecto en ambos ejes."""
    rng = np.random.default_rng(seed)
    out = np.zeros((h, w))
    amp, tot = 1.0, 0.0
    for o in range(octavas):
        c = base * (2 ** o)
        cx = int(max(1, min(w, round(c / estirar_x))))
        cy = int(max(1, min(h, round(c * h / w))))
        out += amp * _ruido_periodico(w, h, cx, cy, rng)
        tot += amp
        amp *= persist
    return out / tot


def grano(w, h, seed, amp):
    return np.random.default_rng(seed).normal(0.0, amp, (h, w))


# ─────────────────────────────────────────────────────────────
# Lienzo
# ─────────────────────────────────────────────────────────────

FUENTE = {
    "A": ["010", "101", "111", "101", "101"], "B": ["110", "101", "110", "101", "110"],
    "C": ["011", "100", "100", "100", "011"], "D": ["110", "101", "101", "101", "110"],
    "E": ["111", "100", "110", "100", "111"], "F": ["111", "100", "110", "100", "100"],
    "G": ["011", "100", "101", "101", "011"], "H": ["101", "101", "111", "101", "101"],
    "I": ["111", "010", "010", "010", "111"], "J": ["001", "001", "001", "101", "010"],
    "K": ["101", "101", "110", "101", "101"], "L": ["100", "100", "100", "100", "111"],
    "M": ["101", "111", "111", "101", "101"], "N": ["110", "101", "101", "101", "101"],
    "O": ["010", "101", "101", "101", "010"], "P": ["110", "101", "110", "100", "100"],
    "Q": ["010", "101", "101", "110", "011"], "R": ["110", "101", "110", "101", "101"],
    "S": ["011", "100", "010", "001", "110"], "T": ["111", "010", "010", "010", "010"],
    "U": ["101", "101", "101", "101", "111"], "V": ["101", "101", "101", "101", "010"],
    "W": ["101", "101", "111", "111", "101"], "X": ["101", "101", "010", "101", "101"],
    "Y": ["101", "101", "010", "010", "010"], "Z": ["111", "001", "010", "100", "111"],
    "0": ["111", "101", "101", "101", "111"], "1": ["010", "110", "010", "010", "111"],
    "2": ["111", "001", "111", "100", "111"], "3": ["111", "001", "111", "001", "111"],
    "4": ["101", "101", "111", "001", "001"], "5": ["111", "100", "111", "001", "111"],
    "6": ["111", "100", "111", "101", "111"], "7": ["111", "001", "001", "010", "010"],
    "8": ["111", "101", "111", "101", "111"], "9": ["111", "101", "111", "001", "111"],
    ":": ["0", "1", "0", "1", "0"], "-": ["000", "000", "111", "000", "000"],
    ".": ["0", "0", "0", "0", "1"], "!": ["1", "1", "1", "0", "1"], " ": ["00", "00", "00", "00", "00"],
    "%": ["101", "001", "010", "100", "101"], "/": ["001", "001", "010", "100", "100"],
}


def ancho_texto(s, escala=1, espacio=1):
    return sum((len(FUENTE.get(ch, FUENTE[" "])[0]) + espacio) * escala for ch in s) - espacio * escala


class Lienzo:
    """Imagen RGBA en flotantes (0..255) con utilidades de pintura."""

    def __init__(self, w, h, rgb=(0, 0, 0), a=255.0):
        self.w, self.h = w, h
        self.c = np.zeros((h, w, 3), dtype=np.float64)
        self.c[:] = rgb
        self.a = np.full((h, w), float(a))

    # Regiones inclusivas, recortadas al lienzo
    def _reg(self, x0, y0, x1, y1):
        x0, x1 = sorted((int(round(x0)), int(round(x1))))
        y0, y1 = sorted((int(round(y0)), int(round(y1))))
        x0, y0 = max(0, x0), max(0, y0)
        x1, y1 = min(self.w - 1, x1), min(self.h - 1, y1)
        if x1 < x0 or y1 < y0:
            return None
        return slice(y0, y1 + 1), slice(x0, x1 + 1)

    def rect(self, x0, y0, x1, y1, rgb, a=None):
        r = self._reg(x0, y0, x1, y1)
        if r is None:
            return
        self.c[r] = rgb
        if a is not None:
            self.a[r] = a

    def mezclar(self, x0, y0, x1, y1, rgb, t):
        r = self._reg(x0, y0, x1, y1)
        if r is None:
            return
        t = np.asarray(t, dtype=np.float64)
        if t.ndim == 2:
            t = t[..., None]
        self.c[r] = self.c[r] * (1 - t) + np.asarray(rgb, dtype=np.float64) * t

    def mult(self, f, x0=0, y0=0, x1=None, y1=None):
        x1 = self.w - 1 if x1 is None else x1
        y1 = self.h - 1 if y1 is None else y1
        r = self._reg(x0, y0, x1, y1)
        if r is None:
            return
        f = np.asarray(f, dtype=np.float64)
        if f.ndim == 2:
            f = f[..., None]
        self.c[r] = self.c[r] * f

    def pix(self, x, y, rgb, a=None, t=1.0):
        x, y = int(round(x)), int(round(y))
        if 0 <= x < self.w and 0 <= y < self.h:
            self.c[y, x] = self.c[y, x] * (1 - t) + np.asarray(rgb, dtype=np.float64) * t
            if a is not None:
                self.a[y, x] = a

    def pixmul(self, x, y, f):
        x, y = int(round(x)), int(round(y))
        if 0 <= x < self.w and 0 <= y < self.h:
            self.c[y, x] *= f

    def linea(self, x0, y0, x1, y1, rgb, t=1.0, a=None):
        n = int(max(abs(x1 - x0), abs(y1 - y0))) + 1
        for i in range(n + 1):
            f = i / max(1, n)
            self.pix(x0 + (x1 - x0) * f, y0 + (y1 - y0) * f, rgb, a=a, t=t)

    def lineamul(self, x0, y0, x1, y1, f):
        n = int(max(abs(x1 - x0), abs(y1 - y0))) + 1
        vistos = set()
        for i in range(n + 1):
            k = i / max(1, n)
            p = (int(round(x0 + (x1 - x0) * k)), int(round(y0 + (y1 - y0) * k)))
            if p not in vistos:
                vistos.add(p)
                self.pixmul(p[0], p[1], f)

    def bisel(self, x0, y0, x1, y1, luz=1.16, sombra=0.72, grosor=1):
        for g in range(grosor):
            self.mult(luz, x0 + g, y0 + g, x1 - g, y0 + g)
            self.mult(luz, x0 + g, y0 + g + 1, x0 + g, y1 - g)
            self.mult(sombra, x0 + g, y1 - g, x1 - g, y1 - g)
            self.mult(sombra, x1 - g, y0 + g + 1, x1 - g, y1 - g - 1)

    def ruido(self, amp, seed, x0=0, y0=0, x1=None, y1=None, color=False):
        x1 = self.w - 1 if x1 is None else x1
        y1 = self.h - 1 if y1 is None else y1
        r = self._reg(x0, y0, x1, y1)
        if r is None:
            return
        hh = r[0].stop - r[0].start
        ww = r[1].stop - r[1].start
        rng = np.random.default_rng(seed)
        if color:
            self.c[r] += rng.normal(0, amp, (hh, ww, 3))
        else:
            self.c[r] += rng.normal(0, amp, (hh, ww))[..., None]

    def remache(self, x, y, base=None, grande=False):
        """Remache/tornillo con brillo arriba-izquierda y sombra abajo-derecha."""
        b = np.asarray(base if base is not None else self.c[int(y), int(x)], dtype=np.float64)
        if grande:
            self.rect(x - 1, y - 1, x + 1, y + 1, b * 1.05)
            self.pix(x - 1, y - 1, b * 1.45)
            self.pix(x, y - 1, b * 1.3)
            self.pix(x - 1, y, b * 1.3)
            self.pix(x + 1, y + 1, b * 0.55)
            self.pix(x + 1, y, b * 0.7)
            self.pix(x, y + 1, b * 0.7)
            self.pix(x + 2, y + 1, b * 0.8)
            self.pix(x + 1, y + 2, b * 0.8)
        else:
            self.pix(x, y, b * 1.4)
            self.pix(x + 1, y, b * 0.95)
            self.pix(x, y + 1, b * 0.95)
            self.pix(x + 1, y + 1, b * 0.6)

    def tornillo(self, x, y, base):
        b = np.asarray(base, dtype=np.float64)
        self.rect(x - 1, y - 1, x + 1, y + 1, b)
        self.pix(x - 1, y - 1, b * 1.35)
        self.pix(x + 1, y + 1, b * 0.6)
        self.pix(x, y, b * 0.55)
        self.pix(x - 1, y, b * 0.75)
        self.pix(x + 1, y, b * 0.75)

    def texto(self, s, x, y, rgb, escala=1, espacio=1, t=1.0):
        cx = x
        for ch in s:
            pat = FUENTE.get(ch.upper(), FUENTE[" "])
            w = len(pat[0])
            for ry, fila in enumerate(pat):
                for rx, bit in enumerate(fila):
                    if bit == "1":
                        for sy in range(escala):
                            for sx in range(escala):
                                self.pix(cx + rx * escala + sx, y + ry * escala + sy, rgb, t=t)
            cx += (w + espacio) * escala

    def elipse(self, cx, cy, rx, ry, rgb, t=1.0, a=None):
        for y in range(int(cy - ry - 1), int(cy + ry + 2)):
            for x in range(int(cx - rx - 1), int(cx + rx + 2)):
                if ((x + 0.5 - cx) / rx) ** 2 + ((y + 0.5 - cy) / ry) ** 2 <= 1.0:
                    self.pix(x, y, rgb, a=a, t=t)

    def manchas(self, seed, n, color, fuerza, radio=(1.5, 3.5), zona=None):
        """Manchas suaves (polvo, óxido, grasa) repartidas al azar."""
        rng = np.random.default_rng(seed)
        x0, y0, x1, y1 = zona if zona else (0, 0, self.w - 1, self.h - 1)
        yy, xx = np.mgrid[0:self.h, 0:self.w]
        for _ in range(n):
            cx = rng.uniform(x0, x1)
            cy = rng.uniform(y0, y1)
            r = rng.uniform(*radio)
            d = np.sqrt((xx + 0.5 - cx) ** 2 + (yy + 0.5 - cy) ** 2)
            m = np.clip(1.0 - d / r, 0, 1) ** 1.6 * fuerza * rng.uniform(0.6, 1.0)
            self.c = self.c * (1 - m[..., None]) + np.asarray(color, dtype=np.float64) * m[..., None]

    def rayones(self, seed, n, f=1.18, largo=(3, 8), zona=None, angulo=None):
        rng = np.random.default_rng(seed)
        x0, y0, x1, y1 = zona if zona else (0, 0, self.w - 1, self.h - 1)
        for _ in range(n):
            ax = rng.uniform(x0, x1)
            ay = rng.uniform(y0, y1)
            L = rng.uniform(*largo)
            ang = angulo if angulo is not None else rng.uniform(0, math.pi)
            ang += rng.normal(0, 0.15)
            self.lineamul(ax, ay, ax + math.cos(ang) * L, ay + math.sin(ang) * L, f)

    def pegar(self, otro, x, y, reemplazar_alfa=False):
        """Copia otro lienzo (con su alfa) encima. reemplazar_alfa=True copia el alfa tal cual."""
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(self.w, x + otro.w), min(self.h, y + otro.h)
        if x1 <= x0 or y1 <= y0:
            return
        sx, sy = x0 - x, y0 - y
        src_c = otro.c[sy:sy + (y1 - y0), sx:sx + (x1 - x0)]
        src_a = otro.a[sy:sy + (y1 - y0), sx:sx + (x1 - x0)]
        if reemplazar_alfa:
            self.c[y0:y1, x0:x1] = src_c
            self.a[y0:y1, x0:x1] = src_a
            return
        al = (src_a / 255.0)[..., None]
        self.c[y0:y1, x0:x1] = self.c[y0:y1, x0:x1] * (1 - al) + src_c * al
        self.a[y0:y1, x0:x1] = np.maximum(self.a[y0:y1, x0:x1], src_a)

    def desenfocar(self, pasadas=1):
        """Desenfoque de caja 3x3 (para halos de LEDs)."""
        for _ in range(pasadas):
            p = np.pad(self.c, ((1, 1), (1, 1), (0, 0)), mode="edge")
            acc = np.zeros_like(self.c)
            for dy in range(3):
                for dx in range(3):
                    acc += p[dy:dy + self.h, dx:dx + self.w]
            self.c = acc / 9.0

    def imagen(self):
        rgb = np.clip(np.round(self.c), 0, 255).astype(np.uint8)
        a = np.clip(np.round(self.a), 0, 255).astype(np.uint8)
        return Image.fromarray(np.dstack([rgb, a]), "RGBA")


def tira_flipbook(cuadros):
    """Une cuadros cuadrados (Lienzo) en una tira vertical para flipbook_textures.json."""
    w = cuadros[0].w
    tira = Image.new("RGBA", (w, w * len(cuadros)), (0, 0, 0, 0))
    for i, c in enumerate(cuadros):
        tira.paste(c.imagen(), (0, i * w))
    return tira


# ─────────────────────────────────────────────────────────────
# Materiales base reutilizables
# ─────────────────────────────────────────────────────────────

def base_concreto(w, h, seed, rgb=(118, 120, 117), juntas=True, variacion=1.0):
    t = Lienzo(w, h, rgb)
    n1 = fbm(w, h, seed, base=2, octavas=4)
    n2 = fbm(w, h, seed + 7, base=8, octavas=2)
    t.mult(0.86 + 0.20 * n1 * variacion + 0.06 * (n2 - 0.5))
    t.ruido(4.2, seed + 3)
    # Poros del concreto
    rng = np.random.default_rng(seed + 11)
    for _ in range(int(w * h / 26)):
        x, y = rng.integers(0, w), rng.integers(0, h)
        t.pixmul(x, y, rng.uniform(0.78, 0.9))
    if juntas:
        juntas_bloque(t)
    return t


def juntas_bloque(t, filas=(15, 31), verticales=((0, 14, 0), (16, 30, 16))):
    """Juntas de mortero de block de concreto (aparejo trabado) con relieve."""
    for y in filas:
        if y < t.h:
            t.mult(0.66, 0, y, t.w - 1, y)
            if y + 1 < t.h:
                t.mult(0.88, 0, y + 1, t.w - 1, y + 1)
            if y - 1 >= 0:
                t.mult(1.05, 0, y - 1, t.w - 1, y - 1)
        else:
            continue
    for (ya, yb, x) in verticales:
        t.mult(0.68, x, ya, x, yb)
        t.mult(0.88, (x + 1) % t.w, ya, (x + 1) % t.w, yb)
        t.mult(1.05, (x - 1) % t.w, ya, (x - 1) % t.w, yb)


def base_acero(w, h, seed, rgb=(78, 84, 90), cepillado=True):
    t = Lienzo(w, h, rgb)
    if cepillado:
        n = fbm(w, h, seed, base=2, octavas=3, estirar_x=8.0)
        t.mult(0.9 + 0.2 * n)
    n2 = fbm(w, h, seed + 5, base=2, octavas=3)
    t.mult(0.93 + 0.12 * n2)
    t.ruido(3.0, seed + 9)
    return t


def oxido(t, seed, n=6, zona=None, fuerza=0.55):
    t.manchas(seed, n, (112, 64, 38), fuerza, radio=(0.9, 2.6), zona=zona)
    t.manchas(seed + 1, max(1, n // 2), (78, 46, 30), fuerza * 0.7, radio=(0.6, 1.4), zona=zona)


# ─────────────────────────────────────────────────────────────
# Superficies de la oficina (32x32)
# ─────────────────────────────────────────────────────────────

def pared_oficina(var):
    t = base_concreto(32, 32, 9100 + var)
    if var == 1:
        # Escurrimiento de humedad desde arriba
        rng = np.random.default_rng(9150)
        cx = 21
        for y in range(32):
            ancho = 1.8 + 1.2 * math.sin(y * 0.4) + rng.uniform(-0.4, 0.4)
            f = max(0.0, 1.0 - y / 34.0)
            for x in range(int(cx - ancho - 1), int(cx + ancho + 2)):
                d = abs(x + 0.5 - (cx + math.sin(y * 0.23) * 1.2))
                k = max(0.0, 1.0 - d / (ancho + 0.8)) * f
                t.pix(x, y, (96, 88, 72), t=0.45 * k)
        t.manchas(9151, 3, (84, 78, 64), 0.35, radio=(1.2, 2.4), zona=(16, 0, 26, 8))
    elif var == 2:
        # Grieta + pintura descascarada mostrando concreto crudo
        pts = [(4, 3), (6, 7), (5, 11), (8, 14), (9, 19), (12, 22), (11, 26)]
        for (a, b) in zip(pts, pts[1:]):
            t.lineamul(a[0], a[1], b[0], b[1], 0.5)
            t.lineamul(a[0] + 1, a[1], b[0] + 1, b[1], 0.86)
        for (cx, cy, r) in [(23, 9, 2.2), (26, 21, 1.6)]:
            t.elipse(cx, cy, r, r * 0.8, (138, 136, 128), t=0.8)
            t.elipse(cx + 0.6, cy + 0.6, r, r * 0.8, (98, 98, 94), t=0.25)
    elif var == 3:
        # Parche de pintura retocada + agujeros de tornillos viejos
        t.mezclar(17, 18, 28, 27, (126, 128, 124), 0.35)
        t.bisel(17, 18, 28, 27, 1.03, 0.97)
        for (x, y) in [(6, 6), (10, 6), (6, 24)]:
            t.pix(x, y, (40, 40, 40))
            t.pix(x + 1, y + 1, (150, 150, 146), t=0.6)
        t.rayones(9152, 3, f=0.86, largo=(3, 6), zona=(2, 18, 14, 28), angulo=0.2)
    t.manchas(9160 + var, 4, (92, 92, 88), 0.18, radio=(3, 7))
    return t


def franja_oficina(var):
    t = base_concreto(32, 32, 9200 + var, juntas=False)
    rojo = np.array([148, 30, 32])
    blanco = np.array([212, 208, 196])
    negro = np.array([30, 30, 33])
    n = fbm(32, 32, 9210 + var, base=4, octavas=2)
    for y in range(10, 22):
        for x in range(32):
            if y in (10, 11, 20, 21):
                col = rojo
            else:
                fila = 0 if y < 16 else 1
                col = blanco if ((x // 4) + fila) % 2 == 0 else negro
            k = 0.94 + 0.1 * n[y, x]
            t.c[y, x] = col * k
    t.ruido(3.5, 9220 + var, 0, 10, 31, 21)
    # Bordes de la pintura ligeramente irregulares
    rng = np.random.default_rng(9230 + var)
    for x in range(32):
        if rng.random() < 0.12:
            t.pix(x, 9, rojo * 0.9, t=0.3)
        if rng.random() < 0.12:
            t.pix(x, 22, rojo * 0.9, t=0.3)
    # Desconchones (pintura saltada) según desgaste
    chips = {0: 3, 1: 9, 2: 5, 3: 4}[var]
    for _ in range(chips):
        cx, cy = rng.uniform(0, 31), rng.uniform(10, 21)
        r = rng.uniform(0.6, 1.4)
        t.elipse(cx, cy, r * 1.3, r, (120, 120, 116), t=0.85)
    if var == 2:
        t.rayones(9240, 4, f=1.25, largo=(6, 12), zona=(0, 9, 31, 22), angulo=0.05)
    if var == 3:
        t.manchas(9241, 3, (70, 64, 52), 0.35, radio=(2, 4), zona=(0, 14, 31, 31))
    juntas_bloque(t)
    t.manchas(9250 + var, 3, (92, 92, 88), 0.15, radio=(3, 6))
    return t


def zocalo_oficina(var):
    t = base_concreto(32, 32, 9300 + var, rgb=(112, 114, 111))
    # Más sucio hacia el piso
    grad = np.linspace(1.0, 0.74, 32)[:, None] * np.ones((1, 32))
    t.mult(grad)
    t.manchas(9310 + var, 5, (70, 66, 58), 0.3, radio=(2, 5), zona=(0, 18, 31, 27))
    # Zoclo de hule negro (cove base) con brillo arriba
    t.rect(0, 27, 31, 31, (38, 38, 41))
    t.ruido(2.5, 9320 + var, 0, 27, 31, 31)
    t.mult(1.55, 0, 27, 31, 27)
    t.mult(0.8, 0, 31, 31, 31)
    rng = np.random.default_rng(9330 + var)
    for _ in range(3 + var):
        x = rng.uniform(0, 28)
        t.lineamul(x, rng.uniform(22, 26), x + rng.uniform(2, 5), rng.uniform(22, 27), 0.8)
    if var == 2:
        t.elipse(18, 29, 3, 1.4, (60, 60, 64), t=0.6)  # abolladura del zoclo
    if var == 3:
        t.manchas(9340, 4, (58, 52, 40), 0.45, radio=(1, 2.5), zona=(4, 20, 28, 27))
    return t


def piso_oficina(var):
    t = Lienzo(32, 32, (0, 0, 0))
    blanco = np.array([210, 206, 192])
    negro = np.array([33, 33, 36])
    n = fbm(32, 32, 9400 + var, base=2, octavas=4)
    n2 = fbm(32, 32, 9410 + var, base=8, octavas=2)
    for y in range(32):
        for x in range(32):
            es_blanco = ((x // 16) + (y // 16)) % 2 == 0
            if es_blanco:
                col = blanco * (0.92 + 0.1 * n[y, x]) - np.array([0, 2, 8]) * n2[y, x]
            else:
                col = negro * (0.88 + 0.28 * n2[y, x])
            t.c[y, x] = col
    t.ruido(3.0, 9420 + var)
    # Bisel de cada baldosa
    for (bx, by) in [(0, 0), (16, 0), (0, 16), (16, 16)]:
        t.bisel(bx + 1, by + 1, bx + 15, by + 15, 1.06, 0.88)
    # Junta (lechada) sucia
    for g in (0, 16):
        t.rect(g, 0, g, 31, (70, 66, 60))
        t.rect(0, g, 31, g, (70, 66, 60))
    t.ruido(4.0, 9430 + var, 0, 0, 31, 0)
    t.ruido(4.0, 9431 + var, 0, 16, 31, 16)
    # Polvo acumulado en baldosas blancas (bajo frecuencia)
    polvo = fbm(32, 32, 9440 + var, base=2, octavas=3)
    for y in range(32):
        for x in range(32):
            if ((x // 16) + (y // 16)) % 2 == 0:
                k = 1.0 - 0.10 * max(0.0, polvo[y, x] - 0.45) * 2
                t.c[y, x] *= k
    rng = np.random.default_rng(9450 + var)
    marcas = {0: 2, 1: 7, 2: 3, 3: 3, 4: 2}[var]
    for _ in range(marcas):
        # Marcas de tacón / arrastre de silla (curvas cortas oscuras)
        cx, cy = rng.uniform(2, 30), rng.uniform(2, 30)
        a0 = rng.uniform(0, math.pi * 2)
        for k in range(6):
            ang = a0 + k * 0.18
            t.pixmul(cx + math.cos(ang) * 3, cy + math.sin(ang) * 1.5, 0.72)
    if var == 2:
        # Aro de café / agua en una baldosa blanca
        for ang in np.linspace(0, 2 * math.pi, 40):
            t.pix(8 + math.cos(ang) * 3.6, 23 + math.sin(ang) * 3.0, (150, 118, 80), t=0.45)
        t.manchas(9460, 2, (160, 140, 104), 0.25, radio=(2, 3), zona=(5, 20, 12, 27))
    if var == 3:
        # Baldosa blanca rajada + esquina despostillada en la negra
        pts = [(3, 4), (6, 7), (8, 6), (11, 10), (13, 14)]
        for (a, b) in zip(pts, pts[1:]):
            t.linea(a[0], a[1], b[0], b[1], (92, 88, 80), t=0.9)
        t.elipse(30, 2, 1.8, 1.4, (80, 80, 82), t=0.9)
    if var == 4:
        # Coladera redonda de piso con óxido alrededor
        cx, cy = 24.0, 24.0
        t.manchas(9470, 3, (96, 66, 40), 0.45, radio=(4, 6), zona=(20, 20, 28, 28))
        t.elipse(cx, cy, 5.2, 5.2, (58, 60, 62))
        t.elipse(cx, cy, 4.4, 4.4, (96, 100, 104))
        for k in range(-3, 4, 2):
            t.rect(cx - 3, cy + k, cx + 3, cy + k, (22, 22, 24))
        t.elipse(cx - 1.5, cy - 1.5, 1.2, 1.2, (150, 154, 158), t=0.4)
    return t


def techo_oficina():
    t = Lienzo(32, 32, (66, 68, 70))
    n = fbm(32, 32, 9500, base=2, octavas=4)
    t.mult(0.85 + 0.25 * n)
    perfil = [1.22, 1.12, 1.0, 0.9, 0.74, 0.66, 0.74, 0.92]  # ondas de lámina (periodo 8)
    for x in range(32):
        t.mult(perfil[x % 8], x, 0, x, 31)
    t.ruido(3.0, 9501)
    oxido(t, 9502, n=5, fuerza=0.4)
    t.manchas(9503, 2, (84, 74, 58), 0.3, radio=(4, 7))  # manchas de agua
    return t


def marco_acero(tipo):
    t = base_acero(32, 32, 9600 + tipo)
    if tipo == 1:
        # Dintel con franjas de peligro amarillo/negro gastadas
        amarillo = np.array([206, 160, 38])
        negro = np.array([30, 30, 32])
        n = fbm(32, 32, 9610, base=4, octavas=2)
        for y in range(8, 24):
            for x in range(32):
                col = amarillo if ((x + y) // 4) % 2 == 0 else negro
                t.c[y, x] = col * (0.9 + 0.15 * n[y, x])
        rng = np.random.default_rng(9611)
        for _ in range(9):
            cx, cy = rng.uniform(0, 31), rng.uniform(8, 23)
            t.elipse(cx, cy, rng.uniform(0.6, 1.6), rng.uniform(0.5, 1.1), (88, 92, 96), t=0.85)
        t.mult(1.2, 0, 8, 31, 8)
        t.mult(0.7, 0, 23, 31, 23)
    elif tipo == 2:
        # Placa antiderrapante (diamantes en relieve) para alféizar / umbral
        for y in range(2, 30, 4):
            for x in range(2 + (y // 4 % 2) * 2, 30, 4):
                t.pix(x, y, t.c[y, x] * 1.3)
                t.pix(x + 1, y + 1, t.c[y, x] * 1.25)
                t.pix(x + 1, y + 2, t.c[y, x] * 0.7)
    t.bisel(0, 0, 31, 31, 1.22, 0.6, grosor=1)
    t.bisel(1, 1, 30, 30, 1.08, 0.82, grosor=1)
    for (x, y) in [(3, 3), (15, 3), (27, 3), (3, 27), (15, 27), (27, 27)]:
        t.remache(x, y, grande=True)
    t.rayones(9620 + tipo, 5, f=1.22, largo=(3, 7))
    oxido(t, 9630 + tipo, n=4, zona=(0, 24, 31, 31), fuerza=0.45)
    return t


def vidrio_oficina():
    t = Lienzo(32, 32, (150, 174, 180), a=40)
    n = fbm(32, 32, 9700, base=2, octavas=3)
    t.a[:] = 34 + 22 * n
    # Malla de alambre de vidrio de seguridad
    for g in range(3, 32, 8):
        for k in range(32):
            t.pix(g, k, (58, 62, 64), a=135)
            t.pix(k, g, (58, 62, 64), a=135)
    # Huellas y polvo
    rng = np.random.default_rng(9701)
    for _ in range(5):
        cx, cy = rng.uniform(4, 28), rng.uniform(4, 28)
        for y in range(int(cy - 2), int(cy + 3)):
            for x in range(int(cx - 2), int(cx + 3)):
                if 0 <= x < 32 and 0 <= y < 32 and (x - cx) ** 2 + (y - cy) ** 2 < 5:
                    t.a[y, x] = min(255, t.a[y, x] + 16)
                    t.c[y, x] = t.c[y, x] * 0.8 + np.array([200, 210, 210]) * 0.2
    t.a[28:32, :] += 18
    # Reflejo diagonal suave
    for k in range(-2, 3):
        t.linea(4 + k, 14, 14 + k, 4, (230, 244, 248), t=0.6, a=70 - abs(k) * 15)
    return t


# ─────────────────────────────────────────────────────────────
# Partículas
# ─────────────────────────────────────────────────────────────

def particula_suave(tam=8):
    t = Lienzo(tam, tam, (255, 255, 255), a=0)
    c = (tam - 1) / 2
    for y in range(tam):
        for x in range(tam):
            d = math.hypot(x - c, y - c) / (tam / 2)
            t.a[y, x] = 255 * max(0.0, 1 - d) ** 1.8
    return t


def particula_chispa(tam=8):
    t = Lienzo(tam, tam, (255, 255, 255), a=0)
    c = (tam - 1) / 2
    for y in range(tam):
        for x in range(tam):
            d = math.hypot(x - c, y - c) / (tam / 2)
            t.a[y, x] = 255 * max(0.0, 1 - d) ** 1.1
    t.a[int(c), :] = np.maximum(t.a[int(c), :], 150)
    t.a[:, int(c)] = np.maximum(t.a[:, int(c)], 150)
    return t


def particula_gota(tam=8):
    t = Lienzo(tam, tam, (210, 230, 240), a=0)
    for y in range(tam):
        for x in range(tam):
            dx = (x - 3.5) / 2.2
            dy = (y - 4.6) / 2.6
            if dy < 0:
                dx = dx / max(0.25, 1 + dy * 0.7)
            if dx * dx + dy * dy <= 1:
                t.a[y, x] = 210
    t.pix(3, 4, (255, 255, 255), a=255)
    return t
