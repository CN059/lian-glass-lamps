#!/usr/bin/env python3
"""Generate the Fabric 1.21.11 resources from the 1.12.2 sources.

The 1.12.2 port expresses color with item damage values and two block IDs.
Since 1.13 item stacks carry no damage value, the Fabric port gets one block
per color; the lit/unlit pair stays a block state. Textures and models are
carried over unchanged (only the texture folder was renamed).
"""
from __future__ import annotations

import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LEGACY = ROOT / "src" / "main" / "resources" / "assets" / "lianglasslamps"
OUT = ROOT / "fabric-1.21.11" / "src" / "main" / "resources"
NS = "lianglasslamps"

# 1.12.2 dye order and the vanilla stained glass that maps to each color.
COLORS = [
    "white", "orange", "magenta", "light_blue", "yellow", "lime", "pink", "gray",
    "light_gray", "cyan", "purple", "blue", "brown", "green", "red", "black",
]


def write_json(path: Path, payload) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def copy_tree(src: Path, dst: Path, rewrite=None) -> None:
    for item in src.rglob("*"):
        if not item.is_file():
            continue
        target = dst / item.relative_to(src)
        target.parent.mkdir(parents=True, exist_ok=True)
        if rewrite is None or item.suffix != ".json":
            shutil.copy2(item, target)
        else:
            target.write_text(rewrite(item.read_text(encoding="utf-8")), encoding="utf-8")


def models() -> None:
    def fix(text: str) -> str:
        # texture folder was renamed in 1.13 (blocks -> block)
        return text.replace(f"{NS}:blocks/", f"{NS}:block/")

    copy_tree(LEGACY / "models" / "block", OUT / "assets" / NS / "models" / "block", fix)
    for color in COLORS:
        write_json(OUT / "assets" / NS / "models" / "item" / f"{color}_glass_lamp.json",
                   {"parent": f"{NS}:block/{color}_glass_lamp_off"})


def blockstates() -> None:
    for color in COLORS:
        write_json(
            OUT / "assets" / NS / "blockstates" / f"{color}_glass_lamp.json",
            {
                "variants": {
                    "lit=false": {"model": f"{NS}:block/{color}_glass_lamp_off"},
                    "lit=true": {"model": f"{NS}:block/{color}_glass_lamp_on"},
                }
            },
        )


def textures() -> None:
    src = LEGACY / "textures" / "blocks"
    dst = OUT / "assets" / NS / "textures" / "block"
    dst.mkdir(parents=True, exist_ok=True)
    for png in src.glob("*.png"):
        shutil.copy2(png, dst / png.name)


def languages() -> None:
    names = {
        "en_us": {
            "block": {
                "white": "White Glass Lamp", "orange": "Orange Glass Lamp",
                "magenta": "Magenta Glass Lamp", "light_blue": "Light Blue Glass Lamp",
                "yellow": "Yellow Glass Lamp", "lime": "Lime Glass Lamp",
                "pink": "Pink Glass Lamp", "gray": "Gray Glass Lamp",
                "light_gray": "Light Gray Glass Lamp", "cyan": "Cyan Glass Lamp",
                "purple": "Purple Glass Lamp", "blue": "Blue Glass Lamp",
                "brown": "Brown Glass Lamp", "green": "Green Glass Lamp",
                "red": "Red Glass Lamp", "black": "Black Glass Lamp",
            },
            "group": "Glass Lamps",
        },
        "zh_cn": {
            "block": {
                "white": "白色琉璃红石灯", "orange": "橙色琉璃红石灯",
                "magenta": "品红色琉璃红石灯", "light_blue": "淡蓝色琉璃红石灯",
                "yellow": "黄色琉璃红石灯", "lime": "黄绿色琉璃红石灯",
                "pink": "粉红色琉璃红石灯", "gray": "灰色琉璃红石灯",
                "light_gray": "淡灰色琉璃红石灯", "cyan": "青色琉璃红石灯",
                "purple": "紫色琉璃红石灯", "blue": "蓝色琉璃红石灯",
                "brown": "棕色琉璃红石灯", "green": "绿色琉璃红石灯",
                "red": "红色琉璃红石灯", "black": "黑色琉璃红石灯",
            },
            "group": "琉璃红石灯",
        },
    }
    for locale, data in names.items():
        payload = {}
        for color in COLORS:
            payload[f"block.{NS}.{color}_glass_lamp"] = data["block"][color]
        payload[f"itemGroup.{NS}"] = data["group"]
        write_json(OUT / "assets" / NS / "lang" / f"{locale}.json", payload)


def recipes() -> None:
    for color in COLORS:
        write_json(
            OUT / "data" / NS / "recipe" / f"{color}_glass_lamp.json",
            {
                "type": "minecraft:crafting_shaped",
                "group": NS,
                "pattern": [" G ", "GLG", " G "],
                "key": {
                    "G": f"minecraft:{color}_stained_glass",
                    "L": "minecraft:redstone_lamp",
                },
                "result": {"id": f"{NS}:{color}_glass_lamp", "count": 4},
            },
        )


def loot_tables() -> None:
    for color in COLORS:
        write_json(
            OUT / "data" / NS / "loot_table" / "blocks" / f"{color}_glass_lamp.json",
            {
                "type": "minecraft:block",
                "random_sequence": f"{NS}:blocks/{color}_glass_lamp",
                "pools": [{
                    "rolls": 1,
                    "bonus_rolls": 0,
                    "conditions": [{"condition": "minecraft:survives_explosion"}],
                    "entries": [{"type": "minecraft:item", "name": f"{NS}:{color}_glass_lamp"}],
                }],
            },
        )


def main() -> None:
    if not LEGACY.is_dir():
        raise SystemExit(f"missing legacy resources: {LEGACY}")
    models()
    blockstates()
    textures()
    languages()
    recipes()
    loot_tables()
    print(f"generated resources into {OUT}")


if __name__ == "__main__":
    main()
