/**
 * Universal Project - Web Interface JavaScript
 * Provides real-time updates, task management, and UI interactions
 */

class UniversalProjectApp {
    constructor() {
        this.ws = null;
        this.reconnectDelay = 3000;
        this.maxReconnectAttempts = 10;
        this.reconnectAttempts = 0;
        this.tasks = new Map();
        this.init();
    }

    init() {
        console.log('Initializing Universal Project App');
        this.setupEventListeners();
        this.connectWebSocket();
        this.loadInitialData();
    }

    setupEventListeners() {
        // Page navigation
        document.addEventListener('DOMContentLoaded', () => {
            this.updateActiveNavigation();
        });

        // WebSocket reconnection on page visibility
        document.addEventListener('visibilitychange', () => {
            if (!document.hidden && (!this.ws || this.ws.readyState !== WebSocket.OPEN)) {
                this.connectWebSocket();
            }
        });

        // Auto-refresh data periodically
        setInterval(() => {
            if (!document.hidden) {
                this.refreshData();
            }
        }, 30000); // 30 seconds
    }

    connectWebSocket() {
        if (this.ws && this.ws.readyState === WebSocket.OPEN) {
            return;
        }

        const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
        const wsUrl = `${protocol}//${window.location.host}/ws/progress`;

        try {
            this.ws = new WebSocket(wsUrl);

            this.ws.onopen = (event) => {
                console.log('WebSocket connected');
                this.reconnectAttempts = 0;
                this.showNotification('Connected to server', 'success');
            };

            this.ws.onmessage = (event) => {
                try {
                    const data = JSON.parse(event.data);
                    this.handleWebSocketMessage(data);
                } catch (error) {
                    console.error('Error parsing WebSocket message:', error);
                }
            };

            this.ws.onclose = (event) => {
                console.log('WebSocket disconnected:', event.code, event.reason);
                this.showNotification('Disconnected from server', 'warning');
                this.scheduleReconnect();
            };

            this.ws.onerror = (error) => {
                console.error('WebSocket error:', error);
                this.showNotification('Connection error', 'danger');
            };

        } catch (error) {
            console.error('Failed to create WebSocket connection:', error);
            this.scheduleReconnect();
        }
    }

    scheduleReconnect() {
        if (this.reconnectAttempts < this.maxReconnectAttempts) {
            setTimeout(() => {
                this.reconnectAttempts++;
                console.log(`Reconnection attempt ${this.reconnectAttempts}`);
                this.connectWebSocket();
            }, this.reconnectDelay * Math.pow(1.5, this.reconnectAttempts));
        }
    }

    handleWebSocketMessage(data) {
        switch (data.type) {
            case 'task_update':
                this.updateTaskProgress(data);
                break;
            case 'system_status':
                this.updateSystemStatus(data);
                break;
            case 'log_entry':
                this.addLogEntry(data);
                break;
            default:
                console.log('Unknown message type:', data.type);
        }
    }

    updateTaskProgress(data) {
        const taskElement = document.getElementById('task-' + data.task_id);
        if (taskElement) {
            this.updateTaskElement(taskElement, data);
        }

        // Update task in memory
        this.tasks.set(data.task_id, data);

        // Update counters
        this.updateTaskCounters();
    }

    updateTaskElement(taskElement, data) {
        const progressBar = taskElement.querySelector('.progress-bar');
        if (progressBar) {
            progressBar.style.width = data.progress + '%';
            progressBar.textContent = data.progress.toFixed(1) + '%';
            
            // Add animation class
            progressBar.classList.add('fade-in');
            setTimeout(() => progressBar.classList.remove('fade-in'), 500);
        }

        const statusElement = taskElement.querySelector('.task-status');
        if (statusElement) {
            statusElement.textContent = data.status;
            statusElement.className = 'task-status badge bg-' + this.getStatusColor(data.status);
        }

        const messageElement = taskElement.querySelector('.task-message');
        if (messageElement) {
            messageElement.textContent = data.message;
        }

        // Update timestamps
        const timestampElement = taskElement.querySelector('.task-timestamp');
        if (timestampElement && data.timestamp) {
            timestampElement.textContent = new Date(data.timestamp).toLocaleString();
        }
    }

    updateSystemStatus(data) {
        const statusElement = document.getElementById('system-status');
        if (statusElement) {
            statusElement.innerHTML = `<span class="badge bg-${data.online ? 'success' : 'danger'}">${data.online ? 'Online' : 'Offline'}</span>`;
        }

        const lastUpdateElement = document.getElementById('last-update');
        if (lastUpdateElement) {
            lastUpdateElement.textContent = new Date().toLocaleString();
        }
    }

    addLogEntry(data) {
        const logOutput = document.getElementById('log-output');
        if (logOutput) {
            const entry = document.createElement('div');
            entry.className = 'log-entry fade-in';
            entry.innerHTML = `[${data.timestamp}] [${data.level.toUpperCase()}] ${data.message}`;
            
            logOutput.appendChild(entry);
            logOutput.scrollTop = logOutput.scrollHeight;

            // Limit number of log entries
            const entries = logOutput.querySelectorAll('.log-entry');
            if (entries.length > 1000) {
                entries[0].remove();
            }
        }
    }

    getStatusColor(status) {
        const colors = {
            'completed': 'success',
            'failed': 'danger',
            'running': 'primary',
            'pending': 'info',
            'cancelled': 'warning'
        };
        return colors[status] || 'secondary';
    }

    updateTaskCounters() {
        const activeTasksElement = document.getElementById('active-tasks');
        if (activeTasksElement) {
            const activeTasks = Array.from(this.tasks.values())
                .filter(task => task.status === 'running' || task.status === 'pending');
            activeTasksElement.textContent = activeTasks.length;
        }
    }

    updateActiveNavigation() {
        const currentPath = window.location.pathname;
        const navLinks = document.querySelectorAll('.sidebar .nav-link');
        
        navLinks.forEach(link => {
            link.classList.remove('active');
            if (link.getAttribute('href') === currentPath) {
                link.classList.add('active');
            }
        });
    }

    loadInitialData() {
        this.loadTasks();
        this.loadSystemInfo();
    }

    refreshData() {
        this.loadTasks();
        this.updateSystemStatus({ online: this.ws && this.ws.readyState === WebSocket.OPEN });
    }

    async loadTasks() {
        try {
            const response = await fetch('/tasks');
            if (response.ok) {
                const tasks = await response.json();
                tasks.forEach(task => {
                    this.tasks.set(task.task_id, task);
                });
                this.updateTaskCounters();
            }
        } catch (error) {
            console.error('Failed to load tasks:', error);
        }
    }

    async loadSystemInfo() {
        try {
            const response = await fetch('/info');
            if (response.ok) {
                const info = await response.json();
                console.log('System info loaded:', info);
            }
        } catch (error) {
            console.error('Failed to load system info:', error);
        }
    }

    async createTask(operation, parameters = {}) {
        try {
            const response = await fetch('/tasks', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    operation: operation,
                    parameters: parameters
                })
            });

            if (response.ok) {
                const result = await response.json();
                this.showNotification(`Task ${result.task_id} created`, 'success');
                this.loadTasks(); // Refresh task list
                return result;
            } else {
                throw new Error(`HTTP ${response.status}: ${response.statusText}`);
            }
        } catch (error) {
            console.error('Failed to create task:', error);
            this.showNotification('Failed to create task', 'danger');
            throw error;
        }
    }

    async cancelTask(taskId) {
        try {
            const response = await fetch(`/tasks/${taskId}`, {
                method: 'DELETE'
            });

            if (response.ok) {
                const result = await response.json();
                this.showNotification(`Task ${taskId} cancelled`, 'warning');
                this.loadTasks(); // Refresh task list
                return result;
            } else {
                throw new Error(`HTTP ${response.status}: ${response.statusText}`);
            }
        } catch (error) {
            console.error('Failed to cancel task:', error);
            this.showNotification('Failed to cancel task', 'danger');
            throw error;
        }
    }

    showNotification(message, type = 'info', duration = 5000) {
        const toastContainer = this.getOrCreateToastContainer();
        
        const toast = document.createElement('div');
        toast.className = `toast align-items-center text-white bg-${type} border-0 fade-in`;
        toast.setAttribute('role', 'alert');
        toast.innerHTML = `
            <div class="d-flex">
                <div class="toast-body">${message}</div>
                <button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast"></button>
            </div>
        `;

        toastContainer.appendChild(toast);

        // Initialize Bootstrap toast
        const bsToast = new bootstrap.Toast(toast, { delay: duration });
        bsToast.show();

        // Remove element after hiding
        toast.addEventListener('hidden.bs.toast', () => {
            toast.remove();
        });
    }

    getOrCreateToastContainer() {
        let container = document.getElementById('toast-container');
        if (!container) {
            container = document.createElement('div');
            container.id = 'toast-container';
            container.className = 'toast-container position-fixed top-0 end-0 p-3';
            container.style.zIndex = '1050';
            document.body.appendChild(container);
        }
        return container;
    }

    // Utility methods for common operations
    formatTimestamp(timestamp) {
        return new Date(timestamp).toLocaleString();
    }

    formatDuration(startTime, endTime) {
        const start = new Date(startTime);
        const end = endTime ? new Date(endTime) : new Date();
        const duration = end - start;
        
        const seconds = Math.floor(duration / 1000) % 60;
        const minutes = Math.floor(duration / (1000 * 60)) % 60;
        const hours = Math.floor(duration / (1000 * 60 * 60));

        if (hours > 0) {
            return `${hours}h ${minutes}m ${seconds}s`;
        } else if (minutes > 0) {
            return `${minutes}m ${seconds}s`;
        } else {
            return `${seconds}s`;
        }
    }

    formatBytes(bytes) {
        if (bytes === 0) return '0 B';
        const k = 1024;
        const sizes = ['B', 'KB', 'MB', 'GB', 'TB'];
        const i = Math.floor(Math.log(bytes) / Math.log(k));
        return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
    }
}

// Global app instance
let app;

// Initialize app when DOM is ready
document.addEventListener('DOMContentLoaded', () => {
    app = new UniversalProjectApp();
    
    // Make app globally available for debugging
    window.UniversalProject = app;
});

// Global utility functions for template use
window.createTestTask = function() {
    const operation = prompt('Enter operation name:', 'test');
    if (operation && app) {
        app.createTask(operation, { duration: 5 });
    }
};

window.cancelTask = function(taskId) {
    if (confirm(`Cancel task ${taskId}?`) && app) {
        app.cancelTask(taskId);
    }
};

window.refreshStatus = function() {
    if (app) {
        app.refreshData();
        app.showNotification('Status refreshed', 'info');
    }
};

window.clearLogs = function() {
    const logOutput = document.getElementById('log-output');
    if (logOutput) {
        logOutput.innerHTML = '<p class="text-muted">Logs cleared...</p>';
    }
};