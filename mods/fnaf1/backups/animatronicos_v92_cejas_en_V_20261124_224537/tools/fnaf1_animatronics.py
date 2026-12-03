"""Generate the FNAF 1 Bedrock cast. Run from any directory with Python and Pillow."""

import argparse
from itertools import product
import json
from math import cos, radians, sin, sqrt
from pathlib import Path
import re

from fnaf1_atlas import REGIONS, paint_atlas
from fnaf1_body import build_body
from fnaf1_portraits import build_portrait


MOD = Path(__file__).resolve().parents[1] / "mod-fnaf1"
BP, RP = MOD / "BP", MOD / "RP"
# Standing height including hat, ears or crest. The lowest solid lintels on the
# original routes leave 48 model units from floor to underside.
# v9.2: casi tocan el dintel de 3 bloques (47 de 48 unidades).
HEIGHT = {"freddy": 47.0, "bonnie": 47.4, "chica": 46.4, "foxy": 47.0}
# Volumen extra del cuerpo en X/Z (la cabeza no crece). Cuerpo ancho y pesado con la cabeza
# proporcionalmente más chica: presencia imponente en lugar de peluche tierno.
BULK = {"freddy": 1.14, "bonnie": 1.08, "chica": 1.12, "foxy": 1.06}
NAMES = {"freddy": "Freddy Fazbear", "bonnie": "Bonnie the Bunny",
         "chica": "Chica the Chicken", "foxy": "Foxy the Pirate"}
STATES = ("stage", "walk", "run", "cam", "window", "jumpscare")
CONTROLLER = "controller.animation.fnaf1_animatronic"
RENDER = "controller.render.fnaf1_animatronic"
FACES = ("north", "south", "west", "east", "up", "down")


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
                bone["pivot"][0] *= 1.09
                for cube in bone.get("cubes", ()):
                    for key in ("origin","size","pivot"):
                        if key in cube:
                            cube[key][0] *= 1.09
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
                       "texture_height": 128, "visible_bounds_width": 4.5,
                       "visible_bounds_height": 4.3, "visible_bounds_offset": [0,1.55,0]}
        return factor, {"format_version":"1.12.0", "minecraft:geometry":[
            {"description":description, "bones":list(self.bones.values())}]}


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
        "fnaf1:estado": {"type":"int","range":[0,5],"default":0,"client_sync":True},
        **{f"fnaf1:{k}": {"type":"float", "range":[-limit,limit], "default":0.0,
                          "client_sync":True}
           for k,limit in (("yaw",180.0),("head_yaw",75.0),("head_pitch",45.0))},
        "fnaf1:en_sombra": {"type":"bool","default":False,"client_sync":True},
    }
    return {"format_version":"1.21.50","minecraft:entity":{
        "description":{"identifier":f"fnaf1:{cid}","is_spawnable":True,
                       "is_summonable":True,"properties":properties},
        "components":{
            "minecraft:type_family":{"family":["fnaf1_animatronic",cid,"inanimate"]},
            "minecraft:collision_box":{"width":0.9,"height":2.9},
            "minecraft:health":{"value":999,"max":999},
            "minecraft:damage_sensor":{"triggers":[{"cause":"all","deals_damage":"no"}]},
            "minecraft:physics":{"has_gravity":False,"has_collision":False},
            "minecraft:pushable":{"is_pushable":False,"is_pushable_by_piston":False},
            "minecraft:knockback_resistance":{"value":1.0},
            "minecraft:fire_immune":{},"minecraft:persistent":{},
        }}}


def separate_catchlights(geo, cid):
    """Las pupilas brillantes llevan su propia cadena de huesos animados en el mismo archivo."""
    main = geo["minecraft:geometry"][0]
    by_name = {b["name"]:b for b in main["bones"]}
    glints = by_name["eye_glint"].pop("cubes")
    chain = []
    bone = by_name["eye_glint"]
    while bone:
        chain.append({k:v for k,v in bone.items() if k != "cubes"})
        bone = by_name.get(bone.get("parent"))
    chain[0]["cubes"] = glints
    geo["minecraft:geometry"].append({
        "description":{**main["description"], "identifier":f"geometry.fnaf1_{cid}_pupilas"},
        "bones":list(reversed(chain))})


def client_entity(cid, clips, eye_glow):
    geometry = {"default":f"geometry.fnaf1_{cid}"}
    renders = [RENDER]
    if eye_glow:
        # Pupilas de alfiler sin iluminación en todos los estados: dos puntos de luz en el pasillo oscuro.
        geometry["pupilas"] = f"geometry.fnaf1_{cid}_pupilas"
        renders.append({RENDER+".pupilas":"!q.property('fnaf1:en_sombra')"})
    return {"format_version":"1.10.0", "minecraft:client_entity":{"description":{
        "identifier":f"fnaf1:{cid}", "materials":{"default":"entity_alphatest"},
        "textures":{"default":f"textures/fnaf1/entity/{cid}"},
        "geometry":geometry,
        "animations":{"orientar":"animation.fnaf1.anim_orientar", **clips, "ctrl":CONTROLLER},
        "scripts":{"animate":["orientar","ctrl"]},
        "render_controllers":renders,
    }}}


def controllers(eye_glow):
    states = {}
    for name,blend in zip(STATES,(.10,.11,.065,.095,.10,.045)):
        states[name] = {"animations":[name], "blend_transition":blend, "transitions":[
            {other:f"q.property('fnaf1:estado') == {idx}"} for idx,other in enumerate(STATES)
            if other != name]}
    write_json(RP/"animation_controllers/fnaf1_animatronic.animation_controllers.json",
               {"format_version":"1.10.0", "animation_controllers":{
                   CONTROLLER:{"initial_state":"stage", "states":states}}})
    base = {"geometry":"Geometry.default", "part_visibility":[
        {"*":"!q.property('fnaf1:en_sombra')"}], "materials":[{"*":"Material.default"}],
        "textures":["Texture.default"]}
    renders = {RENDER:base}
    if eye_glow:
        # Solo las pupilas ignoran la luz; la cara sigue iluminándose con los bloques de luz reales.
        renders[RENDER+".pupilas"] = {
            **base, "geometry":"Geometry.pupilas", "ignore_lighting":True}
    write_json(RP/"render_controllers/fnaf1_animatronic.render_controllers.json",
               {"format_version":"1.8.0", "render_controllers":renders})


def write_gait_module(table):
    """Velocidades y largo de pisada que usa la IA: mismos números con los que se hornearon los clips."""
    lines = ["// Generado por tools/fnaf1_animatronics.py — no editar a mano.",
             "// velCorrida/velCaminata: bloques por tick. pasoCorrida/pasoCaminata: bloques por pisada.",
             "export const MARCHA = {"]
    for cid, row in table.items():
        lines.append(f"  {cid}: {{ " + ", ".join(f"{k}: {v}" for k, v in row.items()) + " },")
    lines.append("};")
    (BP/"scripts/animatronicos_marcha.js").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main(eye_glow):
    from fnaf1_motion import build_animations, animation_ids, gait_table

    scales = {}
    for cid in HEIGHT:
        paint_atlas(cid).save(RP/f"textures/fnaf1/entity/{cid}.png")
        model = Model()
        build_body(model,cid)
        build_portrait(model,cid)
        scales[cid], geo = model.finish(cid)
        if eye_glow:
            separate_catchlights(geo, cid)
        write_json(RP/f"models/entity/fnaf1_{cid}.geo.json",geo,compact_vectors=True)
        write_json(BP/f"entities/{cid}.json",bp_entity(cid))
        write_json(RP/f"entity/{cid}.entity.json",client_entity(cid,animation_ids(cid),eye_glow))
    write_json(RP/"animations/fnaf1_animatronic.animation.json",
               build_animations(scales),compact_vectors=True)
    write_gait_module(gait_table(scales))
    controllers(eye_glow)
    import fnaf1_pasos_metal
    print("Pisadas metálicas:", ", ".join(fnaf1_pasos_metal.instalar(RP)))
    for locale in ("en_US", "es_ES", "es_MX"):
        path = RP/f"texts/{locale}.lang"
        existing = path.read_text(encoding="utf-8")
        missing = [f"entity.fnaf1:{cid}.name={name}" for cid,name in NAMES.items()
                   if f"entity.fnaf1:{cid}.name=" not in existing]
        if missing:
            path.write_text(existing.rstrip("\n")+"\n"+"\n".join(missing)+"\n", encoding="utf-8")
    print("Generated 4 articulated animatronics, 128x128 atlases and six states per character.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--no-eye-glow", action="store_true",
                        help="Use only reflected light for Freddy's glass catchlights.")
    main(not parser.parse_args().no_eye_glow)
