/**
 * WebRTC Audio functionality for Azure AI real-time voice conversation
 * Based on Microsoft's official WebRTC implementation for GPT Realtime API
 */

// WebRTC state management
let peerConnection = null;
let dataChannel = null;
let localAudioStream = null;
let isMicrophoneActive = false;
let isSessionActive = false;
let ephemeralKey = null;
let sessionId = null;

// Performance optimization: Pre-cache session data
let preloadedSession = null;
let preloadingInProgress = false;

// Connection monitoring and health metrics
let connectionMetrics = {
    startTime: null,
    reconnectAttempts: 0,
    totalErrors: 0,
    lastQualityCheck: 0,
    avgLatency: 0,
    packetLoss: 0,
    bandwidth: 0,
    connectionState: 'disconnected'
};

let qualityMonitorInterval = null;
let reconnectTimeout = null;
let maxReconnectAttempts = 5;

// Audio configuration
let audioConfig = {
    endpoint: '',
    model: 'gpt-realtime',
    voice: 'alloy',
    language: 'auto'
};

// WebRTC configuration for Sweden Central
const WEBRTC_URL = "https://swedencentral.realtimeapi-preview.ai.azure.com/v1/realtimertc";

// Initialize audio functionality when page loads
document.addEventListener('DOMContentLoaded', function() {
    loadAudioConfiguration();
    checkWebRTCSupport();
    
    // Initialize model display
    updateAudioModelDisplay('Not configured');
    
    // Add event listener for clear transcription button
    const clearButton = document.getElementById('clear-transcription');
    if (clearButton) {
        clearButton.addEventListener('click', clearTranscription);
    }

    // Add event listener for download transcription button
    const downloadButton = document.getElementById('download-transcription');
    if (downloadButton) {
        downloadButton.addEventListener('click', downloadTranscription);
    }
    
    // Ensure button state is updated after DOM is fully loaded
    setTimeout(() => {
        updateAudioButtons();
        // Preload microphone permissions to reduce first-time delay
        preloadMicrophoneAccess();
        // Preload session to reduce first-click delay
        preloadSession();
    }, 50);
});

// Preload microphone access to reduce first-time delay
async function preloadMicrophoneAccess() {
    try {
        // Check if microphone permissions are already granted
        const permission = await navigator.permissions.query({ name: 'microphone' });
        if (permission.state === 'granted') {
            console.log('Microphone permissions already granted');
        } else if (permission.state === 'prompt') {
            console.log('Microphone permissions will be requested on first use');
        }
    } catch (error) {
        console.log('Could not check microphone permissions:', error);
    }
}

// Preload session to reduce first-click delay
async function preloadSession() {
    if (preloadingInProgress || preloadedSession) {
        return;
    }
    
    // Only preload if we have valid audio config
    if (!audioConfig || !audioConfig.model) {
        setTimeout(preloadSession, 1000); // Retry after config is loaded
        return;
    }
    
    preloadingInProgress = true;
    console.log('Preloading session for faster startup...');
    
    try {
        const sessionResponse = await fetch('/sessions', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                model: audioConfig.model,
                voice: audioConfig.voice
            })
        });
        
        if (sessionResponse.ok) {
            const sessionData = await sessionResponse.json();
            if (sessionData.success) {
                preloadedSession = {
                    sessionId: sessionData.session_id,
                    ephemeralKey: sessionData.ephemeral_key,
                    timestamp: Date.now()
                };
                console.log('Session preloaded successfully');
            }
        }
    } catch (error) {
        console.log('Session preload failed (will create on demand):', error);
    } finally {
        preloadingInProgress = false;
    }
}

// Connection Status Management - Updated to handle separate mic and network status
function updateConnectionStatus(state, quality = null) {
    // Update mic status
    updateMicStatus(state);
    
    // Update network quality bars
    updateNetworkQuality(quality);
    
    console.log(`Connection status updated: ${state}${quality ? ` (${quality})` : ''}`);
}

// Update microphone connection status
function updateMicStatus(state) {
    const statusIndicator = document.getElementById('status-indicator');
    const statusText = document.getElementById('status-text');
    
    if (!statusIndicator || !statusText) return;
    
    // Remove all existing state classes
    statusIndicator.className = 'status-indicator';
    
    // Add new state class
    statusIndicator.classList.add(state);
    connectionMetrics.connectionState = state;
    
    // Update status text
    const statusTexts = {
        'disconnected': 'Disconnected',
        'connecting': 'Connecting...',
        'connected': 'Connected',
        'poor': 'Poor Connection',
        'error': 'Connection Error'
    };
    
    statusText.textContent = statusTexts[state] || 'Unknown';
}

// Update network quality bars
function updateNetworkQuality(quality = null) {
    const qualityBars = document.getElementById('quality-bars');
    
    if (!qualityBars) return;
    
    // Remove all existing quality classes
    qualityBars.className = 'quality-bars';
    
    // Add new quality class if provided
    if (quality) {
        qualityBars.classList.add(quality);
    }
}

// Network Quality Assessment
function assessNetworkQuality(stats) {
    if (!stats) return 'none';
    
    const { latency, packetLoss, bandwidth } = stats;
    
    // Assess quality based on multiple metrics
    if (latency < 100 && packetLoss < 1 && bandwidth > 100) {
        return 'excellent';
    } else if (latency < 200 && packetLoss < 3 && bandwidth > 50) {
        return 'good';
    } else if (latency < 500 && packetLoss < 5 && bandwidth > 25) {
        return 'fair';
    } else {
        return 'poor';
    }
}

// WebRTC Statistics Collection
async function collectWebRTCStats() {
    if (!peerConnection) return null;
    
    try {
        const stats = await peerConnection.getStats();
        const result = {
            latency: 0,
            packetLoss: 0,
            bandwidth: 0,
            timestamp: Date.now()
        };
        
        stats.forEach(report => {
            if (report.type === 'candidate-pair' && report.state === 'succeeded') {
                result.latency = report.currentRoundTripTime * 1000 || 0;
            }
            
            if (report.type === 'inbound-rtp' && report.mediaType === 'audio') {
                const packetsLost = report.packetsLost || 0;
                const packetsReceived = report.packetsReceived || 0;
                result.packetLoss = packetsLost / (packetsLost + packetsReceived) * 100;
            }
            
            if (report.type === 'outbound-rtp' && report.mediaType === 'audio') {
                result.bandwidth = (report.bytesSent || 0) / 1024; // KB
            }
        });
        
        // Update metrics
        connectionMetrics.avgLatency = result.latency;
        connectionMetrics.packetLoss = result.packetLoss;
        connectionMetrics.bandwidth = result.bandwidth;
        
        return result;
        
    } catch (error) {
        handleError(error, 'collectWebRTCStats');
        return null;
    }
}

// Quality Monitoring Loop
function startQualityMonitoring() {
    if (qualityMonitorInterval) {
        clearInterval(qualityMonitorInterval);
    }
    
    qualityMonitorInterval = setInterval(async () => {
        if (!isSessionActive || !peerConnection) {
            return;
        }
        
        const stats = await collectWebRTCStats();
        if (stats) {
            const quality = assessNetworkQuality(stats);
            
            // Update network quality separately
            updateNetworkQuality(quality);
            
            // Update mic status based on quality
            if (quality === 'poor') {
                updateMicStatus('poor');
                showQualityAlert('Connection quality is poor. Check your network.');
            } else if (isSessionActive) {
                updateMicStatus('connected');
            }
            
            connectionMetrics.lastQualityCheck = Date.now();
            
            // Log stats for debugging
            console.log('Quality stats:', {
                latency: `${stats.latency.toFixed(0)}ms`,
                packetLoss: `${stats.packetLoss.toFixed(1)}%`,
                bandwidth: `${stats.bandwidth.toFixed(1)}KB`,
                quality: quality
            });
        }
    }, 5000); // Check every 5 seconds
}

function stopQualityMonitoring() {
    if (qualityMonitorInterval) {
        clearInterval(qualityMonitorInterval);
        qualityMonitorInterval = null;
    }
}

// Automatic Reconnection with Exponential Backoff
function attemptReconnection() {
    if (connectionMetrics.reconnectAttempts >= maxReconnectAttempts) {
        console.log('Max reconnection attempts reached');
        showAudioStatus(`Connection failed after ${maxReconnectAttempts} attempts. Please check your network and try again.`, 'error');
        updateConnectionStatus('error');
        return;
    }
    
    connectionMetrics.reconnectAttempts++;
    const delay = Math.min(1000 * Math.pow(2, connectionMetrics.reconnectAttempts - 1), 30000); // Max 30s
    
    console.log(`Attempting reconnection ${connectionMetrics.reconnectAttempts}/${maxReconnectAttempts} in ${delay}ms`);
    showAudioStatus(`Reconnecting in ${Math.ceil(delay/1000)}s... (${connectionMetrics.reconnectAttempts}/${maxReconnectAttempts})`, 'info');
    
    // Clear any existing timeout
    if (reconnectTimeout) {
        clearTimeout(reconnectTimeout);
    }
    
    reconnectTimeout = setTimeout(async () => {
        try {
            console.log(`Starting reconnection attempt ${connectionMetrics.reconnectAttempts}`);
            await startAudioSession();
        } catch (error) {
            handleError(error, 'reconnectionAttempt');
            attemptReconnection(); // Try again
        }
    }, delay);
}

// Reset Connection Metrics
function resetConnectionMetrics() {
    connectionMetrics = {
        startTime: null,
        reconnectAttempts: 0,
        totalErrors: 0,
        lastQualityCheck: 0,
        avgLatency: 0,
        packetLoss: 0,
        bandwidth: 0,
        connectionState: 'disconnected'
    };
}

// Session Health Report
function getSessionHealthReport() {
    const now = Date.now();
    const duration = connectionMetrics.startTime ? now - connectionMetrics.startTime : 0;
    
    return {
        sessionDuration: Math.floor(duration / 1000), // seconds
        reconnectAttempts: connectionMetrics.reconnectAttempts,
        totalErrors: connectionMetrics.totalErrors,
        averageLatency: connectionMetrics.avgLatency,
        packetLossRate: connectionMetrics.packetLoss,
        bandwidth: connectionMetrics.bandwidth,
        connectionState: connectionMetrics.connectionState,
        qualityChecks: connectionMetrics.lastQualityCheck ? Math.floor((now - connectionMetrics.startTime) / 5000) : 0
    };
}

// Enhanced Error Handling
const ErrorTypes = {
    NETWORK: 'network',
    MICROPHONE: 'microphone', 
    SESSION: 'session',
    WEBRTC: 'webrtc',
    PERMISSION: 'permission',
    CONFIGURATION: 'configuration'
};

function categorizeError(error) {
    const message = error.message.toLowerCase();
    
    if (message.includes('network') || message.includes('connection') || message.includes('timeout')) {
        return ErrorTypes.NETWORK;
    } else if (message.includes('microphone') || message.includes('audio') || message.includes('media')) {
        return ErrorTypes.MICROPHONE;
    } else if (message.includes('permission') || message.includes('denied')) {
        return ErrorTypes.PERMISSION;
    } else if (message.includes('session') || message.includes('api')) {
        return ErrorTypes.SESSION;
    } else if (message.includes('webrtc') || message.includes('peer') || message.includes('signaling')) {
        return ErrorTypes.WEBRTC;
    } else if (message.includes('config') || message.includes('endpoint')) {
        return ErrorTypes.CONFIGURATION;
    }
    
    return ErrorTypes.NETWORK; // Default fallback
}

function getErrorSolution(errorType, originalError) {
    const solutions = {
        [ErrorTypes.NETWORK]: {
            title: 'Network Connection Issue',
            message: 'Check your internet connection and try again.',
            actions: ['Check WiFi/Ethernet connection', 'Try refreshing the page', 'Contact IT support if problem persists']
        },
        [ErrorTypes.MICROPHONE]: {
            title: 'Microphone Access Problem',
            message: 'Unable to access your microphone.',
            actions: ['Check microphone permissions in browser', 'Ensure microphone is connected', 'Try refreshing the page']
        },
        [ErrorTypes.PERMISSION]: {
            title: 'Permission Denied',
            message: 'Microphone permission is required for voice chat.',
            actions: ['Click the microphone icon in address bar', 'Allow microphone access', 'Refresh the page and try again']
        },
        [ErrorTypes.SESSION]: {
            title: 'Session Creation Failed',
            message: 'Unable to create audio session with Azure.',
            actions: ['Check Azure configuration', 'Verify API keys', 'Try again in a few moments']
        },
        [ErrorTypes.WEBRTC]: {
            title: 'WebRTC Connection Failed',
            message: 'Real-time communication setup failed.',
            actions: ['Check firewall settings', 'Try a different browser', 'Contact system administrator']
        },
        [ErrorTypes.CONFIGURATION]: {
            title: 'Configuration Error',
            message: 'Audio settings are not properly configured.',
            actions: ['Check audio configuration settings', 'Verify Azure endpoints', 'Contact administrator']
        }
    };
    
    return solutions[errorType] || solutions[ErrorTypes.NETWORK];
}

function handleError(error, context = '') {
    console.error(`Error in ${context}:`, error);
    
    const errorType = categorizeError(error);
    const solution = getErrorSolution(errorType, error);
    
    // Log detailed error for debugging
    logDetailedError(error, errorType, context);
    
    // Show user-friendly error message
    showEnhancedErrorMessage(solution);
    
    // Update metrics
    connectionMetrics.totalErrors++;
    
    // Update status
    updateConnectionStatus('error');
}

function logDetailedError(error, errorType, context) {
    const errorLog = {
        timestamp: new Date().toISOString(),
        context: context,
        type: errorType,
        message: error.message,
        stack: error.stack,
        connectionState: connectionMetrics.connectionState,
        sessionMetrics: getSessionHealthReport(),
        userAgent: navigator.userAgent,
        url: window.location.href
    };
    
    console.group('🔴 Detailed Error Report');
    console.error('Error Type:', errorType);
    console.error('Context:', context);
    console.error('Message:', error.message);
    console.error('Connection State:', connectionMetrics.connectionState);
    console.error('Session Health:', getSessionHealthReport());
    console.groupEnd();
    
    // Could send to monitoring service in production
    // sendErrorToMonitoring(errorLog);
}

function showEnhancedErrorMessage(solution) {
    // Remove existing error dialog
    const existing = document.querySelector('.error-dialog');
    if (existing) existing.remove();
    
    const dialog = document.createElement('div');
    dialog.className = 'error-dialog';
    dialog.innerHTML = `
        <div class="error-content">
            <div class="error-header">
                <svg class="error-icon" viewBox="0 0 24 24">
                    <path d="M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2zm-2 15l-5-5 1.41-1.41L10 14.17l7.59-7.59L19 8l-9 9z"/>
                </svg>
                <h3>${solution.title}</h3>
                <button class="close-error" onclick="this.closest('.error-dialog').remove()">×</button>
            </div>
            <p class="error-message">${solution.message}</p>
            <div class="error-actions">
                <h4>Try these solutions:</h4>
                <ul>
                    ${solution.actions.map(action => `<li>${action}</li>`).join('')}
                </ul>
            </div>
            <div class="error-buttons">
                <button onclick="this.closest('.error-dialog').remove()" class="btn-secondary">Close</button>
                <button onclick="this.closest('.error-dialog').remove(); startAudioSession();" class="btn-primary">Try Again</button>
            </div>
        </div>
    `;
    
    document.body.appendChild(dialog);
}

// Quality Alert System
function showQualityAlert(message) {
    const existing = document.querySelector('.quality-alert');
    if (existing) existing.remove();
    
    const alert = document.createElement('div');
    alert.className = 'quality-alert';
    alert.innerHTML = `
        <svg width="16" height="16" viewBox="0 0 24 24" fill="currentColor">
            <path d="M1 21h22L12 2 1 21zm12-3h-2v-2h2v2zm0-4h-2v-4h2v4z"/>
        </svg>
        <span>${message}</span>
        <button onclick="this.parentElement.remove()">×</button>
    `;
    
    document.body.appendChild(alert);
    
    // Auto-remove after 5 seconds
    setTimeout(() => {
        if (alert.parentElement) {
            alert.remove();
        }
    }, 5000);
}

// Check if browser supports WebRTC
function checkWebRTCSupport() {
    if (!window.RTCPeerConnection) {
        showAudioStatus('Your browser does not support WebRTC. Please use a modern browser.', 'error');
        return false;
    }
    
    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
        showAudioStatus('Your browser does not support audio recording. Please use a modern browser.', 'error');
        return false;
    }
    
    return true;
}

// Load audio configuration
async function loadAudioConfiguration() {
    try {
        const response = await fetch('/get_audio_config');
        const result = await response.json();
        
        if (result) {
            audioConfig.endpoint = result.endpoint || '';
            audioConfig.model = result.audio_model || 'gpt-realtime';  // Note: API returns 'audio_model'
            audioConfig.voice = result.voice || 'alloy';
            audioConfig.language = result.language || 'auto';
            
            // Populate form fields if config exists
            if (result.endpoint || result.audio_model) {
                const endpointField = document.getElementById('audio-endpoint');
                const modelField = document.getElementById('audio-model');
                const voiceField = document.getElementById('audio-voice');
                const languageField = document.getElementById('audio-language');
                
                if (endpointField) endpointField.value = result.endpoint || '';
                if (modelField) modelField.value = result.audio_model || 'gpt-realtime';
                if (voiceField) voiceField.value = result.voice || 'alloy';
                if (languageField) languageField.value = result.language || 'auto';
                
                updateAudioButtons();
                updateAudioModelDisplay(result.audio_model || 'gpt-realtime');
                showAudioStatus(`Audio configuration loaded - Language: ${result.language || 'auto'} (Multilingual)`, 'success');
                
                // Trigger session preloading after config is loaded
                setTimeout(preloadSession, 500);
            } else {
                updateAudioModelDisplay('Not configured');
                updateAudioButtons(); // Still call this to set proper button state
            }
            
            // Always call updateAudioButtons after loading config
            updateAudioButtons();
        }
    } catch (error) {
        handleError(error, 'loadAudioConfig');
        updateAudioModelDisplay('Not configured');
        updateAudioButtons();
    }
}

// Update audio model display
function updateAudioModelDisplay(modelName) {
    const modelElement = document.getElementById('current-audio-model');
    if (modelElement) {
        modelElement.textContent = modelName || 'Not configured';
    }
}

// Show/hide audio configuration panel
function showAudioConfig() {
    const panel = document.getElementById('audio-config-panel');
    const isVisible = panel.style.display !== 'none';
    panel.style.display = isVisible ? 'none' : 'block';
    
    // Clear any previous status messages when opening
    if (!isVisible) {
        const statusDiv = document.getElementById('config-status');
        if (statusDiv) {
            statusDiv.textContent = '';
            statusDiv.className = 'config-status';
        }
    }
}

// Test audio connection
async function testAudioConnection() {
    console.log('testAudioConnection called');
    const endpoint = document.getElementById('audio-endpoint').value.trim();
    const model = document.getElementById('audio-model').value;
    
    console.log('Test connection with:', { endpoint, model });
    
    const testBtn = document.getElementById('test-audio-btn');
    testBtn.disabled = true;
    testBtn.textContent = 'Testing...';
    
    try {
        const response = await fetch('/test_audio_connection', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                endpoint: endpoint,
                model: model
            })
        });
        
        const result = await response.json();
        
        if (result.success) {
            showConfigStatus('Audio connection successful!', 'success');
            updateAudioModelDisplay(model);
        } else {
            showConfigStatus(result.message, 'error');
        }
    } catch (error) {
        showConfigStatus('Error testing connection: ' + error.message, 'error');
    } finally {
        testBtn.disabled = false;
        testBtn.textContent = 'Test Connection';
    }
}

// Save audio configuration
async function saveAudioConfiguration() {
    console.log('saveAudioConfiguration called');
    
    const endpoint = document.getElementById('audio-endpoint').value.trim();
    const model = document.getElementById('audio-model').value;
    const voice = document.getElementById('audio-voice').value;
    const language = document.getElementById('audio-language').value;
    
    console.log('Save config with:', { endpoint, model, voice, language });
    
    const saveBtn = document.getElementById('save-audio-btn');
    saveBtn.disabled = true;
    saveBtn.textContent = 'Saving...';
    
    try {
        console.log('Sending save request...');
        const response = await fetch('/save_audio_config', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                config_name: 'default_audio_config',
                endpoint: endpoint,
                model: model,
                voice: voice,
                language: language
            })
        });
        
        console.log('Response status:', response.status);
        const result = await response.json();
        console.log('Response result:', result);
        
        if (result.success) {
            audioConfig = { endpoint, model, voice, language };
            updateAudioButtons();
            updateAudioModelDisplay(model);
            showConfigStatus(`✅ Configuration saved successfully! Model: ${model}, Voice: ${voice}, Language: ${language}`, 'success');
            
            // Force reload of audio configuration to ensure it's applied
            setTimeout(() => {
                loadAudioConfiguration();
            }, 100);
            
            // Hide config panel after successful save
            setTimeout(() => {
                document.getElementById('audio-config-panel').style.display = 'none';
            }, 3000);
        } else {
            showConfigStatus(result.message, 'error');
        }
    } catch (error) {
        showConfigStatus('Error saving configuration: ' + error.message, 'error');
    } finally {
        saveBtn.disabled = false;
        saveBtn.textContent = 'Save Config';
    }
}

// Update audio control buttons based on state

// Cache for button state to avoid redundant updates
let lastButtonState = null;

function updateAudioButtons() {
    const micButton = document.getElementById('mic-toggle');
    
    if (!micButton) return;
    
    // Enable button if we have a valid audio configuration
    const hasValidConfig = audioConfig && audioConfig.model && audioConfig.model !== '';
    
    // Create state signature to avoid redundant updates
    const currentState = {
        hasValidConfig,
        isSessionActive,
        isMicrophoneActive
    };
    
    // Quick state comparison to avoid expensive DOM operations
    if (lastButtonState && 
        lastButtonState.hasValidConfig === currentState.hasValidConfig &&
        lastButtonState.isSessionActive === currentState.isSessionActive &&
        lastButtonState.isMicrophoneActive === currentState.isMicrophoneActive) {
        return; // No change needed
    }
    
    lastButtonState = currentState;
    
    // Check if there's conversation content to keep transcription visible
    const transcriptionContainer = document.getElementById('transcription-container');
    let hasConversationContent = false;
    if (transcriptionContainer) {
        const items = transcriptionContainer.querySelectorAll('.transcription-item, .session-separator');
        items.forEach(item => {
            if (item.classList.contains('session-separator')) {
                hasConversationContent = true;
            } else {
                const text = item.querySelector('.speech-text')?.textContent || '';
                if (text !== 'Listening...' && text !== 'Ready to respond...' && text.trim() !== '') {
                    hasConversationContent = true;
                }
            }
        });
    }
    
    // Show transcription if there's content or if session is active
    if (hasConversationContent || isSessionActive) {
        showTranscriptionSection();
    }
    
    if (hasValidConfig) {
        micButton.disabled = false;
        
        if (isSessionActive && isMicrophoneActive) {
            // Change to stop icon (square)
            micButton.innerHTML = `<svg class="mic-icon" viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg">
                <rect x="6" y="6" width="12" height="12" rx="2"/>
            </svg>`;
            micButton.classList.add('active');
            micButton.onclick = stopAudioSession;
        } else {
            // Change to microphone icon
            micButton.innerHTML = `<svg class="mic-icon" viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg">
                <path d="M12 14c1.66 0 3-1.34 3-3V5c0-1.66-1.34-3-3-3S9 3.34 9 5v6c0 1.66 1.34 3 3 3z"/>
                <path d="M17 11c0 2.76-2.24 5-5 5s-5-2.24-5-5H5c0 3.53 2.61 6.43 6 6.92V21h2v-3.08c3.39-.49 6-3.39 6-6.92h-2z"/>
            </svg>`;
            micButton.classList.remove('active');
            micButton.onclick = startAudioSession;
        }
    } else {
        micButton.disabled = true;
        micButton.innerHTML = `<svg class="mic-icon" viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg">
            <path d="M12 14c1.66 0 3-1.34 3-3V5c0-1.66-1.34-3-3-3S9 3.34 9 5v6c0 1.66 1.34 3 3 3z"/>
            <path d="M17 11c0 2.76-2.24 5-5 5s-5-2.24-5-5H5c0 3.53 2.61 6.43 6 6.92V21h2v-3.08c3.39-.49 6-3.39 6-6.92h-2z"/>
        </svg>`;
        micButton.classList.remove('active');
    }
}

// Start WebRTC audio session
async function startAudioSession() {
    const startTime = performance.now();
    console.log('Starting audio session...');
    
    // Clear any old system messages
    clearSystemMessages();
    
    try {
        // Update connection status
        updateConnectionStatus('connecting');
        connectionMetrics.startTime = Date.now();
        
        // Prevent multiple concurrent sessions
        if (isSessionActive || peerConnection) {
            console.log('Session already active, stopping existing session first');
            await stopAudioSession();
            // Wait a shorter time for cleanup to complete
            await new Promise(resolve => setTimeout(resolve, 100));
        }
        
        showAudioStatus('Starting realtime audio session...', 'info');
        
        // Step 1: Use preloaded session or create new one
        let sessionData;
        
        // Check if we have a valid preloaded session (not older than 5 minutes)
        if (preloadedSession && (Date.now() - preloadedSession.timestamp) < 300000) {
            console.log('Using preloaded session');
            sessionData = {
                success: true,
                session_id: preloadedSession.sessionId,
                ephemeral_key: preloadedSession.ephemeralKey
            };
            // Clear the preloaded session so it's only used once
            preloadedSession = null;
            // Start preloading the next session
            setTimeout(preloadSession, 1000);
        } else {
            console.log('Creating new session (no valid preload available)');
            const sessionStartTime = performance.now();
            
            const sessionResponse = await fetch('/sessions', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    model: audioConfig.model,
                    voice: audioConfig.voice
                })
            });
            
            console.log(`Session request completed in ${performance.now() - sessionStartTime}ms`);
            
            if (!sessionResponse.ok) {
                throw new Error(`Session creation failed: ${sessionResponse.status}`);
            }
            
            sessionData = await sessionResponse.json();
        }
        if (!sessionData.success) {
            throw new Error(sessionData.error || 'Failed to create session');
        }
        
        ephemeralKey = sessionData.ephemeral_key;
        sessionId = sessionData.session_id;
        
        logMessage(`Session created: ${sessionId}`, false);
        logMessage('Ephemeral key received: ***', false);
        
        // Step 2: Set up WebRTC peer connection
        const webrtcStartTime = performance.now();
        console.log('Initializing WebRTC connection...');
        
        await initializeWebRTC();
        
        console.log(`WebRTC setup completed in ${performance.now() - webrtcStartTime}ms`);
        console.log(`Total session start time: ${performance.now() - startTime}ms`);
        
        // Start quality monitoring
        startQualityMonitoring();
        
    } catch (error) {
        handleError(error, 'startAudioSession');
        showAudioStatus(error.message, 'error');
        
        // Attempt automatic reconnection
        attemptReconnection();
    }
}

// Initialize WebRTC connection
async function initializeWebRTC() {
    const initStartTime = performance.now();
    
    try {
        // Clean up existing connection if it exists
        if (peerConnection) {
            console.log('Cleaning up existing peer connection');
            peerConnection.close();
            peerConnection = null;
        }
        
        // Create RTCPeerConnection
        peerConnection = new RTCPeerConnection();
        console.log(`PeerConnection created in ${performance.now() - initStartTime}ms`);
        
        // Set up connection state monitoring
        peerConnection.onconnectionstatechange = () => {
            console.log('Connection state changed to:', peerConnection.connectionState);
            
            switch (peerConnection.connectionState) {
                case 'connecting':
                    updateConnectionStatus('connecting');
                    break;
                case 'connected':
                    updateConnectionStatus('connected', 'excellent');
                    connectionMetrics.reconnectAttempts = 0; // Reset on successful connection
                    break;
                case 'disconnected':
                    updateConnectionStatus('disconnected');
                    stopQualityMonitoring();
                    break;
                case 'failed':
                    console.log('Connection failed, attempting reconnection');
                    updateConnectionStatus('error');
                    connectionMetrics.totalErrors++;
                    stopAudioSession();
                    attemptReconnection();
                    break;
            }
        };
        
        // Set up to play remote audio from the model
        const audioElement = document.getElementById('audio-player');
        audioElement.autoplay = true;
        
        peerConnection.ontrack = (event) => {
            console.log('Received remote audio track');
            audioElement.srcObject = event.streams[0];
            logMessage('Audio stream connected', false);
        };
        
        // Set up local audio stream (microphone)
        const micStartTime = performance.now();
        console.log('Requesting microphone access...');
        
        // Try to reuse existing stream if still active and valid
        if (localAudioStream && localAudioStream.active) {
            console.log('Reusing existing microphone stream');
        } else {
            localAudioStream = await navigator.mediaDevices.getUserMedia({ 
                audio: {
                    echoCancellation: true,
                    noiseSuppression: true,
                    autoGainControl: true
                } 
            });
        }
        
        console.log(`Microphone access granted in ${performance.now() - micStartTime}ms`);
        
        const audioTrack = localAudioStream.getAudioTracks()[0];
        peerConnection.addTrack(audioTrack, localAudioStream);
        
        // Create data channel for session control
        dataChannel = peerConnection.createDataChannel('realtime-channel');
        
        dataChannel.addEventListener('open', () => {
            logMessage('Data channel is open', false);
            logMessage(`Current audio config: ${JSON.stringify(audioConfig)}`, false);
            updateSession();
            
            isSessionActive = true;
            isMicrophoneActive = true;
            updateAudioButtons();
            showAudioStatus(`Realtime audio session active - Multilingual support enabled`, 'success');
        });
        
        dataChannel.addEventListener('message', (event) => {
            const realtimeEvent = JSON.parse(event.data);
            console.log('Received server event:', realtimeEvent);
            logMessage("Received: " + realtimeEvent.type, false);
            
            // Handle transcription events
            handleTranscriptionEvent(realtimeEvent);
            
            if (realtimeEvent.type === "session.created") {
                logMessage("Audio session ready");
                showTranscriptionSection();
            } else if (realtimeEvent.type === "session.updated") {
                logMessage("Session updated", false);
            } else if (realtimeEvent.type === "conversation.item.created") {
                // Don't log system messages to avoid clutter
                if (realtimeEvent.item && realtimeEvent.item.role !== "system") {
                    logMessage("AI responded");
                } else {
                    // Log system messages only to console, not UI
                    console.log('[WebRTC] System message created (hidden from UI)');
                }
            } else if (realtimeEvent.type === "response.audio.done") {
                logMessage("AI response audio completed", false);
            } else if (realtimeEvent.type === "error") {
                logMessage("Error: " + realtimeEvent.error.message);
                showAudioStatus('Session error: ' + realtimeEvent.error.message, 'error');
            }
        });
        
        dataChannel.addEventListener('close', () => {
            logMessage('Data channel closed', false);
            isSessionActive = false;
            isMicrophoneActive = false;
            updateAudioButtons();
        });
        
        // Create offer and start connection
        const offerStartTime = performance.now();
        console.log('Creating WebRTC offer...');
        
        const offer = await peerConnection.createOffer();
        await peerConnection.setLocalDescription(offer);
        
        console.log(`Offer created in ${performance.now() - offerStartTime}ms`);
        
        // Send offer to Azure realtime API with timeout
        const azureRequestTime = performance.now();
        console.log('Sending offer to Azure...');
        const controller = new AbortController();
        const timeoutId = setTimeout(() => controller.abort(), 8000); // 8 second timeout
        
        const sdpResponse = await fetch(`${WEBRTC_URL}?model=${audioConfig.model}`, {
            method: "POST",
            body: offer.sdp,
            headers: {
                Authorization: `Bearer ${ephemeralKey}`,
                "Content-Type": "application/sdp",
            },
            signal: controller.signal
        });
        
        clearTimeout(timeoutId);
        
        console.log(`Azure response received in ${performance.now() - azureRequestTime}ms`);
        
        if (!sdpResponse.ok) {
            throw new Error(`WebRTC connection failed: ${sdpResponse.status}`);
        }
        
        const answerStartTime = performance.now();
        const answer = { type: "answer", sdp: await sdpResponse.text() };
        
        // Check connection state before setting remote description
        if (peerConnection.signalingState !== 'have-local-offer') {
            throw new Error(`Invalid signaling state for setRemoteDescription: ${peerConnection.signalingState}`);
        }
        
        await peerConnection.setRemoteDescription(answer);
        
        console.log(`Remote description set in ${performance.now() - answerStartTime}ms`);
        console.log(`Total WebRTC initialization: ${performance.now() - initStartTime}ms`);
        
        logMessage('WebRTC connection established', false);
        
    } catch (error) {
        handleError(error, 'initializeWebRTC');
        showAudioStatus('WebRTC setup failed: ' + error.message, 'error');
        
        // Cleanup on error
        if (localAudioStream) {
            localAudioStream.getTracks().forEach(track => track.stop());
        }
        if (peerConnection) {
            peerConnection.close();
        }
    }
}

// Force language update for active session
function forceLanguageUpdate() {
    if (dataChannel && dataChannel.readyState === 'open') {
        const languageField = document.getElementById('audio-language');
        if (languageField) {
            audioConfig.language = languageField.value;
            updateSession();
            showAudioStatus(`Language updated to: ${languageField.value}`, 'info');
        }
    }
}

// Update session with instructions
function updateSession() {
    if (!dataChannel || dataChannel.readyState !== 'open') {
        return;
    }
    
    const event = {
        type: "session.update",
        session: {
            modalities: ["text", "audio"],
            instructions: "You are a helpful AI assistant. Respond in the same language that the user speaks to you. If the user speaks in English, respond in English. If they speak in Spanish, respond in Spanish. Match the user's language naturally and provide clear, helpful responses.",
            voice: audioConfig.voice || 'alloy',
            input_audio_format: "pcm16",
            output_audio_format: "pcm16",
            input_audio_transcription: {
                model: "whisper-1"
            },
            turn_detection: {
                type: "server_vad",
                threshold: 0.5,
                prefix_padding_ms: 300,
                silence_duration_ms: 500
            },
            tool_choice: "none",
            temperature: 0.8,
            max_response_output_tokens: 4096
        }
    };
    
    dataChannel.send(JSON.stringify(event));
    logMessage("Sent session update - Voice: " + (audioConfig.voice || 'alloy') + " - Multilingual support enabled", false);
    
    // Send a system message to establish natural language matching behavior
    setTimeout(() => {
        if (dataChannel && dataChannel.readyState === 'open') {
            const messageEvent = {
                type: "conversation.item.create",
                item: {
                    type: "message",
                    role: "system",
                    content: [{
                        type: "input_text",
                        text: "Please respond naturally in whatever language the user speaks to you. Detect their language and match it in your responses. Be helpful and conversational."
                    }]
                }
            };
            dataChannel.send(JSON.stringify(messageEvent));
            // System message sent (hidden from user)
        } else {
            console.log("Data channel not ready for system message");
        }
    }, 1000);
}

// Stop audio session
async function stopAudioSession() {
    try {
        // Prevent concurrent stop operations
        if (!isSessionActive && !peerConnection) {
            console.log('No active session to stop');
            return;
        }
        
        showAudioStatus('Stopping audio session...', 'info');
        
        // Stop quality monitoring
        stopQualityMonitoring();
        
        // Update connection status
        updateConnectionStatus('disconnected');
        
        // Set flags first to prevent new operations
        isSessionActive = false;
        isMicrophoneActive = false;
        
        // Close data channel
        if (dataChannel) {
            try {
                dataChannel.close();
            } catch (e) {
                console.log('Error closing data channel:', e);
            }
            dataChannel = null;
        }
        
        // Close peer connection
        if (peerConnection) {
            try {
                peerConnection.close();
            } catch (e) {
                console.log('Error closing peer connection:', e);
            }
            peerConnection = null;
        }
        
        // Stop local audio stream only if explicitly requested
        // Keep it alive for faster restarts unless session is being fully terminated
        if (localAudioStream && arguments[0] === 'full') {
            try {
                localAudioStream.getTracks().forEach(track => track.stop());
                localAudioStream = null;
                console.log('Microphone stream stopped');
            } catch (e) {
                console.log('Error stopping audio tracks:', e);
            }
        } else {
            console.log('Keeping microphone stream alive for faster restart');
        }
        
        // Reset audio player
        const audioElement = document.getElementById('audio-player');
        if (audioElement) {
            audioElement.srcObject = null;
        }
        
        // Keep transcription section visible - don't hide it when stopping
        // hideTranscriptionSection(); // Removed - let users keep their transcripts
        
        updateAudioButtons();
        
        logMessage('Session closed', false);
        showAudioStatus('Audio session stopped', 'info');
        
    } catch (error) {
        handleError(error, 'stopAudioSession');
        showAudioStatus('Error stopping session: ' + error.message, 'error');
    }
}

// Toggle microphone (main function called by button)
function toggleMicrophone() {
    if (isSessionActive && isMicrophoneActive) {
        stopAudioSession();
    } else {
        startAudioSession();
    }
}

// Add message to audio conversation log
function addAudioMessage(sender, content) {
    const messagesContainer = document.getElementById('audio-messages');
    const messageDiv = document.createElement('div');
    messageDiv.className = `audio-message ${sender}`;
    
    const timestamp = new Date().toLocaleTimeString();
    
    messageDiv.innerHTML = `
        <div class="message-content">${content}</div>
        <div class="timestamp">${timestamp}</div>
    `;
    
    messagesContainer.appendChild(messageDiv);
    messagesContainer.scrollTop = messagesContainer.scrollHeight;
}

// Log WebRTC events
function logMessage(message, showInUI = true) {
    console.log('[WebRTC]', message);
    if (showInUI) {
        addAudioMessage('system', message);
    }
}

// Clear system messages from the UI
function clearSystemMessages() {
    const messagesContainer = document.getElementById('audio-messages');
    if (messagesContainer) {
        const systemMessages = messagesContainer.querySelectorAll('.audio-message.system');
        systemMessages.forEach(msg => msg.remove());
    }
}

// Show audio status message
function showAudioStatus(message, type) {
    const statusDiv = document.getElementById('audio-status');
    if (statusDiv) {
        statusDiv.textContent = message;
        statusDiv.className = `audio-status ${type}`;
        
        // Auto-hide success messages after 3 seconds
        if (type === 'success') {
            setTimeout(() => {
                statusDiv.textContent = '';
                statusDiv.className = 'audio-status';
            }, 3000);
        }
    }
}

// Show config status message in the configuration panel
function showConfigStatus(message, type) {
    const statusDiv = document.getElementById('config-status');
    if (statusDiv) {
        statusDiv.textContent = message;
        statusDiv.className = `config-status ${type}`;
        
        // Auto-hide success messages after 4 seconds, errors after 6 seconds
        const hideDelay = type === 'success' ? 4000 : (type === 'error' ? 6000 : 5000);
        setTimeout(() => {
            statusDiv.textContent = '';
            statusDiv.className = 'config-status';
        }, hideDelay);
    }
}

// Legacy function compatibility - maps to the new microphone toggle
function enableMicrophone() {
    if (!isSessionActive) {
        startAudioSession();
    }
}

function disableMicrophone() {
    if (isSessionActive) {
        stopAudioSession();
    }
}

// Manual function to force enable button (for debugging)
function forceEnableButton() {
    const micButton = document.getElementById('mic-toggle');
    if (micButton) {
        micButton.disabled = false;
        console.log('Button manually enabled');
    }
}

// Debug function to check configuration
function debugAudioConfig() {
    console.log('Current audioConfig:', audioConfig);
    console.log('Button element:', document.getElementById('mic-toggle'));
    console.log('Button disabled:', document.getElementById('mic-toggle')?.disabled);
    updateAudioButtons();
}

// Transcription functionality
function addSessionSeparator() {
    const transcriptionContainer = document.getElementById('transcription-container');
    if (!transcriptionContainer) return;
    
    // Only add separator if there's existing content (not just placeholder text)
    const existingItems = transcriptionContainer.querySelectorAll('.transcription-item');
    let hasRealContent = false;
    
    existingItems.forEach(item => {
        const text = item.querySelector('.speech-text')?.textContent || '';
        if (text !== 'Listening...' && text !== 'Ready to respond...' && text.trim() !== '') {
            hasRealContent = true;
        }
    });
    
    if (hasRealContent) {
        const separator = document.createElement('div');
        separator.className = 'session-separator';
        separator.innerHTML = `
            <div class="separator-line"></div>
            <div class="separator-text">New Session Started</div>
            <div class="separator-line"></div>
        `;
        transcriptionContainer.appendChild(separator);
        transcriptionContainer.scrollTop = transcriptionContainer.scrollHeight;
    }
}

function clearTranscription() {
    const transcriptionContainer = document.getElementById('transcription-container');
    if (transcriptionContainer) {
        // Reset to initial state with placeholder elements
        transcriptionContainer.innerHTML = `
            <div id="user-transcription" class="transcription-item user-speech">
                <div class="speaker-label">You:</div>
                <div id="user-speech-text" class="speech-text">Listening...</div>
            </div>
            <div id="ai-transcription" class="transcription-item ai-speech">
                <div class="speaker-label">AI Assistant:</div>
                <div id="ai-speech-text" class="speech-text">Ready to respond...</div>
            </div>
        `;
    }
}

function downloadTranscription() {
    const transcriptionContainer = document.getElementById('transcription-container');
    if (!transcriptionContainer) {
        console.log('No transcription container found');
        return;
    }

    // Get all transcription items and separators
    const allItems = transcriptionContainer.querySelectorAll('.transcription-item, .session-separator');
    if (allItems.length === 0) {
        console.log('No transcription to download');
        return;
    }

    let transcriptText = '';
    let hasActualContent = false;
    
    // Create header
    const now = new Date();
    const dateStr = now.toLocaleString();
    transcriptText += `Voice Conversation Transcript\n`;
    transcriptText += `Generated: ${dateStr}\n`;
    transcriptText += `${'-'.repeat(50)}\n\n`;

    allItems.forEach(item => {
        // Handle session separators
        if (item.classList.contains('session-separator')) {
            transcriptText += `\n${'='.repeat(30)}\n`;
            transcriptText += `--- NEW SESSION ---\n`;
            transcriptText += `${'='.repeat(30)}\n\n`;
            return;
        }
        
        // Handle transcription items
        const speaker = item.querySelector('.speaker-label')?.textContent || '';
        const text = item.querySelector('.speech-text')?.textContent || '';
        
        // Skip placeholder text
        if (text === 'Listening...' || text === 'Ready to respond...' || text.trim() === '') {
            return;
        }
        
        hasActualContent = true;
        transcriptText += `${speaker} ${text}\n\n`;
    });

    if (!hasActualContent) {
        showAudioStatus('No conversation content to download', 'info');
        return;
    }

    // Create and download file
    const blob = new Blob([transcriptText], { type: 'text/plain' });
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.style.display = 'none';
    a.href = url;
    
    // Generate filename with timestamp
    const timestamp = now.toISOString().slice(0, 19).replace(/[:]/g, '-');
    a.download = `voice-transcript-${timestamp}.txt`;
    
    document.body.appendChild(a);
    a.click();
    window.URL.revokeObjectURL(url);
    document.body.removeChild(a);
    
    showAudioStatus('Transcript downloaded successfully', 'success');
}

function showTranscriptionSection() {
    const transcriptionSection = document.getElementById('transcription-section');
    if (transcriptionSection) {
        transcriptionSection.style.display = 'block';
    }
}

function hideTranscriptionSection() {
    const transcriptionSection = document.getElementById('transcription-section');
    if (transcriptionSection) {
        transcriptionSection.style.display = 'none';
    }
}

function updateUserTranscription(text) {
    const transcriptionContainer = document.getElementById('transcription-container');
    if (!transcriptionContainer) return;
    
    // Create or update user transcription item
    let userItem = transcriptionContainer.querySelector('.transcription-item.user:last-child');
    if (!userItem || userItem.querySelector('.speech-text').textContent.trim() === '') {
        userItem = document.createElement('div');
        userItem.className = 'transcription-item user';
        userItem.innerHTML = `
            <div class="speaker-label">You:</div>
            <div class="speech-text"></div>
        `;
        transcriptionContainer.appendChild(userItem);
    }
    
    userItem.querySelector('.speech-text').textContent = text;
    transcriptionContainer.scrollTop = transcriptionContainer.scrollHeight;
}

function updateAITranscription(text) {
    const transcriptionContainer = document.getElementById('transcription-container');
    if (!transcriptionContainer) return;
    
    // Create or update AI transcription item
    let aiItem = transcriptionContainer.querySelector('.transcription-item.ai:last-child');
    if (!aiItem || aiItem.querySelector('.speech-text').textContent.trim() === '') {
        aiItem = document.createElement('div');
        aiItem.className = 'transcription-item ai';
        aiItem.innerHTML = `
            <div class="speaker-label">AI:</div>
            <div class="speech-text"></div>
        `;
        transcriptionContainer.appendChild(aiItem);
    }
    
    aiItem.querySelector('.speech-text').textContent = text;
    transcriptionContainer.scrollTop = transcriptionContainer.scrollHeight;
}

function handleTranscriptionEvent(realtimeEvent) {
    switch (realtimeEvent.type) {
        case 'conversation.item.input_audio_transcription.completed':
            if (realtimeEvent.transcript) {
                updateUserTranscription(realtimeEvent.transcript);
            }
            break;
        case 'response.audio_transcript.delta':
            if (realtimeEvent.delta) {
                // Get current AI transcription and append delta
                const transcriptionContainer = document.getElementById('transcription-container');
                if (transcriptionContainer) {
                    let aiItem = transcriptionContainer.querySelector('.transcription-item.ai:last-child');
                    if (!aiItem) {
                        updateAITranscription(realtimeEvent.delta);
                    } else {
                        const currentText = aiItem.querySelector('.speech-text').textContent;
                        updateAITranscription(currentText + realtimeEvent.delta);
                    }
                }
            }
            break;
        case 'response.audio_transcript.done':
            if (realtimeEvent.transcript) {
                updateAITranscription(realtimeEvent.transcript);
            }
            break;
        case 'session.created':
            // Add a visual separator for new sessions instead of clearing
            addSessionSeparator();
            logMessage("Session established successfully - transcription preserved", false);
            break;
    }
}

// Toggle audio messages visibility
function toggleAudioMessages() {
    const audioMessages = document.getElementById('audio-messages');
    const toggleIcon = document.getElementById('toggle-icon');
    
    if (audioMessages.classList.contains('hidden')) {
        audioMessages.classList.remove('hidden');
        toggleIcon.textContent = '−';
    } else {
        audioMessages.classList.add('hidden');
        toggleIcon.textContent = '+';
    }
}