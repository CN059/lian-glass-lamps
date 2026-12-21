# 代码结构

## 入口与方块

| 文件 | 职责 |
|---|---|
| `GlassLamps.java` | 模组入口、方块/物品注册、客户端配置同步 |
| `ConfigOrder.java` | 提供设置项顺序与可修改的配置排序列表 |
| `LampBlock.java` | 实体面、红石导体、渲染亮度、掉落与数字编号提示的公共行为 |
| `BlockColorLamp.java` | 16 个数据值代表颜色，充能状态使用另一个方块 ID |
| `ItemColorLamp.java` | 对应 16 个物品数据值及颜色名称 |
| `LampColor.java` | 与原版染色玻璃一致的颜色顺序与 RGB 值 |

普通方块状态足以表达颜色和亮灭，因此没有 TileEntity。亮灭通过邻居通知切换方块状态，不安排延时刻。

`LampBlock.getPackedLightmapCoords` 为通电模型提供最高渲染亮度；原版照明值仍由 `getLightValue` 决定。模型全亮与周围彩色叠加的开关独立。

只注册两个方块和一个物品：`glass_lamp`、`lit_glass_lamp` 以及对应的颜色物品。物品提示只显示放置用的方块编号；充能状态在内部切换，不作为独立物品出现。

## 客户端

| 文件 | 职责 |
|---|---|
| `ClientProxy.java` | 模型登记、事件订阅、状态命令和 F3 信息 |
| `LampGuiFactory.java` | Forge 原生 Config 界面 |
| `ShaderProbe.java` | 可选 OptiFine 检测；接口不可用时保守停用彩色叠加 |
| `LightingMode.java` | 配置、光影状态、图形支持条件的模式决策 |
| `LampTracker.java` | 按区块维护光源索引，接收方块与区块数据更新 |
| `LampLight.java` | 缓存光源位置与颜色数据 |
| `ScreenBounds.java` | 将光源影响范围投影为保守的屏幕矩形 |
| `LightBatcher.java` | 以可复用数组按屏幕邻近位置组织绘制批次 |
| `ColoredLightRenderer.java` | 深度复制、视野剔除、局部绘制与 GL 状态恢复 |

彩色照明从现有深度恢复表面位置，近似表面方向，再按光源距离衰减进行增亮混合。每批最多 16 个光源是着色器接口限制，不是全场光源上限。

每个有彩光的帧复制一次深度，分批绘制限定在光源投影范围内。索引由更新通知维护，常规帧不扫描世界方块；首次收到区块数据时仍需建立索引，因此加载大型场景时有一次成本。

这是屏幕空间近似，不计算完整 RGB 传播或可靠的光源遮挡。它也不会替代服务器的普通光照数据。开启光影时停用这条渲染路径，避免与光影包同时处理彩色叠加。

## 资源与构建

`tools/generate_assets.py` 生成 16 色纹理、内核/玻璃壳模型、配方与语言文件。`src/main/resources/logo.png` 是模组列表图标，生成记录位于 `art/`。

`build.sh` 与 `build.cmd` / `build.ps1` 是本机构建入口，调用仓库内的 Gradle Wrapper。JDK、依赖、开发实例和构建产物均排除在 Git 之外。

## Fabric 1.21.11 移植

`fabric-1.21.11/` 是独立 Gradle 工程，不参与 1.12.2 的构建。颜色由 16 个方块表达（`lianglasslamps:<color>_glass_lamp`），亮灭是每个方块上的 `lit` 状态；掉落走战利品表，渲染层在客户端注册，全亮渲染用 `emissiveLighting` 谓词。资源由 `fabric-1.21.11/tools/generate_resources.py` 从本仓库 1.12.2 资源生成，`check_resources.py` 校验引用链。
