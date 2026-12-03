"""Bedrock client clips. All foot placement and guitar fingering are baked at build time."""

from math import acos, atan2, degrees, hypot, sqrt


CAST = ("freddy", "bonnie", "chica", "foxy")
# v10: "golpe" (estado 6) = se estrella contra el vidrio de la ventana al prender LIGHT.
# v11: "apagado" (estado 7) = de noche en el escenario con cabeza abajo y ojos cerrados/apagados;
#      "despertar" (estado 8) = levanta la cabeza, abre ojos con luz roja ~1 s y transiciona fluido a blanco;
#      "acercon" (estado 9) = acercón rápido hacia el vidrio de la ventana al prender LIGHT (sin sonido propio).
# v12: "entrar_puerta" (estado 10) = irrumpe rápido desde la oscuridad metiendo la mano arriba de la puerta por dentro,
#      agachándose bajo el marco y saliendo disparado a correr hacia el guardia;
#      "freddy_apagon" (estado 11) = apagón 0% energía: Freddy asoma la cara bajo el dintel con la boca entreabierta
#      mientras suena la cajita del apagón.
STATES = ("stage", "walk", "run", "cam", "window", "jumpscare", "golpe", "apagado", "despertar", "acercon",
          "entrar_puerta", "freddy_apagon")

# v9.2: traslados de zona a zona a la carrera (bloques por tick). Los tiempos de la IA no cambian;
# solo el viaje entre nodos es veloz. El ciclo de la corrida se hornea para esta velocidad.
RUN_SPEED = {"freddy": .26, "bonnie": .32, "chica": .29, "foxy": .42}
# Caminata lenta (Pirate Cove, apagón): avance por pisada / 0.7 bloques, una pisada cada 14 ticks.
WALK_SPEED = {"freddy": .80, "bonnie": .96, "chica": .88, "foxy": .96}
RUN_STRIDE = 19.5   # unidades de modelo: pierna casi extendida
# v10: volumen del cuerpo (X/Z) y tamaño de las manos con que se generó la geometría. La guitarra de Bonnie
# se corre con el volumen, así que el agarre por cinemática inversa necesita conocerlo.
BULK = {}
HAND = 1.0


def run_step(scale):
    """Bloques que avanza el cuerpo en cada pisada de la corrida."""
    return RUN_STRIDE * scale / 16


def run_length(cid, scale):
    return round(2 * run_step(scale) / (20 * RUN_SPEED[cid]), 3)


def gait_table(scales):
    table = {}
    for cid in CAST:
        scale = scales.get(cid, 1.0)
        table[cid] = {"velCorrida": RUN_SPEED[cid], "pasoCorrida": round(run_step(scale), 3),
                      "velCaminata": round(WALK_SPEED[cid] * .05, 4),
                      "pasoCaminata": round(min(14 * scale / 16, WALK_SPEED[cid] * .7), 3)}
    return table


def animation_ids(cid):
    return {state: f"animation.fnaf1.{cid}.{state}" for state in STATES}


def vector(value):
    if isinstance(value, (int, float)):
        return [round(value, 3), 0, 0]
    return [round(component, 3) for component in value]


def frames(times, values):
    if len(times) != len(values):
        raise ValueError("Every key needs a timestamp and a vector")
    return {f"{t:.4f}".rstrip("0").rstrip("."): vector(v) for t, v in zip(times, values)}


def turn(times, *values):
    keys = frames(times, values)
    first = next(iter(keys.values()))
    return {"rotation": first if all(v == first for v in keys.values()) else keys}


def fixed(x, y=0, z=0):
    return {"rotation": [x, y, z]}


def clip(length, bones, loop=True):
    return {"loop": loop, "animation_length": length, "bones": bones}


# ── Expresiones (v10) ────────────────────────────────────────────────────────────────────────────
# Huesos de la cara (fnaf1_portraits.sockets): lid_* (párpado, escala Y desde su borde de arriba:
# 1 normal, 5 cerrado, <1 muy abierto), eye_glint_* (brillo del ojo, escala desde su centro) y brow_*
# (ceja, se levanta con posición Y). Foxy solo tiene el ojo izquierdo (el otro va bajo el parche) y
# Bonnie no tiene cejas.
BROWS = ("freddy", "chica", "foxy")


def eye_sides(cid):
    return ("l",) if cid == "foxy" else ("l", "r")


def blinks(bones, cid, length, moments):
    """Parpadeos rápidos y mecánicos en los momentos dados (el párpado baja como persiana)."""
    keys = {0.0: 1.0, length: 1.0}
    for t0 in moments:
        keys.update({t0: 1.0, t0 + .05: 5.0, t0 + .11: 5.0, t0 + .19: 1.0})
    times = sorted(keys)
    for side in eye_sides(cid):
        bones[f"lid_{side}"] = {"scale": frames(times, [(1, keys[t], 1) for t in times])}


def expression(bones, cid, times, lids, glow, brows):
    """Expresión por claves: apertura de párpados, tamaño del brillo de los ojos y altura de las cejas."""
    for side in eye_sides(cid):
        bones[f"lid_{side}"] = {"scale": frames(times, [(1, v, 1) for v in lids])}
        bones[f"eye_glint_{side}"] = {"scale": frames(times, [(v, v, 1) for v in glow])}
        if cid in BROWS:
            bones[f"brow_{side}"] = {"position": frames(times, [(0, v, 0) for v in brows])}


def angle_cos(cosine):
    return degrees(acos(max(-1, min(1, cosine))))


def leg_angles(drop, z):
    """Two-link hip and knee angles for a given ankle contact in the sagittal plane."""
    reach = hypot(drop, z)
    hip = degrees(atan2(z, drop)) - angle_cos((7**2 + reach**2 - 6**2) / (14 * reach))
    knee = angle_cos((reach**2 - 7**2 - 6**2) / 84)
    return hip, knee


def brace(bones, length, lower, lead, spacing):
    bones["pelvis"] = {"position": frames((0, length), [(0, -lower, 0)] * 2)}
    for side in ("l", "r"):
        hip, knee = leg_angles(13 - lower, -spacing if side == lead else spacing)
        bones["leg_" + side] = fixed(round(hip, 3))
        bones["shin_" + side] = fixed(round(knee, 3))
        bones["foot_" + side] = fixed(round(-hip - knee, 3))


def guitar_arm(bones, side, times, targets):
    # Solve the two rigid links to put the *palm* on the strings, both expressed
    # relative to torso. The shoulder-to-elbow link also has a lateral offset.
    sign = 1 if side == "l" else -1
    # El cuerpo (y la guitarra con él) se ensancha k en X/Z; la palma queda 0.75*HAND bajo la muñeca.
    k = BULK.get("bonnie", 1.0)
    upper_length, lower_length, offset = 5.0, 4.5 + .75 * HAND, sign * 0.7 * k
    shoulder, elbow = [], []
    for x, y, z in targets:
        x, z = x * k, z * k
        dx, drop = x - sign * 6.3 * k, 25 - y
        depth = sqrt(max(0, dx * dx + z * z - offset * offset))
        heading = degrees(atan2(-dx, -z) + atan2(offset, depth))
        reach = hypot(drop, depth)
        shoulder_bend = angle_cos((upper_length**2 + reach**2 - lower_length**2) /
                                  (2 * upper_length * reach))
        elbow_bend = angle_cos((reach**2 - upper_length**2 - lower_length**2) /
                               (2 * upper_length * lower_length))
        shoulder.append((shoulder_bend - degrees(atan2(depth, drop)), heading, 0))
        elbow.append(-elbow_bend)
    bones["arm_" + side] = turn(times, *shoulder)
    bones["forearm_" + side] = turn(times, *elbow)


def guitar_grip(bones, times, frets, strokes):
    # The neck rises from the bridge (-2.8,18.7,-5.7) at a 0.407 slope.
    guitar_arm(bones, "l", times, [(x, 18.7 + (x + 2.8) * 0.407, -5.85) for x in frets])
    guitar_arm(bones, "r", times, [(-2.85 - h * 0.22, 18.9 + h, -6.24) for h in strokes])
    bones["fingers_l"] = fixed(-25)
    bones["thumb_l"] = fixed(-11, -9)
    bones["fingers_r"] = turn(times, *[-19 + h * 5 for h in strokes])


def tray_arm(bones, times, shoulders, elbows):
    # Keep the fingers under the platter throughout the whole elbow arc.
    wrists = [-(a + b) for a, b in zip(shoulders, elbows)]
    bones["arm_l"] = turn(times, *shoulders)
    bones["forearm_l"] = turn(times, *elbows)
    bones["hand_l"] = turn(times, *wrists)


def mic_arm(bones, times, shoulders, elbows, heading):
    # The grille points back toward the singer from below and ahead of the jaw.
    bones["arm_r"] = turn(times, *[(v, heading, 0) for v in shoulders])
    bones["forearm_r"] = turn(times, *elbows)
    bones["hand_r"] = fixed(26)
    bones["fingers_r"] = fixed(-31)
    bones["thumb_r"] = fixed(-16, 8)
    bones["microphone"] = turn(times, *[-18 - a - b - 26 for a, b in zip(shoulders, elbows)])


def stage_freddy():
    # Phrasing follows the 18 music-box onsets in animatronicos_ia.js (20 Hz).
    notes = (0, 8, 14, 20, 28, 36, 42, 48, 54, 62, 70, 78, 86, 94, 104, 112, 118, 124)
    accents = (21, 15, 18, 26, 13, 19, 14, 23, 15, 22, 18, 13, 23, 15, 25, 14, 19, 27)
    times, openings = [], []
    for tick, aperture in zip(notes, accents):
        start = tick / 20
        times.extend((start, start + 0.075, start + 0.155, start + 0.235))
        openings.extend((3, aperture, aperture - 2, 3))
    times.append(6.8)
    openings.append(3)
    beats = (0, 0.75, 1.33, 1.62, 2.98, 3.39, 4.65, 5.10, 6.34, 6.8)
    bones = {
        "torso": turn(beats, (1,-5,-2), (1,-5,-2), (3,2,0), (3,3,0), (0,6,2),
                      (0,6,2), (3,0,0), (3,-2,0), (1,-5,-2), (1,-5,-2)),
        "head": turn(beats, (-3,-3,2), (-3,-3,2), (2,3,0), (0,2,0), (-4,6,-3),
                     (-4,6,-3), (2,-1,1), (0,-2,1), (-3,-3,2), (-3,-3,2)),
        "jaw": turn(times, *openings),
        "arm_l": turn((0, 1.55, 2.02, 2.3, 2.83, 3.32, 5.94, 6.8),
                      (-7,0,-4), (-7,0,-4), (-17,-5,-12), (-24,-8,-18),
                      (-23,-8,-18), (-14,-4,-10), (-7,0,-4), (-7,0,-4)),
        "forearm_l": fixed(-26),
        "ear_r": turn((0, 2.82, 2.92, 3.12, 3.36, 6.8), 0, 0, (-4,0,5), (1,0,-1), 0, 0),
        "ear_l": turn((0, 5.2, 5.33, 5.6, 6.8), 0, 0, (3,0,-4), 0, 0),
    }
    mic_arm(bones, beats, (-49,-49,-55,-53,-55,-55,-51,-50,-49,-49),
            (-99,-99,-96,-98,-101,-101,-97,-98,-99,-99), -25)
    blinks(bones, "freddy", 6.8, (1.45, 4.95))
    return clip(6.8, bones)


def stage_bonnie():
    t = (0, 0.24, 0.36, 0.55, 0.73, 1.02, 1.12, 1.45, 1.59, 1.88, 2.14, 2.30, 2.70, 3.2)
    frets = (6.1,6.1,6.1,6.1,6.1,5.2,5.2,5.2,5.2,6.7,6.7,6.7,6.1,6.1)
    strokes = (0.8,0.8,-0.95,0.6,-0.7,0.8,-1,0.9,-0.8,0.6,0.6,-1,0.8,0.8)
    beats = (0, 0.52, 0.8, 1.17, 1.72, 2.10, 2.45, 2.85, 3.2)
    bones = {
        "torso": turn(beats, (3,-3,-2),(3,-3,-2),(6,0,0),(3,3,3),(2,3,3),
                      (5,1,1),(2,-2,-1),(3,-3,-2),(3,-3,-2)),
        "head": turn(beats, (2,4,0),(2,4,0),(10,12,-3),(7,11,-2),(7,11,-2),
                     (-4,-3,2),(-2,-3,2),(2,4,0),(2,4,0)),
        "jaw": turn(beats, 4,4,11,5,5,17,4,4,4),
        "ear_l": turn(beats, (-3,0,5),(-3,0,5),(9,0,9),(3,0,6),(2,0,6),
                      (-6,0,2),(0,0,5),(-3,0,5),(-3,0,5)),
        "ear_tip_l": turn(beats, 4,4,-8,11,5,13,-5,3,4),
        "ear_r": turn(beats, (1,0,-6),(1,0,-6),(4,0,-8),(1,0,-5),(1,0,-5),
                      (-7,0,-8),(2,0,-6),(1,0,-6),(1,0,-6)),
        "ear_tip_r": turn(beats, -7,-7,-16,7,-6,10,-12,-7,-7),
    }
    guitar_grip(bones, t, frets, strokes)
    blinks(bones, "bonnie", 3.2, (2.25,))
    return clip(3.2, bones)


def stage_chica():
    beats = (0, 0.68, 1.07, 1.44, 1.61, 2.40, 2.57, 2.96, 3.66, 4.4)
    bones = {
        "torso": turn(beats, (2,-3,1),(2,-3,1),(3,-6,0),(1,-7,0),(1,-7,0),
                      (1,-7,0),(2,-5,0),(4,2,-2),(2,-3,1),(2,-3,1)),
        "head": turn(beats, (-2,2,-3),(-2,2,-3),(6,-10,-5),(9,-13,-4),(7,-12,-4),
                     (7,-12,-4),(-3,2,4),(-1,6,2),(-2,2,-3),(-2,2,-3)),
        "jaw": turn((0,0.54,0.64,0.88,1.0,1.12,1.45,2.4,2.52,2.69,2.78,2.95,3.45,4.4),
                    4,4,21,5,25,23,5,5,26,7,18,5,4,4),
        "crest": turn(beats, 2,2,-4,7,-2,-2,10,-6,2,2),
        "arm_r": turn(beats, (-8,0,4),(-8,0,4),(-14,-3,9),(-20,-8,17),(-19,-8,17),
                      (-19,-8,17),(-16,-4,11),(-11,0,6),(-8,0,4),(-8,0,4)),
        "forearm_r": fixed(-33),
    }
    tray_arm(bones, beats, (-11,-11,-26,-39,-38,-38,-34,-22,-11,-11),
             (-62,-62,-74,-80,-78,-78,-75,-65,-62,-62))
    blinks(bones, "chica", 4.4, (3.2,))
    return clip(4.4, bones)


def stage_foxy():
    t = (0, 1.8, 2.12, 2.48, 2.63, 3.66, 3.8, 4.01, 4.5, 5.4)
    bones = {
        "torso": turn(t, (9,4,-6),(9,4,-6),(11,1,-8),(15,-5,-11),(14,-5,-11),
                      (14,-5,-11),(13,-3,-9),(12,0,-8),(9,4,-6),(9,4,-6)),
        "head": turn(t, (-8,-3,3),(-8,-3,3),(-2,-12,-4),(-8,-16,7),(-9,-15,6),
                     (-9,-15,6),(-7,2,-3),(-8,1,2),(-8,-3,3),(-8,-3,3)),
        "jaw": turn(t, 11,11,16,24,20,20,30,12,11,11),
        "arm_r": turn(t, (-10,0,7),(-10,0,7),(-17,-9,9),(-29,-14,12),(-27,-14,12),
                      (-27,-14,12),(-22,-10,10),(-13,-5,7),(-10,0,7),(-10,0,7)),
        "forearm_r": fixed(-52), "arm_l": fixed(4,0,-10), "forearm_l": fixed(-39),
        "ear_l": turn(t, -12,-12,-3,8,4,4,-16,-4,-12,-12),
        "ear_r": turn(t, 4,4,-7,-4,-3,-3,-12,8,4,4),
        "patch": turn((0,3.66,3.82,4.04,5.4), 0,0,-6,0,0),
    }
    # v10: más agachado dentro de Pirate Cove (la estrella del techo cuelga a 3.1 bloques del piso de la cueva)
    brace(bones, 5.4, 3.6, "r", 3.3)
    blinks(bones, "foxy", 5.4, (2.3,))
    return clip(5.4, bones)


# Foot coordinates are relative to the hip. During contact, z advances
# linearly against the entity's travel. The second foot follows half a cycle later.
GAIT_PHASE = (0, .075, .18, .32, .42, .5, .575, .68, .82, .92, 1)
WALK_SWING = (-.50, -.35, -.14, .14, .34, .50, .42, .13, -.30, -.49)
RUN_SWING = (-.50, -.35, -.14, .14, .34, .50, .38, .02, -.39, -.54)


def gait_legs(bones, t, stride, running, crouch=0.0):
    if running:
        swing = RUN_SWING
        hip = (-3.92,-4.28,-3.67,-2.79,-3.12) * 2
        ankle_y = (.53,.12,0,.5,1.53,2.75,4.10,4.66,2.56,1.05)
        sole = (-13,-3,0,9,22,29,26,11,-5,-15)
        sway = (-.18,-.38,-.46,-.26,-.05)
    else:
        swing = WALK_SWING
        hip = (-1.90,-2.13,-1.39,-.69,-1.03) * 2
        ankle_y = (.37,.07,0,0,.34,.84,1.55,2.60,1.68,.67)
        sole = (-9,-2,0,0,5,13,14,7,-4,-10)
        sway = (-.06,-.18,-.28,-.33,-.15)
    sway += tuple(-x for x in sway)
    # Cadera más baja con las rodillas más flexionadas; los pies siguen apoyados (la IK usa la misma caída).
    hip = tuple(h - crouch for h in hip)
    stride_pose = [(x, y, 0) for x, y in zip(sway, hip)]
    bones["pelvis"] = {
        "position": frames(t, stride_pose + stride_pose[:1]),
        "rotation": frames(t, [(0, v, 0) for v in (-1.5,-1.2,-.7,.6,1.2,1.5,1.2,.7,-.6,-1.2,-1.5)]),
    }
    for side, offset in (("l", 0), ("r", 5)):
        thighs, shins, soles = [], [], []
        for i in range(len(t)):
            phase = (i + offset) % 10
            z = stride * swing[phase]
            drop = 13 + hip[i % 10] - ankle_y[phase]
            thigh, knee = leg_angles(drop, z)
            thighs.append(thigh)
            shins.append(knee)
            soles.append(sole[phase] - thigh - knee)
        bones["leg_" + side] = turn(t, *thighs)
        bones["shin_" + side] = turn(t, *shins)
        bones["foot_" + side] = turn(t, *soles)
        bones["piston_" + side] = {"position": frames(t, [(0, .14 - bend * .006, 0) for bend in shins])}


def walk(cid, scale):
    # The runtime plays a sound every 14 ticks. The full left/right walk cycle
    # lasts 28 ticks; scale converts its travelled distance to authored model units.
    length = 1.4
    speed = {"freddy": .80, "bonnie": .96, "chica": .88, "foxy": .96}[cid]
    bones = {}
    # v10: Foxy solo camina dentro de Pirate Cove (estrella colgante a 3.1 bloques): va agazapado.
    gait_legs(bones, [p * length for p in GAIT_PHASE], min(14, speed * 16 * .7 / scale), False,
              crouch=2.4 if cid == "foxy" else 0.0)
    t = (0,.10,.26,.54,.70,.80,.96,1.24,1.40)
    lean = {"freddy": 4, "bonnie": 7, "chica": 6, "foxy": 13}[cid]
    bones["torso"] = turn(t, (lean,-3,-1),(lean+2,-3,-3),(lean,0,-2),(lean-1,2,0),
                          (lean,3,1),(lean+2,3,3),(lean,0,2),(lean-1,-2,0),(lean,-3,-1))
    bones["head"] = turn(t, (1-lean,2,0),(4-lean,2,2),(-1-lean,0,1),(-lean,-2,0),
                         (1-lean,-2,0),(5-lean,-2,-2),(-1-lean,1,-1),(-lean,2,0),(1-lean,2,0))
    rest = {"freddy": 4, "bonnie": 6, "chica": 8, "foxy": 18}[cid]
    bones["jaw"] = turn(t, rest,rest+6,rest-1,rest,rest,rest+8,rest,rest-1,rest)
    bones["arm_l"] = turn(t, -23,-21,-10,5,6,4,-7,-21,-23)
    bones["forearm_l"] = turn(t, -24,-28,-26,-18,-17,-19,-23,-23,-24)
    bones["arm_r"] = turn(t, 6,5,-7,-21,-23,-20,-10,5,6)
    bones["forearm_r"] = turn(t, -16,-20,-23,-24,-26,-29,-23,-17,-16)
    if cid == "freddy":
        mic_arm(bones, t, (-18,-20,-23,-25,-25,-23,-19,-17,-18),
                (-53,-55,-56,-52,-51,-53,-52,-50,-53), -13)
    elif cid == "bonnie":
        guitar_grip(bones, (0,.35,.70,1.05,1.4), (6.2,6.2,6.3,6.3,6.2), (0,-.12,.12,-.15,0))
    elif cid == "chica":
        tray_arm(bones, t, (-14,-12,-15,-16,-14,-12,-15,-16,-14),
                 (-70,-69,-72,-71,-70,-69,-72,-71,-70))
    else:
        bones["arm_r"] = turn(t, (-26,-8,8),(-28,-8,8),(-23,-7,8),(-15,-2,9),(-14,-2,9),
                              (-15,-2,9),(-17,-5,8),(-24,-8,8),(-26,-8,8))
        bones["forearm_r"] = fixed(-46)
    if cid == "chica":
        bones["crest"] = turn(t, 2,-8,5,2,2,-10,5,2,2)
    else:
        bones["ear_l"] = turn(t, -2,6,-3,-1,-2,4,-4,-1,-2)
        bones["ear_r"] = turn(t, 2,5,-2,1,2,8,-3,1,2)
    if cid == "bonnie":
        lag = (0,.06,.17,.35,.70,.76,.87,1.05,1.4)
        bones["ear_tip_l"] = turn(lag, 4,1,-11,6,4,1,-9,6,4)
        bones["ear_tip_r"] = turn(lag, -5,-7,-13,1,-5,-8,-17,1,-5)
    return clip(length, bones)


def run(cid, scale):
    # Las claves se escribieron para un ciclo de 0.5 s; se estiran al ciclo de esta velocidad.
    length = run_length(cid, scale)
    k = length / .5
    bones = {}
    gait_legs(bones, [p * length for p in GAIT_PHASE], RUN_STRIDE, True)
    t = tuple(round(v * k, 4) for v in (0,.055,.145,.23,.25,.305,.395,.48,.5))
    quarter = tuple(round(v * k, 4) for v in (0,.125,.25,.375,.5))
    bones.update({
        "torso": turn(t, (27,-8,-5),(35,-9,-6),(30,-3,-1),(24,7,4),(26,8,5),
                      (34,9,6),(30,2,1),(24,-7,-4),(27,-8,-5)),
        "head": turn(t, (-23,5,4),(-31,4,1),(-27,0,2),(-20,-5,-3),(-22,-6,-3),
                     (-29,-4,-2),(-25,0,-2),(-20,5,2),(-23,5,4)),
        "jaw": turn(t, 31,42,37,32,33,46,38,32,31),
        "arm_l": turn(t, (-68,8,-12),(-61,8,-11),(-13,4,-8),(31,0,-10),(32,0,-10),
                      (14,0,-8),(-26,5,-9),(-65,8,-12),(-68,8,-12)),
        "forearm_l": turn(t, -37,-43,-68,-88,-87,-74,-48,-36,-37),
        "arm_r": turn(t, (-52,-3,9),(-64,-4,10),(-103,-9,16),(-119,-11,18),(-117,-11,18),
                      (-102,-9,17),(-72,-4,11),(-51,-3,9),(-52,-3,9)),
        "forearm_r": turn(t, -42,-36,-16,-7,-9,-13,-28,-42,-42),
    })
    if cid == "bonnie":
        guitar_grip(bones, quarter, (6.1,6.1,6.2,6.2,6.1), (-.2,0,-.3,0,-.2))
        bones["ear_tip_l"] = turn(t, -28,-37,-18,-25,-28,-37,-17,-24,-28)
        bones["ear_tip_r"] = turn(t, -34,-43,-22,-32,-34,-43,-22,-31,-34)
    if cid == "chica":
        tray_arm(bones, quarter, (-30,-36,-30,-37,-30), (-60,-65,-60,-64,-60))
        bones["crest"] = turn(t, -28,-36,-15,-24,-28,-37,-16,-24,-28)
    else:
        bones["ear_l"] = turn(t, (-39,0,9),(-45,0,10),(-32,0,9),(-37,0,8),(-39,0,9),
                              (-43,0,10),(-31,0,9),(-38,0,8),(-39,0,9))
        bones["ear_r"] = turn(t, (-43,0,-12),(-48,0,-14),(-34,0,-13),(-40,0,-12),(-43,0,-12),
                              (-49,0,-14),(-35,0,-13),(-41,0,-12),(-43,0,-12))
    if cid == "foxy":
        bones["hook"] = turn(t, -8,-12,-4,2,0,-6,-12,-9,-8)
    return clip(length, bones)


def carry(bones, cid, length):
    t = (0, length)
    if cid == "freddy":
        mic_arm(bones, t, (-15,-15), (-47,-47), -12)
    elif cid == "bonnie":
        guitar_grip(bones, t, (5.85,5.85), (-.3,-.3))
    elif cid == "chica":
        tray_arm(bones, t, (-16,-16), (-71,-71))
    else:
        bones["arm_r"] = fixed(-17,-6,9)
        bones["forearm_r"] = fixed(-52)


def camera(cid):
    # Roll about the view axis changes silhouette without looking away from
    # the lens. A brief independent head servo settles on the synced head_aim.
    length = {"freddy": 6.2, "bonnie": 5.8, "chica": 5.35, "foxy": 4.9}[cid]
    # v9.3: de pie y erguidos frente al lente, cabeza apenas ladeada y boca casi cerrada (sin encorvarse
    # ni mirar desde abajo de las cejas).
    roll = {"freddy": -3, "bonnie": 9, "chica": -11, "foxy": 6}[cid]
    aperture = {"freddy": 2, "bonnie": 7, "chica": 13, "foxy": 20}[cid]
    hold = length * .62
    t = (0, hold, hold+.075, hold+.16, hold+.32, length)
    bones = {
        "head": turn(t, (0,0,roll),(0,0,roll),(-1,2,roll+4),(1,-1,roll-1),(0,0,roll),(0,0,roll)),
        "jaw": turn(t, aperture,aperture,aperture+5,aperture+2,aperture,aperture),
        "arm_l": fixed(-5,0,-5), "forearm_l": fixed(-18),
        "arm_r": fixed(-5,0,5), "forearm_r": fixed(-19),
    }
    carry(bones, cid, length)
    if cid == "foxy":
        # v10: Foxy solo usa esta pose asomándose en Pirate Cove (cables del techo a 3 bloques del piso
        # de la cueva): encorvado y con las rodillas flexionadas, mirando al lente por debajo del techo.
        bones["torso"] = turn(t, *[(10, 0, 0)] * 2, (11, 0, 0), *[(10, 0, 0)] * 3)
        bones["head"] = turn(t, (-10,0,roll),(-10,0,roll),(-11,2,roll+4),(-9,-1,roll-1),(-10,0,roll),(-10,0,roll))
        brace(bones, length, 2.6, "r", 3.0)
    blinks(bones, cid, length, (round(length * .38, 3),))
    return clip(length, bones)


def window(cid):
    length = 4.7
    side = -1 if cid in ("bonnie", "foxy") else 1
    lean = {"freddy": 13, "bonnie": 15, "chica": 15, "foxy": 18}[cid]
    # v9.3: boca menos abierta en la ventana (la inclinación se queda: con el tamaño nuevo encuadra la cara)
    aperture = {"freddy": 6, "bonnie": 11, "chica": 17, "foxy": 24}[cid]
    t = (0,1.15,2.10,2.97,3.055,3.15,3.34,4.7)
    bones = {
        "torso": turn(t, (lean,0,side*8),(lean+1.3,0,side*9),(lean,0,side*8),(lean,0,side*8),
                      (lean+1,0,side*8),(lean,0,side*8),(lean,0,side*8),(lean,0,side*8)),
        "head": turn(t, (-lean,0,-side*10),(-lean-1,0,-side*10),(-lean,0,-side*10),(-lean,0,-side*10),
                     (-lean-2,side*2,-side*13),(-lean+1,0,-side*9),(-lean,0,-side*10),(-lean,0,-side*10)),
        "jaw": turn(t, aperture,aperture+1,aperture,aperture,aperture+11,aperture+5,aperture,aperture),
        "arm_l": fixed(-20,0,-8), "forearm_l": fixed(-46),
        "arm_r": fixed(-26,-5,9), "forearm_r": fixed(-47),
    }
    carry(bones, cid, length)
    # v10: la mano libre (enorme) se estira hacia el vidrio o el marco de la puerta mientras se asoma.
    # Bonnie suelta el mástil (la guitarra cuelga de la correa); los dedos se abren un poco al empujar.
    free = "r" if cid == "chica" else "l"
    out = 1 if free == "l" else -1
    bones["arm_" + free] = turn(t, (-74,4*out,-11*out),(-77,4*out,-11*out),(-74,4*out,-11*out),
                                (-74,4*out,-11*out),(-80,6*out,-13*out),(-75,4*out,-11*out),
                                (-74,4*out,-11*out),(-74,4*out,-11*out))
    bones["forearm_" + free] = turn(t, -18,-14,-18,-18,-9,-15,-18,-18)
    bones["hand_" + free] = fixed(-8)
    bones["fingers_" + free] = turn(t, 6,9,6,6,14,8,6,6)
    bones["thumb_" + free] = fixed(-6, 8*out)
    ear = "crest" if cid == "chica" else "ear_r"
    bones[ear] = turn(t, -3,-3,-3,-3,8,-6,-3,-3)
    # v10: Foxy espera agazapado (también en la entrada del Pasillo Oeste, bajo un dintel de 3 bloques)
    brace(bones, length, 2.6 if cid == "foxy" else .7, "r" if side == -1 else "l", 2.4)
    blinks(bones, cid, length, (1.6,))
    return clip(length, bones)


def jumpscare(cid, scale):
    # The camera fades at tick 24. One recoil, one launch, then several
    # irregular oscillations close to the lens, without restarting the lunge.
    t = (0,.055,.145,.21,.29,.39,.50,.64,.79,.88,1.03,1.16,1.30)
    side = -1 if cid in ("bonnie", "foxy") else 1
    open_angle = {"freddy": 48, "bonnie": 52, "chica": 57, "foxy": 59}[cid]
    # The free camera is 1.90 blocks above the entity origin. Keep the eye
    # line slightly above it and leave the open jaw below it throughout the lunge.
    # v9.2: con el tamaño nuevo la cara llega a ~0.45 bloques del lente; a 2.22 los ojos se salían
    # por arriba del cuadro. A 2.02 quedan ojos arriba y boca abierta al centro.
    eye_height = 34.1
    crouch = max(1.0, eye_height - 2.02 * 16 / scale)
    advance = (0, .45, -2.5, -1.90, -2.85, -1.70, -2.65, -2.05, -2.70,
               -2.15, -2.45, -2.10, -2.35)
    lift = (-.8, -1.35, .35, .05, -.30, .30, -.22, .15, -.15, .15, 0, .13, 0)
    pelvis = [(0, y-crouch, z) for y,z in zip(lift, advance)]
    bones = {
        "pelvis": {"position": frames(t, pelvis)},
        "torso": turn(t, (2,0,0),(-4,-side*2,0),(20,side*7,side*5),(15,side*3,side*3),
                      (19,-side*8,-side*5),(12,side*6,side*3),(20,-side*6,-side*4),
                      (14,side*5,side*4),(19,-side*6,-side*3),(15,side*6,side*3),
                      (18,-side*4,-side*3),(16,side*4,side*2),(17,0,0)),
        "head": turn(t, (0,0,0),(-7,side*2,0),(-20,-side*10,-side*12),(-11,side*9,side*9),
                     (-23,-side*8,-side*13),(-10,side*13,side*10),(-21,-side*9,-side*11),
                     (-12,side*8,side*14),(-20,-side*12,-side*9),(-12,side*10,side*12),
                     (-19,-side*8,-side*8),(-12,side*5,side*6),(-16,0,side*2)),
        "jaw": turn(t, 7,4,open_angle,open_angle-4,open_angle-18,open_angle,open_angle-13,
                    open_angle-2,open_angle-15,open_angle,open_angle-8,open_angle-1,open_angle-2),
        "arm_l": turn(t, (-18,0,-6),(-6,0,-11),(-94,13,-24),(-83,9,-21),(-90,6,-19),
                      (-78,10,-15),(-96,5,-24),(-81,8,-17),(-91,6,-20),(-83,7,-16),
                      (-97,6,-20),(-87,8,-17),(-88,8,-17)),
        "forearm_l": turn((0,.055,.145,.29,.64,1.3), -34,-48,-12,-22,-16,-16),
        "arm_r": turn(t, (-15,0,7),(-5,0,10),(-86,-11,21),(-96,-7,25),(-80,-11,18),
                      (-93,-6,24),(-79,-8,17),(-98,-6,23),(-84,-9,18),(-96,-7,22),
                      (-84,-8,17),(-90,-6,20),(-90,-6,20)),
        "forearm_r": turn((0,.055,.145,.29,.64,1.3), -36,-50,-15,-19,-12,-14),
    }
    t2 = (0,.055,.18,.29,.50,.79,1.03,1.30)
    # The AI places the actor 0.35 blocks below the player's floor during
    # this shot. Plant both soles at that floor and drive the pelvis over them.
    floor_y = .35 * 16 / scale
    # Halfway samples follow the knee arc between successive pelvis keys.
    contacts = {at: (y,z) for at,(_,y,z) in zip(t,pelvis)}
    for start,end in zip(t,t[1:]):
        y0,z0 = contacts[start]
        y1,z1 = contacts[end]
        contacts[(start+end)/2] = ((y0+y1)/2,(z0+z1)/2)
    leg_times = sorted(contacts)
    lead = "l" if side == 1 else "r"
    for leg in ("l", "r"):
        ankle_z = -4.0 if leg == lead else 2.0
        angles = [leg_angles(13 + contacts[at][0] - floor_y, ankle_z - contacts[at][1])
                  for at in leg_times]
        bones["leg_" + leg] = turn(leg_times, *(hip for hip,knee in angles))
        bones["shin_" + leg] = turn(leg_times, *(knee for hip,knee in angles))
        bones["foot_" + leg] = turn(leg_times, *(-hip-knee for hip,knee in angles))
    if cid == "chica":
        bones["crest"] = turn(t2, -2,4,-30,21,-16,14,-8,-3)
        # Hold Carl wide, leaving the beak and teeth exposed at the lens.
        tray_arm(bones, (0,.055,.145,.29,.64,1.3), (-16,-11,-66,-62,-67,-64), (-71,-76,-41,-43,-40,-42))
    else:
        bones["ear_l"] = turn(t2, 0,6,-27,13,-12,8,-6,-3)
        bones["ear_r"] = turn(t2, 0,2,-21,16,-8,11,-8,-4)
    if cid == "bonnie":
        bones["ear_tip_l"] = turn(t2, 2,-3,-36,25,-22,13,-11,-9)
        bones["ear_tip_r"] = turn(t2, -3,-7,-45,18,-27,10,-13,-12)
    for hand in ("l", "r"):
        if (cid, hand) not in (("foxy", "r"), ("chica", "l"), ("freddy", "r")):
            bones["fingers_" + hand] = turn(t2, -12,-35,16,7,-8,14,6,4)
    # v10: en la embestida los ojos se abren de golpe y el brillo se dilata.
    expression(bones, cid, (0, .10, .145, 1.3), (1, .45, .30, .30), (1, 1.4, 1.75, 1.6), (0, .25, .38, .35))
    return clip(1.3, bones, loop="hold_on_last_frame")


# Golpe contra el vidrio (v10). Instantes de los dos impactos: la IA dispara sonido, temblor de cámara,
# partículas y grietas en el vidrio justo ahí (GOLPE_IMPACTOS en BP/scripts/animatronicos_marcha.js).
GOLPE_LARGO = 1.70
GOLPE_IMPACTOS = (.21, .74)
# La IA acerca al animatrónico GOLPE_PASO bloques hacia el vidrio al empezar (los pies quedan bajo el
# marco de la ventana). Con eso, el nodo queda a 1.10 bloques del vidrio; GOLPE_ATRAS (unidades de modelo
# sin escalar, positivo = atrás) termina de ajustar la cadera durante el contacto para que la cara y las
# palmas queden justo sobre el vidrio.
GOLPE_PASO = 0.20
GOLPE_ATRAS = {"freddy": 0.13, "bonnie": -1.14, "chica": 0.35, "foxy": 0.0}


def golpe(cid, scale):
    """Al prender LIGHT con un animatrónico en la ventana: toma impulso, se estrella dos veces contra el
    vidrio con las manos abiertas (y casi con la cara), se queda pegado resbalando y vuelve a asomarse.
    Ojos muy abiertos, brillo de las pupilas dilatado y boca abierta en cada impacto."""
    L = GOLPE_LARGO
    t = (0, .10, .17, .21, .30, .42, .62, .70, .74, .82, 1.05, 1.20, 1.35, L)
    lean0 = {"freddy": 13, "bonnie": 15, "chica": 15, "foxy": 18}[cid]
    aperture = {"freddy": 6, "bonnie": 11, "chica": 17, "foxy": 24}[cid]
    lean = [lean0 + d for d in (0, -7, 12, 16, 11, 13, 12, 8, 17, 12, 11, 8, 5, 0)]
    nod = (0, -6, 2, 7, 3, 4, 4, 0, 8, 3, 2, 1, 0, 0)
    twist = (0, 0, 0, 4, -3, 2, 0, 0, -4, 3, 0, 0, 0, 0)
    tilt = (0, 0, 0, 0, 6, 8, 10, 8, 4, 9, 7, 5, 3, 0)
    bones = {
        "torso": turn(t, *[(v, 0, 0) for v in lean]),
        "head": turn(t, *[(-v + n, w, r) for v, n, w, r in zip(lean, nod, twist, tilt)]),
        "jaw": turn(t, aperture, aperture+4, 30, 44, 34, 28, 26, 30, 46, 34, 26, 18, 12, aperture),
    }
    # Cadera: impulso hacia atrás, embestida hacia el vidrio y retirada (z negativo = hacia adelante).
    back = GOLPE_ATRAS[cid]
    contact = (0, 0, 1, 1, 1, 1, 1, 1, 1, 1, 1, .75, .5, 0)
    pz = [b + back * c for b, c in zip((0, 1.0, .25, 0, .3, .2, .3, .8, 0, .2, .4, .5, .6, 0), contact)]
    py = (0, -.2, -.5, -.6, -.5, -.5, -.5, -.4, -.6, -.5, -.5, -.4, -.3, 0)
    bones["pelvis"] = {"position": frames(t, [(0, y, z) for y, z in zip(py, pz)])}
    # Pies plantados (lead adelante): la cinemática inversa absorbe el vaivén de la cadera.
    side = -1 if cid in ("bonnie", "foxy") else 1
    lead = "r" if side == -1 else "l"
    for leg in ("l", "r"):
        ankle_z = -2.4 if leg == lead else 2.4
        angles = [leg_angles(13 + y, ankle_z - z) for y, z in zip(py, pz)]
        bones["leg_" + leg] = turn(t, *(h for h, k in angles))
        bones["shin_" + leg] = turn(t, *(k for h, k in angles))
        bones["foot_" + leg] = turn(t, *(-h - k for h, k in angles))
    # Brazos: por encima de la cabeza para tomar impulso y luego las palmas abiertas contra el vidrio a
    # los lados de la cara (relativo al torso inclinado ~30°: -150 deja la mano un poco arriba del hombro).
    shoulder = (-40, -172, -158, -148, -146, -142, -134, -165, -148, -144, -128, -95, -40, -30)
    elbow = (-30, -62, -28, -10, -12, -14, -16, -50, -10, -13, -20, -95, -45, -30)
    wrist = (0, 10, -40, -64, -62, -60, -56, -20, -64, -60, -50, -30, -15, 0)
    spread = (10, 20, 30, 34, 34, 33, 30, 24, 34, 33, 28, 22, 15, 8)
    slam = ("r",) if cid == "chica" else ("l", "r")     # Chica sostiene la bandeja con la izquierda
    if cid == "chica":
        # La bandeja se aparta hacia el costado mientras golpea con la otra mano.
        tray_arm(bones, t, (-16, -10, 2, 4, 4, 4, 4, 2, 4, 4, 2, -3, -8, -16),
                 (-71, -75, -80, -80, -80, -80, -80, -80, -80, -80, -80, -78, -76, -71))
        bones["arm_l"] = turn(t, *[(v, 0, -a) for v, a in zip(
            (-16, -10, 2, 4, 4, 4, 4, 2, 4, 4, 2, -3, -8, -16), (0, 12, 22, 24, 24, 24, 24, 22, 24, 24, 20, 14, 8, 0))])
    for hand in slam:
        out = 1 if hand == "l" else -1
        bones["arm_" + hand] = turn(t, *[(v, 0, -a * out) for v, a in zip(shoulder, spread)])
        bones["forearm_" + hand] = turn(t, *elbow)
        bones["hand_" + hand] = turn(t, *wrist)
        if (cid, hand) not in (("foxy", "r"), ("freddy", "r")):
            bones["fingers_" + hand] = turn(t, 0, -20, 8, 14, 12, 10, 8, -10, 14, 12, 8, 4, 0, 0)
    if cid == "freddy":
        bones["microphone"] = turn(t, *[-18 - a - b - 26 for a, b in zip(shoulder, elbow)])
    # Orejas / cresta y puntas: sacudón en cada impacto.
    jolt = (0, -6, 4, 14, -6, 3, 0, -5, 14, -5, 2, 1, 0, 0)
    if cid == "chica":
        bones["crest"] = turn(t, *jolt)
    else:
        bones["ear_l"] = turn(t, *jolt)
        bones["ear_r"] = turn(t, *[-v for v in jolt])
    if cid == "bonnie":
        bones["ear_tip_l"] = turn(t, *[v * 1.6 for v in jolt])
        bones["ear_tip_r"] = turn(t, *[-v * 1.4 for v in jolt])
    expression(bones, cid, t,
               (1, .5, .35, .30, .32, .35, .40, .35, .30, .35, .45, .60, .80, 1),
               (1, 1.2, 1.5, 1.9, 1.6, 1.4, 1.35, 1.5, 1.9, 1.6, 1.4, 1.25, 1.15, 1),
               (0, .25, .35, .40, .35, .30, .30, .35, .40, .35, .30, .22, .15, 0))
    return clip(L, bones, loop="hold_on_last_frame")


# Encendido nocturno en el Show Stage (v11):
#   0.00..0.46 s: levanta torso y cabeza desde inclinación hacia abajo hasta erguido
#   0.38..0.54 s: abre párpados y enciende pupilas en ROJO intenso (dilatadas)
#   0.54..1.08 s: mirada fija en rojo (~1 s total de momento rojo contando apertura y transición)
#   1.08..1.52 s: transición fluida y rápida de rojo -> blanco (controlada a 60+ FPS por Molang)
#   1.60 s (tick 32): listo para arrancar sin demora.
DESPERTAR_LARGO = 1.60
DESPERTAR_ROJO_HOLD = 1.08
DESPERTAR_ROJO_FADE = 0.44


def _apagado_pose(cid):
    """Ángulos base de reposo apagado por personaje (torso caído, cabeza inclinada hacia abajo)."""
    if cid == "freddy":
        return {"torso": (8, 0, -1), "head": (32, 0, -3), "jaw": 5}
    if cid == "bonnie":
        return {"torso": (9, 0, 1), "head": (33, 0, 4), "jaw": 6}
    if cid == "chica":
        return {"torso": (8, 0, -1), "head": (30, 0, -3), "jaw": 7}
    return {"torso": (12, 0, -3), "head": (26, 0, 3), "jaw": 12}


def apagado(cid):
    """Estado nocturno apagado en el escenario: cabeza inclinada hacia abajo, párpados cerrados y ojos apagados."""
    L = 4.0
    p = _apagado_pose(cid)
    t = (0, 2.0, L)
    tx, ty, tz = p["torso"]
    hx, hy, hz = p["head"]
    # Respiración mecánica casi imperceptible (0.5°) para que no parezca congelado por bug, pero 100% apagado.
    bones = {
        "torso": turn(t, (tx, ty, tz), (tx + .5, ty, tz), (tx, ty, tz)),
        "head": turn(t, (hx, hy, hz), (hx + .6, hy, hz), (hx, hy, hz)),
        "jaw": fixed(p["jaw"]),
        "arm_l": fixed(5, 0, -5),
        "forearm_l": fixed(-14),
        "arm_r": fixed(5, 0, 5),
        "forearm_r": fixed(-14),
    }
    if cid == "freddy":
        mic_arm(bones, t, (-16, -16, -16), (-46, -46, -46), -14)
        bones["ear_l"] = fixed(4, 0, 5)
        bones["ear_r"] = fixed(4, 0, -5)
    elif cid == "bonnie":
        guitar_grip(bones, t, (5.85, 5.85, 5.85), (-.35, -.35, -.35))
        bones["ear_l"] = fixed(18, 0, 6)
        bones["ear_tip_l"] = fixed(26)
        bones["ear_r"] = fixed(16, 0, -7)
        bones["ear_tip_r"] = fixed(22)
    elif cid == "chica":
        # Bandeja baja y nivelada respecto al torso inclinado (+8°) para que Carl no se caiga.
        bones["arm_l"] = fixed(-12)
        bones["forearm_l"] = fixed(-60)
        bones["hand_l"] = fixed(64)
        bones["crest"] = fixed(14)
    else:
        bones["arm_r"] = fixed(-14, -5, 8)
        bones["forearm_r"] = fixed(-48)
        bones["ear_l"] = fixed(10, 0, 4)
        bones["ear_r"] = fixed(10, 0, -4)
        brace(bones, L, 3.6, "r", 3.3)
    # Párpados cerrados al máximo (Chica tiene párpado más alto y requiere 5.5 para sellar por completo) y brillo apagado.
    lid_cerrado = 5.5 if cid == "chica" else 5.1
    expression(bones, cid, (0, L), (lid_cerrado, lid_cerrado), (0.0, 0.0), (-.06, -.06))
    return clip(L, bones)


def despertar(cid):
    """Secuencia rápida de encendido (1.60 s): deja de mirar abajo, levanta la cabeza, abre los ojos en rojo
    un segundito y transiciona fluidamente a blanco para empezar a moverse enseguida."""
    L = DESPERTAR_LARGO
    p = _apagado_pose(cid)
    tx, ty, tz = p["torso"]
    hx, hy, hz = p["head"]
    jw = p["jaw"]

    t = (0.0, 0.09, 0.24, 0.42, 0.52, 0.62, 0.86, 1.12, 1.38, L)
    # Torso: pequeño tirón inicial al energizar y luego se endereza firme.
    bones = {
        "torso": turn(
            t,
            (tx, ty, tz),
            (tx + 1.2, ty, tz),
            (tx * .58, 0, tz * .5),
            (1.2, 0, 0),
            (0.0, 0, 0),
            (0.8, 0, 0),
            (0.5, 0, 0),
            (0.5, 0, 0),
            (1.0, 0, 0),
            (1.5, 0, 0),
        ),
        # Cabeza: empieza mirando abajo (+30..33°), sube con energía hasta ligeramente arriba (-5°),
        # micro-sacudida robótica al encender ojos rojos y queda erguida lista para avanzar.
        "head": turn(
            t,
            (hx, hy, hz),
            (hx + 2.2, hy, hz),
            (hx * .50, 0, hz * .45),
            (-1.5, 0, -hz * .25),
            (-5.0, 0, 0),
            (-2.0, 1.5 if cid == "bonnie" else -1.5, 0),
            (-3.0, 0, 0),
            (-2.0, 0, 0),
            (-0.8, 0, 0),
            (0.0, 0, 0),
        ),
        # Mandíbula: leve chasquido metálico al reactivarse los servos.
        "jaw": turn(t, jw, jw - 1, jw + 2, jw + 5, jw + 7, jw + 4, jw + 3, jw + 2, jw, jw),
        "arm_l": turn(t, (5, 0, -5), (6, 0, -5), (1, 0, -5), (-4, 0, -6), (-6, 0, -6),
                      (-5, 0, -5), (-5, 0, -5), (-5, 0, -5), (-6, 0, -5), (-6, 0, -5)),
        "forearm_l": turn(t, -14, -14, -16, -20, -22, -20, -20, -20, -20, -20),
        "arm_r": turn(t, (5, 0, 5), (6, 0, 5), (1, 0, 5), (-4, 0, 6), (-6, 0, 6),
                      (-5, 0, 5), (-5, 0, 5), (-5, 0, 5), (-6, 0, 5), (-6, 0, 5)),
        "forearm_r": turn(t, -14, -14, -16, -20, -22, -20, -20, -20, -20, -20),
    }

    if cid == "freddy":
        mic_arm(bones, t, (-16, -16, -17, -18, -19, -18, -18, -17, -16, -16),
                (-46, -46, -48, -51, -52, -50, -49, -49, -48, -48), -14)
        bones["ear_l"] = turn(t, (4, 0, 5), (6, 0, 6), (2, 0, 3), (-3, 0, -2), (-5, 0, -3),
                              (1, 0, 1), (0, 0, 0), (0, 0, 0), (0, 0, 0), (0, 0, 0))
        bones["ear_r"] = turn(t, (4, 0, -5), (6, 0, -6), (2, 0, -3), (-3, 0, 2), (-5, 0, 3),
                              (1, 0, -1), (0, 0, 0), (0, 0, 0), (0, 0, 0), (0, 0, 0))
    elif cid == "bonnie":
        guitar_grip(bones, t, (5.85,) * len(t), (-.35, -.35, -.30, -.22, -.20, -.25, -.25, -.25, -.28, -.28))
        bones["ear_l"] = turn(t, (18, 0, 6), (20, 0, 7), (11, 0, 5), (-2, 0, 2), (-6, 0, 1),
                              (2, 0, 3), (0, 0, 2), (0, 0, 2), (0, 0, 2), (0, 0, 2))
        bones["ear_tip_l"] = turn(t, 26, 28, 22, 6, -9, 5, 1, 0, 0, 0)
        bones["ear_r"] = turn(t, (16, 0, -7), (18, 0, -8), (9, 0, -5), (-2, 0, -3), (-5, 0, -2),
                              (2, 0, -4), (0, 0, -3), (0, 0, -3), (0, 0, -3), (0, 0, -3))
        bones["ear_tip_r"] = turn(t, 22, 24, 18, 4, -10, 4, -2, -2, -2, -2)
    elif cid == "chica":
        # Mantiene la bandeja nivelada mientras el torso pasa de +8° a 0°.
        sh = (-12, -12, -14, -16, -18, -17, -17, -16, -16, -16)
        el = (-60, -60, -64, -69, -72, -71, -71, -70, -70, -70)
        wr = (64, 63, 73, 84, 90, 87, 87, 85, 85, 84)
        bones["arm_l"] = turn(t, *sh)
        bones["forearm_l"] = turn(t, *el)
        bones["hand_l"] = turn(t, *wr)
        bones["crest"] = turn(t, 14, 16, 8, -4, -9, 3, 0, 0, 0, 0)
    else:
        bones["arm_r"] = fixed(-17, -6, 9)
        bones["forearm_r"] = fixed(-52)
        bones["ear_l"] = turn(t, (10, 0, 4), (11, 0, 4), (4, 0, 2), (-3, 0, 0), (-5, 0, 0),
                              (0, 0, 0), (0, 0, 0), (0, 0, 0), (0, 0, 0), (0, 0, 0))
        bones["ear_r"] = turn(t, (10, 0, -4), (11, 0, -4), (4, 0, -2), (-3, 0, 0), (-5, 0, 0),
                              (0, 0, 0), (0, 0, 0), (0, 0, 0), (0, 0, 0), (0, 0, 0))
        brace(bones, L, 3.6, "r", 3.3)

    # Ojos: cerrados mientras levanta la cabeza; a los 0.36 s se abren de golpe con la luz roja dilatada,
    # mantienen intensidad durante el segundito rojo y regresan fluidamente a tamaño normal al volverse blancos.
    lid_cerrado = 5.5 if cid == "chica" else 5.1
    et = (0.0, 0.34, 0.40, 0.50, 0.60, 0.88, 1.08, 1.28, 1.50, L)
    lids = (lid_cerrado, lid_cerrado - .2, 2.2, 0.55, 0.48, 0.58, 0.65, 0.82, 0.98, 1.0)
    glow = (0.0, 0.0, 0.95, 1.85, 1.95, 1.80, 1.72, 1.38, 1.05, 1.0)
    brows = (-.06, -.05, .06, .20, .24, .18, .14, .06, .01, 0.0)
    expression(bones, cid, et, lids, glow, brows)
    return clip(L, bones, loop="hold_on_last_frame")


# Acercón rápido a la ventana al prender LIGHT (v11, estado 9, sin efecto de sonido propio):
#   0.00..0.05 s: micro-tensión y fija la vista en el guardia (párpados abren y pupilas se dilatan)
#   0.05..0.20 s: acercón rápido hacia el cristal (cuerpo se inclina, baja la cadera para encuadrar la cara
#                 en el centro de la ventana y frena en seco a milímetros del vidrio, sin atravesarlo)
#   0.20..0.92 s: mirada fija pegada a la ventana con leve ladeado robótico de cabeza (0.55 s)
#   0.92..1.40 s: retirada fluida de vuelta a la pose normal de ventana (`window`).
ACERCON_LARGO = 1.40
ACERCON_PASO = 0.16       # bloques que avanza la entidad hacia el vidrio durante el acercón
ACERCON_INICIO = 0.05     # instante (s) en que arranca el avance de la entidad
ACERCON_CIMA = 0.20       # instante (s) en que llega pegado al vidrio
ACERCON_RETIRADA = 0.92   # instante (s) desde el que retrocede suavemente a su sitio
# Ajuste fino de cadera (unidades de modelo sin escalar, positivo = atrás) para quedar justo frente al vidrio sin traspasarlo.
ACERCON_ATRAS = {"freddy": 1.85, "bonnie": 0.55, "chica": 2.00, "foxy": 3.35}


def acercon(cid, scale):
    """Al prender LIGHT con un animatrónico en la ventana: hace un acercón rápido hacia el vidrio para quedar
    mirando de cerca al guardia con los ojos muy abiertos y luego se retira a su pose de ventana."""
    L = ACERCON_LARGO
    t = (0.00, 0.05, 0.13, 0.20, 0.27, 0.48, 0.55, 0.65, 0.92, 1.16, L)
    side = -1 if cid in ("bonnie", "foxy") else 1
    lean0 = {"freddy": 13, "bonnie": 15, "chica": 15, "foxy": 18}[cid]
    aperture = {"freddy": 6, "bonnie": 11, "chica": 17, "foxy": 24}[cid]
    gape = {"freddy": 24, "bonnie": 28, "chica": 32, "foxy": 38}[cid]
    lower0 = 2.6 if cid == "foxy" else 0.7

    # Torso: breve impulso atrás (0.05 s) y luego se inclina fuerte hacia el vidrio en 0.15 s.
    dlean = (0, -5, 14, 21, 18, 19, 19, 19, 18, 8, 0)
    lean = [lean0 + d for d in dlean]
    troll = [side * r for r in (8, 5, 1, 0, 1, 1, 3, 2, 2, 5, 8)]
    tyaw = [side * y for y in (0, 0, 1, 2, 0, 0, -2, -1, 0, 0, 0)]

    # Cabeza: compensa la inclinación del torso y clava la mirada hacia el guardia, con ladeado seco a los 0.55 s.
    nod = (0, -4, 4, 10, 7, 8, 10, 9, 8, 4, 0)
    hyaw = [side * y for y in (0, 0, 1, 2, 0, 0, -3, -2, 0, 0, 0)]
    hroll = [-side * r for r in (10, 3, 1, 0, 2, 2, 15, 12, 10, 10, 10)]

    bones = {
        "torso": turn(t, *[(lx, y, r) for lx, y, r in zip(lean, tyaw, troll)]),
        "head": turn(t, *[(-lx + n, y, r) for lx, n, y, r in zip(lean, nod, hyaw, hroll)]),
        "jaw": turn(t, aperture, aperture + 2, gape - 4, gape, gape - 6, gape - 7,
                    gape - 1, gape - 6, gape - 8, aperture + 4, aperture),
        "arm_l": fixed(-20, 0, -8),
        "forearm_l": fixed(-46),
        "arm_r": fixed(-26, -5, 9),
        "forearm_r": fixed(-47),
    }

    # Pelvis: baja un poco las rodillas para centrar cara y ojos en el marco del vidrio (Y = 2..4)
    # y empuja hacia adelante (-Z) con ajuste exacto por personaje para no atravesar el cristal.
    back = ACERCON_ATRAS[cid]
    contact = (0.0, 0.0, 0.65, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 0.45, 0.0)
    raw_z = (0.0, 1.15, -1.05, -1.55, -1.30, -1.40, -1.40, -1.40, -1.35, -0.50, 0.0)
    pz = [rz + back * c for rz, c in zip(raw_z, contact)]
    drop = (0.0, 0.5, 1.8, 2.3, 2.1, 2.15, 2.15, 2.15, 2.0, 0.9, 0.0)
    py = [-(lower0 + d) for d in drop]
    bones["pelvis"] = {"position": frames(t, [(0, y, z) for y, z in zip(py, pz)])}

    # Pies plantados en el pasillo: cinemática inversa de piernas absorbe el acercón sin deslizar.
    lead = "r" if side == -1 else "l"
    for leg in ("l", "r"):
        ankle_z = -2.4 if leg == lead else 2.4
        angles = [leg_angles(13 + y, ankle_z - z) for y, z in zip(py, pz)]
        bones["leg_" + leg] = turn(t, *(h for h, k in angles))
        bones["shin_" + leg] = turn(t, *(k for h, k in angles))
        bones["foot_" + leg] = turn(t, *(-h - k for h, k in angles))

    # Brazo con accesorio (micrófono, guitarra, bandeja o gancho): se recoge ligeramente al inclinarse
    # para que ni el micrófono ni la bandeja/cupcake atraviesen el vidrio.
    if cid == "freddy":
        mic_arm(bones, t, (-15, -13, -4, -1, -2, -2, -2, -2, -3, -9, -15),
                (-47, -49, -56, -60, -58, -58, -58, -58, -56, -51, -47), -12)
    elif cid == "bonnie":
        guitar_grip(bones, t, (5.85,) * len(t), (-.3,) * len(t))
    elif cid == "chica":
        sh = (-16, -12, 2, 7, 5, 5, 5, 5, 4, -6, -16)
        el = (-71, -74, -82, -84, -83, -83, -83, -83, -82, -76, -71)
        tray_arm(bones, t, sh, el)
        sp = (0, 6, 18, 22, 20, 20, 20, 20, 18, 9, 0)
        bones["arm_l"] = turn(t, *[(v, 0, -a) for v, a in zip(sh, sp)])
    else:
        bones["arm_r"] = turn(t, (-17, -6, 9), (-15, -6, 10), (-4, -5, 16), (2, -4, 18), (0, -4, 17),
                              (0, -4, 17), (0, -4, 17), (0, -4, 17), (-2, -5, 16), (-10, -5, 12), (-17, -6, 9))
        bones["forearm_r"] = fixed(-52)

    # Mano libre: se estira hacia el borde inferior del marco de la ventana para enmarcar el acercón sin tapar la cara ni atravesar el cristal.
    free = "r" if cid == "chica" else "l"
    out = 1 if free == "l" else -1
    f_sh = (-74, -58, -56, -54, -56, -55, -57, -55, -56, -64, -74)
    f_yaw = (4, 6, 9, 10, 9, 9, 10, 9, 8, 6, 4)
    f_out = (11, 15, 22, 25, 23, 23, 24, 23, 21, 16, 11)
    bones["arm_" + free] = turn(t, *[(s, y * out, -o * out) for s, y, o in zip(f_sh, f_yaw, f_out)])
    bones["forearm_" + free] = turn(t, -18, -30, -34, -36, -34, -34, -33, -34, -33, -25, -18)
    bones["hand_" + free] = turn(t, -8, -10, -14, -18, -15, -15, -17, -15, -14, -11, -8)
    bones["fingers_" + free] = turn(t, 6, -4, 12, 16, 12, 12, 16, 12, 10, 8, 6)
    bones["thumb_" + free] = fixed(-6, 8 * out)

    # Orejas / cresta: latigazo seco al frenar frente al vidrio y al ladear la cabeza.
    jolt = (-3, -8, 6, 13, -5, 1, 8, -2, 0, -2, -3)
    if cid == "chica":
        bones["crest"] = turn(t, *jolt)
    else:
        bones["ear_l"] = turn(t, *jolt)
        bones["ear_r"] = turn(t, *[-v for v in jolt])
    if cid == "bonnie":
        bones["ear_tip_l"] = turn(t, *[v * 1.5 for v in jolt])
        bones["ear_tip_r"] = turn(t, *[-v * 1.35 for v in jolt])

    # Expresión: ojos abiertos de par en par y pupilas muy dilatadas durante todo el acercón.
    expression(bones, cid, t,
               (1.0, .50, .30, .26, .28, .28, .25, .28, .35, .65, 1.0),
               (1.0, 1.35, 1.75, 1.90, 1.80, 1.78, 1.92, 1.80, 1.65, 1.30, 1.0),
               (0.0, .20, .32, .36, .34, .34, .38, .34, .28, .14, 0.0))
    return clip(L, bones, loop="hold_on_last_frame")


# Entrada rápida por la puerta de la oficina (v12, estado 10):
#   0.00..0.15 s: la mano libre sale primero desde la oscuridad y se apoya arriba de la puerta por dentro (Y ~ 3.8)
#   0.15..0.56 s: se agacha bajo el dintel de 2.81 bloques jalando su cuerpo hacia dentro mientras la mano sigue fija
#   0.56..0.85 s: suelta el marco superior y despega directo a correr hacia el jugador.
ENTRADA_LARGO = 0.85
ENTRADA_MANO = 0.15
ENTRADA_PISADA = 0.45


def entrar_puerta(cid, scale):
    """Irrumpe rápido desde la oscuridad de la puerta: mete la mano arriba del marco por dentro,
    se agacha para pasar bajo la hoja levantada (2.81 bl) y sale disparado a correr hacia el guardia."""
    L = ENTRADA_LARGO
    t = (0.0, 0.08, 0.15, 0.28, 0.42, 0.55, 0.68, L)
    # Mano que agarra la parte superior interna de la puerta: Chica usa la derecha (izquierda sostiene bandeja),
    # Freddy/Bonnie/Foxy usan la izquierda (derecha lleva micrófono/gancho o rasguea).
    grab = "r" if cid == "chica" else "l"
    out = 1 if grab == "l" else -1
    other = "l" if grab == "r" else "r"

    # Cadera: entra agachándose firme bajo el dintel (baja hasta -4.6 u -> altura total <= 2.68 bl < 2.81 bl)
    # y mantiene postura agresiva inclinada para enlazar directo con `run`.
    py = (-1.6, -2.1, -2.5, -4.3, -4.6, -4.2, -3.7, -3.9)
    pz = (0.6, 0.3, 0.0, -0.4, -0.6, -0.4, -0.2, 0.0)
    bones = {
        "pelvis": {
            "position": frames(t, [(0, y, z) for y, z in zip(py, pz)]),
            "rotation": frames(t, [(0, v * out, 0) for v in (4, 8, 10, 6, -4, -7, -3, -1.5)]),
        },
        # Torso: entra rotando el hombro que agarra hacia adelante, se agacha fuerte (+37°) bajo el dintel
        # y gira al meter todo el cuerpo hacia el guardia.
        "torso": turn(
            t,
            (18, 6 * out, -3 * out),
            (21, 10 * out, -4 * out),
            (23, 12 * out, -5 * out),
            (34, 8 * out, -7 * out),
            (37, -3 * out, -4 * out),
            (34, -8 * out, 2 * out),
            (29, -5 * out, 3 * out),
            (27, -6 * out, -4 * out),
        ),
        # Cabeza: contrapesa el agache mirando FIJO al guardia con ojos blancos dilatados (sin tocar el dintel).
        "head": turn(
            t,
            (-14, -5 * out, 3 * out),
            (-17, -9 * out, 4 * out),
            (-19, -10 * out, 5 * out),
            (-24, -6 * out, 7 * out),
            (-26, 3 * out, 4 * out),
            (-25, 6 * out, -2 * out),
            (-23, 4 * out, -2 * out),
            (-23, 5 * out, 3 * out),
        ),
        "jaw": turn(t, 10, 14, 18, 26, 32, 36, 33, 31),
    }

    # Zancada explosiva (IK exacta de piernas para que los pies pisen el piso real sin flotar).
    stride_l = (-3.5, -5.0, -6.2, -3.5, 4.5, 8.2, 4.0, -7.0)
    stride_r = (4.5, 5.8, 6.5, 4.8, -4.5, -8.0, -3.5, 7.5)
    lift_l   = (0.4, 0.2, 0.0, 2.2, 1.4, 0.0, 0.5, 1.2)
    lift_r   = (0.0, 0.0, 0.3, 1.8, 2.8, 1.8, 0.2, 0.4)
    for side, szs, lys in (("l", stride_l, lift_l), ("r", stride_r, lift_r)):
        hips, knees, soles = [], [], []
        for y, z_pel, az, ay in zip(py, pz, szs, lys):
            drop = max(4.2, 13.0 + y - ay)
            hip, knee = leg_angles(drop, az - z_pel)
            hips.append(hip)
            knees.append(knee)
            soles.append(-hip - knee + (12 if ay > 1.0 else 0))
        bones["leg_" + side] = turn(t, *hips)
        bones["shin_" + side] = turn(t, *knees)
        bones["foot_" + side] = turn(t, *soles)
        bones["piston_" + side] = {"position": frames(t, [(0, .14 - b * .006, 0) for b in knees])}

    # Brazo protagonista: sale primero FAR adelante y arriba a golpear/agarrar el borde superior interno de la puerta
    # (ángulo mundial ~ -128°..-145°: 38°..55° arriba de la horizontal, codo casi recto sin doblarse hacia atrás),
    # sostiene el peso mientras el cuerpo pasa agachado por debajo y suelta al despegar corriendo!
    sh_grab = (-118, -142, -150, -168, -182, -148, -92, -62)
    sw_grab = (6, 8, 9, 10, 11, 10, 8, 9)
    el_grab = (-20, -10, -6, -12, -14, -26, -38, -40)
    wr_grab = (18, 28, 34, 24, 14, 4, -6, -8)
    fg_grab = (10, 22, 30, 26, 22, 10, -8, -12)
    bones["arm_" + grab] = turn(t, *[(a, 5 * out, z * out) for a, z in zip(sh_grab, sw_grab)])
    bones["forearm_" + grab] = turn(t, *el_grab)
    bones["hand_" + grab] = turn(t, *wr_grab)
    bones["fingers_" + grab] = turn(t, *fg_grab)
    bones["thumb_" + grab] = fixed(-12, 10 * out)

    # Segundo brazo (con prop si lleva micrófono o bandeja)
    if cid == "freddy":
        mic_arm(bones, t, (-28, -32, -36, -42, -52, -64, -58, -52),
                (-54, -56, -58, -55, -48, -42, -40, -42), -14)
    elif cid == "chica":
        sh_tr = (-20, -24, -26, -34, -38, -36, -32, -30)
        el_tr = (-66, -68, -70, -68, -66, -64, -62, -60)
        wr_tr = [-(s + e) - lean_t * 0.55 for s, e, lean_t in zip(sh_tr, el_tr, (18, 21, 23, 34, 37, 34, 29, 27))]
        bones["arm_l"] = turn(t, *sh_tr)
        bones["forearm_l"] = turn(t, *el_tr)
        bones["hand_l"] = turn(t, *wr_tr)
    elif cid == "bonnie":
        bones["arm_r"] = turn(t, (-18, -4, 9), (-22, -4, 10), (-26, -5, 11), (-42, -6, 12),
                              (-58, -8, 14), (-78, -9, 16), (-68, -6, 12), (-52, -3, 9))
        bones["forearm_r"] = turn(t, -34, -36, -38, -40, -34, -24, -32, -42)
    else:
        bones["arm_" + other] = turn(t, (-30, -4, 9), (-36, -5, 10), (-42, -5, 11), (-58, -7, 13),
                                     (-76, -8, 15), (-88, -9, 16), (-70, -6, 12), (-52, -3, 9))
        bones["forearm_" + other] = turn(t, -42, -44, -46, -42, -32, -22, -30, -42)

    # Orejas / cresta echadas hacia atrás al pasar rozando el dintel superior (cero clipping!)
    if cid == "chica":
        bones["crest"] = turn(t, -6, -12, -16, -30, -34, -28, -24, -28)
    else:
        bones["ear_l"] = turn(t, (-10, 0, 6), (-16, 0, 7), (-22, 0, 8), (-38, 0, 10),
                              (-44, 0, 11), (-40, 0, 10), (-36, 0, 9), (-39, 0, 9))
        bones["ear_r"] = turn(t, (-12, 0, -7), (-18, 0, -8), (-24, 0, -9), (-40, 0, -12),
                              (-46, 0, -13), (-42, 0, -12), (-38, 0, -11), (-43, 0, -12))
    if cid == "bonnie":
        bones["ear_tip_l"] = turn(t, -10, -16, -24, -36, -42, -36, -30, -28)
        bones["ear_tip_r"] = turn(t, -12, -18, -26, -40, -46, -40, -34, -34)

    # Ojos blancos bien abiertos y dilatados (NUNCA rojos aquí).
    expression(bones, cid, (0.0, 0.15, 0.35, 0.65, L),
               (0.55, 0.42, 0.38, 0.42, 0.45),
               (1.35, 1.65, 1.75, 1.55, 1.35),
               (.18, .28, .32, .26, .20))
    return clip(L, bones, loop="hold_on_last_frame")


APAGON_MUSICA_LARGO = 45.1  # Duración de monastery_bells_apagon.ogg a pitch 1.0.
APAGON_MUSICA_INTERVALO = 5
APAGON_MUSICA_MAX = 20
APAGON_MUSICA_PROB_CORTE = .20
FOCO_APAGON_PERIODO = 3.2
FOCO_APAGON_CORTES = ((.62, .88), (1.49, 1.76), (2.42, 2.65))


def freddy_apagon(cid):
    """Pose bajo el dintel durante la melodía del apagón."""
    L = APAGON_MUSICA_LARGO if cid == "freddy" else 6.8

    # Asoma la cara bajo la hoja levantada (crouch suave -1.7 u).
    beats = (0.0, 0.45, 1.15, 1.95, 2.85, 3.70, 4.55, 5.45, 6.20, L)
    bones = {
        "pelvis": {"position": frames((0.0, 0.45, L), [(0, -1.3, 0.3), (0, -1.7, -0.35), (0, -1.7, -0.35)])},
        "arm_l": turn(beats, (-6, 0, -5), (-10, 0, -6), (-9, 0, -5), (-12, 0, -7), (-10, 0, -6),
                      (-8, 0, -5), (-11, 0, -6), (-9, 0, -5), (-10, 0, -6), (-10, 0, -6)),
        "forearm_l": fixed(-22),
        "arm_r": fixed(-10, 0, 6),
        "forearm_r": fixed(-24),
    }
    # Piernas plantadas con ligera flexión (IK) para que el torso baje natural sin flotar.
    brace(bones, L, 1.7, "l", 1.8)
    if cid == "freddy":
        quieto = (-9, 0, 0)
        bones["torso"] = turn((0, .45, L), (5, 0, 0), (11, 0, 0), (11, 0, 0))
        bones["head"] = turn(
            (0, .45, 1.30, 1.40, 1.51, 1.78, 7.62, 7.71, 7.80, 8.08, 14.02, 14.10, 14.19, 14.47, L),
            (-4, 0, 0), quieto, quieto, (-10, 7, -5), (-10, 6, -4), quieto,
            quieto, (-7, -8, 4), (-8, -6, 3), quieto,
            quieto, (-15, 2, 3), (-13, 1, 2), quieto, quieto,
        )
        bones["jaw"] = fixed(6)
        mic_arm(bones, beats, (-22, -24, -26, -25, -24, -26, -25, -24, -24, -24),
                (-56, -58, -60, -58, -57, -60, -58, -57, -58, -58), -16)
    else:
        bones["torso"] = turn(beats, (5, 0, 0), (11, -3, -1.5), (12, 2, 1), (11, 4, 2), (12, 1, .5),
                              (11, -4, -2), (12, -2, -1), (11, 3, 1.5), (11, -2, -1), (11, -3, -1.5))
        bones["head"] = turn(beats, (-4, 0, 0), (-9, 3, -3), (-10, -2, 4), (-9, -4, 5), (-11, -1, -2),
                             (-9, 4, -5), (-10, 2, -3), (-9, -3, 4), (-10, 2, -2), (-9, 3, -3))
        notes = (0, 8, 14, 20, 28, 36, 42, 48, 54, 62, 70, 78, 86, 94, 104, 112, 118, 124)
        accents = (18, 13, 16, 22, 12, 17, 13, 20, 14, 19, 16, 12, 20, 14, 22, 13, 17, 23)
        tiempos, apertura = [], []
        for tick, acento in zip(notes, accents):
            s = tick / 20.0
            tiempos.extend((s, s + .08, s + .16, s + .25))
            apertura.extend((4, acento, acento - 2, 4))
        bones["jaw"] = turn((*tiempos, L), *apertura, 4)
    if cid == "bonnie":
        guitar_grip(bones, (0.0, L), (5.85, 5.85), (-.3, -.3))
    elif cid == "chica":
        tray_arm(bones, (0.0, L), (-16, -16), (-71, -71))
    elif cid == "foxy":
        bones["arm_r"] = fixed(-16, -6, 9)
        bones["forearm_r"] = fixed(-50)
    if cid == "freddy":
        expression(bones, cid, (0,), (.62,), (1.42,), (.08,))
    else:
        expression(bones, cid, (0.0, 2.2, 2.30, 2.42, 5.2, 5.30, 5.42, L),
                   (0.62, 0.62, 4.9, 0.62, 0.62, 4.9, 0.62, 0.62),
                   (1.42, 1.42, 0.0, 1.45, 1.42, 0.0, 1.45, 1.42),
                   (.08, .08, 0.0, .10, .08, 0.0, .10, .08))
    return clip(L, bones, loop="hold_on_last_frame" if cid == "freddy" else True)


def build_animations(scales=None, bulks=None, hand=1.0):
    global HAND
    scales = scales or {}
    BULK.clear()
    BULK.update(bulks or {})
    HAND = hand
    animations = {"animation.fnaf1.anim_orientar": {"loop": True, "bones": {
        "orient": {"rotation": [0, "q.property('fnaf1:yaw') - q.body_y_rotation", 0]},
        "head_aim": {"rotation": ["q.property('fnaf1:head_pitch')", "q.property('fnaf1:head_yaw')", 0]},
    }}}
    stage = dict(zip(CAST, (stage_freddy, stage_bonnie, stage_chica, stage_foxy)))
    for cid in CAST:
        scale = scales.get(cid, 1.0)
        clips = (stage[cid](), walk(cid, scale), run(cid, scale), camera(cid), window(cid), jumpscare(cid, scale),
                 golpe(cid, scale), apagado(cid), despertar(cid), acercon(cid, scale),
                 entrar_puerta(cid, scale), freddy_apagon(cid))
        for alias, animation in zip(animation_ids(cid).values(), clips):
            for bone in animation["bones"].values():
                for key, position in bone.get("position", {}).items():
                    bone["position"][key] = vector([component * scale for component in position])
            animations[alias] = animation
    return {"format_version": "1.8.0", "animations": animations}
