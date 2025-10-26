// JavaScript for Jupyter Notebook Executor
document.addEventListener('DOMContentLoaded', function() {
    // Elements
    const notebookForm = document.getElementById('notebookForm');
    const notebookFile = document.getElementById('notebookFile');
    const notebookJson = document.getElementById('notebookJson');
    const uploadArea = document.getElementById('uploadArea');
    const fileInfo = document.getElementById('fileInfo');
    const fileName = document.getElementById('fileName');
    const executeBtn = document.getElementById('executeBtn');
    const loadingSpinner = document.getElementById('loadingSpinner');
    const errorAlert = document.getElementById('errorAlert');
    const errorMessage = document.getElementById('errorMessage');

    // Drag and drop functionality
    if (uploadArea) {
        uploadArea.addEventListener('dragover', function(e) {
            e.preventDefault();
            uploadArea.classList.add('dragover');
        });

        uploadArea.addEventListener('dragleave', function(e) {
            e.preventDefault();
            uploadArea.classList.remove('dragover');
        });

        uploadArea.addEventListener('drop', function(e) {
            e.preventDefault();
            uploadArea.classList.remove('dragover');
            
            const files = e.dataTransfer.files;
            if (files.length > 0) {
                const file = files[0];
                if (file.name.endsWith('.ipynb')) {
                    notebookFile.files = files;
                    showFileInfo(file.name);
                } else {
                    showError('Please drop a valid .ipynb file');
                }
            }
        });

        // Click to upload
        uploadArea.addEventListener('click', function() {
            notebookFile.click();
        });
    }

    // File input change handler
    if (notebookFile) {
        notebookFile.addEventListener('change', function(e) {
            if (e.target.files.length > 0) {
                const file = e.target.files[0];
                showFileInfo(file.name);
                hideError();
            }
        });
    }

    // JSON textarea input handler
    if (notebookJson) {
        notebookJson.addEventListener('input', function() {
            if (this.value.trim()) {
                hideError();
            }
        });

        // Auto-resize textarea
        notebookJson.addEventListener('input', function() {
            this.style.height = 'auto';
            this.style.height = (this.scrollHeight) + 'px';
        });
    }

    // Form submission handler
    if (notebookForm) {
        notebookForm.addEventListener('submit', function(e) {
            e.preventDefault();
            
            // Validate input
            const hasFile = notebookFile && notebookFile.files.length > 0;
            const hasJson = notebookJson && notebookJson.value.trim();
            
            if (!hasFile && !hasJson) {
                showError('Please provide a notebook file or paste notebook JSON');
                return;
            }

            // Validate JSON if provided
            if (hasJson && !hasFile) {
                try {
                    JSON.parse(notebookJson.value);
                } catch (error) {
                    showError('Invalid JSON format. Please check your notebook JSON.');
                    return;
                }
            }

            // Show loading state
            showLoading();
            hideError();

            // Create FormData
            const formData = new FormData();
            
            if (hasFile) {
                formData.append('notebook_file', notebookFile.files[0]);
            } else if (hasJson) {
                formData.append('notebook_json', notebookJson.value);
            }

            // Submit form
            fetch('/execute', {
                method: 'POST',
                body: formData
            })
            .then(response => {
                if (response.headers.get('content-type')?.includes('application/json')) {
                    // Error response
                    return response.json().then(data => {
                        throw new Error(data.error || 'Unknown error occurred');
                    });
                } else {
                    // Success response (HTML)
                    return response.text();
                }
            })
            .then(html => {
                // Replace page content with result
                document.open();
                document.write(html);
                document.close();
            })
            .catch(error => {
                hideLoading();
                showError(error.message || 'An error occurred while executing the notebook');
            });
        });
    }

    // Utility functions
    function showFileInfo(name) {
        if (fileName && fileInfo) {
            fileName.textContent = name;
            fileInfo.classList.remove('d-none');
            fileInfo.classList.add('fade-in');
        }
    }

    function showError(message) {
        if (errorMessage && errorAlert) {
            errorMessage.textContent = message;
            errorAlert.classList.remove('d-none');
            errorAlert.classList.add('slide-up');
            
            // Scroll to error
            errorAlert.scrollIntoView({ behavior: 'smooth', block: 'center' });
        }
    }

    function hideError() {
        if (errorAlert) {
            errorAlert.classList.add('d-none');
            errorAlert.classList.remove('slide-up');
        }
    }

    function showLoading() {
        if (loadingSpinner && executeBtn) {
            loadingSpinner.classList.remove('d-none');
            loadingSpinner.classList.add('fade-in');
            executeBtn.disabled = true;
            executeBtn.innerHTML = '<i class="fas fa-spinner fa-spin me-2"></i>Executing...';
        }
    }

    function hideLoading() {
        if (loadingSpinner && executeBtn) {
            loadingSpinner.classList.add('d-none');
            loadingSpinner.classList.remove('fade-in');
            executeBtn.disabled = false;
            executeBtn.innerHTML = '<i class="fas fa-play me-2"></i>Execute Notebook';
        }
    }

    // Tab switching handler
    const tabs = document.querySelectorAll('[data-bs-toggle="pill"]');
    tabs.forEach(tab => {
        tab.addEventListener('shown.bs.tab', function(e) {
            hideError();
            
            // Clear other input when switching tabs
            if (e.target.id === 'upload-tab') {
                if (notebookJson) notebookJson.value = '';
            } else if (e.target.id === 'paste-tab') {
                if (notebookFile) notebookFile.value = '';
                if (fileInfo) fileInfo.classList.add('d-none');
            }
        });
    });

    // Keyboard shortcuts
    document.addEventListener('keydown', function(e) {
        // Ctrl/Cmd + Enter to execute
        if ((e.ctrlKey || e.metaKey) && e.key === 'Enter') {
            e.preventDefault();
            if (notebookForm && !executeBtn.disabled) {
                notebookForm.dispatchEvent(new Event('submit'));
            }
        }
        
        // Escape to clear errors
        if (e.key === 'Escape') {
            hideError();
        }
    });

    // Auto-focus on active tab input
    const activeTab = document.querySelector('.tab-pane.active');
    if (activeTab) {
        const input = activeTab.querySelector('input[type="file"], textarea');
        if (input && input.type !== 'file') {
            setTimeout(() => input.focus(), 100);
        }
    }

    // Add copy-to-clipboard functionality for code examples
    function addCopyButtons() {
        const codeBlocks = document.querySelectorAll('pre code');
        codeBlocks.forEach((block, index) => {
            const button = document.createElement('button');
            button.className = 'btn btn-sm btn-outline-secondary copy-btn';
            button.innerHTML = '<i class="fas fa-copy"></i>';
            button.title = 'Copy to clipboard';
            
            button.addEventListener('click', function() {
                navigator.clipboard.writeText(block.textContent).then(() => {
                    button.innerHTML = '<i class="fas fa-check"></i>';
                    setTimeout(() => {
                        button.innerHTML = '<i class="fas fa-copy"></i>';
                    }, 2000);
                });
            });

            block.parentElement.style.position = 'relative';
            block.parentElement.appendChild(button);
        });
    }

    // JSON validation and formatting
    function validateAndFormatJSON() {
        if (!notebookJson) return;

        let timeoutId;
        notebookJson.addEventListener('input', function() {
            clearTimeout(timeoutId);
            timeoutId = setTimeout(() => {
                try {
                    const parsed = JSON.parse(this.value);
                    this.classList.remove('is-invalid');
                    this.classList.add('is-valid');
                } catch (error) {
                    if (this.value.trim()) {
                        this.classList.remove('is-valid');
                        this.classList.add('is-invalid');
                    } else {
                        this.classList.remove('is-valid', 'is-invalid');
                    }
                }
            }, 500);
        });
    }

    // Initialize JSON validation
    validateAndFormatJSON();

    // Add smooth animations to elements
    function addAnimations() {
        const elements = document.querySelectorAll('.card, .feature-box, .alert');
        elements.forEach((el, index) => {
            el.style.animationDelay = `${index * 0.1}s`;
            el.classList.add('fade-in');
        });
    }

    // Initialize animations
    addAnimations();

    // Progress indication for long operations
    let progressInterval;
    
    function startProgressAnimation() {
        if (!executeBtn) return;
        
        const messages = [
            'Validating notebook...',
            'Installing packages...',
            'Executing cells...',
            'Generating output...',
            'Almost done...'
        ];
        
        let messageIndex = 0;
        progressInterval = setInterval(() => {
            if (messageIndex < messages.length) {
                const spinner = document.querySelector('#loadingSpinner p');
                if (spinner) {
                    spinner.textContent = messages[messageIndex];
                }
                messageIndex++;
            }
        }, 3000);
    }

    function stopProgressAnimation() {
        if (progressInterval) {
            clearInterval(progressInterval);
            progressInterval = null;
        }
    }

    // Update form submit to use progress animation
    if (notebookForm) {
        const originalSubmitHandler = notebookForm.onsubmit;
        notebookForm.addEventListener('submit', function(e) {
            startProgressAnimation();
        });
    }

    // Accessibility improvements
    function improveAccessibility() {
        // Add ARIA labels
        if (uploadArea) {
            uploadArea.setAttribute('role', 'button');
            uploadArea.setAttribute('aria-label', 'Click or drag and drop to upload notebook file');
            uploadArea.setAttribute('tabindex', '0');
            
            // Keyboard support for upload area
            uploadArea.addEventListener('keydown', function(e) {
                if (e.key === 'Enter' || e.key === ' ') {
                    e.preventDefault();
                    notebookFile.click();
                }
            });
        }

        // Improve form labels
        const labels = document.querySelectorAll('label');
        labels.forEach(label => {
            const input = document.querySelector(`#${label.getAttribute('for')}`);
            if (input) {
                label.setAttribute('aria-describedby', input.id + '-help');
            }
        });
    }

    // Initialize accessibility improvements
    improveAccessibility();

    // Performance optimization - lazy load heavy elements
    function optimizePerformance() {
        // Defer non-critical animations
        setTimeout(() => {
            document.body.classList.add('animations-ready');
        }, 100);

        // Add intersection observer for scroll animations
        if ('IntersectionObserver' in window) {
            const observer = new IntersectionObserver((entries) => {
                entries.forEach(entry => {
                    if (entry.isIntersecting) {
                        entry.target.classList.add('animate-in');
                    }
                });
            });

            document.querySelectorAll('.feature-box').forEach(box => {
                observer.observe(box);
            });
        }
    }

    // Initialize performance optimizations
    optimizePerformance();
});

// Global error handler
window.addEventListener('error', function(e) {
    console.error('Global error:', e.error);
    
    const errorAlert = document.getElementById('errorAlert');
    const errorMessage = document.getElementById('errorMessage');
    
    if (errorAlert && errorMessage) {
        errorMessage.textContent = 'An unexpected error occurred. Please try again.';
        errorAlert.classList.remove('d-none');
    }
});

// Service worker registration (for offline support - optional)
if ('serviceWorker' in navigator) {
    window.addEventListener('load', function() {
        // Only register if we have a service worker file
        fetch('/sw.js').then(response => {
            if (response.ok) {
                navigator.serviceWorker.register('/sw.js')
                    .then(registration => console.log('SW registered'))
                    .catch(error => console.log('SW registration failed'));
            }
        }).catch(() => {
            // Service worker file doesn't exist, skip registration
        });
    });
}
