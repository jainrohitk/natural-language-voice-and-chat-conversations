# Simple test script for Azure Agent Service
# Set these variables with your actual values

$env:AZURE_AI_FOUNDRY_PROJECT_ENDPOINT = "https://my-ai-foundry-rkj.services.ai.azure.com/api/projects/firstProject"
$env:AZURE_AI_FOUNDRY_MODEL_DEPLOYMENT = "gpt-4.1"

Write-Host "Environment variables set:" -ForegroundColor Green
Write-Host "AZURE_AI_FOUNDRY_PROJECT_ENDPOINT = $env:AZURE_AI_FOUNDRY_PROJECT_ENDPOINT" -ForegroundColor Gray
Write-Host "AZURE_AI_FOUNDRY_MODEL_DEPLOYMENT = $env:AZURE_AI_FOUNDRY_MODEL_DEPLOYMENT" -ForegroundColor Gray

Write-Host ""
Write-Host "Please edit this file and set your actual project endpoint before running:" -ForegroundColor Yellow
Write-Host "1. Replace YOUR_PROJECT_ENDPOINT_HERE with your Azure AI Foundry project endpoint" -ForegroundColor Gray
Write-Host "2. Format: https://your-foundry.services.ai.azure.com/api/projects/your-project" -ForegroundColor Gray
Write-Host "3. Save the file and run again" -ForegroundColor Gray

if ($env:AZURE_AI_FOUNDRY_PROJECT_ENDPOINT -eq "YOUR_PROJECT_ENDPOINT_HERE") {
    Write-Host ""
    Write-Host "❌ Please set your project endpoint first!" -ForegroundColor Red
    exit 1
}

Write-Host ""
Write-Host "Running test..." -ForegroundColor Cyan
python test_azure_agent.py