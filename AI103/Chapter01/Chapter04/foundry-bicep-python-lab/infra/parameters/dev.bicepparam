using '../main.bicep'

param projectName = 'foundry-projectblaze'
param modelDeploymentName = 'chat-model'

// To use another model, change these together. Check availability in the
// Foundry model catalog for your region first.
param modelFormat = 'OpenAI'
param modelName = 'gpt-5.4-mini'
param modelVersion = '2026-03-17'
param modelSkuName = 'GlobalStandard'
param modelCapacity = 10

// Filled in by lab.py (or by you, see the manual steps in the README).
param principalId = readEnvironmentVariable('AZURE_PRINCIPAL_ID', '')
