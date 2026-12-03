/**
 * Instalador y empaquetador del mod 'Cofre Ruleta' para Minecraft Bedrock 1.26+.
 *
 * Uso:
 *   node tools/instalar_y_empaquetar.mjs                -> genera CofreRuleta.mcaddon e instala en development_*_packs
 *   node tools/instalar_y_empaquetar.mjs --mundo="unu"  -> además activa los packs dentro del mundo indicado
 *   node tools/instalar_y_empaquetar.mjs --solo-mcaddon -> solo genera el archivo CofreRuleta.mcaddon
 */

import {
  cpSync, rmSync, existsSync, mkdirSync, readFileSync,
  writeFileSync, readdirSync, statSync
} from "node:fs";
import { join, dirname } from "node:path";
import { fileURLToPath } from "node:url";
import { execFileSync } from "node:child_process";

const __dirname = dirname(fileURLToPath(import.meta.url));
const ROOT = join(__dirname, "..");
const MOD_ROOT = join(ROOT, "mod-cofre-ruleta");
const BP_SRC = join(MOD_ROOT, "BP");
const RP_SRC = join(MOD_ROOT, "RP");
const MCADDON_OUT = join(MOD_ROOT, "CofreRuleta.mcaddon");

const args = process.argv.slice(2);
const soloMcaddon = args.includes("--solo-mcaddon");
const mundoArg = args.find((a) => a.startsWith("--mundo="))?.slice("--mundo=".length);

// 1. Generar CofreRuleta.mcaddon (zip con BP/ y RP/ listos para doble clic en Minecraft)
function empaquetarMcaddon() {
  if (existsSync(MCADDON_OUT)) rmSync(MCADDON_OUT, { force: true });
  const pyCode = `
import os, zipfile
bp = r"${BP_SRC}"
rp = r"${RP_SRC}"
out = r"${MCADDON_OUT}"
with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zf:
    for prefix, folder in [("CofreRuleta_BP", bp), ("CofreRuleta_RP", rp)]:
        for root, _, files in os.walk(folder):
            for fn in files:
                full = os.path.join(root, fn)
                rel = os.path.relpath(full, folder)
                zf.write(full, os.path.join(prefix, rel))
print("OK:", out, os.path.getsize(out), "bytes")
`;
  execFileSync("python", ["-c", pyCode], { stdio: "inherit" });
}

// 2. Encontrar cuenta activa de Minecraft Bedrock 1.26+
function buscarCuentaYMundo(nombreMundo) {
  const perfiles = join(process.env.APPDATA, "Minecraft Bedrock", "Users");
  if (!existsSync(perfiles)) {
    throw new Error(`No existe ${perfiles}`);
  }
  let mejor = null;
  for (const id of readdirSync(perfiles)) {
    const comMojang = join(perfiles, id, "games", "com.mojang");
    const mundosDir = join(comMojang, "minecraftWorlds");
    if (!existsSync(mundosDir)) continue;
    for (const m of readdirSync(mundosDir)) {
      const dir = join(mundosDir, m);
      const dat = join(dir, "level.dat");
      if (!existsSync(dat)) continue;
      const lvlTxt = join(dir, "levelname.txt");
      const label = existsSync(lvlTxt) ? readFileSync(lvlTxt, "utf8").trim() : m;
      if (nombreMundo && label === nombreMundo) {
        return { cuenta: id, comMojang, mundoDir: dir, mundoNombre: label };
      }
      const t = statSync(dat).mtimeMs;
      if (!mejor || t > mejor.t) {
        mejor = { t, cuenta: id, comMojang, mundoDir: dir, mundoNombre: label };
      }
    }
  }
  if (nombreMundo) {
    throw new Error(`No se encontró ningún mundo llamado "${nombreMundo}".`);
  }
  return mejor;
}

function activarEnLista(rutaJson, uuid, version) {
  let lista = [];
  if (existsSync(rutaJson)) {
    try {
      lista = JSON.parse(readFileSync(rutaJson, "utf8"));
      if (!Array.isArray(lista)) lista = [];
    } catch {
      lista = [];
    }
  }
  lista = lista.filter((e) => e?.pack_id !== uuid);
  lista.unshift({ pack_id: uuid, version });
  writeFileSync(rutaJson, JSON.stringify(lista, null, 2) + "\n", "utf8");
}

function instalarEnBedrock() {
  const info = buscarCuentaYMundo(mundoArg);
  if (!info) {
    console.log("No se encontró perfil activo de Minecraft Bedrock.");
    return;
  }

  const bpManifest = JSON.parse(readFileSync(join(BP_SRC, "manifest.json"), "utf8"));
  const rpManifest = JSON.parse(readFileSync(join(RP_SRC, "manifest.json"), "utf8"));

  const devBP = join(info.comMojang, "development_behavior_packs", "cofre-ruleta-bp");
  const devRP = join(info.comMojang, "development_resource_packs", "cofre-ruleta-rp");

  mkdirSync(dirname(devBP), { recursive: true });
  mkdirSync(dirname(devRP), { recursive: true });

  rmSync(devBP, { recursive: true, force: true });
  rmSync(devRP, { recursive: true, force: true });
  cpSync(BP_SRC, devBP, { recursive: true });
  cpSync(RP_SRC, devRP, { recursive: true });

  console.log(`Instalado en perfil ${info.cuenta}:`);
  console.log(`  BP -> ${devBP}`);
  console.log(`  RP -> ${devRP}`);

  if (mundoArg) {
    const wBP = join(info.mundoDir, "behavior_packs", "cofre-ruleta-bp");
    const wRP = join(info.mundoDir, "resource_packs", "cofre-ruleta-rp");
    mkdirSync(dirname(wBP), { recursive: true });
    mkdirSync(dirname(wRP), { recursive: true });
    rmSync(wBP, { recursive: true, force: true });
    rmSync(wRP, { recursive: true, force: true });
    cpSync(BP_SRC, wBP, { recursive: true });
    cpSync(RP_SRC, wRP, { recursive: true });

    activarEnLista(
      join(info.mundoDir, "world_behavior_packs.json"),
      bpManifest.header.uuid,
      bpManifest.header.version
    );
    activarEnLista(
      join(info.mundoDir, "world_resource_packs.json"),
      rpManifest.header.uuid,
      rpManifest.header.version
    );
    console.log(`Activado también en el mundo "${info.mundoNombre}" (${info.mundoDir})`);
  } else {
    console.log(
      `Nota: Quedó disponible en Mis Packs de desarrollo. Si quieres activarlo automáticamente en un mundo concreto, corre:\n` +
      `  node tools/instalar_y_empaquetar.mjs --mundo="${info.mundoNombre}"`
    );
  }
}

empaquetarMcaddon();
if (!soloMcaddon) {
  instalarEnBedrock();
}
