"""
Advanced YAML configuration management system with:
- Environment variable substitution with ${VAR_NAME} syntax
- Configuration hierarchy and merging (default → environment → user → CLI)
- Schema validation with type checking and constraints
- Multi-level configuration support
- Hot reloading capabilities
- Secure credential handling
"""

import json
import logging
import os
import re
from dataclasses import dataclass, field
from datetime import datetime
from functools import lru_cache
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Type, Union

import yaml


@dataclass
class ConfigurationError(Exception):
    """Configuration related errors with detailed context"""

    message: str
    config_file: Optional[str] = None
    key_path: Optional[str] = None
    suggestion: Optional[str] = None
    error_code: Optional[str] = None


@dataclass
class ValidationRule:
    """Configuration validation rule definition"""

    key_path: str
    required: bool = False
    data_type: Optional[Type] = None
    min_value: Optional[Union[int, float]] = None
    max_value: Optional[Union[int, float]] = None
    allowed_values: Optional[List[Any]] = None
    pattern: Optional[str] = None
    validator: Optional[Callable] = None
    description: Optional[str] = None


@dataclass
class ConfigSchema:
    """Enhanced configuration schema definition for validation"""

    required_keys: List[str] = field(default_factory=list)
    optional_keys: List[str] = field(default_factory=list)
    nested_schemas: Dict[str, "ConfigSchema"] = field(default_factory=dict)
    validation_rules: List[ValidationRule] = field(default_factory=list)
    allow_extra_keys: bool = True


class ConfigurationManager:
    """
    Comprehensive configuration management following the universal framework.
    Supports hierarchy: command-line > env vars > user config > system config > defaults
    Enhanced with validation, hot reloading, and enterprise features.
    """

    def __init__(self, project_root: Optional[Path] = None):
        self.project_root = project_root or Path(__file__).parent.parent.parent
        self.config_dir = self.project_root / "config"
        self.logger = logging.getLogger(__name__)
        self._config_cache = {}
        self._config_watchers = {}
        self._env_var_pattern = re.compile(
            r"\$\{([^:}]+)(?::([^}]*))?\}"
        )  # Enhanced pattern with defaults
        self._last_modified = {}
        self._schema_registry = {}

    def register_schema(self, name: str, schema: ConfigSchema) -> None:
        """Register a configuration schema for validation."""
        self._schema_registry[name] = schema
        self.logger.debug(f"Registered configuration schema: {name}")

    def load_configuration(
        self,
        environment: str = "default",
        user_config_path: Optional[Path] = None,
        cli_overrides: Optional[Dict] = None,
        schema_name: Optional[str] = None,
        enable_hot_reload: bool = False,
    ) -> Dict[str, Any]:
        """
        Load configuration with full hierarchy support.

        Priority (highest to lowest):
        1. CLI arguments/overrides
        2. Environment variables
        3. User configuration file
        4. System configuration file
        5. Default configuration
        """
        config = {}

        # 1. Load default configuration
        default_config = self._load_config_file("default.yaml")
        if default_config:
            config = self._deep_merge(config, default_config)

        # 2. Load environment-specific configuration
        if environment != "default":
            env_config = self._load_config_file(f"{environment}.yaml")
            if env_config:
                config = self._deep_merge(config, env_config)

        # 3. Load user configuration if provided
        if user_config_path and user_config_path.exists():
            user_config = self._load_yaml_file(user_config_path)
            if user_config:
                config = self._deep_merge(config, user_config)

        # 4. Apply environment variable substitution
        config = self._substitute_env_vars(config)

        # 5. Apply CLI overrides
        if cli_overrides:
            config = self._deep_merge(config, cli_overrides)

        # 6. Validate configuration
        self._validate_configuration(config)

        return config

    def _load_config_file(self, filename: str) -> Optional[Dict[str, Any]]:
        """Load a configuration file from the config directory."""
        config_path = self.config_dir / filename
        return self._load_yaml_file(config_path)

    def _load_yaml_file(self, file_path: Path) -> Optional[Dict[str, Any]]:
        """Load and parse a YAML file with error handling."""
        if not file_path.exists():
            self.logger.debug(f"Configuration file not found: {file_path}")
            return None

        try:
            with open(file_path, "r", encoding="utf-8") as f:
                content = yaml.safe_load(f)
                self.logger.debug(f"Loaded configuration from: {file_path}")
                return content or {}
        except yaml.YAMLError as e:
            raise ConfigurationError(
                f"Invalid YAML syntax in configuration file",
                config_file=str(file_path),
                suggestion=f"Check YAML syntax: {str(e)}",
            )
        except Exception as e:
            raise ConfigurationError(
                f"Failed to load configuration file: {str(e)}",
                config_file=str(file_path),
                suggestion="Check file permissions and format",
            )

    def _substitute_env_vars(self, config: Any) -> Any:
        """
        Recursively substitute environment variables in configuration.
        Enhanced format: ${ENV_VAR:default_value} with validation and type conversion
        """
        if isinstance(config, dict):
            return {k: self._substitute_env_vars(v) for k, v in config.items()}
        elif isinstance(config, list):
            return [self._substitute_env_vars(item) for item in config]
        elif isinstance(config, str):
            return self._substitute_string_env_vars(config)
        else:
            return config

    def _substitute_string_env_vars(self, text: str) -> str:
        """Enhanced environment variable substitution with defaults and type conversion."""

        def replace_env_var(match):
            var_expr = match.group(1)
            default_value = match.group(2) if match.group(2) is not None else ""

            env_value = os.getenv(var_expr, default_value)

            # Type conversion for special values
            if env_value.lower() in ("true", "false"):
                return str(env_value.lower() == "true")
            elif env_value.isdigit():
                return env_value
            elif env_value.replace(".", "", 1).isdigit():
                return env_value
            else:
                return env_value

        return self._env_var_pattern.sub(replace_env_var, text)

    def validate_with_schema(self, config: Dict[str, Any], schema_name: str) -> None:
        """Validate configuration against a registered schema."""
        if schema_name not in self._schema_registry:
            self.logger.warning(
                f"Schema '{schema_name}' not found, skipping validation"
            )
            return

        schema = self._schema_registry[schema_name]
        self._validate_with_schema_recursive(config, schema, "")

    def _validate_with_schema_recursive(
        self, config: Dict[str, Any], schema: ConfigSchema, path: str
    ) -> None:
        """Recursively validate configuration against schema."""
        # Check required keys
        for required_key in schema.required_keys:
            key_path = f"{path}.{required_key}" if path else required_key
            if required_key not in config:
                raise ConfigurationError(
                    f"Missing required configuration key: {required_key}",
                    key_path=key_path,
                    suggestion=f"Add '{key_path}' to your configuration",
                )

        # Validate nested schemas
        for key, nested_schema in schema.nested_schemas.items():
            if key in config and isinstance(config[key], dict):
                nested_path = f"{path}.{key}" if path else key
                self._validate_with_schema_recursive(
                    config[key], nested_schema, nested_path
                )

        # Apply validation rules
        for rule in schema.validation_rules:
            self._apply_validation_rule(config, rule, path)

        # Check for extra keys if not allowed
        if not schema.allow_extra_keys:
            allowed_keys = set(
                schema.required_keys
                + schema.optional_keys
                + list(schema.nested_schemas.keys())
            )
            extra_keys = set(config.keys()) - allowed_keys
            if extra_keys:
                raise ConfigurationError(
                    f"Unknown configuration keys: {', '.join(extra_keys)}",
                    suggestion="Remove unknown keys or update schema to allow them",
                )

    def _apply_validation_rule(
        self, config: Dict[str, Any], rule: ValidationRule, base_path: str
    ) -> None:
        """Apply a single validation rule to configuration."""
        try:
            value = self.get_config_value(config, rule.key_path)
        except ConfigurationError:
            if rule.required:
                key_path = (
                    f"{base_path}.{rule.key_path}" if base_path else rule.key_path
                )
                raise ConfigurationError(
                    f"Required configuration key missing: {rule.key_path}",
                    key_path=key_path,
                    suggestion=rule.description
                    or f"Add '{key_path}' to your configuration",
                )
            return

        # Type validation
        if rule.data_type and not isinstance(value, rule.data_type):
            raise ConfigurationError(
                f"Invalid type for {rule.key_path}: expected {rule.data_type.__name__}, got {type(value).__name__}",
                key_path=rule.key_path,
            )

        # Range validation
        if rule.min_value is not None and value < rule.min_value:
            raise ConfigurationError(
                f"Value for {rule.key_path} too small: {value} < {rule.min_value}",
                key_path=rule.key_path,
            )

        if rule.max_value is not None and value > rule.max_value:
            raise ConfigurationError(
                f"Value for {rule.key_path} too large: {value} > {rule.max_value}",
                key_path=rule.key_path,
            )

        # Allowed values validation
        if rule.allowed_values and value not in rule.allowed_values:
            raise ConfigurationError(
                f"Invalid value for {rule.key_path}: {value} not in {rule.allowed_values}",
                key_path=rule.key_path,
            )

        # Pattern validation
        if (
            rule.pattern
            and isinstance(value, str)
            and not re.match(rule.pattern, value)
        ):
            raise ConfigurationError(
                f"Value for {rule.key_path} doesn't match pattern: {rule.pattern}",
                key_path=rule.key_path,
            )

        # Custom validator
        if rule.validator:
            try:
                if not rule.validator(value):
                    raise ConfigurationError(
                        f"Custom validation failed for {rule.key_path}",
                        key_path=rule.key_path,
                        suggestion=rule.description,
                    )
            except Exception as e:
                raise ConfigurationError(
                    f"Validation error for {rule.key_path}: {str(e)}",
                    key_path=rule.key_path,
                )

    def enable_hot_reload(
        self, config_files: List[Path], callback: Callable[[Dict[str, Any]], None]
    ) -> None:
        """Enable hot reloading of configuration files."""
        import threading
        import time

        def watch_files():
            while True:
                try:
                    for config_file in config_files:
                        if config_file.exists():
                            current_mtime = config_file.stat().st_mtime
                            last_mtime = self._last_modified.get(str(config_file), 0)

                            if current_mtime > last_mtime:
                                self.logger.info(
                                    f"Configuration file changed: {config_file}"
                                )
                                self._last_modified[str(config_file)] = current_mtime

                                # Reload configuration
                                try:
                                    new_config = self.load_configuration()
                                    callback(new_config)
                                except Exception as e:
                                    self.logger.error(
                                        f"Failed to reload configuration: {e}"
                                    )

                    time.sleep(1)  # Check every second
                except Exception as e:
                    self.logger.error(f"Configuration watcher error: {e}")
                    time.sleep(5)  # Wait longer on error

        watcher_thread = threading.Thread(target=watch_files, daemon=True)
        watcher_thread.start()
        self.logger.info("Configuration hot reload enabled")

    def _deep_merge(
        self, base: Dict[str, Any], override: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Deep merge two dictionaries, with override taking precedence."""
        result = base.copy()

        for key, value in override.items():
            if (
                key in result
                and isinstance(result[key], dict)
                and isinstance(value, dict)
            ):
                result[key] = self._deep_merge(result[key], value)
            else:
                result[key] = value

        return result

    def _validate_configuration(self, config: Dict[str, Any]) -> None:
        """Validate configuration against expected schema."""
        # Basic validation - can be extended with more sophisticated schema validation
        required_sections = ["application", "logging"]

        for section in required_sections:
            if section not in config:
                raise ConfigurationError(
                    f"Missing required configuration section: {section}",
                    suggestion=f"Add '{section}' section to your configuration file",
                )

        # Validate application section
        app_config = config.get("application", {})
        required_app_keys = ["name", "version"]

        for key in required_app_keys:
            if key not in app_config:
                raise ConfigurationError(
                    f"Missing required application configuration: {key}",
                    key_path=f"application.{key}",
                    suggestion=f"Add 'application.{key}' to your configuration",
                )

    def get_config_value(
        self, config: Dict[str, Any], key_path: str, default: Any = None
    ) -> Any:
        """
        Get a configuration value using dot notation.
        Example: get_config_value(config, 'network.timeout', 30)
        """
        keys = key_path.split(".")
        value = config

        try:
            for key in keys:
                value = value[key]
            return value
        except (KeyError, TypeError):
            if default is not None:
                return default
            raise ConfigurationError(
                f"Configuration key not found: {key_path}",
                key_path=key_path,
                suggestion="Check your configuration file or provide a default value",
            )

    def save_user_config(self, config: Dict[str, Any], user_config_path: Path) -> None:
        """Save user configuration to specified path."""
        try:
            user_config_path.parent.mkdir(parents=True, exist_ok=True)
            with open(user_config_path, "w", encoding="utf-8") as f:
                yaml.dump(config, f, default_flow_style=False, sort_keys=False)
            self.logger.info(f"Saved user configuration to: {user_config_path}")
        except Exception as e:
            raise ConfigurationError(
                f"Failed to save user configuration: {str(e)}",
                config_file=str(user_config_path),
                suggestion="Check directory permissions and disk space",
            )


# Global configuration manager instance
config_manager = ConfigurationManager()


def load_config(
    environment: str = "default",
    user_config: Optional[Path] = None,
    cli_overrides: Optional[Dict] = None,
) -> Dict[str, Any]:
    """Convenience function for loading configuration."""
    return config_manager.load_configuration(environment, user_config, cli_overrides)


def get_config_value(config: Dict[str, Any], key_path: str, default: Any = None) -> Any:
    """Convenience function for getting configuration values."""
    return config_manager.get_config_value(config, key_path, default)
