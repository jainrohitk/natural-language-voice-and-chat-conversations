# Configuration Management Features

## New Enhanced Settings Tab

Your Flask application now includes powerful configuration management features:

### 🎯 **Multiple Configuration Presets**
- Save multiple Azure AI Foundry configurations with custom names
- Easy switching between different models or environments
- Secure storage in `configs.ini` file

### 📋 **Configuration Dropdown**
- See all your saved configurations at a glance
- Displays configuration name, model, and active status
- Quick selection and management

### ⚡ **Quick Actions**
- **Load**: Fill form with selected configuration
- **Activate**: Immediately switch to selected configuration  
- **Delete**: Remove unwanted configurations

### 💾 **Save Options**
1. **Quick Save**: Save directly as active configuration
2. **Save as Preset**: Store for future reuse with custom name

## How to Use

### Creating Your First Preset
1. Go to the Settings tab
2. Fill in your Azure AI Foundry details:
   - Target URL (complete endpoint with API version)
   - API Key
   - Model Name
3. Check ☑️ "Save as preset for easy reuse"
4. Enter:
   - **Configuration ID**: `gpt4-production` (unique identifier)
   - **Display Name**: `GPT-4.1 Production` (friendly name)
5. Click "Test Connection"
6. Click "Save Configuration"

### Managing Multiple Configurations

Example setup for different environments:

**Configuration 1: Production**
- ID: `gpt4-prod`
- Display: `GPT-4.1 Production`
- URL: `https://prod-foundry.cognitiveservices.azure.com/...`

**Configuration 2: Development**
- ID: `gpt35-dev`  
- Display: `GPT-3.5 Development`
- URL: `https://dev-foundry.cognitiveservices.azure.com/...`

**Configuration 3: Testing**
- ID: `gpt4-test`
- Display: `GPT-4.1 Testing`
- URL: `https://test-foundry.cognitiveservices.azure.com/...`

### Switching Configurations
1. Select configuration from dropdown
2. Click "Activate" for immediate use
3. Or click "Load" to edit before saving

### Security Features
- API keys are encrypted and stored securely
- Configuration files are excluded from git
- No sensitive data in logs or UI display

## Benefits

✅ **No Re-typing**: Save configurations once, reuse forever
✅ **Environment Management**: Easily switch between dev/test/prod
✅ **Team Sharing**: Share configuration templates (without API keys)
✅ **Quick Testing**: Test different models and endpoints
✅ **Backup Ready**: All configurations stored locally

## File Storage

- **Active Configuration**: `.env` file (current settings)
- **Saved Presets**: `configs.ini` file (all saved configurations)
- **Templates**: `.env.template` and `configs.ini.template` for reference

Start using these features now - your configuration management just got a lot easier! 🚀