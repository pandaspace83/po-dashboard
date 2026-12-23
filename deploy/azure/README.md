# The cloud server's template (PT-B.1)

The design is [ARCHITECTURE §19](../../docs/ARCHITECTURE.md) and DEC-107. Nothing here has been deployed yet: the first
deployment is the rehearsal in the owner's own Azure account (PT-B.4), with made-up data only.

| File | What it is |
|---|---|
| `main.bicep` | The app's resource group: network and rule, one public address, the VM with its two disks, Key Vault, alerts, budget |
| `backup.bicep` | The backup storage, in a second subscription: only the server's subnet let in, versioning, soft delete, change feed and point-in-time restore, a lock, write access for the server's identity to one container, and its own alerts (changes, and a missed backup) |
| `../compose.production.yaml`, `../caddy/` | The containers on the server: the app and reader of the pilot, and Caddy in front on 443 |
| `entra-app.json`, `SIGN_IN.md` | The app registration for signing in, and the steps for the client's administrator |
| `cloud-init.yaml` | The VM's first start: updates, Docker, the data disk, secrets from the Key Vault into memory, SSH off |
| `*.example.bicepparam` | Placeholders only. The real parameter files live in the private deploy repository |

## Order

1. **Before anything**, once per subscription: register the feature the VM's disk encryption needs, and wait until it
   shows `Registered`:
   `az feature register --namespace Microsoft.Compute --name EncryptionAtHost` then
   `az provider register --namespace Microsoft.Compute`. (Or set `encryptionAtHost` to false and write down why.)
2. Create the two resource groups by hand, with a delete-by date tag for the rehearsal.
3. `az deployment group what-if` and then `create` with `main.bicep` into the app's group. **Incremental mode only.**
   **The client's administrator runs it** (and step 4), as Owner of that group: the templates make role assignments
   and locks, which Contributor may not do (OPEN-55).
4. Deploy `backup.bicep` into the backup subscription's group, giving it main's `vmPrincipalId` and `subnetId` (the subnet is
   the firewall rule: Azure ignores address rules within one region). Whoever deploys it needs the right to join that
   subnet to a service (Network Contributor on it), because the rule crosses subscriptions of one tenant. Its output
   `storageAccountName` goes in the env file as `PO_DASHBOARD_BACKUP_ACCOUNT`. `allowedIps` stays empty, except for the
   minutes the administrator restores from their own computer. The deployment itself raises the change alert once, and the
   missed-backup alert may fire once before the first night's backup if that is more than 36 hours away.
5. The client's administrator registers the sign-in app ([SIGN_IN](SIGN_IN.md)). Someone with the Key Vault Secrets Officer role sets the secrets (`anthropic-api-key`, `graph-certificate-pem`,
   `graph-certificate-thumbprint`, `backup-password`, and for sign-in `entra-certificate-pem`,
   `entra-certificate-thumbprint` and `break-glass-code-secret`), typing each value at a hidden prompt. Add their address to
   `adminIps` for those minutes, then take it out and deploy again; a new deployment replaces the list.
6. Restart the secrets service on the VM (`po-secrets`) and bring the app up from the private deploy repository.

**The break-glass code's secret** is made by the client's administrator on their own computer, never on the server and never
sent to anyone: `python3 -c "import base64,secrets;print(base64.b32encode(secrets.token_bytes(20)).decode())"`. They put it in
the vault as `break-glass-code-secret` and type the same value into the authenticator app on the phone that is kept for
emergencies (as a time-based, 6-digit code). The emergency password is then set in the app, under People.

## Things to know

- **Nobody can sign in to the VM over SSH.** The key it needs at creation is a throwaway, SSH is switched off, and no
  port 22 is open. The client's administrator uses Run Command; the owner's support goes in over Tailscale (§18.12).
- **The server cannot reach anything but HTTPS** (plus Tailscale's two UDP ports and Azure's own host addresses).
  A new outbound need means a new rule here, on purpose.
- **A delete lock sits on the data disk and the backup account.** To tear down, remove the locks first.
- **The key vault name is reserved** for its retention period after a delete; the rehearsal uses 7 days.
- **The first deployment is untested against Azure.** `bicep build` and the template tests pass (TC-OPS-23); whether
  Azure accepts it, and whether the VM's first start works, is what PT-B.4 proves.
