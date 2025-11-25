// API Base URL
const API_BASE = 'http://localhost:5000/api';

// Global state
let currentStoreId = null;
let currentStoreName = null;

// DOM Elements
const createStoreBtn = document.getElementById('createStoreBtn');
const storeNameInput = document.getElementById('storeName');
const mainInterface = document.getElementById('mainInterface');
const storeSection = document.getElementById('storeSection');
const uploadArea = document.getElementById('uploadArea');
const fileInput = document.getElementById('fileInput');
const searchBtn = document.getElementById('searchBtn');
const searchQuery = document.getElementById('searchQuery');
const fileList = document.getElementById('fileList');
const searchResults = document.getElementById('searchResults');
const uploadProgress = document.getElementById('uploadProgress');
const progressFill = document.getElementById('progressFill');
const uploadStatus = document.getElementById('uploadStatus');

// Initialize
document.addEventListener('DOMContentLoaded', () => {
    setupEventListeners();
});

// Event Listeners
function setupEventListeners() {
    // Create Store
    createStoreBtn.addEventListener('click', createStore);
    storeNameInput.addEventListener('keypress', (e) => {
        if (e.key === 'Enter') createStore();
    });

    // File Upload
    uploadArea.addEventListener('click', () => fileInput.click());
    fileInput.addEventListener('change', handleFileSelect);
    
    // Drag and Drop
    uploadArea.addEventListener('dragover', (e) => {
        e.preventDefault();
        uploadArea.classList.add('drag-over');
    });
    
    uploadArea.addEventListener('dragleave', () => {
        uploadArea.classList.remove('drag-over');
    });
    
    uploadArea.addEventListener('drop', (e) => {
        e.preventDefault();
        uploadArea.classList.remove('drag-over');
        const files = e.dataTransfer.files;
        handleFiles(files);
    });

    // Search
    searchBtn.addEventListener('click', performSearch);
    searchQuery.addEventListener('keypress', (e) => {
        if (e.key === 'Enter' && e.ctrlKey) performSearch();
    });
}

// Create File Search Store
async function createStore() {
    const name = storeNameInput.value.trim();
    
    if (!name) {
        showToast('Please enter a store name', 'warning');
        return;
    }

    createStoreBtn.disabled = true;
    createStoreBtn.innerHTML = '<div class="loading"></div> Creating...';

    try {
        const response = await fetch(`${API_BASE}/create-store`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ name })
        });

        const data = await response.json();

        if (data.success) {
            currentStoreId = data.store_id;
            currentStoreName = data.store_name;
            
            // Update UI
            document.getElementById('currentStoreName').textContent = currentStoreName;
            document.getElementById('storeId').textContent = currentStoreId;
            
            // Show main interface
            storeSection.style.display = 'none';
            mainInterface.style.display = 'block';
            
            showToast('Knowledge base created successfully!', 'success');
        } else {
            showToast(data.error || 'Failed to create store', 'error');
        }
    } catch (error) {
        showToast('Network error: ' + error.message, 'error');
    } finally {
        createStoreBtn.disabled = false;
        createStoreBtn.innerHTML = `
            <svg width="20" height="20" viewBox="0 0 20 20" fill="none">
                <path d="M10 4V16M4 10H16" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
            </svg>
            Create Store
        `;
    }
}

// Handle File Selection
function handleFileSelect(e) {
    const files = e.target.files;
    handleFiles(files);
}

// Handle Files
async function handleFiles(files) {
    if (!currentStoreId) {
        showToast('Please create a store first', 'warning');
        return;
    }

    if (files.length === 0) return;

    for (let file of files) {
        await uploadFile(file);
    }
}

// Upload File
async function uploadFile(file) {
    const formData = new FormData();
    formData.append('file', file);
    formData.append('store_id', currentStoreId);

    // Show progress
    uploadProgress.style.display = 'block';
    uploadStatus.textContent = `Uploading ${file.name}...`;
    progressFill.style.width = '30%';

    try {
        const response = await fetch(`${API_BASE}/upload`, {
            method: 'POST',
            body: formData
        });

        progressFill.style.width = '70%';
        uploadStatus.textContent = 'Processing and indexing...';

        const data = await response.json();

        if (data.success) {
            progressFill.style.width = '100%';
            uploadStatus.textContent = 'Upload complete!';
            
            // Add file to list
            addFileToList(data.file);
            
            // Update file count
            updateFileCount();
            
            showToast(data.message, 'success');
            
            // Hide progress after delay
            setTimeout(() => {
                uploadProgress.style.display = 'none';
                progressFill.style.width = '0%';
            }, 2000);
        } else {
            throw new Error(data.error);
        }
    } catch (error) {
        uploadProgress.style.display = 'none';
        progressFill.style.width = '0%';
        showToast('Upload failed: ' + error.message, 'error');
    }
}

// Add File to List
function addFileToList(file) {
    const fileItem = document.createElement('div');
    fileItem.className = 'file-item';
    
    const extension = file.name.split('.').pop().toUpperCase();
    const size = formatFileSize(file.size);
    
    fileItem.innerHTML = `
        <div class="file-icon">${extension}</div>
        <div class="file-info">
            <div class="file-name">${file.name}</div>
            <div class="file-size">${size}</div>
        </div>
    `;
    
    fileList.appendChild(fileItem);
}

// Update File Count
async function updateFileCount() {
    try {
        const response = await fetch(`${API_BASE}/store-info/${currentStoreId}`);
        const data = await response.json();
        
        if (data.success) {
            const count = data.store.file_count;
            document.getElementById('fileCount').textContent = `${count} file${count !== 1 ? 's' : ''}`;
        }
    } catch (error) {
        console.error('Failed to update file count:', error);
    }
}

// Perform Search
async function performSearch() {
    const query = searchQuery.value.trim();
    
    if (!query) {
        showToast('Please enter a search query', 'warning');
        return;
    }

    if (!currentStoreId) {
        showToast('Please create a store and upload files first', 'warning');
        return;
    }

    searchBtn.disabled = true;
    searchBtn.innerHTML = '<div class="loading"></div> Searching...';
    
    // Show loading state
    searchResults.innerHTML = `
        <div class="result-card">
            <div class="result-header">
                <div class="loading"></div>
                <span>Searching your documents...</span>
            </div>
        </div>
    `;

    try {
        const response = await fetch(`${API_BASE}/search`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                query: query,
                store_id: currentStoreId
            })
        });

        const data = await response.json();

        if (data.success) {
            displaySearchResults(data);
        } else {
            throw new Error(data.error);
        }
    } catch (error) {
        searchResults.innerHTML = `
            <div class="result-card">
                <div class="result-header" style="color: var(--error);">
                    <svg width="20" height="20" viewBox="0 0 20 20" fill="none">
                        <circle cx="10" cy="10" r="8" stroke="currentColor" stroke-width="2"/>
                        <path d="M10 6V10M10 14H10.01" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
                    </svg>
                    <span>Search Failed</span>
                </div>
                <p style="color: var(--text-secondary);">${error.message}</p>
            </div>
        `;
    } finally {
        searchBtn.disabled = false;
        searchBtn.innerHTML = `
            <svg width="20" height="20" viewBox="0 0 20 20" fill="none">
                <circle cx="9" cy="9" r="6" stroke="currentColor" stroke-width="2"/>
                <path d="M13.5 13.5L17 17" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
            </svg>
            Search
        `;
    }
}

// Display Search Results
function displaySearchResults(data) {
    const { answer, citations, query } = data;
    
    let citationsHTML = '';
    if (citations && citations.length > 0) {
        citationsHTML = `
            <div class="citations-section">
                <div class="citations-title">
                    <svg width="16" height="16" viewBox="0 0 16 16" fill="none" style="display: inline; vertical-align: middle;">
                        <path d="M2 4H14M2 8H14M2 12H10" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
                    </svg>
                    Sources (${citations.length})
                </div>
                ${citations.map((citation, index) => `
                    <div class="citation">
                        <div class="citation-title">${citation.title || `Source ${index + 1}`}</div>
                        <div class="citation-text">${citation.text || 'No preview available'}</div>
                    </div>
                `).join('')}
            </div>
        `;
    }
    
    searchResults.innerHTML = `
        <div class="result-card">
            <div class="result-header">
                <svg width="20" height="20" viewBox="0 0 20 20" fill="none">
                    <path d="M9 12L11 10L9 8M5 18H15C16.1046 18 17 17.1046 17 16V4C17 2.89543 16.1046 2 15 2H5C3.89543 2 3 2.89543 3 4V16C3 17.1046 3.89543 18 5 18Z" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
                </svg>
                <span>Answer</span>
            </div>
            <div class="result-answer">${formatAnswer(answer)}</div>
            ${citationsHTML}
        </div>
    `;
}

// Format Answer (convert markdown-like formatting)
function formatAnswer(text) {
    // Simple formatting
    return text
        .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
        .replace(/\*(.*?)\*/g, '<em>$1</em>')
        .replace(/\n\n/g, '</p><p>')
        .replace(/\n/g, '<br>');
}

// Format File Size
function formatFileSize(bytes) {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return Math.round(bytes / Math.pow(k, i) * 100) / 100 + ' ' + sizes[i];
}

// Show Toast Notification
function showToast(message, type = 'success') {
    const toast = document.createElement('div');
    toast.className = `toast ${type}`;
    
    const icons = {
        success: `<svg width="20" height="20" viewBox="0 0 20 20" fill="none">
            <circle cx="10" cy="10" r="8" stroke="currentColor" stroke-width="2"/>
            <path d="M6 10L9 13L14 7" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
        </svg>`,
        error: `<svg width="20" height="20" viewBox="0 0 20 20" fill="none">
            <circle cx="10" cy="10" r="8" stroke="currentColor" stroke-width="2"/>
            <path d="M12 8L8 12M8 8L12 12" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
        </svg>`,
        warning: `<svg width="20" height="20" viewBox="0 0 20 20" fill="none">
            <path d="M10 2L2 17H18L10 2Z" stroke="currentColor" stroke-width="2" stroke-linejoin="round"/>
            <path d="M10 8V11M10 14H10.01" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
        </svg>`
    };
    
    toast.innerHTML = `
        ${icons[type] || icons.success}
        <span>${message}</span>
    `;
    
    const container = document.getElementById('toastContainer');
    container.appendChild(toast);
    
    // Auto remove after 5 seconds
    setTimeout(() => {
        toast.style.opacity = '0';
        toast.style.transform = 'translateX(100px)';
        setTimeout(() => toast.remove(), 300);
    }, 5000);
}
