#requires -Version 7
# SPDX-License-Identifier: MPL-2.0
param([switch]$CI, [switch]$PrepareOnly, [string]$OfflineDir)
$ErrorActionPreference = 'Stop'
$env:PYTHONUTF8 = '1'
if (-not $IsWindows -or -not [Environment]::Is64BitOperatingSystem) {
    throw 'This launcher needs Windows x64. See docs/BUILD.md for Linux and macOS.'
}
foreach ($program in 'git','python') {
    if (!(Get-Command $program -ErrorAction SilentlyContinue)) {
        throw "Install $program and add it to PATH. 请安装 $program 并加入 PATH 后重新打开终端。详见 docs/BUILD.md。"
    }
}
python -c "import sys; sys.exit(sys.version_info < (3, 11))"
if ($LASTEXITCODE) { throw 'Install Python 3.11+ with pip. 请安装 Python 3.11 或以上版本，勾选 pip 并加入 PATH。' }
$tools = Join-Path $PSScriptRoot '.build/toolchain'
if ($OfflineDir) { $env:YWW_OFFLINE_DIR = (Resolve-Path -LiteralPath $OfflineDir).Path }
python "$PSScriptRoot/dependencies.py" windows
if ($LASTEXITCODE) { throw 'Setup failed / 环境准备失败。请运行 python dependencies.py doctor 检查网络和磁盘。' }
$bin = "$tools/llvm-mingw-20261215-ucrt-x86_64/bin"
$headers = (Get-Content -Raw -LiteralPath "$tools/vulkan-path.txt").Trim()
$env:PATH = "$bin;$tools/pip/cmake/data/bin;$tools/pip/bin;$env:PATH"
$env:VULKAN_SDK = $headers
if ($CI) {
    foreach ($path in "$tools/pip/bin","$tools/pip/cmake/data/bin",$bin) {
        if (Test-Path -LiteralPath $path) { Add-Content -LiteralPath $env:GITHUB_PATH -Value $path }
    }
    Add-Content -LiteralPath $env:GITHUB_ENV -Value "VULKAN_SDK=$headers"
    return
}
Write-Host 'Preparing launcher...'
python "$PSScriptRoot/desktop.py" prepare
if ($LASTEXITCODE) { throw 'Launcher setup failed. 启动器准备失败，请先退出正在运行的启动器。' }
if (!$PrepareOnly) {
    python "$PSScriptRoot/desktop.py" launcher
    if ($LASTEXITCODE) { throw 'Launcher exited with an error.' }
}
