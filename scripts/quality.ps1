<#
.SYNOPSIS
    Ejecuta la bateria completa de calidad de PetFood y genera evidencias en qa/.

.DESCRIPTION
    - ruff (lint + formato)
    - pytest con cobertura (HTML, XML y reporte HTML de pruebas)
    - bandit (analisis estatico de seguridad)
    - pip-audit (vulnerabilidades de dependencias)
    - radon (complejidad ciclomatica e indice de mantenibilidad)
    - web: eslint, vitest y build de produccion (si Node esta disponible)

.NOTES
    Requiere uv y, para la parte web, Node.js (npm.cmd). Ejecutar desde cualquier carpeta:
        pwsh -File scripts/quality.ps1
#>
param(
    [switch]$SkipWeb,
    [switch]$SkipBandit,
    [switch]$SkipTests
)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root
New-Item -ItemType Directory -Force -Path "qa/coverage", "qa/evidencias" | Out-Null

function Invoke-Step {
    param([string]$Title, [scriptblock]$Action, [int[]]$AllowedExitCodes = @(0))
    Write-Host "`n== $Title ==" -ForegroundColor Cyan
    & $Action
    $code = $LASTEXITCODE
    if ($AllowedExitCodes -notcontains $code) {
        throw "El paso '$Title' fallo con codigo $code"
    }
}

Invoke-Step "Ruff (lint)" { uv run ruff check apps/api apps/desktop scripts }
Invoke-Step "Ruff (formato)" { uv run ruff format --check apps/api apps/desktop scripts }

if (-not $SkipTests) {
    Invoke-Step "Pytest + cobertura + reporte HTML" {
        uv run pytest --cov=petfood_api --cov=petfood_desktop `
            --cov-report=term-missing `
            --cov-report=xml:qa/coverage/coverage.xml `
            --cov-report=html:qa/coverage/html `
            --html=qa/pytest-report.html --self-contained-html 2>&1 |
            Tee-Object -FilePath qa/pytest-consola.txt
    }
}

if (-not $SkipBandit) {
    # Bandit devuelve codigo 1 cuando hay hallazgos; solo se considera error si es >= 2.
    Invoke-Step "Bandit (seguridad)" {
        uv run bandit -r apps/api/petfood_api apps/desktop/petfood_desktop `
            -x "*/tests/*,*/migrations/*" -f json -o qa/bandit-report.json
        uv run bandit -r apps/api/petfood_api apps/desktop/petfood_desktop `
            -x "*/tests/*,*/migrations/*" -f txt -o qa/bandit-report.txt
    } -AllowedExitCodes @(0, 1)

    Invoke-Step "pip-audit (dependencias)" {
        uv run pip-audit --skip-editable -f json -o qa/pip-audit.json
        uv run pip-audit --skip-editable -f columns -o qa/pip-audit.txt
    } -AllowedExitCodes @(0, 1)
}

Invoke-Step "Radon (complejidad)" {
    uv run radon cc apps/api/petfood_api apps/desktop/petfood_desktop -s -a | Out-File -Encoding utf8 qa/radon-cc.txt
    uv run radon mi apps/api/petfood_api apps/desktop/petfood_desktop -s | Out-File -Encoding utf8 qa/radon-mi.txt
}

if (-not $SkipWeb) {
    $npm = "C:\Program Files\nodejs\npm.cmd"
    if (-not (Test-Path $npm)) { $npm = "npm.cmd" }
    $env:Path = "C:\Program Files\nodejs;$env:Path"
    Push-Location apps/web
    try {
        Invoke-Step "Web lint (eslint)" { & $npm run lint }
        Invoke-Step "Web pruebas (vitest)" { & $npm run test }
        Invoke-Step "Web build (TypeScript + Vite)" { & $npm run build }
    } finally {
        Pop-Location
    }
}

Write-Host "`nCalidad completada. Evidencias en qa/ y docs/evidencias/." -ForegroundColor Green
