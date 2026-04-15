# Testing Documentation

This document describes the testing infrastructure and guidelines for the project.

## 🧪 Test Structure

```
tools/testing/
├── unit/                    # Unit tests (fast, isolated)
│   ├── test_config_loader.py
│   ├── test_cross_platform.py
│   └── test_deduplication.py
│
├── integration/             # Integration tests (slower, multiple components)
│   └── test_cli_integration.py
│
├── performance/             # Performance benchmarks
│   └── test_benchmarks.py
│
├── conftest.py             # Shared pytest fixtures
└── __init__.py
```

## 🎯 Testing Strategy

### Test Pyramid

```
        ┌─────────────┐
        │     E2E     │  ← Few, slow, high confidence
        ├─────────────┤
        │ Integration │  ← Some, medium speed
        ├─────────────┤
        │    Unit     │  ← Many, fast, focused
        └─────────────┘
```

### Test Types

1. **Unit Tests** (90% of tests)
   - Test individual functions/classes in isolation
   - Fast execution (< 1 second per test)
   - No external dependencies
   - High coverage of edge cases

2. **Integration Tests** (9% of tests)
   - Test multiple components together
   - May use file system, database
   - Medium execution time (1-5 seconds)
   - Focus on component interactions

3. **End-to-End Tests** (1% of tests)
   - Test complete workflows
   - Use real or near-real environment
   - Slow execution (5+ seconds)
   - Focus on critical user paths

## 🚀 Running Tests

### Run All Tests

```bash
# All tests with verbose output
pytest -v

# All tests with coverage
pytest --cov=src --cov-report=term-missing

# All tests with HTML coverage report
pytest --cov=src --cov-report=html
```

### Run Specific Test Suites

```bash
# Unit tests only
pytest tools/testing/unit/ -v

# Integration tests only
pytest tools/testing/integration/ -v

# Performance benchmarks only
pytest tools/testing/performance/ -v
```

### Run Specific Tests

```bash
# Single test file
pytest tools/testing/unit/test_config_loader.py -v

# Single test class
pytest tools/testing/unit/test_config_loader.py::TestConfigurationManager -v

# Single test method
pytest tools/testing/unit/test_config_loader.py::TestConfigurationManager::test_load_default_configuration -v
```

### Run Tests by Marker

```bash
# Run only fast tests
pytest -m "not slow" -v

# Run only integration tests
pytest -m integration -v

# Run only performance tests
pytest -m performance -v
```

## 📊 Code Coverage

### Coverage Goals

- **Overall**: 95%+ coverage
- **Critical modules**: 100% coverage
- **Utilities**: 90%+ coverage
- **UI code**: 80%+ coverage

### Generate Coverage Reports

```bash
# Terminal report
pytest --cov=src --cov-report=term

# HTML report (opens in browser)
pytest --cov=src --cov-report=html
open htmlcov/index.html  # macOS/Linux
start htmlcov/index.html # Windows

# XML report (for CI/CD)
pytest --cov=src --cov-report=xml

# Combined report
pytest --cov=src --cov-report=term --cov-report=html --cov-report=xml
```

## ✍️ Writing Tests

### Test Naming Convention

```python
def test_should_<expected_behavior>_when_<condition>():
    """Test description."""
    pass

# Examples:
def test_should_return_true_when_input_is_valid():
def test_should_raise_error_when_file_not_found():
def test_should_sanitize_filename_when_special_chars_present():
```

### Test Structure (AAA Pattern)

```python
def test_example():
    """Test description."""
    # Arrange - Set up test data and preconditions
    input_data = {"key": "value"}
    expected_result = "processed_value"
    
    # Act - Execute the code under test
    result = function_under_test(input_data)
    
    # Assert - Verify the results
    assert result == expected_result
```

### Using Fixtures

```python
import pytest

@pytest.fixture
def sample_config():
    """Provide sample configuration for tests."""
    return {
        "setting1": "value1",
        "setting2": "value2"
    }

def test_with_fixture(sample_config):
    """Test using fixture."""
    assert sample_config["setting1"] == "value1"
```

### Parameterized Tests

```python
import pytest

@pytest.mark.parametrize("input,expected", [
    ("test.txt", "test.txt"),
    ("test  file.txt", "test_file.txt"),
    ("test@file.txt", "test_file.txt"),
])
def test_sanitize_filename(input, expected):
    """Test filename sanitization with multiple inputs."""
    result = sanitize_filename(input)
    assert result == expected
```

### Mocking External Dependencies

```python
from unittest.mock import patch, Mock

def test_with_mock():
    """Test with mocked external dependency."""
    with patch('module.external_function') as mock_func:
        mock_func.return_value = "mocked_value"
        
        result = function_that_calls_external()
        
        assert result == "expected_based_on_mock"
        mock_func.assert_called_once()
```

## 🎭 Test Markers

### Available Markers

```python
@pytest.mark.unit          # Unit test
@pytest.mark.integration   # Integration test
@pytest.mark.performance   # Performance benchmark
@pytest.mark.slow          # Slow-running test
@pytest.mark.wsl           # WSL-specific test
```

### Using Markers

```python
import pytest

@pytest.mark.slow
@pytest.mark.integration
def test_large_file_processing():
    """Test processing of large files (slow)."""
    # Test code here
    pass
```

## 🔍 Debugging Tests

### Run Tests with Debug Output

```bash
# Show print statements
pytest -v -s

# Show debug logs
pytest -v --log-cli-level=DEBUG

# Stop on first failure
pytest -x

# Drop into debugger on failure
pytest --pdb
```

### Using Debugger

```python
def test_debug_example():
    """Test with debugger."""
    data = {"key": "value"}
    
    import pdb; pdb.set_trace()  # Debugger breakpoint
    
    result = process_data(data)
    assert result is not None
```

## 📈 Performance Testing

### Benchmark Tests

```python
def test_performance_benchmark(benchmark):
    """Benchmark a function's performance."""
    def operation():
        return process_large_dataset()
    
    result = benchmark(operation)
    assert result is not None
```

### Performance Assertions

```python
import time

def test_should_complete_within_time_limit():
    """Test operation completes within time limit."""
    start = time.time()
    
    process_files(file_list)
    
    duration = time.time() - start
    assert duration < 5.0, f"Operation took {duration}s, expected < 5s"
```

## 🔒 Testing Best Practices

### DO

- ✅ Write tests before fixing bugs (TDD)
- ✅ One assertion per test (when possible)
- ✅ Use descriptive test names
- ✅ Test edge cases and error conditions
- ✅ Keep tests independent
- ✅ Mock external dependencies
- ✅ Use fixtures for common setup
- ✅ Clean up after tests (teardown)

### DON'T

- ❌ Test implementation details
- ❌ Write tests that depend on each other
- ❌ Use sleep() for timing (use proper async/await)
- ❌ Test third-party library code
- ❌ Commit failing tests
- ❌ Skip tests without good reason
- ❌ Write overly complex tests

## 🚨 Continuous Integration

Tests automatically run on:

- Every push to any branch
- Every pull request
- Scheduled daily runs
- Multiple platforms (Windows, Linux, macOS)
- Multiple Python versions (3.10, 3.11, 3.12, 3.13)

See [.github/workflows/ci.yml](../.github/workflows/ci.yml) for CI configuration.

## 📚 Resources

- [pytest Documentation](https://docs.pytest.org/)
- [unittest.mock Guide](https://docs.python.org/3/library/unittest.mock.html)
- [Coverage.py Documentation](https://coverage.readthedocs.io/)
- [Test-Driven Development](https://en.wikipedia.org/wiki/Test-driven_development)

---

**Last Updated**: January 7, 2026
