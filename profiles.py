# SPDX-License-Identifier: MPL-2.0
"""Player data belongs to the OS user, independent of disposable builds."""
import os
from pathlib import Path
import shutil
import stat
import sys
import tempfile

APP = "WoollyWorldRecompiled"


def location(project):
    project = project.resolve()
    custom = os.environ.get("YWW_DATA_DIR")
    if custom:
        path = Path(custom).expanduser()
        if not path.is_absolute():
            raise ValueError("YWW_DATA_DIR must be absolute / 请使用绝对路径")
    elif (project / "portable.txt").is_file():
        path = project / "userdata"
    elif sys.platform == "win32":
        path = Path(os.getenv("LOCALAPPDATA") or Path.home() / "AppData/Local") / APP
    elif sys.platform == "darwin":
        path = Path.home() / "Library/Application Support" / APP
    else:
        path = Path(os.getenv("XDG_DATA_HOME") or Path.home() / ".local/share") / "woolly-world-recompiled"
    path = path.resolve()
    if path == project or path.is_relative_to((project / ".build").resolve()) or ".build" in (p.lower() for p in path.parts):
        raise ValueError("Keep player data outside .build / 存档目录不能位于 .build 内")
    return path


def plain(path):
    info = path.lstat()
    if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & 1024:
        raise ValueError(f"Migration stopped at a link / 迁移遇到链接，原文件保留: {path}")


def initialize(project, legacy):
    """Copy complete folders once. Never merge or delete either profile."""
    dest = location(project)
    dest.mkdir(parents=True, exist_ok=True)
    stamp = dest / ".initialized"
    if stamp.exists():
        return dest
    for name in ("player", "language-packs", "zh-CN"):
        src, target = legacy / name, dest / name
        if not src.is_dir() or target.exists():
            continue
        if dest.is_relative_to(src.resolve()):
            raise ValueError("Choose a separate profile directory")
        plain(legacy)
        plain(src)
        for entry in src.rglob("*"):
            plain(entry)
        space = sum(entry.stat().st_size for entry in src.rglob("*") if entry.is_file())
        if shutil.disk_usage(dest).free < space:
            raise ValueError("Not enough space to copy profile / 无法迁移，存档磁盘空间不足")
        with tempfile.TemporaryDirectory(dir=dest) as temp:
            stage = Path(temp) / name
            shutil.copytree(src, stage)
            if not target.exists():
                stage.rename(target)
    stamp.touch()
    return dest
