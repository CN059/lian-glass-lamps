#!/usr/bin/env python3
"""1.12.2 存档里的琉璃红石灯 -> 1.21 方块恢复命令生成器。

1.12.2 用数字方块 id 存世界，Mojang 的数据修复器只认注册名，
所以 lianglasslamps 的方块在世界升级时会被丢弃。这个脚本扫描升级前的
1.12.2 存档，按原始坐标/颜色/亮度状态生成 setblock 命令，在升级后的
世界里重放即可（服务端装本模组 + 控制台/RCON 执行）。

用法:
  python3 tools/restore_112_lamps.py <旧存档目录> [-o 输出目录]

输出（默认与旧存档同级）:
  lamps.csv         color,lit,x,y,z
  setblock.cmds     每行一条 setblock，可直接逐行投给 RCON
  verify.cmds       每行一条 execute if block，用于验收

注意: 1.12.2 的方块 id 分配由 Forge 在 level.dat 的
FML/Registries/minecraft:blocks/ids 里记录，脚本据此把 id 映射回颜色。
"""
import argparse
import collections
import gzip
import os
import struct
import sys
import zlib

COLORS = [
    "white", "orange", "magenta", "light_blue", "yellow", "lime", "pink", "gray",
    "light_gray", "cyan", "purple", "blue", "brown", "green", "red", "black",
]
MOD_ID = "lianglasslamps:"
SUFFIX = "_glass_lamp"


# --- 最小 NBT 读取（够读 level.dat / region 区块） -------------------------
def parse_nbt(data, i=0):
    def payload(tag, i):
        if tag == 1:
            return struct.unpack(">b", data[i:i + 1])[0], i + 1
        if tag == 2:
            return struct.unpack(">h", data[i:i + 2])[0], i + 2
        if tag == 3:
            return struct.unpack(">i", data[i:i + 4])[0], i + 4
        if tag == 4:
            return struct.unpack(">q", data[i:i + 8])[0], i + 8
        if tag == 5:
            return struct.unpack(">f", data[i:i + 4])[0], i + 4
        if tag == 6:
            return struct.unpack(">d", data[i:i + 8])[0], i + 8
        if tag == 7:
            n = struct.unpack(">i", data[i:i + 4])[0]
            return list(data[i + 4:i + 4 + n]), i + 4 + n
        if tag == 8:
            n = struct.unpack(">H", data[i:i + 2])[0]
            return data[i + 2:i + 2 + n].decode("utf8", "replace"), i + 2 + n
        if tag == 9:
            t = data[i]
            n = struct.unpack(">i", data[i + 1:i + 5])[0]
            i += 5
            out = []
            for _ in range(n):
                v, i = payload(t, i)
                out.append(v)
            return out, i
        if tag == 10:
            out = {}
            while True:
                t = data[i]
                i += 1
                if t == 0:
                    return out, i
                n = struct.unpack(">H", data[i:i + 2])[0]
                key = data[i + 2:i + 2 + n].decode("utf8", "replace")
                i += 2 + n
                v, i = payload(t, i)
                out[key] = v
        if tag == 11:
            n = struct.unpack(">i", data[i:i + 4])[0]
            return list(struct.unpack(">%di" % n, data[i + 4:i + 4 + 4 * n])), i + 4 + 4 * n
        if tag == 12:
            n = struct.unpack(">i", data[i:i + 4])[0]
            return list(struct.unpack(">%dq" % n, data[i + 4:i + 4 + 8 * n])), i + 4 + 8 * n
        raise ValueError("unsupported NBT tag %d" % tag)

    tag = data[i]
    i += 1
    n = struct.unpack(">H", data[i:i + 2])[0]
    name = data[i + 2:i + 2 + n].decode("utf8", "replace")
    i += 2 + n
    value, i = payload(tag, i)
    return (tag, name, value), i


def region_chunks(path):
    """产出 (chunkX, chunkZ, levelCompound)。"""
    data = open(path, "rb").read()
    loc = data[:4096]
    for idx in range(1024):
        off = struct.unpack(">I", b"\x00" + loc[idx * 4:idx * 4 + 3])[0]
        if not off:
            continue
        start = off * 4096
        length = struct.unpack(">I", data[start:start + 4])[0]
        comp = data[start + 4]
        blob = data[start + 5:start + 4 + length]
        raw = gzip.decompress(blob) if comp == 1 else zlib.decompress(blob)
        root = parse_nbt(raw)[0][2]
        level = root.get("Level") or {}
        yield level.get("xPos", 0), level.get("zPos", 0), level


def load_lamp_ids(world):
    with gzip.open(os.path.join(world, "level.dat"), "rb") as f:
        root = parse_nbt(f.read())[0][2]
    regs = root["FML"]["Registries"]["minecraft:blocks"]["ids"]
    return {e["V"]: e["K"] for e in regs if e["K"].startswith(MOD_ID)}


def classify(name, meta):
    base = name[len(MOD_ID):]
    if base in ("glass_lamp", "lit_glass_lamp"):
        return COLORS[meta], base == "lit_glass_lamp"
    return base[:-len(SUFFIX)], False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("world", help="1.12.2 存档目录（含 level.dat / region）")
    ap.add_argument("-o", "--out", default=None)
    args = ap.parse_args()

    world = args.world
    lamp_ids = load_lamp_ids(world)
    if not lamp_ids:
        sys.exit("no lianglasslamps ids in level.dat; wrong world or mod missing")

    out = args.out or world
    os.makedirs(out, exist_ok=True)

    rows = []
    for dim, sub in (("overworld", "region"), ("the_nether", "DIM-1/region"), ("the_end", "DIM1/region")):
        rdir = os.path.join(world, sub)
        if not os.path.isdir(rdir):
            continue
        for fn in sorted(os.listdir(rdir)):
            if not fn.endswith(".mca"):
                continue
            for cx, cz, level in region_chunks(os.path.join(rdir, fn)):
                for sec in level.get("Sections") or []:
                    blocks = sec.get("Blocks")
                    if not blocks:
                        continue
                    adds, dat, sy = sec.get("Add"), sec.get("Data"), sec.get("Y", 0)
                    for j in range(4096):
                        bid = (blocks[j] & 0xFF) | (((adds[j >> 1] >> (4 * (j & 1))) & 0xF) << 8 if adds else 0)
                        if bid not in lamp_ids:
                            continue
                        meta = (dat[j >> 1] >> (4 * (j & 1))) & 0xF if dat else 0
                        color, lit = classify(lamp_ids[bid], meta)
                        rows.append((dim, color, lit,
                                     (cx << 4) + (j & 15),
                                     (sy << 4) + (j >> 8),
                                     (cz << 4) + ((j >> 4) & 15)))

    with open(os.path.join(out, "lamps.csv"), "w") as f:
        f.write("dim,color,lit,x,y,z\n")
        for dim, color, lit, x, y, z in rows:
            f.write(f"{dim},{color},{int(lit)},{x},{y},{z}\n")

    sets, verify = [], []
    for dim, color, lit, x, y, z in rows:
        state = f'{MOD_ID}{color}{SUFFIX}[lit={"true" if lit else "false"}]'
        prefix = "" if dim == "overworld" else f"execute in minecraft:{dim} run "
        sets.append(f"{prefix}setblock {x} {y} {z} {state}")
        verify.append(f"{prefix}execute if block {x} {y} {z} {state}")
    open(os.path.join(out, "setblock.cmds"), "w").write("\n".join(sets) + "\n")
    open(os.path.join(out, "verify.cmds"), "w").write("\n".join(verify) + "\n")

    tally = collections.Counter((c, l) for _, c, l, *_ in rows)
    print(f"{len(rows)} lamps -> {out}/setblock.cmds")
    print(f"bbox x {min(r[3] for r in rows)}..{max(r[3] for r in rows)} "
          f"y {min(r[4] for r in rows)}..{max(r[4] for r in rows)} "
          f"z {min(r[5] for r in rows)}..{max(r[5] for r in rows)}")
    for (color, lit), n in sorted(tally.items()):
        print(f"  {color:11s} lit={str(lit):5s} {n}")


if __name__ == "__main__":
    main()
