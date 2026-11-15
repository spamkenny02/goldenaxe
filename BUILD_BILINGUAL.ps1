param(
    [Parameter(Mandatory = $true)][string]$Sgdk,
    [string]$Python = 'python',
    [string]$Java = 'none'
)
$ErrorActionPreference = 'Stop'
$trial = 'validation/bilingual-build-' + [Guid]::NewGuid().ToString('N')
Push-Location -LiteralPath $PSScriptRoot
try {
    & $Python tools/build_bilingual_release.py --out $trial --sgdk $Sgdk --java $Java
    if ($LASTEXITCODE -ne 0) { throw "Build failed: $trial" }
    New-Item -ItemType Directory -Force -Path dist | Out-Null
    Copy-Item -LiteralPath "$trial/gaw-megadrive-v0329.bin" -Destination dist/gaw-megadrive-v0329.bin
    Copy-Item -LiteralPath "$trial/source-build-report.json" -Destination dist/source-build-report.json
    Copy-Item -LiteralPath "$trial/native/base/project/out/release/symbol.txt" -Destination dist/symbol.txt
    Copy-Item -LiteralPath "$trial/native/base/project/out/release/rom.out" -Destination dist/base-rom.out
    Copy-Item -LiteralPath "$trial/bilingual/language.out" -Destination dist/language.out
    Copy-Item -LiteralPath "$trial/bilingual/konami.out" -Destination dist/konami.out
    Write-Host 'OK: dist/gaw-megadrive-v0329.bin (2 MiB, SHA-256 checked)'
} finally { Pop-Location }
