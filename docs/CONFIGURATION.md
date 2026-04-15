# Configuration Guide

Comprehensive guide to configuring the Universal Project Framework enhanced filename manipulator.

## Configuration Hierarchy

Configuration is loaded in the following order (highest to lowest priority):

1. **Command-line arguments** - Direct overrides via CLI flags
2. **Environment variables** - System environment settings
3. **User configuration file** - Personal settings (`--config` option)
4. **System configuration file** - System-wide settings
5. **Default configuration** - Built-in defaults

## Features

- **Environment Variable Substitution**: Use `${ENV_VAR:default}` syntax
- **Multiple Formats**: Both YAML and JSON supported  
- **Configuration Hierarchy**: Multiple layers with intelligent merging
- **Runtime Overrides**: Command-line options override config files
- **Validation**: Automatic type checking and validation
- **Schema Support**: Built-in configuration schema validation

## Configuration Files

### Default Configuration
- `config/default_config.yaml` - Primary configuration (YAML format)
- `config/default_config.json` - Alternative JSON format

### Custom Configuration
Create your own config file and use with `--config`:
```bash
python filename_manipulator.py /files --config my_config.yaml
```

## Core Settings

### Processing Options
```yaml
dry_run: false              # Preview mode (no actual changes)
verbose: true               # Detailed logging output
max_workers: 4              # Number of parallel threads
backup_originals: true     # Create backups before processing
```

### Filename Operations
```yaml
sanitize_filenames: true    # Remove illegal characters
normalize_extensions: true  # Standardize extensions (.jpeg → .jpg)
translate_filenames: false # Convert non-ASCII to English
process_series: true        # Detect and organize series
```

### File Type Settings
```yaml
file_type_settings:
  images:
    extensions: ['.jpg', '.jpeg', '.png', '.gif', '.bmp']
    extract_metadata: true
  videos:
    extensions: ['.mp4', '.avi', '.mkv', '.mov', '.wmv']
    extract_metadata: true
```

### Series Detection Patterns
```yaml
series_patterns:
  - '(.+?)\s*[vV]ol\.?\s*(\d+)'     # Volume patterns
  - '(.+?)\s*[sS]eason\s*(\d+)'     # Season patterns  
  - '(.+?)\s*[pP]art\s*(\d+)'       # Part patterns
```

### Extension Mapping
```yaml
extension_mapping:
  .jpeg: .jpg
  .mpeg: .mpg
  .m4v: .mp4
```

### Sanitization Rules
```yaml
illegal_chars: '[<>:"/\\|?*]'    # Characters to remove
noise_patterns:                   # Regex patterns to clean
  - '\[.*?\]'                     # Remove bracketed content
  - '\(.*?\)'                     # Remove parenthetical content
  - '_+'                          # Multiple underscores
```

## Environment Variables

Use environment variables in config files:

```yaml
# Environment variable substitution
backup_directory: ${BACKUP_DIR}      # Uses $BACKUP_DIR env var
log_file: ${LOG_PATH}/processor.log  # Uses $LOG_PATH env var
max_workers: ${THREAD_COUNT}         # Uses $THREAD_COUNT env var
```

Example usage:
```bash
export BACKUP_DIR="/backups"
export THREAD_COUNT="8"
python filename_manipulator.py /files --config production.yaml
```

## Platform-Specific Settings

### Windows
```yaml
backup_directory: _backups
illegal_chars: '[<>:"/\\|?*]'  # Windows illegal chars
```

### Linux/macOS
```yaml
backup_directory: .backups
illegal_chars: '[/]'           # Unix illegal chars (minimal)
```

### Cross-Platform
```yaml
# Use environment variables for platform-specific paths
backup_directory: ${BACKUP_DIR}
log_file: ${LOG_PATH}/filename_manipulator.log
```

## Production Examples

### Development Config
```yaml
dry_run: true
verbose: true
max_workers: 2
backup_originals: true
logging:
  level: DEBUG
```

### Production Config
```yaml
dry_run: false
verbose: false
max_workers: 8
backup_originals: true
logging:
  level: INFO
  log_file: /var/log/filename_manipulator.log
```

### High-Performance Config
```yaml
dry_run: false
verbose: false
max_workers: 16
backup_originals: false  # Disable for speed
extract_metadata: false  # Disable for speed
```

## Validation

The system validates all configuration values:
- Type checking (string, int, bool, list)
- Range validation (thread counts, etc.)
- Path validation (directories exist)
- Pattern validation (regex patterns compile)

Invalid configurations will show clear error messages with suggested fixes.
