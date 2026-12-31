<img src="launcher/yarn.png" width="96" alt="Green yarn ball with orange spines">

# Woolly World Recompiled · Desktop

**v0.1.0-alpha · Experimental** · [Download source ZIP](https://github.com/qiao272268/woolly-world-recompiled/archive/refs/tags/v0.1.0-alpha.zip) · [FAQ](docs/FAQ.md) · [Offline setup](docs/TROUBLESHOOTING.md) · [Roadmap](ROADMAP.md)

> **Unofficial, source-only tools.** This project is independent of Nintendo and Good-Feel and has no sponsorship or endorsement from them. The game, assets and trademarks belong to their respective owners. Bring your own legally obtained, extracted Japanese Wii U v32 copy. Keep games, keys, translations and generated code private.

[简体中文](README.zh-CN.md) · [Build guide](docs/BUILD.md) · [Report a bug](.github/ISSUE_TEMPLATE/bug_report.yml) · [License](LICENSE)

An experimental desktop port of the Wii U game *Yoshi’s Woolly World*. This project builds on [cat99sky/woolly-world-recompiled](https://github.com/cat99sky/woolly-world-recompiled). It provides a Windows launcher, local game import and save backups, keyboard and controller settings, background graphics compilation, lower-latency frame pacing and privacy-filtered reports.

## Windows x64 quick start

1. Install [PowerShell 7](https://github.com/PowerShell/PowerShell/releases), [Git 2.37+](https://git-scm.com/downloads/win) and [Python 3.11+](https://www.python.org/downloads/windows/) with pip on PATH. Use a graphics driver with Vulkan support.
2. Clone the repository or extract the source ZIP into a short writable path such as `C:\dev\woolly`. Double-click **Start.cmd** or run `./bootstrap.ps1` in PowerShell 7. The first setup downloads build tools and installs pinned CMake and Ninja locally.
3. Select **Import folder** and choose the directory containing `code/pj023.rpx` and `content/`. Keep at least 4 GiB free beyond the local game copy and toolchain. Large builds may need more. The launcher translates and compiles the game locally, then enables **Play**. A personal ZIP with the same layout also works.

Open **Start.cmd** again to return to the launcher. Controller detection starts after the first build. If compilation stops after import, select **Rebuild** and check `player/transfer.log` inside `%LOCALAPPDATA%\WoollyWorldRecompiled`. [Back up your saves](docs/SAVE_DATA.md) before cleaning a previous installation. Run `python dependencies.py doctor` to diagnose downloads or verify a personal offline folder.

**Linux x86-64 / macOS Apple Silicon** · Follow the [dependency instructions](docs/BUILD.md) and use the CLI. macOS is experimental and requires MoltenVK.

```sh
python3 desktop.py import-game "/path/to/extracted-game"
python3 desktop.py play
```

The import command also accepts a local ZIP backup. The folder or ZIP root must contain `code/pj023.rpx` and `content/`. The supported RPX SHA-256 is `b403574f845cb3375444dbd10a3d6c16bf2e916a36079ef803cfe981caaf0005`. Only this executable and content files are copied. Use an extracted directory for the first import. The project does not process encrypted packages, disc images or other regional releases.

## Controls and language

Set **Launcher language** and **Game language** independently on Home or Languages. The launcher switches instantly between English, Japanese and Simplified Chinese. The next game launch uses the selected text. New profiles default to English. JP v32 contains ten full regional text sets across seven languages. Portuguese and Russian have only 22 populated entries each and use English elsewhere. Audio stays the same.

Use **Languages → Import folder** or **Import ZIP** to add a translation. Simplified Chinese game text requires a separate pack. Switching languages does not require rebuilding. See [available languages and translation pack formats](docs/LANGUAGES.md).

Choose **Key bindings** to assign any of the 25 actions. Defaults include K or Space for A, J for B, WASD for movement, Enter for + and Tab for −. Choose Switch Pro for Nintendo button positions or Xbox / PlayStation for bottom-button confirmation. SDL3 is configured to combine a left and right Joy-Con when supported. Automatic selection combines all controllers for player one. Use the live test to check device input. See [controls and backups](docs/DESKTOP.md) for CLI bindings and file operations.

## Compatibility

Only the Japanese Wii U v32 build is supported. The target is 60 Hz. Build checks with placeholders cannot verify gameplay.

| Platform | What has been tested |
| --- | --- |
| Windows x64 | Native build, three launcher languages, Switch Pro detection, save slots and reload. Stage 1-1 cleared and 1-2 entered in local testing. |
| Linux x86-64 | Reached save selection under WSL2 using Mesa software rendering. Native GPU performance untested. |
| macOS Apple Silicon | Experimental MoltenVK path. Gameplay unverified. |

Full completion and independent two-player control are unverified. Auto mode combines inputs for player one. Translation reports six unrecognized instructions (`op=0`), with unknown impact later in the game. First-time shader compilation can delay or skip effects. Choose **Complete** to wait instead. [Known limitations](docs/COMPATIBILITY.md)

## Bug reports and source

Export a report from Home, or run `python desktop.py export-log report.json`. Review it before attaching it to an issue. Include the platform, controller, level, reproduction steps and whether the problem repeats. Keep raw logs, saves, game files, screenshots and translations private. [Contributing](CONTRIBUTING.md)

The project source uses [MPL 2.0](LICENSE). See [credits](NOTICE.md), [third-party notices](THIRD_PARTY_NOTICES.md), [security reporting](SECURITY.md) and the [runtime build reference](runtime-patches/README.md).
