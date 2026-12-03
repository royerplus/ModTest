"""Genera un visor 3D WebGL interactivo y 100% offline para todas las animaciones de los animatrónicos FNAF 1.

Lee directamente los archivos reales del add-on:
  - mod-fnaf1/RP/models/entity/fnaf1_{freddy,bonnie,chica,foxy}.geo.json
  - mod-fnaf1/RP/animations/fnaf1_animatronic.animation.json
  - mod-fnaf1/RP/textures/fnaf1/entity/{freddy,bonnie,chica,foxy}.png
  - mod-fnaf1/RP/sounds/fnaf1/animatronicos/{despertar_metal_1,paso_metal_1,paso_metal_rapido_1,golpe_vidrio_1}.ogg

Salida:
  comparaciones_fnaf1/visor_animaciones.html

Uso:
  python tools/fnaf1_visor_animaciones.py
"""

import base64
import json
from pathlib import Path

from fnaf1_motion import (
    APAGON_MUSICA_INTERVALO, APAGON_MUSICA_MAX, APAGON_MUSICA_PROB_CORTE,
    ENTRADA_MANO, ENTRADA_PISADA, FOCO_APAGON_CORTES, FOCO_APAGON_PERIODO,
)

ROOT = Path(__file__).resolve().parents[1]
RP = ROOT / "mod-fnaf1" / "RP"
OUT = ROOT / "comparaciones_fnaf1" / "visor_animaciones.html"

CAST = ("freddy", "bonnie", "chica", "foxy")
STATE_META = [
    ("combo_entrar_puerta", "★ Demo: Entrar Puerta → Correr", "Oscuridad → mano arriba por dentro + sonido → agache → corre hacia ti"),
    ("entrar_puerta", "Entrar Puerta (Solo clip)", "Agarra parte superior interna del marco y se agacha bajo la puerta"),
    ("combo_freddy_apagon", "★ Demo: Apagón Freddy (Desde atrás)", "La silueta de Freddy se distingue en la oscuridad mientras se acerca y cruza la puerta"),
    ("freddy_apagon", "Freddy Apagón (Canción)", "Freddy entreabre la boca y mueve la cabeza tres veces bajo la luz ámbar"),
    ("apagado", "Apagado (Noche)", "Cabeza abajo, párpados cerrados y ojos apagados"),
    ("despertar", "Despertar (Rojo→Blanco)", "Sube cabeza, abre ojos rojos ~1s y pasa fluido a blanco"),
    ("combo_despertar", "Demo: Apagado → Despertar → Correr", "Secuencia completa nocturna al empezar a moverse"),
    ("stage", "Stage (Día)", "Actuación normal en el Show Stage"),
    ("walk", "Walk", "Caminata robótica lenta"),
    ("run", "Run", "Carrera veloz por pasillos"),
    ("cam", "Cam", "Pose fija mirando a cámara"),
    ("window", "Window", "Acechando en ventana / puerta"),
    ("acercon", "Acercón Ventana (Predet.)", "Acercón rápido al cristal al alumbrar (sin sonido)"),
    ("golpe", "Golpe Vidrio", "Doble impacto contra el vidrio de la oficina"),
    ("jumpscare", "Jumpscare", "Embestida final frente a la cámara"),
]

SOUNDS = {
    "despertar": RP / "sounds/fnaf1/animatronicos/despertar_metal_1.ogg",
    "mano_puerta": RP / "sounds/fnaf1/animatronicos/mano_puerta_1.ogg",
    "paso_entrada": RP / "sounds/fnaf1/animatronicos/paso_metal_entrada_1.ogg",
    "paso": RP / "sounds/fnaf1/animatronicos/paso_metal_1.ogg",
    "paso_rapido": RP / "sounds/fnaf1/animatronicos/paso_metal_rapido_1.ogg",
    "golpe": RP / "sounds/fnaf1/animatronicos/golpe_vidrio_1.ogg",
    "toreador": RP / "sounds/fnaf1/monastery_bells_apagon.ogg",
}


def b64_uri(path: Path, mime: str) -> str:
    if not path.is_file():
        return ""
    return f"data:{mime};base64," + base64.b64encode(path.read_bytes()).decode("ascii")


def rnum(v):
    if isinstance(v, (int, float)):
        rv = round(float(v), 4)
        return int(rv) if rv == int(rv) else rv
    return v


def pack_geo(cid: str):
    raw = json.loads((RP / f"models/entity/fnaf1_{cid}.geo.json").read_text(encoding="utf-8"))["minecraft:geometry"]
    main = raw[0]
    pupilas = raw[1] if len(raw) > 1 else None
    tw = main["description"]["texture_width"]
    th = main["description"]["texture_height"]

    bones = []
    name_to_idx = {}
    for b in main["bones"]:
        idx = len(bones)
        name_to_idx[b["name"]] = idx
        bones.append({
            "n": b["name"],
            "p": name_to_idx[b["parent"]] if b.get("parent") in name_to_idx else -1,
            "v": [rnum(x) for x in b["pivot"]],
        })

    def encode_cubes(geo_obj, emissive: int):
        out = []
        if not geo_obj:
            return out
        for b in geo_obj["bones"]:
            bidx = name_to_idx.get(b["name"], -1)
            if bidx < 0:
                continue
            for c in b.get("cubes", []):
                uv = c["uv"]
                uv_arr = []
                for face in ("north", "south", "east", "west", "up", "down"):
                    f = uv.get(face)
                    if f:
                        uv_arr.append([rnum(f["uv"][0]), rnum(f["uv"][1]), rnum(f["uv_size"][0]), rnum(f["uv_size"][1])])
                    else:
                        uv_arr.append(None)
                entry = [
                    bidx,
                    emissive,
                    [rnum(x) for x in c["origin"]],
                    [rnum(x) for x in c["size"]],
                    [rnum(x) for x in c["rotation"]] if c.get("rotation") else None,
                    [rnum(x) for x in c["pivot"]] if c.get("pivot") else None,
                    uv_arr,
                ]
                out.append(entry)
        return out

    cubes = encode_cubes(main, 0) + encode_cubes(pupilas, 1)
    return {"tw": tw, "th": th, "bones": bones, "cubes": cubes}


def compact_channel(ch):
    if isinstance(ch, list):
        return [rnum(x) for x in ch]
    out = {}
    for k, v in ch.items():
        out[k] = [rnum(x) for x in v] if isinstance(v, list) else v
    return out


def pack_anims():
    raw = json.loads((RP / "animations/fnaf1_animatronic.animation.json").read_text(encoding="utf-8"))["animations"]
    packed = {cid: {} for cid in CAST}
    for key, anim in raw.items():
        if not key.startswith("animation.fnaf1."):
            continue
        parts = key.split(".")
        if len(parts) != 4:
            continue
        cid, state = parts[2], parts[3]
        if cid not in packed:
            continue
        bones = {}
        for bn, chs in anim.get("bones", {}).items():
            bc = {}
            for kind in ("rotation", "position", "scale"):
                if kind in chs:
                    bc[kind[0]] = compact_channel(chs[kind])
            if bc:
                bones[bn] = bc
        packed[cid][state] = {
            "len": rnum(anim.get("animation_length", 1.0)),
            "loop": anim.get("loop", True),
            "b": bones,
        }
    return packed


def build_payload():
    models = {cid: pack_geo(cid) for cid in CAST}
    textures = {cid: b64_uri(RP / f"textures/fnaf1/entity/{cid}.png", "image/png") for cid in CAST}
    sounds = {k: b64_uri(p, "audio/ogg") for k, p in SOUNDS.items()}
    anims = pack_anims()
    # Auto-descubrir cualquier animación nueva agregada en fnaf1_animatronic.animation.json
    known = {s[0] for s in STATE_META}
    states = list(STATE_META)
    discovered = []
    for cid in CAST:
        for st in anims.get(cid, {}):
            if st not in known and st not in discovered:
                discovered.append(st)
    for st in discovered:
        label = st.replace("_", " ").capitalize()
        states.append((st, f"{label} (Nueva)", f"Clip auto-detectado: animation.fnaf1.<personaje>.{st}"))
    return {
        "cast": list(CAST),
        "states": states,
        "models": models,
        "textures": textures,
        "anims": anims,
        "sounds": sounds,
        "entrada": {"mano": ENTRADA_MANO, "pisada": ENTRADA_PISADA},
        "focoApagon": {"periodo": FOCO_APAGON_PERIODO, "cortes": FOCO_APAGON_CORTES},
        "musicaApagon": {"intervalo": APAGON_MUSICA_INTERVALO, "maximo": APAGON_MUSICA_MAX,
                         "probCorte": APAGON_MUSICA_PROB_CORTE},
    }


HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>FNAF 1 — Visor 3D de Animaciones</title>
<style>
  :root {
    --bg: #0c0d12;
    --panel: #14161f;
    --card: #1b1e2b;
    --border: #2a2e42;
    --fg: #edf0f7;
    --muted: #939bb4;
    --accent: #e5484d;
    --accent2: #5b8cff;
    --ok: #3dd68c;
  }
  * { box-sizing: border-box; }
  html, body {
    margin: 0; padding: 0; width: 100%; height: 100%;
    background: var(--bg); color: var(--fg);
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    font-size: 13px; overflow: hidden; user-select: none;
  }
  .app { display: grid; grid-template-columns: 295px 1fr; height: 100vh; }
  .sidebar {
    background: var(--panel); border-right: 1px solid var(--border);
    padding: 14px; overflow-y: auto; display: flex; flex-direction: column; gap: 14px;
  }
  .title { font-size: 15px; font-weight: 700; letter-spacing: 0.3px; display: flex; align-items: center; gap: 8px; }
  .badge { font-size: 10px; font-weight: 700; background: #2d1419; color: #ff7b7f; border: 1px solid #632229; padding: 2px 6px; border-radius: 99px; }
  .section-label { font-size: 11px; text-transform: uppercase; letter-spacing: 0.7px; color: var(--muted); margin-bottom: 6px; font-weight: 600; }
  .grid-2 { display: grid; grid-template-columns: 1fr 1fr; gap: 6px; }
  .grid-3 { display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 5px; }
  .btn {
    background: var(--card); color: var(--fg); border: 1px solid var(--border);
    border-radius: 7px; padding: 7px 9px; font-size: 12px; font-weight: 600;
    cursor: pointer; transition: background 0.12s, border-color 0.12s, transform 0.06s;
    text-align: center;
  }
  .btn:hover { background: #24283a; border-color: #3e4563; }
  .btn:active { transform: scale(0.98); }
  .btn.active { background: #243252; border-color: var(--accent2); color: #fff; }
  .btn.red-active { background: #3c181d; border-color: var(--accent); color: #ffd4d6; }
  .btn.stage-btn { background: #1d2824; border-color: #2f5c49; color: #a8f0cd; }
  .btn.stage-btn.active { background: #1c4435; border-color: var(--ok); color: #fff; }
  .state-list { display: flex; flex-direction: column; gap: 5px; }
  .state-item {
    background: var(--card); border: 1px solid var(--border); border-radius: 7px;
    padding: 7px 10px; text-align: left; cursor: pointer; color: var(--fg);
  }
  .state-item:hover { background: #24283a; }
  .state-item.active { background: #252f4d; border-color: var(--accent2); }
  .state-item.red.active { background: #3b171d; border-color: var(--accent); }
  .state-item .name { font-weight: 600; font-size: 12.5px; display: block; }
  .state-item .desc { font-size: 11px; color: var(--muted); display: block; margin-top: 2px; line-height: 1.25; }
  .trio-panel {
    background: #181a24; border: 1px solid #30354b; border-radius: 8px; padding: 9px;
    display: flex; flex-direction: column; gap: 6px;
  }
  .stage-area { position: relative; display: flex; flex-direction: column; height: 100vh; background: #050609; }
  .viewport-wrap { position: relative; flex: 1; min-height: 0; overflow: hidden; }
  canvas { width: 100%; height: 100%; display: block; cursor: grab; }
  canvas:active { cursor: grabbing; }
  .hud-top {
    position: absolute; top: 12px; left: 14px; right: 14px;
    display: flex; justify-content: space-between; align-items: flex-start; pointer-events: none;
  }
  .hud-pill {
    background: rgba(12, 14, 22, 0.78); border: 1px solid rgba(255,255,255,0.12);
    backdrop-filter: blur(6px); border-radius: 8px; padding: 7px 11px;
    font-size: 12px; pointer-events: auto; display: flex; align-items: center; gap: 10px;
  }
  .dot { width: 9px; height: 9px; border-radius: 50%; display: inline-block; }
  .cctv-overlay {
    position: absolute; inset: 0; pointer-events: none; display: none;
    background:
      repeating-linear-gradient(0deg, rgba(0,0,0,0.22) 0px, rgba(0,0,0,0.22) 1px, transparent 1px, transparent 3px),
      radial-gradient(circle at center, transparent 52%, rgba(0,0,0,0.68) 100%);
  }
  .cctv-overlay.on { display: block; }
  .cctv-frame {
    position: absolute; inset: 14px; border: 2px solid rgba(235,245,235,0.45);
  }
  .cctv-tag {
    position: absolute; top: 26px; left: 28px; font-family: Consolas, monospace;
    font-size: 14px; font-weight: 700; color: #e8f5e9; text-shadow: 0 0 8px rgba(0,0,0,0.9);
    display: flex; align-items: center; gap: 8px;
  }
  .rec-dot { width: 10px; height: 10px; border-radius: 50%; background: #ff2e2e; box-shadow: 0 0 8px #ff2e2e; animation: blink 1s infinite; }
  @keyframes blink { 0%,49%{opacity:1} 50%,100%{opacity:0.2} }
  .timeline {
    background: var(--panel); border-top: 1px solid var(--border);
    padding: 10px 16px; display: flex; flex-direction: column; gap: 8px;
  }
  .tl-row { display: flex; align-items: center; gap: 10px; }
  .tl-slider { flex: 1; accent-color: var(--accent); cursor: pointer; }
  .mono { font-family: Consolas, "Courier New", monospace; font-variant-numeric: tabular-nums; }
  .eye-bar-wrap { width: 96px; height: 10px; border-radius: 99px; background: #202433; border: 1px solid #353b54; overflow: hidden; }
  .eye-bar { height: 100%; width: 0%; transition: none; }
  .hint { font-size: 11px; color: var(--muted); line-height: 1.35; }
  .toggle-row { display: flex; align-items: center; justify-content: space-between; gap: 8px; }
</style>
</head>
<body>
<div class="app">
  <aside class="sidebar">
    <div>
      <div class="title">FNAF 1 — Visor 3D <span class="badge">LIVE WEBGL</span></div>
      <div class="hint" style="margin-top:4px;">Modelos, huesos, texturas y audio reales del add-on.</div>
    </div>

    <div>
      <div class="section-label">Modo / Personaje</div>
      <div style="margin-bottom:6px;">
        <button id="btnTrio" class="btn stage-btn" style="width:100%;">★ Escenario Completo (Los 3 Juntos)</button>
      </div>
      <div class="grid-2" id="charGrid">
        <button class="btn" data-char="freddy">Freddy</button>
        <button class="btn" data-char="bonnie">Bonnie</button>
        <button class="btn" data-char="chica">Chica</button>
        <button class="btn" data-char="foxy">Foxy</button>
      </div>
    </div>

    <div id="trioControls" class="trio-panel" style="display:none;">
      <div class="section-label" style="margin:0;">Control de Show Stage (Noche)</div>
      <div class="grid-2">
        <button class="btn red-active" id="wakeBonnie">Despertar Bonnie</button>
        <button class="btn red-active" id="wakeChica">Despertar Chica</button>
        <button class="btn red-active" id="wakeFreddy">Despertar Freddy</button>
        <button class="btn red-active" id="wakeAll">★ Despertar los 3</button>
      </div>
      <div class="grid-2">
        <button class="btn" id="sleepAll">Apagar todos</button>
        <button class="btn" id="dayStageAll">Actuación Día</button>
      </div>
    </div>

    <div id="singleStatesWrap">
      <div class="section-label">Animación</div>
      <div class="state-list" id="stateList"></div>
    </div>

    <div>
      <div class="section-label">Cámara Rápida</div>
      <div class="grid-3">
        <button class="btn" data-cam="front">Frente</button>
        <button class="btn" data-cam="three">3/4</button>
        <button class="btn" data-cam="side">Perfil</button>
        <button class="btn" data-cam="face">Cara/Ojos</button>
        <button class="btn" data-cam="cam1a">CAM 1A</button>
        <button class="btn" data-cam="back">Espalda</button>
      </div>
    </div>

    <div>
      <div class="section-label">Iluminación y Debug</div>
      <div class="grid-3" style="margin-bottom:6px;">
        <button class="btn" data-light="night">Noche</button>
        <button class="btn" data-light="dim">Penumbra</button>
        <button class="btn" data-light="day">Día</button>
      </div>
      <div class="grid-2">
        <button class="btn" id="btnCctv">Filtro CAM 1A</button>
        <button class="btn" id="btnSound">Sonido: ON</button>
      </div>
      <div style="margin-top:6px;">
        <button class="btn" id="btnSnap" style="width:100%;">📸 Guardar captura PNG</button>
      </div>
    </div>

    <div class="hint">
      <b>Controles:</b> Arrastra para rotar · Rueda para zoom · Clic derecho o Shift+arrastrar para mover · Espacio = Play/Pausa.
    </div>
  </aside>

  <main class="stage-area">
    <div class="viewport-wrap">
      <canvas id="glCanvas"></canvas>
      <div class="cctv-overlay" id="cctvOverlay">
        <div class="cctv-frame"></div>
        <div class="cctv-tag"><span class="rec-dot"></span> CAM 1A · SHOW STAGE</div>
      </div>
      <div class="hud-top">
        <div class="hud-pill" id="hudStatus">
          <span class="dot" id="hudDot" style="background:#ff2e2e;"></span>
          <span id="hudText" class="mono">FREDDY · despertar</span>
        </div>
        <div class="hud-pill">
          <span style="color:var(--muted);">Luz ojos:</span>
          <div class="eye-bar-wrap"><div class="eye-bar" id="eyeBar"></div></div>
          <span id="eyePct" class="mono" style="min-width:56px;text-align:right;">ROJO</span>
        </div>
      </div>
    </div>

    <div class="timeline">
      <div class="tl-row">
        <button class="btn" id="btnPlay" style="min-width:84px;">⏸ Pausa</button>
        <button class="btn" id="btnRestart" title="Reiniciar desde 0.00s">⏮</button>
        <button class="btn" id="btnStepBack" title="-1 tick (0.05s)">-1t</button>
        <button class="btn" id="btnStepFwd" title="+1 tick (0.05s)">+1t</button>
        <input id="tlSlider" class="tl-slider" type="range" min="0" max="1.6" step="0.005" value="0" />
        <span id="tlReadout" class="mono" style="min-width:118px;text-align:right;">0.00s / 1.60s</span>
      </div>
      <div class="tl-row" style="justify-content:space-between;">
        <div style="display:flex;gap:5px;align-items:center;">
          <span style="color:var(--muted);font-size:11px;">Velocidad:</span>
          <button class="btn" data-speed="0.25">0.25x</button>
          <button class="btn" data-speed="0.5">0.5x</button>
          <button class="btn active" data-speed="1">1x</button>
          <button class="btn" data-speed="1.5">1.5x</button>
        </div>
        <div class="mono" style="font-size:11px;color:var(--muted);" id="fpsInfo">60 FPS · Bedrock exact kinematics</div>
      </div>
    </div>
  </main>
</div>

<script>
const DATA = __PAYLOAD_JSON__;

// ── Mat4 helpers (column-major WebGL) ────────────────────────
function m4Identity() {
  const m = new Float32Array(16);
  m[0] = m[5] = m[10] = m[15] = 1;
  return m;
}
function m4Mul(a, b) {
  const out = new Float32Array(16);
  for (let c = 0; c < 4; c++) {
    const b0 = b[c*4], b1 = b[c*4+1], b2 = b[c*4+2], b3 = b[c*4+3];
    out[c*4]   = a[0]*b0 + a[4]*b1 + a[8]*b2  + a[12]*b3;
    out[c*4+1] = a[1]*b0 + a[5]*b1 + a[9]*b2  + a[13]*b3;
    out[c*4+2] = a[2]*b0 + a[6]*b1 + a[10]*b2 + a[14]*b3;
    out[c*4+3] = a[3]*b0 + a[7]*b1 + a[11]*b2 + a[15]*b3;
  }
  return out;
}
function m4Translate(x, y, z) {
  const m = m4Identity();
  m[12] = x; m[13] = y; m[14] = z;
  return m;
}
function m4Scale(x, y, z) {
  const m = m4Identity();
  m[0] = x; m[5] = y; m[10] = z;
  return m;
}
function m4BedrockRot(degX, degY, degZ) {
  // Exact Bedrock sign convention matching tools/fnaf1_v9_preview.py (_rot_eje): (-rx, +ry, -rz), order X -> Y -> Z
  const rx = -degX * Math.PI / 180;
  const ry =  degY * Math.PI / 180;
  const rz = -degZ * Math.PI / 180;
  const cx = Math.cos(rx), sx = Math.sin(rx);
  const cy = Math.cos(ry), sy = Math.sin(ry);
  const cz = Math.cos(rz), sz = Math.sin(rz);
  // Rx
  const mx = m4Identity();
  mx[5] = cx; mx[6] = sx; mx[9] = -sx; mx[10] = cx;
  // Ry
  const my = m4Identity();
  my[0] = cy; my[2] = -sy; my[8] = sy; my[10] = cy;
  // Rz
  const mz = m4Identity();
  mz[0] = cz; mz[1] = sz; mz[4] = -sz; mz[5] = cz;
  return m4Mul(mz, m4Mul(my, mx));
}
function m4Perspective(fovRad, aspect, near, far) {
  const f = 1 / Math.tan(fovRad / 2);
  const m = new Float32Array(16);
  m[0] = f / aspect; m[5] = f;
  m[10] = (far + near) / (near - far);
  m[11] = -1;
  m[14] = (2 * far * near) / (near - far);
  return m;
}
function m4LookAt(eye, target, up) {
  let zx = eye[0]-target[0], zy = eye[1]-target[1], zz = eye[2]-target[2];
  let zl = Math.hypot(zx, zy, zz) || 1;
  zx /= zl; zy /= zl; zz /= zl;
  let xx = up[1]*zz - up[2]*zy, xy = up[2]*zx - up[0]*zz, xz = up[0]*zy - up[1]*zx;
  let xl = Math.hypot(xx, xy, xz) || 1;
  xx /= xl; xy /= xl; xz /= xl;
  let yx = zy*xz - zz*xy, yy = zz*xx - zx*xz, yz = zx*xy - zy*xx;
  const m = new Float32Array(16);
  m[0]=xx; m[1]=yx; m[2]=zx; m[3]=0;
  m[4]=xy; m[5]=yy; m[6]=zy; m[7]=0;
  m[8]=xz; m[9]=yz; m[10]=zz; m[11]=0;
  m[12]=-(xx*eye[0]+xy*eye[1]+xz*eye[2]);
  m[13]=-(yx*eye[0]+yy*eye[1]+yz*eye[2]);
  m[14]=-(zx*eye[0]+zy*eye[1]+zz*eye[2]);
  m[15]=1;
  return m;
}
function rotPointBedrock(p, piv, rot) {
  let x = p[0]-piv[0], y = p[1]-piv[1], z = p[2]-piv[2];
  const rx = -rot[0]*Math.PI/180, ry = rot[1]*Math.PI/180, rz = -rot[2]*Math.PI/180;
  if (rx) { const c=Math.cos(rx), s=Math.sin(rx), ny=y*c-z*s, nz=y*s+z*c; y=ny; z=nz; }
  if (ry) { const c=Math.cos(ry), s=Math.sin(ry), nx=x*c+z*s, nz=-x*s+z*c; x=nx; z=nz; }
  if (rz) { const c=Math.cos(rz), s=Math.sin(rz), nx=x*c-y*s, ny=x*s+y*c; x=nx; y=ny; }
  return [x+piv[0], y+piv[1], z+piv[2]];
}

// ── Keyframe sampling ────────────────────────────────────────
const PARSED_ANIMS = {};
for (const cid of DATA.cast) {
  PARSED_ANIMS[cid] = {};
  for (const [st, clip] of Object.entries(DATA.anims[cid])) {
    const bones = {};
    for (const [bn, ch] of Object.entries(clip.b)) {
      const parsed = {};
      for (const k of ['r', 'p', 's']) {
        if (!ch[k]) continue;
        if (Array.isArray(ch[k])) {
          parsed[k] = { fixed: ch[k] };
        } else {
          const keys = Object.entries(ch[k]).map(([t, v]) => [parseFloat(t), v]).sort((a, b) => a[0] - b[0]);
          parsed[k] = { keys };
        }
      }
      bones[bn] = parsed;
    }
    PARSED_ANIMS[cid][st] = { len: clip.len, loop: clip.loop, bones };
  }
}

function sampleChannel(ch, t, def) {
  if (!ch) return def;
  if (ch.fixed) return ch.fixed;
  const keys = ch.keys;
  if (t <= keys[0][0]) return keys[0][1];
  const last = keys[keys.length - 1];
  if (t >= last[0]) return last[1];
  for (let i = 0; i < keys.length - 1; i++) {
    const [t0, v0] = keys[i], [t1, v1] = keys[i + 1];
    if (t <= t1) {
      const f = t1 <= t0 ? 0 : (t - t0) / (t1 - t0);
      return [v0[0] + (v1[0]-v0[0])*f, v0[1] + (v1[1]-v0[1])*f, v0[2] + (v1[2]-v0[2])*f];
    }
  }
  return last[1];
}

function smoothRedFactor(t) {
  const u = Math.max(0, Math.min(1, 1 - (t - 1.08) / 0.44));
  return u * u * (3 - 2 * u);
}

// ── WebGL setup ──────────────────────────────────────────────
const canvas = document.getElementById('glCanvas');
const gl = canvas.getContext('webgl', { antialias: true, preserveDrawingBuffer: true });
if (!gl) alert('WebGL no está disponible en este navegador.');

const VS = `
  precision highp float;
  attribute vec3 aPos;
  attribute vec3 aNorm;
  attribute vec2 aUv;
  uniform mat4 uProjView;
  uniform mat4 uModel;
  varying vec3 vNorm;
  varying vec2 vUv;
  void main() {
    vec4 wp = uModel * vec4(aPos, 1.0);
    gl_Position = uProjView * wp;
    vec3 n = mat3(uModel) * aNorm;
    vNorm = length(n) > 0.0001 ? normalize(n) : vec3(0.0, 1.0, 0.0);
    vUv = aUv;
  }`;

const FS = `
  precision highp float;
  uniform sampler2D uTex;
  uniform float uAmbient;
  uniform float uKey;
  uniform float uHeadLight;
  uniform float uCoolFill;
  uniform float uEmissive;
  uniform vec4 uOverlay;
  varying vec3 vNorm;
  varying vec2 vUv;
  void main() {
    vec4 tex = texture2D(uTex, vUv);
    if (tex.a < 0.5) discard;
    vec3 col;
    if (uEmissive > 0.5) {
      col = mix(tex.rgb, uOverlay.rgb, uOverlay.a);
    } else {
      vec3 l1 = normalize(vec3(0.32, 0.78, -0.55));
      vec3 l2 = normalize(vec3(-0.55, 0.25, 0.65));
      float diff = uAmbient + uKey * (0.78 * max(dot(vNorm, l1), 0.0) + 0.25 * max(dot(vNorm, l2), 0.0));
      col = tex.rgb * min(1.25, diff);
      vec3 amberKey = normalize(vec3(-0.26, 0.38, -1.0));
      float faceLight = 0.38 + 0.88 * max(dot(vNorm, amberKey), 0.0);
      col += vec3(0.015, 0.019, 0.027) * uCoolFill;
      col = mix(col, tex.rgb * vec3(1.24, 1.01, 0.72) * faceLight, uHeadLight);
    }
    gl_FragColor = vec4(col, 1.0);
  }`;

function compileShader(type, src) {
  const s = gl.createShader(type);
  gl.shaderSource(s, src);
  gl.compileShader(s);
  if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s));
  return s;
}
const prog = gl.createProgram();
gl.attachShader(prog, compileShader(gl.VERTEX_SHADER, VS));
gl.attachShader(prog, compileShader(gl.FRAGMENT_SHADER, FS));
gl.linkProgram(prog);
if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(prog));
gl.useProgram(prog);

const LOC = {
  aPos: gl.getAttribLocation(prog, 'aPos'),
  aNorm: gl.getAttribLocation(prog, 'aNorm'),
  aUv: gl.getAttribLocation(prog, 'aUv'),
  uProjView: gl.getUniformLocation(prog, 'uProjView'),
  uModel: gl.getUniformLocation(prog, 'uModel'),
  uTex: gl.getUniformLocation(prog, 'uTex'),
  uAmbient: gl.getUniformLocation(prog, 'uAmbient'),
  uKey: gl.getUniformLocation(prog, 'uKey'),
  uHeadLight: gl.getUniformLocation(prog, 'uHeadLight'),
  uCoolFill: gl.getUniformLocation(prog, 'uCoolFill'),
  uEmissive: gl.getUniformLocation(prog, 'uEmissive'),
  uOverlay: gl.getUniformLocation(prog, 'uOverlay'),
};

// Stage floor mesh (checkerboard dark tiles under animatronics)
const FLOOR_VS = `
  precision highp float;
  attribute vec3 aPos;
  uniform mat4 uProjView;
  varying vec3 vWp;
  void main() { vWp = aPos; gl_Position = uProjView * vec4(aPos, 1.0); }`;
const FLOOR_FS = `
  precision highp float;
  uniform float uLight;
  varying vec3 vWp;
  void main() {
    float r = length(vWp.xz);
    float fade = 1.0 - smoothstep(4.5, 11.5, r);
    float cx = floor(vWp.x * 1.25);
    float cz = floor(vWp.z * 1.25);
    float chk = mod(cx + cz, 2.0);
    vec3 c1 = mix(vec3(0.055, 0.058, 0.078), vec3(0.16, 0.17, 0.21), uLight);
    vec3 c2 = mix(vec3(0.085, 0.090, 0.115), vec3(0.24, 0.25, 0.30), uLight);
    vec3 col = mix(c1, c2, chk);
    vec3 bg = mix(vec3(0.02, 0.022, 0.032), vec3(0.14, 0.16, 0.20), uLight);
    gl_FragColor = vec4(mix(bg, col, fade), 1.0);
  }`;
const floorProg = gl.createProgram();
gl.attachShader(floorProg, compileShader(gl.VERTEX_SHADER, FLOOR_VS));
gl.attachShader(floorProg, compileShader(gl.FRAGMENT_SHADER, FLOOR_FS));
gl.linkProgram(floorProg);
const floorVbo = gl.createBuffer();
gl.bindBuffer(gl.ARRAY_BUFFER, floorVbo);
gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([
  -12,0,-12,  12,0,-12,  12,0,12,
  -12,0,-12,  12,0,12,  -12,0,12
]), gl.STATIC_DRAW);

// Office window reference glass (Z = -1.30, Y = 1.0..3.0, X = -1.5..1.5) shown on window/acercon/golpe
const GLASS_VS = `
  precision highp float;
  attribute vec3 aPos;
  uniform mat4 uProjView;
  void main() { gl_Position = uProjView * vec4(aPos, 1.0); }`;
const GLASS_FS = `
  precision highp float;
  uniform vec4 uColor;
  void main() { gl_FragColor = uColor; }`;
const glassProg = gl.createProgram();
gl.attachShader(glassProg, compileShader(gl.VERTEX_SHADER, GLASS_VS));
gl.attachShader(glassProg, compileShader(gl.FRAGMENT_SHADER, GLASS_FS));
gl.linkProgram(glassProg);
const glassPaneVbo = gl.createBuffer();
gl.bindBuffer(gl.ARRAY_BUFFER, glassPaneVbo);
gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([
  -1.5,1.0,-1.30,  1.5,1.0,-1.30,  1.5,3.0,-1.30,
  -1.5,1.0,-1.30,  1.5,3.0,-1.30, -1.5,3.0,-1.30,
]), gl.STATIC_DRAW);
const glassFrameVbo = gl.createBuffer();
gl.bindBuffer(gl.ARRAY_BUFFER, glassFrameVbo);
gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([
  -1.5,1.0,-1.30,  1.5,1.0,-1.30,
   1.5,1.0,-1.30,  1.5,3.0,-1.30,
   1.5,3.0,-1.30, -1.5,3.0,-1.30,
  -1.5,3.0,-1.30, -1.5,1.0,-1.30,
  -0.5,1.0,-1.30, -0.5,3.0,-1.30,
   0.5,1.0,-1.30,  0.5,3.0,-1.30,
]), gl.STATIC_DRAW);

function drawWindowGlass(pv) {
  if (LOC.aNorm >= 0) gl.disableVertexAttribArray(LOC.aNorm);
  if (LOC.aUv >= 0) gl.disableVertexAttribArray(LOC.aUv);
  gl.useProgram(glassProg);
  gl.uniformMatrix4fv(gl.getUniformLocation(glassProg, 'uProjView'), false, pv);
  const posLoc = gl.getAttribLocation(glassProg, 'aPos');
  const colLoc = gl.getUniformLocation(glassProg, 'uColor');
  gl.enableVertexAttribArray(posLoc);
  gl.enable(gl.BLEND);
  gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA);
  gl.depthMask(false);
  gl.bindBuffer(gl.ARRAY_BUFFER, glassPaneVbo);
  gl.vertexAttribPointer(posLoc, 3, gl.FLOAT, false, 0, 0);
  gl.uniform4f(colLoc, 0.42, 0.78, 0.96, 0.11);
  gl.drawArrays(gl.TRIANGLES, 0, 6);
  gl.bindBuffer(gl.ARRAY_BUFFER, glassFrameVbo);
  gl.vertexAttribPointer(posLoc, 3, gl.FLOAT, false, 0, 0);
  gl.uniform4f(colLoc, 0.45, 0.84, 1.0, 0.48);
  gl.drawArrays(gl.LINES, 0, 12);
  gl.depthMask(true);
  gl.disable(gl.BLEND);
}

// Office 1:1 doorway frame prop (opening X=-1..1, Y=0..2.8125 raised armored door lip, wall Z=-0.5..+0.5)
function makeBoxTriangles(x0, y0, z0, x1, y1, z1) {
  return [
    // north (-Z, inner face facing office)
    x0,y0,z0, x1,y0,z0, x1,y1,z0,  x0,y0,z0, x1,y1,z0, x0,y1,z0,
    // south (+Z, outer hallway face)
    x0,y0,z1, x1,y1,z1, x1,y0,z1,  x0,y0,z1, x0,y1,z1, x1,y1,z1,
    // west (-X)
    x0,y0,z0, x0,y1,z1, x0,y0,z1,  x0,y0,z0, x0,y1,z0, x0,y1,z1,
    // east (+X)
    x1,y0,z0, x1,y0,z1, x1,y1,z1,  x1,y0,z0, x1,y1,z1, x1,y1,z0,
    // up (+Y)
    x0,y1,z0, x1,y1,z0, x1,y1,z1,  x0,y1,z0, x1,y1,z1, x0,y1,z1,
    // down (-Y, underside of lintel / door lip!)
    x0,y0,z0, x1,y0,z1, x1,y0,z0,  x0,y0,z0, x0,y0,z1, x1,y0,z1,
  ];
}
const doorWallVbo = gl.createBuffer();
gl.bindBuffer(gl.ARRAY_BUFFER, doorWallVbo);
const doorWallVerts = [
  ...makeBoxTriangles(-2.25, 0.0, -0.50, -1.00, 4.10, 0.50), // jamba derecha (desde oficina)
  ...makeBoxTriangles( 1.00, 0.0, -0.50,  2.25, 4.10, 0.50), // jamba izquierda
  ...makeBoxTriangles(-2.25, 3.00, -0.50, 2.25, 4.10, 0.50), // dintel superior muro
];
gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(doorWallVerts), gl.STATIC_DRAW);

const doorLeafVbo = gl.createBuffer();
gl.bindBuffer(gl.ARRAY_BUFFER, doorLeafVbo);
// Hoja metálica blindada levantada (borde inferior exacto en Y=2.8125 = 45 px sobre piso!)
const doorLeafVerts = makeBoxTriangles(-1.00, 2.8125, -0.16, 1.00, 3.15, 0.16);
gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(doorLeafVerts), gl.STATIC_DRAW);

const doorEdgeVbo = gl.createBuffer();
gl.bindBuffer(gl.ARRAY_BUFFER, doorEdgeVbo);
gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([
  // Borde interno de la puerta (Z=-0.50) + borde de la hoja metálica (Y=2.8125)
  -1.0,0.0,-0.50, -1.0,3.0,-0.50,   1.0,0.0,-0.50,  1.0,3.0,-0.50,
  -1.0,3.0,-0.50,  1.0,3.0,-0.50,  -1.0,2.8125,-0.16, 1.0,2.8125,-0.16,
]), gl.STATIC_DRAW);

function drawDoorFrame(pv, blackoutDark) {
  if (LOC.aNorm >= 0) gl.disableVertexAttribArray(LOC.aNorm);
  if (LOC.aUv >= 0) gl.disableVertexAttribArray(LOC.aUv);
  gl.useProgram(glassProg);
  gl.uniformMatrix4fv(gl.getUniformLocation(glassProg, 'uProjView'), false, pv);
  const posLoc = gl.getAttribLocation(glassProg, 'aPos');
  const colLoc = gl.getUniformLocation(glassProg, 'uColor');
  gl.enableVertexAttribArray(posLoc);
  const dark = blackoutDark && lightMode === 'night';
  const k = lightMode === 'day' ? 1.0 : (lightMode === 'dim' ? 0.45 : (dark ? 0.06 : 0.16));

  // Muros de la puerta (semi-transparentes solo si ves de perfil para no tapar el cuerpo, opacos de frente)
  gl.bindBuffer(gl.ARRAY_BUFFER, doorWallVbo);
  gl.vertexAttribPointer(posLoc, 3, gl.FLOAT, false, 0, 0);
  gl.uniform4f(colLoc, 0.20 * k, 0.21 * k, 0.25 * k, 1.0);
  gl.drawArrays(gl.TRIANGLES, 0, doorWallVerts.length / 3);

  // Borde inferior metálico de la puerta blindada levantada (Y = 2.8125)
  gl.bindBuffer(gl.ARRAY_BUFFER, doorLeafVbo);
  gl.vertexAttribPointer(posLoc, 3, gl.FLOAT, false, 0, 0);
  gl.uniform4f(colLoc, 0.34 * k + 0.04, 0.36 * k + 0.04, 0.41 * k + 0.05, 1.0);
  gl.drawArrays(gl.TRIANGLES, 0, doorLeafVerts.length / 3);

  // Líneas de referencia sutiles del marco interior superior
  gl.enable(gl.BLEND);
  gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA);
  gl.bindBuffer(gl.ARRAY_BUFFER, doorEdgeVbo);
  gl.vertexAttribPointer(posLoc, 3, gl.FLOAT, false, 0, 0);
  gl.uniform4f(colLoc, 0.65, 0.72, 0.85, lightMode === 'day' ? 0.55 : (dark ? 0.06 : 0.28));
  gl.drawArrays(gl.LINES, 0, 8);
  gl.disable(gl.BLEND);
}

// ── Build per-character GPU meshes (grouped by bone + emissive) ─
const FACE_IDXS = [
  [2, 3, 0, 1], // north (-Z)
  [7, 6, 5, 4], // south (+Z)
  [6, 2, 1, 5], // east  (+X)
  [3, 7, 4, 0], // west  (-X)
  [3, 2, 6, 7], // up    (+Y)
  [4, 5, 1, 0], // down  (-Y)
];
const QUAD_UV = [[0,0],[1,0],[1,1],[0,1]];
const TRI = [0,1,2, 0,2,3];

const CHAR_GPU = {};
for (const cid of DATA.cast) {
  const m = DATA.models[cid];
  const headBones = new Set();
  for (const [i, bone] of m.bones.entries()) {
    if (bone.n === 'head' || headBones.has(bone.p)) headBones.add(i);
  }
  const buckets = new Map();
  for (const cube of m.cubes) {
    const [bidx, emissive, origin, size, rot, piv, uvs] = cube;
    const key = bidx * 2 + emissive;
    if (!buckets.has(key)) buckets.set(key, { bidx, emissive, verts: [] });
    const dst = buckets.get(key).verts;
    const [ox, oy, oz] = origin, [sx, sy, sz] = size;
    const corners = [
      [ox, oy, oz], [ox+sx, oy, oz], [ox+sx, oy+sy, oz], [ox, oy+sy, oz],
      [ox, oy, oz+sz], [ox+sx, oy, oz+sz], [ox+sx, oy+sy, oz+sz], [ox, oy+sy, oz+sz],
    ].map(pt => rot ? rotPointBedrock(pt, piv || [ox+sx/2, oy+sy/2, oz+sz/2], rot) : pt);

    for (let fi = 0; fi < 6; fi++) {
      const fuv = uvs[fi];
      if (!fuv) continue;
      const pts = FACE_IDXS[fi].map(i => corners[i]);
      const ux = pts[1][0]-pts[0][0], uy = pts[1][1]-pts[0][1], uz = pts[1][2]-pts[0][2];
      const vx = pts[3][0]-pts[0][0], vy = pts[3][1]-pts[0][1], vz = pts[3][2]-pts[0][2];
      // outward normal = cross(v, u)
      let nx = vy*uz - vz*uy, ny = vz*ux - vx*uz, nz = vx*uy - vy*ux;
      const nl = Math.hypot(nx, ny, nz) || 1;
      nx /= nl; ny /= nl; nz /= nl;
      const [u0, v0, uw, vh] = fuv;
      for (const ti of TRI) {
        const p = pts[ti];
        const qu = (u0 + QUAD_UV[ti][0] * uw) / m.tw;
        const qv = (v0 + QUAD_UV[ti][1] * vh) / m.th;
        dst.push(p[0], p[1], p[2], nx, ny, nz, qu, qv);
      }
    }
  }
  const allVerts = [];
  const groups = [];
  let offset = 0;
  for (const g of buckets.values()) {
    const count = g.verts.length / 8;
    groups.push({ bidx: g.bidx, emissive: g.emissive, head: headBones.has(g.bidx), offset, count });
    for (let i = 0; i < g.verts.length; i++) allVerts.push(g.verts[i]);
    offset += count;
  }
  const vbo = gl.createBuffer();
  gl.bindBuffer(gl.ARRAY_BUFFER, vbo);
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(allVerts), gl.STATIC_DRAW);

  const tex = gl.createTexture();
  gl.bindTexture(gl.TEXTURE_2D, tex);
  gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, 1, 1, 0, gl.RGBA, gl.UNSIGNED_BYTE, new Uint8Array([120,120,120,255]));
  const img = new Image();
  img.onload = () => {
    gl.bindTexture(gl.TEXTURE_2D, tex);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, img);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.NEAREST);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.NEAREST);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
  };
  img.src = DATA.textures[cid];

  CHAR_GPU[cid] = { vbo, tex, groups, bones: m.bones };
}

// ── Audio (Web Audio API decoding embedded .ogg sounds) ──────
let audioCtx = null;
const AUDIO_BUFS = {};
let soundEnabled = true;
const PITCH_CHAR = { freddy: 0.86, bonnie: 1.0, chica: 0.94, foxy: 1.05 };

async function ensureAudio() {
  if (!soundEnabled) return null;
  if (!audioCtx) {
    const Ctx = window.AudioContext || window.webkitAudioContext;
    if (!Ctx) return null;
    audioCtx = new Ctx();
  }
  if (audioCtx.state === 'suspended') await audioCtx.resume();
  return audioCtx;
}
let activeMusicSrc = null;
let musicRequest = 0;
let musicRate = 0;
function stopMusic() {
  musicRequest++;
  musicRate = 0;
  if (activeMusicSrc) {
    try { activeMusicSrc.stop(); } catch {}
    activeMusicSrc = null;
  }
}
async function playSfx(name, cid, vol = 0.72, isMusic = false) {
  if (!soundEnabled || !DATA.sounds[name]) return;
  const request = musicRequest;
  try {
    const ctx = await ensureAudio();
    if (!ctx) return;
    if (!AUDIO_BUFS[name]) {
      const bin = atob(DATA.sounds[name].split(',')[1]);
      const arr = new Uint8Array(bin.length);
      for (let i = 0; i < bin.length; i++) arr[i] = bin.charCodeAt(i);
      AUDIO_BUFS[name] = await ctx.decodeAudioData(arr.buffer);
    }
    if (isMusic && request !== musicRequest) return;
    const src = ctx.createBufferSource();
    src.buffer = AUDIO_BUFS[name];
    src.playbackRate.value = isMusic ? musicRate : (PITCH_CHAR[cid] || 1.0);
    const gain = ctx.createGain();
    gain.gain.value = vol;
    src.connect(gain).connect(ctx.destination);
    if (isMusic) {
      const combo = activeState === 'combo_freddy_apagon';
      const offset = combo ? playTime - BLACKOUT_APPROACH : playTime;
      const end = combo ? Math.min(src.buffer.duration, blackoutTiming.music) : src.buffer.duration;
      if (offset < 0 || offset >= end) return;
      src.start(0, offset, end - offset);
      activeMusicSrc = src;
    } else {
      src.start();
    }
  } catch {}
}

// ── App state ────────────────────────────────────────────────
const URL_PARAMS = new URLSearchParams(window.location.search);
let modeTrio = false;
let activeChar = DATA.cast.includes(URL_PARAMS.get('char')) ? URL_PARAMS.get('char') : 'freddy';
const validStates = new Set(DATA.states.map(s => s[0]));
let activeState = validStates.has(URL_PARAMS.get('state')) ? URL_PARAMS.get('state') : 'despertar';
let lightMode = ['night', 'dim', 'day'].includes(URL_PARAMS.get('light')) ? URL_PARAMS.get('light') : 'night';
let cctvOn = false;
let playing = true;
let speed = 1.0;
let playTime = 0.0;
let lastSfxPhase = -1;

// Trio Show Stage actors (al mirar desde -Z: +X queda a la izquierda y -X a la derecha -> Bonnie izq, Freddy centro, Chica der)
const TRIO = [
  { cid: 'bonnie', x:  2.6, state: 'apagado', t: 0, rojo: 0 },
  { cid: 'freddy', x:  0.0, state: 'apagado', t: 0, rojo: 0 },
  { cid: 'chica',  x: -2.6, state: 'apagado', t: 0, rojo: 0 },
];

// Camera spherical around target (world space: 1 block = 16 model units)
const cam = { yaw: 18, pitch: 8, dist: 5.4, tx: 0, ty: 1.85, tz: 0 };
const CAM_PRESETS = {
  front: { yaw: 0,   pitch: 5,  dist: 5.2, tx: 0, ty: 1.85, tz: 0 },
  three: { yaw: 24,  pitch: 9,  dist: 5.4, tx: 0, ty: 1.85, tz: 0 },
  side:  { yaw: 88,  pitch: 5,  dist: 5.2, tx: 0, ty: 1.85, tz: 0 },
  face:  { yaw: 10,  pitch: 4,  dist: 2.35, tx: 0, ty: 2.18, tz: 0 },
  cam1a: { yaw: -16, pitch: 11, dist: 8.6, tx: 0, ty: 1.95, tz: 0 },
  back:  { yaw: 180, pitch: 8,  dist: 5.4, tx: 0, ty: 1.85, tz: 0 },
};

const BLACKOUT_APPROACH = 2.5;
const BLACKOUT_MUSIC = PARSED_ANIMS.freddy.freddy_apagon.len;
const BLACKOUT_DOOR_Z = 0.85;
const BLACKOUT_ENTRY_LEN = PARSED_ANIMS.freddy.entrar_puerta.len;
const BLACKOUT_ENTRY_START_Z = 0.35;
const BLACKOUT_ENTRY_END_Z = -1.75;
const BLACKOUT_RUSH_SPEED = 7.2;
const BLACKOUT_ATTACK_Z = -3.65;

function rollBlackoutTiming() {
  const { intervalo, maximo, probCorte } = DATA.musicaApagon;
  let music = intervalo;
  while (music < maximo && Math.random() >= probCorte) music += intervalo;
  const entryStart = BLACKOUT_APPROACH + music + 1.5;
  const rushStart = entryStart + BLACKOUT_ENTRY_LEN;
  const attackStart = rushStart + (BLACKOUT_ENTRY_END_Z - BLACKOUT_ATTACK_Z) / BLACKOUT_RUSH_SPEED;
  return { music, entryStart, rushStart, attackStart };
}
let blackoutTiming = rollBlackoutTiming();

function blackoutHeadLight(t) {
  const phase = t % DATA.focoApagon.periodo;
  if (DATA.focoApagon.cortes.some(([start, end]) => phase >= start && phase < end)) return 0;
  return 0.93 - 0.04 * Math.sin(Math.PI * 2 * 1.7 * t) - 0.025 * Math.sin(Math.PI * 2 * 3.15 * t);
}

function syncBlackoutMusic(active) {
  const rate = active && soundEnabled && playing ? speed : 0;
  if (musicRate === rate) return;
  stopMusic();
  if (!rate) return;
  musicRate = rate;
  playSfx('toreador', 'freddy', 0.72, true);
}

function currentClipInfo() {
  if (activeState === 'combo_despertar') {
    const runLen = PARSED_ANIMS[activeChar].run.len;
    return { len: 0.90 + 1.60 + runLen * 2, loop: true };
  }
  if (activeState === 'combo_entrar_puerta') {
    return { len: 0.35 + 0.85 + 0.95, loop: true };
  }
  if (activeState === 'combo_freddy_apagon') {
    return { len: blackoutTiming.attackStart + PARSED_ANIMS[activeChar].jumpscare.len, loop: true };
  }
  if (activeState === 'freddy_apagon') {
    return { len: BLACKOUT_MUSIC, loop: true };
  }
  const c = PARSED_ANIMS[activeChar][activeState];
  return { len: c.len, loop: c.loop };
}

function resolveSingleState(t) {
  if (activeState === 'combo_despertar') {
    if (t < 0.90) return { st: 'apagado', lt: t, rojo: 0, hidePupils: true, phase: 0, oz: 0, door: false };
    if (t < 2.50) {
      const dt = t - 0.90;
      return { st: 'despertar', lt: dt, rojo: smoothRedFactor(dt), hidePupils: false, phase: 1, oz: 0, door: false };
    }
    const rt = t - 2.50;
    const runLen = PARSED_ANIMS[activeChar].run.len;
    const rojo = Math.max(0, 1 - rt * 3.5) * smoothRedFactor(1.60);
    return { st: 'run', lt: rt % runLen, rojo, hidePupils: false, phase: 2, oz: 0, door: false };
  }
  if (activeState === 'combo_entrar_puerta') {
    if (t < 0.35) {
      return { st: 'window', lt: t, rojo: 0, hidePupils: false, phase: 0, oz: 0.95, door: true };
    }
    if (t < 1.20) {
      const dt = t - 0.35;
      const u = dt / 0.85;
      const ease = u * u * (3 - 2 * u);
      const phase = dt >= 0.45 ? 2 : (dt >= 0.14 ? 1 : 0);
      return { st: 'entrar_puerta', lt: dt, rojo: 0, hidePupils: false, phase, oz: 0.45 - 1.95 * ease, door: true };
    }
    const rt = t - 1.20;
    const runLen = PARSED_ANIMS[activeChar].run.len;
    return { st: 'run', lt: rt % runLen, rojo: 0, hidePupils: false, phase: 3, oz: -1.50 - rt * 2.2, door: true };
  }
  if (activeState === 'combo_freddy_apagon') {
    const { music, entryStart, rushStart, attackStart } = blackoutTiming;
    if (t < BLACKOUT_APPROACH) {
      const u = t / BLACKOUT_APPROACH;
      const walkLen = PARSED_ANIMS[activeChar].walk.len;
      const stepPhase = Math.floor(t / 0.70);
      return { st: 'walk', lt: t % walkLen, rojo: 0, hidePupils: false, phase: 10 + stepPhase, oz: BLACKOUT_DOOR_Z + 2.95 * (1 - u), door: true, blackoutDark: true };
    }
    const mt = t - BLACKOUT_APPROACH;
    if (mt < music) {
      return { st: 'freddy_apagon', lt: mt, rojo: 0, hidePupils: false, phase: 20, oz: BLACKOUT_DOOR_Z, headLight: blackoutHeadLight(mt), door: true, blackoutDark: true };
    }
    if (t < entryStart) {
      const lt = Math.min(mt, PARSED_ANIMS[activeChar].freddy_apagon.len);
      return { st: 'freddy_apagon', lt, rojo: 0, hidePupils: true, phase: 21, oz: BLACKOUT_DOOR_Z, door: true, blackoutDark: true };
    }
    if (t < rushStart) {
      const et = t - entryStart;
      const u = et / BLACKOUT_ENTRY_LEN;
      const ease = u * u * (3 - 2 * u);
      const oz = BLACKOUT_ENTRY_START_Z + (BLACKOUT_ENTRY_END_Z - BLACKOUT_ENTRY_START_Z) * ease;
      const phase = t >= entryStart + DATA.entrada.pisada ? 24 : (t >= entryStart + DATA.entrada.mano ? 23 : 22);
      return { st: 'entrar_puerta', lt: et, rojo: 0, hidePupils: false, phase, oz, door: true, blackoutDark: true };
    }
    if (t < attackStart) {
      const rt = t - rushStart;
      const oz = BLACKOUT_ENTRY_END_Z - BLACKOUT_RUSH_SPEED * rt;
      return { st: 'run', lt: rt % PARSED_ANIMS[activeChar].run.len, rojo: 0, hidePupils: false, phase: 25, oz, door: true, blackoutDark: true };
    }
    return { st: 'jumpscare', lt: t - attackStart, rojo: 0, hidePupils: false, phase: 26, oz: BLACKOUT_ATTACK_Z, door: true, blackoutDark: true };
  }
  const c = PARSED_ANIMS[activeChar][activeState];
  const lt = c.loop === true ? (t % c.len) : Math.min(t, c.len);
  const rojo = activeState === 'despertar' ? smoothRedFactor(lt) : 0;
  let oz = entityForwardOffsetZ(activeState, lt);
  let headLight = 0;
  let door = false;
  let blackoutDark = false;
  let phase = 0;
  if (activeState === 'entrar_puerta') {
    const u = Math.min(1, lt / 0.85);
    oz = 0.45 - 1.95 * (u * u * (3 - 2 * u));
    door = true;
  } else if (activeState === 'freddy_apagon') {
    oz = BLACKOUT_DOOR_Z;
    headLight = t < BLACKOUT_MUSIC ? blackoutHeadLight(t) : 0;
    phase = t < BLACKOUT_MUSIC ? 20 : 21;
    door = true;
    blackoutDark = true;
  }
  return { st: activeState, lt, rojo, hidePupils: activeState === 'apagado' || phase === 21, phase, oz, headLight, door, blackoutDark };
}

function entityForwardOffsetZ(st, lt) {
  // Replica el avance real de la entidad en animatronicos_ia.js (en el visor -Z es hacia adelante / hacia el vidrio).
  if (st === 'acercon') {
    let k = 0;
    if (lt <= 0.05) {
      k = 0;
    } else if (lt < 0.20) {
      const u = (lt - 0.05) / 0.15;
      k = u * u * (3 - 2 * u);
    } else if (lt < 0.92) {
      k = 1;
    } else {
      k = Math.max(0, (1.40 - lt) / 0.48);
    }
    return -0.16 * k;
  }
  if (st === 'golpe') {
    const k = lt < 1.10 ? Math.min(1, lt / 0.15) : Math.max(0, (1.70 - lt) / 0.60);
    return -0.20 * k;
  }
  return 0;
}

function computeBoneMatrices(cid, st, lt, worldOffsetX, worldOffsetZ = 0) {
  const gpu = CHAR_GPU[cid];
  const clip = PARSED_ANIMS[cid][st];
  const rootMat = m4Mul(m4Translate(worldOffsetX, 0, worldOffsetZ), m4Scale(1/16, 1/16, 1/16));
  const mats = new Array(gpu.bones.length);
  for (let i = 0; i < gpu.bones.length; i++) {
    const b = gpu.bones[i];
    const ch = clip.bones[b.n];
    const parentMat = b.p >= 0 ? mats[b.p] : rootMat;
    if (!ch) {
      mats[i] = parentMat;
      continue;
    }
    const [px, py, pz] = b.v;
    const sc = sampleChannel(ch.s, lt, [1, 1, 1]);
    const ro = sampleChannel(ch.r, lt, [0, 0, 0]);
    const po = sampleChannel(ch.p, lt, [0, 0, 0]);
    let local = m4Translate(-px, -py, -pz);
    if (sc[0] !== 1 || sc[1] !== 1 || sc[2] !== 1) local = m4Mul(m4Scale(sc[0], sc[1], sc[2]), local);
    if (ro[0] || ro[1] || ro[2]) local = m4Mul(m4BedrockRot(ro[0], ro[1], ro[2]), local);
    local = m4Mul(m4Translate(px + po[0], py + po[1], pz + po[2]), local);
    mats[i] = m4Mul(parentMat, local);
  }
  return mats;
}

function drawActor(projView, cid, st, lt, rojo, hidePupils, offsetX, offsetZ = 0, headLight = 0, blackoutDark = false) {
  const gpu = CHAR_GPU[cid];
  const mats = computeBoneMatrices(cid, st, lt, offsetX, offsetZ);
  let amb = lightMode === 'day' ? 0.56 : (lightMode === 'dim' ? 0.24 : 0.13);
  let key = lightMode === 'day' ? 0.62 : (lightMode === 'dim' ? 0.30 : 0.17);
  let coolFill = 0;
  const blackoutNight = blackoutDark && lightMode === 'night';
  if (blackoutNight) {
    const distFade = Math.max(0, 1 - Math.max(0, offsetZ - BLACKOUT_DOOR_Z) / 2.95);
    amb = hidePupils ? 0.12 : 0.10 + 0.06 * distFade;
    key = 0;
    coolFill = hidePupils ? 0.75 : 0.76 + 0.24 * distFade;
  } else {
    headLight = 0;
  }

  gl.useProgram(prog);
  gl.uniformMatrix4fv(LOC.uProjView, false, projView);
  gl.uniform1f(LOC.uKey, key);
  gl.uniform4f(LOC.uOverlay, 1.0, 0.05, 0.04, rojo);

  gl.activeTexture(gl.TEXTURE0);
  gl.bindTexture(gl.TEXTURE_2D, gpu.tex);
  gl.uniform1i(LOC.uTex, 0);

  gl.bindBuffer(gl.ARRAY_BUFFER, gpu.vbo);
  gl.enableVertexAttribArray(LOC.aPos);
  gl.enableVertexAttribArray(LOC.aNorm);
  gl.enableVertexAttribArray(LOC.aUv);
  gl.vertexAttribPointer(LOC.aPos,  3, gl.FLOAT, false, 32, 0);
  gl.vertexAttribPointer(LOC.aNorm, 3, gl.FLOAT, false, 32, 12);
  gl.vertexAttribPointer(LOC.aUv,   2, gl.FLOAT, false, 32, 24);

  for (const g of gpu.groups) {
    if (g.emissive && hidePupils) continue;
    const boneHeadLight = g.head ? headLight : 0;
    const inShadow = blackoutNight && boneHeadLight === 0;
    gl.uniform1f(LOC.uAmbient, inShadow ? 0.065 : amb);
    gl.uniform1f(LOC.uCoolFill, inShadow ? 0.4 : coolFill);
    gl.uniform1f(LOC.uHeadLight, boneHeadLight);
    gl.uniform1f(LOC.uEmissive, g.emissive ? 1.0 : 0.0);
    gl.uniformMatrix4fv(LOC.uModel, false, mats[g.bidx]);
    gl.drawArrays(gl.TRIANGLES, g.offset, g.count);
  }
}

// ── UI Wiring ────────────────────────────────────────────────
const stateListEl = document.getElementById('stateList');
for (const [id, label, desc] of DATA.states) {
  const btn = document.createElement('button');
  const isHi = ['despertar', 'apagado', 'combo_despertar', 'acercon', 'entrar_puerta', 'combo_entrar_puerta', 'freddy_apagon', 'combo_freddy_apagon'].includes(id);
  btn.className = 'state-item' + (isHi ? ' red' : '');
  btn.dataset.state = id;
  btn.innerHTML = `<span class="name">${label}</span><span class="desc">${desc}</span>`;
  btn.onclick = () => {
    stopMusic();
    modeTrio = false;
    activeState = id;
    if (id === 'combo_freddy_apagon') blackoutTiming = rollBlackoutTiming();
    if (id === 'combo_freddy_apagon' || id === 'freddy_apagon') {
      activeChar = 'freddy';
      lightMode = 'night';
      Object.assign(cam, { yaw: 12, pitch: 4, dist: 5.0, tx: 0, ty: 1.95, tz: -0.2 });
    } else if (id === 'combo_entrar_puerta' || id === 'entrar_puerta') {
      Object.assign(cam, { yaw: 28, pitch: 8, dist: 5.8, tx: 0, ty: 1.85, tz: -0.4 });
    }
    playTime = 0;
    lastSfxPhase = -1;
    playing = true;
    if (id === 'despertar') playSfx('despertar', activeChar, 0.72);
    if (id === 'entrar_puerta') setTimeout(() => playSfx('mano_puerta', activeChar, 0.82), 150);
    if (id === 'golpe') setTimeout(() => playSfx('golpe', activeChar, 0.65), 200);
    syncUI();
  };
  stateListEl.appendChild(btn);
}

document.querySelectorAll('#charGrid .btn').forEach(b => {
  b.onclick = () => {
    modeTrio = false;
    activeChar = b.dataset.char;
    playTime = 0;
    lastSfxPhase = -1;
    if (activeState === 'despertar') playSfx('despertar', activeChar, 0.72);
    syncUI();
  };
});

document.getElementById('btnTrio').onclick = () => {
  stopMusic();
  modeTrio = true;
  Object.assign(cam, CAM_PRESETS.cam1a);
  syncUI();
};

function triggerTrioWake(cids) {
  for (const a of TRIO) {
    if (cids.includes(a.cid)) {
      a.state = 'despertar';
      a.t = 0;
      a.rojo = 1;
      playSfx('despertar', a.cid, 0.65);
    }
  }
}
document.getElementById('wakeBonnie').onclick = () => triggerTrioWake(['bonnie']);
document.getElementById('wakeChica').onclick  = () => triggerTrioWake(['chica']);
document.getElementById('wakeFreddy').onclick = () => triggerTrioWake(['freddy']);
document.getElementById('wakeAll').onclick    = () => {
  triggerTrioWake(['bonnie']);
  setTimeout(() => triggerTrioWake(['chica']), 260);
  setTimeout(() => triggerTrioWake(['freddy']), 520);
};
document.getElementById('sleepAll').onclick = () => {
  for (const a of TRIO) { a.state = 'apagado'; a.t = 0; a.rojo = 0; }
};
document.getElementById('dayStageAll').onclick = () => {
  lightMode = 'day';
  for (const a of TRIO) { a.state = 'stage'; a.t = 0; a.rojo = 0; }
  syncUI();
};

document.querySelectorAll('[data-cam]').forEach(b => {
  b.onclick = () => {
    const p = CAM_PRESETS[b.dataset.cam];
    Object.assign(cam, p);
    if (b.dataset.cam === 'cam1a') {
      cctvOn = true;
      document.getElementById('cctvOverlay').classList.add('on');
    }
    syncUI();
  };
});

document.querySelectorAll('[data-light]').forEach(b => {
  b.onclick = () => { lightMode = b.dataset.light; syncUI(); };
});

document.getElementById('btnCctv').onclick = () => {
  cctvOn = !cctvOn;
  document.getElementById('cctvOverlay').classList.toggle('on', cctvOn);
  syncUI();
};
document.getElementById('btnSound').onclick = () => {
  soundEnabled = !soundEnabled;
  if (!soundEnabled) stopMusic();
  syncUI();
};
document.getElementById('btnSnap').onclick = () => {
  const link = document.createElement('a');
  link.download = `fnaf1_${modeTrio ? 'escenario' : activeChar + '_' + activeState}.png`;
  link.href = canvas.toDataURL('image/png');
  link.click();
};

const tlSlider = document.getElementById('tlSlider');
document.getElementById('btnPlay').onclick = () => { playing = !playing; syncUI(); };
document.getElementById('btnRestart').onclick = () => {
  stopMusic();
  if (modeTrio) {
    for (const a of TRIO) { a.t = 0; }
  } else {
    playTime = 0; lastSfxPhase = -1;
    if (activeState === 'combo_freddy_apagon') {
      blackoutTiming = rollBlackoutTiming();
      syncUI();
    }
    if (activeState === 'despertar') playSfx('despertar', activeChar, 0.72);
    if (activeState === 'entrar_puerta') setTimeout(() => playSfx('mano_puerta', activeChar, 0.82), 150);
  }
};
document.getElementById('btnStepBack').onclick = () => { playing = false; playTime = Math.max(0, playTime - 0.05); syncUI(); };
document.getElementById('btnStepFwd').onclick  = () => { playing = false; playTime = Math.min(currentClipInfo().len, playTime + 0.05); syncUI(); };
tlSlider.oninput = () => { playing = false; playTime = parseFloat(tlSlider.value); syncUI(); };

document.querySelectorAll('[data-speed]').forEach(b => {
  b.onclick = () => { speed = parseFloat(b.dataset.speed); syncUI(); };
});

window.addEventListener('keydown', e => {
  if (e.code === 'Space' && e.target.tagName !== 'BUTTON') { e.preventDefault(); playing = !playing; syncUI(); }
});

// Pointer orbit / pan / zoom
let dragMode = null, lx = 0, ly = 0;
canvas.addEventListener('contextmenu', e => e.preventDefault());
canvas.addEventListener('pointerdown', e => {
  canvas.setPointerCapture(e.pointerId);
  dragMode = (e.button === 2 || e.shiftKey) ? 'pan' : 'orbit';
  lx = e.clientX; ly = e.clientY;
});
canvas.addEventListener('pointermove', e => {
  if (!dragMode) return;
  const dx = e.clientX - lx, dy = e.clientY - ly;
  lx = e.clientX; ly = e.clientY;
  if (dragMode === 'orbit') {
    cam.yaw += dx * 0.45;
    cam.pitch = Math.max(-55, Math.min(65, cam.pitch + dy * 0.35));
  } else {
    const rad = cam.yaw * Math.PI / 180;
    const scale = cam.dist * 0.0018;
    cam.tx += Math.cos(rad) * dx * scale;
    cam.tz -= Math.sin(rad) * dx * scale;
    cam.ty += dy * scale;
  }
});
canvas.addEventListener('pointerup', () => { dragMode = null; });
canvas.addEventListener('wheel', e => {
  e.preventDefault();
  cam.dist = Math.max(1.4, Math.min(14.0, cam.dist * (1 + e.deltaY * 0.001)));
}, { passive: false });

function syncUI() {
  document.getElementById('btnTrio').classList.toggle('active', modeTrio);
  document.getElementById('trioControls').style.display = modeTrio ? 'flex' : 'none';
  document.getElementById('singleStatesWrap').style.display = modeTrio ? 'none' : 'block';
  document.querySelectorAll('#charGrid .btn').forEach(b => b.classList.toggle('active', !modeTrio && b.dataset.char === activeChar));
  document.querySelectorAll('.state-item').forEach(b => b.classList.toggle('active', b.dataset.state === activeState));
  document.querySelectorAll('[data-light]').forEach(b => b.classList.toggle('active', b.dataset.light === lightMode));
  document.getElementById('btnCctv').classList.toggle('active', cctvOn);
  document.getElementById('btnSound').textContent = soundEnabled ? 'Sonido: ON' : 'Sonido: OFF';
  document.getElementById('btnSound').classList.toggle('active', soundEnabled);
  document.getElementById('btnPlay').textContent = playing ? '⏸ Pausa' : '▶ Play';
  document.querySelectorAll('[data-speed]').forEach(b => b.classList.toggle('active', parseFloat(b.dataset.speed) === speed));
  if (!modeTrio) {
    const info = currentClipInfo();
    tlSlider.max = info.len.toFixed(3);
  }
}
syncUI();

// ── Render loop ──────────────────────────────────────────────
let prevTs = performance.now();
let framesCount = 0, fpsTs = prevTs;

function frame(now) {
  const dt = Math.min(0.05, (now - prevTs) / 1000);
  prevTs = now;
  framesCount++;
  if (now - fpsTs >= 500) {
    const fps = Math.round(framesCount * 1000 / (now - fpsTs));
    document.getElementById('fpsInfo').textContent = `${fps} FPS · Bedrock exact kinematics`;
    framesCount = 0; fpsTs = now;
  }

  const dpr = Math.min(window.devicePixelRatio || 1, 2);
  const cw = Math.floor(canvas.clientWidth * dpr);
  const ch = Math.floor(canvas.clientHeight * dpr);
  if (canvas.width !== cw || canvas.height !== ch) { canvas.width = cw; canvas.height = ch; }
  gl.viewport(0, 0, cw, ch);

  const bgV = lightMode === 'day' ? [0.14, 0.16, 0.20] : (lightMode === 'dim' ? [0.05, 0.055, 0.075] : [0.02, 0.022, 0.032]);
  gl.clearColor(bgV[0], bgV[1], bgV[2], 1.0);
  gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
  gl.enable(gl.DEPTH_TEST);
  gl.disable(gl.CULL_FACE);

  const yr = cam.yaw * Math.PI / 180;
  const pr = cam.pitch * Math.PI / 180;
  // Front of model is -Z, so yaw=0 puts camera on -Z looking toward +Z!
  const eye = [
    cam.tx - Math.sin(yr) * Math.cos(pr) * cam.dist,
    cam.ty + Math.sin(pr) * cam.dist,
    cam.tz - Math.cos(yr) * Math.cos(pr) * cam.dist,
  ];
  const proj = m4Perspective(42 * Math.PI / 180, cw / Math.max(1, ch), 0.1, 60.0);
  const view = m4LookAt(eye, [cam.tx, cam.ty, cam.tz], [0, 1, 0]);
  const pv = m4Mul(proj, view);

  // Draw floor
  if (LOC.aNorm >= 0) gl.disableVertexAttribArray(LOC.aNorm);
  if (LOC.aUv >= 0) gl.disableVertexAttribArray(LOC.aUv);
  gl.useProgram(floorProg);
  gl.uniformMatrix4fv(gl.getUniformLocation(floorProg, 'uProjView'), false, pv);
  gl.uniform1f(gl.getUniformLocation(floorProg, 'uLight'), lightMode === 'day' ? 1.0 : (lightMode === 'dim' ? 0.35 : 0.0));
  gl.bindBuffer(gl.ARRAY_BUFFER, floorVbo);
  const fLoc = gl.getAttribLocation(floorProg, 'aPos');
  gl.enableVertexAttribArray(fLoc);
  gl.vertexAttribPointer(fLoc, 3, gl.FLOAT, false, 0, 0);
  gl.drawArrays(gl.TRIANGLES, 0, 6);

  if (modeTrio) {
    let maxRojo = 0, anyAwake = false;
    for (const a of TRIO) {
      if (playing) {
        a.t += dt * speed;
        if (a.state === 'despertar') {
          if (a.t >= 1.60) {
            a.state = 'cam';
            a.t = 0;
          }
          a.rojo = smoothRedFactor(Math.min(a.t, 1.60));
        } else {
          a.rojo = Math.max(0, a.rojo - dt * 3.5);
        }
      }
      const clip = PARSED_ANIMS[a.cid][a.state];
      const lt = clip.loop === true ? (a.t % clip.len) : Math.min(a.t, clip.len);
      drawActor(pv, a.cid, a.state, lt, a.rojo, a.state === 'apagado', a.x);
      if (a.rojo > maxRojo) maxRojo = a.rojo;
      if (a.state !== 'apagado') anyAwake = true;
    }
    document.getElementById('hudText').textContent = 'SHOW STAGE · BONNIE / FREDDY / CHICA';
    updateEyeHud(maxRojo, !anyAwake);
    document.getElementById('tlReadout').textContent = 'ESCENARIO VIVO';
  } else {
    let info = currentClipInfo();
    if (playing) {
      playTime += dt * speed;
      if (playTime > info.len) {
        if (info.loop === true) {
          playTime = playTime % info.len;
          lastSfxPhase = -1;
          if (activeState === 'freddy_apagon') stopMusic();
          if (activeState === 'combo_freddy_apagon') {
            blackoutTiming = rollBlackoutTiming();
            info = currentClipInfo();
            tlSlider.max = info.len.toFixed(3);
          }
        } else {
          playTime = info.len;
        }
      }
    }
    const r = resolveSingleState(playTime);
    syncBlackoutMusic(r.phase === 20);
    if (playing && activeState === 'combo_despertar' && r.phase === 1 && lastSfxPhase !== 1) {
      lastSfxPhase = 1;
      playSfx('despertar', activeChar, 0.72);
    }
    if (playing && activeState === 'combo_despertar' && r.phase === 2 && lastSfxPhase !== 2) {
      lastSfxPhase = 2;
      playSfx('paso_rapido', activeChar, 0.55);
    }
    if (playing && activeState === 'combo_entrar_puerta' && r.phase === 1 && lastSfxPhase !== 1) {
      lastSfxPhase = 1;
      playSfx('mano_puerta', activeChar, 0.85);
    }
    if (playing && activeState === 'combo_entrar_puerta' && r.phase === 2 && lastSfxPhase !== 2) {
      lastSfxPhase = 2;
      playSfx('paso_rapido', activeChar, 0.72);
    }
    if (playing && activeState === 'combo_freddy_apagon' && r.phase >= 10 && r.phase < 20 && lastSfxPhase !== r.phase) {
      lastSfxPhase = r.phase;
      playSfx('paso', 'freddy', 0.62);
    }
    if (playing && activeState === 'combo_freddy_apagon' && r.phase >= 22 && r.phase <= 24 && lastSfxPhase !== r.phase) {
      lastSfxPhase = r.phase;
      playSfx(r.phase === 23 ? 'mano_puerta' : 'paso_entrada', 'freddy', 0.85);
    }
    if (r.door) {
      drawDoorFrame(pv, r.blackoutDark);
    }
    drawActor(pv, activeChar, r.st, r.lt, r.rojo, r.hidePupils, 0, r.oz, r.headLight, r.blackoutDark);
    if (!r.blackoutDark && (r.st === 'acercon' || r.st === 'golpe' || r.st === 'window')) {
      drawWindowGlass(pv);
    }
    tlSlider.value = playTime.toFixed(3);
    document.getElementById('tlReadout').textContent = `${playTime.toFixed(2)}s / ${info.len.toFixed(2)}s`;
    document.getElementById('hudText').textContent = `${activeChar.toUpperCase()} · ${r.st}`;
    updateEyeHud(r.rojo, r.hidePupils || (r.st === 'despertar' && r.lt < 0.36));
  }

  requestAnimationFrame(frame);
}

function updateEyeHud(rojo, off) {
  const bar = document.getElementById('eyeBar');
  const pct = document.getElementById('eyePct');
  const dot = document.getElementById('hudDot');
  if (off) {
    bar.style.width = '0%';
    pct.textContent = 'OFF';
    dot.style.background = '#525870';
  } else {
    const rCol = Math.round(255);
    const gCol = Math.round(240 * (1 - rojo) + 20 * rojo);
    const bCol = Math.round(255 * (1 - rojo) + 18 * rojo);
    bar.style.width = '100%';
    bar.style.background = `rgb(${rCol},${gCol},${bCol})`;
    dot.style.background = `rgb(${rCol},${gCol},${bCol})`;
    pct.textContent = rojo > 0.85 ? 'ROJO' : (rojo > 0.05 ? `FADE ${Math.round(rojo*100)}%` : 'BLANCO');
  }
}

requestAnimationFrame(frame);
</script>
</body>
</html>
"""


def main():
    payload = build_payload()
    encoded = json.dumps(payload, separators=(",", ":"), ensure_ascii=False)
    html = HTML_TEMPLATE.replace("__PAYLOAD_JSON__", encoded)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(html, encoding="utf-8")
    print(f"Visor 3D generado: {OUT} ({OUT.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
