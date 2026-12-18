// An example, with placeholders only. The real file lives in the private deploy repository (DEC-97 (4)): it names the
// client, so it never comes into this public one. example.invalid cannot receive mail, so a copy sent by mistake is harmless.
using './main.bicep'

param namePrefix = 'podash'
param vmSize = 'Standard_B2as_v2' // 'Standard_B2als_v2' for 4 GB, once the rehearsal shows it is enough
param adminPublicKey = 'ssh-ed25519 AAAAREPLACE-WITH-A-THROWAWAY-PUBLIC-KEY throwaway'
param timeZone = 'America/New_York' // the client's, from OPEN-53 (f)
param dnsLabel = '' // or a label for name.<region>.cloudapp.azure.com
param alertEmails = ['owner@example.invalid', 'client-admin@example.invalid']
param monthlyBudget = 80 // a real server: the expected monthly cost, see the cost page
param vaultSetterPrincipalId = '' // the object id of the person or group who sets secrets
param tags = {}
