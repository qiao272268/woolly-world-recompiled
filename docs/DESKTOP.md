# Controls, local transfers and reports

The Windows launcher and desktop CLI use the `player/` folder in the [user data directory](SAVE_DATA.md) for saves, settings and logs. Close the game before transfers. Use a new output filename. The game import only accepts one installation per checkout. It verifies the executable and checks the Japanese message table, font, boot and title resources before installing. These checks cannot detect all missing or damaged assets. The launcher shows file counts and build stages. Check the local transfer log for the specific reason if import fails. If the build fails after importing, run `python desktop.py build` again. A replacement game requires a separate checkout.

| Action | CLI command |
| --- | --- |
| Import and build | `python desktop.py import-game /path/to/folder-or.zip` |
| List game text and [translation packs](LANGUAGES.md) | `python languages.py list` |
| Play in US English | `python desktop.py play --language en` |
| Play in Simplified Chinese with a local overlay | `python desktop.py play --language zh` |
| Play in Japanese | `python desktop.py play --language jp` |
| Export progress | `python desktop.py export-save progress.zip` |
| Import progress | `python desktop.py import-save progress.zip` |
| Export a diagnostic summary | `python desktop.py export-log report.json` |
| Read a report without modifying settings | `python desktop.py import-log report.json` |

Game imports stay local. Only saves can be exported as ZIP files. The ZIP reader checks paths, file count and expanded size, rejects links and encrypted entries, and stages validated files before installation. The save format is a ZIP with `common/savedata.dat`. A previous save is moved into `player/backups` on import. File checks cannot establish whether a save is valid in-game. Keep an independent backup.

## Mapping

Use Key bindings in the launcher. For CLI play, create `player/controls.json` before launching. An example remaps A to P and B to J, with a Nintendo layout. Omitted actions retain defaults.

```json
{
  "keyboard": {"A": ["P"], "B": ["J"], "LeftStickUp": ["W"]},
  "controller": {"A": "B", "B": "A", "X": "Y", "Y": "X"},
  "options": {"stick_deadzone": 0.18, "invert_camera_y": false}
}
```

For Xbox and PlayStation, replace the controller object with `{"A":"A","B":"B","X":"X","Y":"Y"}`. SDL names represent physical button positions. Use `[]` to unbind a key and `null` to unbind a pad action. The runtime reserves N, R, 6, 8, 9, F1–F5, F12, Escape and Command. For the full key list see the pinned runtime's `runtime/src/input_map.cpp`. Paired Joy-Cons require the platform and SDL to expose a combined device. Pair both before starting the launcher.

## Diagnostics

Raw logs live in `player/launcher-game.log`, `player/transfer.log` and `player/performance/`. The JSON export contains only selected runtime settings, frame aggregates and exit information when available. It excludes raw messages, personal paths, device names and buttons. The report reader validates this restricted format and shows the values without applying settings. Review before sharing. For CLI runs, set `YWW_ASYNC_COMPILE=0` to wait for new effects or `YWW_LOW_LATENCY=0` to restore the original frame pacing.
