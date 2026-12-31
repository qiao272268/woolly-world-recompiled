# SPDX-License-Identifier: MPL-2.0
"""Verified downloads for desktop builds. The offline folder contains no game files."""
import argparse
from contextlib import contextmanager
import hashlib
import http.client
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
import zipfile

ROOT = Path(__file__).resolve().parent
WORK = ROOT / ".build"
MIB = 1024**2
COMPILER = "llvm-mingw-20261215-ucrt-x86_64"
LIBS = {
    "glslang": ("https://github.com/KhronosGroup/glslang/archive/refs/tags/16.0.0.tar.gz",
                "172385478520335147d3b03a1587424af0935398184095f24beab128a254ecc7"),
    "SDL3": ("https://github.com/libsdl-org/SDL/releases/download/release-3.4.18/SDL3-3.4.18.tar.gz",
             "9c75cf16330322c217dedd2e0609f1124f1b54b8633e763467b4684d0f4334a3"),
    "zlib": ("https://github.com/madler/zlib/archive/refs/tags/v1.3.1.tar.gz",
             "17e88863f3600672ab49182f217281b6fc4d3c762bde361935e436a95214d05c"),
    "lz4": ("https://github.com/lz4/lz4/archive/refs/tags/v1.10.0.tar.gz",
            "537512904744b35e232912055ccf8ec66d768639ff3abe5788d90d792ec5f48b"),
}
WINDOWS = {
    "llvm": (f"https://github.com/mstorsjo/llvm-mingw/releases/download/20261215/{COMPILER}.zip",
             "3a8a99a53ba23f48e8f9c41214e3170a97aeb1b0b7d9dd2eb4e2c514669a2797"),
    "vulkan": ("https://github.com/KhronosGroup/Vulkan-Headers/archive/952f776f6573aafbb62ea717d871cd1d6816c387.tar.gz",
               "4c744e80c908bcc65c2057482f44e57d7e3d748f6eae4cd759fd593018f4ce35"),
    "cmake": ("https://files.pythonhosted.org/packages/18/58/909d6d99acb4e0886d0f660cf4e0fb26f586590e370b2e4ce7a10d06b145/cmake-3.31.6-py3-none-win_amd64.whl",
              "bbaed969cef3c427f4f17591feb28db4ae595e3a4bbd45cb35522cee14df6a32"),
    "ninja": ("https://files.pythonhosted.org/packages/3f/dd/3766b5f4d32e8a9b97d195496b0b01fbbe2e1a41669dab0cd6492a6ce199/ninja-1.13.2-py3-none-win_amd64.whl",
              "1293f4078278b70d0ee4b6cc8f3a9e030656c9b2f59909970343c4fe76070118"),
}
# SHA-256 over sorted UTF-8 paths, NUL separators and raw SHA-256 file digests.
RUNTIME_DIGEST = "0953d7589f25f5ef0136d00e34e416e009d08b111ecd45bb01ac4f1aa19f3664"


def offline():
    custom = os.getenv("YWW_OFFLINE_DIR")
    folder = Path(custom).expanduser().resolve() if custom else ROOT / "offline-deps"
    return folder if custom or folder.is_dir() else None


def space(folder, needed):
    while not folder.exists():
        folder = folder.parent
    free = shutil.disk_usage(folder).free
    if free < needed:
        raise ValueError(f"[disk] Need {needed/MIB:.0f} MiB free, have {free/MIB:.0f} MiB. "
                         f"磁盘空间不足，请清理后重试。{folder}")


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def retry(job, label):
    for attempt in range(1, 4):
        try:
            return job()
        except (OSError, http.client.HTTPException, subprocess.CalledProcessError) as exc:
            if attempt == 3:
                raise RuntimeError(f"[network] {label}: {exc}. Check network, disk or offline-deps. "
                                   "请检查网络、磁盘空间或使用离线依赖。") from exc
            print(f"[retry] {label} {attempt}/3", flush=True)
            time.sleep(2**attempt)


def transfer(url, target, expected):
    part = target.with_name(target.name + ".part")
    offset = part.stat().st_size if part.exists() else 0
    headers = {"User-Agent": "WoollyWorldRecompiled", "Accept-Encoding": "identity"}
    if offset:
        headers["Range"] = f"bytes={offset}-"
    try:
        response = urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=45)
    except urllib.error.HTTPError as error:
        if error.code == 416 and offset:
            part.unlink(missing_ok=True)
        raise
    with response:
        if response.status == 206:
            if not response.headers.get("Content-Range", "").startswith(f"bytes {offset}-"):
                part.unlink(missing_ok=True)
                raise OSError("Unexpected download range")
        elif response.status == 200:
            offset = 0  # Server doesn't support resume. Never append a full response.
        else:
            raise OSError("Unexpected HTTP response")
        length = int(response.headers.get("Content-Length") or 0)
        if length:
            space(part.parent, length)
        start = time.monotonic()
        last = start - 2
        done = 0
        with part.open("ab" if offset else "wb") as stream:
            while chunk := response.read(256 * 1024):
                stream.write(chunk)
                done += len(chunk)
                now = time.monotonic()
                if now - last >= 1 or done == length:
                    total = f"/{(offset+length)/MIB:.1f}" if length else ""
                    print(f"[download] {target.name} {(offset+done)/MIB:.1f}{total} MiB "
                          f"{done/MIB/max(now-start, .01):.1f} MiB/s", flush=True)
                    last = now
        if length and done < length:
            raise OSError("Incomplete download")
    if digest(part) != expected:
        part.unlink(missing_ok=True)
        raise OSError("SHA-256 mismatch / 下载校验失败")
    part.replace(target)


def obtain(entry, dest=None):
    url, expected = entry
    source = offline() if dest is None else None
    folder = source or dest or WORK / "downloads"
    target = folder / url.rsplit("/", 1)[-1]
    if target.is_file() and digest(target) == expected:
        return target
    if source:
        raise ValueError(f"[offline] Missing or invalid file / 离线文件缺失或校验失败: {target.name}")
    folder.mkdir(parents=True, exist_ok=True)
    retry(lambda: transfer(url, target, expected), target.name)
    return target


def unpack(name, entry):
    # Only unpack a pinned archive, never an arbitrary archive supplied by a user.
    folder = WORK / "deps" / (name + "-" + entry[1][:12])
    if folder.is_dir():
        return folder
    archive = obtain(entry)
    folder.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=folder.parent) as tmp:
        subprocess.run(["cmake", "-E", "tar", "xf", str(archive)], cwd=tmp, check=True)
        inner, = Path(tmp).iterdir()
        if not inner.is_dir() or inner.is_symlink():
            raise ValueError("Unexpected source archive")
        inner.rename(folder)
    return folder


def cmake_options():
    return [f"-DFETCHCONTENT_SOURCE_DIR_{name.upper()}={unpack(name, entry)}"
            for name, entry in LIBS.items()] + ["-DFETCHCONTENT_FULLY_DISCONNECTED=ON"]


def windows():
    tools = WORK / "toolchain"
    tools.mkdir(parents=True, exist_ok=True)
    pip = tools / "pip"
    if not (pip / "cmake/data/bin/cmake.exe").is_file() or not (pip / "bin/ninja.exe").is_file():
        space(tools, 256 * MIB)
        wheels = [str(obtain(WINDOWS[name])) for name in ("cmake", "ninja")]
        subprocess.run([sys.executable, "-m", "pip", "--isolated", "install", "--no-index",
                        "--no-deps", "--disable-pip-version-check", "--target", str(pip),
                        "--upgrade", *wheels], check=True)
    os.environ["PATH"] = os.pathsep.join([str(pip/"cmake/data/bin"), str(pip/"bin"), os.environ["PATH"]])
    compiler = tools / COMPILER
    if not (compiler / "bin/clang++.exe").is_file():
        space(tools, 1200 * MIB)
        archive = obtain(WINDOWS["llvm"])
        print("[setup] Extracting LLVM-MinGW / 正在解压编译器", flush=True)
        with tempfile.TemporaryDirectory(dir=tools) as tmp:
            with zipfile.ZipFile(archive) as z:
                z.extractall(tmp)
            if compiler.exists():
                raise ValueError("Incomplete compiler folder. Move it aside first: " + str(compiler))
            (Path(tmp) / COMPILER).rename(compiler)
    headers = unpack("vulkan", WINDOWS["vulkan"])
    (tools / "vulkan-path.txt").write_text(str(headers), encoding="utf-8")


def tree_digest(files, read):
    h = hashlib.sha256()
    for name in sorted(files):
        h.update(name.encode() + b"\0" + hashlib.sha256(read(name)).digest())
    return h.hexdigest()


def pack_runtime(runtime, dest):
    files = [p.relative_to(runtime).as_posix() for p in runtime.rglob("*")
             if not p.is_relative_to(runtime / ".git") and p.is_file()]
    if tree_digest(files, lambda n: (runtime/n).read_bytes()) != RUNTIME_DIGEST:
        raise ValueError("Unexpected runtime files. Use a clean, pinned runtime checkout.")
    with zipfile.ZipFile(dest/"runtime.zip.part", "w", zipfile.ZIP_DEFLATED) as z:
        for name in files:
            z.write(runtime/name, name)
    (dest/"runtime.zip.part").replace(dest/"runtime.zip")


@contextmanager
def verified_runtime():
    try:
        z = zipfile.ZipFile(offline()/"runtime.zip")
    except (OSError, zipfile.BadZipFile) as exc:
        raise ValueError("[offline] Cannot read runtime.zip / 无法读取运行库离线包") from exc
    with z:
        try:
            if (len(z.infolist()) != 491 or sum(i.file_size for i in z.infolist()) > 64*MIB
                    or tree_digest(z.namelist(), z.read) != RUNTIME_DIGEST):
                raise ValueError("unexpected content")
        except (OSError, ValueError, zipfile.BadZipFile, RuntimeError) as exc:
            raise ValueError("[offline] Invalid runtime.zip / 运行库离线包校验失败") from exc
        yield z


def offline_runtime():
    folder = WORK / ("runtime-" + RUNTIME_DIGEST[:12])
    if folder.is_dir():
        return folder
    with verified_runtime() as z:
        WORK.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=WORK) as tmp:
            src = Path(tmp)/"runtime"
            z.extractall(src)
            src.rename(folder)
    return folder


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("doctor", "prepare", "windows"))
    parser.add_argument("folder", nargs="?", type=Path)
    args = parser.parse_args()
    if args.action == "windows":
        windows()
    elif args.action == "doctor":
        print("Free space / 剩余空间: %.1f GiB" % (shutil.disk_usage(ROOT).free / 1024**3))
        for name in ("git", "python", "cmake", "ninja", "clang"):
            print(name, shutil.which(name) or "not on PATH / 不在 PATH 中")
        if offline():
            for item in {**LIBS, **(WINDOWS if os.name == "nt" else {})}.values():
                print("OK", obtain(item).name)
            with verified_runtime():
                print("OK runtime.zip")
            return
        failed = []
        for host in ("github.com", "codeload.github.com", "release-assets.githubusercontent.com", "files.pythonhosted.org"):
            try:
                with urllib.request.urlopen(urllib.request.Request("https://"+host, method="HEAD"), timeout=8):
                    pass
            except urllib.error.HTTPError:
                pass  # An HTTP error on the host root still means DNS and TLS worked.
            except OSError:
                failed.append(host)
                continue
            print("HTTPS OK", host)
        if failed:
            raise ValueError("Cannot reach / 无法连接: " + ", ".join(failed))
    else:
        if not args.folder or offline():
            parser.error("Run online with: python dependencies.py prepare NEW_FOLDER")
        dest = args.folder.resolve()
        if dest.exists() and any(dest.iterdir()):
            allowed = {url.split("/")[-1]+ext for url, _ in (*WINDOWS.values(), *LIBS.values())
                       for ext in ("", ".part")} | {"runtime.zip", "runtime.zip.part"}
            if any(p.name not in allowed or not p.is_file() or p.is_symlink() for p in dest.iterdir()):
                raise ValueError("Choose an empty folder / 请选择空目录")
        dest.mkdir(parents=True, exist_ok=True)
        for entry in (*LIBS.values(), *WINDOWS.values()):
            obtain(entry, dest)
        import yww
        yww.fetch_runtime()
        pack_runtime(yww.RUNTIME, dest)
        print("Ready for personal offline use / 个人离线依赖已准备好", dest)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, RuntimeError, zipfile.BadZipFile, subprocess.CalledProcessError) as exc:
        sys.exit(str(exc))
