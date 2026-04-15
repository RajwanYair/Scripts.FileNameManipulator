# Integration Tests

This directory contains integration tests that verify end-to-end functionality across multiple components.

## Test Categories

- `test_cli_integration.py` - Full CLI workflow testing
- `test_config_integration.py` - Configuration system integration
- `test_security_integration.py` - Security framework integration
- `test_cross_platform_integration.py` - Cross-platform compatibility testing

## Running Tests

```bash
# Run all integration tests
python -m pytest tests/integration/

# Run specific test file
python -m pytest tests/integration/test_cli_integration.py

# Run with detailed output
python -m pytest tests/integration/ -v
```

## Test Requirements

Integration tests may require:
- Network connectivity for some tests
- Different privilege levels for security tests
- Platform-specific features for cross-platform tests