// An example, with placeholders only. The real file lives in the private deploy repository (DEC-97 (4)).
using './backup.bicep'

param namePrefix = 'podash'
param vmPrincipalId = '00000000-0000-0000-0000-000000000000' // main.bicep's output vmPrincipalId
param serverSubnetId = '/subscriptions/00000000-0000-0000-0000-000000000000/resourceGroups/example/providers/Microsoft.Network/virtualNetworks/example/subnets/app' // main.bicep's output subnetId
param allowedIps = [] // the administrator's own address, only while restoring from their computer, e.g. ['203.0.113.10']
param alertEmails = ['owner@example.invalid', 'client-admin@example.invalid']
param tags = {}
