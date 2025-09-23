/**
 * Azure MCP JavaScript Functions
 * Handles Azure resource management through the integrated MCP client
 */

// Global storage for Azure resources
let azureResources = {
    resourceGroups: [],
    storageAccounts: [],
    cognitiveServices: []
};

/**
 * Load Azure resource groups
 */
async function loadResourceGroups() {
    const button = document.getElementById('load-resource-groups');
    const loading = document.getElementById('resource-groups-loading');
    const container = document.getElementById('resource-groups-list');
    
    try {
        button.disabled = true;
        loading.style.display = 'flex';
        container.innerHTML = '';
        
        const response = await fetch('/azure/resource_groups');
        const result = await response.json();
        
        if (result.success) {
            azureResources.resourceGroups = result.data;
            displayResourceGroups(result.data);
        } else {
            showError(container, `Failed to load resource groups: ${result.message}`);
        }
    } catch (error) {
        showError(container, `Error loading resource groups: ${error.message}`);
    } finally {
        button.disabled = false;
        loading.style.display = 'none';
    }
}

/**
 * Load Azure storage accounts
 */
async function loadStorageAccounts() {
    const button = document.getElementById('load-storage-accounts');
    const loading = document.getElementById('storage-accounts-loading');
    const container = document.getElementById('storage-accounts-list');
    
    try {
        button.disabled = true;
        loading.style.display = 'flex';
        container.innerHTML = '';
        
        const response = await fetch('/azure/storage_accounts');
        const result = await response.json();
        
        if (result.success) {
            azureResources.storageAccounts = result.data;
            displayStorageAccounts(result.data);
            updateStorageAccountSelect(result.data);
        } else {
            showError(container, `Failed to load storage accounts: ${result.message}`);
        }
    } catch (error) {
        showError(container, `Error loading storage accounts: ${error.message}`);
    } finally {
        button.disabled = false;
        loading.style.display = 'none';
    }
}

/**
 * Load Azure cognitive services
 */
async function loadCognitiveServices() {
    const button = document.getElementById('load-cognitive-services');
    const loading = document.getElementById('cognitive-services-loading');
    const container = document.getElementById('cognitive-services-list');
    
    try {
        button.disabled = true;
        loading.style.display = 'flex';
        container.innerHTML = '';
        
        const response = await fetch('/azure/cognitive_services');
        const result = await response.json();
        
        if (result.success) {
            azureResources.cognitiveServices = result.data;
            displayCognitiveServices(result.data);
        } else {
            showError(container, `Failed to load cognitive services: ${result.message}`);
        }
    } catch (error) {
        showError(container, `Error loading cognitive services: ${error.message}`);
    } finally {
        button.disabled = false;
        loading.style.display = 'none';
    }
}

/**
 * Display resource groups in the UI
 */
function displayResourceGroups(resourceGroups) {
    const container = document.getElementById('resource-groups-list');
    
    if (!resourceGroups || resourceGroups.length === 0) {
        container.innerHTML = '<div class="azure-resource-item"><div class="resource-name">No resource groups found</div></div>';
        return;
    }
    
    container.innerHTML = resourceGroups.map(rg => `
        <div class="azure-resource-item">
            <div class="resource-name">${rg.name || 'Unknown'}</div>
            <div class="resource-details">
                <span>Location: ${rg.location || 'Unknown'}</span>
                ${rg.provisioningState ? `<span class="resource-tag">${rg.provisioningState}</span>` : ''}
            </div>
        </div>
    `).join('');
}

/**
 * Display storage accounts in the UI
 */
function displayStorageAccounts(storageAccounts) {
    const container = document.getElementById('storage-accounts-list');
    
    if (!storageAccounts || storageAccounts.length === 0) {
        container.innerHTML = '<div class="azure-resource-item"><div class="resource-name">No storage accounts found</div></div>';
        return;
    }
    
    container.innerHTML = storageAccounts.map(sa => `
        <div class="azure-resource-item">
            <div class="resource-name">${sa.name || 'Unknown'}</div>
            <div class="resource-details">
                <span>Location: ${sa.location || 'Unknown'}</span>
                ${sa.kind ? `<span>Kind: ${sa.kind}</span>` : ''}
                ${sa.sku ? `<span class="resource-tag">${sa.sku}</span>` : ''}
            </div>
        </div>
    `).join('');
}

/**
 * Display cognitive services in the UI
 */
function displayCognitiveServices(cognitiveServices) {
    const container = document.getElementById('cognitive-services-list');
    
    if (!cognitiveServices || cognitiveServices.length === 0) {
        container.innerHTML = '<div class="azure-resource-item"><div class="resource-name">No cognitive services found</div></div>';
        return;
    }
    
    container.innerHTML = cognitiveServices.map(cs => `
        <div class="azure-resource-item">
            <div class="resource-name">${cs.name || 'Unknown'}</div>
            <div class="resource-details">
                <span>Location: ${cs.location || 'Unknown'}</span>
                ${cs.kind ? `<span>Kind: ${cs.kind}</span>` : ''}
                ${cs.sku ? `<span class="resource-tag">${cs.sku}</span>` : ''}
            </div>
        </div>
    `).join('');
}

/**
 * Update storage account select dropdown
 */
function updateStorageAccountSelect(storageAccounts) {
    const select = document.getElementById('storage-account-select');
    
    // Clear existing options except the first one
    select.innerHTML = '<option value="">Select a storage account</option>';
    
    if (storageAccounts && storageAccounts.length > 0) {
        storageAccounts.forEach(sa => {
            const option = document.createElement('option');
            option.value = sa.name;
            option.textContent = `${sa.name} (${sa.location})`;
            select.appendChild(option);
        });
    }
}

/**
 * Upload a blob to Azure storage
 */
async function uploadBlob() {
    const storageAccount = document.getElementById('storage-account-select').value;
    const containerName = document.getElementById('container-name').value;
    const fileInput = document.getElementById('blob-file');
    const blobName = document.getElementById('blob-name').value;
    const statusDiv = document.getElementById('upload-status');
    const uploadButton = document.getElementById('upload-blob');
    
    // Clear previous status
    statusDiv.innerHTML = '';
    statusDiv.className = 'status-message';
    
    // Validate inputs
    if (!storageAccount) {
        showStatusMessage(statusDiv, 'Please select a storage account', 'error');
        return;
    }
    
    if (!containerName.trim()) {
        showStatusMessage(statusDiv, 'Please enter a container name', 'error');
        return;
    }
    
    if (!fileInput.files || fileInput.files.length === 0) {
        showStatusMessage(statusDiv, 'Please select a file to upload', 'error');
        return;
    }
    
    const file = fileInput.files[0];
    const finalBlobName = blobName.trim() || file.name;
    
    try {
        uploadButton.disabled = true;
        showStatusMessage(statusDiv, 'Uploading file...', 'info');
        
        // Convert file to base64
        const base64Data = await fileToBase64(file);
        
        const response = await fetch('/azure/upload_blob', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                storage_account: storageAccount,
                container_name: containerName,
                blob_name: finalBlobName,
                blob_data: base64Data
            })
        });
        
        const result = await response.json();
        
        if (result.success) {
            showStatusMessage(statusDiv, `File uploaded successfully to ${storageAccount}/${containerName}/${finalBlobName}`, 'success');
            // Clear form
            document.getElementById('container-name').value = '';
            document.getElementById('blob-file').value = '';
            document.getElementById('blob-name').value = '';
        } else {
            showStatusMessage(statusDiv, `Upload failed: ${result.message}`, 'error');
        }
    } catch (error) {
        showStatusMessage(statusDiv, `Upload error: ${error.message}`, 'error');
    } finally {
        uploadButton.disabled = false;
    }
}

/**
 * Convert file to base64
 */
function fileToBase64(file) {
    return new Promise((resolve, reject) => {
        const reader = new FileReader();
        reader.readAsDataURL(file);
        reader.onload = () => {
            // Remove the data:mime;base64, prefix
            const base64 = reader.result.split(',')[1];
            resolve(base64);
        };
        reader.onerror = error => reject(error);
    });
}

/**
 * Show error message in container
 */
function showError(container, message) {
    container.innerHTML = `
        <div class="azure-resource-item" style="border-color: #dc3545; background: rgba(220, 53, 69, 0.1);">
            <div class="resource-name" style="color: #dc3545;">Error</div>
            <div class="resource-details" style="color: #dc3545;">${message}</div>
        </div>
    `;
}

/**
 * Show status message
 */
function showStatusMessage(element, message, type) {
    element.textContent = message;
    element.className = `status-message ${type}`;
}

/**
 * Initialize Azure MCP tab
 */
function initializeAzureMCP() {
    console.log('Azure MCP tab initialized');
    
    // Add event listeners for auto-update of blob name
    const fileInput = document.getElementById('blob-file');
    const blobNameInput = document.getElementById('blob-name');
    
    if (fileInput && blobNameInput) {
        fileInput.addEventListener('change', function() {
            if (this.files && this.files.length > 0 && !blobNameInput.value.trim()) {
                blobNameInput.value = this.files[0].name;
            }
        });
    }
}

// Initialize when DOM is loaded
document.addEventListener('DOMContentLoaded', function() {
    // Initialize Azure MCP functionality if the tab exists
    if (document.getElementById('azure')) {
        initializeAzureMCP();
    }
});