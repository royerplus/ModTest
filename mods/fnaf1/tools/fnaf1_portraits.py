"""Mascot heads and stage props in Bedrock model space. North (-Z) faces the audience."""

from math import atan2, cos, degrees, hypot, radians, sin


def oval(m, bone, center, size, material):
    """A muzzle, disc or chin with a stepped oval outline in front view."""
    x, y, z = center
    w, h, d = size
    m.box(bone, center, (w, h * .54, d), material)
    for sign in (-1, 1):
        m.box(bone, (x, y + sign * h * .385, z + d * .04),
              (w * .78, h * .23, d * .88), material)


def strip(m, bone, start, end, width, depth, material, z, end_z=None):
    """A bar between endpoints. Bedrock positive roll tips local Y toward +X."""
    x1, y1 = start
    x2, y2 = end
    end_z = z if end_z is None else end_z
    dz = end_z - z
    span = hypot(x2 - x1, y2 - y1)
    center = ((x1 + x2) / 2, (y1 + y2) / 2, (z + end_z) / 2)
    pitch = -degrees(atan2(dz, span))
    roll = degrees(atan2(x2 - x1, y2 - y1))
    m.box(bone, center, (width, hypot(span, dz), depth), material,
          rot=(pitch, 0, roll), pivot=center)


# Center on the left side, dimensions and yaw of the panel between socket and nape.
# Mirror it on the right. Foxy's torn shell has its own construction below.
TEMPLE_PANELS = {
    "freddy": ((3.90, 33.96, -1.86), (.81, 2.43, 4.03), 22.7),
    "bonnie": ((3.56, 34.00, -1.84), (.75, 2.36, 3.77), 15.4),
    "chica":  ((3.77, 34.08, -1.88), (.79, 2.27, 3.92), 20.5),
}


def skull(m, cid):
    # The nape stops behind the orbits. A forward brow shelf roofs two real
    # openings between the temples and nose bridge, so the lens has depth in profile.
    width, depth, brow_width, crown_width = {
        "freddy": (10.38, 7.66, 9.64, 6.75),
        "bonnie": (9.12, 7.42, 8.52, 6.45),
        "chica":  (9.94, 7.83, 9.08, 6.70),
        "foxy":   (8.20, 7.12, 7.48, 5.78),
    }[cid]
    m.faceted("head", (0,33.67,1.12), (width*.97,4.10,depth*.68), "fur", corner=.25)
    m.faceted("head", (0,35.63,.16), (brow_width,1.10,depth), "fur", corner=.24)
    m.faceted("head", (0,36.38,.47), (brow_width*.88,.80,depth*.89), "fur", corner=.27)
    m.faceted("head", (0,36.86,.64), (crown_width,.37,depth*.70), "fur", corner=.28)
    m.faceted("head", (0,31.47,1.13), (width*.79,1.17,depth*.72), "fur_dark")
    m.box("head", (0,33.85,-2.60), (1.16,2.89,2.44), "fur")
    for side in (-1,1):
        x = side*(width*.45)
        if cid=="foxy" and side==1:
            # Tear in the left temple. The upper shell and cheek sill remain
            # separate, exposing a diagonal actuator and two mountings in the gap.
            m.box("head", (x,35.05,-1.35), (1.11,.59,2.68), "fur",
                  rot=(0,-14,12))
            m.box("head", (x,32.42,-1.46), (.89,.67,2.68), "fur_dark",
                  rot=(0,-15,-11))
            strip(m,"head",(x-.26,32.68),(x+.13,34.82),.33,.50,"steel",-1.49,-2.01)
            for y in (32.85,34.68):
                m.box("head",(x+.05,y,-1.99),(.62,.35,.48),"brass")
        elif cid in TEMPLE_PANELS:
            (cx, cy, cz), size, yaw = TEMPLE_PANELS[cid]
            m.box("head", (side*cx,cy,cz), size, "fur", rot=(3.5,side*yaw,0))
        else:
            m.box("head", (x,33.94,-1.51), (1.22,2.68,3.54), "fur",
                  rot=(0,-side*18,side*4))


# v9.3: expresión neutra de mascota, sin ceño humano. Párpado superior recto (el oso a media asta, el
# pollo con el ojo bien abierto), párpado inferior fino y bajo, y cejas rectas apoyadas en el borde de
# la cuenca, separadas del párpado. Lo inquietante es la mirada fija y el tamaño, no un gesto de enojo.
# Valores: (altura del párpado, caída hacia afuera en grados, ceja (material, grosor) o None).
EYES = {
    "freddy": (.64, 1, ("black", .54)),
    "bonnie": (.70, 1, None),
    "chica":  (.82, 2, ("black", .42)),
    "foxy":   (.70, 1, ("fur_dark", .54)),
}


def sockets(m, cid, spacing, eye_y, face_z):
    # v10 (expresiones): cada ojo tiene sus propios huesos animables, lid_l/lid_r (párpado: parpadea o se
    # abre de golpe), brow_l/brow_r (ceja: se levanta) y eye_glint_l/eye_glint_r (brillo: se agranda). Los
    # brillos se separan en otra geometría que se dibuja sin iluminación.
    lid_y, lid_roll, brow = EYES[cid]
    for side in (-1, 1):
        lado = "l" if side == 1 else "r"
        x = side * spacing
        # A dark gasket behind the lens and cheeks on different depth planes.
        # The crown and socket sides keep the projected eye aperture oval.
        socket_h = 2.26 if cid=="bonnie" else 2.57
        oval(m,"head",(x,eye_y,face_z+.48), (3.03,socket_h,1.58), "socket")
        if cid == "foxy" and side == -1:
            # The little brass fastener is revealed when the patch lifts.
            m.box("head", (x, eye_y, face_z - .29), (1.01, 1.00, .31), "joint")
            m.box("head", (x, eye_y, face_z - .48), (.53, .48, .17), "brass")
            continue
        m.box("head", (x,eye_y,face_z-.10), (2.10,1.92,.84), "joint", front="eye")
        # Un párpado del conejo cuelga apenas más que el otro. El pivote va en el borde de arriba: al
        # escalarlo en Y baja como una persiana (parpadeo) o se encoge y deja el ojo muy abierto.
        ly = lid_y + (.09*side if cid == "bonnie" else 0)
        lid = f"lid_{lado}"
        m.bone(lid, "head", (x, eye_y + ly + .20, face_z - .44))
        m.box(lid,(x,eye_y+ly,face_z-.44), (2.36,.40,.82), "fur",
              rot=(-11,0,side*lid_roll))
        m.box("head",(x,eye_y-.85,face_z-.42), (1.91,.24,.59), "fur_dark",
              rot=(9,0,0))
        m.box("head",(x+side*1.20,eye_y-.04,face_z-.16), (.41,1.43,1.02), "fur_dark",
              rot=(0,-side*17,-side*6))
        # Brillo del ojo, arriba a un lado como un reflejo: a la luz se ve como un ojo de vidrio
        # normal y en la oscuridad es lo único que brilla. Su hueso escala desde el centro del brillo.
        glint = (x - .16, eye_y + .17, face_z - .55)
        m.bone(f"eye_glint_{lado}", "head", glint)
        m.box(f"eye_glint_{lado}", glint, (.30, .30, .065), "glint")
        if brow:
            # Ceja recta (sin inclinación hacia el hocico): no frunce el ceño.
            mat, alto = brow
            centro = (x, eye_y + 1.18, face_z - .36)
            m.bone(f"brow_{lado}", "head", centro)
            m.box(f"brow_{lado}", centro, (2.74, alto, 1.03), mat, rot=(-7, -side*5, 0), pivot=centro)


def jaw_hinge(m, half_width):
    m.bone("jaw", "head", (0, 30.15, .40))
    m.box("head", (0, 30.15, .40), (half_width * 2 + .50, .98, .98), "steel")
    # Set the throat back behind the two dental arches. Its air gap and dark
    # bellows remain visible when the lower shell swings away in a close-up.
    m.faceted("head", (0,30.43,-.57), (3.46,2.55,2.26), "mouth")
    m.box("head",(0,30.34,-1.79), (1.93,1.73,.33), "joint", front="grille")
    for y in (29.92,30.50):
        m.box("head",(0,y,-1.99),(1.75,.15,.27),"steel")
    for side in (-1, 1):
        m.box("jaw", (side * half_width, 30.13, .39), (.65, 1.37, 1.29), "joint")
        m.box("jaw", (side * (half_width + .37), 30.16, .40), (.28, .66, .62), "chrome")
        m.box("jaw", (side * (half_width - .30), 29.77, -1.40), (.59, .76, 3.47), "steel")


def tooth_row(m, bone, xs, y, z, size, material):
    for x in xs:
        m.box(bone, (x, y, z), size, material)


def mammal_mouth(m, cid):
    bear = cid == "freddy"
    width = 8.44 if bear else 7.34
    jaw_hinge(m,3.76 if bear else 3.32)
    chin = "fur_light" if bear else "muzzle"
    m.faceted("jaw",(0,29.34,-2.56),(width,1.58,6.05),"fur_dark",corner=.23)
    m.faceted("jaw",(0,29.35,-4.36),(width-.59,1.17,3.76),chin,corner=.23)
    m.faceted("jaw",(0,28.68,-3.98),(width-1.79,.49,3.45),chin,corner=.29)
    m.faceted("jaw",(0,30.03,-3.81),(width-1.20,.41,4.40),"mouth",corner=.24)
    # v9.3: dientes parejos de mascota (esmalte en el oso, metal en el conejo), sin colmillos largos.
    enamel = "teeth" if bear else "chrome"
    tooth_row(m,"jaw",(-2.16,-.73,.73,2.16),30.51,-5.49,(.90,.60,.58),enamel)
    for side in (-1, 1):
        m.box("jaw",(side*2.92,30.53,-4.07),(.68,.66,.78),enamel,rot=(0,side*17,0))
        m.box("head",(side*2.84,31.05,-4.14),(.68,.68,.70),"steel",rot=(0,side*17,0))
        # Rounded jowls form the outer mask. Bunched whisker pads extend
        # forward independently; the central groove stays visible beneath the nose.
        cheek_x = 4.11 if bear else 3.71
        m.faceted("head",(side*cheek_x,32.03,-1.87),
                  (2.78 if bear else 2.56,1.82,4.82),"fur",corner=.27)
        m.box("head",(side*(cheek_x+.06),32.94,-2.22),(2.03,.88,3.66),"fur",
              rot=(5,side*11,-side*14))
        m.box("head",(side*(cheek_x-.08),31.13,-2.06),(1.94,.67,3.70),"fur_dark",
              rot=(-5,side*12,side*11))
        x = side*(1.79 if bear else 1.75)
        w = 3.65 if bear else 3.44
        front_z = -6.68 if bear else -6.45
        mid_z = front_z + 1.58
        m.faceted("head",(x,32.03,mid_z),(w,1.30,3.16),"muzzle",corner=.20)
        m.faceted("head",(x-side*.04,32.88,mid_z+.23),(w*.82,.46,2.74),"muzzle")
        m.faceted("head",(x,31.27,mid_z+.12),(w*.84,.44,2.65),"muzzle")
        for dx,dy in ((-.34,.14),(.34,.17),(.06,-.29)):
            m.box("head",(x+side*dx,32.03+dy,front_z-.015),(.24,.19,.10),"fur_dark")
        if not bear:
            for height, rise in ((31.99, .26), (31.71, -.03)):
                strip(m, "head", (side * 2.71, height), (side * 3.84, height + rise),
                      .14, .13, "fur_dark", front_z-.06, -5.75)
    tooth_row(m,"head",(-1.48,0,1.48),30.98,-5.68,(.91,.65,.67),
              "teeth" if bear else "steel")
    nose_w = 2.44 if bear else 2.14
    nose_z = -6.37 if bear else -6.10
    m.faceted("head",(0,33.00,nose_z),(nose_w,.74,1.27),"nose",corner=.26)
    m.faceted("head",(0,32.57,nose_z-.05),(nose_w*.60,.32,.96),"nose")


def bear(m):
    skull(m,"freddy")
    sockets(m, "freddy", 2.00, 34.10, -3.69)
    mammal_mouth(m, "freddy")
    for side, label in ((-1, "r"), (1, "l")):
        bone = "ear_" + label
        m.bone(bone, "head", (side * 3.71, 35.82, .43))
        strip(m, bone, (side * 3.70, 35.70), (side * 4.48, 37.40), .97, 1.30, "joint", .43)
        oval(m, bone, (side * 4.66, 37.93, .43), (3.15, 3.43, 1.76), "fur")
        oval(m, bone, (side * 4.66, 37.91, -.38), (2.02, 2.13, .54), "inner_ear")
    m.faceted("head",(0,37.20,.04),(6.75,.56,5.82),"hat",corner=.29)
    m.faceted("head",(0,38.57,.09),(4.69,2.52,4.48),"hat",corner=.29)
    m.faceted("head",(0,37.81,.09),(4.81,.58,4.61),"rubber",corner=.29)
    m.faceted("head",(0,39.99,.09),(4.91,.48,4.58),"hat",corner=.29)

    m.bone("microphone", "hand_r", (-7, 15.0, -1))
    m.roundbox("microphone", (-7, 15.13, -1.08), (.92, 3.64, .99), "black")
    m.box("microphone", (-7, 13.32, -1.08), (.71, .34, .78), "chrome")
    m.roundbox("microphone", (-7, 16.84, -1.08), (1.18, .40, 1.22), "chrome")
    oval(m, "microphone", (-7, 17.87, -1.08), (2.01, 2.09, 1.98), "mesh")
    m.roundbox("microphone", (-7, 17.59, -1.08), (2.09, .22, 2.04), "rubber")


def rabbit(m):
    skull(m,"bonnie")
    sockets(m, "bonnie", 1.90, 34.07, -3.57)
    mammal_mouth(m, "bonnie")
    for side, label in ((-1, "r"), (1, "l")):
        ear = "ear_" + label
        tip = "ear_tip_" + label
        x0, x1 = side * 2.06, side * (2.50 if side == 1 else 2.84)
        x2 = 2.14 if side == 1 else -4.24
        tip_top = 44.86 if side == 1 else 44.05
        tip_z = .48 if side == 1 else -.14
        m.bone(ear, "head", (x0, 36.26, .41))
        strip(m, ear, (x0, 36.29), (x1, 40.63), 1.98, 1.81, "fur", .36)
        strip(m, ear, (x0 + side * .12, 37.04), (x1, 40.30), .95, .31, "inner_ear", -.50)
        m.box(ear, (x1, 40.85, .34), (1.40, .73, 1.40), "joint")
        m.bone(tip, ear, (x1, 40.83, .34))
        strip(m,tip,(x1,41.09),(x2,tip_top),2.19,1.78,"fur",.30,tip_z)
        strip(m,tip,(x1,41.25),(x2,tip_top-.24),1.13,.31,"inner_ear",-.55,tip_z-.85)
        m.faceted(tip,(x2,tip_top+.19,tip_z),(1.64,.56,1.54),"fur")
    guitar(m)


def guitar(m):
    # Local X follows the strings; local Y runs across the two wings of the V.
    bone = "guitar"
    m.bone(bone, "torso", (-2.80, 18.70, -5.70))
    angle = radians(22.15)
    c, s = cos(angle), sin(angle)

    def point(u, v):
        return -2.80 + u * c - v * s, 18.70 + u * s + v * c

    def panel(u, v, z, length, width, thick, mat):
        x, y = point(u, v)
        center = (x, y, z)
        m.box(bone, center, (length, width, thick), mat, rot=(0, 0, -22.15), pivot=center)

    def bar(u1, v1, u2, v2, z, width, depth, mat):
        strip(m, bone, point(u1, v1), point(u2, v2), width, depth, mat, z)

    strap = [(3.89, 25.93, 1.02), (3.71, 26.37, -.88), (3.11, 25.67, -2.97),
             (1.13, 23.15, -3.64), (-2.51, 19.50, -5.05)]
    for a, b in zip(strap, strap[1:]):
        strip(m, bone, a[:2], b[:2], .69, .20, "patch", a[2], b[2])
    # Two swept wings with narrowing tips enclose an actual open V.
    panel(.61, 0, -5.26, 4.12, 3.12, 1.04, "guitar")
    panel(-1.01, 0, -5.28, 1.90, 4.06, 1.07, "guitar")
    for side in (-1, 1):
        bar(1.56, side * .64, -3.38, side * 2.14, -5.30, 2.22, 1.05, "guitar")
        bar(-2.76, side * 1.96, -5.55, side * 3.18, -5.31, 1.81, 1.00, "guitar")
        bar(-4.98, side * 2.99, -6.36, side * 3.69, -5.32, 1.02, .91, "guitar")
        bar(.65, side * .73, -4.51, side * 2.70, -5.85, .47, .15, "cream")
    panel(.03, 0, -5.84, 2.34, 2.05, .13, "cream")
    panel(5.71, 0, -5.43, 8.80, 1.09, .69, "wood")
    panel(5.83, 0, -5.79, 8.64, .98, .11, "black")
    for u in (2.12, 2.69, 3.31, 3.97, 4.67, 5.40, 6.19, 7.04, 7.96, 8.94, 9.98):
        panel(u, 0, -5.865, .077, .95, .044, "chrome")
    panel(11.15, .12, -5.50, 2.53, 1.30, .67, "guitar")
    for u, side in ((10.36, -1), (10.71, 1), (11.05, -1), (11.43, 1), (11.76, -1), (12.14, 1)):
        panel(u, .12 + side * .86, -5.49, .29, .50, .34, "chrome")
    panel(-.82, 0, -5.94, .36, 1.30, .22, "chrome")
    panel(.36, 0, -5.94, .31, 1.39, .19, "black")
    panel(1.42, 0, -5.90, .35, 1.31, .20, "chrome")
    # Parallel strings sit proud of the frets and terminate at the bridge.
    for v in (-.31, -.19, -.065, .065, .19, .31):
        panel(4.65, v, -6.055, 10.95, .054, .049, "chrome")
    for u, v in ((-1.61, -1.47), (-2.38, -1.76)):
        panel(u, v, -5.85, .39, .39, .23, "brass")


def chicken(m):
    skull(m,"chica")
    sockets(m, "chica", 1.95, 34.12, -3.67)
    jaw_hinge(m, 3.39)
    for side in (-1, 1):
        m.faceted("head",(side*3.72,32.48,-1.70),(2.68,2.21,4.62),"fur",corner=.30)
        m.box("head",(side*3.70,31.43,-1.78),(1.80,1.03,3.29),"fur",
              rot=(-11,-side*13,side*19))
    # The two bill shells have different profiles. The vaulted upper ridge
    # runs into a rolled, downturned lip; the thin lower bill fits beneath it.
    m.faceted("head",(0,32.00,-3.75),(7.65,1.42,4.05),"orange",corner=.24)
    m.faceted("head",(0,32.68,-3.82),(5.69,.62,3.29),"orange",corner=.27)
    m.faceted("head",(0,31.97,-5.44),(6.76,.99,2.66),"orange",corner=.26)
    m.faceted("head",(0,31.70,-6.48),(5.06,.77,1.55),"orange",corner=.29)
    m.faceted("head",(0,31.35,-6.90),(3.42,.39,.95),"orange",corner=.28)
    for side in (-1,1):
        m.box("head",(side*1.32,33.002,-4.59),(.73,.11,.36),"mouth",
              rot=(0,side*14,0))
    m.faceted("jaw",(0,29.50,-3.05),(7.06,1.04,5.41),"orange",corner=.27)
    m.faceted("jaw",(0,29.50,-5.48),(5.55,.75,2.68),"orange",corner=.29)
    m.faceted("jaw",(0,29.63,-6.37),(3.79,.45,1.31),"orange",corner=.30)
    m.faceted("jaw",(0,30.02,-4.26),(5.70,.31,4.26),"mouth",corner=.26)
    tooth_row(m,"jaw",(-1.76,0,1.76),30.44,-5.72,(.64,.57,.57),"chrome")
    tooth_row(m,"head",(-1.10,1.10),30.98,-5.86,(.70,.70,.64),"teeth")
    for side in (-1, 1):
        m.box("head",(side*2.62,31.00,-4.35),(.61,.67,.72),"chrome",
              rot=(0,side*14,0))
        m.box("jaw",(side*2.52,30.40,-4.15),(.65,.52,.70),"chrome")
    # A second, narrower endoskeleton jaw emerges from behind the beak when
    # it opens. Its lower dental rail moves with the hinge; the upper stays put.
    m.faceted("jaw",(0,30.18,-2.74),(3.42,.39,1.24),"joint")
    m.faceted("head",(0,31.48,-2.91),(3.28,.42,1.26),"joint")
    tooth_row(m,"jaw",(-1.17,0,1.17),30.71,-3.14,(.49,.65,.44),"steel")
    tooth_row(m,"head",(-.62,.62),31.04,-3.23,(.50,.64,.47),"chrome")
    m.bone("crest", "head", (0, 36.63, .35))
    for x, top_x, top_y, z in ((-.79, -2.28, 39.11, .66),
                               (.05, .17, 40.06, .41), (.71, 2.14, 39.38, .15)):
        strip(m, "crest", (x, 36.47), (top_x, top_y), 1.10, 1.04, "fur", z)
        m.box("crest", (top_x, top_y + .2, z), (.66, .63, .72), "fur_light")
    cupcake(m)


def cupcake(m):
    m.bone("tray", "hand_l", (7, 15.1, -1))
    cx, cz = 7.50, -2.80
    m.roundbox("tray", (cx, 15.64, cz), (6.59, .38, 5.45), "chrome")
    m.roundbox("tray", (cx, 15.90, cz), (6.09, .19, 5.02), "steel")
    m.roundbox("tray", (cx, 16.61, cz), (2.85, 1.29, 2.70), "wood")
    m.roundbox("tray", (cx, 17.15, cz), (3.16, .37, 2.95), "cream")
    for dx in (-.91, -.45, 0, .45, .91):
        m.box("tray", (cx + dx, 16.61, cz - 1.35), (.17, 1.01, .10), "brass")
    m.roundbox("tray", (cx, 17.66, cz), (3.73, .84, 3.24), "pink")
    m.roundbox("tray", (cx + .10, 18.32, cz), (3.09, .55, 2.88), "pink")
    m.roundbox("tray", (cx + .31, 18.71, cz), (1.95, .27, 2.01), "pink")
    for side in (-1, 1):
        x = cx + side * .86
        m.box("tray", (x, 17.76, cz - 1.55), (.94, 1.04, .48), "cream")
        m.box("tray", (x, 17.78, cz - 1.81), (.57, .68, .16), "gold")
        m.box("tray", (x, 17.79, cz - 1.92), (.30, .41, .10), "black")
        m.box("tray", (x - .09, 17.91, cz - 1.98), (.15, .16, .07), "cream")
    m.box("tray", (cx + .21, 19.59, cz), (.52, 1.61, .52), "candle")
    m.box("tray", (cx + .21, 20.45, cz), (.15, .22, .16), "black")
    oval(m, "tray", (cx + .21, 20.88, cz), (.47, .82, .46), "flame")


def fox(m):
    skull(m,"foxy")
    sockets(m, "foxy", 1.78, 33.97, -3.45)
    jaw_hinge(m, 2.94)
    for side in (-1, 1):
        # A broad cheek pad tapers into three notched tips above the hinge.
        m.faceted("head",(side*3.76,32.04,-1.34),(2.35,2.10,3.10),"fur",corner=.28)
        for level, rise in ((0, 1.43), (1, .38), (2, -.70)):
            if side==1 and level==0:
                # Part of the left cheek has pulled away with the temple.
                strip(m,"head",(3.88,32.53),(4.98,33.23),.33,.59,"joint",-.98)
                continue
            y = 32.52 - level * .51
            tip_x = 5.85 - level*.20
            strip(m, "head", (side*3.48,y), (side*(tip_x-.74),y+rise*.65),
                  1.15, 2.22-level*.19, "fur", -1.18-level*.09)
            strip(m, "head", (side*(tip_x-.97),y+rise*.56), (side*tip_x,y+rise),
                  .60, 1.59-level*.13, "fur_dark" if level==2 else "fur", -1.23)
    # A sloped bridge tapers through three planes into a small forward nose.
    # The lower jaw is shorter, allowing the two long upper canines to hang
    # outside it instead of meeting a second identical comb of teeth.
    m.faceted("head",(0,32.39,-3.67),(5.00,2.02,3.58),"fur",corner=.26)
    m.faceted("head",(0,32.03,-5.44),(3.86,1.53,2.79),"muzzle",corner=.25)
    m.faceted("head",(0,31.92,-7.03),(2.66,1.18,2.07),"muzzle",corner=.24)
    m.box("head",(0,32.65,-5.61),(1.65,.56,3.71),"fur",
          rot=(-8,0,0))
    m.faceted("head",(0,32.48,-7.86),(2.15,.87,1.23),"nose",corner=.28)
    m.faceted("jaw",(0,29.58,-2.50),(5.56,1.41,5.15),"fur_dark",corner=.26)
    m.faceted("jaw",(0,29.53,-4.94),(3.69,.93,3.24),"muzzle",corner=.26)
    m.faceted("jaw",(0,29.66,-6.52),(2.42,.71,1.85),"muzzle",corner=.28)
    m.faceted("jaw",(0,30.00,-4.93),(3.19,.34,4.47),"mouth",corner=.28)
    for side in (-1, 1):
        for x,z,y,length,mat in ((2.13,-3.60,31.47,.81,"chrome"),
                                (1.61,-5.40,31.44,.80,"gold" if side==-1 else "steel"),
                                (.98,-7.00,31.46,1.47,"teeth")):
            m.box("head",(side*x,y-length*.34,z),(.55,length*.72,.62),mat,
                  rot=(5,0,-side*5))
            m.box("head",(side*(x-.075),y-length*.83,z+.08),(.31,length*.36,.38),mat)
            if length>1:
                m.box("head",(side*(x-.13),y-length-.08,z+.14),(.17,.25,.21),mat)
        for x,z in ((1.87,-4.36),(1.02,-6.31)):
            m.box("jaw",(side*x,30.39,z),(.49,.71,.57),"chrome")
        m.box("jaw",(side*.51,30.25,-7.02),(.37,.51,.40),"teeth")
    m.bone("patch", "head", (-1.78, 35.05, -3.84))
    strip(m, "head", (-3.53, 35.06), (3.57, 32.98), .48, .30, "patch", -3.55)
    # Wrap the elastic around the temples; the shield alone can swivel on its pins.
    for side in (-1, 1):
        m.box("head", (side * 3.98, 34.16 + (-side * .79), -.21), (.27, .43, 5.28), "patch")
    m.box("head", (0, 34.10, 3.56), (7.7, .43, .31), "patch", rot=(0, 0, 12))
    oval(m, "patch", (-1.78, 33.98, -3.97), (3.23, 2.67, .57), "patch")
    m.box("patch", (-3.09, 34.57, -4.20), (.35, .34, .25), "brass")

    for side, suffix in ((-1, "r"), (1, "l")):
        ear = "ear_" + suffix
        m.bone(ear, "head", (side * 2.76, 35.63, .45))
        strip(m, ear, (side * 2.76, 35.66), (side * 3.49, 37.18), 1.34, 1.25, "joint", .43)
        strip(m, ear, (side * 3.36, 36.55), (side * 4.02, 37.79), 3.08, 1.54, "fur", .45)
        strip(m, ear, (side * 3.96, 37.64), (side * 4.78, 39.27), 2.20, 1.41, "fur", .45)
        strip(m, ear, (side * 3.53, 36.99), (side * 4.66, 39.15), 1.24, .37, "inner_ear", -.26)
        if side == -1:
            strip(m, ear, (-4.39, 38.83), (-5.20, 40.69), .60, .71, "steel", .40)
            strip(m, ear, (-4.94, 38.70), (-5.61, 39.90), .77, 1.13, "fur_dark", .45)
        else:
            strip(m, ear, (4.54, 38.85), (5.78, 41.23), 1.15, 1.11, "fur", .45)
            m.box(ear, (5.85, 41.31, .45), (.56, .53, .79), "fur_dark")
    hook(m)


def hook(m):
    m.bone("hook", "hand_r", (-7, 15.5, 0))
    m.roundbox("hook", (-7, 14.86, -.05), (2.57, 1.44, 2.53), "steel")
    m.roundbox("hook", (-7, 14.26, -.05), (2.71, .37, 2.70), "joint")
    m.box("hook", (-7, 13.76, -.25), (.96, .86, 1.12), "chrome")
    points = [(-7, 13.52), (-7.01, 12.19), (-7.55, 11.09), (-8.67, 10.62),
              (-9.67, 10.95), (-10.21, 11.84), (-10.15, 12.77), (-9.74, 13.30)]
    for a, b, thickness in zip(points, points[1:], (.79, .81, .79, .73, .60, .45, .25)):
        strip(m, "hook", a, b, thickness, thickness * 1.06, "chrome", -.40)


def build_portrait(m, cid):
    {"freddy": bear, "bonnie": rabbit, "chica": chicken, "foxy": fox}[cid](m)
