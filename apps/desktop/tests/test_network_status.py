"""Pruebas del diagnóstico de firewall y perfiles de red para el acceso LAN."""

from __future__ import annotations

from petfood_desktop import network_status
from petfood_desktop.network_status import FirewallStatus

EXE = r"C:\Program Files\PetFoodHub\PetFoodHub.exe"


def _rule(*parts: str) -> str:
    return "v2.33|" + "|".join(parts) + "|"


def test_firewall_rule_command_targets_port_and_all_profiles():
    command = network_status.firewall_rule_command(8000)
    assert "New-NetFirewallRule" in command
    assert "LocalPort 8000" in command
    assert "-Profile Any" in command
    assert "-Direction Inbound" in command


def test_rule_allows_matches_port_and_profile():
    port_rule = _rule(
        "Action=Allow",
        "Active=TRUE",
        "Dir=In",
        "Protocol=6",
        "Profile=Public",
        "LPort=8000",
        "Name=PetFood API LAN",
    )
    assert network_status._rule_allows(port_rule, 8000, EXE, "Public") is True
    assert network_status._rule_allows(port_rule, 8001, EXE, "Public") is False
    assert network_status._rule_allows(port_rule, 8000, EXE, "Private") is False

    any_profile_rule = _rule("Action=Allow", "Active=TRUE", "Dir=In", "Protocol=6", "LPort=8000")
    assert network_status._rule_allows(any_profile_rule, 8000, EXE, "Private") is True

    range_rule = _rule(
        "Action=Allow",
        "Active=TRUE",
        "Dir=In",
        "Protocol=6",
        "Profile=Any",
        "LPort=8000-8010",
    )
    assert network_status._rule_allows(range_rule, 8005, EXE, "Public") is True
    assert network_status._rule_allows(range_rule, 8011, EXE, "Public") is False


def test_rule_allows_only_counts_rules_for_the_target_executable():
    python_rule = _rule(
        "Action=Allow",
        "Active=TRUE",
        "Dir=In",
        "Protocol=6",
        "Profile=Public",
        "LPort=8000",
        r"App=C:\Python312\python.exe",
    )
    assert network_status._rule_allows(python_rule, 8000, EXE, "Public") is False
    assert (
        network_status._rule_allows(python_rule, 8000, r"C:\Python312\python.exe", "Public") is True
    )

    program_rule = _rule(
        "Action=Allow",
        "Active=TRUE",
        "Dir=In",
        "Profile=Any",
        f"App={EXE}",
    )
    assert network_status._rule_allows(program_rule, 8000, EXE, "Public") is True

    package_rule = _rule(
        "Action=Allow",
        "Active=TRUE",
        "Dir=In",
        "Profile=Domain",
        "Profile=Private",
        "Profile=Public",
        "PFN=Microsoft.WindowsStore_8wekyb3d8bbwe",
    )
    assert network_status._rule_allows(package_rule, 8000, EXE, "Public") is False

    service_rule = _rule(
        "Action=Allow",
        "Active=TRUE",
        "Dir=In",
        "Protocol=6",
        "LPort=8000",
        "Svc=SharedAccess",
    )
    assert network_status._rule_allows(service_rule, 8000, EXE, "Public") is False


def test_rule_allows_rejects_inactive_blocked_or_udp_rules():
    base = ("Active=TRUE", "Dir=In", "Action=Allow", "Protocol=6", "Profile=Public", "LPort=8000")
    variants = [
        _rule("Active=FALSE", "Dir=In", "Action=Allow", "Protocol=6", "LPort=8000"),
        _rule("Active=TRUE", "Dir=In", "Action=Block", "Protocol=6", "LPort=8000"),
        _rule("Active=TRUE", "Dir=Out", "Action=Allow", "Protocol=6", "LPort=8000"),
        _rule("Active=TRUE", "Dir=In", "Action=Allow", "Protocol=17", "LPort=8000"),
    ]
    assert network_status._rule_allows(_rule(*base), 8000, EXE, "Public") is True
    for raw in variants:
        assert network_status._rule_allows(raw, 8000, EXE, "Public") is False


def test_warning_message_depends_on_rule_profile_and_firewall_state():
    blocked = FirewallStatus(
        supported=True,
        interface_alias="Wi-Fi",
        profile_name="VERGARA-5G",
        network_category="Public",
        firewall_enabled=True,
        rule_allows=False,
    )
    message = blocked.warning_message(8000)
    assert message is not None
    assert "Pública" in message
    assert "TCP 8000" in message
    assert "VERGARA-5G" in message
    assert blocked.needs_attention is True

    allowed = FirewallStatus(
        supported=True,
        network_category="Public",
        firewall_enabled=True,
        rule_allows=True,
    )
    assert allowed.warning_message(8000) is None

    disabled = FirewallStatus(
        supported=True,
        network_category="Public",
        firewall_enabled=False,
        rule_allows=False,
    )
    assert disabled.warning_message(8000) is None

    unknown = FirewallStatus(supported=True, error="No se pudo consultar")
    assert unknown.warning_message(8000) is None

    private_blocked = FirewallStatus(
        supported=True,
        profile_name="Casa",
        network_category="Private",
        firewall_enabled=True,
        rule_allows=False,
    )
    private_message = private_blocked.warning_message(8000)
    assert private_message is not None
    assert "Privada" not in private_message
    assert "Casa" in private_message


def test_local_rules_disabled_profile_reports_remediation():
    ignored = FirewallStatus(
        supported=True,
        interface_alias="Wi-Fi",
        profile_name="VERGARA-5G",
        network_category="Public",
        firewall_enabled=True,
        local_rules_allowed=False,
        rule_allows=False,
    )
    message = ignored.warning_message(8000)
    assert message is not None
    assert "no aplica reglas locales" in message
    assert "márcala como Privada" in message
    assert ignored.remediation_command(8000) == (
        'Set-NetConnectionProfile -InterfaceAlias "Wi-Fi" -NetworkCategory Private'
    )

    private_ignored = FirewallStatus(
        supported=True,
        interface_alias="Ethernet",
        profile_name="Casa",
        network_category="Private",
        firewall_enabled=True,
        local_rules_allowed=False,
        rule_allows=False,
    )
    assert private_ignored.remediation_command(8000) == (
        "Set-NetFirewallProfile -Profile Private -AllowLocalFirewallRules True"
    )

    allowed = FirewallStatus(
        supported=True,
        network_category="Public",
        firewall_enabled=True,
        local_rules_allowed=True,
        rule_allows=False,
    )
    assert allowed.remediation_command(8000) == network_status.firewall_rule_command(8000)
    assert "reglas locales" not in (allowed.warning_message(8000) or "")

    assert network_status._as_bool(True) is True
    assert network_status._as_bool("false") is False
    assert network_status._as_bool("yes") is True
    assert network_status._as_bool(None) is None
