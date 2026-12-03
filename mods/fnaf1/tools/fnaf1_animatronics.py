"""Generate the FNAF 1 Bedrock cast. Run from any directory with Python and Pillow."""

import argparse
from itertools import product
import json
from math import cos, radians, sin, sqrt
from pathlib import Path
import re

from PIL import Image

from fnaf1_atlas import REGIONS, paint_atlas
from fnaf1_body import build_body
from fnaf1_motion import FOCO_APAGON_CORTES, FOCO_APAGON_PERIODO
from fnaf1_portraits import build_portrait


MOD = Path(__file__).resolve().parents[1] / "mod-fnaf1"
BP, RP = MOD / "BP", MOD / "RP"
# Standing height including hat, ears or crest, in model units (16 = 1 block).
# v10: gigantes de ~3.3 bloques. Los dinteles de los pasillos dejan 48 unidades (3 bloques): al correr van
# inclinados y pasan por debajo. En las paradas hay 4-5 bloques libres. En el apagón Freddy se para dentro
# del marco de la puerta izquierda (dintel a 4.0): sus ojos quedan justo por debajo y el sombrero se
# esconde en el marco. Foxy se encorva dentro de Pirate Cove (techo con estrella colgante a 3 bloques).
HEIGHT = {"freddy": 52.8, "bonnie": 54.0, "chica": 52.0, "foxy": 52.0}
# Volumen del cuerpo en X/Z alrededor del eje (hombros anchos, pecho y cadera profundos). La cabeza no
# crece: queda proporcionalmente más chica y el cuerpo se lee enorme.
BULK = {"freddy": 1.22, "bonnie": 1.14, "chica": 1.20, "foxy": 1.12}
# Grosor extra de cada segmento alrededor de su propia articulación (no corre las articulaciones).
LIMB = {"arm": 1.16, "forearm": 1.16, "leg": 1.12, "shin": 1.12, "piston": 1.12, "foot": 1.12}
# Manazas: mano, dedos y lo que sostienen (micrófono, gancho, bandeja) crecen desde la muñeca.
HAND = 1.25
NAMES = {"freddy": "Freddy Fazbear", "bonnie": "Bonnie the Bunny",
         "chica": "Chica the Chicken", "foxy": "Foxy the Pirate"}
STATES = ("stage", "walk", "run", "cam", "window", "jumpscare", "golpe", "apagado", "despertar", "acercon",
          "entrar_puerta", "freddy_apagon")
CONTROLLER = "controller.animation.fnaf1_animatronic"
RENDER = "controller.render.fnaf1_animatronic"
FACES = ("north", "south", "west", "east", "up", "down")
FACE_NORMALS = ((0, 0, -1), (0, 0, 1), (-1, 0, 0), (1, 0, 0), (0, 1, 0), (0, -1, 0))
NIVELES_FOCO = (0.19, 0.29, 0.41, 0.55, 0.70, 0.85, 1.00, 1.16)


def write_json(path, data, compact_vectors=False):
    path.parent.mkdir(parents=True, exist_ok=True)
    encoded = json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False)
    if compact_vectors:
        encoded = re.sub(r'\[\s*(-?[\d.]+(?:,\s*-?[\d.]+)*)\s*\]',
                         lambda m: "[" + ", ".join(n.strip() for n in m[1].split(",")) + "]",
                         encoded)
        encoded = re.sub(r'\{\s*"uv": (\[[^\]]+\]),\s*"uv_size": (\[[^\]]+\])\s*\}',
                         r'{"uv": \1, "uv_size": \2}', encoded)
    path.write_text(encoded + "\n", encoding="utf-8")


def scaled(values, factor):
    return [round(v*factor, 5) for v in values]


class Model:
    head_width_factor = 1.09

    def __init__(self):
        self.bones = {}
        self.bone("root", None, (0, 0, 0))
        self.bone("orient", "root", (0, 0, 0))

    def bone(self, name, parent, pivot):
        if name in self.bones or (parent and parent not in self.bones):
            raise ValueError(f"Invalid bone hierarchy at {name} -> {parent}")
        data = {"name": name, "pivot": list(pivot)}
        if parent:
            data["parent"] = parent
        self.bones[name] = data

    def box(self, bone, center, size, material, *, rot=None, pivot=None, front=None):
        origin = [c-d/2 for c,d in zip(center,size)]
        width,height,depth = size
        face_sizes = ((width,height), (width,height), (depth,height),
                      (depth,height), (width,depth), (width,depth))
        uv = {}
        for index,(face, (w,h)) in enumerate(zip(FACES,face_sizes)):
            decal = front if face == "north" else None
            if bone.startswith(("leg_", "shin_", "arm_", "forearm_")) and height >= 1.9:
                if material == "fur" and face in ("north","south") and not decal:
                    decal = "suit_panel" if face == "north" else "suit_back"
                if material == "pants" and face == "north" and not decal:
                    decal = "denim_panel"
            u,v,sw,sh = REGIONS[decal or material]
            if not decal:
                # Cut the face to its own aspect ratio and texel density. Offsets
                # depend on placement, giving matching suit parts individual wear.
                uw, vh = min(sw,max(1,round(w*3))), min(sh,max(1,round(h*3)))
                u += (round(center[0]*3 + center[2]*5) + 5*index) % (sw-uw+1)
                v += (round(-center[1]*3 + center[2]*2) + 3*index) % (sh-vh+1)
                sw,sh = uw,vh
            uv[face] = {"uv": [u,v], "uv_size": [sw,sh]}
        cube = {"origin": origin, "size": list(size), "uv": uv}
        if rot and any(rot):
            cube.update(rotation=list(rot), pivot=list(pivot if pivot is not None else center))
        self.bones[bone].setdefault("cubes", []).append(cube)

    def roundbox(self, bone, center, size, material, *, front=None):
        # Three adjoining strips cut the four plan-view corners. The continuous
        # narrower front is also available as a single printable UV island.
        x,y,z = center
        w,h,d = size
        bevel = min(w*.14, d*.19)
        self.box(bone, center, (w,h,d-2*bevel), material)
        for sign in (-1,1):
            self.box(bone, (x,y,z+sign*(d-bevel)/2), (w-2*bevel,h,bevel),
                     material, front=front if sign==-1 else None)

    def faceted(self, bone, center, size, material, *, corner=.22, front=None):
        """Octagonal suit cross-section with a flat face for a belly or muzzle."""
        x,y,z = center
        w,h,d = size
        cut = min(w,d)*corner
        self.box(bone, center, (w,h,d-2*cut), material)
        for side in (-1,1):
            self.box(bone, (x,y,z+side*(d-cut)/2), (w-2*cut,h,cut),
                     material, front=front if side==-1 else None)
        # Only one vertical face of each diamond is outside the central strips.
        # Inset its two caps a fraction to avoid coincident horizontal surfaces.
        for sx,sz in product((-1,1), repeat=2):
            p = (x+sx*(w/2-cut), y, z+sz*(d/2-cut))
            self.box(bone, p, (cut*sqrt(2),h*.994,cut*sqrt(2)),
                     material, rot=(0,45,0))

    def finish(self, cid):
        # Broader masks sit forward of the shoulder yoke, with both lenses,
        # jaw bearings and ear pivots remaining in the same anatomical space.
        head_bones = {"head"}
        for name,bone in self.bones.items():
            if bone.get("parent") in head_bones:
                head_bones.add(name)
            if name in head_bones:
                bone["pivot"][0] *= self.head_width_factor
                for cube in bone.get("cubes", ()):
                    for key in ("origin","size","pivot"):
                        if key in cube:
                            cube[key][0] *= self.head_width_factor
        bulk = BULK[cid]
        for name,bone in self.bones.items():
            if name in head_bones:
                continue
            bone["pivot"][0] *= bulk
            bone["pivot"][2] *= bulk
            for cube in bone.get("cubes", ()):
                for key in ("origin","size","pivot"):
                    if key in cube:
                        cube[key][0] *= bulk
                        cube[key][2] *= bulk
        self._limbs()
        self._hands()
        cubes = [c for b in self.bones.values() for c in b.get("cubes",())]
        height = max(top(c) for c in cubes)
        factor = HEIGHT[cid] / height
        for bone in self.bones.values():
            bone["pivot"] = scaled(bone["pivot"],factor)
        for cube in cubes:
            for key in ("origin","size","pivot"):
                if key in cube:
                    cube[key] = scaled(cube[key], factor)
            if "rotation" in cube:
                cube["rotation"] = scaled(cube["rotation"],1)
        description = {"identifier": f"geometry.fnaf1_{cid}", "texture_width": 128,
                       "texture_height": 128, "visible_bounds_width": 5.0,
                       "visible_bounds_height": 5.0, "visible_bounds_offset": [0,1.8,0]}
        return factor, {"format_version":"1.12.0", "minecraft:geometry":[
            {"description":description, "bones":list(self.bones.values())}]}

    def _limbs(self):
        """Engrosa brazos, piernas y pies en X/Z alrededor del pivote de cada hueso."""
        for name, bone in self.bones.items():
            if not name.endswith(("_l", "_r")):
                continue
            k = LIMB.get(name.rsplit("_", 1)[0])
            if not k:
                continue
            px, _, pz = bone["pivot"]
            for cube in bone.get("cubes", ()):
                for key in ("origin", "pivot"):
                    if key in cube:
                        cube[key][0] = px + (cube[key][0] - px) * k
                        cube[key][2] = pz + (cube[key][2] - pz) * k
                cube["size"][0] *= k
                cube["size"][2] *= k

    def _hands(self):
        """Escala uniforme desde la muñeca de la mano y de todo lo que cuelga de ella."""
        for side in ("l", "r"):
            root = f"hand_{side}"
            if root not in self.bones:
                continue
            centre = self.bones[root]["pivot"]
            group = {root}
            for name, bone in self.bones.items():   # los hijos siempre se crean después del padre
                if bone.get("parent") in group:
                    group.add(name)
            for name in group:
                bone = self.bones[name]
                if name != root:
                    bone["pivot"] = [c + (v - c) * HAND for v, c in zip(bone["pivot"], centre)]
                for cube in bone.get("cubes", ()):
                    for key in ("origin", "pivot"):
                        if key in cube:
                            cube[key] = [c + (v - c) * HAND for v, c in zip(cube[key], centre)]
                    cube["size"] = [v * HAND for v in cube["size"]]


def top(cube):
    """Highest corner after the cube's Bedrock bind-pose rotation."""
    ox,oy,oz = cube["origin"]
    w,h,d = cube["size"]
    if "rotation" not in cube:
        return oy+h
    px,py,pz = cube["pivot"]
    rx,ry,rz = (radians(v*s) for v,s in zip(cube["rotation"],(-1,1,-1)))
    ys = []
    for x,y,z in product((ox-px,ox+w-px),(oy-py,oy+h-py),(oz-pz,oz+d-pz)):
        yz = y*cos(rx)-z*sin(rx)
        zz = y*sin(rx)+z*cos(rx)
        xx = x*cos(ry)+zz*sin(ry)
        ys.append(py+xx*sin(rz)+yz*cos(rz))
    return max(ys)


def bp_entity(cid):
    properties = {
        "fnaf1:estado": {"type":"int","range":[0,11],"default":0,"client_sync":True},
        **{f"fnaf1:{k}": {"type":"float", "range":[-limit,limit], "default":0.0,
                          "client_sync":True}
           for k,limit in (("yaw",180.0),("head_yaw",75.0),("head_pitch",45.0))},
        "fnaf1:en_sombra": {"type":"bool","default":False,"client_sync":True},
        "fnaf1:luz_pasillo": {"type":"int","range":[0,16],"default":0,"client_sync":True},
    }
    if cid == "freddy":
        properties["fnaf1:fase_apagon"] = {"type":"int","range":[0,4],"default":0,"client_sync":True}
    return {"format_version":"1.21.50","minecraft:entity":{
        "description":{"identifier":f"fnaf1:{cid}","is_spawnable":True,
                       "is_summonable":True,"properties":properties},
        "components":{
            "minecraft:type_family":{"family":["fnaf1_animatronic",cid,"inanimate"]},
            "minecraft:collision_box":{"width":1.0,"height":3.3},
            "minecraft:health":{"value":999,"max":999},
            "minecraft:damage_sensor":{"triggers":[{"cause":"all","deals_damage":"no"}]},
            "minecraft:physics":{"has_gravity":False,"has_collision":False},
            "minecraft:pushable":{"is_pushable":False,"is_pushable_by_piston":False},
            "minecraft:knockback_resistance":{"value":1.0},
            "minecraft:fire_immune":{},"minecraft:persistent":{},
        }}}


def separate_catchlights(geo, cid):
    """Las pupilas brillantes (eye_glint_l / eye_glint_r) llevan su propia cadena de huesos animados en
    el mismo archivo: así parpadeos, escalas y giros de cabeza también las mueven."""
    main = geo["minecraft:geometry"][0]
    by_name = {b["name"]:b for b in main["bones"]}
    glints = [b for b in main["bones"] if b["name"].startswith("eye_glint") and b.get("cubes")]
    keep = {}
    for glint in glints:
        bone = glint
        while bone:
            keep.setdefault(bone["name"], {k:v for k,v in bone.items() if k != "cubes"})
            bone = by_name.get(bone.get("parent"))
    for glint in glints:
        keep[glint["name"]]["cubes"] = glint.pop("cubes")
    geo["minecraft:geometry"].append({
        "description":{**main["description"], "identifier":f"geometry.fnaf1_{cid}_pupilas"},
        "bones":[keep[b["name"]] for b in main["bones"] if b["name"] in keep]})


def preparar_geometrias_apagon(geo, atlas):
    """Separa la cabeza iluminada del cuerpo en sombra, sin emitir luz al mapa."""
    main = geo["minecraft:geometry"][0]
    ancho, alto = atlas.size
    atlas_foco = Image.new("RGB", (ancho, alto * len(NIVELES_FOCO)))
    for nivel, intensidad in enumerate(NIVELES_FOCO):
        canales = [min(255, round(valor * intensidad * calidez))
                   for calidez in (1.19, 1.00, 0.78) for valor in range(256)]
        atlas_foco.paste(atlas.point(canales), (0, alto * nivel))
    atlas_foco.save(RP/"textures/fnaf1/entity/freddy_cabeza_apagon.png")
    # Conserva un contorno tenue en el propio atlas, incluso si el motor cambia el tinte de la entidad.
    tonos_sombra = [round(valor * 0.065 + relleno) for relleno in (1, 2, 3) for valor in range(256)]
    atlas.point(tonos_sombra).save(RP/"textures/fnaf1/entity/freddy_cuerpo_apagon.png")

    por_nombre = {b["name"]: b for b in main["bones"]}
    padres = set()
    padre = por_nombre["head"].get("parent")
    while padre:
        padres.add(padre)
        padre = por_nombre[padre].get("parent")

    cabeza = {"head"}
    huesos_iluminados = []
    for hueso in main["bones"]:
        nombre = hueso["name"]
        if hueso.get("parent") in cabeza:
            cabeza.add(nombre)
        if nombre not in cabeza and nombre not in padres:
            continue
        copia = {k: v for k, v in hueso.items() if k != "cubes"}
        if nombre in cabeza and hueso.get("cubes"):
            cubos = []
            for cubo in hueso["cubes"]:
                rx, ry, rz = (radians(v * signo) for v, signo in zip(cubo.get("rotation", (0, 0, 0)), (-1, 1, -1)))
                uv = {}
                for cara, (x, y, z) in zip(FACES, FACE_NORMALS):
                    # El foco cae sobre el hocico, un poco desde arriba y de lado.
                    y, z = y * cos(rx) - z * sin(rx), y * sin(rx) + z * cos(rx)
                    x, z = x * cos(ry) + z * sin(ry), -x * sin(ry) + z * cos(ry)
                    x, y = x * cos(rz) - y * sin(rz), x * sin(rz) + y * cos(rz)
                    reflejo = max(0, 0.33 * x + 0.40 * y - 0.85 * z)
                    intensidad = 0.20 + 1.11 * reflejo
                    nivel = min(range(len(NIVELES_FOCO)), key=lambda i: abs(NIVELES_FOCO[i] - intensidad))
                    u, v = cubo["uv"][cara]["uv"]
                    uv[cara] = {**cubo["uv"][cara], "uv": [u, v + nivel * alto]}
                cubos.append({**cubo, "uv": uv})
            copia["cubes"] = cubos
        huesos_iluminados.append(copia)

    cabeza_iluminada = {
        "description": {**main["description"], "identifier": "geometry.fnaf1_freddy_cabeza_apagon",
                        "texture_height": atlas_foco.height},
        "bones": huesos_iluminados}
    cuerpo_en_sombra = {
        "description": {**main["description"], "identifier": "geometry.fnaf1_freddy_cuerpo_apagon"},
        "bones": [{k: v for k, v in hueso.items() if k != "cubes"} if hueso["name"] in cabeza else hueso
                  for hueso in main["bones"]]}
    write_json(RP/"models/entity/fnaf1_freddy_cabeza_apagon.geo.json",
               {"format_version": geo["format_version"],
                "minecraft:geometry": [cabeza_iluminada, cuerpo_en_sombra]},
               compact_vectors=True)


# v10/v11/v13: cuánta luz le queda al animatrónico (1 normal, 0 oculto, >1 destello fluorescente frío).
# En la sombra se oculta al instante, salvo durante una reacción en ventana (estado 6 golpe o estado 9 acercón).
# Cuando es alumbrado por el botón LIGHT de la oficina (`fnaf1:luz_pasillo` 1..16 -> nivel 0..15), parpadea
# a 60-144 FPS en sincronía con los cortes de luz del pasillo (silueta oscura + pupilas brillantes!).
LUZ_LP = "v.fnaf1_lp = q.property('fnaf1:luz_pasillo') - 1;"
LUZ_FLK = ("v.fnaf1_flk = (math.sin(q.life_time * 2137) + math.sin(q.life_time * 3671) + "
           "0.7 * math.sin(q.life_time * 5903) + 0.5 * math.sin(q.life_time * 9157)) / 3.2;")
LUZ_SOMBRA = ("v.fnaf1_luz = q.property('fnaf1:en_sombra') ? ((q.property('fnaf1:estado') == 6 || q.property('fnaf1:estado') == 9) ? "
              "math.max(0, math.min(v.fnaf1_luz ?? 1, 0.3) - q.delta_time * 0.1) : 0) : "
              "(v.fnaf1_lp >= 0 ? (v.fnaf1_lp <= 4 ? math.clamp(0.11 + v.fnaf1_flk * 0.06, 0.07, 0.20) : "
              "(v.fnaf1_lp <= 10 ? math.clamp(0.48 + v.fnaf1_flk * 0.22, 0.24, 0.74) : "
              "math.clamp(1.0 + (v.fnaf1_lp - 13) * 0.065 + (v.fnaf1_flk < -0.55 ? -0.46 : v.fnaf1_flk * 0.11), 0.42, 1.15))) : 1);")
# v11: despertar (estado 8) -> los ojos se encienden en rojo intenso (~1 s mientras abren) y regresan
# fluidamente a blanco con curva smoothstep a 60-144 FPS antes de avanzar.
DESPERTAR_T = "v.fnaf1_desp_t = q.property('fnaf1:estado') == 8 ? ((v.fnaf1_desp_t ?? 0) + q.delta_time) : 0;"
OJO_ROJO_U = "v.fnaf1_rojo_u = math.clamp(1 - (v.fnaf1_desp_t - 1.08) / 0.44, 0, 1);"
OJO_ROJO = ("v.fnaf1_ojo_rojo = q.property('fnaf1:estado') == 8 ? "
            "(v.fnaf1_rojo_u * v.fnaf1_rojo_u * (3 - 2 * v.fnaf1_rojo_u)) : "
            "math.max(0, (v.fnaf1_ojo_rojo ?? 0) - q.delta_time * 3.5);")
VISIBLE = "v.fnaf1_luz > 0"
PUPILAS_VISIBLES = "v.fnaf1_luz > 0 && q.property('fnaf1:estado') != 7"
FASE_APAGON = "q.property('fnaf1:fase_apagon')"
CABEZA_APAGON_VISIBLE = "v.fnaf1_foco_visible"
SILUETA_APAGON_VISIBLE = f"{FASE_APAGON} > 0"
CUERPO_FREDDY_VISIBLE = f"{FASE_APAGON} == 0"
TIEMPO_FOCO = (f"v.fnaf1_t_foco = {FASE_APAGON} == 2 ? "
               "((v.fnaf1_t_foco ?? 0) + q.delta_time) : 0;")
CICLO_FOCO = f"v.fnaf1_ciclo_foco = math.mod(v.fnaf1_t_foco, {FOCO_APAGON_PERIODO});"
CORTES_FOCO = " || ".join(f"(v.fnaf1_ciclo_foco >= {inicio} && v.fnaf1_ciclo_foco < {fin})"
                           for inicio, fin in FOCO_APAGON_CORTES)
FOCO_VISIBLE = f"{CABEZA_APAGON_VISIBLE} = {FASE_APAGON} == 2 && !({CORTES_FOCO});"


def client_entity(cid, clips, eye_glow):
    materials = {"default":"entity_alphatest"}
    geometry = {"default":f"geometry.fnaf1_{cid}"}
    textures = {"default":f"textures/fnaf1/entity/{cid}"}
    pre_animation = [LUZ_LP, LUZ_FLK, LUZ_SOMBRA, DESPERTAR_T, OJO_ROJO_U, OJO_ROJO]
    renders = [RENDER]
    if cid == "freddy":
        materials["apagon"] = "creeper"
        geometry["cabeza_apagon"] = "geometry.fnaf1_freddy_cabeza_apagon"
        geometry["cuerpo_apagon"] = "geometry.fnaf1_freddy_cuerpo_apagon"
        textures["cabeza_apagon"] = "textures/fnaf1/entity/freddy_cabeza_apagon"
        textures["cuerpo_apagon"] = "textures/fnaf1/entity/freddy_cuerpo_apagon"
        pre_animation.extend((TIEMPO_FOCO, CICLO_FOCO, FOCO_VISIBLE))
        renders = [{RENDER: CUERPO_FREDDY_VISIBLE},
                   {RENDER+".cabeza_apagon": CABEZA_APAGON_VISIBLE},
                   {RENDER+".silueta_apagon": SILUETA_APAGON_VISIBLE}]
    if eye_glow:
        # Pupilas de alfiler sin iluminación (material creeper para soportar overlay_color rojo -> blanco a 60+ FPS).
        materials["pupilas"] = "creeper"
        geometry["pupilas"] = f"geometry.fnaf1_{cid}_pupilas"
        visibilidad = PUPILAS_VISIBLES
        if cid == "freddy":
            visibilidad += f" && {FASE_APAGON} != 3"
        renders.append({RENDER+".pupilas":visibilidad})
    return {"format_version":"1.10.0", "minecraft:client_entity":{"description":{
        "identifier":f"fnaf1:{cid}", "materials":materials,
        "textures":textures,
        "geometry":geometry,
        "animations":{"orientar":"animation.fnaf1.anim_orientar", **clips, "ctrl":CONTROLLER},
        "scripts":{
            "initialize":["v.fnaf1_luz = 1;", "v.fnaf1_flk = 0;", "v.fnaf1_lp = 0;", "v.fnaf1_desp_t = 0;", "v.fnaf1_rojo_u = 0;", "v.fnaf1_ojo_rojo = 0;"],
            "pre_animation":pre_animation,
            "animate":["orientar","ctrl"],
        },
        "render_controllers":renders,
    }}}


def controllers(eye_glow):
    states = {}
    for name,blend in zip(STATES,(.10,.11,.065,.095,.10,.045,.06,.24,.05,.04,.045,.18)):
        states[name] = {"animations":[name], "blend_transition":blend, "transitions":[
            {other:f"q.property('fnaf1:estado') == {idx}"} for idx,other in enumerate(STATES)
            if other != name]}
    write_json(RP/"animation_controllers/fnaf1_animatronic.animation_controllers.json",
               {"format_version":"1.10.0", "animation_controllers":{
                   CONTROLLER:{"initial_state":"stage", "states":states}}})
    base = {"geometry":"Geometry.default", "part_visibility":[{"*":VISIBLE}],
        "materials":[{"*":"Material.default"}], "textures":["Texture.default"]}
    # Oscurece el cuerpo en cortes de luz (el parpadeo de LIGHT). Sin tinte encima al alumbrarlo: la piel se ve con la luz
    # real del pasillo, no "iluminada" (el destello fluorescente frío en picos > 1 se quitó a pedido el 2026-11-29).
    renders = {RENDER:{**base, "overlay_color":{
        "r":"0.0",
        "g":"0.0",
        "b":"0.0",
        "a":"math.clamp(1 - v.fnaf1_luz, 0, 1)"}}}
    renders[RENDER+".cabeza_apagon"] = {
        **base, "geometry":"Geometry.cabeza_apagon", "textures":["Texture.cabeza_apagon"],
        "materials":[{"*":"Material.apagon"}], "ignore_lighting":True,
        "overlay_color":{"r":"0.0", "g":"0.0", "b":"0.0",
                         "a":"0.07 + 0.04 * math.sin(v.fnaf1_t_foco * 612) + 0.025 * math.sin(v.fnaf1_t_foco * 1134)"}}
    # En cada corte del foco, la cabeza vuelve a dibujarse como parte de la silueta.
    renders[RENDER+".silueta_apagon"] = {
        **base, "materials":[{"*":"Material.apagon"}], "ignore_lighting":True,
        "geometry": f"{CABEZA_APAGON_VISIBLE} ? Geometry.cuerpo_apagon : Geometry.default",
        "textures":["Texture.cuerpo_apagon"]}
    if eye_glow:
        # Solo las pupilas ignoran la luz; overlay_color las enciende en rojo al despertar y vuelve fluido a blanco.
        renders[RENDER+".pupilas"] = {
            **base, "geometry":"Geometry.pupilas",
            "materials":[{"*":"Material.pupilas"}],
            "ignore_lighting":True,
            "overlay_color":{"r":"1.0", "g":"0.05", "b":"0.04", "a":"v.fnaf1_ojo_rojo"}}
    write_json(RP/"render_controllers/fnaf1_animatronic.render_controllers.json",
               {"format_version":"1.8.0", "render_controllers":renders})


def write_gait_module(table):
    """Velocidades y largo de pisada que usa la IA: mismos números con los que se hornearon los clips."""
    from fnaf1_motion import (GOLPE_LARGO, GOLPE_IMPACTOS, DESPERTAR_LARGO,
                              ACERCON_LARGO, ACERCON_PASO, ACERCON_INICIO, ACERCON_CIMA, ACERCON_RETIRADA,
                              ENTRADA_LARGO, ENTRADA_MANO, ENTRADA_PISADA,
                              APAGON_MUSICA_INTERVALO, APAGON_MUSICA_MAX, APAGON_MUSICA_PROB_CORTE)
    lines = ["// Generado por tools/fnaf1_animatronics.py — no editar a mano.",
             "// velCorrida/velCaminata: bloques por tick. pasoCorrida/pasoCaminata: bloques por pisada.",
             "export const MARCHA = {"]
    for cid, row in table.items():
        lines.append(f"  {cid}: {{ " + ", ".join(f"{k}: {v}" for k, v in row.items()) + " },")
    lines.append("};")
    # Golpe contra el vidrio (estado 6): duración del clip e instantes de los impactos, en ticks.
    lines.append("export const GOLPE = { largoTicks: %d, impactosTicks: [%s] };" % (
        round(GOLPE_LARGO * 20), ", ".join(str(round(v * 20)) for v in GOLPE_IMPACTOS)))
    # Despertar nocturno en el escenario (estado 8): duración total en ticks.
    lines.append(f"export const DESPERTAR = {{ largoTicks: {round(DESPERTAR_LARGO * 20)} }};")
    # Acercón rápido a la ventana (estado 9): tiempos en ticks y avance hacia el vidrio.
    lines.append("export const ACERCON = { largoTicks: %d, paso: %s, inicioTicks: %d, cimaTicks: %d, retiradaTicks: %d };" % (
        round(ACERCON_LARGO * 20), ACERCON_PASO, round(ACERCON_INICIO * 20),
        round(ACERCON_CIMA * 20), round(ACERCON_RETIRADA * 20)))
    # Entrada rápida por puerta (estado 10): duración total, tick del apoyo de mano arriba y pisada adentro.
    lines.append(f"export const ENTRADA = {{ largoTicks: {round(ENTRADA_LARGO * 20)}, manoTick: {round(ENTRADA_MANO * 20)}, pisadaTick: {round(ENTRADA_PISADA * 20)} }};")
    lines.append(f"export const APAGON_MUSICA = {{ intervaloTicks: {APAGON_MUSICA_INTERVALO * 20}, "
                 f"maxTicks: {APAGON_MUSICA_MAX * 20}, probCorte: {APAGON_MUSICA_PROB_CORTE} }};")
    (BP/"scripts/animatronicos_marcha.js").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main(eye_glow):
    from fnaf1_motion import build_animations, animation_ids, gait_table

    scales = {}
    for cid in HEIGHT:
        atlas = paint_atlas(cid)
        atlas.save(RP/f"textures/fnaf1/entity/{cid}.png")
        model = Model()
        build_body(model,cid)
        build_portrait(model,cid)
        scales[cid], geo = model.finish(cid)
        if eye_glow:
            separate_catchlights(geo, cid)
        if cid == "freddy":
            preparar_geometrias_apagon(geo, atlas)
        write_json(RP/f"models/entity/fnaf1_{cid}.geo.json",geo,compact_vectors=True)
        write_json(BP/f"entities/{cid}.json",bp_entity(cid))
        write_json(RP/f"entity/{cid}.entity.json",client_entity(cid,animation_ids(cid),eye_glow))
    write_json(RP/"animations/fnaf1_animatronic.animation.json",
               build_animations(scales, BULK, HAND),compact_vectors=True)
    write_gait_module(gait_table(scales))
    controllers(eye_glow)
    import fnaf1_pasos_metal
    print("Pisadas metálicas:", ", ".join(fnaf1_pasos_metal.instalar(RP)))
    import fnaf1_vidrio_roto
    print("Vidrio agrietado:", fnaf1_vidrio_roto.instalar(MOD))
    for locale in ("en_US", "es_ES", "es_MX"):
        path = RP/f"texts/{locale}.lang"
        existing = path.read_text(encoding="utf-8")
        missing = [f"entity.fnaf1:{cid}.name={name}" for cid,name in NAMES.items()
                   if f"entity.fnaf1:{cid}.name=" not in existing]
        if missing:
            path.write_text(existing.rstrip("\n")+"\n"+"\n".join(missing)+"\n", encoding="utf-8")
    print(f"Generated 4 articulated animatronics, 128x128 atlases and {len(STATES)} states per character.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--no-eye-glow", action="store_true",
                        help="Use only reflected light for Freddy's glass catchlights.")
    main(not parser.parse_args().no_eye_glow)
