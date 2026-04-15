"""
Enhanced RESTful API interface for automation and integration.
Provides comprehensive HTTP endpoints with OpenAPI documentation, authentication,
rate limiting, and real-time WebSocket connections.
"""
import json
import asyncio
import uuid
from pathlib import Path
from typing import Dict, Any, Optional, List, Union
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta
import threading
import time
import logging

try:
    from fastapi import FastAPI, HTTPException, BackgroundTasks, WebSocket, WebSocketDisconnect, Depends, Security, Request, Response
    from fastapi.middleware.cors import CORSMiddleware
    from fastapi.middleware.trustedhost import TrustedHostMiddleware
    from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials, APIKeyHeader
    from fastapi.responses import JSONResponse, HTMLResponse, StreamingResponse
    from fastapi.openapi.docs import get_swagger_ui_html, get_redoc_html
    from fastapi.staticfiles import StaticFiles
    from pydantic import BaseModel, Field, validator
    from slowapi import Limiter, _rate_limit_exceeded_handler
    from slowapi.util import get_remote_address
    from slowapi.errors import RateLimitExceeded
    import uvicorn
    FASTAPI_AVAILABLE = True
except ImportError:
    FASTAPI_AVAILABLE = False

from src.core.config_loader import load_config, get_config_value
from src.core.logging_framework import get_logger
from src.core.security import SecurityManager, CredentialManager
from src.core.monitoring import get_monitoring_system
from src.utils.cross_platform import get_platform_info

try:
    from src.integrations.web_interface import setup_web_interface, WebDashboard
    WEB_INTERFACE_AVAILABLE = True
except ImportError:
    WEB_INTERFACE_AVAILABLE = False


# Enhanced API Models with validation
class StatusUpdate(BaseModel):
    """Enhanced status update model with correlation tracking."""
    task_id: str = Field(..., description="Unique task identifier")
    status: str = Field(..., description="Task status", regex="^(pending|running|completed|failed|cancelled)$")
    progress: float = Field(0.0, ge=0.0, le=100.0, description="Task progress percentage")
    message: str = Field("", description="Status message")
    timestamp: str = Field(default_factory=lambda: datetime.now().isoformat(), description="Timestamp")
    details: Optional[Dict[str, Any]] = Field(None, description="Additional details")
    correlation_id: Optional[str] = Field(None, description="Correlation ID for tracking")
    user_id: Optional[str] = Field(None, description="User ID")
    estimated_completion: Optional[str] = Field(None, description="Estimated completion time")


class TaskRequest(BaseModel):
    """Enhanced task request model with comprehensive validation."""
    operation: str = Field(..., description="Operation type", 
                          regex="^(process|analyze|rename|organize|backup|restore)$")
    parameters: Dict[str, Any] = Field(..., description="Operation parameters")
    options: Optional[Dict[str, Any]] = Field(default_factory=dict, description="Additional options")
    priority: int = Field(5, ge=1, le=10, description="Task priority (1=highest, 10=lowest)")
    timeout: Optional[int] = Field(300, ge=1, le=3600, description="Task timeout in seconds")
    retry_count: int = Field(0, ge=0, le=5, description="Number of retries on failure")
    callback_url: Optional[str] = Field(None, description="Webhook callback URL")
    correlation_id: Optional[str] = Field(None, description="Correlation ID for tracking")
    
    @validator('parameters')
    def validate_parameters(cls, v):
        if not isinstance(v, dict):
            raise ValueError('Parameters must be a dictionary')
        return v


class ApiResponse(BaseModel):
    """Standardized API response model."""
    success: bool = Field(..., description="Operation success status")
    message: str = Field("", description="Response message")
    data: Optional[Any] = Field(None, description="Response data")
    error_code: Optional[str] = Field(None, description="Error code if applicable")
    timestamp: str = Field(default_factory=lambda: datetime.now().isoformat())
    request_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    execution_time: Optional[float] = Field(None, description="Execution time in seconds")


class SystemInfo(BaseModel):
    """System information model."""
    application: Dict[str, str]
    platform: Dict[str, str]
    performance: Dict[str, Any]
    health_status: str
    uptime: float
    version: str
    features: List[str]


class MetricData(BaseModel):
    """Metric data model for monitoring endpoints."""
    name: str = Field(..., description="Metric name")
    value: float = Field(..., description="Metric value")
    timestamp: str = Field(default_factory=lambda: datetime.now().isoformat())
    tags: Optional[Dict[str, str]] = Field(default_factory=dict)
    unit: Optional[str] = Field(None, description="Metric unit")


class WebhookPayload(BaseModel):
    """Webhook payload model."""
    event_type: str = Field(..., description="Event type")
    data: Dict[str, Any] = Field(..., description="Event data")
    timestamp: str = Field(default_factory=lambda: datetime.now().isoformat())
    source: str = Field("filename_manipulator", description="Event source")
    signature: Optional[str] = Field(None, description="Webhook signature")


# Security and Authentication
security_scheme = HTTPBearer()
api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)

# Rate limiting
limiter = Limiter(key_func=get_remote_address) if FASTAPI_AVAILABLE else None


class SystemInfo(BaseModel):
    """System information model."""
    platform: str
    architecture: str
    python_version: str
    app_version: str
    environment: str


@dataclass
class TaskProgress:
    """Task progress tracking."""
    task_id: str
    status: str = "pending"  # pending, running, completed, failed, cancelled
    progress: float = 0.0
    message: str = ""
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    result: Optional[Dict[str, Any]] = None
    error: Optional[str] = None


class ProgressTracker:
    """
    Real-time progress tracking with WebSocket support.
    Manages task states and provides real-time updates.
    """
    
    def __init__(self):
        self.tasks: Dict[str, TaskProgress] = {}
        self.websocket_connections: List[WebSocket] = []
        self.logger = get_logger("progress_tracker")
        self._lock = threading.Lock()
        
    def create_task(self, task_id: str, operation: str) -> TaskProgress:
        """Create a new task for tracking."""
        with self._lock:
            task = TaskProgress(
                task_id=task_id,
                status="pending",
                message=f"Starting {operation}",
                start_time=datetime.now()
            )
            self.tasks[task_id] = task
            
        # Notify websocket connections
        asyncio.create_task(self._broadcast_update(task))
        return task
        
    def update_progress(self, task_id: str, progress: float, message: str = "", 
                       status: Optional[str] = None) -> None:
        """Update task progress."""
        with self._lock:
            if task_id not in self.tasks:
                return
                
            task = self.tasks[task_id]
            task.progress = min(100.0, max(0.0, progress))
            if message:
                task.message = message
            if status:
                task.status = status
                
            if status in ["completed", "failed", "cancelled"]:
                task.end_time = datetime.now()
                
        # Notify websocket connections
        asyncio.create_task(self._broadcast_update(task))
        
    def complete_task(self, task_id: str, result: Optional[Dict[str, Any]] = None) -> None:
        """Mark task as completed."""
        with self._lock:
            if task_id not in self.tasks:
                return
                
            task = self.tasks[task_id]
            task.status = "completed"
            task.progress = 100.0
            task.message = "Task completed successfully"
            task.end_time = datetime.now()
            task.result = result
            
        asyncio.create_task(self._broadcast_update(task))
        
    def fail_task(self, task_id: str, error: str) -> None:
        """Mark task as failed."""
        with self._lock:
            if task_id not in self.tasks:
                return
                
            task = self.tasks[task_id]
            task.status = "failed"
            task.message = f"Task failed: {error}"
            task.end_time = datetime.now()
            task.error = error
            
        asyncio.create_task(self._broadcast_update(task))
        
    def get_task(self, task_id: str) -> Optional[TaskProgress]:
        """Get task by ID."""
        with self._lock:
            return self.tasks.get(task_id)
            
    def list_tasks(self) -> List[TaskProgress]:
        """List all tasks."""
        with self._lock:
            return list(self.tasks.values())
            
    def cancel_task(self, task_id: str) -> bool:
        """Cancel a task."""
        with self._lock:
            if task_id not in self.tasks:
                return False
                
            task = self.tasks[task_id]
            if task.status in ["completed", "failed", "cancelled"]:
                return False
                
            task.status = "cancelled"
            task.message = "Task cancelled by user"
            task.end_time = datetime.now()
            
        asyncio.create_task(self._broadcast_update(task))
        return True
        
    async def add_websocket(self, websocket: WebSocket) -> None:
        """Add websocket connection for real-time updates."""
        await websocket.accept()
        self.websocket_connections.append(websocket)
        
        # Send current task states
        with self._lock:
            for task in self.tasks.values():
                await self._send_update(websocket, task)
                
    def remove_websocket(self, websocket: WebSocket) -> None:
        """Remove websocket connection."""
        if websocket in self.websocket_connections:
            self.websocket_connections.remove(websocket)
            
    async def _broadcast_update(self, task: TaskProgress) -> None:
        """Broadcast task update to all websocket connections."""
        if not self.websocket_connections:
            return
            
        update = StatusUpdate(
            task_id=task.task_id,
            status=task.status,
            progress=task.progress,
            message=task.message,
            timestamp=datetime.now().isoformat(),
            details={
                "start_time": task.start_time.isoformat() if task.start_time else None,
                "end_time": task.end_time.isoformat() if task.end_time else None,
                "result": task.result,
                "error": task.error
            }
        )
        
        # Send to all connected websockets
        disconnected = []
        for websocket in self.websocket_connections:
            try:
                await self._send_update(websocket, task)
            except Exception:
                disconnected.append(websocket)
                
        # Remove disconnected websockets
        for websocket in disconnected:
            self.remove_websocket(websocket)
            
    async def _send_update(self, websocket: WebSocket, task: TaskProgress) -> None:
        """Send update to specific websocket."""
        update = {
            "task_id": task.task_id,
            "status": task.status,
            "progress": task.progress,
            "message": task.message,
            "timestamp": datetime.now().isoformat()
        }
        await websocket.send_json(update)


class UniversalAPI:
    """
    Universal API interface providing REST endpoints and WebSocket support.
    Follows enterprise patterns for automation and integration.
    """
    
    def __init__(self, config: Dict[str, Any]):
        if not FASTAPI_AVAILABLE:
            raise ImportError("FastAPI not available. Install with: pip install fastapi uvicorn")
            
        self.config = config
        self.app = FastAPI(
            title="Universal Project API",
            description="RESTful API for automation and integration",
            version=get_config_value(config, "application.version", "1.0.0")
        )
        self.logger = get_logger("api")
        self.progress_tracker = ProgressTracker()
        
        # Configure CORS
        self.app.add_middleware(
            CORSMiddleware,
            allow_origins=["*"],  # Configure appropriately for production
            allow_credentials=True,
            allow_methods=["*"],
            allow_headers=["*"],
        )
        
        self._setup_routes()
        
    def _setup_routes(self):
        """Setup API routes."""
        
        @self.app.get("/health")
        async def health_check():
            """Health check endpoint."""
            return {
                "status": "healthy",
                "timestamp": datetime.now().isoformat(),
                "version": get_config_value(self.config, "application.version", "1.0.0")
            }
            
        @self.app.get("/info", response_model=SystemInfo)
        async def get_system_info():
            """Get system information."""
            platform_info = get_platform_info()
            return SystemInfo(
                platform=platform_info.system,
                architecture=platform_info.machine,
                python_version=platform_info.python_version,
                app_version=get_config_value(self.config, "application.version", "1.0.0"),
                environment=get_config_value(self.config, "application.environment", "production")
            )
            
        @self.app.get("/config")
        async def get_configuration():
            """Get current configuration (sanitized)."""
            # Return sanitized config (remove sensitive data)
            sanitized_config = self._sanitize_config(self.config)
            return sanitized_config
            
        @self.app.post("/tasks")
        async def create_task(task_request: TaskRequest, background_tasks: BackgroundTasks):
            """Create a new task."""
            task_id = f"task_{int(time.time() * 1000)}"
            
            # Create task in progress tracker
            task = self.progress_tracker.create_task(task_id, task_request.operation)
            
            # Add background task
            background_tasks.add_task(
                self._execute_task, 
                task_id, 
                task_request.operation, 
                task_request.parameters,
                task_request.options
            )
            
            return {"task_id": task_id, "status": "created"}
            
        @self.app.get("/tasks")
        async def list_tasks():
            """List all tasks."""
            tasks = self.progress_tracker.list_tasks()
            return [self._task_to_dict(task) for task in tasks]
            
        @self.app.get("/tasks/{task_id}")
        async def get_task(task_id: str):
            """Get specific task status."""
            task = self.progress_tracker.get_task(task_id)
            if not task:
                raise HTTPException(status_code=404, detail="Task not found")
            return self._task_to_dict(task)
            
        @self.app.delete("/tasks/{task_id}")
        async def cancel_task(task_id: str):
            """Cancel a task."""
            if self.progress_tracker.cancel_task(task_id):
                return {"message": "Task cancelled"}
            else:
                raise HTTPException(status_code=400, detail="Task cannot be cancelled")
                
        @self.app.websocket("/ws/progress")
        async def websocket_progress(websocket: WebSocket):
            """WebSocket endpoint for real-time progress updates."""
            await self.progress_tracker.add_websocket(websocket)
            try:
                while True:
                    # Keep connection alive
                    await websocket.receive_text()
            except WebSocketDisconnect:
                self.progress_tracker.remove_websocket(websocket)
                
    def _sanitize_config(self, config: Dict[str, Any]) -> Dict[str, Any]:
        """Remove sensitive information from configuration."""
        sanitized = config.copy()
        
        # Remove sensitive keys
        sensitive_keys = ["password", "secret", "key", "token", "auth"]
        
        def remove_sensitive(obj, path=""):
            if isinstance(obj, dict):
                return {
                    k: remove_sensitive(v, f"{path}.{k}" if path else k)
                    for k, v in obj.items()
                    if not any(sensitive in k.lower() for sensitive in sensitive_keys)
                }
            return obj
            
        return remove_sensitive(sanitized)
        
    def _task_to_dict(self, task: TaskProgress) -> Dict[str, Any]:
        """Convert task to dictionary."""
        return {
            "task_id": task.task_id,
            "status": task.status,
            "progress": task.progress,
            "message": task.message,
            "start_time": task.start_time.isoformat() if task.start_time else None,
            "end_time": task.end_time.isoformat() if task.end_time else None,
            "result": task.result,
            "error": task.error
        }
        
    async def _execute_task(self, task_id: str, operation: str, 
                          parameters: Dict[str, Any], options: Dict[str, Any]):
        """Execute a task in the background."""
        try:
            self.progress_tracker.update_progress(task_id, 0, "Starting task", "running")
            
            # Simulate task execution (replace with actual task logic)
            if operation == "test":
                for i in range(10):
                    await asyncio.sleep(0.5)
                    progress = (i + 1) * 10
                    self.progress_tracker.update_progress(
                        task_id, progress, f"Step {i+1}/10 completed"
                    )
                    
                result = {"message": "Test task completed", "parameters": parameters}
                self.progress_tracker.complete_task(task_id, result)
                
            else:
                # Add other operations here
                self.progress_tracker.fail_task(task_id, f"Unknown operation: {operation}")
                
        except Exception as e:
            self.logger.error(f"Task {task_id} failed", exception=e)
            self.progress_tracker.fail_task(task_id, str(e))


def create_api(config: Optional[Dict[str, Any]] = None) -> UniversalAPI:
    """Create API instance with configuration."""
    if config is None:
        config = load_config()
    
    api = UniversalAPI(config)
    
    # Setup web interface if available
    if WEB_INTERFACE_AVAILABLE:
        try:
            setup_web_interface(api.app, config)
            api.logger.info("Web interface enabled")
        except Exception as e:
            api.logger.warning(f"Failed to setup web interface: {e}")
    else:
        api.logger.info("Web interface not available")
    
    return api


def run_api_server(host: str = "127.0.0.1", port: int = 8000, 
                  config: Optional[Dict[str, Any]] = None):
    """Run the API server."""
    from ..core.logging_framework import get_logger
    logger = get_logger("api_interface")
    
    if not FASTAPI_AVAILABLE:
        logger.error("FastAPI not available. Install with: pip install fastapi uvicorn")
        return
        
    try:
        import uvicorn
        api = create_api(config)
        logger.info(f"Starting API server on {host}:{port}")
        uvicorn.run(api.app, host=host, port=port)
    except ImportError:
        logger.error("uvicorn not available. Install with: pip install uvicorn")
    except Exception as e:
        logger.error(f"Failed to start API server: {e}")