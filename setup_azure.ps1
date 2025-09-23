#!/usr/bin/env powershell
# Azure AI Foundry Environment Setup Script
# Run this script before testing the Azure Agent Service

Write-Host "🔧 Azure AI Foundry Agent Service Setup" -ForegroundColor Green
Write-Host "=======================================" -ForegroundColor Green

# Check if Azure CLI is installed
try {
    $azVersion = az --version
    Write-Host "✅ Azure CLI is installed" -ForegroundColor Green
} catch {
    Write-Host "❌ Azure CLI is not installed or not in PATH" -ForegroundColor Red
    Write-Host "Please install Azure CLI from: https://docs.microsoft.com/en-us/cli/azure/install-azure-cli" -ForegroundColor Yellow
    exit 1
}

# Check if user is logged in to Azure
try {
    $account = az account show 2>$null
    if ($account) {
        Write-Host "✅ Logged in to Azure" -ForegroundColor Green
    } else {
        Write-Host "❌ Not logged in to Azure" -ForegroundColor Red
        Write-Host "Please run: az login" -ForegroundColor Yellow
        exit 1
    }
} catch {
    Write-Host "❌ Not logged in to Azure" -ForegroundColor Red
    Write-Host "Please run: az login" -ForegroundColor Yellow
    exit 1
}

Write-Host ""
Write-Host "📝 Environment Variables Setup" -ForegroundColor Cyan
Write-Host "==============================" -ForegroundColor Cyan

# Prompt for Azure AI Foundry Project Endpoint
Write-Host ""
Write-Host "🌐 Please provide your Azure AI Foundry Project Endpoint:" -ForegroundColor Yellow
Write-Host "Format: https://your-foundry-resource.services.ai.azure.com/api/projects/your-project" -ForegroundColor Gray
Write-Host "You can find this in the Azure AI Foundry portal under 'Libraries > Azure AI Foundry'" -ForegroundColor Gray
$projectEndpoint = Read-Host "Project Endpoint"

if ([string]::IsNullOrWhiteSpace($projectEndpoint)) {
    Write-Host "❌ Project endpoint is required" -ForegroundColor Red
    exit 1
}

# Prompt for Model Deployment Name
Write-Host ""
Write-Host "🤖 Please provide your Model Deployment Name:" -ForegroundColor Yellow
Write-Host "Common names: gpt-4o, gpt-4o-mini, gpt-4, etc." -ForegroundColor Gray
Write-Host "You can find this in 'Models + Endpoints' in the Azure AI Foundry portal" -ForegroundColor Gray
$modelDeployment = Read-Host "Model Deployment Name (default: gpt-4o)"

if ([string]::IsNullOrWhiteSpace($modelDeployment)) {
    $modelDeployment = "gpt-4o"
}

# Set environment variables for current session
$env:AZURE_AI_FOUNDRY_PROJECT_ENDPOINT = $projectEndpoint
$env:AZURE_AI_FOUNDRY_MODEL_DEPLOYMENT = $modelDeployment

Write-Host ""
Write-Host "✅ Environment variables set for current session:" -ForegroundColor Green
Write-Host "AZURE_AI_FOUNDRY_PROJECT_ENDPOINT = $projectEndpoint" -ForegroundColor Gray
Write-Host "AZURE_AI_FOUNDRY_MODEL_DEPLOYMENT = $modelDeployment" -ForegroundColor Gray

Write-Host ""
Write-Host "🧪 Testing Azure AI Agent Service..." -ForegroundColor Cyan
Write-Host "====================================" -ForegroundColor Cyan

# Run the test script
try {
    python test_azure_agent.py
} catch {
    Write-Host "❌ Error running test script: $_" -ForegroundColor Red
    exit 1
}

Write-Host ""
Write-Host "🎯 Setup Complete!" -ForegroundColor Green
Write-Host ""
Write-Host "💡 To make these environment variables permanent:" -ForegroundColor Yellow
Write-Host "1. Add them to your system environment variables, or" -ForegroundColor Gray
Write-Host "2. Create a .env file in your project directory" -ForegroundColor Gray
Write-Host ""
Write-Host "🚀 Next Steps:" -ForegroundColor Cyan
Write-Host "1. Run the Flask app: python app.py" -ForegroundColor Gray
Write-Host "2. Open http://localhost:5001 in your browser" -ForegroundColor Gray
Write-Host "3. Configure your agent settings and start chatting!" -ForegroundColor Gray