# SPDX-License-Identifier: MPL-2.0
"""Reject private data in the public source tree without logging its contents."""
import argparse
import hashlib
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
# Keep independent of .gitignore so a forced add or an ignore change cannot bypass it.
PUBLIC = set("""
profiles.py dependencies.py test_setup.py SECURITY.md THIRD_PARTY_NOTICES.md CODE_OF_CONDUCT.md ROADMAP.md docs/SAVE_DATA.md docs/FAQ.md docs/TROUBLESHOOTING.md .github/PULL_REQUEST_TEMPLATE.md .github/dependabot.yml
.gitattributes .gitignore .github/ISSUE_TEMPLATE/bug_report.yml .github/workflows/ci.yml
CONTRIBUTING.md LICENSE NOTICE.md README.md README.zh-CN.md Start.cmd bootstrap.ps1
check_pacing.py check_release.py desktop.py languages.py portable.py yww.py
test_languages.py test_portable.py test_release.py test_yww.py
docs/BUILD.md docs/COMPATIBILITY.md docs/DESKTOP.md docs/LANGUAGES.md
launcher/English.txt launcher/Japanese.txt launcher/Language.cs launcher/LanguagePacks.cs
launcher/Pads.cs launcher/Player.cs launcher/Style.xaml launcher/Transfer.cs launcher/Window.cs
launcher/build.ps1 runtime-patches/README.md
""".split())
PATCH = re.compile(r"runtime-patches/[0-9]{2}-[a-z0-9-]+\.patch")
TARGET = re.compile(r"(?:CMakeLists\.txt|CREDITS\.md|docs/yww-vulkan-regression\.md|"
                    r"runtime/(?:src|tools|third_party/cemu)/[\w./-]+\.(?:h|hpp|cpp|inc))")
PRIVATE = re.compile(
    r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----|(?:gh[pousr]_|github_pat_)[\w]{24,}|"
    r"(?i:\b(?:common[_ -]?key|title[_ -]?key|disc[_ -]?key|api[_ -]?key|password|token|secret)"
    r"""\s*['"]?\s*[:=]\s*['"]?[\w+/.-]{12,})|"""
    r"(?i:(?<![0-9a-f])[0-9a-f]{32}(?![0-9a-f]))|"
    r"(?m:^GIT binary patch|^Binary files .* differ$|^version https://git-lfs\.github\.com/spec/)|"
    r"[A-Za-z0-9+/]{200,}|(?:\\x[0-9a-fA-F]{2}){32,}|"
    r"(?:0x[0-9a-fA-F]{2},\s*){32,}"
)
LIMIT = 512 * 1024


def inspect(name, data):
    if name == "launcher/yarn.png":
        if hashlib.sha256(data).hexdigest() != "e050ff625a158b3e1a2c6b8b36c65f09ab507a04cf84ca7fc2fcb0cbad73633c":
            raise ValueError("unreviewed launcher icon")
        return
    patch = PATCH.fullmatch(name)
    if name not in PUBLIC and not patch:
        raise ValueError("path outside the public source list")
    if len(data) > LIMIT or b"\0" in data:
        raise ValueError("binary or oversized file")
    try:
        text = data.decode("utf-8")
    except UnicodeError:
        raise ValueError("expected UTF-8 text") from None
    if PRIVATE.search(text):
        raise ValueError("possible key, binary patch or encoded payload")
    if patch:
        changes = re.findall(r"^diff --git (.*)$", text, re.M)
        if not changes:
            raise ValueError("expected a Git source diff")
        for change in changes:
            pair = change.split()
            if len(pair) != 2 or not pair[0].startswith("a/") or pair[1] != "b/" + pair[0][2:]:
                raise ValueError("unexpected patch paths")
            target = pair[0][2:]
            if ".." in target or not TARGET.fullmatch(target):
                raise ValueError("patch targets a non-source file")
        for line in text.splitlines():
            if line.startswith(("--- ", "+++ ")) and line[4:] != "/dev/null":
                if line[4:6] not in ("a/", "b/") or not TARGET.fullmatch(line[6:]) or ".." in line:
                    raise ValueError("unexpected patch header")


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def check_history():
    checked = set()
    revisions = git("rev-list", "HEAD").decode().splitlines()
    for rev in revisions:
        for item in git("ls-tree", "-rzl", rev).split(b"\0")[:-1]:
            meta, raw = item.split(b"\t", 1)
            mode, kind, oid, size = meta.split()
            if (raw, oid, mode) in checked:
                continue
            name = raw.decode("utf-8", errors="replace")
            if mode not in (b"100644", b"100755") or kind != b"blob" or int(size) > LIMIT:
                raise ValueError(f"{rev[:10]} {name!r}: invalid mode or size")
            try:
                inspect(name, git("cat-file", "blob", oid.decode()))
            except ValueError as exc:
                raise ValueError(f"{rev[:10]} {name!r}: {exc}") from None
            checked.add((raw, oid, mode))
    print(f"Checked {len(revisions)} commits and {len(checked)} file versions.")


def check_worktree():
    names = git("ls-files", "-z", "--cached", "--others", "--exclude-standard").split(b"\0")[:-1]
    for raw in names:
        name = raw.decode("utf-8", errors="replace")
        path = ROOT / name
        if path.is_symlink() or not path.is_file() or path.stat().st_size > LIMIT:
            raise ValueError(f"{name!r}: expected a small regular file")
        try:
            inspect(name, path.read_bytes())
        except ValueError as exc:
            raise ValueError(f"{name!r}: {exc}") from None
    print(f"Checked {len(names)} working files.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--history", action="store_true", help="also scan all commits reachable from HEAD")
    args = parser.parse_args()
    try:
        check_worktree()
        if args.history:
            check_history()
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        sys.exit(f"Release check failed: {error}")
