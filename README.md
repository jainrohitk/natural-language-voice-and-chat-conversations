# Real-time Multimodal Collaboration Platform using Azure AI Foundry

A comprehensive Flask web application that provides seamless natural voice conversation, chat, and Azure resource management capabilities. This intelligent platform combines Azure AI Foundry's reasoning capabilities with real-time Azure resource awareness, creating a context-aware assistant for Azure management tasks through natural voice and text interactions.

## Features

### 🎯 **Core Capabilities**
- **Real-time Multimodal Interface**: Seamless integration of chat, natural voice conversation.
- **Intelligent Azure Resource Management**: Context-aware chat assistant that can fetch and display Azure resource details in real-time
- **Azure MCP Integration**: Direct integration with Azure Model Context Protocol for live resource querying

### �️ **Natural Voice Conversation**
- **Real-time Voice Processing**: Live natural voice conversation capabilities
- **Voice Interaction**: Fluid, natural voice conversations with the AI assistant
- **Voice Integration**: Seamless voice conversation experience integrated with chat functionality

### 💬 **Chat & Reasoning**
- **Interactive Chat**: Real-time chat interface with advanced reasoning capabilities
- **Azure-aware Responses**: Chat assistant understands Azure contexts and provides relevant resource information
- **Conversation History**: Maintains context across conversations for better user experience
- **Intelligent Routing**: Automatically distinguishes between general chat and Azure resource queries


### ⚙️ **Configuration & Management**
- **Configuration Management**: Secure storage of Azure AI Foundry credentials
- **Multiple Configuration Presets**: Save and manage multiple Azure AI Foundry configurations
- **Connection Testing**: Test Azure AI Foundry connectivity before saving configuration
- **Azure Resource Access**: Real-time access to Azure subscriptions, resource groups, storage accounts, and cognitive services

### 🎨 **User Experience**
- **Professional UI**: Clean, responsive design with tabbed interface (Settings, Chat, Voice Conversation, Azure MCP)
- **Real-time Updates**: Live updates of Azure resource information
- **Error Handling**: Comprehensive error handling and user feedback
- **Security**: API keys and credentials are securely stored and managed

## Prerequisites

- Python 3.11 or higher
- Azure AI Foundry account with API access
- Azure AI Foundry model deployment
- Azure subscription with appropriate permissions for resource management
- Azure CLI installed and authenticated (for Azure MCP functionality)

## Installation

1. Clone or download this repository
2. Create a virtual environment:
   ```bash
   python -m venv venv
   venv\Scripts\activate  # On Windows
   # source venv/bin/activate  # On macOS/Linux
   ```

3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

## Configuration

1. Start the application:
   ```bash
   python app.py
   ```

2. Open your browser and navigate to `http://127.0.0.1:5000`

3. Go to the **Settings** tab and configure:
   - **Azure AI Foundry Target URL**: Your complete endpoint URL (including API version)
     - Example: `https://my-ai-foundry-rkj.cognitiveservices.azure.com/openai/deployments/gpt-4.1/chat/completions?api-version=2025-01-01-preview`
   - **Model Access Key**: Your Azure AI Foundry API key
   - **Model Name**: The name of your deployed model (optional)

4. Click **Test Connection** to verify your configuration
5. Once the test succeeds, click **Save Configuration** to store the settings

## Usage

### Settings Tab

#### Option 1: Quick Configuration
- Configure your Azure AI Foundry connection parameters
- Test the connection before saving
- Save directly as the active configuration

#### Option 2: Save as Preset
1. Fill in your Azure AI Foundry details
2. Check "Save as preset for easy reuse"
3. Enter a unique Configuration ID and Display Name
4. Test connection and save
5. The configuration will be saved for future use

#### Managing Saved Configurations
- **Load**: Select a configuration from the dropdown and click "Load" to fill the form
- **Activate**: Select and click "Activate" to make it the active configuration immediately
- **Delete**: Remove unwanted configurations from your saved presets

### Chat Tab

The intelligent chat interface provides both general AI conversation and Azure resource management capabilities:

#### 🤖 **General Chat**
- Start conversations with your Azure AI Foundry model
- Advanced reasoning and problem-solving capabilities
- Natural language processing for complex queries
- View conversation history and maintain context

#### 🔵 **Azure Resource-Aware Chat**
The chat assistant automatically detects Azure-related queries and provides real-time resource information:

**Supported Azure Queries:**
- `"list my resource groups"` → Displays all resource groups with locations
- `"show me storage accounts"` → Lists storage accounts with SKUs and types
- `"what cognitive services do I have?"` → Shows AI services with details and configurations
- `"tell me about my Azure resources"` → General Azure resource overview

**Smart Features:**
- **Automatic Detection**: Recognizes Azure-related questions without special commands
- **Real-time Data**: Fetches live data from your Azure subscription
- **Formatted Responses**: Structured, easy-to-read responses with icons and organization
- **Visual Distinction**: Azure MCP responses have special styling with 🔵 Azure MCP badge
- **Seamless Integration**: Works alongside general chat - no mode switching required

#### 🎛️ **Chat Controls**
- Send messages using Enter key or the Send button
- Reset conversation to start fresh
- Automatic conversation history management
- Real-time typing indicators and status updates

### Voice Conversation Tab
- **Natural Voice Processing**: Live, natural voice conversation capabilities
- **Voice-to-Text**: Convert speech to text for seamless chat input
- **Text-to-Speech**: Hear AI responses in natural, conversational voice
- **Voice Configuration**: Manage voice settings and conversation preferences
- **Real-time Interaction**: Fluid, real-time voice conversations with the AI assistant

### Azure MCP Tab
Direct Azure resource management interface:
- **Resource Groups**: View and manage Azure resource groups
- **Storage Accounts**: Access storage account details and configurations
- **Cognitive Services**: Monitor AI service deployments and usage
- **Blob Upload**: Direct file upload to Azure storage
- **Real-time Sync**: Live updates from Azure subscription

## Security Features

- API keys are stored securely in `.env` file
- Credentials are never logged or displayed in the UI
- Connection testing validates credentials before storage
- Environment variables are properly isolated

## File Structure

```
flask/
├── app.py                    # Main Flask application with Azure MCP integration
├── azure_mcp_client.py      # Azure Model Context Protocol client
├── requirements.txt          # Python dependencies
├── .env.template            # Environment variables template
├── configs.ini.template     # Configuration presets template
├── .gitignore              # Git ignore rules
├── README.md               # This file
├── templates/
│   └── index.html          # Main HTML template with chat, voice conversation, and Azure MCP tabs
└── static/
    ├── css/
    │   └── style.css       # Application styling with Azure MCP components
    └── js/
        ├── app.js          # Main frontend JavaScript with chat integration
        ├── audio.js        # Voice conversation processing functionality
        ├── audio_webrtc.js # WebRTC voice conversation capabilities
        ├── azure_mcp.js    # Azure MCP frontend integration
        └── theme.js        # UI theme management
```

## API Endpoints

### Core Application
- `GET /` - Main application page with multimodal interface
- `POST /test_connection` - Test Azure AI Foundry connection
- `POST /save_config` - Save configuration to .env file and optionally as preset
- `GET /get_saved_configs` - Get all saved configuration presets
- `GET /load_config/<config_name>` - Load a specific configuration
- `POST /activate_config` - Activate a saved configuration
- `DELETE /delete_config/<config_name>` - Delete a saved configuration
- `GET /get_config` - Retrieve current configuration (without API key)

### Chat & AI Interaction
- `POST /chat` - Send chat message with intelligent Azure query detection
- `POST /reset_conversation` - Reset conversation history

### Voice Conversation & Processing
- `POST /sessions` - Create voice conversation session for real-time processing
- `POST /upload_audio` - Upload audio files for voice processing
- `GET /get_audio_config` - Retrieve voice conversation configuration

### Azure MCP Integration
- `GET /azure/resource_groups` - Get Azure resource groups via MCP
- `GET /azure/storage_accounts` - Get Azure storage accounts via MCP
- `GET /azure/cognitive_services` - Get Azure cognitive services via MCP
- `POST /azure/upload_blob` - Upload files to Azure blob storage via MCP

## Key Technologies & Integrations

### 🔵 **Azure Model Context Protocol (MCP)**
- **Real-time Resource Access**: Direct integration with Azure subscription for live resource data
- **Intelligent Query Routing**: Automatic detection and routing of Azure-related questions
- **Seamless Authentication**: Uses Azure CLI authentication for secure access
- **Multi-Resource Support**: Access to resource groups, storage accounts, cognitive services, and more

### 🤖 **Azure AI Foundry Integration**
- **Advanced Reasoning**: Leverages Azure AI Foundry's powerful language models
- **Context-Aware Responses**: Maintains conversation context for better user experience
- **Flexible Model Support**: Compatible with various Azure AI Foundry model deployments

### 🗣️ **Real-time Natural Voice Conversation**
- **WebRTC Integration**: Real-time voice conversation streaming capabilities
- **Voice Interaction**: Natural, fluid voice conversations with AI assistant
- **Voice Session Management**: Efficient voice conversation session handling and processing

## Error Handling

The application includes comprehensive error handling for:
- Network connectivity issues with Azure services
- Invalid API credentials and authentication failures
- Azure AI Foundry service errors and rate limiting
- Azure MCP connection and permission issues
- Configuration file problems and validation errors
- Voice conversation processing and WebRTC connection issues
- Client-side validation and user input errors

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test thoroughly
5. Submit a pull request

## License

This project is open source and available under the MIT License.

## Support

For issues related to:
- **Azure AI Foundry**: Check your Azure portal and API credentials
- **Application bugs**: Review the browser console and Flask logs
- **Configuration**: Ensure your .env file follows the template format

## Version History

- **v2.0.0**: Major update with Azure MCP integration and multimodal capabilities
  - Added intelligent Azure resource-aware chat assistant
  - Integrated Azure Model Context Protocol for real-time resource access
  - Added real-time natural voice conversation and voice interaction
  - Enhanced UI with Azure MCP tab and improved chat interface
  - Added automatic Azure query detection and routing
- **v1.0.0**: Initial release with basic chat and configuration features