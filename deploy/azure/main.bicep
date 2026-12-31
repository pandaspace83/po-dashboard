// The cloud server for one client: ARCHITECTURE 19 (PT-B.1, DEC-107). Deployed into a resource group that already exists,
// in the client's own Azure subscription. Holds no client name and no secret: the values that differ per client live in
// the private deploy repository's parameter file (see main.example.bicepparam).
//
// What it makes: one Ubuntu VM with its own identity and two encrypted disks; a network that lets in HTTPS only and lets
// out almost nothing; one public address; a Key Vault the VM can read and nothing else can reach; alerts and a budget.
// What it does not make: the backup storage (backup.bicep, in a second subscription), the app registrations for Entra
// sign-in (PT-B.2), and anything inside the VM beyond its first start (cloud-init.yaml).
//
// Deploy in incremental mode only (the default): a run never deletes what the template does not list.
// Who deploys: this file creates role assignments and locks, which the Contributor role may not do. The client's
// administrator (Owner on the resource group) runs the deployment; see deploy/azure/README.md and OPEN-55.
//
// Security-critical settings are written out here as plain values, not computed, so tests/test_azure_template.py can
// read them in the compiled template.

targetScope = 'resourceGroup'

@description('A short lower-case name that starts every resource name.')
@minLength(3)
@maxLength(10)
param namePrefix string

param location string = resourceGroup().location

@description('Standard_B2as_v2 is 2 vCPU and 8 GB; Standard_B2als_v2 is 2 vCPU and 4 GB (ARCHITECTURE 19.6).')
@allowed([
  'Standard_B2as_v2'
  'Standard_B2als_v2'
])
param vmSize string = 'Standard_B2as_v2'

@description('True for public access with Entra sign-in (variant Q, ARCHITECTURE 19.3). False for the private variant P behind Tailscale: then nothing at all is allowed in.')
param publicHttps bool = true

param adminUsername string = 'azureadmin'

@description('Azure insists on a key for the VM. Make a throwaway pair, give the public half here and destroy the private half: SSH is switched off and no port for it is open. The administrator uses Run Command.')
param adminPublicKey string

@description('Needs the subscription feature Microsoft.Compute/EncryptionAtHost registered first (README). Turn off only if it cannot be.')
param encryptionAtHost bool = true

@minValue(32)
@maxValue(1024)
param dataDiskSizeGb int = 32

@description('The web address label: name.<region>.cloudapp.azure.com. Leave empty if the client uses its own domain name.')
param dnsLabel string = ''

@description('The client time zone; the 03:30 reboot and the container clock follow it.')
param timeZone string = 'UTC'

@description('The vault keeps a deleted secret this long. 7 is the least Azure allows (the rehearsal); 90 for a real server.')
@minValue(7)
@maxValue(90)
param keyVaultRetentionDays int = 90

@description('Addresses allowed to reach the Key Vault besides the server, only for the minutes someone sets a secret. A new deployment replaces this list.')
param adminIps array = []

@description('The person or group who sets secrets in the vault (Key Vault Secrets Officer). Empty means nobody is given the role here.')
param vaultSetterPrincipalId string = ''

@allowed([
  'User'
  'Group'
  'ServicePrincipal'
])
param vaultSetterPrincipalType string = 'Group'

@description('Who is emailed by the alerts and the budget: the owner and the client administrator.')
@minLength(1)
param alertEmails array

@description('The expected monthly cost of this resource group, in US dollars.')
param monthlyBudget int

@description('A budget starts on the first of a month.')
param budgetStartDate string = '${utcNow('yyyy-MM')}-01'

param budgetThresholds array = [
  50
  80
  100
]

@description('Put a delete-by date here for the rehearsal.')
param tags object = {}

var vaultName = 'kv-${take(namePrefix, 8)}-${take(uniqueString(resourceGroup().id), 8)}'
var keyVaultSecretsUserRole = '4633458b-17de-408a-b874-0445c86b69e6'
var keyVaultSecretsOfficerRole = 'b86a8fe4-44ce-4948-aee5-eccb2c155cd7'
var cloudInit = replace(replace(loadTextContent('cloud-init.yaml'), '__KEY_VAULT_NAME__', vaultName), '__TIME_ZONE__', timeZone)

// ---- the network: HTTPS in, almost nothing out (ARCHITECTURE 19.1)

resource nsg 'Microsoft.Network/networkSecurityGroups@2024-05-01' = {
  name: '${namePrefix}-nsg'
  location: location
  tags: tags
}

// The only way in, and only when publicHttps is true. Nothing else is ever allowed in: no SSH, no remote desktop.
resource allowHttpsIn 'Microsoft.Network/networkSecurityGroups/securityRules@2024-05-01' = if (publicHttps) {
  parent: nsg
  name: 'AllowHttpsIn'
  properties: {
    priority: 100
    direction: 'Inbound'
    access: 'Allow'
    protocol: 'Tcp'
    sourceAddressPrefix: 'Internet'
    sourcePortRange: '*'
    destinationAddressPrefix: '*'
    destinationPortRange: '443'
  }
}

resource denyAllIn 'Microsoft.Network/networkSecurityGroups/securityRules@2024-05-01' = {
  parent: nsg
  name: 'DenyAllIn'
  dependsOn: [allowHttpsIn]
  properties: {
    priority: 4000
    direction: 'Inbound'
    access: 'Deny'
    protocol: '*'
    sourceAddressPrefix: '*'
    sourcePortRange: '*'
    destinationAddressPrefix: '*'
    destinationPortRange: '*'
  }
}

// Out: HTTPS (Microsoft, Anthropic, the image registry, the package mirrors, certificates), Tailscale's two UDP ports,
// and what Azure's own services need to run the VM. NSGs cannot filter by name, so this is the list; everything else,
// including mail on port 25, is refused.
resource allowHttpsOut 'Microsoft.Network/networkSecurityGroups/securityRules@2024-05-01' = {
  parent: nsg
  name: 'AllowHttpsOut'
  dependsOn: [denyAllIn]
  properties: {
    priority: 100
    direction: 'Outbound'
    access: 'Allow'
    protocol: 'Tcp'
    sourceAddressPrefix: '*'
    sourcePortRange: '*'
    destinationAddressPrefix: 'Internet'
    destinationPortRange: '443'
  }
}

resource allowTailscaleOut 'Microsoft.Network/networkSecurityGroups/securityRules@2024-05-01' = {
  parent: nsg
  name: 'AllowTailscaleOut'
  dependsOn: [allowHttpsOut]
  properties: {
    priority: 110
    direction: 'Outbound'
    access: 'Allow'
    protocol: 'Udp'
    sourceAddressPrefix: '*'
    sourcePortRange: '*'
    destinationAddressPrefix: 'Internet'
    destinationPortRanges: [
      '41641'
      '3478'
    ]
  }
}

// 168.63.129.16 is Azure's own address: DNS (53) and the VM agent (80, 32526) that Run Command uses.
resource allowAzureHostOut 'Microsoft.Network/networkSecurityGroups/securityRules@2024-05-01' = {
  parent: nsg
  name: 'AllowAzureHostOut'
  dependsOn: [allowTailscaleOut]
  properties: {
    priority: 120
    direction: 'Outbound'
    access: 'Allow'
    protocol: '*'
    sourceAddressPrefix: '*'
    sourcePortRange: '*'
    destinationAddressPrefix: '168.63.129.16'
    destinationPortRanges: [
      '53'
      '80'
      '32526'
    ]
  }
}

// 169.254.169.254 is the metadata service, where the VM asks for its own identity's token.
resource allowMetadataOut 'Microsoft.Network/networkSecurityGroups/securityRules@2024-05-01' = {
  parent: nsg
  name: 'AllowMetadataOut'
  dependsOn: [allowAzureHostOut]
  properties: {
    priority: 130
    direction: 'Outbound'
    access: 'Allow'
    protocol: 'Tcp'
    sourceAddressPrefix: '*'
    sourcePortRange: '*'
    destinationAddressPrefix: '169.254.169.254'
    destinationPortRange: '80'
  }
}

resource denyAllOut 'Microsoft.Network/networkSecurityGroups/securityRules@2024-05-01' = {
  parent: nsg
  name: 'DenyAllOut'
  dependsOn: [allowMetadataOut]
  properties: {
    priority: 4000
    direction: 'Outbound'
    access: 'Deny'
    protocol: '*'
    sourceAddressPrefix: '*'
    sourcePortRange: '*'
    destinationAddressPrefix: '*'
    destinationPortRange: '*'
  }
}

resource vnet 'Microsoft.Network/virtualNetworks@2024-05-01' = {
  name: '${namePrefix}-vnet'
  location: location
  tags: tags
  properties: {
    addressSpace: {
      addressPrefixes: ['10.20.0.0/24']
    }
  }
}

// defaultOutboundAccess is off: the public address below is the one explicit way out (Azure retired the implicit one).
resource subnet 'Microsoft.Network/virtualNetworks/subnets@2024-05-01' = {
  parent: vnet
  name: 'app'
  properties: {
    addressPrefix: '10.20.0.0/27'
    defaultOutboundAccess: false
    networkSecurityGroup: {
      id: nsg.id
    }
    // Microsoft.Storage: the backup storage lets this subnet in by a virtual network rule, because Azure ignores address rules
    // for requests from its own region (ARCHITECTURE 19.5, DEC-111). The traffic still goes to the storage's public name over HTTPS.
    serviceEndpoints: [
      {
        service: 'Microsoft.KeyVault'
      }
      {
        service: 'Microsoft.Storage'
      }
    ]
  }
}

resource publicIp 'Microsoft.Network/publicIPAddresses@2024-05-01' = {
  name: '${namePrefix}-ip'
  location: location
  tags: tags
  sku: {
    name: 'Standard'
  }
  properties: {
    publicIPAllocationMethod: 'Static'
    publicIPAddressVersion: 'IPv4'
    dnsSettings: empty(dnsLabel) ? null : {
      domainNameLabel: dnsLabel
    }
  }
}

resource nic 'Microsoft.Network/networkInterfaces@2024-05-01' = {
  name: '${namePrefix}-nic'
  location: location
  tags: tags
  properties: {
    ipConfigurations: [
      {
        name: 'primary'
        properties: {
          privateIPAllocationMethod: 'Dynamic'
          subnet: {
            id: subnet.id
          }
          publicIPAddress: {
            id: publicIp.id
          }
        }
      }
    ]
  }
}

// ---- the data disk: its own resource, so a rebuilt server keeps the data (ARCHITECTURE 19.1)

resource dataDisk 'Microsoft.Compute/disks@2024-03-02' = {
  name: '${namePrefix}-data'
  location: location
  tags: tags
  sku: {
    name: 'StandardSSD_LRS'
  }
  properties: {
    creationData: {
      createOption: 'Empty'
    }
    diskSizeGB: dataDiskSizeGb
    networkAccessPolicy: 'DenyAll'
    publicNetworkAccess: 'Disabled'
  }
}

resource dataDiskLock 'Microsoft.Authorization/locks@2020-05-01' = {
  scope: dataDisk
  name: '${namePrefix}-data-cannot-delete'
  properties: {
    level: 'CanNotDelete'
    notes: 'The data disk holds the database and the originals. Remove this lock on purpose, and only after a backup has been restored somewhere else.'
  }
}

// ---- the server

resource vm 'Microsoft.Compute/virtualMachines@2024-07-01' = {
  name: '${namePrefix}-vm'
  location: location
  tags: tags
  identity: {
    type: 'SystemAssigned'
  }
  properties: {
    hardwareProfile: {
      vmSize: vmSize
    }
    securityProfile: {
      securityType: 'TrustedLaunch'
      uefiSettings: {
        secureBootEnabled: true
        vTpmEnabled: true
      }
      encryptionAtHost: encryptionAtHost
    }
    storageProfile: {
      imageReference: {
        publisher: 'Canonical'
        offer: 'ubuntu-24_04-lts'
        sku: 'server'
        version: 'latest'
      }
      osDisk: {
        createOption: 'FromImage'
        caching: 'ReadWrite'
        diskSizeGB: 32
        deleteOption: 'Delete'
        managedDisk: {
          storageAccountType: 'StandardSSD_LRS'
        }
      }
      dataDisks: [
        {
          lun: 0
          createOption: 'Attach'
          caching: 'None'
          deleteOption: 'Detach'
          managedDisk: {
            id: dataDisk.id
          }
        }
      ]
    }
    osProfile: {
      computerName: '${namePrefix}-vm'
      adminUsername: adminUsername
      customData: base64(cloudInit)
      linuxConfiguration: {
        disablePasswordAuthentication: true
        provisionVMAgent: true
        ssh: {
          publicKeys: [
            {
              path: '/home/${adminUsername}/.ssh/authorized_keys'
              keyData: adminPublicKey
            }
          ]
        }
        patchSettings: {
          patchMode: 'ImageDefault'
        }
      }
    }
    networkProfile: {
      networkInterfaces: [
        {
          id: nic.id
          properties: {
            deleteOption: 'Delete'
          }
        }
      ]
    }
  }
}

// ---- secrets: the VM reads them, a named person sets them, nothing else reaches the vault (ARCHITECTURE 19.4)

resource keyVault 'Microsoft.KeyVault/vaults@2023-07-01' = {
  name: vaultName
  location: location
  tags: tags
  properties: {
    tenantId: subscription().tenantId
    sku: {
      family: 'A'
      name: 'standard'
    }
    enableRbacAuthorization: true
    enableSoftDelete: true
    softDeleteRetentionInDays: keyVaultRetentionDays
    enablePurgeProtection: true
    publicNetworkAccess: 'Enabled'
    networkAcls: {
      defaultAction: 'Deny'
      bypass: 'None'
      virtualNetworkRules: [
        {
          id: subnet.id
        }
      ]
      ipRules: [for ip in adminIps: {
        value: ip
      }]
    }
  }
}

resource vmReadsSecrets 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  scope: keyVault
  name: guid(keyVault.id, vm.id, keyVaultSecretsUserRole)
  properties: {
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', keyVaultSecretsUserRole)
    principalId: vm.identity.principalId
    principalType: 'ServicePrincipal'
  }
}

resource someoneSetsSecrets 'Microsoft.Authorization/roleAssignments@2022-04-01' = if (!empty(vaultSetterPrincipalId)) {
  scope: keyVault
  name: guid(keyVault.id, vaultSetterPrincipalId, keyVaultSecretsOfficerRole)
  properties: {
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', keyVaultSecretsOfficerRole)
    principalId: vaultSetterPrincipalId
    principalType: vaultSetterPrincipalType
  }
}

// ---- alerts and a budget that reach the owner and the client's administrator (ARCHITECTURE 19.8)

resource actionGroup 'Microsoft.Insights/actionGroups@2023-01-01' = {
  name: '${namePrefix}-alerts'
  location: 'global'
  tags: tags
  properties: {
    groupShortName: take(namePrefix, 12)
    enabled: true
    emailReceivers: [for (email, i) in alertEmails: {
      name: 'mail${i}'
      emailAddress: email
      useCommonAlertSchema: true
    }]
  }
}

resource cpuAlert 'Microsoft.Insights/metricAlerts@2018-03-01' = {
  name: '${namePrefix}-cpu-high'
  location: 'global'
  tags: tags
  properties: {
    description: 'The server has used more than 90 % of its CPU for 30 minutes.'
    severity: 2
    enabled: true
    scopes: [vm.id]
    evaluationFrequency: 'PT5M'
    windowSize: 'PT30M'
    criteria: {
      'odata.type': 'Microsoft.Azure.Monitor.SingleResourceMultipleMetricCriteria'
      allOf: [
        {
          criterionType: 'StaticThresholdCriterion'
          name: 'cpu'
          metricNamespace: 'Microsoft.Compute/virtualMachines'
          metricName: 'Percentage CPU'
          operator: 'GreaterThan'
          threshold: 90
          timeAggregation: 'Average'
        }
      ]
    }
    actions: [
      {
        actionGroupId: actionGroup.id
      }
    ]
  }
}

resource healthAlert 'Microsoft.Insights/activityLogAlerts@2020-10-01' = {
  name: '${namePrefix}-vm-health'
  location: 'global'
  tags: tags
  properties: {
    description: 'Azure reports the server unavailable or degraded.'
    enabled: true
    scopes: [vm.id]
    condition: {
      allOf: [
        {
          field: 'category'
          equals: 'ResourceHealth'
        }
        {
          anyOf: [
            {
              field: 'properties.currentHealthStatus'
              equals: 'Unavailable'
            }
            {
              field: 'properties.currentHealthStatus'
              equals: 'Degraded'
            }
          ]
        }
      ]
    }
    actions: {
      actionGroups: [
        {
          actionGroupId: actionGroup.id
        }
      ]
    }
  }
}

var watchedOperations = [
  'Microsoft.Network/networkSecurityGroups/write'
  'Microsoft.Network/networkSecurityGroups/delete'
  'Microsoft.Network/networkSecurityGroups/securityRules/write'
  'Microsoft.Network/networkSecurityGroups/securityRules/delete'
  'Microsoft.Compute/virtualMachines/write'
  'Microsoft.Compute/virtualMachines/delete'
  'Microsoft.KeyVault/vaults/write'
  'Microsoft.KeyVault/vaults/delete'
  'Microsoft.Authorization/locks/write'
  'Microsoft.Authorization/locks/delete'
  'Microsoft.Authorization/roleAssignments/write' // someone new who may read the Key Vault
  'Microsoft.Authorization/roleAssignments/delete'
  'Microsoft.Compute/virtualMachines/runCommand/action' // root on the server: the administrator's way in
  'Microsoft.Compute/virtualMachines/extensions/write' // another way to run a program as root
  'Microsoft.Compute/disks/write' // the data disk's network access
  'Microsoft.Compute/snapshots/write' // a copy of the data disk
  'Microsoft.Insights/activityLogAlerts/write'
  'Microsoft.Insights/activityLogAlerts/delete'
  'Microsoft.Insights/actionGroups/write'
  'Microsoft.Insights/actionGroups/delete'
]

resource changeAlert 'Microsoft.Insights/activityLogAlerts@2020-10-01' = {
  name: '${namePrefix}-changes'
  location: 'global'
  tags: tags
  properties: {
    description: 'Someone changed the network rule, the server, the Key Vault, a lock, a role or the alerts, copied a disk, or ran a command on the server.'
    enabled: true
    scopes: [resourceGroup().id]
    condition: {
      allOf: [
        {
          field: 'category'
          equals: 'Administrative'
        }
        {
          field: 'status'
          equals: 'Succeeded'
        }
        {
          anyOf: [for operation in watchedOperations: {
            field: 'operationName'
            equals: operation
          }]
        }
      ]
    }
    actions: {
      actionGroups: [
        {
          actionGroupId: actionGroup.id
        }
      ]
    }
  }
}

resource budget 'Microsoft.Consumption/budgets@2023-11-01' = {
  name: '${namePrefix}-monthly'
  properties: {
    category: 'Cost'
    amount: monthlyBudget
    timeGrain: 'Monthly'
    timePeriod: {
      startDate: budgetStartDate
    }
    notifications: toObject(budgetThresholds, threshold => 'actual${threshold}', threshold => {
      enabled: true
      operator: 'GreaterThanOrEqualTo'
      threshold: threshold
      thresholdType: 'Actual'
      contactEmails: alertEmails
    })
  }
}

// What backup.bicep and the install steps need.
output vmName string = vm.name
output vmPrincipalId string = vm.identity.principalId
output publicIpAddress string = publicIp.properties.ipAddress
output subnetId string = subnet.id // backup.bicep's serverSubnetId
output fqdn string = empty(dnsLabel) ? '' : publicIp.properties.dnsSettings.fqdn
output keyVaultName string = keyVault.name
output dataDiskName string = dataDisk.name
