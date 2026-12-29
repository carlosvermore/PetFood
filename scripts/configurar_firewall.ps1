<#
.SYNOPSIS
    Crea la regla de Firewall de Windows para acceder a PetFood Hub desde la red local.

.DESCRIPTION
    Windows suele clasificar la Wi-Fi como red Publica y las reglas de python.exe no cubren al
    ejecutable empaquetado PetFoodHub.exe. Este script:
      - Detecta el puerto configurado en %LOCALAPPDATA%\PetFood\desktop.json (o usa 8000).
      - Muestra los perfiles de red activos (Publico, Privado o Dominio).
      - Activa AllowLocalFirewallRules en los perfiles activos que lo tengan deshabilitado (en el
        perfil Publico Windows suele ignorar las reglas locales aunque existan).
      - Reemplaza la regla "PetFood API LAN" por una regla de entrada TCP para el puerto en todos
        los perfiles (-Profile Any), o para un ejecutable concreto si se indica -ProgramPath.

    Requiere ejecutar PowerShell como administrador.

.PARAMETER Port
    Puerto TCP del servidor. Si se omite, se lee de desktop.json o se usa 8000.

.PARAMETER ProgramPath
    Ruta opcional de PetFoodHub.exe. Si se indica, la regla permite ese programa (cualquier
    puerto) en lugar de abrir un puerto TCP concreto.

.PARAMETER RuleName
    Nombre de la regla de firewall. Por defecto: "PetFood API LAN".

.PARAMETER Profile
    Perfil de red de la regla: Any (por defecto), Private, Public o Domain.

.PARAMETER SkipLocalRuleFix
    No modifica AllowLocalFirewallRules en los perfiles activos; solo avisa si las reglas locales
    estan deshabilitadas.

.EXAMPLE
    powershell -ExecutionPolicy Bypass -File scripts\configurar_firewall.ps1

.EXAMPLE
    powershell -ExecutionPolicy Bypass -File scripts\configurar_firewall.ps1 -ProgramPath "C:\projects_code\PetFood\release\PetFoodHub\PetFoodHub.exe"
#>
param(
    [int]$Port = 0,
    [string]$ProgramPath = "",
    [string]$RuleName = "PetFood API LAN",
    [ValidateSet("Any", "Private", "Public", "Domain")]
    [string]$Profile = "Any",
    [switch]$SkipLocalRuleFix
)

$ErrorActionPreference = "Stop"

$currentIdentity = [Security.Principal.WindowsIdentity]::GetCurrent()
$principal = New-Object Security.Principal.WindowsPrincipal($currentIdentity)
if (-not $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
    Write-Host "Este script requiere PowerShell ejecutado como administrador." -ForegroundColor Red
    exit 1
}

if (-not $ProgramPath) {
    if ($Port -le 0) {
        $defaultPort = 8000
        $prefsPath = Join-Path $env:LOCALAPPDATA "PetFood\desktop.json"
        if (Test-Path -LiteralPath $prefsPath) {
            try {
                $prefs = Get-Content -LiteralPath $prefsPath -Raw -Encoding UTF8 | ConvertFrom-Json
                $candidate = 0
                if ($prefs.port -and [int]::TryParse([string]$prefs.port, [ref]$candidate)) {
                    if ($candidate -ge 1 -and $candidate -le 65535) {
                        $defaultPort = $candidate
                    }
                }
            } catch {
                Write-Host "Aviso: no se pudo leer $prefsPath; se usara el puerto 8000." -ForegroundColor Yellow
            }
        }
        $Port = $defaultPort
    }
    if ($Port -lt 1 -or $Port -gt 65535) {
        Write-Host "Puerto invalido: $Port. Debe estar entre 1 y 65535." -ForegroundColor Red
        exit 1
    }
}

Write-Host "Perfiles de red detectados:" -ForegroundColor Cyan
$profiles = @(Get-NetConnectionProfile -ErrorAction SilentlyContinue)
if ($profiles.Count -eq 0) {
    Write-Host "  (no se detectaron perfiles de red activos)"
} else {
    foreach ($netProfile in $profiles) {
        Write-Host ("  - {0} [{1}]: {2}" -f $netProfile.Name, $netProfile.InterfaceAlias, $netProfile.NetworkCategory)
    }
    $publicProfiles = @($profiles | Where-Object { $_.NetworkCategory -eq "Public" })
    if ($publicProfiles.Count -gt 0 -and $Profile -ne "Any") {
        Write-Host "Aviso: hay redes en perfil Publico y la regla se limitara al perfil '$Profile'." -ForegroundColor Yellow
    }
}

$activeProfileKeys = @(
    $profiles | ForEach-Object {
        if ($_.NetworkCategory -eq "DomainAuthenticated") { "Domain" } else { [string]$_.NetworkCategory }
    } | Select-Object -Unique
)
foreach ($profileKey in $activeProfileKeys) {
    $fwProfile = Get-NetFirewallProfile -PolicyStore ActiveStore -Profile $profileKey -ErrorAction SilentlyContinue |
        Select-Object -First 1
    if ($fwProfile -and -not $fwProfile.AllowLocalFirewallRules) {
        if ($SkipLocalRuleFix) {
            Write-Host ("Aviso: el perfil {0} no aplica reglas locales de firewall; la regla local no funcionara. Ejecuta: Set-NetFirewallProfile -Profile {0} -AllowLocalFirewallRules True" -f $profileKey) -ForegroundColor Yellow
            continue
        }
        Write-Host ("El perfil {0} no aplica reglas locales de firewall; activando AllowLocalFirewallRules..." -f $profileKey) -ForegroundColor Yellow
        try {
            Set-NetFirewallProfile -Profile $profileKey -AllowLocalFirewallRules True -ErrorAction Stop
            $check = Get-NetFirewallProfile -PolicyStore ActiveStore -Profile $profileKey -ErrorAction SilentlyContinue |
                Select-Object -First 1
            if ($check -and -not $check.AllowLocalFirewallRules) {
                Write-Host ("No se pudo activar AllowLocalFirewallRules en {0}; puede estar forzado por directiva de grupo. Cambia la red a Privada o revisa la directiva." -f $profileKey) -ForegroundColor Red
            } else {
                Write-Host ("Reglas locales permitidas en el perfil {0}." -f $profileKey) -ForegroundColor Green
            }
        } catch {
            Write-Host ("No se pudo activar AllowLocalFirewallRules en {0}: {1}" -f $profileKey, $_.Exception.Message) -ForegroundColor Red
        }
    }
}

if (-not $ProgramPath) {
    $ips = @(
        Get-NetIPAddress -AddressFamily IPv4 -ErrorAction SilentlyContinue |
            Where-Object {
                $_.IPAddress -notlike "127.*" -and
                $_.IPAddress -notlike "169.254.*" -and
                $_.AddressState -eq "Preferred"
            } |
            Select-Object -ExpandProperty IPAddress -Unique
    )
    if ($ips.Count -gt 0) {
        Write-Host "URLs locales para probar desde el celular:" -ForegroundColor Cyan
        foreach ($ip in $ips) {
            Write-Host ("  http://{0}:{1}" -f $ip, $Port)
        }
    }
}

$existing = @(Get-NetFirewallRule -DisplayName $RuleName -ErrorAction SilentlyContinue)
if ($existing.Count -gt 0) {
    Write-Host ("Reemplazando regla existente '{0}'..." -f $RuleName)
    $existing | Remove-NetFirewallRule
}

if ($ProgramPath) {
    if (-not (Test-Path -LiteralPath $ProgramPath)) {
        Write-Host "No existe el ejecutable indicado: $ProgramPath" -ForegroundColor Red
        exit 1
    }
    $resolvedPath = (Resolve-Path -LiteralPath $ProgramPath).Path
    New-NetFirewallRule `
        -DisplayName $RuleName `
        -Direction Inbound `
        -Program $resolvedPath `
        -Action Allow `
        -Profile $Profile `
        -ErrorAction Stop | Out-Null
    Write-Host ("Regla '{0}' creada para {1} (perfil {2})." -f $RuleName, $resolvedPath, $Profile) -ForegroundColor Green
} else {
    New-NetFirewallRule `
        -DisplayName $RuleName `
        -Direction Inbound `
        -Protocol TCP `
        -LocalPort $Port `
        -Action Allow `
        -Profile $Profile `
        -ErrorAction Stop | Out-Null
    Write-Host ("Regla '{0}' creada para TCP {1} (perfil {2})." -f $RuleName, $Port, $Profile) -ForegroundColor Green
}

$rule = Get-NetFirewallRule -DisplayName $RuleName -ErrorAction Stop | Select-Object -First 1
$rule | Format-List DisplayName, Enabled, Direction, Action, Profile | Out-String | Write-Host
if (-not $ProgramPath) {
    $portFilter = $rule | Get-NetFirewallPortFilter
    Write-Host ("Puerto local permitido: {0} ({1})" -f $portFilter.LocalPort, $portFilter.Protocol)
}
Write-Host ""
Write-Host "Listo. Desde el celular abre http://<IP-LAN>:$Port/api/v1/health y luego la tienda." -ForegroundColor Green
