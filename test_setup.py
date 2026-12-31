# SPDX-License-Identifier: MPL-2.0
import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

import check_release
import dependencies as deps
import profiles


class SetupTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.old = self.root / ".build/jp-v32"
        self.new = self.root / "profile"
        self.enterContext(patch.object(os, "environ", dict(os.environ, YWW_DATA_DIR=str(self.new), YWW_OFFLINE_DIR="")))
        self.enterContext(patch.object(deps, "WORK", self.root / ".build"))
        self.file = self.root / "archive"
        self.entry = ("https://example.invalid/archive", hashlib.sha256(b"test").hexdigest())

    def test_migrate_once(self):
        for folder in ("player/save", "language-packs", "zh-CN"):
            source = self.old / folder / "sample"
            source.parent.mkdir(parents=True)
            source.write_bytes(b"original")
        self.assertEqual(profiles.initialize(self.root, self.old), self.new)
        for folder in ("player/save", "language-packs", "zh-CN"):
            self.assertEqual((self.new / folder / "sample").read_bytes(), b"original")
        target = self.new / "player/save/sample"
        target.write_bytes(b"changed")
        profiles.initialize(self.root, self.old)
        self.assertEqual(target.read_bytes(), b"changed")
        self.assertEqual((self.old / "player/save/sample").read_bytes(), b"original")

    def test_existing_player_is_never_merged(self):
        (self.old / "player").mkdir(parents=True)
        (self.old / "player/old").touch()
        (self.new / "player").mkdir(parents=True)
        profiles.initialize(self.root, self.old)
        self.assertFalse((self.new / "player/old").exists())

    def test_portable_and_custom_paths(self):
        (self.root / "portable.txt").touch()
        self.assertEqual(profiles.location(self.root), self.new)
        os.environ.pop("YWW_DATA_DIR")
        self.assertEqual(profiles.location(self.root), self.root / "userdata")
        for bad in ("relative", str(self.old), str(self.root)):
            os.environ["YWW_DATA_DIR"] = bad
            with self.assertRaises(ValueError):
                profiles.location(self.root)

    def test_isolated_launcher_profile(self):
        result = subprocess.check_output(
            [sys.executable, "-I", "-X", "utf8", str(deps.ROOT / "languages.py"), "bridge"],
            input=json.dumps(dict(root=str(self.old), action="profile")).encode(), env=os.environ)
        self.assertEqual(Path(json.loads(result)), self.new)

    def response(self, body, status=200):
        stream = io.BytesIO(body)
        stream.status = status
        stream.headers = {"Content-Length": str(len(body)), "Content-Range": "bytes 2-3/4"}
        return stream

    def test_resume_and_no_range_fallback(self):
        for response in (self.response(b"st", 206), self.response(b"test")):
            self.file.with_suffix(".part").write_bytes(b"te")
            with patch("urllib.request.urlopen", return_value=response) as get:
                deps.transfer(self.entry[0], self.file, self.entry[1])
                self.assertEqual(get.call_args.args[0].get_header("Range"), "bytes=2-")
            self.assertEqual(self.file.read_bytes(), b"test")

    def test_retry_then_success(self):
        with patch("time.sleep"), patch("urllib.request.urlopen", side_effect=[
                OSError(), self.response(b"wrong"), self.response(b"test")]) as get:
            self.assertEqual(deps.obtain(self.entry, self.root).read_bytes(), b"test")
            self.assertEqual(get.call_count, 3)

    def test_offline_never_falls_back(self):
        os.environ["YWW_OFFLINE_DIR"] = str(self.root)
        with patch("urllib.request.urlopen") as get:
            self.file.write_bytes(b"wrong")
            with self.assertRaisesRegex(ValueError, "offline"):
                deps.obtain(self.entry)
            with zipfile.ZipFile(self.root / "runtime.zip", "w") as z:
                z.writestr("other", b"test")
            with self.assertRaisesRegex(ValueError, "offline"):
                deps.offline_runtime()
            get.assert_not_called()

    def test_disk_check(self):
        with self.assertRaisesRegex(ValueError, "disk"):
            deps.space(self.old, 2**80)

    def test_reviewed_icon_only(self):
        check_release.inspect("launcher/yarn.png", (deps.ROOT / "launcher/yarn.png").read_bytes())
        with self.assertRaises(ValueError):
            check_release.inspect("launcher/yarn.png", b"replacement")
