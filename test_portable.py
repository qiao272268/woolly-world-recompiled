# SPDX-License-Identifier: MPL-2.0
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import zipfile

import desktop
import portable
import yww


class TransferTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.save = self.root / "save"
        self.archive = self.root / "data.zip"

    def test_save_restore_and_backup(self):
        file = self.save / "common/savedata.dat"
        file.parent.mkdir(parents=True)
        file.write_bytes(b"old")
        portable.export_save(self.save, self.archive)
        file.write_bytes(b"new")
        portable.import_files(self.archive, self.save, False, yww.verify)
        self.assertEqual(file.read_bytes(), b"old")
        backup, = (self.root / "backups").rglob("savedata.dat")
        self.assertEqual(backup.read_bytes(), b"new")
        with self.assertRaises(FileExistsError):
            portable.export_save(self.save, self.archive)

    def test_invalid_zip_keeps_progress(self):
        self.save.mkdir()
        progress = self.save / "savedata.dat"
        progress.write_bytes(b"original")
        for name in ("../savedata.dat", "C:/savedata.dat", "a\\savedata.dat",
                     "CON/savedata.dat", "other/secret", "other/savedata.dat", "a/../savedata.dat"):
            with zipfile.ZipFile(self.archive, "w") as z:
                z.writestr(name, b"bad")
            with self.assertRaises(ValueError):
                portable.import_files(self.archive, self.save, False, yww.verify)
            self.assertEqual(progress.read_bytes(), b"original")

    def test_game_import_only(self):
        source = self.root / "source"
        (source / "code").mkdir(parents=True)
        (source / "content").mkdir()
        (source / "code/pj023.rpx").write_bytes(b"placeholder")
        (source / "content/data").write_bytes(b"test")
        (source / "private.txt").write_text("secret")
        game = self.root / "game"
        with self.assertRaises(ValueError):
            portable.import_files(source, game, True, yww.verify)
        self.assertFalse(game.exists())
        with patch.object(yww, "verify"):
            portable.import_files(source, game, True, yww.verify)
            self.assertFalse((game / "private.txt").exists())
            with self.assertRaises(ValueError):
                portable.export_save(game, self.archive)
            self.assertFalse(self.archive.exists())
            with zipfile.ZipFile(self.archive, "w") as z:
                z.writestr("code/pj023.rpx", b"placeholder")
                z.writestr("content/data", b"test")
            portable.import_files(self.archive, self.root / "restored", True, yww.verify)
            self.assertEqual((self.root / "restored/content/data").read_bytes(), b"test")
            self.assertFalse((self.root / "restored/private.txt").exists())
            with self.assertRaises(ValueError):
                portable.import_files(source, game, True, yww.verify)

    def test_missing_resources_and_retry(self):
        source = self.root / "source"
        (source / "code").mkdir(parents=True)
        (source / "code/pj023.rpx").write_bytes(b"fixture")
        content = source / "content"
        content.mkdir()
        (content / "test").touch()
        target = self.root / "assets"
        with patch.object(yww, "verify"):
            with self.assertRaisesRegex(ValueError, "merino.msbt"):
                portable.import_files(source, target, True, desktop.verify_install)
            self.assertFalse(target.exists())
            for name in ("message/JP_Japanese/merino.msbt", "font/JP/Font01.bffnt",
                         "env/boot_game.gfa", "locale/JP_Japanese/env/title.gfa"):
                file = content / name
                file.parent.mkdir(parents=True, exist_ok=True)
                file.write_bytes(b"test")
            counts = []
            portable.import_files(source, target, True, desktop.verify_install,
                                  lambda done, total: counts.append((done, total)))
            self.assertEqual(counts[-1], (6, 6))
            self.assertTrue((target / "code/pj023.rpx").exists())
            with self.assertRaisesRegex(ValueError, "already installed"):
                portable.import_files(source, target, True, desktop.verify_install)

    def test_report_allowlist(self):
        (self.root / "launcher-game.log").write_text(
            "[input] SDL gamepad: PrivateDevice\n[error] C:/Users/PrivateName\n"
            "[vulkan] TV present mode immediate (PrivateName)\n[launcher] exit 0\n")
        (self.root / "performance").mkdir()
        (self.root / "performance/frames-test.csv").write_text(
            "interval_us,device\n12345,PrivateName\n50000,PrivateDevice\n")
        report = self.root / "report.json"
        portable.report(self.root, report, yww.RUNTIME_TREE)
        self.assertNotIn("Private", report.read_text())
        result = portable.read_report(report)
        report.write_text(json.dumps(dict(result, private="secret")))
        with self.assertRaises(ValueError):
            portable.read_report(report)
        self.assertEqual((result["slow_frames"], result["present"]), (1, "immediate"))
