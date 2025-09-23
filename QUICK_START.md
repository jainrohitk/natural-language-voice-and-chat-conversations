# Quick Start Guide

## Getting Started

1. **Install Dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

2. **Start the Application**:
   ```bash
   python app.py
   ```

3. **Open in Browser**:
   Navigate to `http://127.0.0.1:5000`

## Configuration Steps

### Step 1: Configure Azure AI Foundry Settings
1. Click on the **Settings** tab
2. Fill in the following fields:
   - **Azure AI Foundry Target URL**: 
     ```
     https://my-ai-foundry-rkj.cognitiveservices.azure.com/openai/deployments/gpt-4.1/chat/completions?api-version=2025-01-01-preview
     ```
   - **Model Access Key**: Your Azure AI Foundry API key
   - **Model Name**: `gpt-4.1` (or your model name)

### Step 2: Test Connection
1. Click the **Test Connection** button
2. Wait for the success message
3. The **Save Configuration** button will be enabled

### Step 3: Save Configuration
1. Click **Save Configuration**
2. Your settings will be saved to a `.env` file
3. The configuration is now persistent

### Step 4: Start Chatting
1. Click on the **Chat** tab
2. Type your message in the text area
3. Press Enter or click **Send**
4. Enjoy conversing with your Azure AI Foundry model!

## Features Included

✅ **Settings Management**
- Secure configuration storage
- Connection testing
- Form validation

✅ **Chat Interface**
- Real-time messaging
- Conversation history
- Professional UI

✅ **Security**
- API keys stored in .env file
- Never logged or displayed
- Secure connection testing

✅ **Error Handling**
- Comprehensive error messages
- User-friendly feedback
- Robust validation

## Troubleshooting

**Connection Issues:**
- Verify your Azure AI Foundry URL is complete with API version
- Check that your API key is valid and has proper permissions
- Ensure your Azure AI Foundry service is running

**Application Issues:**
- Check the terminal/console for error messages
- Verify all dependencies are installed
- Make sure you're accessing http://127.0.0.1:5000

**Configuration Issues:**
- Ensure the .env file is created in the project root
- Check that all required fields are filled
- Test the connection before saving