"""
Unit tests for configuration management system.
Tests YAML loading, environment variable substitution, and validation.
"""
import pytest
import tempfile
from pathlib import Path
from unittest.mock import patch, mock_open
import yaml

from src.core.config_loader import ConfigurationManager, ConfigurationError, load_config


class TestConfigurationManager:
    """Test cases for ConfigurationManager class."""
    
    def setup_method(self):
        """Setup test fixtures."""
        self.temp_dir = Path(tempfile.mkdtemp())
        self.config_dir = self.temp_dir / "config"
        self.config_dir.mkdir()
        
        # Create test configuration files
        self.default_config = {
            "application": {"name": "test", "version": "1.0.0"},
            "logging": {"level": "INFO"},
            "network": {"timeout": "${TIMEOUT:30}"}
        }
        
        with open(self.config_dir / "default.yaml", "w") as f:
            yaml.dump(self.default_config, f)
            
        self.config_manager = ConfigurationManager(self.temp_dir)
        
    def test_load_default_configuration(self):
        """Test loading default configuration."""
        config = self.config_manager.load_configuration()
        
        assert config["application"]["name"] == "test"
        assert config["application"]["version"] == "1.0.0"
        assert config["logging"]["level"] == "INFO"
        
    def test_environment_variable_substitution(self):
        """Test environment variable substitution."""
        with patch.dict('os.environ', {'TIMEOUT': '60'}):
            config = self.config_manager.load_configuration()
            assert config["network"]["timeout"] == "60"
            
    def test_environment_variable_default(self):
        """Test environment variable default values."""
        config = self.config_manager.load_configuration()
        assert config["network"]["timeout"] == "30"  # Default value
        
    def test_configuration_merging(self):
        """Test configuration hierarchy and merging."""
        # Create production config
        prod_config = {
            "logging": {"level": "WARNING"},
            "network": {"timeout": "45"}
        }
        with open(self.config_dir / "production.yaml", "w") as f:
            yaml.dump(prod_config, f)
            
        config = self.config_manager.load_configuration("production")
        
        # Should merge with defaults
        assert config["application"]["name"] == "test"  # From default
        assert config["logging"]["level"] == "WARNING"  # From production
        
    def test_cli_overrides(self):
        """Test CLI configuration overrides."""
        overrides = {
            "logging": {"level": "DEBUG"},
            "new_setting": {"value": "test"}
        }
        
        config = self.config_manager.load_configuration(cli_overrides=overrides)
        
        assert config["logging"]["level"] == "DEBUG"
        assert config["new_setting"]["value"] == "test"
        
    def test_configuration_validation_missing_required(self):
        """Test validation with missing required sections."""
        # Create invalid config without required sections
        invalid_config = {"other": {"setting": "value"}}
        with open(self.config_dir / "invalid.yaml", "w") as f:
            yaml.dump(invalid_config, f)
            
        with pytest.raises(ConfigurationError) as exc_info:
            config_manager = ConfigurationManager(self.temp_dir)
            config_manager._load_config_file("invalid.yaml")
            config_manager._validate_configuration(invalid_config)
            
    def test_get_config_value(self):
        """Test getting configuration values with dot notation."""
        config = self.config_manager.load_configuration()
        
        # Test nested access
        assert self.config_manager.get_config_value(config, "application.name") == "test"
        assert self.config_manager.get_config_value(config, "logging.level") == "INFO"
        
        # Test default value
        assert self.config_manager.get_config_value(config, "missing.key", "default") == "default"
        
        # Test missing key without default
        with pytest.raises(ConfigurationError):
            self.config_manager.get_config_value(config, "missing.key")


class TestConfigurationLoader:
    """Test cases for module-level configuration loading functions."""
    
    def test_load_config_function(self):
        """Test the convenience load_config function."""
        with patch('src.core.config_loader.config_manager') as mock_manager:
            mock_manager.load_configuration.return_value = {"test": "config"}
            
            result = load_config("test", Path("config.yaml"), {"override": True})
            
            mock_manager.load_configuration.assert_called_once_with(
                "test", Path("config.yaml"), {"override": True}
            )
            assert result == {"test": "config"}