/**
 * Audio functionality for Azure AI real-time voice conversation
 */

// Audio state management
let mediaRecorder = null;
let audioChunks = [];
let isMicrophoneActive = false;
let audioContext = null;
let audioStream = null;
let isAudioConfigured = false;

// SocketIO connection for real-time audio streaming
let socket = null;

// Audio configuration
let audioConfig = {
    endpoint: '',
    model: 'gpt-realtime',
    voice: 'alloy'
};

// Initialize audio functionality when page loads
document.addEventListener('DOMContentLoaded', function() {
    loadAudioConfiguration();
    checkAudioSupport();
    initializeSocket();
    
    // Initialize model display
    updateAudioModelDisplay('Not configured');
});

// Initialize SocketIO connection
function initializeSocket() {
    try {
        socket = io();
        
        socket.on('connect', function() {
            console.log('Connected to real-time audio service');
        });
        
        socket.on('disconnect', function() {
            console.log('Disconnected from real-time audio service');
        });
        
        socket.on('audio_response', function(data) {
            console.log('Received audio response:', data);
            if (data.audio_url) {
                playAudioResponse(data.audio_url);
            }
        });
        
        socket.on('error', function(error) {
            console.error('SocketIO error:', error);
            showAudioStatus('WebSocket error: ' + error.message, 'error');
        });
        
    } catch (error) {
        console.error('Error initializing SocketIO:', error);
    }
}

// Check if browser supports audio recording
function checkAudioSupport() {
    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
        showAudioStatus('Your browser does not support audio recording. Please use a modern browser.', 'error');
        return false;
    }
    
    if (!window.MediaRecorder) {
        showAudioStatus('Your browser does not support MediaRecorder API. Please use a modern browser.', 'error');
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
            audioConfig.model = result.audio_model || 'gpt-4o-realtime-preview';
            audioConfig.voice = result.voice || 'alloy';
            
            // Populate form fields if config exists
            if (result.endpoint || result.audio_model) {
                document.getElementById('audio-endpoint').value = result.endpoint || '';
                document.getElementById('audio-model').value = result.audio_model;
                document.getElementById('audio-voice').value = result.voice || 'alloy';
                
                isAudioConfigured = true;
                updateAudioButtons();
                updateAudioModelDisplay(result.audio_model);
                showAudioStatus('Audio configuration loaded successfully', 'success');
            } else {
                updateAudioModelDisplay('Not configured');
            }
        }
    } catch (error) {
        console.error('Error loading audio configuration:', error);
        updateAudioModelDisplay('Not configured');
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
}

// Test audio connection
async function testAudioConnection() {
    const endpoint = document.getElementById('audio-endpoint').value.trim();
    const model = document.getElementById('audio-model').value;
    
    // Endpoint is optional - if empty, will use current AI Foundry endpoint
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
            showAudioStatus('Audio connection successful!', 'success');
            updateAudioModelDisplay(model);
        } else {
            showAudioStatus(result.message, 'error');
        }
    } catch (error) {
        showAudioStatus('Error testing connection: ' + error.message, 'error');
    } finally {
        testBtn.disabled = false;
        testBtn.textContent = 'Test Audio Connection';
    }
}

// Save audio configuration
async function saveAudioConfiguration() {
    const endpoint = document.getElementById('audio-endpoint').value.trim();
    const model = document.getElementById('audio-model').value;
    const voice = document.getElementById('audio-voice').value;
    
    // Endpoint is optional - if empty, will use current AI Foundry endpoint
    const saveBtn = document.getElementById('save-audio-btn');
    saveBtn.disabled = true;
    saveBtn.textContent = 'Saving...';
    
    try {
        const response = await fetch('/save_audio_config', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                config_name: 'default_audio_config',
                endpoint: endpoint,
                model: model,
                voice: voice
            })
        });
        
        const result = await response.json();
        
        if (result.success) {
            audioConfig = { endpoint, model, voice };
            isAudioConfigured = true;
            updateAudioButtons();
            updateAudioModelDisplay(model);
            showAudioStatus('Audio configuration saved successfully!', 'success');
            
            // Hide config panel
            document.getElementById('audio-config-panel').style.display = 'none';
        } else {
            showAudioStatus(result.message, 'error');
        }
    } catch (error) {
        showAudioStatus('Error saving configuration: ' + error.message, 'error');
    } finally {
        saveBtn.disabled = false;
        saveBtn.textContent = 'Save Audio Config';
    }
}

// Update audio control buttons based on configuration
function updateAudioButtons() {
    const micToggleBtn = document.getElementById('mic-toggle-btn');
    const micStatus = document.getElementById('mic-status');
    
    if (isAudioConfigured && checkAudioSupport()) {
        micToggleBtn.disabled = false;
        if (isMicrophoneActive) {
            micToggleBtn.classList.add('active');
            micStatus.textContent = 'Microphone Active - Ready for Audio';
            micStatus.classList.add('active');
        } else {
            micToggleBtn.classList.remove('active');
            micStatus.textContent = 'Microphone Disabled';
            micStatus.classList.remove('active');
        }
    } else {
        micToggleBtn.disabled = true;
        micStatus.textContent = 'Audio Not Configured';
        micStatus.classList.remove('active');
    }
}

// Toggle microphone on/off
async function toggleMicrophone() {
    if (!isAudioConfigured) {
        showAudioStatus('Please configure audio settings first', 'error');
        return;
    }

    if (isMicrophoneActive) {
        // Disable microphone
        await disableMicrophone();
    } else {
        // Enable microphone
        await enableMicrophone();
    }
}

// Enable microphone for audio reasoning
async function enableMicrophone() {
    try {
        // Request microphone access
        audioStream = await navigator.mediaDevices.getUserMedia({ 
            audio: {
                echoCancellation: true,
                noiseSuppression: true,
                autoGainControl: true
            } 
        });

        // Set up audio context for real-time processing
        audioContext = new (window.AudioContext || window.webkitAudioContext)();
        const source = audioContext.createMediaStreamSource(audioStream);
        
        // Set up MediaRecorder for continuous listening
        mediaRecorder = new MediaRecorder(audioStream, {
            mimeType: 'audio/webm;codecs=opus'
        });

        mediaRecorder.ondataavailable = async (event) => {
            if (event.data.size > 0) {
                // Process audio chunk for real-time reasoning
                await processAudioChunk(event.data);
            }
        };

        mediaRecorder.onerror = (event) => {
            console.error('MediaRecorder error:', event.error);
            showAudioStatus('Recording error: ' + event.error, 'error');
        };

        // Start continuous recording in small chunks
        mediaRecorder.start(1000); // Record in 1-second chunks for real-time processing
        
        isMicrophoneActive = true;
        updateAudioButtons();
        showAudioStatus('Microphone active - Listening for audio input...', 'success');
        
        // Update status to show listening
        const micStatus = document.getElementById('mic-status');
        micStatus.classList.add('listening');
        micStatus.textContent = 'Listening...';

    } catch (error) {
        console.error('Error enabling microphone:', error);
        
        if (error.name === 'NotAllowedError') {
            showAudioStatus('Microphone access denied. Please allow microphone access and try again.', 'error');
        } else if (error.name === 'NotFoundError') {
            showAudioStatus('No microphone found. Please connect a microphone and try again.', 'error');
        } else {
            showAudioStatus('Error accessing microphone: ' + error.message, 'error');
        }
    }
}

// Disable microphone
async function disableMicrophone() {
    try {
        if (mediaRecorder && mediaRecorder.state !== 'inactive') {
            mediaRecorder.stop();
        }
        
        if (audioStream) {
            audioStream.getTracks().forEach(track => track.stop());
            audioStream = null;
        }
        
        if (audioContext) {
            await audioContext.close();
            audioContext = null;
        }
        
        isMicrophoneActive = false;
        updateAudioButtons();
        showAudioStatus('Microphone disabled', 'info');
        
        // Update status
        const micStatus = document.getElementById('mic-status');
        micStatus.classList.remove('listening');

    } catch (error) {
        console.error('Error disabling microphone:', error);
        showAudioStatus('Error disabling microphone: ' + error.message, 'error');
    }
}

// Process audio chunk for real-time reasoning
async function processAudioChunk(audioBlob) {
    try {
        console.log('Processing audio chunk:', audioBlob.size, 'bytes');
        
        // Only process if audio blob has sufficient size (basic voice activity detection)
        if (audioBlob.size < 1000) {
            return; // Skip very small chunks (likely silence)
        }
        
        // Create FormData for audio upload
        const formData = new FormData();
        formData.append('audio', audioBlob, 'chunk.webm');
        formData.append('config', JSON.stringify(audioConfig));
        formData.append('is_chunk', 'true'); // Flag to indicate this is a real-time chunk
        
        // Send audio chunk to backend for processing
        const response = await fetch('/process_audio', {
            method: 'POST',
            body: formData
        });
        
        const result = await response.json();
        
        if (result.success) {
            // If we got a transcript, show it (minimal UI updates)
            if (result.transcript && result.transcript !== "Audio input received") {
                addAudioMessage('user', `"${result.transcript}"`);
            }
            
            // Play AI audio response automatically and asynchronously
            if (result.audio_url && result.has_audio_response) {
                // Play audio response without stopping microphone input
                playAudioResponse(result.audio_url);
            }
            
            // Show minimal text response (optional)
            if (result.response_text && !result.audio_url) {
                addAudioMessage('assistant', result.response_text);
            }
        } else if (result.message && !result.message.includes('No speech detected')) {
            // Only show error if it's not a "no speech" message
            console.warn('Audio processing warning:', result.message);
        }
        
    } catch (error) {
        console.error('Error processing audio chunk:', error);
        // Don't show every chunk error to user to avoid spam
    }
}

// Process recorded audio message
async function processAudioMessage(audioBlob) {
    try {
        // Add user message
        addAudioMessage('user', 'Audio message sent');
        
        // Create FormData for audio upload
        const formData = new FormData();
        formData.append('audio', audioBlob, 'recording.webm');
        formData.append('config', JSON.stringify(audioConfig));
        
        showRecordingStatus('AI is processing your message...');
        
        // Send audio to backend
        const response = await fetch('/process_audio', {
            method: 'POST',
            body: formData
        });
        
        const result = await response.json();
        
        if (result.success) {
            // Add AI response text
            if (result.transcript) {
                addAudioMessage('user', `You said: "${result.transcript}"`);
            }
            
            if (result.response_text) {
                addAudioMessage('assistant', result.response_text);
            }
            
            showRecordingStatus('');
        } else {
            addAudioMessage('system', 'Error: ' + result.message);
            showRecordingStatus('');
        }
        
    } catch (error) {
        console.error('Error processing audio:', error);
        addAudioMessage('system', 'Error processing audio: ' + error.message);
        showRecordingStatus('');
    }
}

// Play audio response from AI automatically (no controls needed)
function playAudioResponse(audioUrl) {
    try {
        const audioPlayer = document.getElementById('audio-player');
        
        // Set new source and play automatically
        audioPlayer.src = audioUrl;
        
        // Play the audio response immediately
        const playPromise = audioPlayer.play();
        
        if (playPromise !== undefined) {
            playPromise.then(() => {
                addAudioMessage('assistant', 'AI is responding...');
                console.log('Audio response playing automatically');
            }).catch(error => {
                console.error('Error playing audio response:', error);
                showAudioStatus('Error playing audio response: ' + error.message, 'error');
            });
        }
        
        // Listen for audio completion
        audioPlayer.onended = () => {
            console.log('Audio response completed');
            // Don't show status message to keep conversation flowing
        };
        
        audioPlayer.onerror = (error) => {
            console.error('Audio player error:', error);
            showAudioStatus('Audio playback error', 'error');
        };
        
    } catch (error) {
        console.error('Error setting up audio playback:', error);
        showAudioStatus('Error setting up audio playback: ' + error.message, 'error');
    }
}

// Add message to audio conversation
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

// Show microphone status
function showRecordingStatus(message) {
    const micStatus = document.getElementById('mic-status');
    if (micStatus && message) {
        micStatus.textContent = message;
    }
}

// Show audio status message
function showAudioStatus(message, type) {
    const statusDiv = document.getElementById('audio-status');
    statusDiv.textContent = message;
    statusDiv.className = `audio-status ${type}`;
    
    // Clear status after 5 seconds for success messages
    if (type === 'success') {
        setTimeout(() => {
            statusDiv.textContent = '';
            statusDiv.className = 'audio-status';
        }, 5000);
    }
}

// Reset audio conversation
function resetAudioConversation() {
    const messagesContainer = document.getElementById('audio-messages');
    messagesContainer.innerHTML = `
        <div class="system-message">
            Audio conversation reset. Start recording to begin a new conversation.
        </div>
    `;
    
    // Stop any ongoing recording
    if (isMicrophoneActive) {
        disableMicrophone();
    }
    
    // Stop any playing audio
    const audioPlayer = document.getElementById('audio-player');
    if (audioPlayer) {
        audioPlayer.pause();
        audioPlayer.currentTime = 0;
    }
    
    showRecordingStatus('');
    showAudioStatus('Conversation reset', 'success');
}