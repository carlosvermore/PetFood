<#
.SYNOPSIS
    Construye PetFood Hub para Windows: ejecutable PyInstaller, ZIP portable, instalador Inno Setup y checksums.

.DESCRIPTION
    Requisitos:
      - uv (dependencias sincronizadas con `uv sync`)
      - Inno Setup 7/6 (ISCC.exe) en build\innosetup\ISCC.exe o en Archivos de programa (opcional)
    Salidas en release\:
      - PetFoodHub\PetFoodHub.exe (carpeta portable)
      - PetFoodHub-1.0.0-windows-x64-portable.zip
      - PetFoodHub-Setup-1.0.0-windows-x64.exe (si ISCC esta disponible)
      - SHA256SUMS.txt
#>
param(
    [switch]$SkipInstaller
)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

Write-Host "== 1/4 PyInstaller ==" -ForegroundColor Cyan
uv run pyinstaller --noconfirm --clean --distpath release --workpath build/pyinstaller packaging/petfood_hub.spec
if ($LASTEXITCODE -ne 0) { throw "PyInstaller fallo con codigo $LASTEXITCODE" }

Write-Host "== 2/4 ZIP portable ==" -ForegroundColor Cyan
Compress-Archive -Path "release\PetFoodHub" -DestinationPath "release\PetFoodHub-1.0.0-windows-x64-portable.zip" -CompressionLevel Optimal -Force

Write-Host "== 3/4 Instalador Inno Setup ==" -ForegroundColor Cyan
$iscc = "build\innosetup\ISCC.exe"
if (-not (Test-Path $iscc)) { $iscc = "C:\Program Files (x86)\Inno Setup 6\ISCC.exe" }
if (-not (Test-Path $iscc)) { $iscc = "C:\Program Files\Inno Setup 6\ISCC.exe" }
if (-not $SkipInstaller -and (Test-Path $iscc)) {
    & $iscc "packaging\petfood_hub.iss"
    if ($LASTEXITCODE -ne 0) { throw "Inno Setup fallo con codigo $LASTEXITCODE" }
} else {
    Write-Host "ISCC.exe no disponible: se omite el instalador (el ZIP portable sigue siendo valido)."
}

Write-Host "== 4/4 Checksums SHA-256 ==" -ForegroundColor Cyan
$artifacts = @(
    "PetFoodHub-Setup-1.0.0-windows-x64.exe",
    "PetFoodHub-1.0.0-windows-x64-portable.zip",
    "PetFood-1.0.0-android-debug.apk"
) | Where-Object { Test-Path "release\$_" }
$lines = foreach ($file in $artifacts) {
    $hash = (Get-FileHash -Algorithm SHA256 -Path "release\$file").Hash.ToLower()
    "$hash *$file"
}
$lines | Set-Content -Encoding ascii "release\SHA256SUMS.txt"
$lines
Write-Host "`nEmpaquetado completado." -ForegroundColor Green
