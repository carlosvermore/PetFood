"""Pruebas de la configuración automática de firewall/red al iniciar el ejecutable."""

from __future__ import annotations

import sys
from pathlib import Path

from petfood_desktop import firewall_setup
from petfood_desktop.network_status import FirewallStatus


def _status(*, attention: bool) -> FirewallStatus:
    if attention:
        return FirewallStatus(
            supported=True,
            interface_alias="Wi-Fi",
            profile_name="VERGARA-5G",
            network_category="Public",
            firewall_enabled=True,
            local_rules_allowed=False,
            rule_allows=False,
        )
    return FirewallStatus(
        supported=True,
        interface_alias="Wi-Fi",
        profile_name="VERGARA-5G",
        network_category="Private",
        firewall_enabled=True,
        local_rules_allowed=True,
        rule_allows=True,
    )


def test_firewall_script_exists_and_command_builder():
    script = firewall_setup.firewall_script_path()
    assert script is not None
    assert script.name == "configurar_firewall.ps1"
    assert script.is_file()

    result_file = Path(r"C:\Temp\resultado.json")
    args = firewall_setup.build_configurator_args(
        script,
        8001,
        program_path=r"C:\Program Files\PetFoodHub\PetFoodHub.exe",
        lan_ip="192.168.1.61",
        result_file=result_file,
    )
    assert "-File" in args
    assert "-Json" in args
    assert args[args.index("-Port") + 1] == "8001"
    assert args[args.index("-ProgramPath") + 1] == r"C:\Program Files\PetFoodHub\PetFoodHub.exe"
    assert args[args.index("-LanIp") + 1] == "192.168.1.61"
    assert args[args.index("-ResultFile") + 1] == str(result_file)


def test_should_configure_only_for_frozen_windows_with_lan_host(monkeypatch):
    monkeypatch.setattr(firewall_setup, "is_frozen", lambda: True)
    monkeypatch.setattr(firewall_setup.sys, "platform", "win32")
    assert firewall_setup.should_configure_on_startup("0.0.0.0") is True
    assert firewall_setup.should_configure_on_startup("127.0.0.1") is False

    monkeypatch.setattr(firewall_setup, "is_frozen", lambda: False)
    assert firewall_setup.should_configure_on_startup("0.0.0.0") is False

    monkeypatch.setattr(firewall_setup, "is_frozen", lambda: True)
    monkeypatch.setattr(firewall_setup.sys, "platform", "linux")
    assert firewall_setup.should_configure_on_startup("0.0.0.0") is False


def test_inspect_lan_access_without_lan_ip(monkeypatch):
    monkeypatch.setattr(firewall_setup, "primary_lan_ip", lambda: None)
    lan_ip, status = firewall_setup.inspect_lan_access(8000)
    assert lan_ip is None
    assert status.supported is True
    assert status.needs_attention is False


def test_inspect_lan_access_uses_diagnostic(monkeypatch):
    captured: dict[str, object] = {}

    def fake_diagnose(port: int, lan_ip: str, executable: str) -> FirewallStatus:
        captured.update(port=port, lan_ip=lan_ip, executable=executable)
        return _status(attention=False)

    monkeypatch.setattr(firewall_setup, "primary_lan_ip", lambda: "192.168.1.61")
    monkeypatch.setattr(firewall_setup, "diagnose_lan_access", fake_diagnose)
    lan_ip, status = firewall_setup.inspect_lan_access(8123)
    assert lan_ip == "192.168.1.61"
    assert status.needs_attention is False
    assert captured == {"port": 8123, "lan_ip": "192.168.1.61", "executable": sys.executable}


def test_apply_lan_fix_success_verifies_status(monkeypatch):
    calls: list[int] = []

    def fake_run(*args, **kwargs):
        calls.append(1)
        return 0, {"success": True, "message": "ok"}, "", False

    monkeypatch.setattr(firewall_setup, "run_configurator_elevated", fake_run)
    monkeypatch.setattr(
        firewall_setup, "diagnose_lan_access", lambda *a, **k: _status(attention=False)
    )
    outcome = firewall_setup.apply_lan_fix(8000, "192.168.1.61")
    assert outcome.ok is True
    assert calls == [1]
    assert outcome.status is not None and outcome.status.needs_attention is False


def test_apply_lan_fix_handles_cancel_and_failure(monkeypatch):
    monkeypatch.setattr(
        firewall_setup,
        "run_configurator_elevated",
        lambda *a, **k: (1223, None, "cancelado", True),
    )
    cancelled = firewall_setup.apply_lan_fix(8000, "192.168.1.61")
    assert cancelled.ok is False
    assert cancelled.cancelled is True
    assert "permisos" in cancelled.message.lower()

    monkeypatch.setattr(
        firewall_setup,
        "run_configurator_elevated",
        lambda *a, **k: (1, {"success": False, "message": "sin admin"}, "error", False),
    )
    failed = firewall_setup.apply_lan_fix(8000, "192.168.1.61")
    assert failed.ok is False
    assert "sin admin" in failed.message


def test_apply_lan_fix_fails_if_status_still_needs_attention(monkeypatch):
    monkeypatch.setattr(
        firewall_setup,
        "run_configurator_elevated",
        lambda *a, **k: (0, {"success": True, "message": "ok"}, "", False),
    )
    monkeypatch.setattr(
        firewall_setup, "diagnose_lan_access", lambda *a, **k: _status(attention=True)
    )
    outcome = firewall_setup.apply_lan_fix(8000, "192.168.1.61")
    assert outcome.ok is False
    assert "Firewall" in outcome.message or "firewall" in outcome.message


def test_ensure_lan_ready_skips_elevation_when_already_ok(monkeypatch):
    monkeypatch.setattr(
        firewall_setup,
        "inspect_lan_access",
        lambda port: ("192.168.1.61", _status(attention=False)),
    )
    monkeypatch.setattr(
        firewall_setup,
        "apply_lan_fix",
        lambda *a, **k: (_ for _ in ()).throw(AssertionError("no debería elevarse")),
    )
    outcome = firewall_setup.ensure_lan_ready(8000)
    assert outcome.ok is True


def test_ensure_lan_ready_applies_fix_when_needed(monkeypatch):
    called: list[tuple[int, str]] = []
    monkeypatch.setattr(
        firewall_setup,
        "inspect_lan_access",
        lambda port: ("192.168.1.61", _status(attention=True)),
    )

    def fake_apply(port: int, lan_ip: str, **kwargs) -> firewall_setup.SetupOutcome:
        called.append((port, lan_ip))
        return firewall_setup.SetupOutcome(ok=True, message="listo")

    monkeypatch.setattr(firewall_setup, "apply_lan_fix", fake_apply)
    outcome = firewall_setup.ensure_lan_ready(8000)
    assert outcome.ok is True
    assert called == [(8000, "192.168.1.61")]
