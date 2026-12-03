"""Segmented costume shells over an articulated steel chassis. Coordinates are in model units."""


def build_body(m, cid):
    m.bone("pelvis", "orient", (0, 15, 0))
    m.bone("torso", "pelvis", (0, 18, 0))
    m.bone("neck", "torso", (0, 27, 0))
    m.bone("head_aim", "neck", (0, 29, 0))
    m.bone("head", "head_aim", (0, 29, 0))

    # The belt bearing and neck spindle show through the gaps, even in profile.
    m.box("pelvis", (0, 17.45, .15), (3.3, 2.2, 2.7), "joint")
    m.box("pelvis", (0, 17.65, .15), (3.8, .45, 3.1), "steel")
    m.box("neck", (0, 28.0, .35), (2.05, 2.9, 1.95), "steel")
    for y in (27.25, 28.45):
        m.box("neck", (0, y, .35), (2.55, .46, 2.35), "joint")
    for s in (-1, 1):
        m.box("neck", (.73*s, 28.1, -.81), (.38, 2.3, .4), "chrome")
    if cid == "foxy":
        _pirate_torso(m)
    else:
        _plush_torso(m, cid)
    for side, sign in (("r", -1), ("l", 1)):
        _leg(m, cid, side, sign)
        _arm(m, cid, side, sign)


def _plush_torso(m, cid):
    # The shoulder yoke, barrel and hip guard each stop short of the adjacent joint.
    chest, waist, depth, hip = {
        "freddy": (10.6, 9.45, 6.75, 8.95),
        "bonnie": (9.75, 8.1, 6.0, 8.1),
        "chica": (9.85, 10.15, 6.95, 9.3),
    }[cid]
    m.roundbox("pelvis", (0, 16.45, .15), (hip*.86, 1.05, 5.08), "fur")
    m.roundbox("pelvis", (0, 15.46, .1), (hip, 1.42, 5.75), "fur")
    m.roundbox("pelvis", (0, 14.46, .12), (hip*.81, .97, 5.00), "fur")
    m.roundbox("pelvis", (0, 13.88, .15), (hip*.56, .38, 4.12), "fur_dark")
    m.roundbox("torso", (0, 18.65, .04), (waist*.84, 1.04, depth-1.1), "fur")
    m.roundbox("torso", (0, 19.92, .02), (waist, 1.65, depth-.58), "fur")
    m.roundbox("torso", (0, 22.33, .1), (chest, 3.56, depth), "fur")
    m.roundbox("torso", (0, 24.92, .17), (chest-.52, 2.0, depth-.34), "fur")
    m.roundbox("torso", (0, 26.25, .25), (chest-2.1, .92, depth-1.04), "fur")
    if cid == "chica":
        _bib(m, depth)
    else:
        # Inset oval nap patch, broad at the equator and pinched under the bow.
        z = -depth/2
        for y, w, h, inset in [(18.97, 4.45, .92, .23),
                                (20.0, 6.0, 1.24, .07),
                                (21.76, 6.8, 2.34, -.12),
                                (23.47, 5.85, 1.18, -.09),
                                (24.27, 4.25, .57, .01)]:
            m.roundbox("torso", (0, y, z+inset), (w, h, .9), "belly")
        _bowtie(m, -depth/2-.27, "hat" if cid == "freddy" else "red")
        if cid == "freddy":
            for y in (22.85, 20.95):
                m.roundbox("torso", (0, y, z-.65), (.72, .72, .33), "hat")
                m.box("torso", (-.12, y+.13, z-.825), (.19, .11, .06), "steel")


def _bowtie(m, z, fabric):
    for s in (-1, 1):
        for row in (-1, 1):
            m.box("torso", (1.40*s, 25.3+row*.27, z), (2.18, .61, .62),
                  fabric, rot=(0, 8*s, -19*s*row))
        m.box("torso", (2.31*s, 25.30, z+.06), (.55, 1.76, .65), fabric)
    m.roundbox("torso", (0, 25.3, z-.25), (1.16, 1.34, .76), fabric)


def _bib(m, depth):
    # One continuous front face for the complete illustrated bib panel.
    for s in (-1, 1):
        m.box("torso", (2.87*s, 25.87, -1.95), (1.23, .40, 3.33),
              "bib", rot=(-21, 0, -8*s))
    z = -depth/2-.22
    m.box("torso", (0, 22.79, z), (7.55, 5.25, .51), "bib", front="bib_print")
    m.box("torso", (0, 19.93, z+.12), (6.06, .49, .46), "bib")
    m.box("torso", (0, 19.55, z+.21), (4.2, .31, .40), "bib")
    m.box("torso", (0, 26.29, 2.43), (1.53, .92, .8), "bib")
    for s in (-1, 1):
        m.box("torso", (1.04*s, 25.45, 2.96), (.59, 1.95, .28),
              "bib", rot=(0, 0, -25*s))


def _pirate_torso(m):
    m.roundbox("pelvis", (0, 15.52, .13), (8.5, 2.85, 5.25), "pants")
    m.roundbox("pelvis", (0, 16.98, .13), (8.2, .58, 5.02), "cloth")
    m.box("pelvis", (-.2, 16.98, -2.5), (1.6, .76, .37), "brass")
    m.box("pelvis", (-.2, 16.98, -2.71), (.83, .34, .09), "pants")
    # Ribs bridge a central gap all the way to the back; no solid torso behind them.
    m.box("torso", (0, 22.25, .94), (1.68, 8.2, 1.63), "joint")
    for y in (19.25, 21.25, 23.25, 25.25):
        m.box("torso", (0, y, .94), (2.22, .59, 2.0), "steel")
    m.roundbox("torso", (0, 25.62, .25), (8.85, 1.68, 5.52), "fur")
    m.box("torso", (0, 23.35, 2.55), (5.95, 3.85, .87), "fur_dark")
    for s in (-1, 1):
        m.box("torso", (3.78*s, 22.16, .38), (1.5, 5.98, 4.18),
              "fur", rot=(0, 0, -5*s))
        m.box("torso", (3.38*s, 19.48+(.54 if s == 1 else 0), -.96),
              (1.25, 2.29, 2.03), "fur_dark", rot=(0, 12*s, -11*s))
        for i in range(3):
            y = 20.25 + 1.65*i
            m.box("torso", (2.20*s, y, -1.33), (3.2, .48, .68),
                  "steel" if i == 1 else "chrome", rot=(0, -17*s, (12-i*4)*s))
        m.box("torso", (1.50*s, 22.05, .32), (.46, 6.14, .54),
              "wire" if s == -1 else "brass", rot=(0, 0, 7*s))
    # Unequal tatters frame the opening, leaving the low left ribs in silhouette.
    m.box("torso", (-2.84, 24.65, -2.02), (2.8, 2.07, 1.06),
          "fur", rot=(0, -12, 13))
    m.box("torso", (2.72, 23.79, -1.98), (2.4, 3.45, 1.14),
          "fur", rot=(0, 18, -14))
    m.roundbox("torso", (-.65, 18.86, .22), (4.7, 1.29, 3.95), "fur_dark")


def _leg(m, cid, side, s):
    x = 2.85*s
    leg, shin, foot, piston = (f"{name}_{side}" for name in ("leg","shin","foot","piston"))
    m.bone(leg, "pelvis", (x, 15, 0))
    m.bone(shin, leg, (x, 8, 0))
    m.bone(foot, shin, (x, 2, 0))
    m.bone(piston, shin, (x, 7, 0))

    # A projecting axle on the bend axis keeps the knee readable from either side.
    m.box(leg, (x, 14.13, 0), (2.55, 2.12, 2.35), "joint")
    m.box(shin, (x, 8.0, 0), (3.48, 1.62, 1.91), "joint")
    m.box(shin, (x+1.72*s, 8.0, 0), (.26, 1.04, 1.11), "chrome")
    m.box(shin, (x+1.88*s, 8.0, 0), (.12, .29, .58), "black")
    m.box(shin, (x, 2.14, 0), (2.22, 1.38, 2.1), "steel")
    width = {"freddy":4.46, "bonnie":3.97, "chica":4.38, "foxy":3.78}[cid]
    thigh = "pants" if cid == "foxy" else "fur"
    m.roundbox(leg, (x-.13*s, 13.75, .03), (width*.73, 1.28, 3.72), thigh)
    m.roundbox(leg, (x+.03*s, 12.57, .13), (width, 1.93, 4.48), thigh)
    m.roundbox(leg, (x+.02*s, 10.95, .10), (width*.94, 1.62, 4.17), thigh)
    m.roundbox(leg, (x, 9.65, -.06), (width*.78, 1.17, 3.65), thigh)
    if cid == "foxy":
        # The trousers terminate in uneven strips above the bare knee.
        for dx, y, z, angle in [(-1.1, 9.15, -1.48, 9), (.67, 8.97, -1.65, -13),
                                (1.4, 9.18, .64, 15)]:
            m.box(leg, (x+dx*s, y, z), (.78, 1.69, .51), "pants", rot=(0, 0, angle*s))
        m.box(shin, (x, 4.86, .45), (.89, 4.95, 1.14), "joint")
        m.box(shin, (x-.84*s, 4.21, -.63), (.98, 2.84, .98), "steel")
        m.box(piston, (x-.84*s, 6.36, -.63), (.48, 2.49, .51), "chrome")
        m.box(shin, (x+.76*s, 5.12, .36), (.54, 4.65, .55), "chrome")
        m.box(shin, (x+.86*s, 4.66, .89), (.29, 4.16, .29), "wire", rot=(0, 0, 7*s))
        m.box(shin, (x, 2.88, .05), (2.52, .62, 2.01), "joint")
    else:
        shin_mat = "orange" if cid == "chica" else "fur"
        calf_w = width - (.82 if cid == "chica" else .36)
        m.roundbox(shin, (x, 6.77, -.03), (calf_w*.84, 1.00, 3.48), shin_mat)
        m.roundbox(shin, (x+.09*s, 5.72, .03), (calf_w, 1.58, 3.96), shin_mat)
        m.roundbox(shin, (x, 4.44, -.04), (calf_w*.90, 1.22, 3.61), shin_mat)
        m.roundbox(shin, (x-.07*s, 3.49, -.14), (calf_w*.73, .85, 3.17), shin_mat)
        m.box(shin, (x, 5.03, 1.90), (1.0, 3.08, .85), "steel")
        m.box(piston, (x, 6.7, 1.89), (.53, 1.67, .5), "chrome")

    if cid in ("foxy","chica"):
        _three_toes(m, cid, foot, x)
    else:
        m.roundbox(foot, (x, .51, -.98), (width+.49, 1.02, 5.76), "fur_dark")
        m.roundbox(foot, (x, 1.31, -.70), (width+.27, 1.17, 4.96), "fur")
        for dx in (-1.44, 0, 1.44):
            m.roundbox(foot, (x+dx, 1.03, -3.03+abs(dx)*.18),
                       (1.48, 1.27, 1.95), "fur")


def _three_toes(m, cid, foot, x):
    pirate = cid == "foxy"
    material = "steel" if pirate else "orange"
    m.roundbox(foot, (x, 1.0, -.08), (3.31, 1.45, 3.08), material)
    if pirate:
        m.box(foot, (x, .28, .40), (2.74, .56, 2.5), "joint")
    for i in (-1, 0, 1):
        # Fan forward from the axle. The middle toe extends past the outside pair.
        end_x = x+1.56*i
        z = -2.39+abs(i)*.28
        m.box(foot, (x+1.24*i, .67, z), (.93 if pirate else 1.34, 1.06, 3.08),
              material, rot=(0, -14*i, 0))
        m.box(foot, (end_x, .42, z-1.52), (.73 if pirate else .97, .84, 1.16),
              "chrome" if pirate else "claw", rot=(0, -14*i, 0))
        if pirate:
            m.box(foot, (x+1.29*i, 1.21, z-.12), (.53, .19, .74),
                  "joint", rot=(0, -14*i, 0))


def _arm(m, cid, side, s):
    arm, forearm, hand = (f"{name}_{side}" for name in ("arm","forearm","hand"))
    x = 7*s
    m.bone(arm, "torso", (6.3*s, 25, 0))
    m.bone(forearm, arm, (x, 20, 0))
    m.bone(hand, forearm, (x, 15.5, 0))
    m.box(arm, (6.04*s, 24.96, .15), (2.91, 1.93, 2.07), "joint")
    m.box(arm, (7.37*s, 24.98, .13), (.57, 1.39, 1.47), "steel")
    m.box(forearm, (x, 20, .09), (2.67, 1.40, 1.49), "joint")
    m.box(forearm, (x+1.36*s, 20, .09), (.27, .92, 1.1), "chrome")
    m.box(hand, (x, 15.5, -.02), (1.64, 1.30, 1.60), "steel")
    if cid == "foxy":
        m.box(arm, (6.83*s, 22.49, .21), (1.18, 4.64, 1.3), "joint")
        m.box(arm, (7.55*s, 22.63, -.23), (.42, 3.94, .48), "chrome")
        m.roundbox(arm, (6.84*s, 23.93, .04), (3.13, 1.63, 3.36), "fur")
        m.box(arm, (7.65*s, 22.37+(s*.3), .60), (1.03, 2.4, 2.59),
              "fur_dark", rot=(0, 8*s, 10*s))
        m.box(forearm, (x, 17.86, .26), (.97, 3.93, 1.06), "joint")
        m.box(forearm, (x-.66*s, 17.91, -.18), (.41, 3.91, .41), "chrome")
        m.box(forearm, (x+.55*s, 17.88, .15), (.31, 3.43, .37), "brass")
        m.box(forearm, (x+.65*s, 18.48+(s*.25), .48), (1.07, 2.01, 2.29),
              "fur", rot=(0, 9*s, 11*s))
        if side == "r":
            return
    else:
        w = {"freddy":3.72, "bonnie":3.30, "chica":3.68}[cid]
        m.roundbox(arm, (6.72*s, 24.78, .17), (w*.78, 1.12, w*.89), "fur")
        m.roundbox(arm, (6.96*s, 23.55, .18), (w+.37, 1.88, w+.50), "fur")
        m.roundbox(arm, (x, 22.20, .08), (w*.94, 1.31, w+.12), "fur")
        m.roundbox(arm, (x, 21.38, .10), (w*.78, .73, w*.86), "fur")
        m.roundbox(forearm, (x, 19.07, .02), (w*.80, .88, w*.83), "fur")
        m.roundbox(forearm, (x, 17.96, .10), (w, 1.72, w+.04), "fur")
        m.roundbox(forearm, (x, 16.77, -.03), (w*.86, .94, w-.38), "fur")
        m.roundbox(forearm, (x, 16.25, -.02), (w*.73, .42, w-.69), "fur_dark")
    _fingers(m, cid, side, s, hand, x)


def _fingers(m, cid, side, s, hand, x):
    pirate = cid == "foxy"
    glove = "joint" if pirate else "fur"
    fingers, thumb = f"fingers_{side}", f"thumb_{side}"
    if cid == "chica" and side == "l":
        # Palm up beneath the cupcake platter, fingers extended under its rim.
        m.roundbox(hand, (x, 14.53, -.85), (2.73, .89, 2.70), glove)
        m.bone(fingers, hand, (x, 14.53, -1.68))
        m.bone(thumb, hand, (x-1.08*s, 14.53, -.76))
        for n in (-1, 0, 1):
            m.box(fingers, (x+n*.88, 14.66, -2.34), (.74, .58, 1.57),
                  glove, rot=(0, -5*n, 0))
        m.box(thumb, (x-1.43*s, 14.57, -1.15), (.89, .66, 1.12),
              "fur_light", rot=(0, 24*s, 0))
        return
    m.roundbox(hand, (x, 14.69, -.12), (2.64, 1.69, 2.18), glove)
    m.bone(fingers, hand, (x, 14.12, -.25))
    m.bone(thumb, hand, (x-1.08*s, 14.87, -.52))
    for n in (-1, 0, 1):
        finger_x = x+n*.86
        extra = .26 if n == 0 else 0
        m.box(fingers, (finger_x, 13.49, -.23), (.73, 1.36+extra, .91),
              "steel" if pirate else glove, rot=(-9, 0, 3*n))
        m.box(fingers, (finger_x, 12.85-extra*.6, -.67), (.66, .72, .87),
              "chrome" if pirate else "fur_light", rot=(-31, 0, 0))
    m.box(thumb, (x-1.32*s, 14.43, -.72), (.84, 1.42, .91),
          "steel" if pirate else glove, rot=(-22, 0, -21*s))
    m.box(thumb, (x-1.45*s, 13.99, -1.12), (.74, .69, .81),
          "chrome" if pirate else "fur_light", rot=(-35, 0, 0))
