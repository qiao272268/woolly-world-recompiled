# SPDX-License-Identifier: MPL-2.0
"""Local transfers for the desktop launcher and CLI. Only share diagnostic summaries."""
from contextlib import contextmanager
import csv
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import stat
import tempfile
import zipfile

LIMIT = 16 * 1024**3
SAVE_LIMIT = 64 * 1024**2
MAX_FILES = 30000


def plain(path):
    info = path.lstat()
    if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & 1024:
        raise ValueError("Links and reparse points are not supported")
    return path


def safe_name(name):
    parts = name.split("/")
    if (len(parts) > 48 or any(
            part in ("", ".", "..") or part.rstrip(" .") != part
            or re.search(r'[<>:"\\|?*\x00-\x1f]', part)
            or re.fullmatch(r"(?i:con|prn|aux|nul|com[0-9]|lpt[0-9])(?:\..*)?", part)
            for part in parts)):
        raise ValueError("Unsafe archive name")
    return PurePosixPath(name)


def walk(folder, game):
    plain(folder)
    if not folder.is_dir():
        raise ValueError("Expected a directory")
    roots = [folder / "content", folder / "code/pj023.rpx"] if game else [folder]
    if game:
        plain(folder / "code")
    for root in roots:
        plain(root)
        for path in ([root] if root.is_file() else root.rglob("*")):
            plain(path)
            if path.is_file():
                yield safe_name(path.relative_to(folder).as_posix()), path
            elif not path.is_dir():
                raise ValueError("Unsupported file type")


def unpack(archive, stage, game, progress=None):
    limit = LIMIT if game else SAVE_LIMIT
    with zipfile.ZipFile(archive) as z:
        members = z.infolist()
        if len(members) > MAX_FILES or sum(m.file_size for m in members) > limit:
            raise ValueError("Archive exceeds size or file count limit")
        seen = set()
        for index, m in enumerate(members, 1):
            name = safe_name(m.filename.removesuffix("/"))
            if (m.orig_filename != m.filename or str(name).casefold() in seen or
                    stat.S_ISLNK(m.external_attr >> 16) or m.flag_bits & 1):
                raise ValueError("Unsupported ZIP entry")
            seen.add(str(name).casefold())
            if m.is_dir():
                continue
            if game and not (str(name) == "code/pj023.rpx" or name.parts[0] == "content"):
                raise ValueError("Expected code/pj023.rpx and content/ at ZIP root")
            target = stage / name
            target.parent.mkdir(parents=True, exist_ok=True)
            with z.open(m) as src, target.open("xb") as dst:
                shutil.copyfileobj(src, dst)
            if progress:
                progress(index, len(members))


def validate(folder, game, verify):
    entries = list(walk(folder, game))
    if not entries or len(entries) > MAX_FILES:
        raise ValueError("Empty directory or too many files")
    if sum(f.stat().st_size for _, f in entries) > (LIMIT if game else SAVE_LIMIT):
        raise ValueError("Input too large")
    if game:
        verify(folder)
        if not any(n.parts[0] == "content" for n, _ in entries):
            raise ValueError("Missing content files")
    elif len(entries) != 1 or entries[0][0].as_posix() != "common/savedata.dat" or not entries[0][1].stat().st_size:
        raise ValueError("Expected common/savedata.dat")
    return entries


@contextmanager
def output(path):
    if path.exists():
        raise FileExistsError("Choose a new output file")
    with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
        stage = Path(tmp) / "output"
        yield stage
        # Exclusive publication, including when another process creates the target.
        with path.open("xb") as dst:
            try:
                with stage.open("rb") as src:
                    shutil.copyfileobj(src, dst)
            except OSError:
                dst.close()
                path.unlink(missing_ok=True)
                raise


def export_save(folder, target):
    if target.is_relative_to(folder):
        raise ValueError("Choose a destination outside the source directory")
    entries = validate(folder, False, None)
    with output(target) as stage, zipfile.ZipFile(stage, "w", zipfile.ZIP_DEFLATED) as z:
        for name, path in entries:
            z.write(path, name.as_posix())


def import_files(source, folder, game, verify, progress=None):
    folder.parent.mkdir(parents=True, exist_ok=True)
    if source.is_relative_to(folder) or folder.is_relative_to(source):
        raise ValueError("Choose a separate source")
    if game and folder.exists() and any(plain(folder).iterdir()):
        raise ValueError("A game is already installed. Use a separate checkout for another copy.")
    with tempfile.TemporaryDirectory(dir=folder.parent) as tmp:
        stage = Path(tmp) / "incoming"
        stage.mkdir()
        if source.is_dir() and game:
            entries = validate(source, game, verify)
            for index, (name, path) in enumerate(entries, 1):
                target = stage / name
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(path, target)
                if progress:
                    progress(index, len(entries))
        else:
            unpack(plain(source), stage, game, progress)
        validate(stage, game, verify)
        previous = None
        if folder.exists():
            plain(folder)
            if game and any(folder.iterdir()):
                raise ValueError("A game is already installed. Use a separate checkout for another copy.")
            backups = folder.parent / "backups"
            backups.mkdir(exist_ok=True)
            plain(backups)
            previous = backups / ("before-import-" + os.urandom(8).hex())
            folder.rename(previous)
        try:
            stage.rename(folder)
        except OSError:
            if previous:
                previous.rename(folder)
            raise
        if previous:
            print("Previous directory backed up:", previous)


def report(profile, target, revision):
    """Never include raw logs, input values, device identifiers, paths or save data."""
    result = {"schema": 1, "runtime": revision, "platform": os.sys.platform}
    log = profile / "launcher-game.log"
    if log.exists():
        with log.open(encoding="utf8", errors="replace") as stream:
            for line in stream:
                for field, pattern in (
                    ("present", r"^\[vulkan\] TV present mode (fifo|mailbox|immediate)\b"),
                    ("compiler", r"^\[async\] runtime compiler: (background|synchronous)\b"),
                    ("pacing", r"^\[input\] frame pacing: (before|after) submit"),
                    ("last_frame", r"^\[gx2\] frame ([0-9]{1,12}),"),
                    ("exit_code", r"^\[launcher\] exit (-?[0-9]{1,12})$"),
                ):
                    match = re.match(pattern, line)
                    if match:
                        result[field] = match[1]
                if re.search(r"fatal|exception|crash|device lost", line, re.I):
                    result["error_lines"] = result.get("error_lines", 0) + 1
    frames = sorted((profile / "performance").glob("frames-*.csv"))
    if frames:
        count = slow = peak = 0
        with frames[-1].open(encoding="utf8", errors="replace") as stream:
            for row in csv.DictReader(stream):
                value = row.get("interval_us", "")
                if value and re.fullmatch(r"[0-9]{1,12}", value):
                    count += 1
                    slow += int(value) >= 40000
                    peak = max(peak, int(value))
        result.update(frames=count, slow_frames=slow, slowest_us=peak)
    with output(target) as stage:
        stage.write_text(json.dumps(result, indent=2) + "\n", encoding="utf8")



def read_report(source):
    """Read an exported report as data, without changing the current profile."""
    if source.stat().st_size > 16384:
        raise ValueError("Report too large")
    data = json.loads(source.read_text(encoding="utf8"))
    if not isinstance(data, dict) or data.get("schema") != 1:
        raise ValueError("Unsupported report")
    fields = {
        "platform": r"win32|darwin|linux",
        "runtime": r"[0-9a-f]{40}",
        "present": r"fifo|mailbox|immediate",
        "compiler": r"background|synchronous",
        "pacing": r"before|after",
        "last_frame": r"[0-9]{1,12}",
        "exit_code": r"-?[0-9]{1,12}",
    }
    if not {"runtime", "platform"} <= data.keys():
        raise ValueError("Incomplete report")
    for field, value in data.items():
        if field in fields and isinstance(value, str) and re.fullmatch(fields[field], value):
            continue
        if field in {"schema", "error_lines", "frames", "slow_frames", "slowest_us"}:
            if type(value) is int and 0 <= value < 10**12:
                continue
        raise ValueError("Invalid report field")
    return data