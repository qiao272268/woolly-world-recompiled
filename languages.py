# SPDX-License-Identifier: MPL-2.0
"""JP v32 game languages and local, read-only translation overlays."""
import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import struct
import sys
import tempfile
import uuid
import zipfile

# id -> display name, console language, resource directory
NATIVE = {
    "en": ("English (US)", 1, "US_English"),
    "en-gb": ("English (Europe)", 1, "EU_English"),
    "jp": ("日本語", 0, "JP_Japanese"),
    "fr": ("Français (Europe)", 2, "EU_French"),
    "fr-ca": ("Français (Canada)", 2, "US_French"),
    "de": ("Deutsch", 3, "EU_German"),
    "it": ("Italiano", 4, "EU_Italian"),
    "es": ("Español (España)", 5, "EU_Spanish"),
    "es-419": ("Español (Latinoamérica)", 5, "US_Spanish"),
    "nl": ("Nederlands", 8, "EU_Dutch"),
}
PARTIAL = {"pt": ("Português", "EU_Portuguese"), "ru": ("Русский", "EU_Russian")}
PACK_ID = re.compile(r"[a-z0-9][a-z0-9_-]{0,47}")
MAX_FILE = 64 << 20
MAX_TOTAL = 256 << 20
MAX_ENTRIES = 2048


def message(locale):
    return f"content/message/{locale}/merino.msbt"


def table(data):
    """Read Wii U big-endian MSBT labels and raw UTF-16 records, including control codes."""
    def u(pos):
        return struct.unpack_from(">I", data, pos)[0]

    def check(ok):
        if not ok:
            raise ValueError("Invalid MSBT message table")

    check(len(data) >= 48 and data[:10] == b"MsgStdBn\xfe\xff" and data[12] == 1
          and u(18) == len(data))
    sections = {}
    pos = 32
    while pos < len(data):
        check(pos + 16 <= len(data))
        end = pos + 16 + u(pos + 4)
        check(end <= len(data) and data[pos:pos+4] not in sections)
        sections[data[pos:pos+4]] = (pos + 16, end)
        pos = (end + 15) & ~15
    check(len(sections) == int.from_bytes(data[14:16], "big") and
          b"LBL1" in sections and b"TXT2" in sections)
    text, end = sections[b"TXT2"]
    check(text + 4 <= end and 0 < u(text) <= 10000 and text + 4 + 4*u(text) <= end)
    offsets = [text + u(text + 4 + 4*i) for i in range(u(text))] + [end]
    check(offsets[0] == text + 4 + 4*u(text))
    strings = []
    for a, b in zip(offsets, offsets[1:]):
        check(a < b <= end and (b-a) % 2 == 0 and data[b-2:b] == b"\0\0")
        strings.append(data[a:b])
    start, limit = sections[b"LBL1"]
    check(start + 4 <= limit and 0 < u(start) <= 4096 and start + 4 + 8*u(start) <= limit)
    labels = {}
    for g in range(u(start)):
        group = start + 4 + 8*g
        pos = start + u(group + 4)
        check(u(group) <= len(strings))
        for _ in range(u(group)):
            check(pos < limit and pos + 5 + data[pos] <= limit)
            key = data[pos+1:pos+1+data[pos]]
            pos += 1 + data[pos]
            check(key and key not in labels and u(pos) < len(strings))
            labels[key] = u(pos)
            pos += 4
    check(len(labels) == len(strings))
    return labels, strings, text


def merged(english, sparse):
    # Keep the full English label index, attributes, styles and all missing strings.
    labels, records, start = table(english)
    subset, values, _ = table(sparse)
    if start + int.from_bytes(english[start-12:start-8], "big") + 15 < len(english):
        raise ValueError("Expected TXT2 as the final section")
    for key, i in subset.items():
        if key in labels and values[i] != b"\0\0":
            records[labels[key]] = values[i]
    out = bytearray(english[:start+4])
    offset = 4 + len(records)*4
    for record in records:
        out.extend(struct.pack(">I", offset))
        offset += len(record)
    out.extend(b"".join(records))
    struct.pack_into(">I", out, start-12, offset)
    out.extend(b"\xab" * (-len(out) % 16))
    struct.pack_into(">I", out, 18, len(out))
    return bytes(out)


def regular(path):
    mode = path.lstat()
    if (stat.S_ISLNK(mode.st_mode) or getattr(mode, "st_file_attributes", 0) & 0x400 or
            not (stat.S_ISREG(mode.st_mode) or stat.S_ISDIR(mode.st_mode))):
        raise ValueError(f"Links and special files are not supported: {path.name}")


def directory(parent, name):
    path = parent / name
    path.mkdir(exist_ok=True)
    regular(path)
    return path


def safe_name(name):
    parts = name.replace("\\", "/").rstrip("/").split("/")
    if (len(parts) > 20 or len(name) > 512 or
            any(not part or part.endswith((" ", ".")) or re.search(r'[<>:"|?*\x00-\x1f]', part)
                or re.fullmatch(r"(?i:con|prn|aux|nul|com[0-9¹²³]|lpt[0-9¹²³])(?:\..*)?", part)
                for part in parts)):
        raise ValueError("Invalid archive path")
    return "/".join(parts)


def source_files(source):
    """Yield logical names and openers. Never extract using archive paths directly."""
    regular(source)
    if source.is_dir():
        prefix = "content/" if source.name.lower() == "content" else ""
        for parent, dirs, files in os.walk(source, onerror=raise_error):
            for name in dirs + files:
                regular(Path(parent, name))
            for name in files:
                path = Path(parent, name)
                yield safe_name(prefix + path.relative_to(source).as_posix()), path.stat().st_size, path.open
    else:
        with zipfile.ZipFile(source) as archive:
            if len(archive.infolist()) > MAX_ENTRIES:
                raise ValueError("Too many ZIP entries")
            for item in archive.infolist():
                name = safe_name(item.orig_filename)
                if (stat.S_IFMT(item.external_attr >> 16) not in (0, stat.S_IFREG, stat.S_IFDIR)
                        or item.flag_bits & 1):
                    raise ValueError("Encrypted ZIPs and links are not supported")
                if not item.is_dir():
                    yield name, item.file_size, lambda mode, entry=item: archive.open(entry)


def raise_error(error):
    raise error


def metadata(raw):
    if not isinstance(raw, dict):
        raise ValueError("Invalid pack.json")
    for key, limit in (("id", 48), ("name", 64), ("version", 32), ("base", 12)):
        value = raw.get(key)
        if not isinstance(value, str) or not value.strip() or len(value) > limit or not value.isprintable():
            raise ValueError("Invalid pack.json field: " + key)
    if not PACK_ID.fullmatch(raw["id"]) or raw["base"] not in NATIVE:
        raise ValueError("Invalid pack id or base language")
    return {k: raw[k] for k in ("id", "name", "version", "base")}


def scan(source, replace=""):
    files = {}
    roots = set()
    manifests = {}
    total = 0
    seen = set()
    for index, (name, size, opener) in enumerate(source_files(source)):
        total += size
        if index >= MAX_ENTRIES or size > MAX_FILE or total > MAX_TOTAL:
            raise ValueError("Language pack exceeds size or file limit")
        if name.casefold() in seen:
            raise ValueError("Duplicate archive path")
        seen.add(name.casefold())
        path = PurePosixPath(name)
        if path.name == "pack.json":
            if size > 16384:
                raise ValueError("pack.json is too large")
            with opener("rb") as stream:
                manifests[str(path.parent)] = metadata(json.loads(stream.read().decode("utf-8-sig")))
            continue
        if path.parts[0] in ("message", "font", "env", "locale"):
            path = PurePosixPath("content") / path
        if "content" not in path.parts:
            if path.suffix.lower() in (".exe", ".dll", ".rpx", ".rpl", ".bat", ".ps1", ".cmd", ".py"):
                raise ValueError("A language pack cannot contain programs")
            continue  # readme, meta and other non-content files are never installed
        cut = path.parts.index("content")
        roots.add(str(PurePosixPath(*path.parts[:cut])))
        rel = "/".join(path.parts[cut:])
        allowed = (r"content/(?:message/[A-Za-z_]+/merino\.msbt|font/[\w/-]+\.bffnt"
                   r"|(?:env|locale)/[\w/-]+\.gfa)")
        if not re.fullmatch(allowed, rel, re.ASCII):
            raise ValueError("Unsupported language resource: " + rel)
        with opener("rb") as stream:
            data = stream.read(size + 1)
        if len(data) != size or size < 32:
            raise ValueError("Truncated resource: " + rel)
        if rel.endswith(".msbt"):
            if size > 4 << 20:
                raise ValueError("Message table is too large")
            table(data)
        elif rel.endswith(".bffnt"):
            # Some translations omit up to 31 bytes of trailing font alignment.
            if (data[:6] != b"FFNT\xfe\xff" or data[20:24] != b"FINF" or
                    not 20 <= int.from_bytes(data[12:16], "big") <= size + 31):
                raise ValueError("Invalid font: " + rel)
        elif data[:4] != b"GFAC":
            raise ValueError("Invalid interface archive: " + rel)
        files[rel] = data
    if len(roots) != 1:
        raise ValueError("Expected one content directory")
    root = roots.pop()
    if manifests and set(manifests) != {root}:
        raise ValueError("Place pack.json next to content")
    bases = [k for k, (_, _, loc) in NATIVE.items() if message(loc) in files]
    if not bases:
        raise ValueError("Missing content/message/<locale>/merino.msbt")
    if manifests:
        info = manifests[root]
    else:
        base = "jp" if "jp" in bases else bases[0]
        name = source.parent.name if source.name == "content" else (source.name if source.is_dir() else source.stem)
        identifier = (replace[5:] if replace.startswith("pack-") else
                      "local-" + hashlib.sha256(name.encode()).hexdigest()[:16])
        info = metadata(dict(id=identifier, name=name, version="1", base=base))
    if info["base"] not in bases:
        raise ValueError("No message table for the selected base language")
    return info, files


def install_dir(root, key):
    if not key.startswith("pack-") or not PACK_ID.fullmatch(key[5:]):
        raise ValueError("Invalid managed pack id")
    return directory(root, "language-packs") / key


def read_pack(root, key):
    folder = install_dir(root, key)
    regular(folder)
    manifest = folder / "pack.json"
    regular(manifest)
    info = metadata(json.loads(manifest.read_text("utf-8")))
    if "pack-" + info["id"] != key:
        raise ValueError("Pack id mismatch")
    return info


def catalog(root):
    entries = [dict(key=k, name=name, kind="native", base=k) for k, (name, _, _) in NATIVE.items()]
    entries.extend(dict(key=k, name=name, kind="partial", base="en-gb")
                   for k, (name, _) in PARTIAL.items())
    if (root / "zh-CN" / message("JP_Japanese")).is_file():
        entries.append(dict(key="zh", name="简体中文", kind="legacy", base="jp"))
    if (root / "language-packs").is_dir():
        for folder in sorted(directory(root, "language-packs").glob("pack-*")):
            try:
                info = read_pack(root, folder.name)
                entries.append(dict(key=folder.name, kind="pack", **info))
            except (ValueError, OSError):
                if PACK_ID.fullmatch(folder.name[5:]):
                    entries.append(dict(key=folder.name, name=folder.name, kind="invalid", base=""))
    for entry in entries:
        if entry["base"]:
            entry["locale"] = NATIVE[entry["base"]][2]
    return entries


def describe(source):
    info, files = scan(source)
    counts = {ext: sum(n.endswith(ext) for n in files) for ext in (".msbt", ".bffnt", ".gfa")}
    return dict(info, key="pack-"+info["id"], messages=counts[".msbt"],
                fonts=counts[".bffnt"], graphics=counts[".gfa"])


def install(root, source, replace="", game=None):
    info, files = scan(source, replace)
    key = "pack-" + info["id"]
    original = message(NATIVE[info["base"]][2])
    reference = (game or root / "assets") / original
    if reference.is_file():
        required = table(reference.read_bytes())[0]
        supplied = table(files[original])[0]
        if required.keys() - supplied.keys():
            raise ValueError("Translation is missing JP v32 message labels")
    root.mkdir(parents=True, exist_ok=True)
    dest = install_dir(root, key)
    if replace and replace != key:
        raise ValueError("The selected update has a different pack id")
    if replace and not dest.is_dir():
        raise ValueError("Cannot update a missing pack")
    if dest.exists() and not replace:
        raise ValueError("Pack already installed. Confirm the update first.")
    with tempfile.TemporaryDirectory(dir=dest.parent, prefix=".import-") as temp:
        stage = Path(temp) / "new"
        stage.mkdir()
        for name, data in files.items():
            file = stage / name
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_bytes(data)
        (stage / "pack.json").write_text(json.dumps(info, ensure_ascii=False, indent=2), "utf-8")
        previous = None
        if dest.exists():
            regular(dest)
            previous = archive(root, key)
        try:
            stage.rename(dest)
        except OSError:
            if previous:
                previous.rename(dest)
            raise
    return key


def archive(root, key):
    dest = install_dir(root, key)
    regular(dest)
    if not dest.is_dir():
        raise ValueError("Missing pack directory")
    backup = directory(dest.parent, ".backups") / (key + "." + uuid.uuid4().hex)
    dest.rename(backup)
    return backup


def russian_font(source):
    """Extend the JP v32 USEU font in a local overlay for the 8 Cyrillic letters in the sparse table."""
    data = bytearray(source)
    if (data[:6] != b"FFNT\xfe\xff" or data[0x3c:0x50] != bytes.fromhex(
            "41510141 00100000 003b0008 000f000c 04000400") or
            data[0x102000:0x10200c] != bytes.fromhex("43574448 000001fc 000000a2") or
            data[0x1021fc:0x102200] != b"CMAP" or data[0x1023cc:0x1023d0] != b"CMAP" or
            len(data) != 0x102488):
        raise ValueError("Unexpected JP v32 USEU font layout")

    def index(letter):
        return struct.unpack_from(">H", data, 0x102210 + 2*(ord(letter)-32))[0]

    def pixel(slot, x, y):
        # Bottom-up GX2 R8, 32x16 macrotiles, 256-byte pipe interleave.
        x += slot % 15 * 66
        y = 1023 - (slot//15 * 82 + y)
        off = (x//32 + y//16*32)*64 + (x&7) + ((y&2)<<2) + ((y&1)<<4) + ((y&4)<<3)
        pipe = ((x>>3) ^ (y>>3)) & 1
        bank = (((y>>5)&1) | ((y>>3)&2)) ^ ((x>>3)&3)
        return 8192 + (off&255) + ((off>>8)<<11) + (pipe<<8) + (bank<<9)

    # Three unused cells. Mirror N for И, shorten the ascender of k, and
    # draw a lowercase г with the same two-level edge as the other letters.
    for y in range(82):
        for x in range(66):
            if 1 <= x <= 51:
                data[pixel(163,x,y)] = data[pixel(index("N"),52-x,y)]
            if y >= 25:
                data[pixel(164,x,y)] = data[pixel(index("k"),x,y)]
            values = (1 <= x <= 20 and 25 <= y <= 65) or (1 <= x <= 38 and 25 <= y <= 44)
            ink = (6 <= x <= 15 and 30 <= y <= 60) or (6 <= x <= 33 and 30 <= y <= 39)
            data[pixel(165,x,y)] = 255 if ink else 102 if values else 0

    mapping = {"И":163, "к":164, "г":165}
    mapping.update({letter:index(latin) for letter, latin in zip("МРСор","MPCop")})
    # Extend the existing sorted scan table. Its range already spans all
    # Unicode BMP values, so a subsequent range would never be visited.
    scan = 0x1023cc
    count = struct.unpack_from(">H", data, scan+20)[0]
    entries = dict(struct.iter_unpack(">HH", data[scan+22:scan+22+count*4]))
    entries.update({ord(letter): slot for letter, slot in mapping.items()})
    data[scan+20:] = struct.pack(">H", len(entries))
    for code, slot in sorted(entries.items()):
        data.extend(struct.pack(">HH", code, slot))
    data.extend(b"\0" * (-len(data) % 4))
    struct.pack_into(">I", data, scan+4, len(data)-scan)
    struct.pack_into(">I", data, 0x10200c, len(data)+8)
    data.extend(struct.pack(">4sIHHI", b"CWDH", 28, 163, 165, 0))
    data.extend(bytes([0,51,51, 0,45,44, 0,39,39, 0,0,0]))
    struct.pack_into(">IH", data, 12, len(data), 6)
    return data


def atomic_write(target, data):
    with tempfile.NamedTemporaryFile(dir=target.parent, delete=False) as tmp:
        tmp.write(data)
    try:
        os.replace(tmp.name, target)
    finally:
        Path(tmp.name).unlink(missing_ok=True)


def partial_overlay(root, game, key):
    # These two locales ship mostly empty tables. Keep the EU font and UI
    # paths, and substitute only matching non-empty original strings.
    locale = PARTIAL[key][1]
    english = (game / message("EU_English")).read_bytes()
    sparse = (game / message(locale)).read_bytes()
    data = merged(english, sparse)
    cache = directory(root, "language-cache")
    folder = directory(cache, key)
    target = directory(directory(directory(folder, "content"), "message"), "EU_English") / "merino.msbt"
    atomic_write(target, data)
    if key == "ru":
        fonts = directory(directory(folder / "content", "font"), "USEU")
        font = russian_font((game / "content/font/USEU/Font01.bffnt").read_bytes())
        atomic_write(fonts / "Font01.bffnt", font)
    return folder


def resolve(root, game, key):
    overlay = None
    base = key
    if key == "zh":
        base, overlay = "jp", root / "zh-CN"
        if not (overlay / message("JP_Japanese")).is_file():
            raise ValueError("Missing local Chinese overlay in zh-CN")
    elif key in PARTIAL:
        base, overlay = "en-gb", partial_overlay(root, game, key)
    elif key.startswith("pack-"):
        base = read_pack(root, key)["base"]
        overlay = install_dir(root, key)
        scan(overlay)
    if base not in NATIVE:
        raise ValueError("Unknown game language: " + key)
    _, number, locale = NATIVE[base]
    if base != "jp" and not (game / message(locale)).is_file():
        raise ValueError("Missing " + message(locale))
    env = dict(WWHD_LANGUAGE=str(number), WWHD_LANGUAGE_REGION=locale[:2].lower())
    if overlay:
        env["YWW_LOCALE_DIR"] = str(overlay.resolve())
    return env


def request(root, action, value="", replace="", game=None):
    if action == "list":
        return catalog(root)
    if action == "resolve":
        return resolve(root, game or root/"assets", value)
    if action == "inspect":
        return describe(Path(value))
    if action == "install":
        return install(root, Path(value), replace, game)
    if action == "remove":
        return str(archive(root, value))
    raise ValueError("Unknown action")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path)
    parser.add_argument("action", choices=("list", "resolve", "inspect", "install", "remove", "bridge"))
    parser.add_argument("value", nargs="?", default="")
    parser.add_argument("--replace", default="")
    args = parser.parse_args()
    try:
        if args.action == "bridge":
            payload = json.loads(sys.stdin.buffer.read().decode("utf-8-sig"))
            legacy = Path(payload["root"])
            if payload["action"] == "profile":
                # The launcher uses -I. Import only from its own script directory.
                sys.path.append(str(Path(__file__).resolve().parent))
                import profiles
                result = str(profiles.initialize(legacy.parent.parent, legacy))
            else:
                result = request(Path(payload.get("data") or legacy), payload["action"], payload["value"],
                                 payload["replace"], legacy / "assets")
        elif args.root:
            result = request(args.root, args.action, args.value, args.replace)
        else:
            import profiles
            project = Path(__file__).resolve().parent
            legacy = project / ".build/jp-v32"
            result = request(profiles.initialize(project, legacy), args.action, args.value, args.replace,
                             legacy / "assets")
        print(json.dumps(result, ensure_ascii=args.action == "bridge", indent=2))
    except (ValueError, OSError, zipfile.BadZipFile, NotImplementedError, EOFError, struct.error) as error:
        print(str(error), file=sys.stderr)
        sys.exit(1)
