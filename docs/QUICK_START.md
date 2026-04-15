# Quick Start Guide

Get up and running with the Universal Project Framework enhanced filename manipulator in minutes.

## Installation

### Prerequisites

- Python 3.8 or higher
- pip package manager

### Install Dependencies

```bash
pip install -r requirements.txt
```

## First Steps

### 1. Check System Information

```bash
python filename_manipulator.py info
```

This displays platform information, Python version, and system compatibility.

### 2. View Configuration

```bash
# Show current configuration
python filename_manipulator.py config show

# Show specific configuration section
python filename_manipulator.py config show --key application

# Validate configuration
python filename_manipulator.py config validate
```

### 3. Basic Usage

```bash
# Legacy interface (maintained for compatibility)
python filename_manipulator.py /path/to/files --dry-run

# With custom configuration
python filename_manipulator.py --config config/production.yaml info

# Debug mode
python filename_manipulator.py --debug info --detailed
```

## Configuration

### Environment Variables

Set environment variables for configuration:

```bash
# Windows PowerShell
$env:LOG_LEVEL = "DEBUG"
$env:PROXY_ENABLED = "true"

# Linux/macOS
export LOG_LEVEL=DEBUG
export PROXY_ENABLED=true
```

### Custom Configuration File

Create a user configuration file:

```yaml
# ~/.config/filename-manipulator/config.yaml
logging:
  level: INFO
  file: "my-app.log"
  
network:
  proxy:
    enabled: true
    url: "http://proxy.company.com:8080"
```

Use it with:

```bash
python filename_manipulator.py --config ~/.config/filename-manipulator/config.yaml info
```

## Next Steps

- Read the [Configuration Guide](CONFIGURATION.md) for advanced settings
- Check the [API Documentation](API.md) for programmatic usage
- See [examples/](../examples/) for usage patterns
- Review [Production Guide](PRODUCTION_GUIDE.md) for deployment

## Getting Help

```bash
# General help
python filename_manipulator.py --help

# Command-specific help
python filename_manipulator.py config --help
python filename_manipulator.py info --help
```

## Troubleshooting

### Common Issues

1. **Import Errors**: Ensure all dependencies are installed with `pip install -r requirements.txt`
2. **Permission Errors**: The application runs in user-space by default for security
3. **Configuration Errors**: Use `python filename_manipulator.py config validate` to check configuration

### Debug Mode

Enable debug mode for detailed troubleshooting:

```bash
python filename_manipulator.py --debug info --detailed
```

This provides:
- Detailed system information
- Configuration loading process
- Error stack traces
- Performance timing
