"""
Comprehensive logging and error handling framework.
Provides categorized error collection, actionable messages, and structured logging.
"""
import logging
import logging.handlers
import sys
import traceback
import json
from enum import Enum
from pathlib import Path
from typing import Dict, Any, List, Optional, Union
from dataclasses import dataclass, field, asdict
from datetime import datetime
import threading


class ErrorSeverity(Enum):
    """Error severity levels with user impact classification."""
    INFORMATIONAL = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


class ErrorCategory(Enum):
    """Error categories for better organization and handling."""
    CONFIGURATION = "configuration"
    NETWORK = "network"
    FILE_SYSTEM = "file_system"
    PERMISSION = "permission"
    VALIDATION = "validation"
    EXTERNAL_DEPENDENCY = "external_dependency"
    USER_INPUT = "user_input"
    SYSTEM = "system"
    UNKNOWN = "unknown"


@dataclass
class ErrorInfo:
    """Structured error information with context and suggestions."""
    message: str
    severity: ErrorSeverity
    category: ErrorCategory
    timestamp: datetime = field(default_factory=datetime.now)
    exception_type: Optional[str] = None
    traceback_info: Optional[str] = None
    context: Dict[str, Any] = field(default_factory=dict)
    suggestions: List[str] = field(default_factory=list)
    recoverable: bool = True
    user_action_required: bool = False
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization."""
        data = asdict(self)
        data['timestamp'] = self.timestamp.isoformat()
        data['severity'] = self.severity.value
        data['category'] = self.category.value
        return data


class ErrorCollector:
    """
    Centralized error collection and management system.
    Categorizes errors and provides continuation strategies.
    """
    
    def __init__(self):
        self.errors: List[ErrorInfo] = []
        self.warnings: List[ErrorInfo] = []
        self._lock = threading.Lock()
        
    def add_error(self, 
                  message: str,
                  severity: ErrorSeverity = ErrorSeverity.ERROR,
                  category: ErrorCategory = ErrorCategory.UNKNOWN,
                  exception: Optional[Exception] = None,
                  context: Optional[Dict[str, Any]] = None,
                  suggestions: Optional[List[str]] = None,
                  recoverable: bool = True,
                  user_action_required: bool = False) -> ErrorInfo:
        """Add an error to the collection with full context."""
        
        error_info = ErrorInfo(
            message=message,
            severity=severity,
            category=category,
            exception_type=type(exception).__name__ if exception else None,
            traceback_info=traceback.format_exc() if exception else None,
            context=context or {},
            suggestions=suggestions or [],
            recoverable=recoverable,
            user_action_required=user_action_required
        )
        
        with self._lock:
            if severity in [ErrorSeverity.INFORMATIONAL, ErrorSeverity.WARNING]:
                self.warnings.append(error_info)
            else:
                self.errors.append(error_info)
                
        return error_info
        
    def has_critical_errors(self) -> bool:
        """Check if any critical errors were collected."""
        with self._lock:
            return any(error.severity == ErrorSeverity.CRITICAL for error in self.errors)
            
    def has_blocking_errors(self) -> bool:
        """Check if any non-recoverable errors were collected."""
        with self._lock:
            return any(not error.recoverable for error in self.errors)
            
    def get_errors_by_category(self, category: ErrorCategory) -> List[ErrorInfo]:
        """Get all errors of a specific category."""
        with self._lock:
            return [error for error in self.errors + self.warnings 
                   if error.category == category]
                   
    def get_user_action_required(self) -> List[ErrorInfo]:
        """Get errors that require user action."""
        with self._lock:
            return [error for error in self.errors + self.warnings 
                   if error.user_action_required]
                   
    def clear(self) -> None:
        """Clear all collected errors."""
        with self._lock:
            self.errors.clear()
            self.warnings.clear()
            
    def get_summary(self) -> Dict[str, Any]:
        """Get a summary of all collected errors."""
        with self._lock:
            return {
                "total_errors": len(self.errors),
                "total_warnings": len(self.warnings),
                "critical_errors": len([e for e in self.errors if e.severity == ErrorSeverity.CRITICAL]),
                "recoverable_errors": len([e for e in self.errors if e.recoverable]),
                "user_action_required": len(self.get_user_action_required()),
                "categories": {
                    category.value: len(self.get_errors_by_category(category))
                    for category in ErrorCategory
                }
            }
            
    def to_json(self) -> str:
        """Export all errors to JSON format."""
        with self._lock:
            data = {
                "errors": [error.to_dict() for error in self.errors],
                "warnings": [warning.to_dict() for warning in self.warnings],
                "summary": self.get_summary()
            }
            return json.dumps(data, indent=2)


class StructuredLogger:
    """
    Enhanced logging system with structured output and error integration.
    """
    
    def __init__(self, name: str, config: Optional[Dict[str, Any]] = None):
        self.name = name
        self.config = config or {}
        self.error_collector = ErrorCollector()
        self._logger = None
        self._setup_logger()
        
    def _setup_logger(self) -> None:
        """Setup logger with configuration."""
        self._logger = logging.getLogger(self.name)
        
        # Clear any existing handlers
        self._logger.handlers.clear()
        
        # Get configuration
        log_level = self.config.get('level', 'INFO')
        log_format = self.config.get('format', 
                                   '%(asctime)s [%(levelname)s] %(name)s: %(message)s')
        log_file = self.config.get('file')
        
        # Set level
        self._logger.setLevel(getattr(logging, log_level.upper()))
        
        # Create formatter
        formatter = logging.Formatter(log_format)
        
        # Console handler
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setFormatter(formatter)
        self._logger.addHandler(console_handler)
        
        # File handler (if specified)
        if log_file:
            try:
                log_path = Path(log_file)
                log_path.parent.mkdir(parents=True, exist_ok=True)
                
                file_handler = logging.handlers.RotatingFileHandler(
                    log_file, maxBytes=10*1024*1024, backupCount=5
                )
                file_handler.setFormatter(formatter)
                self._logger.addHandler(file_handler)
            except Exception as e:
                self._logger.warning(f"Failed to setup file logging: {e}")
                
    def debug(self, message: str, **kwargs) -> None:
        """Log debug message."""
        self._logger.debug(self._format_message(message, kwargs))
        
    def info(self, message: str, **kwargs) -> None:
        """Log info message."""
        self._logger.info(self._format_message(message, kwargs))
        
    def warning(self, message: str, 
                category: ErrorCategory = ErrorCategory.UNKNOWN,
                suggestions: Optional[List[str]] = None,
                **kwargs) -> ErrorInfo:
        """Log warning and add to error collector."""
        formatted_message = self._format_message(message, kwargs)
        self._logger.warning(formatted_message)
        
        return self.error_collector.add_error(
            message=formatted_message,
            severity=ErrorSeverity.WARNING,
            category=category,
            suggestions=suggestions or [],
            context=kwargs
        )
        
    def error(self, message: str,
              category: ErrorCategory = ErrorCategory.UNKNOWN,
              exception: Optional[Exception] = None,
              suggestions: Optional[List[str]] = None,
              recoverable: bool = True,
              **kwargs) -> ErrorInfo:
        """Log error and add to error collector."""
        formatted_message = self._format_message(message, kwargs)
        self._logger.error(formatted_message)
        
        if exception:
            self._logger.debug("Exception details:", exc_info=exception)
            
        return self.error_collector.add_error(
            message=formatted_message,
            severity=ErrorSeverity.ERROR,
            category=category,
            exception=exception,
            suggestions=suggestions or [],
            recoverable=recoverable,
            context=kwargs
        )
        
    def critical(self, message: str,
                 category: ErrorCategory = ErrorCategory.UNKNOWN,
                 exception: Optional[Exception] = None,
                 suggestions: Optional[List[str]] = None,
                 **kwargs) -> ErrorInfo:
        """Log critical error and add to error collector."""
        formatted_message = self._format_message(message, kwargs)
        self._logger.critical(formatted_message)
        
        if exception:
            self._logger.debug("Exception details:", exc_info=exception)
            
        return self.error_collector.add_error(
            message=formatted_message,
            severity=ErrorSeverity.CRITICAL,
            category=category,
            exception=exception,
            suggestions=suggestions or [],
            recoverable=False,
            context=kwargs
        )
        
    def _format_message(self, message: str, context: Dict[str, Any]) -> str:
        """Format message with context."""
        if not context:
            return message
            
        # Filter out None values and format context
        clean_context = {k: v for k, v in context.items() if v is not None}
        if clean_context:
            context_str = ", ".join(f"{k}={v}" for k, v in clean_context.items())
            return f"{message} [{context_str}]"
        return message
        
    def get_error_summary(self) -> Dict[str, Any]:
        """Get summary of all collected errors."""
        return self.error_collector.get_summary()
        
    def has_errors(self) -> bool:
        """Check if any errors were collected."""
        return len(self.error_collector.errors) > 0
        
    def has_critical_errors(self) -> bool:
        """Check if any critical errors were collected."""
        return self.error_collector.has_critical_errors()
        
    def export_errors(self) -> str:
        """Export all errors to JSON format."""
        return self.error_collector.to_json()


class LoggerFactory:
    """Factory for creating configured loggers."""
    
    _loggers: Dict[str, StructuredLogger] = {}
    _default_config: Dict[str, Any] = {}
    
    @classmethod
    def configure(cls, config: Dict[str, Any]) -> None:
        """Configure default logging settings."""
        cls._default_config = config
        
        # Reconfigure existing loggers
        for logger in cls._loggers.values():
            logger.config.update(config)
            logger._setup_logger()
            
    @classmethod
    def get_logger(cls, name: str, config: Optional[Dict[str, Any]] = None) -> StructuredLogger:
        """Get or create a logger with the given name."""
        if name not in cls._loggers:
            effective_config = cls._default_config.copy()
            if config:
                effective_config.update(config)
            cls._loggers[name] = StructuredLogger(name, effective_config)
        return cls._loggers[name]
        
    @classmethod
    def get_all_loggers(cls) -> Dict[str, StructuredLogger]:
        """Get all created loggers."""
        return cls._loggers.copy()


# Convenience functions
def get_logger(name: str, config: Optional[Dict[str, Any]] = None) -> StructuredLogger:
    """Get a configured logger instance."""
    return LoggerFactory.get_logger(name, config)


def configure_logging(config: Dict[str, Any]) -> None:
    """Configure global logging settings."""
    LoggerFactory.configure(config)


def setup_logging_from_config(app_config: Dict[str, Any]) -> StructuredLogger:
    """Setup logging from application configuration."""
    logging_config = app_config.get('logging', {})
    configure_logging(logging_config)
    
    app_name = app_config.get('application', {}).get('name', 'app')
    return get_logger(app_name)