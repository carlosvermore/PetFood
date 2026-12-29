<#
.SYNOPSIS
    Configura el Firewall de Windows y la red local para permitir el acceso a PetFood Hub.

.DESCRIPTION
    Windows suele clasificar la Wi-Fi como red Publica, las reglas de python.exe no cubren al
    ejecutable empaquetado PetFoodHub.exe y, en el perfil Publico, Windows puede ignorar las
    reglas locales de firewall (AllowLocalFirewallRules=False). Este script:
      - Detecta el puerto configurado en %LOCALAPPDATA%\PetFood\desktop.json (o usa 8000).
      - Muestra los perfiles de red activos (Publico, Privado o Dominio).
      - Intenta activar AllowLocalFirewallRules y verifica el ActiveStore.
      - Si el perfil sigue ignorando reglas locales, cambia la red activa a perfil Privado
        (salvo que se indique -NoPrivateSwitch).
      - Reemplaza la regla "PetFood API LAN" por una regla de entrada TCP para el puerto en todos
        los perfiles (-Profile Any), o asociada a PetFoodHub.exe si se indica -ProgramPath.

    Requiere ejecutar PowerShell como administrador.

.PARAMETER Port
    Puerto TCP del servidor. Si se omite, se lee de desktop.json o se usa 8000.

.PARAMETER ProgramPath
    Ruta opcional de PetFoodHub.exe. Si se indica, la regla permite ese programa en cualquier
    puerto en lugar de abrir un puerto TCP concreto.

.PARAMETER RuleName
    Nombre de la regla de firewall. Por defecto: "PetFood API LAN".

.PARAMETER Profile
    Perfil de red de la regla: Any (por defecto), Private, Public o Domain.

.PARAMETER LanIp
    IP de la red local cuya interfaz se usara para verificar/cambiar el perfil a Privado.
    Si se omite, se detecta la interfaz con puerta de enlace IPv4 predeterminada.

.PARAMETER SkipLocalRuleFix
    No intenta activar AllowLocalFirewallRules ni cambiar la red a Privado; solo avisa.

.PARAMETER NoPrivateSwitch
    Evita cambiar la red activa a perfil Privado cuando Windows ignora las reglas locales.

.PARAMETER Json
    Escribe solo el resultado en formato JSON por la salida estandar.

.PARAMETER ResultFile
    Ruta opcional donde guardar el resultado JSON (util para ejecuciones elevadas).

.EXAMPLE
    powershell -ExecutionPolicy Bypass -File scripts\configurar_firewall.ps1

.EXAMPLE
    powershell -ExecutionPolicy Bypass -File scripts\configurar_firewall.ps1 -ProgramPath "C:\Program Files\PetFoodHub\PetFoodHub.exe"
#>
param(
    [int]$Port = 0,
    [string]$ProgramPath = "",
    [string]$RuleName = "PetFood API LAN",
    [ValidateSet("Any", "Private", "Public", "Domain")]
    [string]$Profile = "Any",
    [string]$LanIp = "",
    [switch]$SkipLocalRuleFix,
    [switch]$NoPrivateSwitch,
    [switch]$Json,
    [string]$ResultFile = ""
)

$ErrorActionPreference = "Stop"

$result = [ordered]@{
    success = $false
    message = ""
    port = $Port
    ruleName = $RuleName
    programPath = $ProgramPath
    lanIp = $LanIp
    profiles = @()
    switchedToPrivate = @()
    usedPrivateFallback = $false
}

function Write-Log {
    param(
        [string]$Message,
        [string]$Color = "White"
    )
    if (-not $Json) {
        Write-Host $Message -ForegroundColor $Color
    }
}

function Save-Result {
    $result.lanIp = $LanIp
    $result.port = $Port
    $jsonText = $result | ConvertTo-Json -Depth 5 -Compress
    if ($ResultFile) {
        try {
            $directory = Split-Path -Parent $ResultFile
            if ($directory -and -not (Test-Path -LiteralPath $directory)) {
                New-Item -ItemType Directory -Force -Path $directory | Out-Null
            }
            $utf8 = New-Object System.Text.UTF8Encoding($false)
            [System.IO.File]::WriteAllText($ResultFile, $jsonText, $utf8)
        } catch {
            Write-Log ("No se pudo escribir el archivo de resultado: {0}" -f $_.Exception.Message) "Yellow"
        }
    }
    if ($Json) {
        Write-Output $jsonText
    }
}

function Stop-WithError {
    param([string]$Message)
    $result.success = $false
    $result.message = $Message
    Write-Log $Message "Red"
    Save-Result
    exit 1
}

$currentIdentity = [Security.Principal.WindowsIdentity]::GetCurrent()
$principal = New-Object Security.Principal.WindowsPrincipal($currentIdentity)
if (-not $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
    Stop-WithError "Este script requiere PowerShell ejecutado como administrador."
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
                Write-Log "Aviso: no se pudo leer desktop.json; se usara el puerto 8000." "Yellow"
            }
        }
        $Port = $defaultPort
    }
    if ($Port -lt 1 -or $Port -gt 65535) {
        Stop-WithError "Puerto invalido: $Port. Debe estar entre 1 y 65535."
    }
}

if (-not $LanIp) {
    try {
        $primaryInterface = Get-NetIPConfiguration -ErrorAction SilentlyContinue |
            Where-Object {
                $_.IPv4DefaultGateway -and
                $_.NetAdapter.Status -eq "Up" -and
                $_.IPv4Address
            } |
            Select-Object -First 1
        if ($primaryInterface -and $primaryInterface.IPv4Address) {
            $candidateIp = @($primaryInterface.IPv4Address | Select-Object -ExpandProperty IPAddress |
                Where-Object { $_ -notlike "169.254.*" } | Select-Object -First 1)
            if ($candidateIp.Count -gt 0) {
                $LanIp = [string]$candidateIp[0]
            }
        }
    } catch {
        # La deteccion de IP es opcional; se continua con los perfiles activos.
    }
}

$profiles = @(Get-NetConnectionProfile -ErrorAction SilentlyContinue)
$result.profiles = @(
    $profiles | ForEach-Object {
        [ordered]@{
            name = [string]$_.Name
            interfaceAlias = [string]$_.InterfaceAlias
            category = [string]$_.NetworkCategory
        }
    }
)

Write-Log "Perfiles de red detectados:" "Cyan"
if ($profiles.Count -eq 0) {
    Write-Log "  (no se detectaron perfiles de red activos)"
} else {
    foreach ($netProfile in $profiles) {
        Write-Log ("  - {0} [{1}]: {2}" -f $netProfile.Name, $netProfile.InterfaceAlias, $netProfile.NetworkCategory)
    }
    $publicProfiles = @($profiles | Where-Object { $_.NetworkCategory -eq "Public" })
    if ($publicProfiles.Count -gt 0 -and $Profile -ne "Any") {
        Write-Log "Aviso: hay redes en perfil Publico y la regla se limitara al perfil '$Profile'." "Yellow"
    }
}

function Get-ProfileKey {
    param($NetProfile)
    if ($NetProfile.NetworkCategory -eq "DomainAuthenticated") { return "Domain" }
    return [string]$NetProfile.NetworkCategory
}

$activeProfileKeys = @($profiles | ForEach-Object { Get-ProfileKey $_ } | Select-Object -Unique)
$switchedInterfaces = New-Object System.Collections.ArrayList

foreach ($profileKey in $activeProfileKeys) {
    $fwProfile = Get-NetFirewallProfile -PolicyStore ActiveStore -Profile $profileKey -ErrorAction SilentlyContinue |
        Select-Object -First 1
    if (-not $fwProfile -or $fwProfile.AllowLocalFirewallRules) {
        continue
    }
    if ($SkipLocalRuleFix) {
        Write-Log ("Aviso: el perfil {0} no aplica reglas locales de firewall." -f $profileKey) "Yellow"
        continue
    }
    Write-Log ("El perfil {0} no aplica reglas locales de firewall; intentando activar AllowLocalFirewallRules..." -f $profileKey) "Yellow"
    try {
        Set-NetFirewallProfile -Profile $profileKey -AllowLocalFirewallRules True -ErrorAction Stop | Out-Null
    } catch {
        Write-Log ("No se pudo cambiar AllowLocalFirewallRules en {0}: {1}" -f $profileKey, $_.Exception.Message) "Yellow"
    }
    $check = Get-NetFirewallProfile -PolicyStore ActiveStore -Profile $profileKey -ErrorAction SilentlyContinue |
        Select-Object -First 1
    if ($check -and $check.AllowLocalFirewallRules) {
        Write-Log ("Reglas locales permitidas en el perfil {0}." -f $profileKey) "Green"
        continue
    }
    if ($NoPrivateSwitch) {
        Write-Log ("Aviso: el perfil {0} sigue sin aplicar reglas locales y -NoPrivateSwitch esta activo." -f $profileKey) "Red"
        continue
    }
    if ($profileKey -eq "Domain") {
        Write-Log "Aviso: el perfil Dominio no aplica reglas locales y no se cambia a Privado." "Red"
        continue
    }

    $targetInterfaces = @()
    if ($LanIp) {
        $targetProfile = @($profiles | Where-Object {
            (Get-ProfileKey $_) -eq $profileKey
        } | Where-Object {
            $addr = Get-NetIPAddress -AddressFamily IPv4 -IPAddress $LanIp -ErrorAction SilentlyContinue |
                Select-Object -First 1
            if (-not $addr) { return $false }
            return ($_.InterfaceAlias -eq $addr.InterfaceAlias)
        } | Select-Object -First 1)
        if ($targetProfile.Count -gt 0) {
            $targetInterfaces = @([string]$targetProfile[0].InterfaceAlias)
        }
    } else {
        $targetInterfaces = @(
            $profiles | Where-Object { (Get-ProfileKey $_) -eq $profileKey } |
                Select-Object -ExpandProperty InterfaceAlias -Unique
        )
    }

    if ($targetInterfaces.Count -eq 0) {
        Write-Log ("Aviso: no se encontro una interfaz activa para cambiar el perfil {0} a Privado." -f $profileKey) "Red"
        continue
    }
    foreach ($iface in $targetInterfaces) {
        try {
            Set-NetConnectionProfile -InterfaceAlias $iface -NetworkCategory Private -ErrorAction Stop | Out-Null
            [void]$switchedInterfaces.Add([string]$iface)
            $result.usedPrivateFallback = $true
            Write-Log ("Red '{0}' cambiada a perfil Privado." -f $iface) "Yellow"
        } catch {
            Write-Log ("No se pudo cambiar la red '{0}' a Privado: {1}" -f $iface, $_.Exception.Message) "Red"
        }
    }
}

$result.switchedToPrivate = @($switchedInterfaces)

if (-not $SkipLocalRuleFix -and $profiles.Count -gt 0) {
    $effectiveProfiles = @(Get-NetConnectionProfile -ErrorAction SilentlyContinue)
    $targetProfileKeys = @()
    if ($LanIp) {
        $lanAddress = Get-NetIPAddress -AddressFamily IPv4 -IPAddress $LanIp -ErrorAction SilentlyContinue |
            Select-Object -First 1
        if ($lanAddress) {
            $conn = @($effectiveProfiles | Where-Object { $_.InterfaceAlias -eq $lanAddress.InterfaceAlias } |
                Select-Object -First 1)
            if ($conn.Count -gt 0) {
                $targetProfileKeys = @(Get-ProfileKey $conn[0])
            }
        }
    } else {
        $targetProfileKeys = @($effectiveProfiles | ForEach-Object { Get-ProfileKey $_ } | Select-Object -Unique)
    }
    $allAllowLocalRules = ($targetProfileKeys.Count -gt 0)
    foreach ($key in $targetProfileKeys) {
        $fw = Get-NetFirewallProfile -PolicyStore ActiveStore -Profile $key -ErrorAction SilentlyContinue |
            Select-Object -First 1
        if (-not $fw -or -not $fw.AllowLocalFirewallRules) {
            $allAllowLocalRules = $false
        }
    }
    if (-not $allAllowLocalRules) {
        Stop-WithError "Windows sigue sin aplicar reglas locales de firewall en la red activa. Revisa directivas de grupo o marca la red como Privada manualmente."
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
        Write-Log "URLs locales para probar desde el celular:" "Cyan"
        foreach ($ip in $ips) {
            Write-Log ("  http://{0}:{1}" -f $ip, $Port)
        }
    }
}

$existing = @(Get-NetFirewallRule -DisplayName $RuleName -ErrorAction SilentlyContinue)
if ($existing.Count -gt 0) {
    Write-Log ("Reemplazando regla existente '{0}'..." -f $RuleName)
    $existing | Remove-NetFirewallRule | Out-Null
}

try {
    if ($ProgramPath) {
        if (-not (Test-Path -LiteralPath $ProgramPath)) {
            Stop-WithError "No existe el ejecutable indicado: $ProgramPath"
        }
        $resolvedPath = (Resolve-Path -LiteralPath $ProgramPath).Path
        New-NetFirewallRule `
            -DisplayName $RuleName `
            -Direction Inbound `
            -Program $resolvedPath `
            -Action Allow `
            -Profile $Profile `
            -ErrorAction Stop | Out-Null
        $result.programPath = $resolvedPath
        Write-Log ("Regla '{0}' creada para {1} (perfil {2})." -f $RuleName, $resolvedPath, $Profile) "Green"
    } else {
        New-NetFirewallRule `
            -DisplayName $RuleName `
            -Direction Inbound `
            -Protocol TCP `
            -LocalPort $Port `
            -Action Allow `
            -Profile $Profile `
            -ErrorAction Stop | Out-Null
        Write-Log ("Regla '{0}' creada para TCP {1} (perfil {2})." -f $RuleName, $Port, $Profile) "Green"
    }
} catch {
    Stop-WithError ("No se pudo crear la regla de firewall: {0}" -f $_.Exception.Message)
}

$rule = @(Get-NetFirewallRule -DisplayName $RuleName -ErrorAction SilentlyContinue | Select-Object -First 1)
if ($rule.Count -eq 0) {
    Stop-WithError "La regla de firewall no aparece despues de crearla."
}

if (-not $Json) {
    $rule[0] | Format-List DisplayName, Enabled, Direction, Action, Profile | Out-String | Write-Host
    if (-not $ProgramPath) {
        $portFilter = $rule[0] | Get-NetFirewallPortFilter
        Write-Log ("Puerto local permitido: {0} ({1})" -f $portFilter.LocalPort, $portFilter.Protocol)
    }
    Write-Host ""
    if ($Port -gt 0) {
        Write-Log "Listo. Desde el celular abre http://<IP-LAN>:$Port/api/v1/health y luego la tienda." "Green"
    } else {
        Write-Log "Listo. Ya puedes conectar dispositivos desde la red local." "Green"
    }
}

$result.success = $true
$result.message = "Configuracion de firewall completada."
Save-Result
exit 0
