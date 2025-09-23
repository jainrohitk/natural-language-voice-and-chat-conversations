// Global variables
let conversationHistory = [];
let currentThreadId = null; // Track current thread for continuity
let isConfigured = false;
let savedConfigurations = {};

// Initialize the application
document.addEventListener('DOMContentLoaded', function() {
    loadConfiguration();
    loadSavedConfigurations();
    // loadAgentTemplates(); // Removed since agent template dropdown was removed
    checkChatConfiguration();
    
    // Initialize model display
    updateChatModelDisplay('Not configured');
});

// Tab functionality
function showTab(tabName) {
    // Hide all tab contents
    const tabContents = document.querySelectorAll('.tab-content');
    tabContents.forEach(tab => tab.classList.remove('active'));
    
    // Remove active class from all tab buttons
    const tabButtons = document.querySelectorAll('.tab-btn');
    tabButtons.forEach(btn => btn.classList.remove('active'));
    
    // Show selected tab
    document.getElementById(tabName).classList.add('active');
    event.target.classList.add('active');
    
    // Update tab navigation background position
    const tabNav = document.querySelector('.tab-nav');
    const activeTabIndex = Array.from(tabButtons).indexOf(event.target);
    tabNav.setAttribute('data-active', activeTabIndex);
}

// Load existing configuration
async function loadConfiguration() {
    try {
        const response = await fetch('/get_config');
        const config = await response.json();
        
        if (config.url) {
            document.getElementById('azure-url').value = config.url;
        }
        if (config.model_name) {
            document.getElementById('model-name').value = config.model_name;
        }
        if (config.system_prompt) {
            document.getElementById('system-prompt').value = config.system_prompt;
        }
        // Agent template dropdown removed - using 'custom' by default
        
        // If configuration exists, enable chat
        if (config.url) {
            isConfigured = true;
            checkChatConfiguration();
            updateChatModelDisplay(config.model_name);
        }
    } catch (error) {
        console.error('Error loading configuration:', error);
    }
}

// Update chat model display
function updateChatModelDisplay(modelName) {
    const chatTitleElement = document.getElementById('chat-title-model');
    
    if (chatTitleElement) {
        chatTitleElement.textContent = modelName || 'Azure AI Foundry';
    }
}

// Test connection to Azure AI Foundry
async function testConnection() {
    const testBtn = document.getElementById('test-btn');
    const saveBtn = document.getElementById('save-btn');
    const statusDiv = document.getElementById('status-message');
    
    // Get form values
    const url = document.getElementById('azure-url').value.trim();
    const modelName = document.getElementById('model-name').value.trim();
    
    if (!url) {
        showStatus('Please fill in the Azure AI Foundry Project Endpoint', 'error');
        return;
    }
    
    // Validate endpoint format
    if (!url.includes('services.ai.azure.com/api/projects/')) {
        showStatus('Invalid endpoint format. Please use Azure AI Foundry project endpoint.\n\nCorrect format: https://your-foundry.services.ai.azure.com/api/projects/your-project', 'error');
        return;
    }
    
    // Disable button and show loading
    testBtn.disabled = true;
    testBtn.textContent = 'Testing...';
    saveBtn.disabled = true;
    
    try {
        const response = await fetch('/test_connection', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                url: url,
                model_name: modelName
            })
        });
        
        const result = await response.json();
        
        if (result.success) {
            showStatus(result.message, 'success');
            saveBtn.disabled = false;
            updateChatModelDisplay(modelName);
        } else {
            showStatus(result.message, 'error');
            saveBtn.disabled = true;
        }
        
    } catch (error) {
        showStatus('Error testing connection: ' + error.message, 'error');
        saveBtn.disabled = true;
    } finally {
        testBtn.disabled = false;
        testBtn.textContent = 'Test Connection';
    }
}

// Load saved configurations
async function loadSavedConfigurations() {
    try {
        const response = await fetch('/get_saved_configs');
        const result = await response.json();
        
        if (result.success) {
            savedConfigurations = result.configs;
            populateConfigDropdown(result.configs, result.active_config);
        }
    } catch (error) {
        console.error('Error loading saved configurations:', error);
    }
}

// Populate the configuration dropdown
function populateConfigDropdown(configs, activeConfig) {
    const dropdown = document.getElementById('saved-configs-dropdown');
    
    // Clear existing options (except the first one)
    dropdown.innerHTML = '<option value="">Select a saved configuration...</option>';
    
    // Add configurations to dropdown
    Object.keys(configs).forEach(configKey => {
        const config = configs[configKey];
        const option = document.createElement('option');
        option.value = configKey;
        option.textContent = `${config.display_name} (${config.model_deployment || 'No model'})`;
        
        // Mark active configuration
        if (configKey === activeConfig) {
            option.textContent += ' [Active]';
            option.selected = true;
        }
        
        dropdown.appendChild(option);
    });
    
    // Enable/disable buttons based on selection
    updateConfigButtons();
}

// Update configuration management buttons
function updateConfigButtons() {
    const dropdown = document.getElementById('saved-configs-dropdown');
    const hasSelection = dropdown.value !== '';
    
    document.getElementById('load-config-btn').disabled = !hasSelection;
    document.getElementById('delete-config-btn').disabled = !hasSelection;
}

// Load selected configuration into form
async function loadSelectedConfig() {
    const dropdown = document.getElementById('saved-configs-dropdown');
    const configName = dropdown.value;
    
    if (!configName) return;
    
    try {
        // First load the config data into form
        const response = await fetch(`/load_config/${configName}`);
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }
        const result = await response.json();
        
        if (result.success) {
            const config = result.config;
            // Fill form fields
            document.getElementById('azure-url').value = config.url;
            document.getElementById('model-name').value = config.model_name;
            document.getElementById('system-prompt').value = config.system_prompt || '';
            // Agent template dropdown removed - using 'custom' by default
            
            // Now activate the configuration
            const activateResponse = await fetch('/activate_config', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    config_name: configName
                })
            });
            const activateResult = await activateResponse.json();
            if (activateResult.success) {
                // Reload configurations to update active status
                await loadSavedConfigurations();
                await loadConfiguration();
                isConfigured = true;
                checkChatConfiguration();
                // Update model display
                const currentConfig = await fetch('/get_config').then(r => r.json());
                updateChatModelDisplay(currentConfig.model_name);
                // Show a clear status message
                showStatus(`Configuration "${config.display_name}" loaded and activated.`, 'success');
                // Optionally, visually highlight the active config in the dropdown
                const dropdown = document.getElementById('saved-configs-dropdown');
                if (dropdown) {
                    dropdown.classList.add('config-just-activated');
                    setTimeout(() => dropdown.classList.remove('config-just-activated'), 1200);
                }
            } else {
                showStatus(`Loaded but failed to activate: ${activateResult.message}`, 'warning');
            }
        } else {
            console.error('Config load failed:', result.message);
            showStatus(result.message, 'error');
        }
    } catch (error) {
        showStatus('Error loading configuration: ' + error.message, 'error');
    }
}

// Create new configuration with defaults
function newConfiguration() {
    // Reset form to defaults
    document.getElementById('azure-url').value = '';
    document.getElementById('model-name').value = 'gpt-4o';
    document.getElementById('system-prompt').value = 'You are a helpful AI assistant. Provide clear, accurate, and concise responses to user questions. Be friendly, professional, and focus on being genuinely helpful.';
    
    // Reset dropdown selection
    const dropdown = document.getElementById('saved-configs-dropdown');
    dropdown.value = '';
    
    // Update button states
    document.getElementById('load-config-btn').disabled = true;
    document.getElementById('delete-config-btn').disabled = true;
    
    // Reset configuration state
    isConfigured = false;
    checkChatConfiguration();
    updateChatModelDisplay('');
    
    showStatus('Ready to create new configuration', 'info');
}

// Activate selected configuration
async function activateSelectedConfig() {
    const dropdown = document.getElementById('saved-configs-dropdown');
    const configName = dropdown.value;
    
    if (!configName) return;
    
    try {
        const response = await fetch('/activate_config', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                config_name: configName
            })
        });
        
        const result = await response.json();
        
        if (result.success) {
            showStatus(result.message, 'success');
            
            // Reload configurations to update active status
            await loadSavedConfigurations();
            await loadConfiguration();
            
            isConfigured = true;
            checkChatConfiguration();
            
            // Update model display
            const config = await fetch('/get_config').then(r => r.json());
            updateChatModelDisplay(config.model_name);
        } else {
            showStatus(result.message, 'error');
        }
    } catch (error) {
        showStatus('Error activating configuration: ' + error.message, 'error');
    }
}

// Delete selected configuration
async function deleteSelectedConfig() {
    const dropdown = document.getElementById('saved-configs-dropdown');
    const configName = dropdown.value;
    
    if (!configName) return;
    
    const config = savedConfigurations[configName];
    const confirmDelete = confirm(`Are you sure you want to delete the configuration "${config.display_name}"?`);
    
    if (!confirmDelete) return;
    
    try {
        const response = await fetch(`/delete_config/${configName}`, {
            method: 'DELETE'
        });
        
        const result = await response.json();
        
        if (result.success) {
            showStatus(result.message, 'success');
            
            // Reload configurations
            await loadSavedConfigurations();
        } else {
            showStatus(result.message, 'error');
        }
    } catch (error) {
        showStatus('Error deleting configuration: ' + error.message, 'error');
    }
}

// Toggle preset fields visibility
function togglePresetFields() {
    const checkbox = document.getElementById('save-as-preset');
    const presetFields = document.getElementById('preset-fields');
    
    if (checkbox.checked) {
        presetFields.style.display = 'block';
        
        // Auto-generate config name from URL if empty
        const url = document.getElementById('azure-url').value;
        const configNameField = document.getElementById('config-name');
        
        if (!configNameField.value && url) {
            const timestamp = new Date().toISOString().slice(0, 16).replace(/[:-]/g, '');
            configNameField.value = `config_${timestamp}`;
        }
    } else {
        presetFields.style.display = 'none';
    }
}

// Enhanced save configuration function
async function saveConfiguration() {
    const saveBtn = document.getElementById('save-btn');
    
    // Get form values
    const url = document.getElementById('azure-url').value.trim();
    const modelName = document.getElementById('model-name').value.trim();
    const systemPrompt = document.getElementById('system-prompt').value.trim();
    const agentType = 'custom'; // Default to custom since we removed agent template dropdown
    
    // Auto-populate preset fields based on model name
    const timestamp = new Date().toISOString().slice(0,16).replace(/[:-]/g, '').replace('T', 'T');
    const autoConfigName = modelName || `config_${timestamp}`;
    const autoDisplayName = modelName || `Configuration ${timestamp}`;
    
    // Set the hidden preset fields automatically
    document.getElementById('config-name').value = autoConfigName;
    document.getElementById('display-name').value = autoDisplayName;
    document.getElementById('save-as-preset').checked = true; // Always save as preset
    
    const saveAsPreset = true; // Always save as preset
    const configName = autoConfigName;
    const displayName = autoDisplayName;
    
    if (!url) {
        showStatus('Please fill in the Azure AI Foundry Project Endpoint', 'error');
        return;
    }
    
    // Validate endpoint format
    if (!url.includes('services.ai.azure.com/api/projects/')) {
        showStatus('Invalid endpoint format. Please use Azure AI Foundry project endpoint.\n\nCorrect format: https://your-foundry.services.ai.azure.com/api/projects/your-project', 'error');
        return;
    }
    
    // Disable button and show loading
    saveBtn.disabled = true;
    saveBtn.textContent = 'Saving...';
    
    try {
        const response = await fetch('/save_config', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                url: url,
                model_name: modelName,
                system_prompt: systemPrompt,
                agent_type: agentType,
                save_as_preset: saveAsPreset,
                config_name: configName,
                display_name: displayName
            })
        });
        
        const result = await response.json();
        
        if (result.success) {
            showStatus(result.message, 'success');
            isConfigured = true;
            checkChatConfiguration();
            
            // Reset preset fields
            document.getElementById('save-as-preset').checked = false;
            togglePresetFields();
            document.getElementById('config-name').value = '';
            document.getElementById('display-name').value = '';
            
            // Reload saved configurations
            await loadSavedConfigurations();
        } else {
            showStatus(result.message, 'error');
        }
        
    } catch (error) {
        showStatus('Error saving configuration: ' + error.message, 'error');
    } finally {
        saveBtn.disabled = true;
        saveBtn.textContent = 'Save Configuration';
    }
}

// Save configuration
async function saveConfigurationOld() {
    const saveBtn = document.getElementById('save-btn');
    
    // Get form values
    const url = document.getElementById('azure-url').value.trim();
    const modelName = document.getElementById('model-name').value.trim();
    
    if (!url) {
        showStatus('Please fill in URL field', 'error');
        return;
    }
    
    // Disable button and show loading
    saveBtn.disabled = true;
    saveBtn.textContent = 'Saving...';
    
    try {
        const response = await fetch('/save_config', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                url: url,
                api_key: apiKey,
                model_name: modelName
            })
        });
        
        const result = await response.json();
        
        if (result.success) {
            showStatus(result.message, 'success');
            isConfigured = true;
            checkChatConfiguration();
        } else {
            showStatus(result.message, 'error');
        }
        
    } catch (error) {
        showStatus('Error saving configuration: ' + error.message, 'error');
    } finally {
        saveBtn.disabled = true;
        saveBtn.textContent = 'Save Configuration';
    }
}

// Show status messages
function showStatus(message, type) {
    const statusDiv = document.getElementById('status-message');
    statusDiv.textContent = message;
    statusDiv.className = `status-message ${type}`;
    
    // Auto-hide success messages after 5 seconds
    if (type === 'success') {
        setTimeout(() => {
            statusDiv.textContent = '';
            statusDiv.className = 'status-message';
        }, 5000);
    }
}

// Check if chat is configured and enable/disable chat functionality
function checkChatConfiguration() {
    const sendBtn = document.getElementById('send-btn');
    const chatInput = document.getElementById('chat-input');
    const chatStatus = document.getElementById('chat-status');
    
    if (isConfigured) {
        sendBtn.disabled = false;
        chatInput.disabled = false;
        chatStatus.textContent = '';
        
        // Add enter key listener for chat input
        chatInput.addEventListener('keydown', function(event) {
            if (event.key === 'Enter' && !event.shiftKey) {
                event.preventDefault();
                sendMessage();
            }
        });
    } else {
        sendBtn.disabled = true;
        chatInput.disabled = true;
        chatStatus.textContent = 'Please configure Azure AI Foundry settings first';
        chatStatus.className = 'chat-status warning';
    }
}

// Send message to chat
async function sendMessage() {
    const chatInput = document.getElementById('chat-input');
    const sendBtn = document.getElementById('send-btn');
    const chatMessages = document.getElementById('chat-messages');
    const chatStatus = document.getElementById('chat-status');
    
    const message = chatInput.value.trim();
    if (!message) return;
    
    // Disable input and button
    chatInput.disabled = true;
    sendBtn.disabled = true;
    sendBtn.textContent = 'Sending...';
    
    // Add user message to chat
    addMessageToChat('user', message);
    
    // Clear input
    chatInput.value = '';
    
    try {
        const response = await fetch('/chat', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                message: message,
                history: conversationHistory,
                thread_id: null  // Always create new thread for each message (fresh conversation)
            })
        });
        
        const result = await response.json();
        
        if (result.success) {
            // Update thread ID from response (if available)
            if (result.thread_id) {
                currentThreadId = result.thread_id;
            }
            
            // Add AI response to chat with special formatting for Azure MCP responses
            if (result.source === 'azure_mcp') {
                addAzureMCPMessageToChat('azure-mcp', result.response);
            } else {
                addMessageToChat('assistant', result.response);
            }
            
            // Update conversation history
            conversationHistory.push(
                { role: 'user', content: message },
                { role: 'assistant', content: result.response }
            );
            
            // Keep conversation history reasonable (last 20 messages)
            if (conversationHistory.length > 20) {
                conversationHistory = conversationHistory.slice(-20);
            }
            
            chatStatus.textContent = '';
        } else {
            showChatError(result.message);
        }
        
    } catch (error) {
        showChatError('Error sending message: ' + error.message);
    } finally {
        // Re-enable input and button
        chatInput.disabled = false;
        sendBtn.disabled = false;
        sendBtn.textContent = 'Send';
        chatInput.focus();
    }
}

// Add message to chat display
function addMessageToChat(role, content) {
    const chatMessages = document.getElementById('chat-messages');
    
    const messageDiv = document.createElement('div');
    messageDiv.className = `message ${role}-message`;
    
    const timestamp = new Date().toLocaleTimeString();
    
    messageDiv.innerHTML = `
        <div class="message-header">
            <span class="message-role">${role === 'user' ? 'You' : 'AI Assistant'}</span>
            <span class="message-time">${timestamp}</span>
        </div>
        <div class="message-content">${formatMessage(content)}</div>
    `;
    
    chatMessages.appendChild(messageDiv);
    
    // Scroll to bottom
    chatMessages.scrollTop = chatMessages.scrollHeight;
}

// Add Azure MCP message to chat with special formatting
function addAzureMCPMessageToChat(role, content) {
    const chatMessages = document.getElementById('chat-messages');
    
    const messageDiv = document.createElement('div');
    messageDiv.className = `message ${role}-message azure-mcp-message`;
    
    const timestamp = new Date().toLocaleTimeString();
    
    messageDiv.innerHTML = `
        <div class="message-header">
            <span class="message-role">🔵 Azure MCP</span>
            <span class="message-time">${timestamp}</span>
        </div>
        <div class="message-content azure-mcp-content">${formatMessage(content)}</div>
    `;
    
    chatMessages.appendChild(messageDiv);
    
    // Scroll to bottom
    chatMessages.scrollTop = chatMessages.scrollHeight;
}

// Format message content (basic markdown-like formatting)
function formatMessage(content) {
    return content
        .replace(/\n/g, '<br>')
        .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
        .replace(/\*(.*?)\*/g, '<em>$1</em>')
        .replace(/`(.*?)`/g, '<code>$1</code>');
}

// Show chat error
function showChatError(message) {
    const chatStatus = document.getElementById('chat-status');
    chatStatus.textContent = message;
    chatStatus.className = 'chat-status error';
    
    setTimeout(() => {
        chatStatus.textContent = '';
        chatStatus.className = 'chat-status';
    }, 5000);
}

// Form validation for settings
document.getElementById('azure-url').addEventListener('input', function() {
    const saveBtn = document.getElementById('save-btn');
    saveBtn.disabled = true;
});

document.getElementById('model-name').addEventListener('input', function() {
    const saveBtn = document.getElementById('save-btn');
    saveBtn.disabled = true;
});

// Load available agent templates
// Agent template functions removed since dropdown was removed
/*
async function loadAgentTemplates() {
    try {
        const response = await fetch('/get_agent_templates');
        const templates = await response.json();
        
        const select = document.getElementById('agent-template');
        
        // Clear existing options except custom
        while (select.options.length > 1) {
            select.remove(1);
        }
        
        // Add template options
        for (const [key, template] of Object.entries(templates)) {
            const option = document.createElement('option');
            option.value = key;
            option.textContent = template.name;
            select.appendChild(option);
        }
    } catch (error) {
        console.error('Error loading agent templates:', error);
    }
}

// Handle agent template selection
async function loadAgentTemplate() {
    const templateSelect = document.getElementById('agent-template');
    const systemPromptField = document.getElementById('system-prompt');
    const selectedTemplate = templateSelect.value;
    
    if (selectedTemplate === 'custom') {
        // Clear system prompt for custom
        systemPromptField.value = '';
        systemPromptField.placeholder = 'Enter custom system prompt for the AI agent...';
        return;
    }
    
    try {
        const response = await fetch('/get_agent_templates');
        const templates = await response.json();
        
        if (templates[selectedTemplate]) {
            systemPromptField.value = templates[selectedTemplate].system_prompt;
            systemPromptField.placeholder = templates[selectedTemplate].description;
        }
    } catch (error) {
        console.error('Error loading agent template:', error);
    }
}
*/

// Add event listener for the dropdown
document.getElementById('saved-configs-dropdown').addEventListener('change', function() {
    updateConfigButtons();
});

// Reset conversation to start a new thread
async function resetConversation() {
    try {
        const response = await fetch('/reset_conversation', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            }
        });
        
        const result = await response.json();
        
        if (result.success) {
            // Reset frontend state
            currentThreadId = null;
            conversationHistory = [];
            
            // Clear chat messages
            const chatMessages = document.getElementById('chat-messages');
            chatMessages.innerHTML = '<div class="system-message">New conversation started! Ask me anything.</div>';
            
            // Focus chat input
            document.getElementById('chat-input').focus();
            
            console.log('Conversation reset successfully');
        } else {
            console.error('Failed to reset conversation:', result.message);
        }
    } catch (error) {
        console.error('Error resetting conversation:', error);
    }
}

// Audio button management for WebRTC integration
function updateAudioButtons() {
    // This function is called by the WebRTC audio script
    // to enable/disable audio controls based on configuration state
    const micButton = document.getElementById('mic-toggle');
    
    if (micButton) {
        // Enable the button if audio is configured
        if (typeof audioConfig !== 'undefined' && audioConfig.model) {
            micButton.disabled = false;
        } else {
            micButton.disabled = true;
        }
    }
}