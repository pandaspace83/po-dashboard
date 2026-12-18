// The backup storage, in a second subscription of the client's tenant: ARCHITECTURE 19.5 (PT-B.1, DEC-107, OPEN-52).
// Holds the nightly restic copies and nothing else. Deploy it into its own resource group in the backup subscription,
// after main.bicep, because it needs the server's identity and address (main.bicep's outputs). No client name, no key.
//
// Why a second subscription: a stolen or broken server must not be able to damage the copies. The server's identity may
// write into one container and nothing more. It cannot read or delete older versions or soft-deleted copies, cannot turn
// versioning or soft delete off, and cannot remove the lock. Those need rights on this subscription that the server
// does not have. Like main.bicep, this creates a role assignment and a lock, so an Owner of the resource group deploys it.

targetScope = 'resourceGroup'

@description('A short lower-case name that starts every resource name; use the same one as main.bicep.')
@minLength(3)
@maxLength(10)
param namePrefix string

param location string = resourceGroup().location

@description('The server identity: main.bicep\'s output vmPrincipalId.')
param vmPrincipalId string

@description('The server\'s public address: main.bicep\'s output publicIpAddress. Only it (and the administrator\'s own address, while restoring) may reach the storage. A rebuilt server on a new address needs this list changed.')
@minLength(1)
param allowedIps array

@description('How long a deleted or overwritten copy can still be brought back.')
@minValue(7)
@maxValue(365)
param recoveryDays int = 35

@description('Restic signs in as the server\'s identity (to be confirmed in PT-B.3). If it cannot, this is switched on and a narrow, short-lived access token is used instead. Keep it off until then.')
param allowSharedKeyAccess bool = false

@description('Who is emailed by the budget.')
@minLength(1)
param alertEmails array

@description('The expected monthly cost of this resource group, in US dollars.')
param monthlyBudget int = 5

@description('A budget starts on the first of a month.')
param budgetStartDate string = '${utcNow('yyyy-MM')}-01'

param tags object = {}

var storageBlobDataContributorRole = 'ba92f5b4-2d11-453d-a403-e96b0029c9fe'
var accountName = '${take(namePrefix, 8)}bk${take(uniqueString(resourceGroup().id), 10)}'

resource account 'Microsoft.Storage/storageAccounts@2023-05-01' = {
  name: accountName
  location: location
  tags: tags
  kind: 'StorageV2'
  sku: {
    name: 'Standard_LRS'
  }
  properties: {
    minimumTlsVersion: 'TLS1_2'
    supportsHttpsTrafficOnly: true
    allowBlobPublicAccess: false
    allowSharedKeyAccess: allowSharedKeyAccess
    defaultToOAuthAuthentication: true
    publicNetworkAccess: 'Enabled'
    networkAcls: {
      defaultAction: 'Deny'
      bypass: 'None'
      ipRules: [for ip in allowedIps: {
        value: ip
        action: 'Allow'
      }]
    }
  }
}

resource blobService 'Microsoft.Storage/storageAccounts/blobServices@2023-05-01' = {
  parent: account
  name: 'default'
  properties: {
    isVersioningEnabled: true
    deleteRetentionPolicy: {
      enabled: true
      days: recoveryDays
    }
    containerDeleteRetentionPolicy: {
      enabled: true
      days: recoveryDays
    }
  }
}

resource container 'Microsoft.Storage/storageAccounts/blobServices/containers@2023-05-01' = {
  parent: blobService
  name: 'restic'
  properties: {
    publicAccess: 'None'
  }
}

// Old versions go after recoveryDays, so the cost does not creep up. restic's own copies (35 nightly) are in the current blobs.
resource lifecycle 'Microsoft.Storage/storageAccounts/managementPolicies@2023-05-01' = {
  parent: account
  name: 'default'
  properties: {
    policy: {
      rules: [
        {
          name: 'remove-old-versions'
          enabled: true
          type: 'Lifecycle'
          definition: {
            filters: {
              blobTypes: ['blockBlob']
            }
            actions: {
              version: {
                delete: {
                  daysAfterCreationGreaterThan: recoveryDays
                }
              }
            }
          }
        }
      ]
    }
  }
}

// The server's identity: write and delete the current blobs of this one container (restic prunes). Not "Data Owner":
// deleting a version or a soft-deleted copy needs a right that this role does not have.
resource serverWritesBackups 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  scope: container
  name: guid(container.id, vmPrincipalId, storageBlobDataContributorRole)
  properties: {
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', storageBlobDataContributorRole)
    principalId: vmPrincipalId
    principalType: 'ServicePrincipal'
  }
}

resource accountLock 'Microsoft.Authorization/locks@2020-05-01' = {
  scope: account
  name: '${namePrefix}-backups-cannot-delete'
  properties: {
    level: 'CanNotDelete'
    notes: 'These are the only copies kept apart from the server. Remove this lock on purpose, and only when the client has agreed to give them up.'
  }
}

resource budget 'Microsoft.Consumption/budgets@2023-11-01' = {
  name: '${namePrefix}-backups-monthly'
  properties: {
    category: 'Cost'
    amount: monthlyBudget
    timeGrain: 'Monthly'
    timePeriod: {
      startDate: budgetStartDate
    }
    notifications: {
      actual80: {
        enabled: true
        operator: 'GreaterThanOrEqualTo'
        threshold: 80
        thresholdType: 'Actual'
        contactEmails: alertEmails
      }
      actual100: {
        enabled: true
        operator: 'GreaterThanOrEqualTo'
        threshold: 100
        thresholdType: 'Actual'
        contactEmails: alertEmails
      }
    }
  }
}

output storageAccountName string = account.name
output containerName string = container.name
