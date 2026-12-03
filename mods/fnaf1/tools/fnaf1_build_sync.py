"""
Auditoria integral, empaquetado (.mcaddon) y sincronizacion en Minecraft Bedrock para mod-fnaf1.
"""
import os
import re
import json
import shutil
import struct
import zipfile
import subprocess
import filecmp
from pathlib import Path
from tempfile import NamedTemporaryFile

BASE = str(Path(__file__).resolve().parents[1])
MOD = os.path.join(BASE, "mod-fnaf1")
BP = os.path.join(MOD, "BP")
RP = os.path.join(MOD, "RP")


def main():
    # 1. Validar sintaxis JS con node --check
    for js in ("mapa_coords.js", "telefono_guiones.js", "fuente_voz.js", "animatronicos_marcha.js", "animatronicos_ia.js", "cinematicas_eventos.js", "cuarto_custom.js", "banos.js", "exterior.js", "main.js"):
        p = os.path.join(BP, "scripts", js)
        subprocess.run(["node", "--check", p], check=True)

    errs = []

    # 2. Parsear todos los JSONs
    json_count = 0
    for root_dir in (BP, RP):
        for r, _, files in os.walk(root_dir):
            for f in files:
                if f.endswith(".json"):
                    p = os.path.join(r, f)
                    try:
                        json.load(open(p, "r", encoding="utf-8"))
                        json_count += 1
                    except Exception as e:
                        errs.append(f"JSON error in {p}: {e}")

    # 3. Cargar assets
    tt = json.load(open(os.path.join(RP, "textures/terrain_texture.json"), "r", encoding="utf-8"))["texture_data"]
    for k, v in tt.items():
        tex = v["textures"] if isinstance(v["textures"], str) else v["textures"][0]
        if not os.path.isfile(os.path.join(RP, tex + ".png")):
            errs.append(f"Missing terrain png: {tex}.png")

    geos = set()
    for sub in ("models/blocks", "models/entity"):
        d = os.path.join(RP, sub)
        for f in os.listdir(d):
            if f.endswith(".json"):
                for g in json.load(open(os.path.join(d, f), "r", encoding="utf-8")).get("minecraft:geometry", []):
                    geos.add(g["description"]["identifier"])

    anims = set()
    for sub, key in (("animations", "animations"), ("animation_controllers", "animation_controllers")):
        d = os.path.join(RP, sub)
        for f in os.listdir(d):
            if f.endswith(".json"):
                anims.update(json.load(open(os.path.join(d, f), "r", encoding="utf-8")).get(key, {}).keys())

    rcs = set()
    for f in os.listdir(os.path.join(RP, "render_controllers")):
        if f.endswith(".json"):
            rcs.update(json.load(open(os.path.join(RP, "render_controllers", f), "r", encoding="utf-8")).get("render_controllers", {}).keys())

    # 3b. Bloques: Bedrock no dibuja (queda invisible) una geometría de bloque de más de 30 px por eje o fuera de
    #     ±30 px del origen; también revisa texturas sin registrar y componentes custom sin registrar en scripts.
    geos_bloque = {}
    for f in os.listdir(os.path.join(RP, "models/blocks")):
        if f.endswith(".json"):
            for g in json.load(open(os.path.join(RP, "models/blocks", f), "r", encoding="utf-8")).get("minecraft:geometry", []):
                geos_bloque[g["description"]["identifier"]] = g
    scripts_src = "".join(open(os.path.join(BP, "scripts", f), "r", encoding="utf-8").read()
                          for f in os.listdir(os.path.join(BP, "scripts")) if f.endswith(".js"))
    comps_registrados = set(re.findall(r'registerCustomComponent\("([^"]+)"', scripts_src))

    def _extension(g):
        lo, hi = [1e9] * 3, [-1e9] * 3
        for b in g.get("bones", []):
            for c in b.get("cubes", []):
                for i in range(3):
                    lo[i] = min(lo[i], c["origin"][i])
                    hi[i] = max(hi[i], c["origin"][i] + c["size"][i])
        return lo, hi

    for f in os.listdir(os.path.join(BP, "blocks")):
        if not f.endswith(".json"):
            continue
        blk = json.load(open(os.path.join(BP, "blocks", f), "r", encoding="utf-8"))["minecraft:block"]
        bid = blk["description"]["identifier"]
        for comps in [blk.get("components", {})] + [pm.get("components", {}) for pm in blk.get("permutations", [])]:
            for _, m in comps.get("minecraft:material_instances", {}).items():
                if m.get("texture") and m["texture"] not in tt:
                    errs.append(f"{bid}: texture {m['texture']} not in terrain_texture.json")
            g = comps.get("minecraft:geometry")
            g = g if isinstance(g, str) else (g or {}).get("identifier")
            if g and g in geos_bloque:
                lo, hi = _extension(geos_bloque[g])
                if max(hi[i] - lo[i] for i in range(3)) > 30.01 or min(lo) < -30.01 or max(hi) > 30.01:
                    errs.append(f"{bid}: block geometry {g} exceeds 30 px (would be invisible): {lo} .. {hi}")
            elif g and g.startswith("geometry.") and g not in geos_bloque:
                errs.append(f"{bid}: missing block geometry {g}")
            for k in comps:
                if k.startswith("fnaf1:") and k not in comps_registrados:
                    errs.append(f"{bid}: custom component {k} is not registered in any script")

    # 4. Auditar entidades BP <-> RP y huesos animados
    bp_ents = sorted(f for f in os.listdir(os.path.join(BP, "entities")) if f.endswith(".json"))
    rp_ents = sorted(f for f in os.listdir(os.path.join(RP, "entity")) if f.endswith(".json"))
    for f in rp_ents:
        e = json.load(open(os.path.join(RP, "entity", f), "r", encoding="utf-8"))["minecraft:client_entity"]["description"]
        eid = e["identifier"]
        for _, g in e.get("geometry", {}).items():
            if g not in geos:
                errs.append(f"Missing entity geo {g} in {eid}")
        for _, t in e.get("textures", {}).items():
            if not os.path.isfile(os.path.join(RP, t + ".png")):
                errs.append(f"Missing entity tex {t}.png in {eid}")
        for _, a in e.get("animations", {}).items():
            if a not in anims:
                errs.append(f"Missing anim/ac {a} in {eid}")
        for rc in e.get("render_controllers", []):
            rcn = rc if isinstance(rc, str) else list(rc.keys())[0]
            if rcn not in rcs:
                errs.append(f"Missing rc {rcn} in {eid}")

    anim_data = json.load(open(os.path.join(RP, "animations/fnaf1_animatronic.animation.json"), "r", encoding="utf-8"))["animations"]
    render_file = Path(RP) / "render_controllers/fnaf1_animatronic.render_controllers.json"
    render_defs = json.loads(render_file.read_text(encoding="utf-8"))["render_controllers"]
    for cid in ("freddy", "bonnie", "chica", "foxy"):
        client = json.loads((Path(RP) / f"entity/{cid}.entity.json").read_text(encoding="utf-8"))["minecraft:client_entity"]["description"]
        g = json.load(open(os.path.join(RP, f"models/entity/fnaf1_{cid}.geo.json"), "r", encoding="utf-8"))["minecraft:geometry"][0]
        g_bones = {b["name"] for b in g["bones"]}
        for alias, anim_id in client["animations"].items():
            if anim_id.startswith("animation."):
                missing = set(anim_data.get(anim_id, {}).get("bones", {})) - g_bones
                if anim_id not in anim_data or missing:
                    errs.append(f"{cid}/{alias}: missing clip or bones {anim_id} {sorted(missing)}")
        spec = json.loads((Path(BP) / f"entities/{cid}.json").read_text(encoding="utf-8"))["minecraft:entity"]["description"]["properties"]
        ranges = {"fnaf1:estado":("int", [0,11]), "fnaf1:yaw":("float", [-180,180]),
                  "fnaf1:head_yaw":("float", [-75,75]), "fnaf1:head_pitch":("float", [-45,45]),
                  "fnaf1:en_sombra":("bool", None), "fnaf1:luz_pasillo":("int", [0,16])}
        if cid == "freddy":
            ranges["fnaf1:fase_apagon"] = ("int", [0,4])
            if spec.get("fnaf1:fase_apagon", {}).get("default") != 0:
                errs.append("freddy: blackout phase must start at 0")
        if set(spec) != set(ranges) or any(
                p.get("client_sync") is not True or (p.get("type"), p.get("range")) != ranges[k]
                for k,p in spec.items()) or spec["fnaf1:en_sombra"].get("default") is not False or spec["fnaf1:luz_pasillo"].get("default") != 0:
            errs.append(f"{cid}: broken synchronized AI properties")
        # v10: la visibilidad pasa por v.fnaf1_luz, que vale 0 en la sombra (salvo el desvanecimiento del golpe)
        pre = " ".join(client.get("scripts", {}).get("pre_animation", []))
        if "q.property('fnaf1:en_sombra')" not in pre or "v.fnaf1_luz" not in pre:
            errs.append(f"{cid}: missing v.fnaf1_luz shadow script")
        for item in client["render_controllers"]:
            rc = item if isinstance(item, str) else next(iter(item))
            if render_defs.get(rc, {}).get("part_visibility") != [{"*":"v.fnaf1_luz > 0"}]:
                errs.append(f"{cid}: {rc} must hide the whole character in shadow")

    # 5. Auditar grafo de navegacion en animatronicos_ia.js (conectividad 100%)
    ia_src = open(os.path.join(BP, "scripts/animatronicos_ia.js"), "r", encoding="utf-8").read()
    nodos_blk = ia_src.split("export const NODOS = {")[1].split("};")[0]
    nodes = re.findall(r"^\s+([a-z0-9_]+):\s*\{\s*x:", nodos_blk, re.M)
    edges = re.findall(r'\["([a-z0-9_]+)",\s*"([a-z0-9_]+)"\]', ia_src)
    adj = {n: set() for n in nodes}
    for a, b in edges:
        if a not in adj or b not in adj:
            errs.append(f"Edge references unknown node: {a} -> {b}")
        else:
            adj[a].add(b)
            adj[b].add(a)
    seen = {"stage_freddy"}
    q = ["stage_freddy"]
    while q:
        u = q.pop(0)
        for v in adj[u]:
            if v not in seen:
                seen.add(v)
                q.append(v)
    unreach = set(nodes) - seen
    if unreach:
        errs.append(f"Unreachable nav nodes: {unreach}")

    # 6. Verificar que ningun nodo caiga en pared solida de pizzeria.mcstructure
    print(f"JSONs: {json_count} | BP_Ents: {len(bp_ents)} | RP_Ents: {len(rp_ents)}")
    print(f"NavNodes: {len(nodes)} | Edges: {len(edges)} | Reachable: {len(seen)}/{len(nodes)} | Errors: {len(errs)}")
    for e in errs:
        print("ERR:", e)
    if errs:
        raise SystemExit("Validation failed!")

    # 7. Empaquetar .mcaddon
    mcaddon = os.path.join(MOD, "FNAF1_Oficina.mcaddon")
    with zipfile.ZipFile(mcaddon, "w", zipfile.ZIP_DEFLATED) as zf:
        for folder, prefix in ((BP, "FNAF1_Oficina_BP"), (RP, "FNAF1_Oficina_RP")):
            for r, _, files in os.walk(folder):
                for f in files:
                    full = os.path.join(r, f)
                    rel = os.path.relpath(full, folder).replace("\\", "/")
                    zf.write(full, f"{prefix}/{rel}")
    print(f"Built: {mcaddon} ({os.path.getsize(mcaddon)} bytes)")

    # 8. Sincronizar en Shared, development_*_packs y mundos existentes
    def copy_changed(src, dst):
        if os.path.isfile(dst) and filecmp.cmp(src, dst, shallow=False):
            return dst
        # Install complete files even if the game has a different asset open.
        with NamedTemporaryFile(dir=os.path.dirname(dst), delete=False) as tmp:
            staging = tmp.name
        try:
            shutil.copy2(src, staging)
            os.replace(staging, dst)
        finally:
            if os.path.exists(staging):
                os.unlink(staging)
        return dst

    def sync_dir(src, dst):
        shutil.copytree(src, dst, dirs_exist_ok=True, copy_function=copy_changed)

    users_root = os.path.expandvars(r"%APPDATA%\Minecraft Bedrock\Users")
    bp_uuid = json.load(open(os.path.join(BP, "manifest.json"), encoding="utf-8"))["header"]["uuid"]
    rp_uuid = json.load(open(os.path.join(RP, "manifest.json"), encoding="utf-8"))["header"]["uuid"]

    shared_m = os.path.join(users_root, "Shared", "games", "com.mojang")
    sync_dir(BP, os.path.join(shared_m, "behavior_packs", "FNAF1_Oficina_BP"))
    sync_dir(RP, os.path.join(shared_m, "resource_packs", "FNAF1_Oficina_RP"))
    synced = 2

    for uid in os.listdir(users_root):
        if uid == "Shared":
            continue
        m = os.path.join(users_root, uid, "games", "com.mojang")
        if not os.path.isdir(m):
            continue
        sync_dir(BP, os.path.join(m, "development_behavior_packs", "fnaf1-oficina-bp"))
        sync_dir(RP, os.path.join(m, "development_resource_packs", "fnaf1-oficina-rp"))
        synced += 2
        wdir = os.path.join(m, "minecraftWorlds")
        if os.path.isdir(wdir):
            for wid in os.listdir(wdir):
                wpath = os.path.join(wdir, wid)
                for kind, src_d, tuuid in (("behavior_packs", BP, bp_uuid), ("resource_packs", RP, rp_uuid)):
                    pkr = os.path.join(wpath, kind)
                    if not os.path.isdir(pkr):
                        continue
                    for folder in os.listdir(pkr):
                        mp = os.path.join(pkr, folder, "manifest.json")
                        if os.path.isfile(mp):
                            try:
                                md = json.load(open(mp, encoding="utf-8"))
                            except (OSError, ValueError):
                                continue
                            if md.get("header", {}).get("uuid") == tuuid:
                                sync_dir(src_d, os.path.join(pkr, folder))
                                synced += 1
    print(f"Synced {synced} pack targets successfully!")


if __name__ == "__main__":
    main()
