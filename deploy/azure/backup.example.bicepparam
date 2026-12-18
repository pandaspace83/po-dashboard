// An example, with placeholders only. The real file lives in the private deploy repository (DEC-97 (4)).
using './backup.bicep'

param namePrefix = 'podash'
param vmPrincipalId = '00000000-0000-0000-0000-000000000000' // main.bicep's output vmPrincipalId
param allowedIps = ['203.0.113.10'] // main.bicep's output publicIpAddress (this one is a documentation address)
param alertEmails = ['owner@example.invalid', 'client-admin@example.invalid']
param tags = {}
