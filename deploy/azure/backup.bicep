// The backup storage, in a second subscription of the client's tenant: ARCHITECTURE 19.5 (PT-B.1, DEC-107, OPEN-52).
// Holds the nightly restic copies and nothing else. Deploy it into its own resource group in the backup subscription,
// after main.bicep, because it needs the server's identity and subnet (main.bicep's outputs). No client name, no key.
// PT-B.3.3 (DEC-111): the server's subnet is let in (Azure ignores address rules within a region), change feed and
// point-in-time restore, and alerts in this subscription that a stolen server cannot silence (ARCHITECTURE 19.5, 19.8).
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

@description('The server\'s subnet: main.bicep\'s output subnetId. Only it may reach the storage (a virtual network rule; Azure ignores address rules for requests from the storage\'s own region). A rebuilt server in the same subnet needs no change. Whoever deploys this needs the right to join that subnet to a service (Network Contributor on it).')
@minLength(1)
param serverSubnetId string

@description('Addresses let in besides the server: the administrator\'s own, only for the minutes a restore from their computer takes. Empty by default.')
param allowedIps array = []

@description('How long a deleted or overwritten copy can still be brought back.')
@minValue(7)
@maxValue(365)
param recoveryDays int = 35

@description('Who is emailed by the budget.')
@minLength(1)
param alertEmails array

@description('The expected monthly cost of this resource group, in US dollars.')
param monthlyBudget int = 5

@description('A budget starts on the first of a month.')
param budgetStartDate string = '${utcNow('yyyy-MM')}-01'

@description('How many days the storage log is kept. 30 is Azure\'s lowest for this plan.')
@minValue(30)
@maxValue(90)
param logDays int = 30

@description('No blob written for this many hours raises the missed-backup alert. The nights are 24 hours apart.')
@minValue(25)
@maxValue(48)
param missedBackupHours int = 36

@description('This many backup files deleted within a day raises the deleted-backups alert. A normal night prunes a few; the rehearsal measures it.')
@minValue(10)
@maxValue(1000)
param deletedFilesLimit int = 50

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
    allowSharedKeyAccess: false // restic signs in as the server's identity (DEC-111, TC-OPS-27): no key exists to leak
    defaultToOAuthAuthentication: true
    publicNetworkAccess: 'Enabled'
    networkAcls: {
      defaultAction: 'Deny'
      bypass: 'None'
      virtualNetworkRules: [
        {
          id: serverSubnetId
          action: 'Allow'
        }
      ]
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
    // Point-in-time restore needs versioning, change feed and soft delete, and its window must be shorter than soft delete.
    changeFeed: {
      enabled: true
      retentionInDays: recoveryDays
    }
    restorePolicy: {
      enabled: true
      days: recoveryDays - 1
    }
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

// No rule removes old versions, on purpose (DEF-077). Azure counts a version's age from the day it was first written, not
// from the day it was replaced, so "older than 35 days" would remove, within a day or so, the version a stolen server has
// just deleted, if the blob was an old one: most of restic's files are. What restic prunes therefore stays as versions; it is a
// little each night, and the budget below says if that ever stops being true.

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

// ---- the storage's own log and the alerts, in this subscription so a stolen server cannot silence them (ARCHITECTURE 19.8)

resource logs 'Microsoft.OperationalInsights/workspaces@2023-09-01' = {
  name: '${namePrefix}-backup-logs'
  location: location
  tags: tags
  properties: {
    sku: {
      name: 'PerGB2018'
    }
    retentionInDays: logDays
    workspaceCapping: {
      dailyQuotaGb: 1
    }
    publicNetworkAccessForIngestion: 'Enabled'
    publicNetworkAccessForQuery: 'Enabled'
  }
}

// Writes and deletes: the operation, the time, the caller's address and the blob's name (random, from restic). No data.
resource storageLog 'Microsoft.Insights/diagnosticSettings@2021-05-01-preview' = {
  scope: blobService
  name: 'changes-to-the-log'
  properties: {
    workspaceId: logs.id
    logs: [
      {
        category: 'StorageWrite'
        enabled: true
      }
      {
        category: 'StorageDelete'
        enabled: true
      }
    ]
  }
}

resource actionGroup 'Microsoft.Insights/actionGroups@2023-01-01' = {
  name: '${namePrefix}-backup-alerts'
  location: 'global'
  tags: tags
  properties: {
    groupShortName: take('${namePrefix}bk', 12)
    enabled: true
    emailReceivers: [for (email, i) in alertEmails: {
      name: 'mail${i}'
      emailAddress: email
      useCommonAlertSchema: true
    }]
  }
}

// A metric alert cannot say "nothing was written": Azure sends no metric when nothing happens. A log search can. The
// first row stands in for a log that does not exist yet, so a missing table counts as no writes, not as an error.
var missedBackupQuery = 'union isfuzzy=true StorageBlobLogs, (print TimeGenerated = datetime(2000-01-01), OperationName = \'\', StatusText = \'\')\n| where TimeGenerated > ago(${missedBackupHours}h) and OperationName in (\'PutBlob\', \'PutBlock\', \'PutBlockList\') and StatusText == \'Success\'\n| summarize Writes = count()'

resource missedBackup 'Microsoft.Insights/scheduledQueryRules@2022-06-15' = {
  name: '${namePrefix}-backup-missed'
  location: location
  tags: tags
  kind: 'LogAlert'
  properties: {
    displayName: '${namePrefix}: no backup was written'
    description: 'Nothing was written to the backup storage for ${missedBackupHours} hours. The server did not run its nightly backup, or could not reach the storage.'
    enabled: true
    severity: 1
    scopes: [logs.id]
    evaluationFrequency: 'PT15M'
    windowSize: 'P2D' // Azure takes only fixed windows (24 or 48 hours, not 36); the query itself looks back missedBackupHours
    autoMitigate: false
    muteActionsDuration: 'P1D' // one email a day while it lasts, not one every 15 minutes
    criteria: {
      allOf: [
        {
          query: missedBackupQuery
          timeAggregation: 'Total'
          metricMeasureColumn: 'Writes'
          operator: 'LessThan'
          threshold: 1
          failingPeriods: {
            numberOfEvaluationPeriods: 1
            minFailingPeriodsToAlert: 1
          }
        }
      ]
    }
    actions: {
      actionGroups: [actionGroup.id]
    }
  }
  dependsOn: [storageLog]
}

// A stolen server may delete the current copies or the container and go on writing, so "nothing was written" stays quiet, and a
// delete made through the storage's own address is not in the Activity Log. Every copy can still be brought back for recoveryDays,
// but only if somebody knows. A deleted container counts as reaching the limit by itself.
var deletedBackupsQuery = 'union isfuzzy=true StorageBlobLogs, (print TimeGenerated = datetime(2000-01-01), OperationName = \'\', StatusCode = \'\', Uri = \'\')\n| where TimeGenerated > ago(24h) and StatusCode startswith \'2\'\n| summarize Files = countif(OperationName == \'DeleteBlob\' and Uri contains \'/data/\'), Containers = countif(OperationName == \'DeleteContainer\')\n| project Deleted = Files + Containers * ${deletedFilesLimit}'

resource deletedBackups 'Microsoft.Insights/scheduledQueryRules@2022-06-15' = {
  name: '${namePrefix}-backup-deleted'
  location: location
  tags: tags
  kind: 'LogAlert'
  properties: {
    displayName: '${namePrefix}: backups were deleted'
    description: 'The backup container, or ${deletedFilesLimit} or more of its files, was deleted within a day. A normal night deletes a few. The copies can be brought back for ${recoveryDays - 1} days.'
    enabled: true
    severity: 0
    scopes: [logs.id]
    evaluationFrequency: 'PT15M'
    windowSize: 'P1D'
    autoMitigate: false
    muteActionsDuration: 'P1D'
    criteria: {
      allOf: [
        {
          query: deletedBackupsQuery
          timeAggregation: 'Total'
          metricMeasureColumn: 'Deleted'
          operator: 'GreaterThanOrEqual'
          threshold: deletedFilesLimit
          failingPeriods: {
            numberOfEvaluationPeriods: 1
            minFailingPeriodsToAlert: 1
          }
        }
      ]
    }
    actions: {
      actionGroups: [actionGroup.id]
    }
  }
  dependsOn: [storageLog]
}

// Anyone turning the protection off, or the alerts, is reported at once. Deploying this template reports itself too.
var watchedOperations = [
  'Microsoft.Storage/storageAccounts/write'
  'Microsoft.Storage/storageAccounts/delete'
  'Microsoft.Storage/storageAccounts/blobServices/write'
  'Microsoft.Storage/storageAccounts/blobServices/containers/delete'
  'Microsoft.Storage/storageAccounts/managementPolicies/write'
  'Microsoft.Storage/storageAccounts/managementPolicies/delete'
  'Microsoft.Storage/storageAccounts/restoreBlobRanges/action'
  'Microsoft.Authorization/locks/write'
  'Microsoft.Authorization/locks/delete'
  'Microsoft.Authorization/roleAssignments/write'
  'Microsoft.Authorization/roleAssignments/delete'
  'Microsoft.Insights/diagnosticSettings/write'
  'Microsoft.Insights/diagnosticSettings/delete'
  'Microsoft.Insights/scheduledQueryRules/write'
  'Microsoft.Insights/scheduledQueryRules/delete'
  'Microsoft.Insights/activityLogAlerts/write'
  'Microsoft.Insights/activityLogAlerts/delete'
  'Microsoft.Insights/actionGroups/write'
  'Microsoft.Insights/actionGroups/delete'
  'Microsoft.OperationalInsights/workspaces/write'
  'Microsoft.OperationalInsights/workspaces/delete'
]

resource changeAlert 'Microsoft.Insights/activityLogAlerts@2020-10-01' = {
  name: '${namePrefix}-backup-changes'
  location: 'global'
  tags: tags
  properties: {
    description: 'Someone changed the backup storage\'s settings (versioning, soft delete, point-in-time restore, the firewall), its lock, its roles or its alerts, or restored it.'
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
