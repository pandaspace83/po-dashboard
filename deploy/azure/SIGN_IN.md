# Sign in with Microsoft: what your administrator sets up

For the person who administers the company's Microsoft 365, when the app moves to the cloud server. It creates a second
app registration, only for signing people in. It is separate from the one that reads the purchasing mailbox
([ADMIN_STEPS](../../docs/ADMIN_STEPS.md)) and it gives the app no access to mail, files or your directory: it learns
who signed in, and nothing else.

> **Status (2026-12-19):** written from Microsoft's documentation; not yet followed against a real tenant. The rehearsal
> (PT-B.4) is where each step is tried. If a screen or a command differs, please tell us what you saw.

You need the **Application Administrator** or **Cloud Application Administrator** role (step 5 may also need a
Conditional Access Administrator), and the web address people will use, such as `po.yourcompany.example`.

## 1. Register the app

1. Take [entra-app.json](entra-app.json) and change one thing: `po.yourcompany.example` becomes your web address.
2. Open [Azure Cloud Shell](https://shell.azure.com) (Bash), check you are in your own company's directory
   (`az account show`), upload the file and run:

```
az rest --method POST --url https://graph.microsoft.com/v1.0/applications \
  --headers Content-Type=application/json --body @entra-app.json \
  --query "{client_id: appId}"
az account show --query tenantId -o tsv
```

Note the two values it prints: the **Application (client) ID** and the **Directory (tenant) ID**. Neither is secret.

## 2. Let in only the people you assign

```
az rest --method POST --url https://graph.microsoft.com/v1.0/servicePrincipals \
  --headers Content-Type=application/json \
  --body '{"appId": "<client id>", "appRoleAssignmentRequired": true, "tags": ["WindowsAzureActiveDirectoryIntegratedApp"]}'
```

Then, in the [Entra admin centre](https://entra.microsoft.com):

1. **App registrations → PO Dashboard sign-in → API permissions → Grant admin consent.** The list must show only
   `openid`, `profile` and `email`. With assignment required, people cannot consent for themselves, so without this nobody
   gets in.
2. **Enterprise applications → PO Dashboard sign-in → Properties:** check that **Assignment required** says **Yes**.
3. **Users and groups → Add user/group:** add each person who will use the app. (Adding a group needs Entra ID P1.)

The app has its own list too (**People**). Someone must be on both.

## 3. Give the app its certificate

On your own computer, not the server:

```
openssl req -x509 -newkey rsa:3072 -nodes -keyout entra-key.pem -out entra-cert.pem -days 730 -subj "/CN=PO Dashboard sign-in"
cat entra-key.pem entra-cert.pem > entra-certificate-pem
openssl x509 -in entra-cert.pem -noout -fingerprint -sha1 | sed 's/.*=//; s/://g' > entra-certificate-thumbprint
```

1. **App registrations → PO Dashboard sign-in → Certificates & secrets → Certificates → Upload certificate:** upload
   `entra-cert.pem`. Never upload the key, and do not create a client secret.
2. Write the expiry date in the company calendar, with "make a new certificate" a month before. Nobody can sign in the
   day it expires (the emergency sign-in still works).

## 4. Put the secrets in the Key Vault

Set `entra-certificate-pem` and `entra-certificate-thumbprint` from those two files, and `break-glass-code-secret`
(how to make it: [README](README.md)). Then delete `entra-key.pem` and `entra-certificate-pem` from your computer.

```
az keyvault secret set --vault-name <vault> --name entra-certificate-pem --file entra-certificate-pem -o none
az keyvault secret set --vault-name <vault> --name entra-certificate-thumbprint --file entra-certificate-thumbprint -o none
```

## 5. Require a second factor, every time

The app refuses a sign-in that did not use multi-factor authentication. Microsoft's free "security defaults" do not ask
every time, so use one of these:

- **Conditional Access** (Entra ID P1, which Microsoft 365 Business Premium includes): **Protection → Conditional Access →
  New policy.** Users: the people from step 2. Target resources: **PO Dashboard sign-in**. Grant: **Require multifactor
  authentication**. Turn it **On**.
- **Per-user MFA**, only if the company has no Conditional Access: enable it for each of those people.

## 6. Tell us

Send the two ids from step 1 and the web address. They are not secret. Send no file and no secret.

## Later

- **Someone leaves:** disable them in **People** (it ends their session at once), then remove them in Entra.
- **New certificate:** repeat steps 3 and 4 before the old one expires, restart the app, then delete the old certificate
  in Entra.
- **Switch it off:** delete the app registration. Nobody can sign in with Microsoft from then on.
