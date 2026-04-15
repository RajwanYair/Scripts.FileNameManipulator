"""
Test configuration and utilities.
Provides common test fixtures and utilities for all test types.
"""
import pytest
import tempfile
import shutil
from pathlib import Path
from typing import Dict, Any, Generator
import yaml

from src.core.config_loader import ConfigurationManager
from src.core.logging_framework import get_logger
from src.utils.cross_platform import CrossPlatformUtils


@pytest.fixture
def temp_workspace() -> Generator[Path, None, None]:
    """Create a temporary workspace for testing."""
    temp_dir = Path(tempfile.mkdtemp())
    try:
        yield temp_dir
    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)


@pytest.fixture
def test_config() -> Dict[str, Any]:
    """Provide test configuration."""
    return {
        "application": {
            "name": "test-app",
            "version": "0.1.0",
            "environment": "test"
        },
        "logging": {
            "level": "DEBUG",
            "format": "%(asctime)s [%(levelname)s] %(message)s"
        },
        "network": {
            "timeout": 10,
            "max_retries": 1
        },
        "security": {
            "user_space": True,
            "privilege_escalation": "none",
            "audit_enabled": False
        }
    }


@pytest.fixture
def config_files(temp_workspace: Path, test_config: Dict[str, Any]) -> Path:
    """Create test configuration files."""
    config_dir = temp_workspace / "config"
    config_dir.mkdir()
    
    # Create default config
    with open(config_dir / "default.yaml", "w") as f:
        yaml.dump(test_config, f)
        
    # Create test-specific config
    test_specific = test_config.copy()
    test_specific["logging"]["level"] = "INFO"
    
    with open(config_dir / "test.yaml", "w") as f:
        yaml.dump(test_specific, f)
        
    return config_dir


@pytest.fixture
def config_manager(temp_workspace: Path, config_files: Path) -> ConfigurationManager:
    """Provide configured ConfigurationManager."""
    return ConfigurationManager(temp_workspace)


@pytest.fixture
def test_logger():
    """Provide test logger."""
    return get_logger("test", {"level": "DEBUG"})


@pytest.fixture
def cross_platform_utils() -> CrossPlatformUtils:
    """Provide CrossPlatformUtils instance."""
    return CrossPlatformUtils()


class TestHelpers:
    """Helper functions for testing."""
    
    @staticmethod
    def create_test_file(path: Path, content: str = "test content") -> Path:
        """Create a test file with specified content."""
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(content)
        return path
        
    @staticmethod
    def assert_file_exists(path: Path, message: str = "") -> None:
        """Assert that a file exists."""
        assert path.exists(), f"File should exist: {path} {message}"
        
    @staticmethod
    def assert_file_contains(path: Path, content: str) -> None:
        """Assert that a file contains specific content."""
        assert path.exists(), f"File should exist: {path}"
        file_content = path.read_text(encoding="utf-8")
        assert content in file_content, f"File should contain '{content}'"
        
    @staticmethod
    def create_config_file(path: Path, config: Dict[str, Any]) -> Path:
        """Create a YAML configuration file."""
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            yaml.dump(config, f)
        return path