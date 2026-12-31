# Saves and settings / 存档与设置

The launcher and `desktop.py` share one profile per OS user across checkouts by default. Close the game before copying files. 启动器和桌面命令默认在同一系统账号下共享存档。请先退出游戏再备份。

| Platform | Data directory / 数据目录 |
| --- | --- |
| Windows | `%LOCALAPPDATA%\WoollyWorldRecompiled` |
| Linux | `$XDG_DATA_HOME/woolly-world-recompiled` or `~/.local/share/woolly-world-recompiled` |
| macOS | `~/Library/Application Support/WoollyWorldRecompiled` |

* `player/save/common/savedata.dat` · Game progress / 游戏进度
* `player/backups/` · Local restore points / 本地备份
* `player/` · Preferences, controls and logs / 设置、按键和日志
* `language-packs/` and `zh-CN/` · Personal translations / 个人翻译

## First launch / 首次启动

Before deleting anything, copy the entire old data folder somewhere safe. On first initialization, the desktop tools copy each missing folder (`player`, `language-packs`, `zh-CN`) from this checkout’s `.build/jp-v32/`. Existing folders win. Originals remain untouched. A separate checkout cannot locate your old build automatically. Confirm progress in-game before cleaning an old build. Removing `.build` also removes the imported game and tools.

首次使用前请单独备份旧目录。桌面工具只在首次初始化时从当前项目的 `.build/jp-v32/` 复制上面三个缺失的目录。不会覆盖或合并已有目录，原件保留。换目录安装请在旧版导出存档 ZIP，再到新版导入。确认能读档后再清理旧版。删除 `.build` 仍会移除工具链和已导入的游戏。

## Backup and restore / 备份与恢复

Use the launcher’s save page or run the following in the project directory. Choose a new ZIP outside the project. Import backs up the existing save first. The ZIP contains progress only. Copy the whole data directory separately to keep settings and packs.

在启动器存档页导出或导入，也可在项目目录运行下列命令。请使用项目外的新文件名。导入前会备份已有进度。存档 ZIP 只保存进度，设置和语言包需另行备份整个数据目录。

```sh
python desktop.py export-save ../my-save.zip
python desktop.py import-save ../my-save.zip
```

## Portable mode / 便携模式

An absolute `YWW_DATA_DIR` takes priority. Otherwise an empty `portable.txt` beside `Start.cmd` selects `userdata/` in the project. Changing locations selects another profile. Transfer progress by ZIP. Keep independent backups outside the checkout.

可设置绝对路径 `YWW_DATA_DIR`。未设置时，在 `Start.cmd` 同级创建空文件 `portable.txt` 即使用项目内的 `userdata/`。切换位置不会自动转移当前进度，请先导出 ZIP。**删除便携版目录也会删除其中的存档。**
