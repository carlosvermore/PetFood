"""Diagnóstico de acceso LAN: perfil de red y reglas de entrada del Firewall de Windows."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from dataclasses import dataclass
from typing import Any

_FIREWALL_RULES_KEY = (
    r"SYSTEM\CurrentControlSet\Services\SharedAccess\Parameters\FirewallPolicy\FirewallRules"
)
_FIREWALL_PROFILE_KEYS = {
    "Public": "PublicProfile",
    "Private": "StandardProfile",
    "DomainAuthenticated": "DomainProfile",
}

_PROFILE_QUERY = r"""
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$ip = $env:PETFOOD_LAN_IP
$result = [ordered]@{
    alias = $null
    profile = $null
    category = $null
    firewallEnabled = $null
    allowLocalRules = $null
    error = $null
}
try {
    if (-not $ip) { throw 'No se recibió la IP de la red local.' }
    $addr = Get-NetIPAddress -AddressFamily IPv4 -IPAddress $ip -ErrorAction Stop |
        Select-Object -First 1
    if (-not $addr) { throw "No se encontró la interfaz para $ip" }
    $result.alias = [string]$addr.InterfaceAlias
    $conn = Get-NetConnectionProfile -InterfaceAlias $addr.InterfaceAlias -ErrorAction Stop |
        Select-Object -First 1
    if ($conn) {
        $result.profile = [string]$conn.Name
        $result.category = [string]$conn.NetworkCategory
        $profileKey = if ($result.category -eq 'DomainAuthenticated') {
            'Domain'
        } else {
            $result.category
        }
        $fw = Get-NetFirewallProfile -PolicyStore ActiveStore -Profile $profileKey `
            -ErrorAction SilentlyContinue | Select-Object -First 1
        if ($fw) {
            $result.firewallEnabled = [bool]$fw.Enabled
            $result.allowLocalRules = [bool]$fw.AllowLocalFirewallRules
        }
    }
} catch {
    $result.error = $_.Exception.Message
}
$result | ConvertTo-Json -Compress
"""


def firewall_rule_command(port: int) -> str:
    """Comando de PowerShell (como administrador) que permite el puerto en cualquier perfil."""
    return (
        'New-NetFirewallRule -DisplayName "PetFood API LAN" '
        f"-Direction Inbound -Protocol TCP -LocalPort {int(port)} "
        "-Action Allow -Profile Any"
    )


@dataclass(frozen=True)
class FirewallStatus:
    """Resultado del diagnóstico de conectividad LAN en Windows."""

    supported: bool = False
    interface_alias: str | None = None
    profile_name: str | None = None
    network_category: str | None = None
    firewall_enabled: bool | None = None
    local_rules_allowed: bool | None = None
    rule_allows: bool | None = None
    executable: str | None = None
    error: str | None = None

    @property
    def needs_attention(self) -> bool:
        if not self.supported or self.error:
            return False
        if self.firewall_enabled is False:
            return False
        return self.local_rules_allowed is False or self.rule_allows is False

    @property
    def _profile_token(self) -> str:
        if self.network_category == "DomainAuthenticated":
            return "Domain"
        return self.network_category or "Public"

    def remediation_command(self, port: int) -> str:
        """Comando de PowerShell que corrige la causa detectada."""
        if self.local_rules_allowed is False:
            if self.network_category == "Public" and self.interface_alias:
                alias = self.interface_alias.replace('"', '`"')
                return (
                    f'Set-NetConnectionProfile -InterfaceAlias "{alias}" -NetworkCategory Private'
                )
            return (
                f"Set-NetFirewallProfile -Profile {self._profile_token} "
                "-AllowLocalFirewallRules True"
            )
        return firewall_rule_command(port)

    def warning_message(self, port: int) -> str | None:
        """Mensaje para la interfaz o None si no hay un bloqueo probable."""
        if not self.needs_attention:
            return None
        network = self.profile_name or self.interface_alias or "la red local"
        if self.local_rules_allowed is False:
            profile_label = {
                "Public": "Público",
                "Private": "Privado",
                "Domain": "Dominio",
            }.get(self._profile_token, self._profile_token)
            action = (
                "márcala como Privada con el comando copiado"
                if self.network_category == "Public" and self.interface_alias
                else "activa las reglas locales con el comando copiado"
            )
            return (
                "Windows Firewall está bloqueando el acceso desde el celular: "
                f"la red «{network}» usa el perfil {profile_label} y Windows no aplica reglas "
                f"locales de firewall en ese perfil. Pulsa «Copiar comando de firewall», "
                f"ejecútalo en PowerShell como administrador y {action}; después pulsa "
                "«Actualizar red»."
            )
        if self.network_category == "Public":
            reason = (
                f"la red «{network}» está configurada como Pública y no se encontró una regla "
                f"de entrada para PetFood Hub (TCP {port})"
            )
        else:
            reason = (
                f"no se encontró una regla de entrada para PetFood Hub (TCP {port}) "
                f"en la red «{network}»"
            )
        return (
            "Windows Firewall puede estar bloqueando el acceso desde el celular: "
            f"{reason}. Pulsa «Copiar comando de firewall» y ejecútalo en PowerShell como "
            "administrador, o usa scripts\\configurar_firewall.ps1."
        )


def diagnose_lan_access(
    port: int,
    lan_ip: str | None,
    executable: str | None = None,
    *,
    timeout: float = 8.0,
) -> FirewallStatus:
    """Comprueba el perfil de la red y si alguna regla de entrada permite el servidor."""
    if sys.platform != "win32":
        return FirewallStatus(supported=False)
    if not lan_ip:
        return FirewallStatus(supported=True, error="No hay una IP de red local disponible.")

    target_exe = executable or sys.executable
    profile = _query_network_profile(lan_ip, timeout=timeout)
    if profile is None:
        return FirewallStatus(
            supported=True,
            executable=target_exe,
            error="No se pudo consultar el perfil de red de Windows.",
        )

    alias = profile.get("alias")
    profile_name = profile.get("profile")
    category = profile.get("category")
    query_error = profile.get("error")

    if query_error and not category:
        return FirewallStatus(
            supported=True,
            interface_alias=_as_str(alias),
            profile_name=_as_str(profile_name),
            executable=target_exe,
            error=_as_str(query_error),
        )

    firewall_enabled = _as_bool(profile.get("firewallEnabled"))
    if firewall_enabled is None:
        firewall_enabled = _firewall_enabled(category)
    local_rules_allowed = _as_bool(profile.get("allowLocalRules"))
    rule_allows: bool | None = None
    if category:
        if local_rules_allowed is False:
            # Las reglas locales (incluida la creada por el script) se ignoran en este perfil.
            rule_allows = False
        else:
            profile_token = "Domain" if category == "DomainAuthenticated" else category
            rule_allows = _registry_rule_allows(port, target_exe, profile_token)
    return FirewallStatus(
        supported=True,
        interface_alias=_as_str(alias),
        profile_name=_as_str(profile_name),
        network_category=_as_str(category),
        firewall_enabled=firewall_enabled,
        local_rules_allowed=local_rules_allowed,
        rule_allows=rule_allows,
        executable=target_exe,
    )


def _as_str(value: Any) -> str | None:
    return str(value) if value not in (None, "") else None


def _as_bool(value: Any) -> bool | None:
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        lowered = value.strip().lower()
        if lowered in {"true", "1", "yes"}:
            return True
        if lowered in {"false", "0", "no"}:
            return False
    return None


def powershell_executable() -> str | None:
    """Ruta a Windows PowerShell, con respaldo en la ubicación estándar de Windows."""
    candidate = (
        shutil.which("powershell")
        or shutil.which("powershell.exe")
        or os.path.join(
            os.environ.get("SYSTEMROOT", r"C:\Windows"),
            "System32",
            "WindowsPowerShell",
            "v1.0",
            "powershell.exe",
        )
    )
    if os.path.exists(candidate) or shutil.which(candidate):
        return candidate
    return None


def _query_network_profile(lan_ip: str, *, timeout: float) -> dict[str, Any] | None:
    powershell = powershell_executable()
    if not powershell:
        return None
    env = os.environ.copy()
    env["PETFOOD_LAN_IP"] = lan_ip
    creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    try:
        completed = subprocess.run(
            [
                powershell,
                "-NoProfile",
                "-NonInteractive",
                "-ExecutionPolicy",
                "Bypass",
                "-Command",
                _PROFILE_QUERY,
            ],
            capture_output=True,
            timeout=timeout,
            env=env,
            creationflags=creationflags,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    stdout = completed.stdout.decode("utf-8", errors="replace").strip()
    if not stdout:
        return None
    line = stdout.splitlines()[-1].lstrip("\ufeff")
    try:
        parsed = json.loads(line)
    except ValueError:
        return None
    return parsed if isinstance(parsed, dict) else None


def _firewall_enabled(category: str | None) -> bool | None:
    profile_key = _FIREWALL_PROFILE_KEYS.get(category or "")
    if not profile_key:
        return None
    try:
        import winreg
    except ImportError:  # pragma: no cover - fuera de Windows
        return None
    path = (
        r"SYSTEM\CurrentControlSet\Services\SharedAccess\Parameters\FirewallPolicy"
        f"\\{profile_key}"
    )
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, path) as key:
            value, _ = winreg.QueryValueEx(key, "EnableFirewall")
    except OSError:
        return None
    return bool(int(value))


def _registry_rule_allows(port: int, executable: str, profile_token: str) -> bool | None:
    try:
        import winreg
    except ImportError:  # pragma: no cover - fuera de Windows
        return None
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, _FIREWALL_RULES_KEY) as key:
            index = 0
            while True:
                try:
                    _, value, _ = winreg.EnumValue(key, index)
                except OSError:
                    break
                index += 1
                if isinstance(value, str) and _rule_allows(value, port, executable, profile_token):
                    return True
    except OSError:
        return None
    return False


def _rule_allows(raw: str, port: int, executable: str, profile_token: str) -> bool:
    """Evalúa una entrada de la clave FirewallRules (formato v2.x de Windows)."""
    if not raw:
        return False
    fields: dict[str, list[str]] = {}
    for part in raw.split("|"):
        if "=" not in part:
            continue
        key, value = part.split("=", 1)
        fields.setdefault(key, []).append(value)

    actions = [value.lower() for value in fields.get("Action", [])]
    if "allow" not in actions:
        return False
    active = [value.upper() for value in fields.get("Active", [])]
    if "TRUE" not in active:
        return False
    directions = [value.lower() for value in fields.get("Dir", [])]
    if "in" not in directions:
        return False

    profiles = _split_values(fields.get("Profile", []))
    if profiles and "any" not in profiles and profile_token.lower() not in profiles:
        return False

    protocols = {value.upper() for value in fields.get("Protocol", []) if value}
    if protocols and not protocols.intersection({"6", "TCP", "ANY"}):
        return False

    local_ports = fields.get("LPort", []) + fields.get("LocalPort", [])
    if local_ports and not any(_port_matches(value, port) for value in local_ports):
        return False

    apps = [value for value in fields.get("App", []) if value]
    if apps and not any(_app_matches(value, executable) for value in apps):
        return False
    explicit_match = any(
        value.strip().strip('"').lower() != "any" and _app_matches(value, executable)
        for value in apps
    )
    # Las reglas de paquetes (PFN) o servicios (Svc) no aplican a un ejecutable de escritorio.
    return explicit_match or not any(fields.get(key) for key in ("PFN", "Package", "Svc"))


def _split_values(values: list[str]) -> set[str]:
    tokens: set[str] = set()
    for value in values:
        for token in value.split(","):
            token = token.strip().lower()
            if token:
                tokens.add(token)
    return tokens


def _port_matches(value: str, port: int) -> bool:
    for token in value.split(","):
        token = token.strip()
        if not token:
            continue
        if token.lower() == "any":
            return True
        if "-" in token:
            start, _, end = token.partition("-")
            if start.isdigit() and end.isdigit() and int(start) <= port <= int(end):
                return True
        elif token.isdigit() and int(token) == port:
            return True
    return False


def _app_matches(value: str, executable: str) -> bool:
    candidate = value.strip().strip('"')
    if candidate.lower() == "any":
        return True
    candidate = os.path.expandvars(candidate)
    target = executable.strip().strip('"')
    return os.path.normcase(os.path.normpath(candidate)) == os.path.normcase(
        os.path.normpath(target)
    )
