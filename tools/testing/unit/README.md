# Unit Tests

This directory contains unit tests for individual components and modules.

## Test Structure

- `test_config_loader.py` - Tests for configuration management
- `test_cross_platform.py` - Tests for cross-platform utilities  
- `test_logging_framework.py` - Tests for logging and error handling
- `test_security.py` - Tests for security framework
- `test_cli.py` - Tests for CLI components

## Running Tests

```bash
# Run all unit tests
python -m pytest tests/unit/

# Run specific test file
python -m pytest tests/unit/test_config_loader.py

# Run with coverage
python -m pytest tests/unit/ --cov=src --cov-report=html
```