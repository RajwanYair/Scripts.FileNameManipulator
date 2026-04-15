# Universal Project Framework - Enhanced Filename Manipulator

A production-ready, enterprise-grade filename manipulation tool following the Universal Project Enhancement Framework. Features cross-platform compatibility, comprehensive security, and modular architecture.

## 🚀 Quick Start

```bash
# Install dependencies
pip install -r requirements.txt

# Get system information
python main_entry_point.py info

# Show configuration
python main_entry_point.py config show

# Process files (using legacy interface)
python filename_manipulator.py /path/to/files --dry-run --verbose
```

## ✨ Universal Framework Features

### 🏗️ Core Architecture
- **Single Entry Point**: Unified CLI through `main_entry_point.py`
- **Modular Design**: Clean separation in `src/cli`, `src/core`, `src/utils`
- **YAML-First Configuration**: Hierarchical config with environment variable substitution
- **Cross-Platform**: Windows, Linux, macOS, WSL, Docker support
- **Security-First**: User-space execution with selective privilege escalation

### � Enhanced Features
- **Configuration Management**: Multi-level hierarchy (CLI → ENV → user → system → defaults)
- **Error Resilience**: Categorized error collection with actionable suggestions
- **Enterprise Ready**: Corporate proxy support, audit logging, mass deployment
- **Comprehensive Testing**: Unit, integration, and performance test suites
- **Structured Logging**: Categorized logging with error collection and reporting

### 🛡️ Security & Enterprise
- **User-Space Execution**: Secure by default, no unnecessary privileges
- **Credential Management**: Platform-native secure storage (Windows Credential Manager, macOS Keychain, Linux Secret Service)
- **Network Configuration**: Corporate proxy detection and configuration
- **Audit Logging**: Security event tracking and compliance reporting

## 📁 Enhanced Project Structure

```
├── main_entry_point.py             # Universal CLI entry point
├── filename_manipulator.py         # Legacy entry point (maintained for compatibility)
├── setup.py                        # Package management
├── requirements.txt                # Enhanced dependencies
├── src/                           # Core modules (enhanced)
│   ├── cli/                      # Command-line interfaces
│   │   ├── cli_entry.py         # Main CLI implementation
│   │   └── __init__.py
│   ├── core/                     # Business logic
│   │   ├── config_loader.py     # Advanced configuration management
│   │   ├── logging_framework.py # Structured logging system
│   │   ├── security.py          # Security framework
│   │   └── __init__.py
│   ├── utils/                    # Utility modules
│   │   ├── cross_platform.py    # Cross-platform utilities
│   │   ├── portable.py          # Legacy portable utilities
│   │   └── __init__.py
│   ├── integrations/             # External system integrations
│   ├── notifications/            # Notification systems
│   └── output/                   # Output formatting
├── config/                       # Configuration files (enhanced)
│   ├── default.yaml             # Default configuration
│   ├── development.yaml         # Development settings
│   ├── production.yaml          # Production configuration
│   ├── default_config.yaml      # Legacy config (maintained)
│   └── default_config.json      # Legacy JSON config
├── tests/                        # Comprehensive test suite
│   ├── unit/                    # Unit tests
│   ├── integration/             # Integration tests
│   ├── performance/             # Performance benchmarks
│   └── conftest.py              # Test configuration
├── docs/                        # Enhanced documentation
│   ├── README.md               # Documentation index
│   ├── QUICK_START.md          # Getting started guide
│   ├── API.md                  # API documentation
│   ├── CONFIGURATION.md        # Configuration guide
│   └── CHANGELOG.md            # Version history
├── scripts/                     # Utility scripts
│   ├── install.sh              # Installation script
│   ├── install.bat            # Windows installation
│   └── utilities/             # Additional utilities
└── examples/                   # Usage examples
    ├── basic_usage.py         # Basic usage examples
    └── enterprise_setup/     # Enterprise configuration examples
```
├── docs/                          # Documentation
│   ├── README.md                  # Project overview
│   ├── CONFIGURATION.md           # Config documentation
│   ├── API.md                     # API reference
│   └── CHANGELOG.md               # Version history
├── scripts/                       # Installation scripts
│   ├── install.bat                # Windows installer
│   └── install.sh                 # Unix installer
├── examples/                      # Usage examples
│   └── basic_usage.py            # Example script
└── tests/                        # Test suite
    └── test_sanitization.py      # Basic tests
```

## ⚙️ Configuration

### Quick Configuration
Edit `config/default_config.yaml` or create your own:

```yaml
dry_run: false
verbose: true
max_workers: 4
backup_originals: true
normalize_extensions: true
sanitize_filenames: true
translate_filenames: false
process_series: true
```

### Environment Variables
Configs support environment variable substitution:
```yaml
backup_directory: ${BACKUP_DIR}  # Uses $BACKUP_DIR env var
```

## 🖥️ Cross-Platform Usage

### Windows
```cmd
# PowerShell or Command Prompt
python filename_manipulator.py C:\path\to\files --dry-run
scripts\install.bat
```

### Linux/macOS/WSL
```bash
python3 filename_manipulator.py /path/to/files --dry-run
chmod +x scripts/install.sh && ./scripts/install.sh
```

## 📊 Example Transformations

### Before Processing
```
My Weird_Movie__[2023](HD).mpeg
Another-Movie---Part__2.m4v
游戏截图_001.jpeg
Series_Vol.1_[Clean].cbr
```

### After Processing
```
My_Weird_Movie_2023.mpg
Another_Movie_Part_002.mp4
youxi_jietú_001.jpg  (if translation enabled)
Series_001.cbr
```

## 🛠️ Development

### Installation
```bash
# Clone and setup
git clone <repository>
cd filename-processor
python setup.py

# Verify installation
python verify_project.py
```

### Running Tests
```bash
python -m unittest discover tests
```

### Creating Configs
```bash
# Use custom config
python filename_manipulator.py /files --config my_config.yaml
```

## 📝 Command Line Options

```
python filename_manipulator.py [directory] [options]

Options:
  --patterns [PATTERNS ...]    File patterns (e.g., '*.jpg' '*.mp4')
  --dry-run                    Preview changes without applying
  --verbose                    Enable detailed logging
  --no-backup                  Disable backup creation
  --translate                  Enable filename translation
  --config CONFIG              Custom configuration file path
  --threads THREADS            Processing thread count (default: 4)
```

## 🚨 Production Best Practices

### Before First Use
1. **Always test with `--dry-run`** to preview changes
2. **Start with small directories** to verify behavior
3. **Keep backups enabled** until confident in settings
4. **Review logs** for any warnings or errors

### For Production Deployment
1. **Create environment-specific configs** in `config/`
2. **Use appropriate thread counts** for your system
3. **Monitor log files** for performance and errors
4. **Test on representative data** before bulk processing

### Cross-Platform Deployment
1. **Test on target platforms** (Windows, Linux, macOS, WSL)
2. **Use platform-appropriate paths** (forward/back slashes)
3. **Verify character encoding** support for international filenames
4. **Check file permission** requirements

## 🔧 Customization

### Adding File Types
Edit config files to add new extensions:
```yaml
file_type_settings:
  audio:
    extensions: ['.mp3', '.flac', '.wav']
    extract_metadata: true
```

### Custom Sanitization Patterns
```yaml
noise_patterns:
  - '\[.*?\]'      # Remove bracketed content
  - '_SAMPLE_'     # Remove sample markers
  - '(?i)temp.*'   # Remove temp files
```

## 📈 Performance

- **Multi-threaded**: Configurable worker threads
- **Progress tracking**: Real-time progress with tqdm
- **Memory efficient**: Processes files in batches
- **Cross-platform optimized**: Platform-specific optimizations

## 🤝 Support

- See `docs/CONFIGURATION.md` for detailed configuration options
- Check `docs/API.md` for programmatic usage
- Review `docs/CHANGELOG.md` for version changes
- Run `verify_project.py` to check installation

---

**Version**: 2.0 Production  
**License**: MIT  
**Platforms**: Windows, Linux, macOS, WSL
