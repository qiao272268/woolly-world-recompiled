#requires -Version 7
# SPDX-License-Identifier: MPL-2.0
param([Parameter(Mandatory)][string]$Output)
$ErrorActionPreference = 'Stop'
$fw = "$env:windir\Microsoft.NET\Framework64\v4.0.30319"
$refs = @('PresentationFramework','PresentationCore','WindowsBase') | ForEach-Object {"/reference:$fw\WPF\$_.dll"}
Push-Location $PSScriptRoot
try {
    $icon = Join-Path $Output 'yarn.ico'
    $png = [System.IO.File]::ReadAllBytes("$PSScriptRoot/yarn.png")
    $stream = [IO.BinaryWriter]::new([IO.File]::Create($icon))
    try {
        $stream.Write([byte[]](0,0,1,0,1,0,0,0,0,0,1,0,32,0))
        $stream.Write([int]$png.Length)
        $stream.Write([int]22)
        $stream.Write($png)
    } finally { $stream.Dispose() }
    & "$fw\csc.exe" "/win32icon:$icon" /nologo /target:winexe /platform:x64 /codepage:65001 /optimize+ @refs /r:System.Xaml.dll /r:System.Web.Extensions.dll /r:System.Windows.Forms.dll /resource:English.txt,English.txt /resource:Japanese.txt,Japanese.txt /resource:Style.xaml,Style.xaml "/out:$Output\YoshiLauncher.exe" *.cs
    if ($LASTEXITCODE) { throw 'Launcher compilation failed' }
    Copy-Item "$PSScriptRoot/../languages.py","$PSScriptRoot/../profiles.py" -Destination $Output -Force
} finally { Pop-Location }
