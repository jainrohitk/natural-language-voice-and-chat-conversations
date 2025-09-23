// Theme Customization Functions

// Theme presets configuration
const themePresets = {
    ocean: {
        primary: '#667eea',
        secondary: '#764ba2',
        accent: '#4facfe'
    },
    sunset: {
        primary: '#ff6b6b',
        secondary: '#ffa726',
        accent: '#ff8a65'
    },
    forest: {
        primary: '#26a69a',
        secondary: '#66bb6a',
        accent: '#81c784'
    },
    purple: {
        primary: '#ab47bc',
        secondary: '#8e24aa',
        accent: '#ba68c8'
    },
    fire: {
        primary: '#f44336',
        secondary: '#ff5722',
        accent: '#ff7043'
    },
    mint: {
        primary: '#4db6ac',
        secondary: '#26a69a',
        accent: '#80cbc4'
    },
    // New sophisticated themes
    cyberpunk: {
        primary: '#ff0080',
        secondary: '#00ffff',
        accent: '#ff4081'
    },
    neon: {
        primary: '#7c4dff',
        secondary: '#e91e63',
        accent: '#00e676'
    },
    aurora: {
        primary: '#1e3c72',
        secondary: '#2a5298',
        accent: '#00d4aa'
    },
    galaxy: {
        primary: '#5b247a',
        secondary: '#1bcedf',
        accent: '#8360c3'
    },
    royal: {
        primary: '#667292',
        secondary: '#764ba2',
        accent: '#f093fb'
    },
    emerald: {
        primary: '#11998e',
        secondary: '#38ef7d',
        accent: '#00b09b'
    },
    volcano: {
        primary: '#f2994a',
        secondary: '#f2c94c',
        accent: '#eb5757'
    },
    midnight: {
        primary: '#2c3e50',
        secondary: '#4a6741',
        accent: '#18dcff'
    },
    rose: {
        primary: '#f093fb',
        secondary: '#f5576c',
        accent: '#4facfe'
    },
    tropical: {
        primary: '#ff9068',
        secondary: '#fd746c',
        accent: '#ff6b9d'
    },
    arctic: {
        primary: '#74b9ff',
        secondary: '#0984e3',
        accent: '#6c5ce7'
    },
    golden: {
        primary: '#f39c12',
        secondary: '#f1c40f',
        accent: '#e67e22'
    }
};

// Generate random theme colors
function generateRandomTheme() {
    const hueRange = () => Math.floor(Math.random() * 360);
    const satRange = () => Math.floor(Math.random() * 40) + 60; // 60-100%
    const lightRange = () => Math.floor(Math.random() * 30) + 45; // 45-75%
    
    const baseHue = hueRange();
    const complementaryHue = (baseHue + 120) % 360;
    const accentHue = (baseHue + 60) % 360;
    
    return {
        primary: `hsl(${baseHue}, ${satRange()}%, ${lightRange()}%)`,
        secondary: `hsl(${complementaryHue}, ${satRange()}%, ${lightRange()}%)`,
        accent: `hsl(${accentHue}, ${satRange()}%, ${lightRange()}%)`
    };
}

// Convert HSL to Hex
function hslToHex(h, s, l) {
    l /= 100;
    const a = s * Math.min(l, 1 - l) / 100;
    const f = n => {
        const k = (n + h / 30) % 12;
        const color = l - a * Math.max(Math.min(k - 3, 9 - k, 1), -1);
        return Math.round(255 * color).toString(16).padStart(2, '0');
    };
    return `#${f(0)}${f(8)}${f(4)}`;
}

// Apply random theme
function applyRandomTheme() {
    const randomTheme = generateRandomTheme();
    
    // Convert HSL to hex for inputs
    const hslToHexTheme = {
        primary: randomTheme.primary.replace('hsl(', '').replace(')', ''),
        secondary: randomTheme.secondary.replace('hsl(', '').replace(')', ''),
        accent: randomTheme.accent.replace('hsl(', '').replace(')', '')
    };
    
    // Simple HSL to hex conversion for display
    const primaryParts = hslToHexTheme.primary.split(',');
    const secondaryParts = hslToHexTheme.secondary.split(',');
    const accentParts = hslToHexTheme.accent.split(',');
    
    const primaryHex = hslToHex(parseInt(primaryParts[0]), parseInt(primaryParts[1]), parseInt(primaryParts[2]));
    const secondaryHex = hslToHex(parseInt(secondaryParts[0]), parseInt(secondaryParts[1]), parseInt(secondaryParts[2]));
    const accentHex = hslToHex(parseInt(accentParts[0]), parseInt(accentParts[1]), parseInt(accentParts[2]));
    
    applyThemeColors(primaryHex, secondaryHex, accentHex);
    updateFloatingInputs(primaryHex, secondaryHex, accentHex);
    updateSettingsInputs(primaryHex, secondaryHex, accentHex);
}

// Floating Widget Functions
function toggleThemeWidget() {
    const widget = document.getElementById('theme-widget');
    widget.classList.toggle('active');
}

function updateFloatingTheme() {
    const primaryColor = document.getElementById('floating-primary-color').value;
    const secondaryColor = document.getElementById('floating-secondary-color').value;
    const accentColor = document.getElementById('floating-accent-color').value;
    
    // Update text inputs
    document.getElementById('floating-primary-text').value = primaryColor;
    document.getElementById('floating-secondary-text').value = secondaryColor;
    document.getElementById('floating-accent-text').value = accentColor;
    
    // Apply theme
    applyThemeColors(primaryColor, secondaryColor, accentColor);
    
    // Update settings tab inputs if they exist
    updateSettingsInputs(primaryColor, secondaryColor, accentColor);
}

function updateFloatingThemeFromText(colorType) {
    const textInput = document.getElementById(`floating-${colorType}-text`);
    const colorInput = document.getElementById(`floating-${colorType}-color`);
    
    // Validate hex color format
    const hexRegex = /^#([A-Fa-f0-9]{6}|[A-Fa-f0-9]{3})$/;
    if (hexRegex.test(textInput.value)) {
        colorInput.value = textInput.value;
        updateFloatingTheme();
    } else {
        // Reset to current color input value if invalid
        textInput.value = colorInput.value;
    }
}

function applyFloatingPreset(presetName) {
    const preset = themePresets[presetName];
    if (preset) {
        applyThemeColors(preset.primary, preset.secondary, preset.accent);
        updateFloatingInputs(preset.primary, preset.secondary, preset.accent);
        updateSettingsInputs(preset.primary, preset.secondary, preset.accent);
    }
}

function resetFloatingTheme() {
    const defaultTheme = themePresets.ocean;
    applyThemeColors(defaultTheme.primary, defaultTheme.secondary, defaultTheme.accent);
    updateFloatingInputs(defaultTheme.primary, defaultTheme.secondary, defaultTheme.accent);
    updateSettingsInputs(defaultTheme.primary, defaultTheme.secondary, defaultTheme.accent);
    
    // Remove saved theme
    localStorage.removeItem('userTheme');
}

function saveFloatingTheme() {
    const currentTheme = {
        primary: document.getElementById('floating-primary-color').value,
        secondary: document.getElementById('floating-secondary-color').value,
        accent: document.getElementById('floating-accent-color').value
    };
    
    localStorage.setItem('userTheme', JSON.stringify(currentTheme));
    
    // Show confirmation
    showThemeMessage('Theme saved successfully!', 'success');
}

function updateFloatingInputs(primary, secondary, accent) {
    const elements = [
        'floating-primary-color', 'floating-primary-text',
        'floating-secondary-color', 'floating-secondary-text',
        'floating-accent-color', 'floating-accent-text'
    ];
    
    const values = [primary, primary, secondary, secondary, accent, accent];
    
    elements.forEach((id, index) => {
        const element = document.getElementById(id);
        if (element) {
            element.value = values[index];
        }
    });
}

function updateSettingsInputs(primary, secondary, accent) {
    const elements = [
        'primary-color', 'primary-color-text',
        'secondary-color', 'secondary-color-text',
        'accent-color', 'accent-color-text'
    ];
    
    const values = [primary, primary, secondary, secondary, accent, accent];
    
    elements.forEach((id, index) => {
        const element = document.getElementById(id);
        if (element) {
            element.value = values[index];
        }
    });
}

// Load saved theme on page load
function loadSavedTheme() {
    const savedTheme = localStorage.getItem('userTheme');
    if (savedTheme) {
        try {
            const theme = JSON.parse(savedTheme);
            applyThemeColors(theme.primary, theme.secondary, theme.accent);
            updateColorInputs(theme.primary, theme.secondary, theme.accent);
            updateFloatingInputs(theme.primary, theme.secondary, theme.accent);
        } catch (e) {
            console.log('Error loading saved theme:', e);
        }
    } else {
        // Load default theme
        const defaultTheme = themePresets.ocean;
        updateFloatingInputs(defaultTheme.primary, defaultTheme.secondary, defaultTheme.accent);
    }
}

// Update theme colors from color inputs
function updateTheme() {
    const primaryColor = document.getElementById('primary-color').value;
    const secondaryColor = document.getElementById('secondary-color').value;
    const accentColor = document.getElementById('accent-color').value;
    
    // Update text inputs
    document.getElementById('primary-color-text').value = primaryColor;
    document.getElementById('secondary-color-text').value = secondaryColor;
    document.getElementById('accent-color-text').value = accentColor;
    
    // Apply theme
    applyThemeColors(primaryColor, secondaryColor, accentColor);
}

// Update theme from text inputs
function updateThemeFromText(colorType) {
    const textInput = document.getElementById(`${colorType}-color-text`);
    const colorInput = document.getElementById(`${colorType}-color`);
    
    // Validate hex color format
    const hexRegex = /^#([A-Fa-f0-9]{6}|[A-Fa-f0-9]{3})$/;
    if (hexRegex.test(textInput.value)) {
        colorInput.value = textInput.value;
        updateTheme();
    } else {
        // Reset to current color input value if invalid
        textInput.value = colorInput.value;
    }
}

// Apply theme colors to the page
function applyThemeColors(primary, secondary, accent) {
    const root = document.documentElement;
    
    // Update CSS custom properties
    root.style.setProperty('--primary-color', primary);
    root.style.setProperty('--secondary-color', secondary);
    root.style.setProperty('--accent-color', accent);
    
    // Update the main background gradient
    const body = document.body;
    body.style.background = `linear-gradient(135deg, ${primary} 0%, ${secondary} 25%, ${primary} 50%, ${secondary} 75%, ${primary} 100%)`;
    body.style.backgroundSize = '400% 400%';
    
    // Update button colors
    updateButtonColors(primary, secondary, accent);
    
    // Update tab indicator
    updateTabColors(primary, accent);
    
    // Update other UI elements
    updateUIColors(primary, secondary, accent);
}

// Update button colors
function updateButtonColors(primary, secondary, accent) {
    const style = document.getElementById('dynamic-theme-style') || document.createElement('style');
    style.id = 'dynamic-theme-style';
    
    style.textContent = `
        #save-btn {
            background: ${primary} !important;
        }
        #save-btn:hover:not(:disabled) {
            background: ${adjustBrightness(primary, -20)} !important;
        }
        .tab-btn.active {
            color: ${primary} !important;
        }
        .tab-nav::after {
            background: ${primary} !important;
            box-shadow: 0 0 20px ${primary}40 !important;
        }
        .primary-btn {
            background: rgba(255, 255, 255, 0.2) !important;
            border-color: ${primary}60 !important;
        }
        .primary-btn:hover {
            background: ${primary}40 !important;
            border-color: ${primary} !important;
        }
        .chat-input-container button {
            background: ${primary} !important;
        }
        .chat-input-container button:hover:not(:disabled) {
            background: ${adjustBrightness(primary, -20)} !important;
        }
        .audio-controls button.recording {
            background: ${accent} !important;
        }
        .audio-controls button:not(:disabled):hover {
            background: ${adjustBrightness(primary, -10)} !important;
        }
    `;
    
    if (!document.head.contains(style)) {
        document.head.appendChild(style);
    }
}

// Update tab indicator colors
function updateTabColors(primary, accent) {
    const tabNav = document.querySelector('.tab-nav');
    if (tabNav) {
        tabNav.style.setProperty('--tab-primary', primary);
        tabNav.style.setProperty('--tab-accent', accent);
    }
}

// Update other UI element colors
function updateUIColors(primary, secondary, accent) {
    // Update any other UI elements that need color updates
    const audioButtons = document.querySelectorAll('.audio-controls button');
    audioButtons.forEach(button => {
        if (!button.disabled) {
            button.style.borderColor = `${primary}60`;
        }
    });
}

// Apply preset theme
function applyPreset(presetName) {
    const preset = themePresets[presetName];
    if (preset) {
        applyThemeColors(preset.primary, preset.secondary, preset.accent);
        updateColorInputs(preset.primary, preset.secondary, preset.accent);
    }
}

// Update color input values
function updateColorInputs(primary, secondary, accent) {
    document.getElementById('primary-color').value = primary;
    document.getElementById('secondary-color').value = secondary;
    document.getElementById('accent-color').value = accent;
    document.getElementById('primary-color-text').value = primary;
    document.getElementById('secondary-color-text').value = secondary;
    document.getElementById('accent-color-text').value = accent;
}

// Reset to default theme
function resetTheme() {
    const defaultTheme = themePresets.ocean;
    applyThemeColors(defaultTheme.primary, defaultTheme.secondary, defaultTheme.accent);
    updateColorInputs(defaultTheme.primary, defaultTheme.secondary, defaultTheme.accent);
    
    // Remove saved theme
    localStorage.removeItem('userTheme');
}

// Save current theme
function saveTheme() {
    const currentTheme = {
        primary: document.getElementById('primary-color').value,
        secondary: document.getElementById('secondary-color').value,
        accent: document.getElementById('accent-color').value
    };
    
    localStorage.setItem('userTheme', JSON.stringify(currentTheme));
    
    // Show confirmation
    showThemeMessage('Theme saved successfully!', 'success');
}

// Show theme-related messages
function showThemeMessage(message, type = 'info') {
    // Create or update theme message element
    let messageEl = document.getElementById('theme-message');
    if (!messageEl) {
        messageEl = document.createElement('div');
        messageEl.id = 'theme-message';
        messageEl.style.cssText = `
            position: fixed;
            top: 20px;
            right: 20px;
            padding: 12px 20px;
            border-radius: 8px;
            color: white;
            font-weight: 500;
            z-index: 1000;
            transform: translateX(400px);
            transition: transform 0.3s ease;
            backdrop-filter: blur(10px);
            box-shadow: 0 4px 12px rgba(0, 0, 0, 0.2);
        `;
        document.body.appendChild(messageEl);
    }
    
    // Set message style based on type
    const bgColors = {
        success: 'rgba(40, 167, 69, 0.9)',
        error: 'rgba(220, 53, 69, 0.9)',
        info: 'rgba(23, 162, 184, 0.9)'
    };
    
    messageEl.style.background = bgColors[type] || bgColors.info;
    messageEl.textContent = message;
    
    // Show message
    messageEl.style.transform = 'translateX(0)';
    
    // Hide after 3 seconds
    setTimeout(() => {
        messageEl.style.transform = 'translateX(400px)';
    }, 3000);
}

// Utility function to adjust color brightness
function adjustBrightness(hex, percent) {
    // Remove # if present
    hex = hex.replace('#', '');
    
    // Parse RGB values
    const r = parseInt(hex.substr(0, 2), 16);
    const g = parseInt(hex.substr(2, 2), 16);
    const b = parseInt(hex.substr(4, 2), 16);
    
    // Adjust brightness
    const factor = (100 + percent) / 100;
    const newR = Math.min(255, Math.max(0, Math.round(r * factor)));
    const newG = Math.min(255, Math.max(0, Math.round(g * factor)));
    const newB = Math.min(255, Math.max(0, Math.round(b * factor)));
    
    // Convert back to hex
    return `#${newR.toString(16).padStart(2, '0')}${newG.toString(16).padStart(2, '0')}${newB.toString(16).padStart(2, '0')}`;
}

// Close theme widget when clicking outside
document.addEventListener('click', function(event) {
    const widget = document.getElementById('theme-widget');
    const toggleButton = document.getElementById('theme-toggle');
    
    if (widget && widget.classList.contains('active')) {
        // Check if click is outside the widget
        if (!widget.contains(event.target)) {
            widget.classList.remove('active');
        }
    }
});

// Initialize theme system when page loads
document.addEventListener('DOMContentLoaded', function() {
    loadSavedTheme();
});