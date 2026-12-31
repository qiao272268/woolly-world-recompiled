<img src="launcher/yarn.png" width="96" alt="带橙色背棘的绿色毛线球">

# 耀西的毛线世界 · 桌面重编译版

**v0.1.0-alpha · 实验版** · [下载源码 ZIP](https://github.com/qiao272268/woolly-world-recompiled/archive/refs/tags/v0.1.0-alpha.zip) · [常见问题](docs/FAQ.md) · [离线编译与排错](docs/TROUBLESHOOTING.md) · [开发计划](ROADMAP.md)

> **非官方开源工具，仅发布源码。** 本项目与 Nintendo、Good-Feel 无关联，未经其赞助或背书。游戏、素材及商标归各权利人所有。请自备合法取得并已提取的 Wii U 日版 v32。请勿上传游戏、密钥、汉化包或重编译产物。

[English](README.md) · [构建说明](docs/BUILD.md) · [按键与备份](docs/DESKTOP.md) · [许可](LICENSE)

本项目基于 [cat99sky/woolly-world-recompiled](https://github.com/cat99sky/woolly-world-recompiled)，提供 Windows 启动器、本地游戏导入、存档备份与恢复、诊断报告、键盘改键、手柄布局、着色器后台编译和低延迟输入。

## Windows x64 快速开始

1. 安装 [PowerShell 7](https://github.com/PowerShell/PowerShell/releases)、[Git 2.37+](https://git-scm.com/downloads/win) 和 [Python 3.11+](https://www.python.org/downloads/windows/)（含 pip，勾选加入 PATH），确保显卡驱动支持 Vulkan。
2. 克隆仓库或解压源码 ZIP 到可写的短路径，例如 `C:\dev\woolly`。双击 **Start.cmd**，也可在 PowerShell 7 中运行 `./bootstrap.ps1`。首次会联网下载编译工具，自动将固定版本的 CMake 和 Ninja 安装到项目目录。
3. 在首页点 **Import folder（导入目录）**，选择同时包含 `code/pj023.rpx` 和 `content/` 的文件夹。程序会复制文件并在本机自动编译，除游戏副本和工具链外，请至少预留 4 GiB 可用空间，实际用量可能更高。完成后点 **Play（开始游戏）**。也支持同样结构的个人 ZIP。

以后双击 **Start.cmd** 即可打开启动器，无须重复导入。首次编译后可检测手柄。若导入成功但编译中断，选择「重新编译」，可在 `%LOCALAPPDATA%\WoollyWorldRecompiled\player` 中查看 `transfer.log`、存档和设置。清理旧版前请先[核对和备份存档](docs/SAVE_DATA.md)。下载慢或中断时运行 `python dependencies.py doctor` 自检，或按[离线说明](docs/TROUBLESHOOTING.md)准备依赖。

**Linux x86-64 与 macOS Apple Silicon** 按[构建说明](docs/BUILD.md)安装依赖。macOS 使用 MoltenVK，仍处于实验阶段。

```sh
python3 desktop.py import-game "/path/to/extracted-game"
python3 desktop.py play
```

目录或 ZIP 根目录需有 `code/pj023.rpx` 和 `content/`。程序会校验 RPX 的 SHA-256，复制游戏程序和资源到本地工作目录。首次建议从目录导入。加密安装包、光盘镜像和其他地区版本暂不支持。

## 语言和操作

在首页或「语言与翻译」分别设置启动器语言和游戏语言。界面可即时切换中、日、英三语，游戏文字在下次启动时生效。新配置默认英语。日版 v32 提供 7 种语言的 10 套完整地区文本。葡萄牙语和俄语各有 22 条非空文本，其他条目显示英语。音频保持原样。

游戏简体中文需自备翻译。在「语言与翻译」选择「导入文件夹」或「导入 ZIP」，确认后即可使用。切换语言无须重新编译。详见[语言列表和翻译包格式](docs/LANGUAGES.md)。

「按键映射」支持 25 项设置。默认 K 或空格对应 A，J 对应 B，WASD 移动，Enter 对应 +，Tab 对应 −。「手柄设置」可选择 Switch Pro 或 Xbox / PlayStation 布局，测试按键和摇杆。SDL3 支持时会尝试合并左右 Joy-Con。

## 兼容性

仅支持 Wii U 日版 v32，目标帧率为 60 FPS。自动构建使用占位代码，实际游玩进度以本地测试为准。

| 平台 | 已验证范围 |
| --- | --- |
| Windows x64 | 原生编译、三语启动器、Switch Pro 识别、独立存档槽与读档。已通过 1-1 并进入 1-2。 |
| Linux x86-64 | 在 WSL2 中使用 Mesa 软件渲染到达存档选择界面，尚未验证原生显卡性能。 |
| macOS Apple Silicon | MoltenVK 路径处于实验阶段，尚未验证实际游玩。 |

尚未验证全流程通关或双人独立操作。自动识别模式下多个手柄共同控制玩家一。转换时仍有 6 处未识别指令（`op=0`），对后续关卡的影响未知。首次后台编译着色器可能导致短暂特效延迟或缺失，可选择完整编译模式等待。详见[已知限制](docs/COMPATIBILITY.md)。

## 存档与反馈

「存档管理」可导出 ZIP，导入前自动备份原进度。游戏文件只支持本地导入。遇到问题时选择「导出诊断」，检查 JSON 后附到 Issue，写明设备、关卡和复现步骤。请保留原始日志、存档、游戏数据和翻译文件在本机。

代码采用 [MPL 2.0](LICENSE)，详见[致谢](NOTICE.md)、[第三方许可](THIRD_PARTY_NOTICES.md)、[贡献指南](CONTRIBUTING.md)及[安全反馈](SECURITY.md)。本项目与 Nintendo 和 Good-Feel 无关联。
