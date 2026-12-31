# PO Dashboard: what the client's administrator sets up

Written for the person who administers the company's Microsoft 365 and pays for its Anthropic account. It is the
written version of OPERATIONS §17 part B and the Anthropic key in part A. **Nothing here gives the app more than it
needs: it can read one mailbox, and nothing else, in Microsoft 365. It cannot send, move or delete mail.**

You will hand over five things at the end (step 5). None of them is anyone's password. Steps 1 and 3 need a Global
Administrator, or an Application Administrator plus an Exchange Administrator.

> **Status (2026-12-30):** steps 1 to 3 were followed on a real tenant and worked, with two corrections, now made here:
> the Exchange module had to be installed first, and step 2 needs the PC's Ubuntu, so it comes after Ubuntu is installed
> (do steps 1 and 3 first: the mailbox limit can take an hour). Microsoft renames screens from time to time. If a name below differs, the aim of each step is stated so you
> can find its equivalent, and please tell us what you saw so this page is corrected.

## 1. Register the app (Microsoft Entra admin centre)

1. **Identity → Applications → App registrations → New registration.** Name: `PO Dashboard`. Supported account types:
   **this organisation only**. Leave the redirect address empty. Register.
2. On the new app's **Overview** page, copy two ids: **Application (client) ID** and **Directory (tenant) ID**.
3. **API permissions: remove the default `User.Read`, so the list is empty, and add nothing.** In particular do not grant
   Microsoft Graph `Mail.Read` there: that grant covers every mailbox in the company and would override the one-mailbox
   limit in step 3. The app's only access is the Exchange role given in step 3.
4. Find the app's **service principal**: **Identity → Applications → Enterprise applications**, search `PO Dashboard`,
   open it, and copy its **Object ID** (this is a different id from the app registration's own Object ID).

## 2. Make the app's certificate (a computer with `openssl`, for example the PC's Ubuntu)

The app proves who it is with a certificate instead of a password. Keep the private key to yourself until step 5.

```
openssl req -x509 -newkey rsa:3072 -nodes -keyout po-key.pem -out po-cert.pem -days 730 -subj "/CN=PO Dashboard"
cat po-key.pem po-cert.pem > graph-certificate-pem
openssl x509 -in po-cert.pem -noout -fingerprint -sha1
```

- Upload **po-cert.pem** in the app registration: **Certificates & secrets → Certificates → Upload certificate**.
  (Never upload the key.)
- The last command prints a fingerprint such as `SHA1 Fingerprint=AB:CD:...`. That is the **thumbprint**.
- Write the certificate's expiry (two years from today) in the company calendar, with "make a new certificate" a month
  before. The app stops reading mail the day the certificate expires.

## 3. Limit the app to the purchasing mailbox (Exchange Online PowerShell)

If `Connect-ExchangeOnline` is not recognised, run `Install-Module ExchangeOnlineManagement -Scope CurrentUser` first.

```
Connect-ExchangeOnline
New-ServicePrincipal -AppId <Application (client) ID> -ObjectId <service principal Object ID> -DisplayName "PO Dashboard"
New-ManagementScope -Name "PO Dashboard mailbox" -RecipientRestrictionFilter "PrimarySmtpAddress -eq 'purchasing@yourcompany.example'"
New-ManagementRoleAssignment -App "PO Dashboard" -Role "Application Mail.Read" -CustomResourceScope "PO Dashboard mailbox"
```

Then check both sides (a change can take up to an hour to apply):

```
Test-ServicePrincipalAuthorization -Identity "PO Dashboard" -Resource purchasing@yourcompany.example
Test-ServicePrincipalAuthorization -Identity "PO Dashboard" -Resource someone.else@yourcompany.example
```

The first must say it is **allowed** (`InScope` true) and the second **not**. Send us both results. The install repeats
this check from the app's side and will not start reading mail unless the second mailbox is refused.

## 4. The Anthropic account (Claude)

1. In the company's own Anthropic console, create an **API key** named `po-dashboard`.
2. In the console's **limits** (billing) settings, set a **monthly spend limit** you are comfortable with, and a
   notification at half of it. The app also has a daily token ceiling of its own, but yours is the one that cannot be
   changed from our side.
3. Keep the key where only you can see it until step 5. It starts `sk-ant-`.

## 5. What you hand over (typed or pasted at the PC, never by email or chat)

| What | Secret? | Where it comes from |
|---|---|---|
| Application (client) ID and Directory (tenant) ID | no | step 1 |
| The purchasing mailbox address, and one other mailbox in the company | no | yours |
| `graph-certificate-pem` (key and certificate in one file) and the thumbprint | the file: **yes**; the thumbprint: no | step 2 |
| The Anthropic API key | **yes** | step 4 |

At the PC, whoever runs the install either types each secret at a hidden prompt, or puts it in a file of the right name
in a folder and points the install at it, then deletes the folder and the original `po-key.pem`. The install makes one
more secret itself, the **backup password**, shows it once and asks you to type it back. **Print it and keep it in a safe
place: without it no backup can be read.** We never keep a copy.

## 6. If you ever need to switch it off

Stop the two containers (`docker compose down` in the install folder), delete the app registration in Entra (this ends
its access to the mailbox at once), and delete the API key in the Anthropic console. The data stays on the PC and in the
backup folder until you remove it.
