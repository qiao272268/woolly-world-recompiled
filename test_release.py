# SPDX-License-Identifier: MPL-2.0
"""Synthetic fixtures only. Never put a real key or game file in these tests."""
import contextlib
import io
import subprocess
import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch

import check_release
import desktop
import yww


class ReleaseTests(unittest.TestCase):
    def test_private_paths_and_encoded_data(self):
        for path in ("assets/code/game.rpx", "launcher/picture.png", "release.zip",
                     "content/file.msbt", "keys.txt", ".build/generated/game.c", "test.exe"):
            with self.subTest(path=path), self.assertRaises(ValueError):
                check_release.inspect(path, b"sample")
        for data in (b"binary\0", b"\xff", b"0" * 32, b"Z" * 220, b"token=" + b"x" * 22,
                     b"version https://git-lfs.github.com/spec/v1", b" " * (check_release.LIMIT + 1)):
            with self.assertRaises(ValueError):
                check_release.inspect("README.md", data)

    def test_patches_only_touch_source(self):
        path = "runtime-patches/98-probe.patch"
        diff = b"diff --git a/runtime/src/sample.cpp b/runtime/src/sample.cpp\n"
        check_release.inspect(path, diff)
        for payload in (b"GIT binary patch\n", b"+++ b/runtime/src/content.bin\n",
                        b"diff --git a/game.rpx b/game.rpx\n", b"--- a/runtime/src/../../private.cpp\n"):
            with self.assertRaises(ValueError):
                check_release.inspect(path, diff + payload)

    def test_deleted_private_file_still_fails_history_check(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(check_release, "ROOT", Path(tmp)):
            def git(*args):
                return check_release.git("-c", "user.name=test", "-c", "user.email=test@example.invalid",
                                         "-c", "commit.gpgsign=false", *args)
            git("init", "-q")
            private = Path(tmp) / "private.zip"
            private.write_bytes(b"temporary")
            git("add", "-f", "private.zip")
            git("commit", "-qm", "fixture")
            private.unlink()
            git("commit", "-qam", "removed")
            with self.assertRaisesRegex(ValueError, "outside"):
                check_release.check_history()

    def test_cli_rejects_game_export(self):
        with patch("sys.argv", ["desktop.py", "export-game", "output.zip"]), \
                contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as error:
            desktop.main()
        self.assertEqual(error.exception.code, 2)

    def test_sparse_runtime_does_not_download_unrelated_blobs(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            upstream = root / "fixture"
            work = root / "work"
            runtime = work / "runtime"

            def git(*args):
                return subprocess.check_output(["git", "-C", str(upstream), *args], text=True).strip()

            upstream.mkdir()
            git("init", "-q")
            git("config", "uploadpack.allowFilter", "true")
            git("config", "uploadpack.allowAnySHA1InWant", "true")
            allowed = ["LICENSE", "runtime/src/example.cpp", "tools/recomp/stubgen.py", "tools/rpx.py"]
            blocked = ["tools/wudextract.py", "tools/wudextract/example.cpp", "tools/installer/example.py",
                       "docs/images/test.png", "cmake/Zstd.cmake", "cmake/SetupGui.cmake"]
            for name in allowed + blocked:
                file = upstream / name
                file.parent.mkdir(parents=True, exist_ok=True)
                file.write_bytes(name.encode())
            git("add", "-f", ".")
            git("-c", "user.name=test", "-c", "user.email=test@example.invalid",
                "-c", "commit.gpgsign=false", "commit", "-qm", "sparse fixture")
            with patch.multiple(yww, REMOTE=upstream.as_uri(), WORK=work, RUNTIME=runtime,
                                REVISION=git("rev-parse", "HEAD"), LOCAL_PATCHES=()):
                yww.fetch_runtime()
                yww.fetch_runtime()
            for name in allowed:
                self.assertEqual((runtime / name).read_bytes(), name.encode())
            missing = subprocess.check_output(["git", "-C", str(runtime), "rev-list", "--objects",
                                               "--missing=print", "HEAD"], text=True).splitlines()
            for name in blocked:
                self.assertFalse((runtime / name).exists())
                self.assertIn("?" + git("rev-parse", "HEAD:" + name), missing)
