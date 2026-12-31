# Reporting a security issue / 安全反馈

Security fixes target the current main branch. Please [report privately](https://github.com/qiao272268/woolly-world-recompiled/security/advisories/new). Include the version, OS, affected command, expected behavior and a minimal example using dummy files. If private reporting is unavailable, ask for a private channel without disclosing details. Do not attach real archives, logs, game files, keys, personal paths or saves.

安全修复以 main 分支为准。请通过上方链接私下反馈，包含版本、系统、相关操作及模拟数据示例。若入口不可用，请先询问私下联系渠道，避免公开漏洞细节或上传原始文件。普通兼容性问题请使用 Issue。

Only run builds from a source you trust. Use a fresh writable directory, verify offline files with `python dependencies.py doctor`, and keep separate save backups. The release checker is a screening aid. Review the full diff and archive before publishing.
