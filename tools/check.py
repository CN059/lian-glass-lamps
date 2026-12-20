#!/usr/bin/env python3
"""Offline checks; intentionally NOT a substitute for a Forge build or game test."""
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import tempfile
import zlib

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "src/main/resources/assets/lianglasslamps"
JAVA = ROOT / "src/main/java/dev/sakurine/glasslamps"


def run(*args):
    subprocess.run([str(arg) for arg in args], check=True)


def resources():
    spec = importlib.util.spec_from_file_location("assets", ROOT / "tools/generate_assets.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    colors = module.COLORS
    java_colors = re.findall(r'\b[A-Z_]+\("([a-z_]+)", 0x([0-9A-F]+)\)', (JAVA / "LampColor.java").read_text())
    assert [(name, int(rgb, 16)) for name, rgb in java_colors] == [(name, rgb) for name, _, rgb in colors]
    assert {path.stem for path in (RES / "blockstates").glob("*.json")} == {"glass_lamp", "lit_glass_lamp"}
    assert len(list((RES / "textures/blocks").glob("*.png"))) == 32
    for path in (ROOT / "src/main/resources").rglob("*.json"):
        json.loads(path.read_text(encoding="utf-8"))
    json.loads((ROOT / "src/main/resources/mcmod.info").read_text(encoding="utf-8"))
    json.loads((ROOT / "src/main/resources/pack.mcmeta").read_text(encoding="utf-8"))
    build_version = re.search(r"^version\s*=\s*'([^']+)'", (ROOT / "build.gradle").read_text(), re.MULTILINE)
    mod_version = re.search(r'@Mod\s*\([\s\S]*?\bversion\s*=\s*"([^"]+)"', (JAVA / "GlassLamps.java").read_text())
    assert build_version and mod_version and build_version.group(1) == mod_version.group(1), "Build and mod versions differ"
    for meta, (name, _, _) in enumerate(colors):
        block = name + "_glass_lamp"
        for lit in (False, True):
            model_path = RES / "models/block" / (block + ("_on" if lit else "_off") + ".json")
            model = json.loads(model_path.read_text())
            texture_name = model["textures"]["all"].split(":")[1]
            png = (RES / "textures" / (texture_name + ".png")).read_bytes()
            assert png[:8] == b"\x89PNG\r\n\x1a\n"
            assert struct.unpack(">IIBBBBB", png[16:29]) == (16, 16, 8, 6, 0, 0, 0)
            offset, compressed = 8, b""
            while offset < len(png):
                size = struct.unpack(">I", png[offset:offset + 4])[0]
                kind = png[offset + 4:offset + 8]
                data = png[offset + 8:offset + 8 + size]
                crc = struct.unpack(">I", png[offset + 8 + size:offset + 12 + size])[0]
                assert zlib.crc32(kind + data) == crc
                if kind == b"IDAT":
                    compressed += data
                offset += size + 12
            pixels = zlib.decompress(compressed)
            assert len(pixels) == 16 * (1 + 16 * 4)
            for y in range(16):
                for x in range(16):
                    alpha = pixels[y * 65 + 1 + x * 4 + 3]
                    if lit:
                        assert alpha == 255
            if lit:
                assert model["ambientocclusion"] is False
                assert all(element["shade"] is False for element in model["elements"])
                assert len(model["elements"]) == 2
                core, shell = model["elements"]
                assert core["from"] == [3, 3, 3] and core["to"] == [13, 13, 13]
                assert shell["from"] == [0, 0, 0] and shell["to"] == [16, 16, 16]
                assert set(core["faces"]) == set(shell["faces"]) == {"up", "down", "north", "south", "east", "west"}
                assert all("cullface" not in face and face["texture"] == "#all" for face in core["faces"].values())
                assert all(face["texture"] == "#glass" for face in shell["faces"].values())
                assert model["textures"]["glass"] == "lianglasslamps:blocks/" + block + "_off"
                center_rgb = pixels[8 * 65 + 1 + 8 * 4:8 * 65 + 1 + 8 * 4 + 3]
                if name == "black":
                    assert len(set(center_rgb)) == 1 and max(center_rgb) == 116
                else:
                    assert max(center_rgb) >= 230
                    # Core colors must stay saturated, rather than whitening dyes.
                    original = next(rgb for color, _, rgb in colors if color == name)
                    original_channels = [(original >> shift) & 255 for shift in (16, 8, 0)]
                    old_saturation = 1 - min(original_channels) / max(original_channels)
                    new_saturation = 1 - min(center_rgb) / max(center_rgb)
                    assert abs(new_saturation - old_saturation) < 0.01
            else:
                assert 0 < pixels[8 * 65 + 1 + 8 * 4 + 3] < 90
        recipe = json.loads((RES / "recipes" / (block + ".json")).read_text())
        assert recipe["key"]["G"]["data"] == meta
        assert recipe["result"] == {"item": "lianglasslamps:glass_lamp", "data": meta, "count": 4}
        item = json.loads((RES / "models/item" / (block + ".json")).read_text())
        assert (RES / "models" / (item["parent"].split(":")[1] + ".json")).is_file()
    for locale in ("en_us", "zh_cn"):
        pairs = [line.split("=", 1) for line in (RES / "lang" / (locale + ".lang")).read_text(encoding="utf-8").splitlines()]
        assert len(dict(pairs)) == len(pairs) == 38
        required = {"tile.lianglasslamps.glass_lamp.name", "tile.lianglasslamps.lit_glass_lamp.name",
                    "tooltip.lianglasslamps.block_id", "config.lianglasslamps.client",
                    "gui.lianglasslamps.config.title"}
        required.update("message.lianglasslamps.mode." + mode for mode in
                        ("colored", "shader_fallback", "probe_fallback", "config_off", "gpu_fallback"))
        assert required <= dict(pairs).keys()
        for name, _, _ in colors:
            assert "tile.lianglasslamps." + name + "_glass_lamp.name" in dict(pairs)
        for name in ("coloredLighting", "lightBrightness", "colorStrength", "lightRadius", "maxLights", "colorDistance"):
            assert "config.lianglasslamps." + name in dict(pairs)
            assert "config.lianglasslamps." + name + ".tooltip" in dict(pairs)
    for lit in (False, True):
        block = "lit_glass_lamp" if lit else "glass_lamp"
        variants = json.loads((RES / "blockstates" / (block + ".json")).read_text())["variants"]
        assert set(variants) == {"color=" + str(meta) for meta in range(16)}
        for meta, (name, _, _) in enumerate(colors):
            assert variants["color=" + str(meta)]["model"] == "lianglasslamps:" + name + "_glass_lamp" + ("_on" if lit else "_off")
    print("PASS: 16 inset solid cores inside separate glass shells, transparent OFF states, models, recipes and GUI translations", flush=True)


def find_compiler():
    executable = "javac.exe" if os.name == "nt" else "javac"
    candidates = []
    if os.environ.get("JAVA_HOME"):
        candidates.append(str(Path(os.environ["JAVA_HOME"]) / "bin" / executable))
    candidates += [str(path) for path in (ROOT / ".tools/jdk8").glob("*/bin/" + executable)]
    candidates += [str(path) for path in (ROOT / ".tools/jdk8").glob("*/Contents/Home/bin/" + executable)]
    candidates.append(shutil.which(executable))
    candidates += [str(path) for path in Path("/usr/lib/jvm").glob("*/bin/" + executable)]
    for path in candidates:
        if path and Path(path).is_file():
            return Path(path).resolve()
    raise RuntimeError("A JDK compiler is needed for offline Java checks")


def java_runtime(compiler):
    runtime = compiler.parent / ("java.exe" if os.name == "nt" else "java")
    if not runtime.is_file():
        raise RuntimeError("The Java runtime matching the selected compiler is missing")
    return runtime


def java_behavior():
    compiler = find_compiler()
    runtime = java_runtime(compiler)
    version = subprocess.run([str(compiler), "-version"], capture_output=True, text=True)
    flags = ["-source", "8", "-target", "8"] if "1.8." in version.stdout + version.stderr else ["--release", "8"]
    fixtures = {
        "absent": (None, "", "OFF"),
        "config_on": ("Config.java", 'public class Config { public static boolean active=true; public static boolean isShaders(){return active;} }', "ON"),
        "config_off": ("Config.java", 'public class Config { public static boolean active=false; public static boolean isShaders(){return active;} }', "OFF"),
        "config_exception": ("Config.java", 'public class Config { public static boolean isShaders(){throw new IllegalStateException("test");} }', "UNKNOWN"),
        "config_incompatible": ("Config.java", 'public class Config { public static String isShaders(){return "off";} }', "UNKNOWN"),
        "field_on": ("net/optifine/shaders/Shaders.java", 'package net.optifine.shaders; public class Shaders { private static boolean shaderPackLoaded=true; }', "ON"),
        "field_off": ("net/optifine/shaders/Shaders.java", 'package net.optifine.shaders; public class Shaders { private static boolean shaderPackLoaded=false; }', "OFF"),
        "unrecognized_api": ("optifine/OptiFineClassTransformer.java", 'package optifine; public class OptiFineClassTransformer {}', "UNKNOWN"),
        "init_failure": ("Config.java", 'public class Config { static { if (System.nanoTime()!=0) throw new IllegalStateException("test"); } public static boolean isShaders(){return false;} }', "UNKNOWN"),
    }
    test_source = '''
import dev.sakurine.glasslamps.client.*;
public class Check {
  public static void main(String[] args) throws Exception {
    ShaderProbe probe = new ShaderProbe(Check.class.getClassLoader());
    ShaderProbe.State expected = ShaderProbe.State.valueOf(args[0]);
    if (probe.state() != expected) throw new AssertionError("probe: " + probe.state());
    for (ShaderProbe.State state : ShaderProbe.State.values()) {
      for (boolean gpu : new boolean[] {false,true}) {
        if (LightingMode.choose(false,state,gpu)!=LightingMode.CONFIG_OFF) throw new AssertionError("config");
        LightingMode correct = state==ShaderProbe.State.ON ? LightingMode.SHADER_FALLBACK
            : state==ShaderProbe.State.UNKNOWN ? LightingMode.PROBE_FALLBACK
            : gpu ? LightingMode.COLORED : LightingMode.GPU_FALLBACK;
        if (LightingMode.choose(true,state,gpu)!=correct) throw new AssertionError("policy");
      }
    }
    if (args[1].startsWith("config_") && !args[0].equals("UNKNOWN")) {
      java.lang.reflect.Field active = Class.forName("Config").getField("active");
      active.setBoolean(null, !active.getBoolean(null));
      if (probe.state() == expected) throw new AssertionError("live shader toggle");
      active.setBoolean(null, !active.getBoolean(null));
      if (probe.state() != expected) throw new AssertionError("shader toggle restore");
    }
    if (args[1].startsWith("field_")) {
      java.lang.reflect.Field field = Class.forName("net.optifine.shaders.Shaders").getDeclaredField("shaderPackLoaded");
      field.setAccessible(true); field.setBoolean(null,!field.getBoolean(null));
      if (probe.state() == expected) throw new AssertionError("live field toggle");
    }
    System.out.println("PASS: " + args[1]);
  }
}
'''
    with tempfile.TemporaryDirectory(prefix="lmcmod-check-") as temporary:
        base = Path(temporary)
        test = base / "Check.java"
        test.write_text(test_source)
        for name, (filename, source, expected) in fixtures.items():
            directory = base / name
            directory.mkdir()
            files = [test, JAVA / "client/ShaderProbe.java", JAVA / "client/LightingMode.java", JAVA / "LampColor.java"]
            if filename:
                fixture = directory / filename
                fixture.parent.mkdir(parents=True, exist_ok=True)
                fixture.write_text(source)
                files.append(fixture)
            run(compiler, *flags, "-encoding", "UTF-8", "-d", directory, *files)
            run(runtime, "-cp", directory, "Check", expected, name)


if __name__ == "__main__":
    resources()
    java_behavior()
    validator = shutil.which("glslangValidator")
    if validator:
        run(validator, "-l", RES / "shaders/light.vert", RES / "shaders/light.frag")
        print("PASS: GLSL 1.20 compilation and link validation")
    else:
        print("SKIP: GLSL check (glslangValidator is not installed)")
    print("Offline checks passed. Forge compilation and Minecraft rendering are NOT covered.")
