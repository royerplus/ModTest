"""Genera hojas cuadro a cuadro (PNG) y GIFs animados de cualquier estado de los animatrónicos FNAF 1.

Uso:
  python .agents/skills/fnaf1-visor-animaciones/scripts/capturar_animacion.py --estado despertar --salida <dir> --modo noche --gif
"""

import argparse
import os
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[4]
FNAF_ROOT = ROOT / "mods" / "fnaf1"
sys.path.insert(0, str(FNAF_ROOT / "tools"))
import fnaf1_v9_preview as PV  # noqa: E402
import fnaf1_posar as PS  # noqa: E402

MOD = str(FNAF_ROOT / "mod-fnaf1")

VIEWS = {
    "cara": ((0.30, 2.30, 2.25), (0.0, 2.15, 0.10)),
    "frente": ((0.55, 1.95, 4.45), (0.0, 1.65, 0.0)),
    "tres_cuartos": ((1.65, 2.00, 4.10), (0.0, 1.65, 0.0)),
    "perfil": ((4.25, 2.05, 0.65), (0.0, 1.80, 0.0)),
}


def rojo_factor(estado, t):
    if estado != "despertar":
        return 0.0
    u = max(0.0, min(1.0, 1.0 - (t - 1.08) / 0.44))
    return u * u * (3.0 - 2.0 * u)


def render_pose(rec, actor, estado, t, cam, target, size, noche=True):
    cuerpo = [c for c in actor.caras(estado, t, (0, 0, 0), 0) if c["fd"]]
    pupilas = [] if estado == "apagado" else actor.caras(estado, t, (0, 0, 0), 0, solo=True)
    yaw, pitch = PS.mirar(cam, target)
    esc = PV.Escena(rec)
    esc.extra_caras = cuerpo
    if noche:
        esc.luz = {}
    fondo = (6, 7, 11) if noche else (46, 50, 58)
    img = esc.render(cam, yaw, pitch, size=size, luz=noche, ambiente=0.18 if noche else 0.0, fov=44, fondo=fondo)
    z_cuerpo = esc._ultimo_z.copy()
    if pupilas:
        pup = PV.Escena(rec)
        pup.extra_caras = pupilas
        im2 = pup.render(cam, yaw, pitch, size=size, luz=False, fov=44, fondo=(0, 0, 0))
        z2 = pup._ultimo_z
        m = z2 < z_cuerpo + 0.004
        a = np.asarray(img).copy()
        p_arr = np.asarray(im2).astype(np.float32)
        rf = rojo_factor(estado, t)
        if rf > 0:
            col = np.array([255.0, 12.75, 10.2], dtype=np.float32)
            p_arr = p_arr * (1.0 - rf) + col * rf
        a[m] = np.clip(p_arr[m], 0, 255).astype(np.uint8)
        img = Image.fromarray(a)
    return img


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--estado", required=True, help="Nombre del clip (ej. despertar, apagado, run, golpe)")
    ap.add_argument("--chars", default="freddy,bonnie,chica", help="Lista separada por comas")
    ap.add_argument("--modo", choices=("noche", "dia"), default="noche")
    ap.add_argument("--vista", choices=tuple(VIEWS), default="cara")
    ap.add_argument("--frames", type=int, default=6, help="Cuadros en la tira PNG")
    ap.add_argument("--gif", action="store_true", help="Generar también GIF animado")
    ap.add_argument("--salida", required=True, help="Directorio destino")
    args = ap.parse_args()

    out_dir = Path(args.salida)
    out_dir.mkdir(parents=True, exist_ok=True)
    chars = [c.strip() for c in args.chars.split(",") if c.strip()]
    cam, target = VIEWS[args.vista]
    noche = args.modo == "noche"

    rec = PV.Recursos(MOD)
    actores = {cid: PS.Actor(MOD, cid, rec) for cid in chars}

    # 1. Tira PNG cuadro a cuadro
    fw, fh = 240, 300
    n_cols = max(2, args.frames)
    sheet = Image.new("RGB", (fw * n_cols, fh * len(chars)), (10, 11, 16))
    draw = ImageDraw.Draw(sheet)
    for row, cid in enumerate(chars):
        a = actores[cid]
        L = a.largo(args.estado)
        for col in range(n_cols):
            t = L * (col / (n_cols - 1))
            im = render_pose(rec, a, args.estado, t, cam, target, (fw, fh), noche=noche)
            sheet.paste(im, (col * fw, row * fh))
            draw.rectangle((col * fw, row * fh, col * fw + fw, row * fh + 20), fill=(12, 12, 18))
            draw.text((col * fw + 6, row * fh + 4), f"{cid.upper()} {args.estado} t={t:.2f}s", fill=(232, 236, 240))
    strip_path = out_dir / f"strip_{args.estado}_{args.modo}.png"
    sheet.save(strip_path)
    print(f"Strip PNG: {strip_path}")

    # 2. GIF animado opcional (primer personaje o fila horizontal)
    if args.gif:
        gw, gh = 220, 270
        L = max(actores[c].largo(args.estado) for c in chars)
        gif_frames = []
        n_gif = min(28, max(12, int(round(L * 12))))
        for i in range(n_gif):
            t = L * (i / max(1, n_gif - 1))
            row_img = Image.new("RGB", (gw * len(chars), gh), (8, 9, 13))
            d = ImageDraw.Draw(row_img)
            for idx, cid in enumerate(chars):
                a = actores[cid]
                lt = min(t, a.largo(args.estado))
                im = render_pose(rec, a, args.estado, lt, cam, target, (gw, gh), noche=noche)
                row_img.paste(im, (idx * gw, 0))
            d.rectangle((0, 0, gw * len(chars), 20), fill=(10, 11, 16))
            d.text((6, 4), f"{args.estado.upper()} ({args.modo})  t={t:.2f}s/{L:.2f}s", fill=(230, 235, 240))
            gif_frames.append(row_img.quantize(colors=128, method=Image.Quantize.MEDIANCUT))
        gif_path = out_dir / f"anim_{args.estado}_{args.modo}.gif"
        dur_ms = max(60, int(round((L / max(1, n_gif - 1)) * 1000)))
        gif_frames[0].save(gif_path, save_all=True, append_images=gif_frames[1:], duration=dur_ms, loop=0, optimize=True)
        print(f"GIF: {gif_path} ({n_gif} frames)")


if __name__ == "__main__":
    main()
