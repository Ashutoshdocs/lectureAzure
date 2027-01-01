@description('Azure region')
param location string = resourceGroup().location

@description('Globally unique Foundry account name')
param foundryAccountName string

@description('Foundry project name')
param projectName string = 'foundry-project'

@description('Model deployment name used by the application')
param modelDeploymentName string = 'chat-model'

@description('Model catalog format')
param modelFormat string = 'OpenAI'

@description('Model catalog name; verify availability before deployment')
param modelName string = 'gpt-4o-mini'

@description('Model version; verify availability before deployment')
param modelVersion string = '2024-07-18'

@description('Deployment SKU; verify it is supported for this model/region')
param modelSkuName string = 'GlobalStandard'

@minValue(1)
@description('Deployment capacity; allowed values depend on model and SKU')
param modelCapacity int = 1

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
}

output endpoint string = foundry.properties.endpoint
output foundryAccountId string = foundry.id
output projectName string = project.name
output modelDeploymentName string = deployment.name
