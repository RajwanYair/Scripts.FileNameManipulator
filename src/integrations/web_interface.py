"""
Web-based interface for complex operations.
Provides HTML dashboard with real-time updates and interactive controls.
"""
import json
from pathlib import Path
from typing import Dict, Any, Optional

try:
    from fastapi import FastAPI, Request
    from fastapi.templating import Jinja2Templates
    from fastapi.staticfiles import StaticFiles
    from fastapi.responses import HTMLResponse
    FASTAPI_AVAILABLE = True
except ImportError:
    FASTAPI_AVAILABLE = False

from src.core.config_loader import get_config_value
from src.core.logging_framework import get_logger


class WebInterface:
    """
    Web-based interface for complex operations.
    Provides dashboard, configuration management, and real-time monitoring.
    """
    
    def __init__(self, app: FastAPI, config: Dict[str, Any]):
        if not FASTAPI_AVAILABLE:
            raise ImportError("FastAPI not available for web interface")
            
        self.app = app
        self.config = config
        self.logger = get_logger("web_interface")
        
        # Setup templates and static files
        self.templates_dir = Path(__file__).parent.parent.parent / "web" / "templates"
        self.static_dir = Path(__file__).parent.parent.parent / "web" / "static"
        
        # Create directories if they don't exist
        self.templates_dir.mkdir(parents=True, exist_ok=True)
        self.static_dir.mkdir(parents=True, exist_ok=True)
        
        # Initialize templates
        self.templates = Jinja2Templates(directory=str(self.templates_dir))
        
        # Mount static files
        self.app.mount("/static", StaticFiles(directory=str(self.static_dir)), name="static")
        
        self._create_templates()
        self._setup_routes()
        
    def _setup_routes(self):
        """Setup web interface routes."""
        
        @self.app.get("/", response_class=HTMLResponse)
        async def dashboard(request: Request):
            """Main dashboard."""
            return self.templates.TemplateResponse("dashboard.html", {
                "request": request,
                "app_name": get_config_value(self.config, "application.name", "Universal Project"),
                "app_version": get_config_value(self.config, "application.version", "1.0.0"),
                "environment": get_config_value(self.config, "application.environment", "production")
            })
            
        @self.app.get("/config", response_class=HTMLResponse)
        async def config_page(request: Request):
            """Configuration management page."""
            return self.templates.TemplateResponse("config.html", {
                "request": request,
                "config": json.dumps(self.config, indent=2)
            })
            
        @self.app.get("/tasks", response_class=HTMLResponse)
        async def tasks_page(request: Request):
            """Task management page."""
            return self.templates.TemplateResponse("tasks.html", {
                "request": request
            })
            
        @self.app.get("/logs", response_class=HTMLResponse)
        async def logs_page(request: Request):
            """Logs and monitoring page."""
            return self.templates.TemplateResponse("logs.html", {
                "request": request
            })
            
    def _create_templates(self):
        """Create HTML templates if they don't exist."""
        
        # Base template
        base_template = '''<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{% block title %}Universal Project{% endblock %}</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.1.3/dist/css/bootstrap.min.css" rel="stylesheet">
    <script src="https://cdn.jsdelivr.net/npm/bootstrap@5.1.3/dist/js/bootstrap.bundle.min.js"></script>
    <script src="https://code.jquery.com/jquery-3.6.0.min.js"></script>
    <style>
        .sidebar {
            position: fixed;
            top: 0;
            bottom: 0;
            left: 0;
            z-index: 100;
            padding: 48px 0 0;
            box-shadow: inset -1px 0 0 rgba(0, 0, 0, .1);
        }
        .sidebar-sticky {
            position: relative;
            top: 0;
            height: calc(100vh - 48px);
            padding-top: .5rem;
            overflow-x: hidden;
            overflow-y: auto;
        }
        main {
            margin-left: 240px;
        }
        .progress-container {
            margin: 10px 0;
        }
        .log-output {
            background-color: #f8f9fa;
            border: 1px solid #dee2e6;
            border-radius: 0.375rem;
            padding: 1rem;
            font-family: monospace;
            height: 400px;
            overflow-y: auto;
        }
    </style>
</head>
<body>
    <nav class="navbar navbar-dark sticky-top bg-dark flex-md-nowrap p-0 shadow">
        <a class="navbar-brand col-md-3 col-lg-2 me-0 px-3" href="/">{{ app_name }}</a>
        <div class="navbar-nav">
            <div class="nav-item text-nowrap">
                <span class="nav-link px-3">v{{ app_version }} ({{ environment }})</span>
            </div>
        </div>
    </nav>

    <div class="container-fluid">
        <div class="row">
            <nav id="sidebarMenu" class="col-md-3 col-lg-2 d-md-block bg-light sidebar collapse">
                <div class="position-sticky pt-3">
                    <ul class="nav flex-column">
                        <li class="nav-item">
                            <a class="nav-link" href="/">
                                <span data-feather="home"></span>
                                Dashboard
                            </a>
                        </li>
                        <li class="nav-item">
                            <a class="nav-link" href="/tasks">
                                <span data-feather="activity"></span>
                                Tasks
                            </a>
                        </li>
                        <li class="nav-item">
                            <a class="nav-link" href="/config">
                                <span data-feather="settings"></span>
                                Configuration
                            </a>
                        </li>
                        <li class="nav-item">
                            <a class="nav-link" href="/logs">
                                <span data-feather="file-text"></span>
                                Logs
                            </a>
                        </li>
                    </ul>
                </div>
            </nav>

            <main class="col-md-9 ms-sm-auto col-lg-10 px-md-4">
                {% block content %}{% endblock %}
            </main>
        </div>
    </div>

    <script src="https://cdn.jsdelivr.net/npm/feather-icons@4.28.0/dist/feather.min.js"></script>
    <script>
        feather.replace();
        
        // WebSocket connection for real-time updates
        let ws = null;
        
        function connectWebSocket() {
            const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
            const wsUrl = `${protocol}//${window.location.host}/ws/progress`;
            
            ws = new WebSocket(wsUrl);
            
            ws.onopen = function(event) {
                console.log('WebSocket connected');
            };
            
            ws.onmessage = function(event) {
                const data = JSON.parse(event.data);
                updateTaskProgress(data);
            };
            
            ws.onclose = function(event) {
                console.log('WebSocket disconnected');
                // Reconnect after 3 seconds
                setTimeout(connectWebSocket, 3000);
            };
            
            ws.onerror = function(error) {
                console.error('WebSocket error:', error);
            };
        }
        
        function updateTaskProgress(data) {
            const taskElement = document.getElementById('task-' + data.task_id);
            if (taskElement) {
                const progressBar = taskElement.querySelector('.progress-bar');
                if (progressBar) {
                    progressBar.style.width = data.progress + '%';
                    progressBar.textContent = data.progress.toFixed(1) + '%';
                }
                
                const statusElement = taskElement.querySelector('.task-status');
                if (statusElement) {
                    statusElement.textContent = data.status;
                    statusElement.className = 'task-status badge bg-' + getStatusColor(data.status);
                }
                
                const messageElement = taskElement.querySelector('.task-message');
                if (messageElement) {
                    messageElement.textContent = data.message;
                }
            }
        }
        
        function getStatusColor(status) {
            switch (status) {
                case 'completed': return 'success';
                case 'failed': return 'danger';
                case 'running': return 'primary';
                case 'cancelled': return 'warning';
                default: return 'secondary';
            }
        }
        
        // Connect WebSocket on page load
        document.addEventListener('DOMContentLoaded', connectWebSocket);
    </script>
    
    {% block scripts %}{% endblock %}
</body>
</html>'''
        
        # Dashboard template
        dashboard_template = '''{% extends "base.html" %}

{% block title %}Dashboard - Universal Project{% endblock %}

{% block content %}
<div class="d-flex justify-content-between flex-wrap flex-md-nowrap align-items-center pt-3 pb-2 mb-3 border-bottom">
    <h1 class="h2">Dashboard</h1>
</div>

<div class="row">
    <div class="col-md-4">
        <div class="card">
            <div class="card-body">
                <h5 class="card-title">System Status</h5>
                <p class="card-text">
                    <span class="badge bg-success">Online</span>
                    <br><small class="text-muted">Last updated: <span id="last-update">--</span></small>
                </p>
            </div>
        </div>
    </div>
    
    <div class="col-md-4">
        <div class="card">
            <div class="card-body">
                <h5 class="card-title">Active Tasks</h5>
                <p class="card-text">
                    <span id="active-tasks" class="h3">0</span>
                    <br><small class="text-muted">Currently running</small>
                </p>
            </div>
        </div>
    </div>
    
    <div class="col-md-4">
        <div class="card">
            <div class="card-body">
                <h5 class="card-title">Quick Actions</h5>
                <button class="btn btn-primary btn-sm" onclick="createTestTask()">Run Test Task</button>
                <button class="btn btn-secondary btn-sm" onclick="refreshStatus()">Refresh Status</button>
            </div>
        </div>
    </div>
</div>

<div class="row mt-4">
    <div class="col-12">
        <h3>Recent Tasks</h3>
        <div id="recent-tasks">
            <p class="text-muted">Loading tasks...</p>
        </div>
    </div>
</div>
{% endblock %}

{% block scripts %}
<script>
    function createTestTask() {
        fetch('/tasks', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                operation: 'test',
                parameters: {
                    duration: 5
                }
            })
        })
        .then(response => response.json())
        .then(data => {
            console.log('Task created:', data);
            refreshTasks();
        })
        .catch(error => {
            console.error('Error creating task:', error);
        });
    }
    
    function refreshStatus() {
        document.getElementById('last-update').textContent = new Date().toLocaleString();
        refreshTasks();
    }
    
    function refreshTasks() {
        fetch('/tasks')
        .then(response => response.json())
        .then(tasks => {
            displayTasks(tasks);
            updateActiveTasksCount(tasks);
        })
        .catch(error => {
            console.error('Error loading tasks:', error);
        });
    }
    
    function displayTasks(tasks) {
        const container = document.getElementById('recent-tasks');
        if (tasks.length === 0) {
            container.innerHTML = '<p class="text-muted">No tasks found</p>';
            return;
        }
        
        const html = tasks.slice(-5).reverse().map(task => `
            <div id="task-${task.task_id}" class="card mb-2">
                <div class="card-body">
                    <div class="d-flex justify-content-between align-items-center">
                        <h6 class="card-title">${task.task_id}</h6>
                        <span class="task-status badge bg-${getStatusColor(task.status)}">${task.status}</span>
                    </div>
                    <div class="progress progress-container">
                        <div class="progress-bar" style="width: ${task.progress}%">${task.progress.toFixed(1)}%</div>
                    </div>
                    <p class="task-message card-text"><small>${task.message}</small></p>
                </div>
            </div>
        `).join('');
        
        container.innerHTML = html;
    }
    
    function updateActiveTasksCount(tasks) {
        const activeTasks = tasks.filter(task => task.status === 'running' || task.status === 'pending');
        document.getElementById('active-tasks').textContent = activeTasks.length;
    }
    
    // Initial load
    document.addEventListener('DOMContentLoaded', function() {
        refreshStatus();
        // Refresh every 30 seconds
        setInterval(refreshTasks, 30000);
    });
</script>
{% endblock %}'''
        
        # Tasks template
        tasks_template = '''{% extends "base.html" %}

{% block title %}Tasks - Universal Project{% endblock %}

{% block content %}
<div class="d-flex justify-content-between flex-wrap flex-md-nowrap align-items-center pt-3 pb-2 mb-3 border-bottom">
    <h1 class="h2">Task Management</h1>
    <div class="btn-toolbar mb-2 mb-md-0">
        <button class="btn btn-primary" onclick="createTestTask()">Create Test Task</button>
    </div>
</div>

<div id="tasks-container">
    <p class="text-muted">Loading tasks...</p>
</div>
{% endblock %}

{% block scripts %}
<script>
    function createTestTask() {
        const operation = prompt('Enter operation name:', 'test');
        if (operation) {
            fetch('/tasks', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    operation: operation,
                    parameters: {}
                })
            })
            .then(response => response.json())
            .then(data => {
                console.log('Task created:', data);
                loadTasks();
            });
        }
    }
    
    function cancelTask(taskId) {
        if (confirm('Cancel task ' + taskId + '?')) {
            fetch('/tasks/' + taskId, {
                method: 'DELETE'
            })
            .then(response => response.json())
            .then(data => {
                console.log('Task cancelled:', data);
                loadTasks();
            });
        }
    }
    
    function loadTasks() {
        fetch('/tasks')
        .then(response => response.json())
        .then(tasks => {
            displayAllTasks(tasks);
        });
    }
    
    function displayAllTasks(tasks) {
        const container = document.getElementById('tasks-container');
        if (tasks.length === 0) {
            container.innerHTML = '<p class="text-muted">No tasks found</p>';
            return;
        }
        
        const html = tasks.map(task => `
            <div id="task-${task.task_id}" class="card mb-3">
                <div class="card-header d-flex justify-content-between align-items-center">
                    <h6 class="mb-0">${task.task_id}</h6>
                    <div>
                        <span class="task-status badge bg-${getStatusColor(task.status)}">${task.status}</span>
                        ${task.status === 'running' || task.status === 'pending' ? 
                          `<button class="btn btn-sm btn-outline-danger ms-2" onclick="cancelTask('${task.task_id}')">Cancel</button>` : ''}
                    </div>
                </div>
                <div class="card-body">
                    <div class="progress progress-container">
                        <div class="progress-bar" style="width: ${task.progress}%">${task.progress.toFixed(1)}%</div>
                    </div>
                    <p class="task-message mt-2"><small>${task.message}</small></p>
                    ${task.start_time ? `<small class="text-muted">Started: ${new Date(task.start_time).toLocaleString()}</small>` : ''}
                    ${task.end_time ? `<br><small class="text-muted">Ended: ${new Date(task.end_time).toLocaleString()}</small>` : ''}
                    ${task.error ? `<div class="alert alert-danger mt-2"><small>${task.error}</small></div>` : ''}
                </div>
            </div>
        `).join('');
        
        container.innerHTML = html;
    }
    
    // Initial load
    document.addEventListener('DOMContentLoaded', loadTasks);
</script>
{% endblock %}'''
        
        # Config template
        config_template = '''{% extends "base.html" %}

{% block title %}Configuration - Universal Project{% endblock %}

{% block content %}
<div class="d-flex justify-content-between flex-wrap flex-md-nowrap align-items-center pt-3 pb-2 mb-3 border-bottom">
    <h1 class="h2">Configuration</h1>
</div>

<div class="row">
    <div class="col-12">
        <div class="card">
            <div class="card-header">
                <h5>Current Configuration</h5>
            </div>
            <div class="card-body">
                <pre class="log-output">{{ config }}</pre>
            </div>
        </div>
    </div>
</div>
{% endblock %}'''
        
        # Logs template
        logs_template = '''{% extends "base.html" %}

{% block title %}Logs - Universal Project{% endblock %}

{% block content %}
<div class="d-flex justify-content-between flex-wrap flex-md-nowrap align-items-center pt-3 pb-2 mb-3 border-bottom">
    <h1 class="h2">Logs & Monitoring</h1>
    <div class="btn-toolbar mb-2 mb-md-0">
        <button class="btn btn-secondary" onclick="clearLogs()">Clear Logs</button>
    </div>
</div>

<div class="row">
    <div class="col-12">
        <div class="card">
            <div class="card-header">
                <h5>Application Logs</h5>
            </div>
            <div class="card-body">
                <div id="log-output" class="log-output">
                    <p class="text-muted">Logs will appear here...</p>
                </div>
            </div>
        </div>
    </div>
</div>
{% endblock %}

{% block scripts %}
<script>
    function clearLogs() {
        document.getElementById('log-output').innerHTML = '<p class="text-muted">Logs cleared...</p>';
    }
    
    // Simulate log updates (in real implementation, this would connect to actual log stream)
    function addLogEntry(level, message) {
        const logOutput = document.getElementById('log-output');
        const timestamp = new Date().toISOString();
        const entry = `<div class="log-entry">[${timestamp}] [${level.toUpperCase()}] ${message}</div>`;
        logOutput.innerHTML += entry;
        logOutput.scrollTop = logOutput.scrollHeight;
    }
    
    // Example log entries
    document.addEventListener('DOMContentLoaded', function() {
        setTimeout(() => addLogEntry('info', 'Application started'), 1000);
        setTimeout(() => addLogEntry('debug', 'Configuration loaded successfully'), 2000);
        setTimeout(() => addLogEntry('info', 'Web interface initialized'), 3000);
    });
</script>
{% endblock %}'''
        
        # Write templates to files
        templates = {
            "base.html": base_template,
            "dashboard.html": dashboard_template,
            "tasks.html": tasks_template,
            "config.html": config_template,
            "logs.html": logs_template
        }
        
        for filename, content in templates.items():
            template_path = self.templates_dir / filename
            if not template_path.exists():
                with open(template_path, 'w', encoding='utf-8') as f:
                    f.write(content)
                self.logger.debug(f"Created template: {filename}")


def setup_web_interface(app: FastAPI, config: Dict[str, Any]) -> WebInterface:
    """Setup web interface on existing FastAPI app."""
    return WebInterface(app, config)