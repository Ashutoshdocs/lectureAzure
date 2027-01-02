// Foundry account + project + model, a Key Vault the agent will call, and audit logs.
// Deliberately does NOT give the project identity any access to the Key Vault:
// the proof grants and revokes that role itself.

@description('Region. Must offer the chosen model.')
param location string = resourceGroup().location

@description('Object ID of the person or service principal who runs the proof.')
param developerPrincipalId string

@allowed(['User', 'ServicePrincipal', 'Group'])
param developerPrincipalType string = 'User'

param modelName string = 'gpt-5.4-mini'
param modelVersion string = '2026-03-17'
param modelSku string = 'GlobalStandard'
param modelCapacity int = 30

var suffix = uniqueString(resourceGroup().id)
var foundryName = 'miproof-${suffix}'
var projectName = 'miproof'
var connectionName = 'keyvault-project-mi'
// Foundry User (previously "Azure AI User")
var foundryUserRoleId = subscriptionResourceId('Microsoft.Authorization/roleDefinitions', '53ca6127-db72-4b80-b1b0-d745d6d5456d')

resource foundry 'Microsoft.CognitiveServices/accounts@2025-06-01' = {
  name: foundryName
  location: location
  kind: 'AIServices'
  sku: { name: 'S0' }
  identity: { type: 'SystemAssigned' }
  properties: {
    allowProjectManagement: true
    customSubDomainName: foundryName
    disableLocalAuth: true // no API keys anywhere in this demo
    publicNetworkAccess: 'Enabled'
  }
}

resource project 'Microsoft.CognitiveServices/accounts/projects@2025-06-01' = {
  parent: foundry
  name: projectName
  location: location
  identity: { type: 'SystemAssigned' } // <-- the identity under test
  properties: {}
}

resource model 'Microsoft.CognitiveServices/accounts/deployments@2025-06-01' = {
  parent: foundry
  name: modelName
  sku: { name: modelSku, capacity: modelCapacity }
  properties: {
    model: { format: 'OpenAI', name: modelName, version: modelVersion }
  }
  dependsOn: [project]
}

resource vault 'Microsoft.KeyVault/vaults@2023-07-01' = {
  name: 'kv-${suffix}'
  location: location
  properties: {
    tenantId: tenant().tenantId
    sku: { family: 'A', name: 'standard' }
    enableRbacAuthorization: true
    enableSoftDelete: true
    softDeleteRetentionInDays: 7
    publicNetworkAccess: 'Enabled'
  }
}

// Holds a target and a token audience. There is no secret in it.
resource connection 'Microsoft.CognitiveServices/accounts/projects/connections@2025-06-01' = {
  parent: project
  name: connectionName
  properties: any({
    category: 'OpenAPI'
    authType: 'ProjectManagedIdentity'
    target: vault.properties.vaultUri
    #disable-next-line no-hardcoded-env-urls
    audience: 'https://vault.azure.net' // public Azure cloud
    metadata: { type: 'openapi' }
  })
}

resource projectFoundryUser 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  name: guid(foundry.id, project.id, foundryUserRoleId)
  scope: foundry
  properties: {
    roleDefinitionId: foundryUserRoleId
    principalId: project.identity.principalId
    principalType: 'ServicePrincipal'
  }
}

resource developerFoundryUser 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  name: guid(foundry.id, developerPrincipalId, foundryUserRoleId)
  scope: foundry
  properties: {
    roleDefinitionId: foundryUserRoleId
    principalId: developerPrincipalId
    principalType: developerPrincipalType
  }
}

resource logs 'Microsoft.OperationalInsights/workspaces@2023-09-01' = {
  name: 'log-${suffix}'
  location: location
  properties: {
    sku: { name: 'PerGB2018' }
    retentionInDays: 30
  }
}

resource vaultAudit 'Microsoft.Insights/diagnosticSettings@2021-05-01-preview' = {
  name: 'audit'
  scope: vault
  properties: {
    workspaceId: logs.id
    logAnalyticsDestinationType: 'Dedicated' // -> AZKVAuditLogs table
    logs: [{ category: 'AuditEvent', enabled: true }]
  }
}

output FOUNDRY_PROJECT_ENDPOINT string = 'https://${foundryName}.services.ai.azure.com/api/projects/${projectName}'
output MODEL_DEPLOYMENT_NAME string = model.name
output CONNECTION_ID string = connection.id
output PROJECT_PRINCIPAL_ID string = project.identity.principalId
output ACCOUNT_PRINCIPAL_ID string = foundry.identity.principalId
output KEY_VAULT_ID string = vault.id
output KEY_VAULT_URI string = vault.properties.vaultUri
output LOG_WORKSPACE_ID string = logs.properties.customerId
