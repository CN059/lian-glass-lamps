#!/usr/bin/env python3
"""Static checks for the generated Fabric resources.

Catches the failure modes that only show up at runtime otherwise: blockstate
models that point at a non-existent file (1.13+ model ids are full paths), a
model referencing a missing texture, recipes/loot tables that name an item the
mod does not register, and language files that miss a color.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "src" / "main" / "resources"
ASSETS = RES / "assets" / "lianglasslamps"
DATA = RES / "data" / "lianglasslamps"
NS = "lianglasslamps"
COLORS = [
    "white", "orange", "magenta", "light_blue", "yellow", "lime", "pink", "gray",
    "light_gray", "cyan", "purple", "blue", "brown", "green", "red", "black",
]

errors: list[str] = []


def fail(message: str) -> None:
    errors.append(message)


def load(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        fail(f"missing file: {path.relative_to(ROOT)}")
    except json.JSONDecodeError as exc:
        fail(f"invalid json: {path.relative_to(ROOT)}: {exc}")
    return None


def model_path(model_id: str) -> Path:
    namespace, _, name = model_id.partition(":")
    if namespace != NS:
        raise KeyError(model_id)
    return ASSETS / "models" / f"{name}.json"


def check_blockstate(color: str) -> None:
    name = f"{color}_glass_lamp"
    state = load(ASSETS / "blockstates" / f"{name}.json")
    if state is None:
        return
    variants = state.get("variants", {})
    for expected, suffix in (("lit=false", "_off"), ("lit=true", "_on")):
        entry = variants.get(expected)
        if entry is None:
            fail(f"{name}: missing variant {expected}")
            continue
        model_id = entry.get("model", "")
        want = f"{NS}:block/{name}{suffix}"
        if model_id != want:
            fail(f"{name}: variant {expected} points at {model_id}, expected {want}")
            continue
        model = load(model_path(model_id))
        if model is None:
            continue
        for key, texture in (model.get("textures") or {}).items():
            if not texture.startswith(f"{NS}:"):
                continue
            rel = texture.split(":", 1)[1]
            if not (ASSETS / "textures" / f"{rel}.png").is_file():
                fail(f"{name}: model texture {key} -> {texture} has no png")

    item_model = load(ASSETS / "models" / "item" / f"{name}.json")
    if item_model and not model_path(item_model.get("parent", "")).is_file():
        fail(f"{name}: item model parent {item_model.get('parent')} missing")


def check_recipe(color: str) -> None:
    name = f"{color}_glass_lamp"
    recipe = load(DATA / "recipe" / f"{name}.json")
    if recipe is None:
        return
    keys = recipe.get("key", {})
    if keys.get("G") != f"minecraft:{color}_stained_glass":
        fail(f"{name}: recipe glass should be minecraft:{color}_stained_glass")
    if keys.get("L") != "minecraft:redstone_lamp":
        fail(f"{name}: recipe lamp should be minecraft:redstone_lamp")
    result = recipe.get("result", {})
    if result.get("id") != f"{NS}:{name}" or result.get("count") != 4:
        fail(f"{name}: recipe result should be 4x {NS}:{name}")


def check_loot(color: str) -> None:
    name = f"{color}_glass_lamp"
    table = load(DATA / "loot_table" / "blocks" / f"{name}.json")
    if table is None:
        return
    pool = (table.get("pools") or [{}])[0]
    entry = (pool.get("entries") or [{}])[0]
    if entry.get("name") != f"{NS}:{name}":
        fail(f"{name}: loot entry should drop {NS}:{name}")


def check_lang() -> None:
    for locale in ("en_us", "zh_cn"):
        lang = load(ASSETS / "lang" / f"{locale}.json")
        if lang is None:
            continue
        for color in COLORS:
            key = f"block.{NS}.{color}_glass_lamp"
            if not lang.get(key):
                fail(f"{locale}: missing translation for {key}")
        if not lang.get(f"itemGroup.{NS}"):
            fail(f"{locale}: missing itemGroup.{NS}")


def check_metadata() -> None:
    meta = load(RES / "fabric.mod.json")
    if meta is None:
        return
    if meta.get("id") != NS:
        fail("fabric.mod.json: id mismatch")
    if meta.get("entrypoints", {}).get("main") != ["dev.sakurine.glasslamps.GlassLamps"]:
        fail("fabric.mod.json: unexpected main entrypoint")
    if meta.get("entrypoints", {}).get("client") != ["dev.sakurine.glasslamps.GlassLampsClient"]:
        fail("fabric.mod.json: unexpected client entrypoint")


def main() -> int:
    for color in COLORS:
        check_blockstate(color)
        check_recipe(color)
        check_loot(color)
    check_lang()
    check_metadata()
    if errors:
        for message in errors:
            print(f"FAIL {message}")
        print(f"{len(errors)} problem(s)")
        return 1
    print(f"ok: {len(COLORS)} colors, blockstates/models/textures/recipes/loot/lang consistent")
    return 0


if __name__ == "__main__":
    sys.exit(main())
