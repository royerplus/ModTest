"""Painter and UV islands for the four 128 px Bedrock character atlases."""

from math import atan2, cos, exp, hypot, sin
from random import Random

from PIL import Image, ImageDraw


# UV rectangles are deliberately shared by like surfaces. A cast-metal rod can
# use a narrow lengthwise sample without stretching a picture of a joint.
REGIONS = {
    "fur": (0, 0, 48, 32), "fur_dark": (48, 0, 32, 32),
    "fur_light": (80, 0, 24, 32), "muzzle": (104, 0, 24, 32),
    "belly": (0, 32, 32, 32), "bib_print": (32, 32, 48, 32),
    "inner_ear": (80, 32, 16, 32), "eye": (96, 32, 16, 16),
    "iris": (112, 32, 16, 16), "teeth": (96, 48, 16, 16),
    "mouth": (112, 48, 16, 16),
}
SMALL = (
    "socket", "black", "hat", "rubber", "steel", "chrome", "joint", "brass",
    "wire", "nose", "bib", "red", "orange", "pink", "pants", "wood",
    "cream", "mesh", "guitar", "candle", "flame", "cloth", "gold", "claw",
    "patch", "grille", "seam", "glint", "suit_panel", "suit_back", "denim_panel",
)
REGIONS.update({name: ((i % 8) * 16, 64 + (i // 8) * 16, 16, 16)
                for i, name in enumerate(SMALL)})

# Main fleece, worn trim, muzzle, inner ear, iris. Muted stage colours keep the
# glass eyes and bright accessories legible under the office lights.
SUITS = {
    "freddy": ("805035", "B58354", "C79565", "8C5C49", "83BCDB"),
    "bonnie": ("615888", "998DAC", "A89ABA", "917793", "BA4B6E"),
    "chica":  ("CC9C35", "E2B85A", "DC8536", "B07A37", "BC60B1"),
    "foxy":   ("994B3A", "B5654B", "B87A58", "78463D", "DAA23D"),
}
# Color del brillo del ojo (se dibuja sin iluminación: a la luz parece un reflejo, a oscuras brilla).
# Tonos pálidos para que de día no parezcan ojos de demonio.
GLOW = {"freddy": "EAF2FF", "bonnie": "FFD9E0", "chica": "FFF3DC", "foxy": "FFE3A6"}
COLOURS = {
    "socket":"201B21", "black":"242029", "hat":"262731", "rubber":"38333B",
    "steel":"67757B", "chrome":"A3ACAC", "joint":"3D444C", "brass":"92754B",
    "wire":"603730", "nose":"27212A", "bib":"E7E0CC", "red":"BF3641",
    "orange":"D38436", "pink":"D97996", "pants":"654738", "wood":"714738",
    "cream":"F5E5CA", "mesh":"8697A1", "guitar":"BB3245", "candle":"E8BCA8",
    "flame":"FFCD59", "cloth":"C0AE9D", "gold":"DDB052", "claw":"C9BB9E",
    "patch":"292530", "grille":"697881", "seam":"5B473F", "glint":"E7F8FF",
    "teeth":"D4C9AE", "mouth":"271E25",
}


def rgb(code):
    return tuple(bytes.fromhex(code))


def shade(base, level):
    return tuple(max(0, min(255, round(c + level * influence)))
                 for c, influence in zip(base, (1.0, .93, .86)))


def fabric(size, base, rng, distressed=False):
    w, h = size
    cloud = Image.new("L", (6, 6))
    cloud.putdata([rng.randrange(24, 232) for _ in range(36)])
    cloud = cloud.resize(size, Image.Resampling.BICUBIC)
    tile = Image.new("RGB", size)
    for y in range(h):
        for x in range(w):
            lay = sin(y*.32) + sin(x*.21)
            nap = 4.3*sin(x*1.73+y*1.4+lay) + rng.uniform(-4,4)
            wear = (cloud.getpixel((x, y))-128) * (.22 if distressed else .14)
            tile.putpixel((x, y), shade(base, nap + wear + 10*(.5-y/h)))
    ink = ImageDraw.Draw(tile)
    for _ in range(w*h//29):
        x, y = rng.randrange(w), rng.randrange(h)
        col = shade(tile.getpixel((x,y)), rng.choice((-12,-7,8,12)))
        ink.line((x, y, x+1, y+rng.choice((0,1))), fill=col)
    if distressed:
        for _ in range(2):
            x, y = rng.randrange(w), rng.randrange(h)
            ink.line((x,y,x+2,y+2,x+2,y+4), fill=shade(base,-24))
            ink.point((x+1,y+2), fill=shade(base,14))
    return tile


def hardware(name, base, rng):
    tile = Image.new("RGB",(16,16))
    metal = name in {"steel","joint","brass","chrome","gold","claw","grille","mesh"}
    for y in range(16):
        for x in range(16):
            t = x - .24*y
            if metal:
                # A soft dark band beside a hard cool highlight reads as a
                # turned cylinder even on one-texel-wide piston shafts.
                gradient = 45*exp(-((t-5)/1.5)**2) - 27*exp(-((t-9)/2.8)**2)
                value = gradient + 6*cos(y*2.5) + rng.uniform(-4,4)
            else:
                value = 5*sin(t*.45) + (7-y)*.85 + rng.uniform(-3,3)
            if name in {"mesh","grille"}:
                value += 24 if (x+y)%4 == 0 else -30 if (x-y)%4 < 2 else -2
            if name in {"rubber","pants","bib","patch","hat","cloth"}:
                value += 2.8*((x%2) - (y%2))
            if name == "wood":
                value += 7*cos(x*1.9+sin(y*.33))
            if name == "candle" and (x+y//2)%8 < 3:
                tile.putpixel((x,y), shade((202,100,128),value))
            else:
                tile.putpixel((x,y),shade(base,value))
    return tile


def shell_panel(base, rng, back=False, trousers=False):
    """Light rolls off the padded sides; the repair seam sits at the back."""
    tile = fabric((16,16), base, rng, distressed=trousers)
    for y in range(16):
        for x in range(16):
            rim = (abs((x-6.5)/9)**1.65)*16 + (y/16)**4*5
            wear = 3.4*cos(x*2.8+.4*y) if trousers else 0
            tile.putpixel((x,y),shade(tile.getpixel((x,y)),7-rim+wear))
    if back:
        ink = ImageDraw.Draw(tile)
        for y in range(16):
            x = 11 + int(y>8)
            ink.point((x,y),fill=shade(base,-16))
            if y%4==1:
                ink.line((x-1,y,x+1,y+1),fill=shade(base,15))
    return tile


def lens(iris, only_iris):
    """Ojo de vidrio de mascota: esclerótica limpia, iris grande y pupila ancha y fija."""
    tile = Image.new("RGB", (16,16))
    for y in range(16):
        for x in range(16):
            dx, dy = x-7.5, y-7.5
            dist = hypot(dx,dy)
            radius = 7.45 if only_iris else 5.15
            # A smoked corneal rim and the shadow of the upper lid recede
            # around a broad fixed pupil. Only one fleck catches the stage lamp.
            lid = max(0, 4.8-y)*5.2
            col = shade((207,202,179), 13 - 3.9*dist - lid)
            if dist > 7.4:
                col = shade((56,50,50), -4*(dist-7.4))
            if dist <= radius+.52:
                col = (37,32,40)
            if dist < radius:
                spoke = 8*cos(atan2(dy,dx)*17)
                col = shade(iris, spoke + 2.9*dy - lid - 23*(dist/radius)**4)
            if dist < radius*.66:
                col = (12,14,18)
            tile.putpixel((x,y),col)
    brush = ImageDraw.Draw(tile)
    brush.line((5,5,6,5),fill=(232,235,221))
    brush.point((5,6),fill=(149,162,161))
    return tile


# Regiones de tela que reciben el desgaste de traje viejo
GRIME = ("fur", "fur_dark", "fur_light", "muzzle", "belly", "bib_print", "inner_ear",
         "suit_panel", "suit_back", "denim_panel")


def grime(atlas, rng, cid):
    """Desgaste leve de traje viejo: alguna mancha suave, motas y un poco de suciedad hacia abajo.
    Solo Foxy (fuera de servicio) tiene rasgaduras con cables a la vista."""
    px = atlas.load()
    alambre = rgb(COLOURS["wire"])
    for name in GRIME:
        x0, y0, w, h = REGIONS[name]
        for _ in range(max(1, w*h//600)):
            cx, cy, r = rng.uniform(x0, x0+w), rng.uniform(y0, y0+h), rng.uniform(1.4, 3.2)
            fuerza = rng.uniform(.10, .22)
            for yy in range(int(cy-r)-1, int(cy+r)+2):
                for xx in range(int(cx-r)-1, int(cx+r)+2):
                    if x0 <= xx < x0+w and y0 <= yy < y0+h:
                        d = hypot(xx+.5-cx, (yy+.5-cy)*1.3)/r
                        if d < 1:
                            k = 1 - fuerza*(1-d)**1.4
                            c = px[xx, yy]
                            px[xx, yy] = (int(c[0]*k), int(c[1]*k*.98), int(c[2]*k*.95))
        for _ in range(w*h//48):
            xx, yy = x0 + rng.randrange(w), y0 + rng.randrange(h)
            c = px[xx, yy]
            k = rng.uniform(.86, .95)
            px[xx, yy] = (int(c[0]*k), int(c[1]*k), int(c[2]*k))
        for yy in range(h):
            k = 1 - .07*(yy/h)**2
            for xx in range(w):
                c = px[x0+xx, y0+yy]
                px[x0+xx, y0+yy] = (int(c[0]*k), int(c[1]*k), int(c[2]*k))
        if cid == "foxy" and name in ("fur", "fur_dark", "suit_panel", "belly", "denim_panel"):
            for _ in range(max(1, w*h//500)):
                sx, sy = x0 + rng.randrange(1, w-4), y0 + rng.randrange(1, h-3)
                largo = rng.randrange(2, 5)
                for i in range(largo):
                    px[sx+i, sy + (i//2)] = (18, 14, 15)
                    if sy+1+(i//2) < y0+h:
                        c = px[sx+i, sy+1+(i//2)]
                        px[sx+i, sy+1+(i//2)] = (int(c[0]*.7), int(c[1]*.7), int(c[2]*.7))
                px[sx+largo//2, sy+largo//4] = alambre


GLYPHS = {
    "L": ("100","100","100","100","111"), "E": ("111","100","110","100","111"),
    "T": ("111","010","010","010","010"), "'": ("1","1","0","0","0"),
    "S": ("111","100","111","001","111"), "A": ("010","101","111","101","101"),
    "!": ("1","1","1","0","1"),
}


def bib_print(rng):
    tile = fabric((48,32), (242,236,219), rng)
    brush = ImageDraw.Draw(tile)
    brush.rounded_rectangle((0,0,47,31),radius=5,outline=(166,150,148))
    confetti = ((207,71,103),(85,155,166),(128,101,170),(230,156,51))
    for x,y,i in [(4,5,0),(39,3,1),(43,8,2),(4,14,3),(35,14,0),
                  (7,28,2),(41,27,1),(3,24,1),(22,29,3),(43,18,0),(9,2,3)]:
        brush.line((x,y,x+1,y-1),fill=confetti[i],width=2)
    for line, top in [("LET'S",4),("EAT!!!",17)]:
        glyphs = [GLYPHS[c] for c in line]
        x = (48-sum(2*len(g[0])+2 for g in glyphs)+2)//2
        pixels = set()
        for glyph in glyphs:
            for yy,row in enumerate(glyph):
                for xx,bit in enumerate(row):
                    if bit == "1":
                        pixels.update((x+2*xx+i,top+2*yy+j) for i in (0,1) for j in (0,1))
            x += 2*len(glyph[0])+2
        for x,y in pixels:
            brush.rectangle((x-1,y-1,x+1,y+1), fill=(93,47,94))
        for x,y in pixels:
            brush.point((x,y), fill=(255,201,68) if y < top+7 else (244,166,57))
    return tile


def chest_inlay(fur, belly, rng):
    """Continuous sewn belly across the front bands of the barrel-shaped suit."""
    tile = fabric((48,32),fur,rng)
    nap = fabric(tile.size,belly,rng)
    for y in range(32):
        for x in range(48):
            r = hypot((x-23.5)/18.5,(y-17.6)/14.7)
            if r <= 1:
                light = 6 - 10*r*r - max(0,y-23)*1.15
                if r>.93:
                    light -= 10 if (x+y)%5 else 0
                tile.putpixel((x,y),shade(nap.getpixel((x,y)),light))
    return tile


def paint_atlas(cid):
    rng = Random(1993 + list(SUITS).index(cid))
    fur, light, muzzle, inner, iris = map(rgb, SUITS[cid])
    fleece = {"fur":fur, "fur_dark":shade(fur,-24), "fur_light":light,
              "muzzle":muzzle, "belly":light, "inner_ear":inner}
    atlas = Image.new("RGB",(128,128),shade(fur,-32))
    for name,(x,y,w,h) in REGIONS.items():
        if name in fleece:
            tile = fabric((w,h),fleece[name],rng,distressed=cid=="foxy")
        elif name in ("eye","iris"):
            tile = lens(iris, name=="iris")
        elif name=="bib_print":
            tile = bib_print(rng) if cid=="chica" else chest_inlay(fur,light,rng)
        elif name in ("suit_panel", "suit_back", "denim_panel"):
            tile = shell_panel(rgb(COLOURS["pants"]) if name=="denim_panel" else fur,
                               rng, back=name=="suit_back", trousers=name=="denim_panel")
        elif name == "glint":
            tile = Image.new("RGB", (w, h), rgb(GLOW[cid]))
        else:
            tile = hardware(name,rgb(COLOURS[name]),rng)
        atlas.paste(tile,(x,y))
    grime(atlas, Random(4040 + list(SUITS).index(cid)), cid)
    return atlas
