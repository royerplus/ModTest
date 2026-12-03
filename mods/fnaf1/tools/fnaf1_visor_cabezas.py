"""Build the offline inspection data from the current resource pack and the archived draft.

Run this file with Python, Pillow and NumPy. The draft is built in memory:
the exported RP that sits next to its archived generator predates that edit.
"""

import base64
from io import BytesIO
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image


ROOT = Path(__file__).resolve().parents[1]
RP = ROOT / "mod-fnaf1" / "RP"
VIEWER = ROOT / "comparaciones_fnaf1" / "visor"
ARCHIVE = ROOT / "backups" / "animatronicos_antes_20261124_153249" / "tools"
CAST = ("freddy", "bonnie", "chica", "foxy")
# Each face begins at the upper-left texture corner in Bedrock model space.
CORNERS = np.array([(0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0),
                    (0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1)])
FACE_CORNERS = {"north": [3, 2, 1, 0], "south": [6, 7, 4, 5],
                "east": [2, 6, 5, 1], "west": [7, 3, 0, 4],
                "up": [7, 6, 2, 3], "down": [0, 1, 5, 4]}


def rotation_at(angles, pivot):
    """Bedrock rotations with X in the model JSON's coordinate system."""
    rx, ry, rz = np.radians(angles) * [-1, 1, -1]
    sx, sy, sz = np.sin((rx, ry, rz))
    cx, cy, cz = np.cos((rx, ry, rz))
    around_x = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])
    around_y = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
    around_z = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
    rotation = around_z @ around_y @ around_x
    matrix = np.eye(4)
    matrix[:3, :3] = rotation
    matrix[:3, 3] = np.asarray(pivot) - rotation @ pivot
    return matrix


def head_cubes(geometry, emissive):
    bones = {b["name"]: b for b in geometry["bones"]}
    matrices = {}
    head_parts = set()

    def visit(name):
        if name in matrices:
            return matrices[name]
        bone = bones[name]
        parent = bone.get("parent")
        parent_matrix = visit(parent) if parent else np.eye(4)
        if name == "head" or parent in head_parts:
            head_parts.add(name)
        matrices[name] = parent_matrix @ rotation_at(bone.get("rotation", [0, 0, 0]), bone["pivot"])
        return matrices[name]

    for name, bone in bones.items():
        bone_matrix = visit(name)
        if name not in head_parts:
            continue
        for index, cube in enumerate(bone.get("cubes", [])):
            inflate = cube.get("inflate", 0)
            vertices = (np.asarray(cube["size"]) + 2 * inflate) * CORNERS + cube["origin"] - inflate
            matrix = bone_matrix @ rotation_at(cube.get("rotation", [0, 0, 0]), cube.get("pivot", [0, 0, 0]))
            vertices = (vertices @ matrix[:3, :3].T + matrix[:3, 3]).round(6)
            faces = []
            for direction, mapping in cube["uv"].items():
                grid = FACE_CORNERS[direction]
                if mapping.get("uv_rotation", 0):
                    grid = np.roll(grid, mapping["uv_rotation"] // 90)
                u, v = mapping["uv"]
                w, h = mapping["uv_size"]
                assert 0 <= min(u, u+w) < max(u, u+w) <= geometry["description"]["texture_width"]
                assert 0 <= min(v, v+h) < max(v, v+h) <= geometry["description"]["texture_height"]
                face = {"points": vertices[grid].tolist(), "uv": [u, v, w, h]}
                if emissive:
                    face["emissive"] = True
                faces.append(face)
            yield {"bone": name, "index": index, "size": cube["size"], "origin": cube["origin"], "faces": faces}


def encode_model(geometries, base_geometry, texture):
    cubes = []
    for geometry in geometries:
        desc = geometry["description"]
        assert (desc["texture_width"], desc["texture_height"]) == (128, 128)
        cubes.extend(head_cubes(geometry, desc["identifier"] != base_geometry))
    ids = {(c["bone"], c["index"]) for c in cubes}
    assert cubes and len(ids) == len(cubes)
    assert any(c["bone"] == "jaw" for c in cubes)
    uri = "data:image/png;base64," + base64.b64encode(texture).decode("ascii")
    return {"texture": uri, "cubes": cubes}


def actual_model(cid):
    client = json.loads((RP/f"entity/{cid}.entity.json").read_bytes())["minecraft:client_entity"]["description"]
    texture = (RP / (client["textures"]["default"] + ".png")).read_bytes()
    known = json.loads((RP/f"models/entity/fnaf1_{cid}.geo.json").read_bytes())["minecraft:geometry"]
    catalog = {g["description"]["identifier"]: g for g in known}
    active = [catalog[k] for k in client["geometry"].values()]
    return encode_model(active, client["geometry"]["default"], texture), texture


def draft_models():
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(ARCHIVE))
    # The archived generator imports its sibling modules by their bare names.
    # Use the archive at the front of the path even when run from tools/.
    import fnaf1_animatronics as draft
    import fnaf1_atlas as atlas

    for name in ("fnaf1_animatronics", "fnaf1_atlas", "fnaf1_body", "fnaf1_portraits"):
        assert Path(sys.modules[name].__file__).resolve().parent == ARCHIVE.resolve()
    models = {}
    for cid in CAST:
        model = draft.Model()
        draft.build_body(model, cid)
        draft.build_portrait(model, cid)
        _, geo = model.finish(cid)
        if cid == "freddy":
            draft.separate_catchlights(geo)
        png = BytesIO()
        atlas.paint_atlas(cid).save(png, format="PNG")
        models[cid] = encode_model(geo["minecraft:geometry"], f"geometry.fnaf1_{cid}", png.getvalue())
    return models


def thumbnail(model, png):
    """Rasterize the same geometry and texture at a slight three-quarter angle."""
    yaw, pitch = np.radians([12, 5])
    right = np.array([np.cos(yaw), 0, np.sin(yaw)])
    front = np.array([np.sin(yaw)*np.cos(pitch), np.sin(pitch), -np.cos(yaw)*np.cos(pitch)])
    view = np.stack([right, -np.cross(right, front), front])
    faces = [face for cube in model["cubes"] for face in cube["faces"]]
    world = np.array([f["points"] for f in faces])
    coords = world @ view.T
    low, high = coords.min(axis=(0, 1)), coords.max(axis=(0, 1))
    coords[:, :, :2] = (coords[:, :, :2] - (low[:2]+high[:2])/2) * (236/max((high-low)[:2])) + 128
    depth = np.full((256, 256), -np.inf)
    pixels = np.zeros((256, 256, 4), dtype=np.uint8)
    light = np.array([-.37, .42, -.83])
    with Image.open(BytesIO(png)) as image:
        atlas = np.array(image.convert("RGBA"))
    for quad, source, face in zip(coords, world, faces):
        normal = np.cross(source[1]-source[0], source[3]-source[0])
        normal /= np.linalg.norm(normal)
        if normal @ front <= 0:
            continue
        ax, ay = np.maximum(0, np.floor(quad[:, :2].min(axis=0)).astype(int))
        bx, by = np.minimum(256, np.ceil(quad[:, :2].max(axis=0)).astype(int))
        anchor = quad[0]
        width, height = quad[1]-anchor, quad[3]-anchor
        determinant = width[0]*height[1] - width[1]*height[0]
        if abs(determinant) < 1e-10:
            continue
        yy, xx = np.ogrid[ay:by, ax:bx]
        xx, yy = xx+.5-anchor[0], yy+.5-anchor[1]
        s = (xx*height[1]-yy*height[0])/determinant
        t = (width[0]*yy-width[1]*xx)/determinant
        z = anchor[2]+s*width[2]+t*height[2]
        mask = (s >= 0) & (s < 1) & (t >= 0) & (t < 1) & (z >= depth[ay:by, ax:bx])
        u, v, w, h = face["uv"]
        texels = atlas[np.floor(v+t[mask]*h).astype(int), np.floor(u+s[mask]*w).astype(int)].copy()
        amount = 1 if face.get("emissive") else .69 + .32*max(0, normal @ light)
        texels[:, :3] = (texels[:, :3]*amount).clip(0, 255)
        pixels[ay:by, ax:bx][mask] = texels
        depth[ay:by, ax:bx][mask] = z[mask]
    return Image.fromarray(pixels).resize((128, 128), Image.Resampling.LANCZOS)


def main():
    (VIEWER/"img").mkdir(parents=True, exist_ok=True)
    actual = {}
    for cid in CAST:
        actual[cid], texture = actual_model(cid)
        thumbnail(actual[cid], texture).save(VIEWER/"img"/f"{cid}.png")
    data = {"actual": actual, "borrador": draft_models()}
    encoded = json.dumps(data, separators=(",", ":"), allow_nan=False)
    (VIEWER/"modelos.js").write_text("// Generated by tools/fnaf1_visor_cabezas.py\n"
                                    f"window.HEAD_MODELS = {encoded};\n", encoding="utf-8")
    for version, models in data.items():
        print(version, ", ".join(f'{cid}: {len(m["cubes"])} cubos' for cid, m in models.items()))


if __name__ == "__main__":
    main()
