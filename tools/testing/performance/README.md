# Performance Tests

This directory contains performance benchmarking and optimization tests.

## Test Categories

- `test_config_performance.py` - Configuration loading performance
- `test_cli_performance.py` - CLI startup and response time tests
- `test_memory_usage.py` - Memory usage and leak testing
- `test_concurrent_operations.py` - Concurrency and threading tests

## Running Tests

```bash
# Run all performance tests
python -m pytest tests/performance/

# Run with timing information
python -m pytest tests/performance/ --benchmark-only

# Generate performance report
python -m pytest tests/performance/ --benchmark-save=baseline
```

## Performance Thresholds

Current performance targets:

- CLI startup time: < 2 seconds
- Configuration loading: < 500ms
- Memory usage: < 100MB baseline
- Response time: < 1 second for most operations