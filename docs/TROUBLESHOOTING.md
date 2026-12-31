# Setup and recovery / 安装和排错

Run commands in the extracted source directory. On Linux and macOS use `python3` and first install [system dependencies](BUILD.md). 在源码目录执行命令。Linux 和 macOS 需先安装系统依赖，命令中的 python 改为 python3。

## Network check / 网络自检

```sh
python dependencies.py doctor
```

Online mode tests HTTPS connectivity to download hosts. Git access and individual files can still fail. The Windows starter supplies local CMake, Ninja and Clang even if missing from PATH. Downloads show MiB/s, retry up to three attempts and resume partial files when the server supports ranges. Git retries the initial fetch separately. Run the starter again after a network interruption.

在线模式检查下载站点的 HTTPS 连通性，具体文件和 Git 仍可能受网络限制。Windows 首次启动会准备本地工具，系统 PATH 找不到 CMake、Ninja 或 Clang 也可继续。文件下载显示速度，最多尝试三次，服务器支持时可断点续传。网络恢复后重新启动即可。Git 初始拉取单独重试。

## Personal offline setup / 个人离线依赖

1. On a connected computer, extract the same version into a clean folder with Python 3.11+ and Git 2.37+. Leave `YWW_OFFLINE_DIR` unset. Run `python dependencies.py prepare ../my-deps`. Repeat the same command after an interruption.
2. Copy the resulting folder to the target computer and name it `offline-deps` beside `Start.cmd`. Keep the nine files together. Run `python dependencies.py doctor` to verify the files. Windows also accepts `./bootstrap.ps1 -OfflineDir 'D:\my-deps'`. For CLI use set `YWW_OFFLINE_DIR` to the absolute directory.
3. Use the normal [quick start](../README.md). Keep the folder available for rebuilds. Windows still needs PowerShell 7, Git, Python with pip, .NET Framework and a Vulkan driver. The folder contains pinned build inputs and a patched runtime. Keep it for personal use. Review each [upstream license](../THIRD_PARTY_NOTICES.md) before any redistribution.

1. 在联网电脑解压相同版本的干净源码，安装 Python 3.11+ 和 Git 2.37+，保持 `YWW_OFFLINE_DIR` 未设置。运行 `python dependencies.py prepare ../my-deps`。中断后可重复执行。
2. 把生成的文件夹完整复制到目标电脑，放在 `Start.cmd` 旁并改名为 `offline-deps`。保留全部 9 个文件，执行 `python dependencies.py doctor` 校验。也可在 PowerShell 7 运行 `./bootstrap.ps1 -OfflineDir 'D:\my-deps'`，命令行方式可设置绝对路径 `YWW_OFFLINE_DIR`。
3. 按[快速开始](../README.zh-CN.md)继续，保留离线目录方便重编。Windows 仍需 PowerShell 7、Git、带 pip 的 Python、.NET Framework 和 Vulkan 驱动。依赖包仅供个人转移，包含打过补丁的运行库，不含游戏。请勿将其附到仓库或 Issue。

## Common failures / 常见故障

| Symptom | Next step / 处理方式 |
| --- | --- |
| Start.cmd closes | Open PowerShell 7 and run `./bootstrap.ps1`. Check PATH and use a short writable path. 从终端运行查看报错，确认 PATH 和短路径可写。 |
| Checksum error | Recreate the folder from the same revision. 同版本重新准备，勿跳过校验。 |
| Disk full | Reserve the game size plus at least 4 GiB after setup. Back up [saves](SAVE_DATA.md) first. 先备份，工具链之外预留游戏大小和至少 4 GiB。 |
| Compiler killed | Set `$env:CMAKE_BUILD_PARALLEL_LEVEL = 2` in PowerShell and rerun `./bootstrap.ps1`. 内存不足时降低并行度后点重新编译。 |
| Import succeeded, build failed | Choose Rebuild. Read `player/transfer.log` locally. 不用重复导入，查看数据目录下的日志后重编。 |
| Black screen or crash | Check the Vulkan driver, use 1× resolution and try Complete. 检查驱动，尝试原始分辨率和完整编译。 |
