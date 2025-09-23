# Azure AI Foundry Agent Service Setup

This Flask application now uses **real Azure AI Foundry agents** instead of just API calls with system prompts. This means your agents will be created in your Azure AI Foundry portal and can be managed there.

## Prerequisites

1. **Azure AI Foundry Project**: You need an Azure AI Foundry project set up
2. **Azure CLI**: Install and login with `az login`
3. **Model Deployment**: A deployed model (like GPT-4o) in your project
4. **Permissions**: Azure AI User role at the project scope

## Setup Instructions

### Option 1: Quick Setup (PowerShell)
1. Edit `test_env.ps1` and set your project endpoint
2. Run: `.\test_env.ps1`

### Option 2: Manual Setup
1. Set environment variables:
   ```powershell
   $env:AZURE_AI_FOUNDRY_PROJECT_ENDPOINT = "https://your-foundry.services.ai.azure.com/api/projects/your-project"
   $env:AZURE_AI_FOUNDRY_MODEL_DEPLOYMENT = "gpt-4o"
   ```

2. Test the connection:
   ```
   python test_azure_agent.py
   ```

3. Run the Flask app:
   ```
   python app.py
   ```

### Finding Your Project Endpoint

1. Go to [Azure AI Foundry portal](https://ai.azure.com)
2. Navigate to your project
3. Go to **Libraries** > **Azure AI Foundry**
4. Copy the endpoint (format: `https://<resource>.services.ai.azure.com/api/projects/<project>`)

### Finding Your Model Deployment

1. In Azure AI Foundry portal
2. Go to **Models + Endpoints**
3. Note the deployment name (e.g., `gpt-4o`, `gpt-4o-mini`)

## What's New

- **Real Azure Agents**: Agents are created in your Azure AI Foundry portal
- **Thread-based Conversations**: Each conversation maintains context
- **Agent Management**: Agents persist between sessions
- **Cloud Cost Controller**: Pre-configured agent template for cost optimization

## Features

1. **Settings Tab**: Configure Azure AI Foundry connection and create agents
2. **Agent Templates**: Pre-built templates including Cloud Cost Controller
3. **Chat Tab**: Interact with your real Azure AI agents
4. **Configuration Management**: Save and load different agent configurations

## Troubleshooting

- **Authentication**: Ensure `az login` is successful
- **Permissions**: You need Azure AI User role on the project
- **Endpoint Format**: Must include `/api/projects/` in the URL
- **Model Name**: Use deployment name, not model name

## Testing

The `test_azure_agent.py` script will:
1. Create a real Cloud Cost Controller agent in Azure
2. Start a conversation thread
3. Send a test message about cost optimization
4. Display the agent's response

After successful testing, you can see your agent in the Azure AI Foundry portal!