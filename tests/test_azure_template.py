"""The cloud server's template keeps its fences (PT-B.1, ARCHITECTURE 19, DEC-107; TC-OPS-23).

The templates are compiled with the Bicep command and the result is read as data: no Azure account is used and
nothing is deployed. Whether Azure accepts them, and whether the VM's first start works, is the rehearsal's proof
(PT-B.4). The tests need the Bicep command: they look for the BICEP variable, then `bicep` on the path, then
~/.local/bin/bicep. Without it they skip, except where PO_REQUIRE_BICEP=1 (CI sets it), where they fail instead, so a
missing tool can never make the check pass by silence.
"""

from __future__ import annotations

import base64
import hashlib
import json
import os
import re
import shutil
import subprocess
from pathlib import Path
from typing import Any

import pytest
import yaml

AZURE = Path(__file__).resolve().parent.parent / "deploy" / "azure"
OPERATIONS = Path(__file__).resolve().parent.parent / "docs" / "OPERATIONS.md"

# Role definition ids (Microsoft's own, the same in every tenant).
KEY_VAULT_SECRETS_USER = "4633458b-17de-408a-b874-0445c86b69e6"
KEY_VAULT_SECRETS_OFFICER = "b86a8fe4-44ce-4948-aee5-eccb2c155cd7"
STORAGE_BLOB_DATA_CONTRIBUTOR = "ba92f5b4-2d11-453d-a403-e96b0029c9fe"
TOO_MUCH = {
    "Owner": "8e3af657-a8ff-443c-a75c-2fe8c4bcb635",
    "Contributor": "b24988ac-6180-42a0-ab88-20f7382dd24c",
    "User Access Administrator": "18d7d88d-d35e-4fb5-a5c3-7773c20a72d9",
    "Role Based Access Control Administrator": "f58310d9-a9f6-4603-8b55-5e80d3c38e6f",
    "Key Vault Administrator": "00482a5a-887f-4fb3-b363-3b7fe8e74483",
    "Storage Blob Data Owner": "b7e6dc6d-f1e8-4753-8033-0f276bb0955b",
    "Storage Account Contributor": "17d1049b-9a84-46fb-8f53-869881c3d3ab",
}
DOCKER_KEY_FINGERPRINT = "9DC858229FC7DD38854AE2D88D81803C0EBFCD88"  # Docker's published one


@pytest.fixture(scope="module")
def bicep() -> str:
    found = os.environ.get("BICEP") or shutil.which("bicep") or str(Path.home() / ".local" / "bin" / "bicep")
    if found and Path(found).is_file():
        return found
    if os.environ.get("PO_REQUIRE_BICEP") == "1":
        pytest.fail("PO_REQUIRE_BICEP=1 but the Bicep command was not found")
    pytest.skip("the Bicep command is not installed")


def _run(bicep: str, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run([bicep, *args], capture_output=True, text=True, timeout=120, check=False)


def _compile(bicep: str, name: str) -> dict[str, Any]:
    done = _run(bicep, "build", str(AZURE / name), "--stdout")
    assert done.returncode == 0, done.stderr
    assert done.stderr.strip() == "", f"{name} compiles with a warning: {done.stderr}"  # an unknown type is a warning
    template: dict[str, Any] = json.loads(done.stdout)
    return template


@pytest.fixture(scope="module")
def main(bicep: str) -> dict[str, Any]:
    return _compile(bicep, "main.bicep")


@pytest.fixture(scope="module")
def backup(bicep: str) -> dict[str, Any]:
    return _compile(bicep, "backup.bicep")


def _of_type(template: dict[str, Any], kind: str) -> list[dict[str, Any]]:
    return [r for r in template["resources"] if r["type"] == kind]


def _role_ids(template: dict[str, Any], assignment: dict[str, Any]) -> str:
    """The role definition's id in a role assignment, whether written out or held in a variable."""
    expression: str = assignment["properties"]["roleDefinitionId"]
    named = re.search(r"variables\('(\w+)'\)", expression)
    return str(template["variables"][named.group(1)]) if named else expression


def test_both_templates_and_their_examples_compile_without_a_warning(bicep: str) -> None:
    for name in ("main.bicep", "backup.bicep"):
        _compile(bicep, name)
        assert _run(bicep, "lint", str(AZURE / name)).stderr.strip() == ""
    for name in ("main.example.bicepparam", "backup.example.bicepparam"):
        done = _run(bicep, "build-params", str(AZURE / name), "--stdout")
        assert done.returncode == 0, done.stderr
        assert done.stderr.strip() == ""


def test_the_example_parameter_files_hold_only_placeholders() -> None:
    for name in ("main.example.bicepparam", "backup.example.bicepparam"):
        text = (AZURE / name).read_text()
        for address in re.findall(r"[\w.+-]+@[\w.-]+", text):
            assert address.endswith("@example.invalid"), f"{name}: a real-looking address {address}"
        for guid in re.findall(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}", text):
            assert set(guid) <= {"0", "-"}, f"{name}: a real-looking id {guid}"
        assert "BEGIN" not in text and "password" not in text.lower()
    assert "REPLACE" in (AZURE / "main.example.bicepparam").read_text()


def test_only_https_is_let_in_and_no_administration_port_is_open(main: dict[str, Any]) -> None:
    rules = [r["properties"] for r in _of_type(main, "Microsoft.Network/networkSecurityGroups/securityRules")]
    inbound_allow = [r for r in rules if r["direction"] == "Inbound" and r["access"] == "Allow"]
    assert len(inbound_allow) == 1
    assert inbound_allow[0]["protocol"] == "Tcp" and inbound_allow[0]["destinationPortRange"] == "443"
    deny = [r for r in rules if r["direction"] == "Inbound" and r["access"] == "Deny"]
    assert len(deny) == 1 and deny[0]["destinationPortRange"] == "*" and deny[0]["protocol"] == "*"
    assert deny[0]["priority"] > inbound_allow[0]["priority"], "the deny-all must come after the allow"
    text = json.dumps(main)
    assert '"22"' not in text and '"3389"' not in text, "no SSH and no remote desktop rule"
    # The one allow rule is the one a private variant switches off.
    allowing = [r for r in _of_type(main, "Microsoft.Network/networkSecurityGroups/securityRules")
                if r["properties"]["direction"] == "Inbound" and r["properties"]["access"] == "Allow"]
    assert allowing[0]["condition"] == "[parameters('publicHttps')]"


def test_what_is_let_out_is_a_short_fixed_list(main: dict[str, Any]) -> None:
    rules = [r["properties"] for r in _of_type(main, "Microsoft.Network/networkSecurityGroups/securityRules")]
    outbound_allow = [r for r in rules if r["direction"] == "Outbound" and r["access"] == "Allow"]
    allowed = {
        (r["protocol"], r["destinationAddressPrefix"],
         frozenset(r.get("destinationPortRanges") or [r["destinationPortRange"]]))
        for r in outbound_allow
    }
    assert allowed == {
        ("Tcp", "Internet", frozenset({"443"})),
        ("Udp", "Internet", frozenset({"41641", "3478"})),  # Tailscale
        ("*", "168.63.129.16", frozenset({"53", "80", "32526"})),  # Azure's DNS and VM agent
        ("Tcp", "169.254.169.254", frozenset({"80"})),  # the metadata service (the VM's identity)
    }
    deny = [r for r in rules if r["direction"] == "Outbound" and r["access"] == "Deny"]
    assert len(deny) == 1 and deny[0]["destinationPortRange"] == "*"
    assert deny[0]["priority"] > max(r["priority"] for r in outbound_allow)


def test_the_server_has_no_password_no_ssh_key_it_can_use_and_one_address(main: dict[str, Any]) -> None:
    (vm,) = _of_type(main, "Microsoft.Compute/virtualMachines")
    assert vm["identity"] == {"type": "SystemAssigned"}
    profile = vm["properties"]["osProfile"]
    assert profile["linuxConfiguration"]["disablePasswordAuthentication"] is True
    assert "adminPassword" not in profile and "adminPassword" not in json.dumps(main)
    assert vm["properties"]["securityProfile"]["securityType"] == "TrustedLaunch"
    image = vm["properties"]["storageProfile"]["imageReference"]
    assert (image["publisher"], image["offer"], image["sku"]) == ("Canonical", "ubuntu-24_04-lts", "server")
    (address,) = _of_type(main, "Microsoft.Network/publicIPAddresses")
    assert address["sku"] == {"name": "Standard"} and address["properties"]["publicIPAllocationMethod"] == "Static"
    subnet = _of_type(main, "Microsoft.Network/virtualNetworks/subnets")[0]["properties"]
    assert subnet["defaultOutboundAccess"] is False and "networkSecurityGroup" in subnet


def test_the_server_may_only_read_the_key_vault_and_no_one_is_given_more(main: dict[str, Any]) -> None:
    assignments = _of_type(main, "Microsoft.Authorization/roleAssignments")
    assert len(assignments) == 2
    by_role = {_role_ids(main, a): a for a in assignments}
    assert set(by_role) == {KEY_VAULT_SECRETS_USER, KEY_VAULT_SECRETS_OFFICER}
    reader = by_role[KEY_VAULT_SECRETS_USER]
    assert "virtualMachines" in reader["properties"]["principalId"], "the reader is the server's own identity"
    assert reader["scope"].startswith("[resourceId('Microsoft.KeyVault/vaults'"), "scoped to the one vault"
    setter = by_role[KEY_VAULT_SECRETS_OFFICER]
    assert "condition" in setter, "a person is given the setting role only when one is named"
    assert "virtualMachines" not in setter["properties"]["principalId"]
    text = json.dumps(main)
    for role, guid in TOO_MUCH.items():
        assert guid not in text, f"{role} is given somewhere"


def test_the_key_vault_cannot_be_purged_and_only_the_servers_subnet_reaches_it(main: dict[str, Any]) -> None:
    (vault,) = _of_type(main, "Microsoft.KeyVault/vaults")
    props = vault["properties"]
    assert props["enableRbacAuthorization"] is True and "accessPolicies" not in props
    assert props["enableSoftDelete"] is True and props["enablePurgeProtection"] is True
    assert props["networkAcls"]["defaultAction"] == "Deny" and props["networkAcls"]["bypass"] == "None"
    assert len(props["networkAcls"]["virtualNetworkRules"]) == 1
    (subnet,) = _of_type(main, "Microsoft.Network/virtualNetworks/subnets")
    assert {"service": "Microsoft.KeyVault"} in subnet["properties"]["serviceEndpoints"]


def test_the_data_disk_is_locked_and_has_no_network_access(main: dict[str, Any]) -> None:
    (disk,) = _of_type(main, "Microsoft.Compute/disks")
    assert disk["properties"]["networkAccessPolicy"] == "DenyAll"
    assert disk["properties"]["publicNetworkAccess"] == "Disabled"
    (lock,) = _of_type(main, "Microsoft.Authorization/locks")
    assert lock["properties"]["level"] == "CanNotDelete"
    assert lock["scope"].startswith("[resourceId('Microsoft.Compute/disks'")
    (vm,) = _of_type(main, "Microsoft.Compute/virtualMachines")
    (attached,) = vm["properties"]["storageProfile"]["dataDisks"]
    assert attached["createOption"] == "Attach" and attached["deleteOption"] == "Detach"


def test_the_alerts_and_the_budget_reach_the_people_named(main: dict[str, Any]) -> None:
    assert len(_of_type(main, "Microsoft.Insights/actionGroups")) == 1
    assert len(_of_type(main, "Microsoft.Insights/metricAlerts")) == 1
    assert len(_of_type(main, "Microsoft.Insights/activityLogAlerts")) == 2
    (budget,) = _of_type(main, "Microsoft.Consumption/budgets")
    assert budget["properties"]["timeGrain"] == "Monthly"
    for alert in _of_type(main, "Microsoft.Insights/activityLogAlerts"):
        assert alert["properties"]["actions"]["actionGroups"], "an alert with nobody to tell is no alert"
    assert main["parameters"]["alertEmails"]["minLength"] == 1


def test_the_first_start_file_keeps_its_fences() -> None:
    text = (AZURE / "cloud-init.yaml").read_text()
    template = (AZURE / "main.bicep").read_text()
    # The two words main.bicep fills in are there, and main.bicep fills in both.
    for word in ("__KEY_VAULT_NAME__", "__TIME_ZONE__"):
        assert word in text and f"'{word}'" in template
    assert set(re.findall(r"__[A-Z_]+__", text)) == {"__KEY_VAULT_NAME__", "__TIME_ZONE__"}
    # No administration door: SSH off and masked, no password, no root login.
    assert "ssh_pwauth: false" in text and "disable_root: true" in text
    assert "[ systemctl, mask, ssh.socket, ssh.service ]" in text
    # An existing data disk is never formatted.
    assert re.search(r"overwrite: false", text)
    # Only https, except the metadata service's own address and the line that turns apt's http into https.
    for line in text.splitlines():
        if "http://" in line:
            assert "169.254.169.254" in line or "sed -i" in line or line.lstrip().startswith("#"), line
    # Nothing is run straight from the internet, nothing is fetched without checking, nothing is traced.
    assert not re.search(r"\|\s*(sudo\s+)?(ba)?sh\b", text)
    assert "--insecure" not in text and not re.search(r"curl[^\n]* -k\b", text) and "set -x" not in text
    # The secrets go to memory, in the pilot's layout, and are never printed.
    assert "DEST=/run/po-dashboard/secrets" in text and "chmod 0400" in text and "chmod 0500" in text
    assert 'echo "$TOKEN"' not in text and "echo \"$value\"" not in text
    # The token goes only to the vault's own address.
    assert 'case "$id" in "https://$VAULT.vault.azure.net/secrets/"*)' in text
    assert "Before=docker.service" in text


def test_only_root_and_the_app_may_ask_azure_who_the_server_is() -> None:
    """DEF-064: Caddy faces the internet on the host's network, and the server's identity reads every secret. The app's
    user may ask (DEC-111): restic signs in to the backups with it, and the app already holds every secret. What the
    rules do is checked for real by scripts/fence_check.sh (Linux, in CI)."""
    first_start = yaml.safe_load((AZURE / "cloud-init.yaml").read_text())
    files = {f["path"]: f["content"] for f in first_start["write_files"]}
    rules = files["/etc/po-fence.nft"]
    assert "ip daddr 169.254.169.254 meta skuid != { 0, 10001 } counter reject" in rules
    assert "10002" not in rules.split("chain out")[1], "Caddy's user is never let through"
    assert "ip daddr 168.63.129.16 tcp dport { 80, 32526 } meta skuid != 0 counter reject" in rules
    unit = files["/etc/systemd/system/po-fence.service"]
    assert "ExecStart=/usr/sbin/nft -f /etc/po-fence.nft" in unit and "Before=docker.service" in unit
    assert "RequiredBy=docker.service" in unit, "no fence, no containers"
    assert "nftables" in first_start["packages"]
    started = [line[-1] for line in first_start["runcmd"] if line[:3] == ["systemctl", "enable", "--now"]]
    assert started.index("po-fence.service") < started.index("docker.service")


def test_the_docker_key_in_the_first_start_file_is_dockers() -> None:
    """The armoured key is parsed and its fingerprint compared with the one Docker publishes, so the file cannot
    quietly carry another key that would let someone else's packages be installed."""
    text = (AZURE / "cloud-init.yaml").read_text()
    block = re.search(r"-----BEGIN PGP PUBLIC KEY BLOCK-----\n(.*?)-----END PGP PUBLIC KEY BLOCK-----", text, re.DOTALL)
    assert block
    lines = [ln.strip() for ln in block.group(1).splitlines()]
    body = "".join(ln for ln in lines if ln and not ln.startswith(("Version", "Comment", "=")))
    data = base64.b64decode(body)
    fingerprints: list[str] = []
    i = 0
    while i < len(data):
        header = data[i]
        assert header & 0x80
        i += 1
        if header & 0x40:  # the new packet format
            tag, first = header & 0x3F, data[i]
            if first < 192:
                length, i = first, i + 1
            elif first < 224:
                length, i = ((first - 192) << 8) + data[i + 1] + 192, i + 2
            else:
                length, i = int.from_bytes(data[i + 1 : i + 5], "big"), i + 5
        else:  # the old one
            tag, size = (header >> 2) & 0xF, {0: 1, 1: 2, 2: 4}[header & 3]
            length, i = int.from_bytes(data[i : i + size], "big"), i + size
        packet, i = data[i : i + length], i + length
        if tag == 6:  # a primary public key
            # OpenPGP defines a key's fingerprint as a SHA-1; it names the key, it guards nothing.
            digest = hashlib.sha1(b"\x99" + len(packet).to_bytes(2, "big") + packet, usedforsecurity=False)
            fingerprints.append(digest.hexdigest().upper())
    assert fingerprints == [DOCKER_KEY_FINGERPRINT]


def test_the_backup_storage_cannot_be_reached_or_damaged_from_the_server(backup: dict[str, Any]) -> None:
    (account,) = _of_type(backup, "Microsoft.Storage/storageAccounts")
    props = account["properties"]
    assert props["allowBlobPublicAccess"] is False and props["supportsHttpsTrafficOnly"] is True
    assert props["minimumTlsVersion"] == "TLS1_2"
    assert props["networkAcls"]["defaultAction"] == "Deny" and props["networkAcls"]["bypass"] == "None"
    assert props["allowSharedKeyAccess"] is False and "allowSharedKeyAccess" not in backup["parameters"], \
        "no key exists, and no parameter can make one (TC-OPS-28)"
    (blob,) = _of_type(backup, "Microsoft.Storage/storageAccounts/blobServices")
    assert blob["properties"]["isVersioningEnabled"] is True
    assert blob["properties"]["deleteRetentionPolicy"]["enabled"] is True
    assert blob["properties"]["containerDeleteRetentionPolicy"]["enabled"] is True
    assert backup["parameters"]["recoveryDays"]["defaultValue"] == 35
    (container,) = _of_type(backup, "Microsoft.Storage/storageAccounts/blobServices/containers")
    assert container["properties"]["publicAccess"] == "None"
    (lock,) = _of_type(backup, "Microsoft.Authorization/locks")
    assert lock["properties"]["level"] == "CanNotDelete"
    assert lock["scope"].startswith("[resourceId('Microsoft.Storage/storageAccounts'")
    assert _of_type(backup, "Microsoft.Storage/storageAccounts/managementPolicies") == [], \
        "Azure counts a version's age from its first write, so such a rule removes what was just deleted (DEF-077)"


def test_the_server_may_write_into_one_container_and_nothing_else_of_the_backups(backup: dict[str, Any]) -> None:
    (assignment,) = _of_type(backup, "Microsoft.Authorization/roleAssignments")
    assert _role_ids(backup, assignment) == STORAGE_BLOB_DATA_CONTRIBUTOR
    assert assignment["scope"].startswith("[resourceId('Microsoft.Storage/storageAccounts/blobServices/containers'")
    text = json.dumps(backup)
    for role, guid in TOO_MUCH.items():
        assert guid not in text, f"{role} is given somewhere"


def _rule(backup: dict[str, Any], ending: str) -> dict[str, Any]:
    (rule,) = [r for r in _of_type(backup, "Microsoft.Insights/scheduledQueryRules") if ending in r["name"]]
    return rule


def _query(backup: dict[str, Any], ending: str) -> str:
    rule = _rule(backup, ending)
    (criterion,) = rule["properties"]["criteria"]["allOf"]
    name = re.search(r"variables\('(\w+)'\)", criterion["query"])
    assert name
    return str(backup["variables"][name.group(1)])


def test_only_the_servers_subnet_is_let_in_and_the_server_has_a_way_there(
    main: dict[str, Any], backup: dict[str, Any]
) -> None:
    """Azure ignores address rules for requests from the storage's own region, so the subnet is the rule (OPEN-59)."""
    (subnet,) = _of_type(main, "Microsoft.Network/virtualNetworks/subnets")
    assert {"service": "Microsoft.Storage"} in subnet["properties"]["serviceEndpoints"]
    assert {"service": "Microsoft.KeyVault"} in subnet["properties"]["serviceEndpoints"]
    assert main["outputs"]["subnetId"]["value"].startswith("[resourceId('Microsoft.Network/virtualNetworks/subnets'")
    (account,) = _of_type(backup, "Microsoft.Storage/storageAccounts")
    acls = account["properties"]["networkAcls"]
    assert acls["defaultAction"] == "Deny" and acls["bypass"] == "None"
    assert acls["virtualNetworkRules"] == [{"id": "[parameters('serverSubnetId')]", "action": "Allow"}]
    assert backup["parameters"]["serverSubnetId"]["minLength"] == 1, "an empty id would lock the server out silently"
    assert backup["parameters"]["allowedIps"]["defaultValue"] == [], "no address unless the administrator adds one"


def test_a_wiped_container_can_be_brought_back_in_one_step(backup: dict[str, Any]) -> None:
    """Point-in-time restore needs versioning, change feed and soft delete, and a window shorter than soft delete."""
    (blob,) = _of_type(backup, "Microsoft.Storage/storageAccounts/blobServices")
    props = blob["properties"]
    assert props["isVersioningEnabled"] is True
    assert props["changeFeed"] == {"enabled": True, "retentionInDays": "[parameters('recoveryDays')]"}
    assert props["restorePolicy"] == {"enabled": True, "days": "[sub(parameters('recoveryDays'), 1)]"}
    assert props["deleteRetentionPolicy"]["days"] == "[parameters('recoveryDays')]"
    assert props["containerDeleteRetentionPolicy"]["days"] == "[parameters('recoveryDays')]"
    days = backup["parameters"]["recoveryDays"]
    assert days["defaultValue"] == 35 and days["minValue"] >= 2


def test_a_night_without_a_backup_is_reported_from_a_log_the_server_cannot_reach(backup: dict[str, Any]) -> None:
    (workspace,) = _of_type(backup, "Microsoft.OperationalInsights/workspaces")
    assert workspace["properties"]["retentionInDays"] == "[parameters('logDays')]"
    assert workspace["properties"]["workspaceCapping"]["dailyQuotaGb"] > 0, "a runaway log must not run up the bill"
    (setting,) = _of_type(backup, "Microsoft.Insights/diagnosticSettings")
    assert setting["scope"].startswith("[resourceId('Microsoft.Storage/storageAccounts/blobServices'")
    assert setting["properties"]["logs"] == [
        {"category": "StorageWrite", "enabled": True}, {"category": "StorageDelete", "enabled": True},
    ], "writes and deletes, never what was read"
    assert "metrics" not in setting["properties"]
    props = _rule(backup, "-backup-missed")["properties"]
    assert props["enabled"] is True
    (scope,) = props["scopes"]
    assert scope.startswith("[resourceId('Microsoft.OperationalInsights/workspaces'")
    (criterion,) = props["criteria"]["allOf"]
    assert (criterion["operator"], criterion["threshold"]) == ("LessThan", 1)
    assert criterion["metricMeasureColumn"] == "Writes"
    assert props["evaluationFrequency"] == "PT15M", "the lowest frequency Azure lists, $0.50 a month"
    assert props["windowSize"] == "P2D", "Azure takes fixed windows only: 36 hours is not one of them (DEF-078)"
    assert props["muteActionsDuration"] == "P1D" and props["autoMitigate"] is False, "one email a day, not 96"
    assert backup["parameters"]["missedBackupHours"]["defaultValue"] == 36
    assert props["actions"]["actionGroups"], "an alert with nobody to tell is no alert"
    query = _query(backup, "-backup-missed")
    assert "isfuzzy=true" in query, "a log that does not exist yet counts as no writes"
    assert "summarize Writes = count()" in query and "ago({0}h)" in query
    assert all(f"''{name}''" in query for name in ("PutBlob", "PutBlock", "PutBlockList"))


def test_anyone_turning_the_protection_or_the_alerts_off_is_reported(backup: dict[str, Any]) -> None:
    (group,) = _of_type(backup, "Microsoft.Insights/actionGroups")
    (loop,) = group["properties"]["copy"]  # one receiver for each address in alertEmails
    assert loop["name"] == "emailReceivers" and loop["count"] == "[length(parameters('alertEmails'))]"
    assert backup["parameters"]["alertEmails"]["minLength"] == 1
    (alert,) = _of_type(backup, "Microsoft.Insights/activityLogAlerts")
    assert alert["properties"]["actions"]["actionGroups"]
    assert alert["properties"]["scopes"] == ["[resourceGroup().id]"]
    watched = set(backup["variables"]["watchedOperations"])
    assert {
        "Microsoft.Storage/storageAccounts/write",  # the firewall, shared key and TLS settings
        "Microsoft.Storage/storageAccounts/blobServices/write",  # versioning, soft delete, change feed, restore
        "Microsoft.Storage/storageAccounts/managementPolicies/write",
        "Microsoft.Storage/storageAccounts/restoreBlobRanges/action",
        "Microsoft.Authorization/locks/delete",
        "Microsoft.Authorization/roleAssignments/write",
        "Microsoft.Insights/diagnosticSettings/delete",  # silencing the log
        "Microsoft.Insights/scheduledQueryRules/delete",  # silencing the alert
        "Microsoft.OperationalInsights/workspaces/delete",
        "Microsoft.Insights/activityLogAlerts/delete",  # silencing this very alert
        "Microsoft.Insights/actionGroups/write",  # sending the emails to somebody else
    } <= watched


def test_a_server_that_deletes_the_backups_and_keeps_writing_is_reported(backup: dict[str, Any]) -> None:
    """The missed-backup alert stays quiet while anything is written, so deletes have their own (DEF-079)."""
    props = _rule(backup, "-backup-deleted")["properties"]
    assert props["enabled"] is True and props["severity"] == 0
    assert (props["windowSize"], props["evaluationFrequency"]) == ("P1D", "PT15M")
    assert props["muteActionsDuration"] == "P1D" and props["autoMitigate"] is False
    assert props["actions"]["actionGroups"]
    (criterion,) = props["criteria"]["allOf"]
    assert criterion["operator"] == "GreaterThanOrEqual" and criterion["metricMeasureColumn"] == "Deleted"
    assert criterion["threshold"] == "[parameters('deletedFilesLimit')]"
    query = _query(backup, "-backup-deleted")
    assert "isfuzzy=true" in query, "a log that does not exist yet is no deletes, not an error"
    assert "DeleteBlob" in query and "DeleteContainer" in query
    assert "/data/" in query and "Containers * {" in query, "one deleted container reaches the limit alone"


def test_a_new_role_a_command_or_a_disk_copy_on_the_server_is_reported(main: dict[str, Any]) -> None:
    assert {
        "Microsoft.Authorization/roleAssignments/write",
        "Microsoft.Compute/virtualMachines/runCommand/action",
        "Microsoft.Compute/virtualMachines/extensions/write",
        "Microsoft.Compute/disks/write",
        "Microsoft.Compute/snapshots/write",
        "Microsoft.Insights/activityLogAlerts/delete",
        "Microsoft.Insights/actionGroups/write",
    } <= set(main["variables"]["watchedOperations"])


def test_the_backup_template_still_gives_the_server_no_more_than_one_container(backup: dict[str, Any]) -> None:
    """Nothing PT-B.3.3 added widens the server's rights: one role only, and no key or shared access signature."""
    assert len(_of_type(backup, "Microsoft.Authorization/roleAssignments")) == 1
    text = json.dumps(backup).lower()
    for word in ("sasurl", "listkeys", "primarykey", "connectionstring", 'allowsharedkeyaccess": true'):
        assert word not in text


def _runbook() -> str:
    text = OPERATIONS.read_text(encoding="utf-8")
    return text[text.index("## 20. The cloud server"):]


def test_the_runbook_explains_every_alert_the_templates_make(main: dict[str, Any], backup: dict[str, Any]) -> None:
    """An alert nobody can look up is an alert nobody acts on (PT-B.3.4, TC-OPS-29)."""
    kinds = ("Microsoft.Insights/metricAlerts", "Microsoft.Insights/activityLogAlerts",
             "Microsoft.Insights/scheduledQueryRules", "Microsoft.Consumption/budgets")
    names = set()
    for template in (main, backup):
        for kind in kinds:
            for resource in _of_type(template, kind):
                found = re.search(r"\{0\}(-[a-z-]+)", resource["name"])
                assert found, f"{kind}: a name this test cannot read: {resource['name']}"
                names.add(found.group(1))
    assert len(names) >= 7, names  # cpu, health, changes, monthly; missed, backup-changes, backups-monthly
    text = _runbook()
    for name in sorted(names):
        assert f"`{name}`" in text, f"the runbook does not explain the alert {name}"


def test_the_runbook_gets_the_restore_commands_and_their_order_right() -> None:
    from po_dashboard.ops import offsite

    text = _runbook()
    assert f"/run/secrets/{offsite.PASSWORD_SECRET}" in text
    for command in ("po-dashboard restore --from-restic azure:restic:/ --password-file", "--into", "--snapshot",
                    "po-dashboard backup-now", "az storage blob restore", "--time-to-restore",
                    "az storage container restore", "--deleted-version", "blobRestoreStatus"):
        assert command in text, f"the runbook does not give {command}"
    cli = (OPERATIONS.parent.parent / "src" / "po_dashboard" / "cli.py").read_text(encoding="utf-8")
    for flag in ("--from-restic", "--password-file", "--snapshot", "--into"):
        assert f'"{flag}"' in cli, f"the runbook uses {flag}, which the command does not have"
    # Microsoft: a container removed with Delete Container cannot come back by point-in-time restore: undelete first
    assert text.index("undelete it first") < text.index("point-in-time restore.")
    assert "Never make a new repository by hand" in text
    assert "Never change `backup-password`" in text, "a new one locks the app out of every copy (DEF-081)"
    assert "az role assignment delete" in text, "a stolen server's sign-in outlives the server (DEF-081)"
    assert "34 days" in text and "35 days" in text, "the two windows (restore 34, soft delete 35) must both be named"
