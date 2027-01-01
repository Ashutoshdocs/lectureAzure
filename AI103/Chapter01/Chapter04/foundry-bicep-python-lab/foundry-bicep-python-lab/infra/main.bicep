@description('Azure region. Defaults to the region of the resource group.')
param location string = resourceGroup().location

@description('Globally unique account name. The default is derived from the resource group, so it needs no editing.')
@minLength(2)
@maxLength(64)
param foundryAccountName string = 'foundry-${uniqueString(resourceGroup().id)}'

@description('Foundry project name')
param projectName string = 'foundry-project'

@description('Deployment name. This is what the Python code passes as "model".')
param modelDeploymentName string = 'chat-model'

@description('Model catalog format')
param modelFormat string = 'OpenAI'

@description('Model catalog name')
param modelName string = 'gpt-5.4-mini'

@description('Model version')
param modelVersion string = '2026-03-17'

@description('Deployment SKU')
param modelSkuName string = 'GlobalStandard'

@minValue(1)
@description('Rate limit in units of 1,000 tokens per minute. This is a limit, not a prepaid amount.')
param modelCapacity int = 10

@description('Object ID of the user allowed to call the model. Empty skips the role assignment.')
param principalId string = ''

// Built-in role "Cognitive Services OpenAI User": call models, but not manage them.
var openAiUserRoleId = '5e0bd9bd-7b93-4f28-af87-19fc36ad61bd'

resource foundry 'Microsoft.CognitiveServices/accounts@2025-06-01' = {
  name: foundryAccountName
  location: location
  kind: 'AIServices'
  sku: { name: 'S0' }
  identity: { type: 'SystemAssigned' }
  properties: {
    allowProjectManagement: true
    customSubDomainName: foundryAccountName
    publicNetworkAccess: 'Enabled'
    disableLocalAuth: true // No API keys: callers must sign in with Microsoft Entra ID.
  }
}

resource project 'Microsoft.CognitiveServices/accounts/projects@2025-06-01' = {
  parent: foundry
  name: projectName
  location: location
  identity: { type: 'SystemAssigned' }
  properties: {}
}

resource deployment 'Microsoft.CognitiveServices/accounts/deployments@2025-06-01' = {
  parent: foundry
  name: modelDeploymentName
  sku: {
    name: modelSkuName
    capacity: modelCapacity
  }
  properties: {
    model: {
      format: modelFormat
      name: modelName
      version: modelVersion
    }
  }
  // Changing one account in parallel can fail with a conflict, so go one at a time.
  dependsOn: [
    project
  ]
}

resource modelAccess 'Microsoft.Authorization/roleAssignments@2022-04-01' = if (!empty(principalId)) {
  name: guid(foundry.id, principalId, openAiUserRoleId)
  scope: foundry
  properties: {
    principalId: principalId
    principalType: 'User'
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', openAiUserRoleId)
  }
}

output endpoint string = 'https://${foundry.properties.customSubDomainName}.openai.azure.com/'
output foundryAccountName string = foundry.name
output projectName string = project.name
output modelDeploymentName string = deployment.name
