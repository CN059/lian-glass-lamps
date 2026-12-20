# 参与开发

## 开发环境

- JDK 8；构建入口可以自动准备项目内的便携版本。
- Gradle Wrapper 已随仓库提供，版本为 5.6.4。
- Python 3.10+ 用于资源生成和离线检查。Windows 的模组构建入口不依赖 Python。
- 首次构建需要访问 Adoptium、Gradle、Forge Maven 和 Minecraft 依赖下载站。

Linux 使用 `sh build.sh`，Windows 使用 `build.cmd`。已设置 JDK 8 的开发者也可以直接运行 `gradlew` / `gradlew.bat`。

开发客户端：

```sh
sh build.sh runClient
```

```powershell
.\build.cmd runClient
```

开发客户端的数据位于项目的 `run/`，不使用启动器中的游戏实例。

## 修改与检查

Java 代码位于 `src/main/java/dev/sakurine/glasslamps/`，客户端渲染与光源管理位于其 `client/` 子目录。资源生成器是 `tools/generate_assets.py`，修改后重新生成并检查相应资源。

```sh
python3 tools/generate_assets.py
python3 tools/check.py
python3 tools/check_lighting.py
python3 tools/check_metadata.py
python3 tools/check_emissive.py
```

首次构建准备好 Forge 依赖后，再执行真实 Forge 配置回归：

```sh
python3 tools/check_config.py
```

Windows 可以将 `python3` 替换为本机的 Python 3 命令，例如 `py -3`。检查脚本会寻找 `JAVA_HOME`、项目内 JDK 或 `PATH` 中的编译器。`check_config.py` 默认使用项目的 Gradle 缓存；通过其他方式构建时，可用 `GRADLE_USER_HOME` 指定相同缓存。

测试现有配置时可显式传入路径；脚本只修改临时副本：

```sh
python3 tools/check_config.py --config /path/to/lianglasslamps.cfg
```

离线检查不覆盖真实网络同步、图形驱动、光影后处理或存档迁移，相关修改需要完成 [实机验收](docs/TESTING.md)。

## 代码与提交

基础缩进、编码和换行约定见 `.editorconfig` 与 `.gitattributes`。格式调整尽量独立于功能修改，便于审阅。

保持客户端代码与公共方块逻辑的边界：独立服务器不应加载图形接口。不要给每盏灯增加独立绘制任务或周期世界扫描。涉及性能的修改应说明负载规模、测量方式及结果。

版本号目前同时位于 `build.gradle` 与 `GlassLamps.java` 的 `@Mod` 声明中，修改时需要保持一致；`tools/check.py` 会检查这一点。`mcmod.info` 的版本由构建自动填充。

不要提交 `.tools/`、`.gradle/`、`build/`、开发存档、日志、个人配置或历史安装包。仓库只保留构建所需的 Gradle Wrapper jar。
