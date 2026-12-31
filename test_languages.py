# SPDX-License-Identifier: MPL-2.0
"""No game data required. Build small MSBT fixtures in memory."""
import json
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch
import zipfile

import languages as lang


def msbt(pairs):
    data = bytearray(b"MsgStdBn\xfe\xff\0\0\1\3\0\2" + bytes(16))
    labels = bytearray(struct.pack(">III", 1, len(pairs), 12))
    text = bytearray(struct.pack(">I", len(pairs)))
    body = bytearray()
    for i, (key, value) in enumerate(pairs):
        labels.extend(bytes([len(key)]) + key + struct.pack(">I", i))
        text.extend(struct.pack(">I", 4+4*len(pairs)+len(body)))
        body.extend(value.encode("utf-16-be") + b"\0\0")
    for name, block in ((b"LBL1", labels), (b"TXT2", text+body)):
        data.extend(name + struct.pack(">I", len(block)) + bytes(8) + block)
        data.extend(b"\xab" * (-len(data) % 16))
    struct.pack_into(">I", data, 18, len(data))
    return bytes(data)


class LanguageTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.game = self.root / "assets"
        self.src = self.root / "my translation"
        self.rel = lang.message("JP_Japanese")
        self.data = msbt([(b"File", "Test"), (b"Play", "OK")])
        for _, _, locale in lang.NATIVE.values():
            target = self.game / lang.message(locale)
            target.parent.mkdir(parents=True)
            target.write_bytes(self.data)
        self.table = self.src / self.rel
        self.table.parent.mkdir(parents=True)
        self.table.write_bytes(self.data)
        self.meta = dict(id="demo", name="我的翻译", base="jp", version="1")

    def package(self, extra=None):
        path = self.root / "wrapped.zip"
        with zipfile.ZipFile(path, "w") as archive:
            archive.writestr("wrapper/pack.json", json.dumps(self.meta))
            archive.writestr("wrapper/"+self.rel, self.data)
            for name, data in (extra or {}).items():
                archive.writestr(name, data)
        return path

    def test_regions(self):
        for key, (name, number, directory) in lang.NATIVE.items():
            with self.subTest(language=name):
                env = lang.resolve(self.root, self.game, key)
                self.assertEqual(env["WWHD_LANGUAGE"], str(number))
                self.assertEqual(env["WWHD_LANGUAGE_REGION"], directory[:2].lower())
                self.assertNotIn("YWW_LOCALE_DIR", env)
        self.assertEqual(len(lang.catalog(self.root)), 12)

    def test_fallback_matches_names_not_positions(self):
        sparse = msbt([(b"Play", "Игрок 1"), (b"File", ""), (b"unused", "skip")])
        labels, lines, _ = lang.table(lang.merged(self.data, sparse))
        self.assertEqual(len(labels), 2)
        self.assertEqual(lines[labels[b"Play"]].decode("utf-16-be"), "Игрок 1\0")
        self.assertEqual(lines[labels[b"File"]].decode("utf-16-be"), "Test\0")

    def test_folder_content_root_and_archive(self):
        key = lang.install(self.root, self.src / "content")
        self.assertEqual(lang.read_pack(self.root, key)["base"], "jp")
        self.assertTrue(lang.archive(self.root, key).is_dir())
        self.assertEqual(lang.install(self.root, self.package()), "pack-demo")
        entries = lang.catalog(self.root)
        self.assertEqual(entries[-1]["name"], "我的翻译")
        env = lang.resolve(self.root, self.game, "pack-demo")
        self.assertEqual((Path(env["YWW_LOCALE_DIR"]) / self.rel).read_bytes(), self.data)
        with self.assertRaises(ValueError):
            lang.archive(self.root, "jp")
        with self.assertRaises(ValueError):
            lang.archive(self.root, "pack-../assets")
        self.assertTrue(lang.archive(self.root, "pack-demo").exists())
        self.assertEqual(lang.catalog(self.root), entries[:-1])
        self.assertEqual((self.game / self.rel).read_bytes(), self.data)

    def test_updates_keep_backups_and_reject_invalid_data(self):
        key = lang.install(self.root, self.package())
        self.meta["version"] = "2"
        with self.assertRaises(ValueError):
            lang.install(self.root, self.package())
        lang.install(self.root, self.package(), key)
        self.assertEqual(lang.read_pack(self.root, key)["version"], "2")
        previous = next((self.root/"language-packs/.backups").glob("*/pack.json"))
        self.assertEqual(json.loads(previous.read_text("utf-8"))["version"], "1")
        self.data = msbt([(b"File", "Incomplete")])
        with self.assertRaises(ValueError):
            lang.install(self.root, self.package(), key)
        self.assertEqual(lang.read_pack(self.root, key)["version"], "2")

    def test_failed_promotion_rolls_back(self):
        key = lang.install(self.root, self.src)
        rename = Path.rename

        def fail(stage, destination):
            if stage.name == "new":
                raise OSError("simulated failure")
            return rename(stage, destination)

        with patch.object(Path, "rename", fail), self.assertRaises(OSError):
            lang.install(self.root, self.src, key)
        self.assertEqual(lang.read_pack(self.root, key)["name"], self.src.name)

    def test_reject_unsafe_paths_and_invalid_resources(self):
        for name in ("../file", "C:/file", r"wrapper\..\file", "wrapper/content/env/a.gfa",
                     "wrapper/content/font/JP/Font01.bffnt", "wrapper/content/game.exe",
                     "wrapper/content/aux.gfa", "wrapper/content/env/a:stream", "wrapper/CODE.RPX",
                     "wrapper/"+self.rel.upper(), "other/"+self.rel):
            with self.subTest(name=name), self.assertRaises(ValueError):
                lang.install(self.root, self.package({name: b"x"*80}))
        with patch.object(lang, "MAX_TOTAL", 8), self.assertRaises(ValueError):
            lang.install(self.root, self.package())
        self.table.write_bytes(self.data[:-1])
        with self.assertRaises(ValueError):
            lang.install(self.root, self.src)

    def test_manifest_and_base(self):
        for field, value in (("id", "../escape"), ("name", "\n"), ("version", 3),
                             ("base", "unknown"), ("base", "de")):
            with self.subTest(field=field), patch.dict(self.meta, {field:value}), self.assertRaises(ValueError):
                lang.install(self.root, self.package())

    def test_zip_of_content_and_manifestless_update(self):
        with zipfile.ZipFile(self.root/"new-name.zip","w") as archive:
            archive.writestr("message/JP_Japanese/merino.msbt", self.data)
        key = lang.install(self.root, self.src)
        self.assertEqual(lang.install(self.root, self.root/"new-name.zip", key), key)
        self.assertEqual(lang.read_pack(self.root, key)["name"], "new-name")

    def test_zip_link(self):
        info = zipfile.ZipInfo("wrapper/link")
        info.create_system = 3
        info.external_attr = 0o120777 << 16
        with self.assertRaises(ValueError):
            lang.install(self.root, self.package({info: b"../assets"}))
