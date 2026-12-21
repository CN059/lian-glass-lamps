# 琉璃红石灯 · Fabric 1.21.11

1.12.2 Forge 版本的 Fabric 移植。方块行为与贴图保持不变，只做了平台与数据模型必要的调整。

| 项 | 值 |
|---|---|
| Minecraft | 1.21.11 |
| 加载器 | Fabric Loader 0.20.1 |
| 依赖 | Fabric API 0.141.7+1.21.11 |
| Java | 21 |
| 构建 | JDK 21+、Gradle 9（仓库自带 Wrapper） |

## 与 1.12.2 版本的差异

| 1.12.2 | Fabric 1.21.11 | 原因 |
|---|---|---|
| `glass_lamp` / `lit_glass_lamp` 两个方块 + 16 个数据值 | 16 个方块，每个带 `lit` 状态 | 1.13 之后物品不再有数据值，颜色必须拆成独立方块 |
| `lianglasslamps:glass_lamp` + `data 14` | `lianglasslamps:red_glass_lamp` | 同上 |
| `getLightValue` = 15 | `luminance` = 15 | 方块设置项改名 |
| `getPackedLightmapCoords` 强制全亮 | `emissiveLighting` 谓词 | 平台提供的等价接口 |
| `getRenderLayer()` 返回 TRANSLUCENT | `BlockRenderLayerMap` + `BlockRenderLayer.TRANSLUCENT` | 渲染层改为客户端注册 |
| 创造模式红石分类 | 独立物品栏「琉璃红石灯」 | 红石分类已不可扩展 |
| Forge Config + Config GUI | 无配置项 | 彩色照明尚未移植，见下 |
| 挖掘掉落由 `getItemDropped` 决定 | 每个方块一个 loot table | 1.13 之后掉落走战利品表 |

方块行为与 1.12.2 一致：放置时未通电、邻居更新时立即跟随红石信号切换 `lit`、通电亮度 15、断电立刻熄灭、玻璃外壳半透明、精准采集与普通挖掘都保留颜色。

## 旧存档迁移

1.12.2 用数字方块 id 存世界，Mojang 的数据修复器只认注册名，所以升级时这些灯会被丢成空气。先用原版把世界升级到 1.21.11，再用脚本把灯按原坐标/颜色/亮度状态补回去：

```bash
# 旧存档 = 升级前那份 1.12.2 存档目录（含 level.dat / region）
python3 tools/restore_112_lamps.py /path/to/old-1.12.2-world
# -> lamps.csv / setblock.cmds / verify.cmds

# 服务端装好本模组后，逐行执行（RCON / 控制台 / 命令方块均可）
#   setblock.cmds  : 逐行 setblock
#   verify.cmds    : 逐行 execute if block，用来验收数量与状态
```

脚本按 `level.dat → FML/Registries/minecraft:blocks/ids` 把数字 id 映射回颜色，`glass_lamp`/`lit_glass_lamp` 的元数据是颜色，`<color>_glass_lamp` 直接按名字取色。

## 未移植

**彩色照明**（`ColoredLightRenderer` 等屏幕空间近似）没有随本次移植一起提交。1.12 版本通过 OptiFine 检测 + 固定管线绘制深度副本；1.21 的渲染管线（`RenderPipeline`、Iris 兼容）需要重写整套绘制路径，单独提交更合适。当前版本只有原版照明与通电全亮渲染。

## 构建

```sh
cd fabric-1.21.11
./gradlew build          # 需要 JDK 21 或更新
```

产物：`build/libs/lian-glass-lamps-fabric-1.0.0+1.21.11.jar`

开发客户端 / 服务端：

```sh
./gradlew runClient
./gradlew runServer
```

## 资源生成

`assets/` 与 `data/` 由脚本从 1.12.2 的资源生成（贴图直接复用，模型只改贴图目录名）：

```sh
python3 tools/generate_resources.py
python3 tools/check_resources.py
```

`check_resources.py` 校验方块状态 → 模型 → 贴图的引用链、配方与战利品表的目标 ID、以及语言文件覆盖全部 16 种颜色。

## 安装

客户端与服务端都需要安装；服务端不需要额外依赖（Fabric API 之外）。

```text
mods/lian-glass-lamps-fabric-1.0.0+1.21.11.jar
mods/fabric-api-0.141.7+1.21.11.jar
```

## 实机验收记录

在 Linux + llvmpipe（软件 OpenGL）下用 Xvfb 启动真实客户端，进入测试世界截图确认：

- 16 种颜色方块注册成功，`lit=false` / `lit=true` 两种状态都渲染正常，无 `Missing block model` 警告。
- 未通电时玻璃外壳半透明，可透视看到内部灯芯与背后地形；通电后灯芯全亮，不再受环境亮度影响。
- 红石块相邻时 `lit=true`，移走后立刻恢复 `lit=false`（服务器 RCON 实测 `execute if block`）。
- 挖掘掉落同色物品（`loot spawn` 与 `setblock ... destroy` 均验证）。

尚未覆盖：真实 GPU 与光影组合、多人同步、性能测量。
