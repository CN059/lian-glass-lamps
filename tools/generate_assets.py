#!/usr/bin/env python3
"""Generate original pixel textures and the 1.12.2 model/recipe resources. No dependencies."""
import json
from pathlib import Path
import struct
import zlib

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "src/main/resources"
ASSETS = RES / "assets/lianglasslamps"
COLORS = [
    ("white", "白色", 0xF0F0F0), ("orange", "橙色", 0xF9801D),
    ("magenta", "品红色", 0xC74EBD), ("light_blue", "淡蓝色", 0x3AB3DA),
    ("yellow", "黄色", 0xFED83D), ("lime", "黄绿色", 0x80C71F),
    ("pink", "粉红色", 0xF38BAA), ("gray", "灰色", 0x474F52),
    ("light_gray", "淡灰色", 0x9D9D97), ("cyan", "青色", 0x169C9C),
    ("purple", "紫色", 0x8932B8), ("blue", "蓝色", 0x3C44AA),
    ("brown", "棕色", 0x835432), ("green", "绿色", 0x5E7C16),
    ("red", "红色", 0xB02E26), ("black", "黑色", 0x1D1D21),
]


def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def chunk(kind, data):
    return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))


def texture(path, rgb, lit):
    base = ((rgb >> 16) & 255, (rgb >> 8) & 255, rgb & 255)
    # Raise value while preserving RGB ratios (and therefore hue/saturation).
    gain = max(1.0, 230.0 / max(base))
    core_color = (116, 116, 116) if rgb == 0x1D1D21 else tuple(round(c * gain) for c in base)
    scanlines = bytearray()
    for y in range(16):
        scanlines.append(0)
        for x in range(16):
            frame = x in (0, 15) or y in (0, 15)
            inset = (x in (2, 13) and 2 <= y <= 13) or (y in (2, 13) and 2 <= x <= 13)
            corner = x in (1, 14) and y in (1, 14)
            glint = (x - y in (4, 5)) and 5 <= x <= 10 and 4 <= y <= 10
            if lit:
                # This texture covers the entire inset 3D core, not the outer shell.
                alpha = 255
                factor = 0.88 if frame or inset else 1.06 if glint else 1.0
                pixel = tuple(min(255, round(c * factor)) for c in core_color)
            else:
                alpha = 205 if frame else 115 if inset else 75 if glint else 30
                brighten = 0.16 if glint else 0.0
                pixel = tuple(round(c + (255 - c) * brighten) for c in base)
            scanlines.extend((*pixel, 255 if corner and not lit else alpha))
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", 16, 16, 8, 6, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(scanlines), 9))
    png += chunk(b"IEND", b"")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(png)


def main():
    zh, en = [], []
    for meta, (name, chinese, rgb) in enumerate(COLORS):
        block = name + "_glass_lamp"
        for lit in (False, True):
            model = block + ("_on" if lit else "_off")
            texture(ASSETS / "textures/blocks" / (model + ".png"), rgb, lit)
            definition = {
                "parent": "block/cube_all", "ambientocclusion": not lit,
                "textures": {"all": "lianglasslamps:blocks/" + model},
            }
            if lit:
                # Beacon-like geometry: full-size glass outside, separate solid cube
                # inset three pixels on every side. Inner faces must never be culled
                # by neighboring blocks, since they can be seen through the shell.
                faces = ("down", "up", "north", "south", "west", "east")
                definition["textures"]["glass"] = "lianglasslamps:blocks/" + block + "_off"
                definition["elements"] = [
                    {"from": [3, 3, 3], "to": [13, 13, 13], "shade": False,
                     "faces": {face: {"texture": "#all", "uv": [0, 0, 16, 16]} for face in faces}},
                    {"from": [0, 0, 0], "to": [16, 16, 16], "shade": False,
                     "faces": {face: {"texture": "#glass", "cullface": face} for face in faces}},
                ]
            write_json(ASSETS / "models/block" / (model + ".json"), definition)
        write_json(ASSETS / "models/item" / (block + ".json"), {"parent": "lianglasslamps:block/" + block + "_off"})
        write_json(ASSETS / "recipes" / (block + ".json"), {
            "type": "minecraft:crafting_shaped", "group": "lianglasslamps",
            "pattern": [" G ", "GLG", " G "],
            "key": {"G": {"item": "minecraft:stained_glass", "data": meta},
                    "L": {"item": "minecraft:redstone_lamp"}},
            "result": {"item": "lianglasslamps:glass_lamp", "data": meta, "count": 4},
        })
        zh.append("tile.lianglasslamps." + block + ".name=" + chinese + "琉璃红石灯")
        en.append("tile.lianglasslamps." + block + ".name=" + name.replace("_", " ").title() + " Glass Lamp")
    for lit in (False, True):
        write_json(ASSETS / "blockstates" / (("lit_glass_lamp" if lit else "glass_lamp") + ".json"), {
            "variants": {"color=" + str(meta): {"model": "lianglasslamps:" + name + "_glass_lamp" + ("_on" if lit else "_off")}
                         for meta, (name, _, _) in enumerate(COLORS)},
        })
    zh.extend(["tile.lianglasslamps.glass_lamp.name=琉璃红石灯",
               "tile.lianglasslamps.lit_glass_lamp.name=琉璃红石灯",
               "tooltip.lianglasslamps.block_id=方块 ID：%s:%s"])
    en.extend(["tile.lianglasslamps.glass_lamp.name=Glass Lamp",
               "tile.lianglasslamps.lit_glass_lamp.name=Glass Lamp",
               "tooltip.lianglasslamps.block_id=Block ID: %s:%s"])
    modes = {
        "colored": ("彩色照明", "Colored lighting"),
        "shader_fallback": ("光影模式", "Shader mode"),
        "probe_fallback": ("彩色照明不可用", "Colored lighting unavailable"),
        "config_off": ("普通照明", "Standard lighting"),
        "gpu_fallback": ("彩色照明不可用", "Colored lighting unavailable"),
    }
    for mode, (chinese, english) in modes.items():
        zh.append("message.lianglasslamps.mode." + mode + "=" + chinese)
        en.append("message.lianglasslamps.mode." + mode + "=" + english)
    labels = {
        "client": ("画面", "Visuals"),
        "coloredLighting": ("启用彩色照明", "Enable colored lighting"),
        "lightBrightness": ("彩色照明亮度", "Colored light brightness"),
        "colorStrength": ("彩色效果强度", "Colored effect strength"),
        "lightRadius": ("彩色照明半径", "Colored light radius"),
        "maxLights": ("每批光源数", "Lights per batch"),
        "colorDistance": ("彩色照明视距", "Color visibility distance"),
    }
    tooltips = {
        "coloredLighting": ("显示周围彩色照明。开启光影时不可用。", "Colors nearby surfaces. Unavailable with shaders."),
        "lightBrightness": ("彩色照明的亮度。", "Brightness of colored lighting."),
        "colorStrength": ("彩色照明的颜色强度。", "Strength of the lighting color."),
        "lightRadius": ("单个光源的照明半径，单位：方块。", "Lighting radius per source, in blocks."),
        "maxLights": ("每次绘制处理的光源数量。", "Number of light sources per draw call."),
        "colorDistance": ("可见距离，单位：方块。0 表示使用游戏视距。", "Visibility distance in blocks. Zero uses the game render distance."),
    }
    for key, (chinese, english) in labels.items():
        zh.append("config.lianglasslamps." + key + "=" + chinese)
        en.append("config.lianglasslamps." + key + "=" + english)
    for key, (chinese, english) in tooltips.items():
        zh.append("config.lianglasslamps." + key + ".tooltip=" + chinese)
        en.append("config.lianglasslamps." + key + ".tooltip=" + english)
    zh.append("gui.lianglasslamps.config.title=琉璃红石灯 · 设置")
    en.append("gui.lianglasslamps.config.title=Lian Glass Lamps Settings")
    (ASSETS / "lang").mkdir(parents=True, exist_ok=True)
    (ASSETS / "lang/zh_cn.lang").write_text("\n".join(zh) + "\n", encoding="utf-8")
    (ASSETS / "lang/en_us.lang").write_text("\n".join(en) + "\n", encoding="utf-8")
    print("Generated 16 lamps, 32 textures, models, recipes and two languages.")


if __name__ == "__main__":
    main()
