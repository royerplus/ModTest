"""Empaqueta los mismos bloques que usa el visor como funciones de Bedrock."""

import json
import subprocess
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parent.parent
VERSION = [1, 0, 0]
MANIFEST = {
    "format_version": 2,
    "header": {
        "name": "Granjas Bedrock Archive",
        "description": "Construye el huerto de trigo, la granja de caña, la de cactus o la granja automática de hierro.",
        "uuid": "477a5ab8-8426-44db-b8ea-a400d65c0f0e",
        "version": VERSION,
        "min_engine_version": [1, 21, 0],
    },
    "modules": [
        {
            "type": "data",
            "uuid": "39cd140d-fbd1-47d2-a77f-baf9422d4783",
            "version": VERSION,
        }
    ],
}


def function_content(farm, materials):
    commands = [f"# {farm['name']}"]
    for step in farm["steps"]:
        commands.append(f"# {step['title']}")
        for block in step["blocks"]:
            x = block["x"] + 2
            y = block["y"] + farm["groundOffset"]
            z = block["z"] + 2
            name = materials[block["material"]]["block"]
            if block["material"] == "bed":
                commands.append(f'setblock ~{x} ~{y} ~{z} minecraft:bed ["direction"=1,"head_piece_bit"=true]')
                commands.append(f'setblock ~{x + 1} ~{y} ~{z} minecraft:bed ["direction"=1,"head_piece_bit"=false]')
                continue
            states = block.get("states", {})
            state_args = ""
            if states:
                assignments = [f"{json.dumps(key)}={json.dumps(value)}" for key, value in states.items()]
                state_args = " [" + ",".join(assignments) + "]"
            commands.append(f"setblock ~{x} ~{y} ~{z} minecraft:{name}{state_args}")
    return "\n".join(commands) + "\n"


def main():
    data = subprocess.check_output(
        ["node", "-p", "JSON.stringify(require('./js/granjas/farm-plans.js'))"],
        cwd=ROOT,
        encoding="utf-8",
    )
    plans = json.loads(data)
    output = ROOT / plans["packFile"]
    output.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(output, mode="w", compression=ZIP_DEFLATED) as pack:
        pack.writestr("manifest.json", json.dumps(MANIFEST, indent=2, ensure_ascii=False) + "\n")
        for farm in plans["farms"]:
            pack.writestr(
                f"functions/bedrock_archive/{farm['id']}.mcfunction",
                function_content(farm, plans["materials"]),
            )
    print(output)


if __name__ == "__main__":
    main()
