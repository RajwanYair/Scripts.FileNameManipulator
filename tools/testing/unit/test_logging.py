"""
Comprehensive tests for the logging framework.
Tests logging configuration, handlers, and formatting.
"""

import logging
import sys
import tempfile
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent / "src"))

from src.core.logging_framework import (
    ErrorCategory,
    ErrorCollector,
    ErrorInfo,
    ErrorSeverity,
    StructuredLogger,
    configure_logging,
    get_logger,
    setup_logging_from_config,
)


class TestLoggingFramework:
    """Test suite for logging framework."""

    def test_get_logger_default(self):
        """Test getting logger with defaults."""
        logger = get_logger("test")

        assert logger is not None
        assert isinstance(logger, StructuredLogger)
        assert logger.name == "test"

    def test_get_logger_with_config(self):
        """Test getting logger with configuration."""
        config = {"logging": {"level": "DEBUG", "log_to_console": True}}
        logger = get_logger("test_configured", config)

        assert logger is not None
        assert isinstance(logger, StructuredLogger)

    def test_logger_log_methods(self):
        """Test various logging methods."""
        logger = get_logger("test_methods")

        # Should not raise exceptions
        logger.debug("Debug message")
        logger.info("Info message")
        logger.warning("Warning message")
        logger.error("Error message")
        logger.critical("Critical message")

    def test_configure_logging(self):
        """Test configuring logging."""
        config = {"logging": {"level": "INFO", "log_to_console": True, "log_to_file": False}}

        # Should not raise exception
        configure_logging(config)

    def test_setup_from_config(self):
        """Test setup logging from configuration."""
        config = {"logging": {"level": "INFO", "log_to_console": True}}

        logger = setup_logging_from_config(config)

        assert logger is not None
        assert isinstance(logger, StructuredLogger)

    def test_multiple_loggers(self):
        """Test creating multiple loggers."""
        logger1 = get_logger("module1")
        logger2 = get_logger("module2")

        assert logger1.name != logger2.name


class TestErrorInfo:
    """Test ErrorInfo dataclass."""

    def test_initialization(self):
        """Test ErrorInfo initialization."""
        error = ErrorInfo(
            message="Test error", severity=ErrorSeverity.ERROR, category=ErrorCategory.SYSTEM
        )

        assert error.message == "Test error"
        assert error.severity == ErrorSeverity.ERROR
        assert error.category == ErrorCategory.SYSTEM
        assert error.recoverable is True

    def test_with_suggestions(self):
        """Test ErrorInfo with suggestions."""
        error = ErrorInfo(
            message="Config error",
            severity=ErrorSeverity.WARNING,
            category=ErrorCategory.CONFIGURATION,
            suggestions=["Check config file", "Verify syntax"],
        )

        assert len(error.suggestions) == 2


class TestErrorCollector:
    """Test ErrorCollector class."""

    def test_initialization(self):
        """Test ErrorCollector initialization."""
        collector = ErrorCollector()

        assert collector is not None
        assert len(collector.errors) == 0

    def test_add_error(self):
        """Test adding errors."""
        collector = ErrorCollector()

        collector.add_error(
            "Test error", severity=ErrorSeverity.ERROR, category=ErrorCategory.SYSTEM
        )

        assert len(collector.errors) > 0

    def test_has_errors(self):
        """Test checking if errors exist."""
        collector = ErrorCollector()

        assert len(collector.errors) == 0

        collector.add_error("Error", ErrorSeverity.ERROR, ErrorCategory.SYSTEM)

        assert len(collector.errors) > 0

    def test_get_errors_by_category(self):
        """Test filtering errors by category."""
        collector = ErrorCollector()

        collector.add_error("System Error", ErrorSeverity.ERROR, ErrorCategory.SYSTEM)
        collector.add_error("Config Error", ErrorSeverity.ERROR, ErrorCategory.CONFIGURATION)
        collector.add_error("Another System Error", ErrorSeverity.ERROR, ErrorCategory.SYSTEM)

        system_errors = collector.get_errors_by_category(ErrorCategory.SYSTEM)
        assert len(system_errors) >= 2


class TestLoggingEdgeCases:
    """Test edge cases and error handling."""

    def test_logging_unicode(self):
        """Test logging unicode messages."""
        logger = get_logger("test_unicode")

        # Should not raise exceptions
        logger.info("Unicode: 你好世界 🌍")
        logger.info("Emoji: 🎉 🚀 ✨")

    def test_log_exception(self):
        """Test logging exceptions."""
        logger = get_logger("test_exception")

        try:
            raise ValueError("Test exception")
        except ValueError:
            # StructuredLogger uses error() for exceptions
            logger.error("Caught an exception", exc_info=True)

        # Should not raise exception

    def test_concurrent_logging(self):
        """Test logging from multiple threads."""
        from concurrent.futures import ThreadPoolExecutor

        def log_messages(thread_id):
            logger = get_logger(f"thread_{thread_id}")
            for i in range(10):
                logger.info(f"Thread {thread_id} message {i}")

        with ThreadPoolExecutor(max_workers=5) as executor:
            list(executor.map(log_messages, range(5)))

        # Should not raise exceptions

    def test_structured_data_logging(self):
        """Test logging structured data."""
        logger = get_logger("test_structured")

        data = {"user_id": 123, "action": "test", "timestamp": "2024-01-01T00:00:00"}

        # Should not raise exception
        logger.info("Structured log", extra=data)
