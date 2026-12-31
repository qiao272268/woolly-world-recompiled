# Contributing

Submit a focused change with a description of the behavior, operating system and checks run. Use the [stub build and input tests](docs/BUILD.md) for public CI. Include only material you have the right to contribute under the project license. Preserve copyright and license notices. Runtime patches should be reviewable against the pinned source and replay with `python yww.py check-patches`.

Report problems in text with a reviewed diagnostic JSON. Do not attach game files, generated source, keys, saves, raw logs, translations, screenshots or videos. Avoid machine-specific paths and personal information. For sensitive defects, follow [security reporting](SECURITY.md).

Before committing, run `python check_release.py` in your Git checkout and inspect the staged diff. Before pushing, run `python check_release.py --history`. CI checks every commit reachable from HEAD before builds. A file deleted in a later commit remains in history. CI runs after the push and cannot guarantee all material is safe to publish.

Add new public source paths to both `.gitignore` and the independent allowlist in `check_release.py`. Review patch targets and content manually. Publish only the dedicated source checkout. Never upload a working tree or the .build folder.

## Attribution / 署名

See [upstream sources and licenses](THIRD_PARTY_NOTICES.md). This repository starts with a consolidated source snapshot. Keep prior notices, describe the origin and license of borrowed code, and link the upstream revision. By contributing, you agree to provide your contributions under [MPL 2.0](LICENSE). Run `python -m unittest` with synthetic data and follow our [community standards](CODE_OF_CONDUCT.md).

本仓库以独立快照初始化。请保留上游署名和许可，说明引用代码的来源与版本，仅贡献你有权按 MPL 2.0 提交的内容。提交前检查暂存区、运行单元测试与发布检查。不要上传游戏、密钥、生成代码、翻译包、截图、存档或原始日志。
