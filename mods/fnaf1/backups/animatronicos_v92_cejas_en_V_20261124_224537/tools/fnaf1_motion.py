"""Bedrock client clips. All foot placement and guitar fingering are baked at build time."""

from math import acos, atan2, degrees, hypot, sqrt


CAST = ("freddy", "bonnie", "chica", "foxy")
STATES = ("stage", "walk", "run", "cam", "window", "jumpscare")

# v9.2: traslados de zona a zona a la carrera (bloques por tick). Los tiempos de la IA no cambian;
# solo el viaje entre nodos es veloz. El ciclo de la corrida se hornea para esta velocidad.
RUN_SPEED = {"freddy": .26, "bonnie": .32, "chica": .29, "foxy": .42}
# Caminata lenta (Pirate Cove, apagón): avance por pisada / 0.7 bloques, una pisada cada 14 ticks.
WALK_SPEED = {"freddy": .80, "bonnie": .96, "chica": .88, "foxy": .96}
RUN_STRIDE = 19.5   # unidades de modelo: pierna casi extendida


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
    upper_length, lower_length, offset = 5.0, 5.25, sign * 0.7
    shoulder, elbow = [], []
    for x, y, z in targets:
        dx, drop = x - sign * 6.3, 25 - y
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
    brace(bones, 5.4, 1.6, "r", 3.3)
    return clip(5.4, bones)


# Foot coordinates are relative to the hip. During contact, z advances
# linearly against the entity's travel. The second foot follows half a cycle later.
GAIT_PHASE = (0, .075, .18, .32, .42, .5, .575, .68, .82, .92, 1)
WALK_SWING = (-.50, -.35, -.14, .14, .34, .50, .42, .13, -.30, -.49)
RUN_SWING = (-.50, -.35, -.14, .14, .34, .50, .38, .02, -.39, -.54)


def gait_legs(bones, t, stride, running):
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
    gait_legs(bones, [p * length for p in GAIT_PHASE], min(14, speed * 16 * .7 / scale), False)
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
    # v9.2: cabeza más ladeada, boca entreabierta y torso encorvado hacia el lente; el mentón baja
    # un poco para que mire desde debajo de las cejas.
    roll = {"freddy": -6, "bonnie": 14, "chica": -15, "foxy": 10}[cid]
    aperture = {"freddy": 9, "bonnie": 14, "chica": 18, "foxy": 24}[cid]
    hunch = {"freddy": 7, "bonnie": 9, "chica": 8, "foxy": 12}[cid]
    chin = 4 - hunch
    hold = length * .62
    t = (0, hold, hold+.075, hold+.16, hold+.32, length)
    bones = {
        "torso": turn(t, (hunch,0,0),(hunch,0,0),(hunch+1.5,0,0),(hunch,0,0),(hunch,0,0),(hunch,0,0)),
        "head": turn(t, (chin,0,roll),(chin,0,roll),(chin-1,2,roll+5),(chin+1,-1,roll-1),
                     (chin,0,roll),(chin,0,roll)),
        "jaw": turn(t, aperture,aperture,aperture+7,aperture+2,aperture,aperture),
        "arm_l": fixed(-12,0,-9), "forearm_l": fixed(-24),
        "arm_r": fixed(-12,0,9), "forearm_r": fixed(-25),
    }
    carry(bones, cid, length)
    return clip(length, bones)


def window(cid):
    length = 4.7
    side = -1 if cid in ("bonnie", "foxy") else 1
    lean = {"freddy": 10, "bonnie": 14, "chica": 15, "foxy": 18}[cid]
    aperture = {"freddy": 12, "bonnie": 16, "chica": 20, "foxy": 28}[cid]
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
    ear = "crest" if cid == "chica" else "ear_r"
    bones[ear] = turn(t, -3,-3,-3,-3,8,-6,-3,-3)
    brace(bones, length, 1.3 if cid == "foxy" else .7, "r" if side == -1 else "l", 2.4)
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
    return clip(1.3, bones, loop="hold_on_last_frame")


def build_animations(scales=None):
    scales = scales or {}
    animations = {"animation.fnaf1.anim_orientar": {"loop": True, "bones": {
        "orient": {"rotation": [0, "q.property('fnaf1:yaw') - q.body_y_rotation", 0]},
        "head_aim": {"rotation": ["q.property('fnaf1:head_pitch')", "q.property('fnaf1:head_yaw')", 0]},
    }}}
    stage = dict(zip(CAST, (stage_freddy, stage_bonnie, stage_chica, stage_foxy)))
    for cid in CAST:
        scale = scales.get(cid, 1.0)
        clips = (stage[cid](), walk(cid, scale), run(cid, scale), camera(cid), window(cid), jumpscare(cid, scale))
        for alias, animation in zip(animation_ids(cid).values(), clips):
            for bone in animation["bones"].values():
                for key, position in bone.get("position", {}).items():
                    bone["position"][key] = vector([component * scale for component in position])
            animations[alias] = animation
    return {"format_version": "1.8.0", "animations": animations}
