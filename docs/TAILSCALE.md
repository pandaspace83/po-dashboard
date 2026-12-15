# The pilot's private access: Tailscale (GL-5, ARCHITECTURE 18.1 and 18.3)

The app is **not on the public internet**. It listens on `127.0.0.1:8000` inside the PC's WSL machine. Tailscale, on the
same machine, publishes it over HTTPS to **the client's own tailnet** (a private network of the company's own devices),
and people sign in to that tailnet with their **Microsoft 365 accounts**. Only then do they reach the app's own sign-in
page. Two locks: the tailnet's sign-in (Microsoft, with the company's MFA) and the app's own sign-in, lockout and audit.

> **Status (2026-12-04):** written from Tailscale's documentation; the script `deploy/tailscale-setup.sh` has not yet
> run against a real tailnet. It is tried for the first time in the hour at the PC (OPERATIONS 17 C4). Plans, limits
> and screen names change: check the plan below against the number of people before the visit.

## What the company's Microsoft 365 administrator does (once, about 15 minutes)

1. Create the company's tailnet at login.tailscale.com by signing in with a company Microsoft account, so the
   tailnet belongs to the company's own sign-in domain. **The tailnet must be owned by the client** (DEC-100): the
   client opens the account, and the client's administrator is its owner.
2. In the admin console: turn on **MagicDNS**, and turn on **HTTPS certificates** (DNS page). Without the second, the
   app has no `https://` name.
3. **Access controls:** allow only the people who should reach the app to reach this one machine, on port 443. A
   starting policy is in "The policy" below.
4. **Settings → Keys:** keep the default key expiry for people; for the PC itself, the administrator may turn key
   expiry off for that one device so the app does not drop off the tailnet in six months; write down the decision.
5. **Device approval** (if the plan has it): on, so a new device cannot join without the administrator.
6. **Plan:** a paid business plan, priced per person each month. Tailscale's free Personal plan is for non-commercial
   use only, and a tailnet on the company's own domain counts as business use (Tailscale's pricing page, read
   2026-12-15; OPEN-54). Count the people who will use the app, plus the owner for support.

## What we do at the PC (after `install.sh`)

```
sudo /opt/po-dashboard/tailscale-setup.sh        # installs, asks for the Microsoft sign-in once, publishes, checks
sudo /opt/po-dashboard/tailscale-setup.sh --check   # only checks; run it after any change
```

The script ends with the machine's name on the tailnet, for example `po-dashboard.tail1234.ts.net`. **That name must be
the one given to `install.sh` as `--host`**; the app answers only that name, so a mismatch shows as a refusal on every
page. If it differs, run `install.sh` again with the right `--host` (it keeps every secret).

It never turns on **Funnel**, Tailscale's way of opening an app to the whole internet, and checks that it is off.

## The policy (a starting point for the administrator's access controls)

```json
{
  "groups": { "group:purchasing": ["buyer1@company.example", "buyer2@company.example", "admin@company.example"] },
  "tagOwners": { "tag:po-dashboard": ["admin@company.example"] },
  "acls": [ { "action": "accept", "src": ["group:purchasing"], "dst": ["tag:po-dashboard:443"] } ]
}
```

and the PC is given the tag with `tailscale up --advertise-tags=tag:po-dashboard` by the administrator (tags need the
administrator's approval). Everything not allowed is refused, including the PC reaching anyone else.

## Support from home (optional; OPERATIONS 18 and the client's written OK, A6)

For the first weeks the owner may look after the pilot from home. The administrator turns it on and off, and it ends on
a date they set. Two parts, both off by default:

1. On the PC: `install.sh ... --enable-support-access` (a user `po-support` who can run five fixed commands as root and
   nothing else), then `tailscale-setup.sh --support-ssh on`.
2. In the access controls, an SSH rule that lets only the owner in, only as that user, and asks for a fresh sign-in:

```json
"ssh": [
  { "action": "check", "checkPeriod": "12h", "src": ["owner@example.com"], "dst": ["tag:po-dashboard"], "users": ["po-support"] }
]
```

(`owner@example.com` is the owner's own sign-in, invited to the tailnet as a guest or user.) **On the end date:** remove
that rule, run `tailscale-setup.sh --support-ssh off` and `install.sh ... --disable-support-access`; any one of the three
ends it. Put the end date in the company calendar when the support is agreed.

## Checks (OPERATIONS 17 C4)

1. From a laptop on the tailnet: `https://<the name>/` opens the app's sign-in page.
2. From a phone **off** the tailnet (mobile data, Tailscale not installed): the same address does **not** open.
3. On the PC: `tailscale funnel status` says nothing is on; the app listens on `127.0.0.1` only.
4. After a Windows restart (C5): `deploy/windows/check-after-restart.ps1` passes without anyone starting anything.

## Switching it off

`sudo tailscale serve reset` stops publishing the app; `sudo tailscale down` takes the PC off the tailnet; the
administrator removes the device in the admin console.
