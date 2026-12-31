# Game languages and translation packs

[简体中文说明](#简体中文说明)

On Windows, use **Home** or **Languages** to set the launcher and game separately. English, Japanese and Simplified Chinese are available for the launcher. The game reads the selected text when it starts. The selection does not replace audio, change save slots or require recompilation. Old profiles use their former language for both choices when available. A new profile uses English.

Pack paths are relative to [user data / 玩家数据目录](SAVE_DATA.md). 语言包和备份路径均相对于玩家数据目录。

Keep Python 3.11 or later available. Launch the Windows app with `python desktop.py launcher` to use the same interpreter for the translation helper. When launching the EXE directly, keep `languages.py` and `profiles.py` beside it and `python.exe` on PATH.

## JP v32 resources

| ID for `--language` | Game text | Resource directory |
| --- | --- | --- |
| `en` | English (US) | US_English |
| `en-gb` | English (Europe) | EU_English |
| `jp` | 日本語 | JP_Japanese |
| `fr` | Français (Europe) | EU_French |
| `fr-ca` | Français (Canada) | US_French |
| `de` | Deutsch | EU_German |
| `it` | Italiano | EU_Italian |
| `es` | Español (España) | EU_Spanish |
| `es-419` | Español (Latinoamérica) | US_Spanish |
| `nl` | Nederlands | EU_Dutch |
| `pt` | Português, partial | EU_Portuguese |
| `ru` | Русский, partial | EU_Russian |

The ten complete tables have 913 entries each. Portuguese and Russian each have 22 non-empty entries. The helper matches those by label onto European English text and builds a local cache. The Russian option also extends a local copy of the USEU font with the eight Cyrillic letters needed by these entries. Artwork and remaining text use European English. This does not provide a full translation or a general Cyrillic font.

## Manage translation packs

1. Exit the game. Open **Languages → Import folder** or **Import ZIP**. Choose a trusted JP v32 translation. Review its name, base language and resource counts. Confirm to install it and select it for the next launch.
2. Switch back to any original game language to disable the overlay. The original files remain untouched.
3. Use **Update** to replace a pack from a folder or ZIP. A manifest must use the same ID. **Remove** moves an installed pack to a local backup. Removing the selected pack switches game text to English.
4. To recover a previous version, import its folder from `language-packs/.backups/`. Refresh the list after changing packs outside the launcher. The optional `zh-CN/content/` directory is read-only. Import a copy to manage it here.

The CLI uses the same helper on all platforms. Run from the project root after importing the game. Replace the example paths and IDs with yours. The CLI defaults to English independently of the launcher's saved preferences.

```sh
python languages.py list
python languages.py inspect "translation.zip"
python languages.py install "translation.zip"
python desktop.py play --language pack-example
python languages.py install "updated-folder" --replace pack-example
python languages.py remove pack-example
python desktop.py play --language nl
```

Use `--language zh` for the local `zh-CN` directory. Use the ID printed at install time for any managed pack.

## Pack layout

A folder or ZIP may include a wrapper directory. A text-only translation can use the base game's fonts and graphics if they support the translated characters. Include compatible fonts for other scripts. Keep file names and capitalization identical to the original game.

```text
my-translation/
  pack.json
  content/
    message/JP_Japanese/merino.msbt
    font/JP/Font01.bffnt
    locale/JP_Japanese/env/title.gfa
```

Example optional `pack.json`, saved as UTF-8 beside `content`.

```json
{
  "id": "example",
  "name": "Example translation",
  "version": "1.0",
  "base": "jp"
}
```

Use an ID of 1–48 lowercase ASCII letters, digits, underscores and hyphens, starting with a letter or digit. Use one of the ten complete IDs for `base`. Supply the corresponding full `merino.msbt`. Without a manifest the helper uses the source name for identification, prefers JP_Japanese when present and otherwise takes the first matching full locale in the table. Use **Update** when a manifest-free archive changes name.

The importer checks paths, basic resource formats, message labels against an installed game and size limits. Only message tables, BFFNT fonts and GFA files under env or locale are installed. ZIPs must be unencrypted and contain no links. Limits are 2,048 entries, 64 MiB per file and 256 MiB total. These checks cannot guarantee translation quality, glyph coverage or the integrity of every asset. Keep personal translations, caches, backups and game data out of the source repository.

## 简体中文说明

- 「启动器语言」控制界面，修改后立即生效。「游戏语言」控制下次启动的游戏文字。上表列出命令行参数及对应资源目录。葡萄牙语和俄语各仅有 22 条非空文本，其他文字及界面沿用欧版英语。
- 退出游戏，在「语言与翻译」中导入文件夹或 ZIP。选中含有 `content` 的目录，或直接选中 `content`。核对基础语言和资源数量后确认。没有独立字体或界面图片时会沿用基础语言的资源。请仅使用可信且适配日版 v32 的翻译。
- 选择原版语言即可停用翻译。点击「更新」替换语言包。点击「删除」会移除已安装版本并保留备份。要还原，重新导入 `language-packs/.backups/` 内对应的备份文件夹。
- 本地 `zh-CN` 目录以只读方式加载。要通过启动器管理翻译，可将其导入为独立副本。仓库不附带汉化文件。
- 制作语言包可参考上面的目录及 `pack.json` 示例。清单可省略。多地区翻译建议写明基础语言，替换同一个语言包时请沿用其 ID。启动器依赖 Python 3.11 及以上版本，双击运行时请保留同目录的 `languages.py` 和 `profiles.py`。
