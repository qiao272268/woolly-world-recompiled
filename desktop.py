# SPDX-License-Identifier: MPL-2.0
"""Desktop entry point. Run with Python 3.11+ from a writable source checkout."""
import argparse
import languages
from contextlib import contextmanager
import os
from pathlib import Path
import shutil
import subprocess
import sys
import zipfile

import portable
import profiles
import dependencies
import yww

BASE = yww.WORK / "jp-v32"
GAME = BASE / "assets"
DATA = profiles.location(yww.ROOT)
PROFILE = DATA / "player"
SAVE = PROFILE / "save"
BIN = BASE / "cmake"


@contextmanager
def lock():
    BASE.mkdir(parents=True, exist_ok=True)
    profiles.initialize(yww.ROOT, BASE)
    with (DATA / "desktop.lock").open("a+b") as handle:
        if os.name == "nt":
            import msvcrt
            msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield


def verify_install(game):
    yww.verify(game)
    required = ("message/JP_Japanese/merino.msbt", "font/JP/Font01.bffnt",
                "env/boot_game.gfa", "locale/JP_Japanese/env/title.gfa")
    missing = [name for name in required if not (game / "content" / name).is_file()
               or not (game / "content" / name).stat().st_size]
    if missing:
        raise ValueError("Missing or empty game resources: " + ", ".join(missing))


def progress(done, total):
    if done == 1 or done == total or done % 100 == 0:
        print(f"[import] {done}/{total}", flush=True)


def build():
    verify_install(GAME)
    print("[build] preparing", flush=True)
    yww.build(GAME)
    if os.name == "nt" and not (BIN / "YoshiLauncher.exe").is_file():
        install_launcher(BIN)


def install_launcher(directory):
    for name in ("libc++.dll", "libunwind.dll", "libwinpthread-1.dll"):
        source = shutil.which(name)
        if source and not (directory / name).exists():
            shutil.copyfile(source, directory / name)
    smoke = yww.WORK / "smoke/cmake/SDL3.dll"
    if smoke.exists() and not (directory / "SDL3.dll").exists():
        shutil.copyfile(smoke, directory / "SDL3.dll")
    subprocess.run(["pwsh", "-NoProfile", "-File", str(yww.ROOT / "launcher/build.ps1"),
                    "-Output", str(directory)], check=True)


def start(language="en"):
    verify_install(GAME)
    locale = languages.resolve(DATA, GAME, language)
    binary = BIN / ("wwhd.exe" if os.name == "nt" else "wwhd")
    stamp = BIN / "runtime-revision"
    if not binary.exists() or not stamp.exists() or stamp.read_text().strip() != yww.RUNTIME_TREE:
        raise ValueError("Run desktop.py build first")
    SAVE.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, WWHD_RPX="pj023.rpx", WWHD_INTERP="0", WWHD_INTERP_FPS="60",
               WWHD_GAME_UI_ONLY="1", WWHD_PRO_CONTROLLER="1", WWHD_VIEW_BUTTON="0",
               WWHD_NO_GAMEPAD="1", SDL_JOYSTICK_HIDAPI_JOY_CONS="1",
               SDL_JOYSTICK_HIDAPI_COMBINE_JOY_CONS="1",
               WWHD_CONTROLS=str(PROFILE / "controls.json"), XDG_CONFIG_HOME=str(PROFILE / "config"),
               XDG_CACHE_HOME=str(PROFILE / "cache"), APPDATA=str(PROFILE / "config"))
    env.pop("YWW_LOCALE_DIR", None)
    env.update(locale)
    with (PROFILE / "launcher-game.log").open("wb") as log:
        result = subprocess.run([str(binary), "--game", str(GAME), "--save", str(SAVE)],
                                cwd=PROFILE, env=env, stderr=log, stdout=subprocess.DEVNULL)
        log.write(f"\n[launcher] exit {result.returncode}\n".encode())
    return result.returncode


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest="action", required=True)
    for name in ("import-game", "import-save", "export-save", "export-log", "import-log"):
        actions.add_parser(name).add_argument("path", type=Path)
    for name in ("build", "play", "launcher", "prepare"):
        cmd = actions.add_parser(name)
        if name == "play":
            cmd.add_argument("--language", default="en", help="Game text ID (see languages.py list)")
    args = parser.parse_args()
    if os.name == "nt":
        tools = yww.WORK / "toolchain"
        for directory in (tools / "pip/bin", tools / "pip/cmake/data/bin"):
            if directory.is_dir():
                os.environ["PATH"] = str(directory) + os.pathsep + os.environ["PATH"]
        compiler = tools / "llvm-mingw-20261215-ucrt-x86_64/bin"
        if compiler.is_dir():
            os.environ["PATH"] = str(compiler) + os.pathsep + os.environ["PATH"]
            headers = tools / "vulkan-path.txt"
            if headers.exists():
                os.environ["VULKAN_SDK"] = headers.read_text(encoding="utf-8").strip()
    if args.action == "launcher":
        if os.name != "nt":
            raise ValueError("Use desktop.py play on this platform")
        return subprocess.call([str(BIN / "YoshiLauncher.exe")],
                               env=dict(os.environ, YWW_PYTHON=sys.executable))
    with lock():
        if args.action == "prepare":
            if os.name != "nt":
                raise ValueError("Use desktop.py import-game and desktop.py build")
            for tool in ("cmake", "ninja", "clang"):
                subprocess.run([tool, "--version"], check=True, stdout=subprocess.DEVNULL)
            BIN.mkdir(parents=True, exist_ok=True)
            install_launcher(BIN)
        elif args.action == "build":
            build()
        elif args.action == "play":
            return start(args.language)
        elif args.action == "import-log":
            for key, value in portable.read_report(args.path).items():
                print(f"{key} = {value}")
        elif args.action == "export-log":
            portable.report(PROFILE, args.path.resolve(), yww.RUNTIME_TREE)
        else:
            game = args.action == "import-game"
            folder = GAME if game else SAVE
            if args.action.startswith("import"):
                if game:
                    print("[import] checking", flush=True)
                    src = args.path.absolute()
                    if src.is_dir():
                        verify_install(src)
                        size = sum(path.stat().st_size for _, path in portable.walk(src, True))
                    else:
                        with zipfile.ZipFile(src) as archive:
                            size = sum(info.file_size for info in archive.infolist())
                    dependencies.space(BASE, size + 4096 * dependencies.MIB)
                portable.import_files(args.path.absolute(), folder, game,
                                      verify_install if game else yww.verify,
                                      progress if game else None)
                if game:
                    build()
            else:
                portable.export_save(SAVE, args.path.resolve())
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError, RuntimeError, zipfile.BadZipFile, subprocess.CalledProcessError) as error:
        sys.exit(str(error))
