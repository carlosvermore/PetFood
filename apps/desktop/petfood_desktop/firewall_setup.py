"""Configuración automática de firewall y red para habilitar el acceso LAN en Windows."""

from __future__ import annotations

import contextlib
import json
import os
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

from .config import host_exposes_lan, local_ip_addresses
from .network_status import FirewallStatus, diagnose_lan_access, powershell_executable

UAC_CANCELLED = 1223
DEFAULT_TIMEOUT = 180.0
SCRIPT_FILENAME = "configurar_firewall.ps1"


@dataclass(frozen=True)
class SetupOutcome:
    """Resultado de inspeccionar o aplicar la configuración de acceso LAN."""

    ok: bool
    message: str
    cancelled: bool = False
    status: FirewallStatus | None = None


def is_frozen() -> bool:
    return bool(getattr(sys, "frozen", False))


def should_configure_on_startup(host: str) -> bool:
    """Solo el ejecutable empaquetado en Windows con servidor expuesto a la LAN."""
    return sys.platform == "win32" and is_frozen() and host_exposes_lan(host)


def firewall_script_path() -> Path | None:
    """Localiza configurar_firewall.ps1 en el paquete PyInstaller o en el repositorio."""
    candidates: list[Path] = []
    meipass = getattr(sys, "_MEIPASS", None)
    if meipass:
        candidates.append(Path(meipass) / "scripts" / SCRIPT_FILENAME)
    if is_frozen():
        exe_dir = Path(sys.executable).resolve().parent
        candidates.extend(
            [
                exe_dir / "scripts" / SCRIPT_FILENAME,
                exe_dir / "_internal" / "scripts" / SCRIPT_FILENAME,
            ]
        )
    candidates.append(Path(__file__).resolve().parents[3] / "scripts" / SCRIPT_FILENAME)
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    return None


def primary_lan_ip() -> str | None:
    addresses = local_ip_addresses()
    return addresses[0] if addresses else None


def inspect_lan_access(port: int) -> tuple[str | None, FirewallStatus]:
    """Devuelve la IP LAN principal y el estado del firewall para el puerto/exe actual."""
    lan_ip = primary_lan_ip()
    if not lan_ip:
        return None, FirewallStatus(supported=True)
    return lan_ip, diagnose_lan_access(port, lan_ip, sys.executable)


def build_configurator_args(
    script_path: Path,
    port: int,
    *,
    program_path: str | None = None,
    lan_ip: str | None = None,
    result_file: Path | None = None,
) -> list[str]:
    args = [
        "-NoProfile",
        "-NonInteractive",
        "-ExecutionPolicy",
        "Bypass",
        "-File",
        str(script_path),
        "-Port",
        str(port),
        "-Json",
    ]
    if program_path:
        args += ["-ProgramPath", program_path]
    if lan_ip:
        args += ["-LanIp", lan_ip]
    if result_file is not None:
        args += ["-ResultFile", str(result_file)]
    return args


def _ps_quote(value: str) -> str:
    return "'" + value.replace("'", "''") + "'"


def run_configurator_elevated(
    port: int,
    lan_ip: str,
    program_path: str | None = None,
    *,
    timeout: float = DEFAULT_TIMEOUT,
) -> tuple[int, dict[str, object] | None, str, bool]:
    """Ejecuta el script elevado con UAC y devuelve (código, json, error, cancelado)."""
    script = firewall_script_path()
    if script is None:
        return 1, None, f"No se encontró {SCRIPT_FILENAME}.", False
    powershell = powershell_executable()
    if not powershell:
        return 1, None, "No se encontró Windows PowerShell.", False

    handle, temp_name = tempfile.mkstemp(prefix="petfood-firewall-", suffix=".json")
    os.close(handle)
    result_file = Path(temp_name)
    try:
        args = build_configurator_args(
            script,
            port,
            program_path=program_path,
            lan_ip=lan_ip,
            result_file=result_file,
        )
        arg_line = subprocess.list2cmdline(args)
        wrapper = "\n".join(
            [
                "$ErrorActionPreference = 'Stop'",
                "try {",
                f"  $p = Start-Process -FilePath {_ps_quote(powershell)} -Verb RunAs "
                f"-Wait -PassThru -WindowStyle Hidden -ArgumentList {_ps_quote(arg_line)}",
                "  exit $p.ExitCode",
                "} catch {",
                "  [Console]::Error.WriteLine($_.Exception.Message)",
                f"  exit {UAC_CANCELLED}",
                "}",
            ]
        )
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
                    wrapper,
                ],
                capture_output=True,
                timeout=timeout,
                creationflags=creationflags,
                check=False,
            )
        except subprocess.TimeoutExpired:
            return 1, None, "La configuración del firewall tardó demasiado.", False
        except OSError as exc:
            return 1, None, str(exc), False

        stderr = completed.stderr.decode("utf-8", errors="replace").strip()
        stdout = completed.stdout.decode("utf-8", errors="replace").strip()
        lowered = f"{stderr}\n{stdout}".lower()
        cancelled = completed.returncode == UAC_CANCELLED or (
            "cancel" in lowered and completed.returncode != 0
        )
        payload: dict[str, object] | None = None
        if result_file.is_file():
            try:
                loaded = json.loads(result_file.read_text(encoding="utf-8-sig"))
                if isinstance(loaded, dict):
                    payload = loaded
            except (OSError, ValueError):
                payload = None
        return completed.returncode, payload, stderr or stdout, cancelled
    finally:
        with contextlib.suppress(OSError):
            result_file.unlink(missing_ok=True)


def apply_lan_fix(port: int, lan_ip: str, *, timeout: float = DEFAULT_TIMEOUT) -> SetupOutcome:
    """Ejecuta la corrección elevada y verifica que el diagnóstico quede limpio."""
    program_path = sys.executable if is_frozen() else None
    code, payload, error_text, cancelled = run_configurator_elevated(
        port, lan_ip, program_path=program_path, timeout=timeout
    )
    if cancelled:
        return SetupOutcome(
            ok=False,
            message=("No se otorgaron permisos de administrador; el firewall/red no se modificó."),
            cancelled=True,
        )
    detail = ""
    if payload is not None:
        detail = str(payload.get("message") or "")
    if code != 0 or payload is None or not payload.get("success"):
        reason = detail or error_text or f"código de salida {code}"
        return SetupOutcome(
            ok=False,
            message=f"No se pudo configurar el acceso desde la red local: {reason}",
        )

    status = diagnose_lan_access(port, lan_ip, sys.executable)
    if status.needs_attention:
        return SetupOutcome(
            ok=False,
            message=status.warning_message(port)
            or "La configuración de firewall/red no quedó activa.",
            status=status,
        )
    return SetupOutcome(
        ok=True,
        message="Acceso desde la red local configurado correctamente.",
        status=status,
    )


def ensure_lan_ready(port: int, *, timeout: float = DEFAULT_TIMEOUT) -> SetupOutcome:
    """Inspecciona el estado y, si hace falta, aplica la corrección elevada."""
    lan_ip, status = inspect_lan_access(port)
    if not lan_ip or not status.needs_attention:
        return SetupOutcome(
            ok=True,
            message="El acceso desde la red local ya está disponible.",
            status=status,
        )
    return apply_lan_fix(port, lan_ip, timeout=timeout)
