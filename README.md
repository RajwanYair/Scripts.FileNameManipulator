# Filename Manipulator v11.0.0

**Enterprise-Grade Filename Processing Tool**  
Built with Universal Python Project Enhancement Framework v11.0.0

## Overview

A production-ready, cross-platform filename manipulation tool with web GUI, comprehensive monitoring, and enterprise features.

**Key Features:**
- Filename sanitization and normalization
- Series/episode detection and organization
- Web-based GUI for all operations
- Real-time monitoring and analytics
- Cross-platform compatibility (Windows, Linux, macOS, WSL)
- YAML-based configuration
- RESTful API

## Quick Start

### Installation

#### Linux/Ubuntu (Recommended)
```bash
# Install system dependencies first (preferred method)
sudo apt-get update
sudo apt-get install -y python3 python3-pip python3-venv \
    python3-yaml python3-requests python3-jinja2 \
    python3-cryptography python3-psutil python3-matplotlib \
    python3-pandas python3-numpy python3-pytest python3-flask

# Install additional Python packages
pip3 install -r deployment/requirements.txt --user
```

#### Windows
```powershell
# Install Python 3.8+ from python.org
# Then install dependencies
pip install -r deployment/requirements.txt
```

### Run the Application

```bash
# Command-line interface
python filename_manipulator.py --help

# Start web GUI (recommended)
python filename_manipulator.py serve

# Check system info
python filename_manipulator.py info

# View configuration
python filename_manipulator.py config show
```

### Web GUI

The application provides a **full-featured web interface** at `http://localhost:8000`:

- **Dashboard**: Real-time system metrics and status
- **Configuration Manager**: Edit all settings via GUI
- **File Operations**: All CLI commands available
- **Monitoring**: Live performance metrics
- **Logs Viewer**: Browse and filter logs

All CLI functionality is available through the web interface!

## Available Commands

| Command | Description | Example |
|---------|-------------|---------|
| `serve` | Start web GUI server | `python filename_manipulator.py serve` |
| `info` | System information | `python filename_manipulator.py info --detailed` |
| `config` | Configuration management | `python filename_manipulator.py config show` |
| `monitoring` | System monitoring | `python filename_manipulator.py monitoring status` |
| `performance` | Performance stats | `python filename_manipulator.py performance stats` |

For complete command reference, run: `python filename_manipulator.py --help`

## Project Structure

```
Filename Manipulator/
├── filename_manipulator.py    # 🎯 MAIN EXECUTABLE (only file in root)
├── README.md                  # 🎯 THIS FILE (only doc in root)
├── setup.py                   # Package installation
├── .gitignore                 # Git configuration
│
├── src/                       # All source code
├── config/                    # YAML configuration files
├── docs/                      # Complete documentation
├── tests/                     # Test suites
├── tools/                     # Development tools
├── deployment/                # Deployment resources
└── web/                       # Web interface assets
```

## Configuration

All configuration is in **YAML format** (no JSON):

- `config/default.yaml` - Default settings
- `config/development.yaml` - Development overrides
- `config/production.yaml` - Production settings

**Edit configuration via:**
- CLI: `python filename_manipulator.py config edit`
- GUI: Navigate to Configuration tab in web interface
- Direct: Edit YAML files in `config/` directory

See [docs/CONFIGURATION.md](docs/CONFIGURATION.md) for complete reference.

## Testing

```bash
# Quick test
python tools/testing/test_runner.py --quick

# Full test suite
python tools/testing/test_runner.py --full

# Specific tests
pytest tests/test_core.py
```

## Documentation

Complete documentation is in the `docs/` directory:

- **[QUICK_START.md](docs/QUICK_START.md)** - Getting started guide
- **[CONFIGURATION.md](docs/CONFIGURATION.md)** - Configuration reference
- **[API.md](docs/API.md)** - API documentation
- **[DEPLOYMENT.md](docs/PRODUCTION_GUIDE.md)** - Deployment guide
- **[SYSTEM_PACKAGES.md](docs/SYSTEM_PACKAGES.md)** - System package documentation
- **[CHANGELOG.md](docs/CHANGELOG.md)** - Version history
- **[PROJECT_SPEC_PROMPT.md](docs/PROJECT_SPEC_PROMPT.md)** - Framework specification

## Cross-Platform Support

| Platform | Python | Status |
|----------|--------|--------|
| Ubuntu/Debian | `python3` | ✅ Tested |
| RHEL/CentOS | `python3` | ✅ Compatible |
| Windows 10/11 | `python` | ✅ Tested |
| macOS | `python3` | ✅ Compatible |
| WSL (Ubuntu) | `python3` | ✅ Tested |

## Features

### 🎯 Core Functionality
- Filename sanitization (remove illegal characters)
- Extension normalization
- Series/episode detection
- Batch processing with progress tracking

### 🖥️ Web Interface
- Full GUI for all operations
- Real-time monitoring dashboard
- Configuration editor with validation
- Log viewer with filtering

### ⚡ Performance
- LRU caching with hit rate monitoring
- Async processing for I/O operations
- Multi-threaded batch processing
- Memory-efficient operations

### 📊 Monitoring & Analytics
- System health monitoring
- Performance metrics collection
- User analytics tracking
- Configurable alerts

### 🔒 Security
- User-space operation (no admin required)
- Input validation and sanitization
- Secure credential storage
- Audit logging

### 🌍 Cross-Platform
- Portable path handling
- Platform-specific optimizations
- XDG compliance (Linux)
- Native Windows/macOS integration

## Development

### Project Verification
```bash
python tools/verification/verify_project.py
```

### Running Tests
```bash
# All tests
python tools/testing/test_runner.py --full

# Specific test categories
pytest tests/test_cli.py
pytest tests/test_gui.py
pytest tests/test_performance.py
```

### Code Quality
```bash
# Format code
black src/ tests/

# Lint code
flake8 src/ tests/

# Security scan
bandit -r src/
```

## Dependencies

**System Packages (Preferred):**
Install via `apt-get` (or `yum`/`brew`):
- python3-yaml, python3-requests, python3-jinja2
- python3-cryptography, python3-psutil
- python3-matplotlib, python3-pandas, python3-numpy
- python3-pytest, python3-flask

**pip Packages:**
Install via `pip3 install -r deployment/requirements.txt`:
- fastapi, uvicorn, tqdm, python-jose, passlib
- Coverage, black, flake8, bandit
- openpyxl, reportlab, plotly

See [docs/SYSTEM_PACKAGES.md](docs/SYSTEM_PACKAGES.md) for complete details.

## License

[Add your license here]

## Support

- 📖 Documentation: `docs/` directory
- 🐛 Issues: [Create an issue]
- 💬 Discussions: [Start a discussion]
- � Contact: [Your contact info]

## Version History

See [CHANGELOG.md](docs/CHANGELOG.md) for detailed version history.

## Credits

Built with the **Universal Python Project Enhancement Framework v11.0.0** - transforming simple scripts into enterprise-grade applications.

---

**Status**: ✅ Production Ready | ✅ Cross-Platform Compatible | ✅ Enterprise Grade

