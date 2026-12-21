# 琉璃红石灯 · Lian Glass Lamps

<img src="src/main/resources/logo.png" width="144" alt="琉璃红石灯图标">

为 Minecraft 红石电路提供 16 色半透明实体灯。未通电时可以透过玻璃观察线路，通电时玻璃壳内的立方灯芯亮起，便于辨认大型电路中的信号状态。

**版本：1.0.0 · Minecraft Java 1.12.2 · Forge 14.23.5.2864 · Java 8**

**Fabric 1.21.11 移植位于 [`fabric-1.21.11/`](fabric-1.21.11/README.md)**：方块行为与贴图一致，颜色改为独立方块（1.13 之后物品没有数据值）。

## 特性

- 提供 16 种颜色的玻璃红石灯，未通电时可以透过方块观察线路。
- 通电后，玻璃壳内的灯芯亮起；断电后立即熄灭。
- 灯芯在暗处也能保持明亮，便于观察电路的信号状态。
- 可以让灯照亮周围并呈现对应颜色，也可以在游戏内设置中关闭彩色照明。开启 OptiFine 光影时会自动关闭这一效果。

## 安装

将构建得到的模组 jar 放入 **Minecraft 1.12.2 Forge 实例的 `mods` 目录**，然后启动游戏。

多人游戏需要服务端和客户端都安装本模组。OptiFine 为可选组件，服务端不需要安装；彩色照明只在客户端执行。

## 使用

在创造模式的红石分类中选择颜色，接入红石信号即可控制。生存模式用一盏红石灯和四块同色染色玻璃按十字形合成，得到四盏对应颜色的灯。

```text
        染色玻璃
染色玻璃  红石灯  染色玻璃
        染色玻璃
```

也可以使用命令获取，例如红色灯：

```text
/give @p lianglasslamps:glass_lamp 1 14
```

### 颜色与数字编号

命令中的最后一个数字用于选择颜色，取值如下：

| 索引 | 颜色 | 索引 | 颜色 |
|---|---|---|---|
| 0 | 白色 | 8 | 淡灰色 |
| 1 | 橙色 | 9 | 青色 |
| 2 | 品红色 | 10 | 紫色 |
| 3 | 淡蓝色 | 11 | 蓝色 |
| 4 | 黄色 | 12 | 棕色 |
| 5 | 黄绿色 | 13 | 绿色 |
| 6 | 粉红色 | 14 | 红色 |
| 7 | 灰色 | 15 | 黑色 |

### 设置

打开模组列表 → 选择 **琉璃红石灯 / Lian Glass Lamps** → **Config**。保存后应用客户端设置。配置文件位于实例目录的 `config/lianglasslamps.cfg`。

| 配置 | 默认值 | 作用 |
|---|---|---|
| `coloredLighting` | `true` | 启用周围彩色叠加；关闭后保留灯芯全亮渲染和普通照明 |
| `lightBrightness` | `1.5` | 周围彩色照明亮度，范围 0～4 |
| `colorStrength` | `0.85` | 彩色效果强度，范围 0～1 |
| `lightRadius` | `6` | 单个彩色光源的作用半径，范围 2～10 格 |
| `maxLights` | `12` | 每批绘制的光源数量，范围 1～16，不是全场光源上限 |
| `colorDistance` | `0` | 0 跟随游戏视距；正值手动限制彩色效果可见距离 |

## 光照与兼容性

灯芯的全亮渲染、照明、周围彩色叠加是独立的机制：

- 通电模型使用最高渲染亮度，断电玻璃仍使用环境亮度。
- 普通照明保持原版最高等级 15，彩色开关不会改变世界光照数据或刷怪规则。
- 周围彩色照明是基于深度的屏幕空间近似，并非完整 RGB 传播或光线追踪。墙角、遮挡、半透明物体和视角边缘可能出现偏差。
- 开启 OptiFine 光影或无法可靠判断光影状态时，停用本模组的彩色叠加，保留灯芯全亮输入和普通照明。不修改光影包文件，也不保证光影的曝光、色调或光晕表现一致。

大量灯高速闪烁仍会触发原版光照更新和区块重绘。彩色效果会增加客户端开销，首批区块索引也有加载成本；实际性能取决于场景、设置及其他模组。

## 从源码构建

构建使用 **JDK 8、Gradle 5.6.4、ForgeGradle 3.0.197**。仓库附带 Gradle Wrapper，不需要全局安装 Gradle。

### Linux

需要 Python 3.10 或更新版本：

```sh
sh build.sh
```

脚本优先使用现有的 JDK 8；找不到时下载便携 JDK 到项目的 `.tools/`。不会修改系统 Java 或启动器的 Java 设置。

### Windows

在项目目录打开 PowerShell，执行：

```powershell
.\build.cmd
```

也可以直接运行 PowerShell 入口：

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\build.ps1
```

Windows 入口需要 PowerShell 5.1 或更新版本，不依赖 Python。找不到 JDK 8 时会自动下载并校验便携的 Windows x64 JDK，仅用于当前构建。

### 已安装 JDK 8

将 `JAVA_HOME` 指向 JDK 8 后，可直接使用 Wrapper：

```sh
./gradlew build          # Linux / macOS
```

```powershell
.\gradlew.bat build     # Windows
```

首次构建需要联网获取 Gradle、Forge 和 Minecraft 依赖。成功后生成：

```text
build/libs/lian-glass-lamps-1.12.2-1.0.0.jar
```

## 开发与反馈

- [贡献与构建说明](CONTRIBUTING.md)
- [代码结构与实现边界](docs/ARCHITECTURE.md)
- [检查命令与实机验收](docs/TESTING.md)

反馈问题时请附 Minecraft / Forge 版本、模组版本、是否开启光影、复现步骤，以及日志或崩溃报告中的相关内容。

## 资源与许可证

方块贴图与模型由仓库内脚本生成。模组图标由 imagegen 生成，[提示词记录](art/mod-icon.prompt.txt)随源码保留。

本项目采用 [MIT 许可证](LICENSE)。

附带的 Gradle Wrapper 使用其自身的许可证，见 [LICENSE](gradle/wrapper/LICENSE) 和 [NOTICE](gradle/wrapper/NOTICE)。
