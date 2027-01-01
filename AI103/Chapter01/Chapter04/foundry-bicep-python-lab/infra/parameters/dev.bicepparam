using '../main.bicep'

param location = 'eastus'
param foundryAccountName = 'REPLACE_WITH_UNIQUE_NAME'
param projectName = 'foundry-project'
param modelDeploymentName = 'chat-model'

// Verify model, version, SKU and capacity in the Foundry catalog for your
// subscription and region before deploying.
param modelFormat = 'OpenAI'
param modelName = 'gpt-4o-mini'
param modelVersion = '2024-07-18'
param modelSkuName = 'GlobalStandard'
param modelCapacity = 1
